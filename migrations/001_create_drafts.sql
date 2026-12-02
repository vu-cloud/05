BEGIN;

CREATE TABLE drafts (
    tenant_id text NOT NULL,
    id uuid NOT NULL,
    use_case text NOT NULL CHECK (use_case IN (
        'meeting_recap', 'quotation_follow_up', 'service_progress_follow_up'
    )),
    customer_content text NOT NULL DEFAULT '',
    internal_evidence jsonb NOT NULL DEFAULT '{}' CHECK (jsonb_typeof(internal_evidence) = 'object'),
    status text NOT NULL DEFAULT 'draft' CHECK (status IN (
        'draft', 'needs_information', 'under_review', 'approved', 'exported', 'superseded'
    )),
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    created_by text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    deleted_at timestamptz,
    replacement_id uuid,
    PRIMARY KEY (tenant_id, id),
    FOREIGN KEY (tenant_id, replacement_id) REFERENCES drafts (tenant_id, id),
    CHECK (replacement_id IS DISTINCT FROM id),
    CHECK ((status = 'superseded') = (replacement_id IS NOT NULL)),
    CHECK (deleted_at IS NULL OR status IN ('draft', 'needs_information'))
);

CREATE INDEX drafts_active_by_tenant ON drafts (tenant_id, created_at DESC, id DESC)
    WHERE deleted_at IS NULL;

CREATE TABLE draft_status_history (
    tenant_id text NOT NULL,
    draft_id uuid NOT NULL,
    version integer NOT NULL,
    from_status text,
    to_status text NOT NULL,
    actor_id text NOT NULL,
    reason text,
    changed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (tenant_id, draft_id, version),
    FOREIGN KEY (tenant_id, draft_id) REFERENCES drafts (tenant_id, id)
);

COMMIT;
