import math
import os
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from time import time
from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, PositiveInt, StringConstraints, model_validator

from rbac_middleware import verify_token_and_role

router = APIRouter(prefix="/drafts", tags=["drafts"])
UseCase = Literal["meeting_recap", "quotation_follow_up", "service_progress_follow_up"]
DraftStatus = Literal["draft", "needs_information", "under_review", "approved", "exported", "superseded"]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]

COMPOSER = "composer"
REVIEWER = "reviewer"
EDIT_ROLES = {"draft": {COMPOSER}, "needs_information": {COMPOSER}, "under_review": {REVIEWER}}
DELETE_STATES = {"draft", "needs_information"}
EXPORT_ROLES = {COMPOSER, REVIEWER}
TRANSITION_ROLES = {
    ("draft", "needs_information"): {COMPOSER},
    ("draft", "under_review"): {COMPOSER},
    ("needs_information", "under_review"): {COMPOSER},
    ("under_review", "needs_information"): {REVIEWER},
    ("under_review", "approved"): {REVIEWER},
    ("approved", "exported"): EXPORT_ROLES,
    ("exported", "superseded"): {REVIEWER},
}
verify_draft_user = verify_token_and_role(
    ["Composer", "Reviewer", "Administrator", "composer", "reviewer", "administrator"]
)


class DraftCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    use_case: UseCase
    customer_content: str = ""
    internal_evidence: dict[str, Any] = Field(default_factory=dict)


class DraftEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: PositiveInt
    customer_content: str | None = None
    internal_evidence: dict[str, Any] | None = None

    @model_validator(mode="after")
    def validate_changes(self):
        fields = self.model_fields_set - {"version"}
        if not fields or any(getattr(self, field) is None for field in fields):
            raise ValueError("Provide at least one editable field, with no null values.")
        return self


class DraftTransition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: PositiveInt
    status: DraftStatus
    reason: Reason | None = None
    replacement_id: UUID | None = None

    @model_validator(mode="after")
    def validate_transition_fields(self):
        if self.status == "needs_information" and self.reason is None:
            raise ValueError("A reason is required when requesting more information.")
        if (self.replacement_id is not None) != (self.status == "superseded"):
            raise ValueError("Supply replacement_id only when superseding a draft.")
        return self


class DraftSummary(BaseModel):
    id: UUID
    use_case: UseCase
    status: DraftStatus
    version: int
    created_by: str
    created_at: datetime
    updated_at: datetime
    replacement_id: UUID | None


class DraftDetail(DraftSummary):
    customer_content: str
    internal_evidence: dict[str, Any]


class DraftExport(BaseModel):
    customer_content: str


@dataclass(frozen=True)
class DraftActor:
    tenant_id: str
    user_id: str
    role: str


def api_error(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status, detail={"error_code": code, "message": message})


async def draft_actor(payload: Annotated[dict, Depends(verify_draft_user)]) -> DraftActor:
    tenant_id = payload.get("tenant_id")
    user_id = payload.get("user_id")
    if type(user_id) is int:
        user_id = str(user_id)
    if any(not isinstance(value, str) or not value.strip() for value in (tenant_id, user_id)):
        raise api_error(401, "INVALID_IDENTITY", "Token must contain tenant_id and user_id.")

    # The shared RBAC dependency can return a cached payload after JWT expiry.
    expires_at = payload.get("exp")
    if type(expires_at) not in (int, float) or (
        isinstance(expires_at, float) and not math.isfinite(expires_at)
    ):
        raise api_error(401, "INVALID_EXPIRY", "Token must contain a valid expiry.")
    if expires_at <= time():
        raise api_error(401, "TOKEN_EXPIRED", "Token has expired.")

    return DraftActor(tenant_id, user_id, payload["role"].lower())


Actor = Annotated[DraftActor, Depends(draft_actor)]
SUMMARY_COLUMNS = "id, use_case, status, version, created_by, created_at, updated_at, replacement_id"


@contextmanager
def database():
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        raise api_error(503, "DATABASE_UNAVAILABLE", "Draft database is not configured.")
    try:
        with psycopg.connect(dsn, row_factory=dict_row, connect_timeout=5) as connection:
            yield connection
    except psycopg.OperationalError as error:
        raise api_error(503, "DATABASE_UNAVAILABLE", "Draft database is temporarily unavailable.") from error


def require_role(actor: DraftActor, allowed: set[str]) -> None:
    if actor.role not in allowed:
        raise api_error(403, "FORBIDDEN_ROLE", "Your role cannot perform this operation.")


def require_version(row: dict, expected: int) -> None:
    if row["version"] != expected:
        raise api_error(409, "STALE_DRAFT", "Reload the draft and retry with its current version.")


def draft_or_404(row: dict | None) -> dict:
    if row is None:
        raise api_error(404, "DRAFT_NOT_FOUND", "Draft was not found.")
    return row


def lock_drafts(connection, tenant_id: str, ids: list[UUID]) -> dict:
    rows = connection.execute(
        """
        SELECT id, status, version, customer_content FROM drafts
        WHERE tenant_id = %s AND id = ANY(%s) AND deleted_at IS NULL
        ORDER BY id FOR UPDATE
        """,
        (tenant_id, ids),
    ).fetchall()
    return {row["id"]: row for row in rows}


def log_status(connection, actor: DraftActor, row: dict, previous: str | None, reason: str | None):
    connection.execute(
        """
        INSERT INTO draft_status_history
            (tenant_id, draft_id, version, from_status, to_status, actor_id, reason)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (actor.tenant_id, row["id"], row["version"], previous, row["status"], actor.user_id, reason),
    )


@router.post("", response_model=DraftDetail, status_code=201)
def create_draft(body: DraftCreate, actor: Actor):
    require_role(actor, {COMPOSER})
    with database() as connection:
        row = connection.execute(
            """
            INSERT INTO drafts
                (tenant_id, id, use_case, customer_content, internal_evidence, created_by)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (
                actor.tenant_id, uuid4(), body.use_case, body.customer_content,
                Jsonb(body.internal_evidence), actor.user_id,
            ),
        ).fetchone()
        log_status(connection, actor, row, previous=None, reason=None)
    return row


@router.get("", response_model=list[DraftSummary])
def list_drafts(
    actor: Actor,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    with database() as connection:
        return connection.execute(
            f"""
            SELECT {SUMMARY_COLUMNS} FROM drafts
            WHERE tenant_id = %s AND deleted_at IS NULL
            ORDER BY created_at DESC, id DESC LIMIT %s OFFSET %s
            """,
            (actor.tenant_id, limit, offset),
        ).fetchall()


@router.get("/{draft_id}", response_model=DraftDetail)
def get_draft(draft_id: UUID, actor: Actor):
    with database() as connection:
        row = connection.execute(
            "SELECT * FROM drafts WHERE tenant_id = %s AND id = %s AND deleted_at IS NULL",
            (actor.tenant_id, draft_id),
        ).fetchone()
    return draft_or_404(row)


@router.patch("/{draft_id}", response_model=DraftDetail)
def edit_draft(draft_id: UUID, body: DraftEdit, actor: Actor):
    with database() as connection:
        current = draft_or_404(lock_drafts(connection, actor.tenant_id, [draft_id]).get(draft_id))
        allowed = EDIT_ROLES.get(current["status"])
        if allowed is None:
            raise api_error(409, "DRAFT_LOCKED", "This draft version is locked.")
        require_role(actor, allowed)
        require_version(current, body.version)

        evidence = Jsonb(body.internal_evidence) if body.internal_evidence is not None else None
        return connection.execute(
            """
            UPDATE drafts
            SET customer_content = COALESCE(%s, customer_content),
                internal_evidence = COALESCE(%s, internal_evidence),
                version = version + 1, updated_at = clock_timestamp()
            WHERE tenant_id = %s AND id = %s
            RETURNING *
            """,
            (body.customer_content, evidence, actor.tenant_id, draft_id),
        ).fetchone()


@router.patch("/{draft_id}/status", response_model=DraftSummary)
def change_status(draft_id: UUID, body: DraftTransition, actor: Actor):
    if body.replacement_id == draft_id:
        raise api_error(422, "INVALID_REPLACEMENT", "Select a different draft as the replacement.")
    ids = [draft_id] if body.replacement_id is None else [draft_id, body.replacement_id]

    with database() as connection:
        locked = lock_drafts(connection, actor.tenant_id, ids)
        current = draft_or_404(locked.get(draft_id))
        require_version(current, body.version)
        previous = current["status"]
        allowed = TRANSITION_ROLES.get((previous, body.status))
        if allowed is None:
            raise api_error(409, "INVALID_TRANSITION", "This status transition is not allowed.")
        require_role(actor, allowed)
        if body.status in {"under_review", "approved"} and not current["customer_content"].strip():
            raise api_error(409, "CONTENT_REQUIRED", "Provide customer content before review or approval.")
        if body.replacement_id is not None:
            replacement = draft_or_404(locked.get(body.replacement_id))
            if replacement["status"] not in {"approved", "exported"}:
                raise api_error(409, "REPLACEMENT_NOT_APPROVED", "The replacement must be approved.")

        row = connection.execute(
            f"""
            UPDATE drafts
            SET status = %s, replacement_id = %s, version = version + 1,
                updated_at = clock_timestamp()
            WHERE tenant_id = %s AND id = %s
            RETURNING {SUMMARY_COLUMNS}
            """,
            (body.status, body.replacement_id, actor.tenant_id, draft_id),
        ).fetchone()
        log_status(connection, actor, row, previous, body.reason)
    return row


@router.get("/{draft_id}/export", response_model=DraftExport)
def get_export_content(draft_id: UUID, actor: Actor):
    require_role(actor, EXPORT_ROLES)
    with database() as connection:
        row = connection.execute(
            """
            SELECT status, customer_content FROM drafts
            WHERE tenant_id = %s AND id = %s AND deleted_at IS NULL
            """,
            (actor.tenant_id, draft_id),
        ).fetchone()
    row = draft_or_404(row)
    if row["status"] not in {"approved", "exported"}:
        raise api_error(409, "DRAFT_NOT_EXPORTABLE", "Select an approved or exported draft.")
    return {"customer_content": row["customer_content"]}


@router.delete("/{draft_id}", status_code=204)
def delete_draft(draft_id: UUID, version: Annotated[int, Query(ge=1)], actor: Actor):
    require_role(actor, {COMPOSER})
    with database() as connection:
        current = draft_or_404(lock_drafts(connection, actor.tenant_id, [draft_id]).get(draft_id))
        require_version(current, version)
        if current["status"] not in DELETE_STATES:
            raise api_error(409, "DRAFT_LOCKED", "Only drafts pending preparation can be deleted.")
        connection.execute(
            """
            UPDATE drafts
            SET deleted_at = clock_timestamp(), updated_at = clock_timestamp(), version = version + 1
            WHERE tenant_id = %s AND id = %s
            """,
            (actor.tenant_id, draft_id),
        )
    return Response(status_code=204)
