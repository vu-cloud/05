import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import time
from unittest.mock import patch
from uuid import uuid4

import jwt
import psycopg
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo

from main import app


class TokenCache:
    def __init__(self):
        self.payloads = {}

    async def get(self, key):
        return self.payloads.get(key)

    async def setex(self, key, ttl, value):
        self.payloads[key] = value


class DraftApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dsn = os.getenv("DRAFTS_TEST_DATABASE_URL")
        if not dsn:
            raise unittest.SkipTest("Set DRAFTS_TEST_DATABASE_URL to run PostgreSQL tests.")

        schema = "drafts_test_" + uuid4().hex
        with psycopg.connect(dsn, autocommit=True) as conn:
            conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))

        def drop_test_schema():
            with psycopg.connect(dsn, autocommit=True) as conn:
                conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))

        cls.addClassCleanup(drop_test_schema)
        cls.dsn = make_conninfo(dsn, options=f"-c search_path={schema}")
        migration = Path(__file__).resolve().parents[1] / "migrations" / "001_create_drafts.sql"
        with psycopg.connect(cls.dsn, autocommit=True) as conn:
            conn.execute(migration.read_text(encoding="utf-8"))

        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.enterClassContext(patch.dict(os.environ, {"DATABASE_URL": cls.dsn}))
        cls.enterClassContext(patch("rbac_middleware.PUBLIC_KEY", cls.key.public_key()))
        cls.enterClassContext(patch("rbac_middleware.redis_client", TokenCache()))

    def setUp(self):
        self.tenant = uuid4().hex
        self.composer = self.headers("Composer")
        self.reviewer = self.headers("Reviewer")
        self.client = self.enterContext(TestClient(app))

    def headers(self, role, **claims):
        payload = {"tenant_id": self.tenant, "user_id": role, "role": role, "exp": int(time()) + 60}
        payload.update(claims)
        token = jwt.encode(payload, self.key, algorithm="RS256")
        return {"Authorization": f"Bearer {token}"}

    def create(self, headers=None, content="Kính gửi quý khách"):
        response = self.client.post(
            "/drafts",
            headers=headers or self.composer,
            json={
                "use_case": "meeting_recap",
                "customer_content": content,
                "internal_evidence": {"internal": "review-only"},
            },
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def move(self, row, status, headers=None, expected=200, **fields):
        response = self.client.patch(
            f"/drafts/{row['id']}/status",
            headers=headers or self.composer,
            json={"status": status, "version": row["version"], **fields},
        )
        self.assertEqual(response.status_code, expected, response.text)
        return response.json()

    def approve(self, row, composer=None, reviewer=None):
        row = self.move(row, "under_review", composer)
        return self.move(row, "approved", reviewer or self.reviewer)

    def test_six_states_approval_export_and_audit(self):
        row = self.create()
        self.assertEqual((row["status"], row["version"]), ("draft", 1))
        self.move(row, "approved", self.reviewer, expected=409)
        row = self.move(row, "needs_information", reason="Xác nhận ngày hẹn")
        row = self.move(row, "under_review")
        row = self.move(row, "needs_information", self.reviewer, reason="Xác nhận thời gian")
        row = self.move(row, "under_review")
        self.move(row, "approved", expected=403)
        self.move(row, "approved", self.headers("Administrator"), expected=403)
        row = self.move(row, "approved", self.reviewer)
        self.assertEqual(self.client.patch(
            f"/drafts/{row['id']}", headers=self.reviewer,
            json={"version": row["version"], "customer_content": "Edit after approval"},
        ).status_code, 409)
        export = self.client.get(f"/drafts/{row['id']}/export", headers=self.composer)
        self.assertEqual(export.json(), {"customer_content": "Kính gửi quý khách"})
        row = self.move(row, "exported")
        replacement = self.create()
        self.move(row, "superseded", self.reviewer, expected=409, replacement_id=replacement["id"])
        replacement = self.approve(replacement)
        row = self.move(row, "superseded", self.reviewer, replacement_id=replacement["id"])
        self.assertEqual(row["replacement_id"], replacement["id"])
        with psycopg.connect(self.dsn) as conn:
            events = conn.execute(
                """SELECT to_status, actor_id FROM draft_status_history
                   WHERE tenant_id = %s AND draft_id = %s ORDER BY version""",
                (self.tenant, row["id"]),
            ).fetchall()
        self.assertEqual(events, [
            ("draft", "Composer"), ("needs_information", "Composer"), ("under_review", "Composer"),
            ("needs_information", "Reviewer"), ("under_review", "Composer"), ("approved", "Reviewer"),
            ("exported", "Composer"), ("superseded", "Reviewer"),
        ])

    def test_crud_filters_tenant_and_soft_deletes(self):
        row = self.create(content="")
        path = f"/drafts/{row['id']}"
        self.move(row, "under_review", expected=409)
        update = {"version": row["version"], "customer_content": "Nội dung cập nhật"}
        other = self.headers("Composer", tenant_id="other")
        self.assertEqual(self.client.get(path, headers=other).status_code, 404)
        self.assertEqual(self.client.patch(path, headers=other, json=update).status_code, 404)
        self.assertEqual(self.client.get("/drafts", headers=other).json(), [])
        self.move(row, "under_review", other, expected=404)
        updated = self.client.patch(path, headers=self.composer, json=update)
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["internal_evidence"], {"internal": "review-only"})
        self.assertEqual(self.client.patch(path, headers=self.composer, json=update).status_code, 409)
        self.assertEqual(self.client.get(path, headers=self.reviewer).json()["customer_content"], update["customer_content"])
        self.assertEqual(self.client.get("/drafts?limit=1", headers=self.reviewer).json()[0]["id"], row["id"])
        delete_path = f"{path}?version={updated.json()['version']}"
        self.assertEqual(self.client.delete(delete_path, headers=other).status_code, 404)
        self.assertEqual(self.client.delete(delete_path, headers=self.composer).status_code, 204)
        self.assertEqual(self.client.get(path, headers=self.composer).status_code, 404)
        self.assertEqual(self.client.get("/drafts", headers=self.composer).json(), [])

    def test_replacement_must_belong_to_same_tenant(self):
        other_composer = self.headers("Composer", tenant_id="other")
        other_reviewer = self.headers("Reviewer", tenant_id="other")
        replacement = self.approve(self.create(other_composer), other_composer, other_reviewer)
        row = self.move(self.approve(self.create()), "exported")
        self.move(row, "superseded", self.reviewer, expected=404, replacement_id=replacement["id"])

    def test_requires_claims_and_rejects_expired_cached_token(self):
        missing_tenant = self.headers("Composer", tenant_id=None)
        self.assertEqual(self.client.get("/drafts", headers=missing_tenant).status_code, 401)
        legacy_identity = self.headers("Composer", user_id=None, sub="legacy-id")
        self.assertEqual(self.client.get("/drafts", headers=legacy_identity).status_code, 401)
        self.assertEqual(self.create(self.headers("Composer", user_id=123))["created_by"], "123")
        self.assertEqual(self.client.get("/drafts", headers=self.headers("Unrecognized")).status_code, 403)
        self.assertEqual(self.client.get("/drafts", headers=self.composer).status_code, 200)
        with patch("drafts_router.time", return_value=time() + 120):
            expired = self.client.get("/drafts", headers=self.composer)
        self.assertEqual(expired.status_code, 401)
        self.assertEqual(expired.json()["detail"]["error_code"], "TOKEN_EXPIRED")
        rejected = self.client.post("/drafts", headers=self.composer, json={
            "use_case": "meeting_recap", "tenant_id": "body-tenant",
        })
        self.assertEqual(rejected.status_code, 422)

    def test_simultaneous_transitions_allow_one_writer(self):
        row = self.create()

        def submit(status):
            return self.client.patch(
                f"/drafts/{row['id']}/status",
                headers=self.composer,
                json={"status": status, "version": row["version"], "reason": "Test concurrent edit"},
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(submit, ["under_review", "needs_information"]))
        self.assertEqual(sorted(response.status_code for response in responses), [200, 409])
        conflict = next(response.json() for response in responses if response.status_code == 409)
        self.assertEqual(conflict["detail"]["error_code"], "STALE_DRAFT")
