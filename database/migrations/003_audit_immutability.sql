-- Migration 003: Immutable Hash-Chained Audit Log

CREATE TABLE audit_logs (
    seq_id          BIGSERIAL PRIMARY KEY,
    event_id        UUID NOT NULL UNIQUE DEFAULT uuid_generate_v4(),
    occurred_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    actor_user_id   UUID NOT NULL,
    actor_role      user_role NOT NULL,
    residency       residency_region NOT NULL,
    action          TEXT NOT NULL,        -- 'VIEW_HISTORY' | 'REVEAL_PII' | 'VIEW_DOC' | 'AI_SUMMARY' | 'SEARCH_CASE_STUDIES' | 'ASSIGN_ADVISOR' | 'AUTH_LOGIN'
    client_id       UUID NULL,
    resource_type   TEXT NOT NULL,
    resource_id     TEXT NULL,
    ip_address      INET NOT NULL,
    device_fp_hash  TEXT NOT NULL,
    user_agent      TEXT NOT NULL,
    request_id      TEXT NOT NULL,
    status_code     INTEGER NOT NULL,
    prev_hash       TEXT NOT NULL,        -- SHA-256 of previous row
    entry_hash      TEXT NOT NULL         -- SHA-256(prev_hash || canonical payload)
);

-- Prevent ANY mutation or deletion at database trigger level (defense-in-depth)
CREATE OR REPLACE FUNCTION prevent_audit_mutation()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'audit_logs is strictly append-only and immutable';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_audit_no_update
    BEFORE UPDATE ON audit_logs
    FOR EACH ROW EXECUTE FUNCTION prevent_audit_mutation();

CREATE TRIGGER trg_audit_no_delete
    BEFORE DELETE ON audit_logs
    FOR EACH ROW EXECUTE FUNCTION prevent_audit_mutation();

-- Least privilege grants on audit_logs
GRANT INSERT, SELECT ON audit_logs TO app_audit_writer;
GRANT USAGE, SELECT ON SEQUENCE audit_logs_seq_id_seq TO app_audit_writer;
GRANT SELECT ON audit_logs TO app_admin_meta;
REVOKE UPDATE, DELETE, TRUNCATE ON audit_logs FROM PUBLIC, app_advisor_ro, app_admin_meta, app_audit_writer, app_ingest_rw;
