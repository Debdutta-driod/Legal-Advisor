-- Migration 002: Multi-Region Schema, Field-Level Encrypted Columns, RLS & Role Permissions

-- Jurisdiction / Data Residency Enum
CREATE TYPE residency_region AS ENUM ('IN', 'EU', 'US');
CREATE TYPE user_role AS ENUM ('advisor', 'admin', 'client');
CREATE TYPE case_status AS ENUM ('open', 'closed', 'settled', 'appealed', 'archived');
CREATE TYPE corpus_source_type AS ENUM ('public_judgment', 'licensed_db', 'anonymized_internal');

-- =============================================================================
-- 1. Users & Devices (Non-client identity metadata)
-- =============================================================================
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    oidc_subject    TEXT NOT NULL UNIQUE,
    email_hash      TEXT NOT NULL UNIQUE, -- HMAC-SHA256 lookup token
    email_enc       BYTEA NOT NULL,       -- KMS-encrypted admin/advisor email
    display_name    TEXT NOT NULL,
    role            user_role NOT NULL,
    residency       residency_region NOT NULL,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    mfa_enforced    BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE user_devices (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    device_fp_hash  TEXT NOT NULL,
    user_agent      TEXT NOT NULL,
    last_ip         INET NOT NULL,
    last_seen_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    trusted         BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE (user_id, device_fp_hash)
);

-- =============================================================================
-- 2. Per-Client Encryption Key Registry (Envelope Encryption)
-- =============================================================================
CREATE TABLE client_encryption_keys (
    client_id       UUID PRIMARY KEY,
    residency       residency_region NOT NULL,
    kms_key_uri     TEXT NOT NULL,        -- e.g. projects/.../locations/asia-south1/keyRings/.../cryptoKeys/...
    wrapped_dek     BYTEA NOT NULL,       -- 256-bit DEK wrapped by Cloud KMS KEK
    key_version     INTEGER NOT NULL DEFAULT 1,
    shredded_at     TIMESTAMPTZ NULL,     -- Non-null when crypto-shredded for right-to-erasure
    rotated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- =============================================================================
-- 3. Clients & Consent Tracking (Field-Level AES-256-GCM Ciphertext)
--    Notice: Sensitive PII stored as BYTEA (nonce || ciphertext || tag)
-- =============================================================================
CREATE TABLE clients (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    residency           residency_region NOT NULL,
    filing_court        TEXT NOT NULL,
    -- Encrypted sensitive fields (AES-256-GCM with per-client DEK)
    full_name_enc       BYTEA NOT NULL,
    contact_enc         BYTEA NOT NULL,   -- JSON {email, phone, address} encrypted
    national_id_enc     BYTEA NOT NULL,   -- Aadhaar/PAN/SSN/Passport encrypted
    -- Non-identifying operational metadata
    client_code         TEXT NOT NULL UNIQUE, -- e.g. CL-IN-00492 (safe display token)
    retention_until     TIMESTAMPTZ NOT NULL,
    legal_hold          BOOLEAN NOT NULL DEFAULT FALSE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    FOREIGN KEY (id) REFERENCES client_encryption_keys(client_id)
);

CREATE TABLE consent_records (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    client_id           UUID NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    regulation          TEXT NOT NULL,    -- 'DPDP_2023' | 'GDPR' | 'US_STATE_BAR'
    purpose             TEXT NOT NULL,    -- 'legal_representation' | 'ai_summarization'
    granted             BOOLEAN NOT NULL,
    granted_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    withdrawn_at        TIMESTAMPTZ NULL,
    consent_proof_hash  TEXT NOT NULL
);

-- =============================================================================
-- 4. Advisor-Client Assignments (RBAC Enforcement Source of Truth)
-- =============================================================================
CREATE TABLE advisor_client_assignments (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    advisor_id      UUID NOT NULL REFERENCES users(id),
    client_id       UUID NOT NULL REFERENCES clients(id),
    assigned_by     UUID NOT NULL REFERENCES users(id),
    assigned_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at      TIMESTAMPTZ NULL,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE (advisor_id, client_id)
);

-- =============================================================================
-- 5. Client Past Cases, Consultations & Encrypted Documents
-- =============================================================================
CREATE TABLE client_cases (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    client_id           UUID NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    residency           residency_region NOT NULL,
    case_number_mask    TEXT NOT NULL,    -- e.g. "CIV-2022-***89"
    case_type           TEXT NOT NULL,    -- 'Contract Dispute' | 'Employment' | 'IP' | etc.
    court_name          TEXT NOT NULL,
    jurisdiction        TEXT NOT NULL,
    filed_date          DATE NOT NULL,
    closed_date         DATE NULL,
    status              case_status NOT NULL,
    outcome_category    TEXT NOT NULL,    -- 'Settled' | 'Dismissed' | 'Judgment for Client' | etc.
    -- Encrypted narrative fields
    case_title_enc      BYTEA NOT NULL,
    case_notes_enc      BYTEA NOT NULL,
    outcome_detail_enc  BYTEA NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE consultations (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    client_id           UUID NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    case_id             UUID NULL REFERENCES client_cases(id) ON DELETE SET NULL,
    advisor_id          UUID NOT NULL REFERENCES users(id),
    consulted_at        TIMESTAMPTZ NOT NULL,
    duration_minutes    INTEGER NOT NULL,
    -- Encrypted summary & advice notes
    notes_enc           BYTEA NOT NULL,
    advice_given_enc    BYTEA NOT NULL
);

CREATE TABLE client_documents (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    client_id           UUID NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    case_id             UUID NOT NULL REFERENCES client_cases(id) ON DELETE CASCADE,
    residency           residency_region NOT NULL,
    doc_type            TEXT NOT NULL,    -- 'Pleading' | 'Order' | 'Contract' | 'Evidence'
    title_enc           BYTEA NOT NULL,
    gcs_bucket          TEXT NOT NULL,
    gcs_object_path     TEXT NOT NULL,    -- Encrypted blob in regional GCS
    sha256_plaintext    TEXT NOT NULL,
    mime_type           TEXT NOT NULL,
    size_bytes          BIGINT NOT NULL,
    uploaded_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- =============================================================================
-- 6. Anonymized Similar Case Studies Corpus (OFF by default, NO client PII)
-- =============================================================================
CREATE TABLE case_studies (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_type         corpus_source_type NOT NULL,
    jurisdiction        TEXT NOT NULL,
    court               TEXT NOT NULL,
    decision_year       INTEGER NOT NULL CHECK (decision_year BETWEEN 1900 AND 2100),
    case_type           TEXT NOT NULL,
    neutral_citation    TEXT NOT NULL,    -- e.g. "2023 SCC OnLine Del 4112"
    source_url          TEXT NOT NULL,
    anonymized_title    TEXT NOT NULL,    -- e.g. "Party A v. Logistics Corp B"
    anonymized_summary  TEXT NOT NULL,
    key_issues          TEXT[] NOT NULL,
    outcome             TEXT NOT NULL,
    pii_verified_clean  BOOLEAN NOT NULL DEFAULT FALSE,
    embedding           vector(768) NOT NULL, -- Vertex AI text-embedding-005
    ingested_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_clean_case_study CHECK (pii_verified_clean = TRUE)
);

CREATE INDEX idx_case_studies_embedding
    ON case_studies USING hnsw (embedding vector_cosine_ops);

-- =============================================================================
-- 7. Row-Level Security (RLS) Policies
-- =============================================================================
ALTER TABLE clients ENABLE ROW LEVEL SECURITY;
ALTER TABLE client_encryption_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE client_cases ENABLE ROW LEVEL SECURITY;
ALTER TABLE consultations ENABLE ROW LEVEL SECURITY;
ALTER TABLE client_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE consent_records ENABLE ROW LEVEL SECURITY;

-- Advisors can ONLY SELECT rows for clients actively assigned to them
-- AND matching the current request's residency region.
CREATE POLICY advisor_select_assigned_clients ON clients
    FOR SELECT TO app_advisor_ro
    USING (
        residency::text = current_setting('app.residency_region', true)
        AND EXISTS (
            SELECT 1 FROM advisor_client_assignments aca
            WHERE aca.client_id = clients.id
              AND aca.advisor_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
              AND aca.is_active = TRUE
              AND (aca.expires_at IS NULL OR aca.expires_at > NOW())
        )
    );

CREATE POLICY advisor_select_assigned_keys ON client_encryption_keys
    FOR SELECT TO app_advisor_ro
    USING (
        shredded_at IS NULL
        AND residency::text = current_setting('app.residency_region', true)
        AND EXISTS (
            SELECT 1 FROM advisor_client_assignments aca
            WHERE aca.client_id = client_encryption_keys.client_id
              AND aca.advisor_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
              AND aca.is_active = TRUE
        )
    );

CREATE POLICY advisor_select_assigned_cases ON client_cases
    FOR SELECT TO app_advisor_ro
    USING (
        residency::text = current_setting('app.residency_region', true)
        AND EXISTS (
            SELECT 1 FROM advisor_client_assignments aca
            WHERE aca.client_id = client_cases.client_id
              AND aca.advisor_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
              AND aca.is_active = TRUE
        )
    );

CREATE POLICY advisor_select_assigned_consultations ON consultations
    FOR SELECT TO app_advisor_ro
    USING (
        EXISTS (
            SELECT 1 FROM advisor_client_assignments aca
            WHERE aca.client_id = consultations.client_id
              AND aca.advisor_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
              AND aca.is_active = TRUE
        )
    );

CREATE POLICY advisor_select_assigned_documents ON client_documents
    FOR SELECT TO app_advisor_ro
    USING (
        residency::text = current_setting('app.residency_region', true)
        AND EXISTS (
            SELECT 1 FROM advisor_client_assignments aca
            WHERE aca.client_id = client_documents.client_id
              AND aca.advisor_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
              AND aca.is_active = TRUE
        )
    );

CREATE POLICY advisor_select_consent ON consent_records
    FOR SELECT TO app_advisor_ro
    USING (
        EXISTS (
            SELECT 1 FROM advisor_client_assignments aca
            WHERE aca.client_id = consent_records.client_id
              AND aca.advisor_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
              AND aca.is_active = TRUE
        )
    );

-- Phase 2 Client Portal Policy (when app.current_role = 'client')
CREATE POLICY client_select_self ON clients
    FOR SELECT TO app_advisor_ro
    USING (
        current_setting('app.current_role', true) = 'client'
        AND id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
    );

-- =============================================================================
-- 8. Explicit Table Grants (Least Privilege)
-- =============================================================================
-- Advisors: STRICTLY SELECT ONLY on client history and anonymized case studies
GRANT SELECT ON clients, client_encryption_keys, client_cases, consultations,
                client_documents, consent_records, advisor_client_assignments,
                case_studies, users, user_devices TO app_advisor_ro;

-- Admins: manage users, assignments, and read audit logs.
-- ZERO access to encrypted client payloads, keys, cases, consultations, or documents!
GRANT SELECT, INSERT, UPDATE ON users, user_devices, advisor_client_assignments TO app_admin_meta;
GRANT SELECT (id, client_code, residency, filing_court, retention_until, legal_hold, created_at)
    ON clients TO app_admin_meta;
GRANT SELECT (client_id, residency, shredded_at, rotated_at)
    ON client_encryption_keys TO app_admin_meta;
-- Explicitly revoke any column-level accidents
REVOKE ALL ON client_cases, consultations, client_documents FROM app_admin_meta;

-- Ingestion worker role (used ONLY by controlled onboarding/pipeline service)
GRANT SELECT, INSERT, UPDATE ON clients, client_encryption_keys, client_cases,
                               consultations, client_documents, consent_records,
                               case_studies TO app_ingest_rw;
