# 4. Phased Implementation Plan

## Phase 1: MVP — Zero-Trust Read-Only Client History & Grounded AI Summary (Weeks 1–4)
1. **Infrastructure & Residency Baseline**: Provision regional GCP Cloud SQL (PostgreSQL 16 + `pgvector`), Cloud KMS 90-day rotating KEKs, GCS CMEK buckets, and WORM audit buckets via Terraform (`infra/terraform/`).
2. **Database Roles & RLS**: Apply migrations `001`, `002`, `003` creating `app_advisor_ro`, `app_admin_meta`, `app_audit_writer`, and Row-Level Security policies.
3. **Auth, Envelope Crypto & Read-Only History API**:
   - Configure GCP Identity Platform OIDC with mandatory TOTP/WebAuthn MFA (`amr` check) and 15-min idle / 8-hr absolute timeouts.
   - Implement `EnvelopeEncryptionService` (per-client AES-256-GCM DEKs wrapped by Cloud KMS) and single-document GCS view proxy.
   - Build React UI with diagonal watermarking, masked PII with audited reveal, and copy/print/bulk-export blocks.
4. **Grounded RAG Summary & Q&A**: Integrate PII redaction (`anonymize_text`) + regional Vertex AI (`asia-south1`, `europe-west3`, `us-east4`) with Zero Data Retention and signed Google Cloud DPA.

## Phase 2: Opt-In Similar Case Studies Module (Weeks 5–7)
1. **Ingestion & Anonymization Pipeline**: Build connectors for public court judgments, licensed legal databases (SCC Online / Manupatra / LexisNexis / Westlaw), and anonymized internal precedents.
2. **Automated PII Scrubbing Gate**: Enforce `contains_residual_pii()` + `chk_clean_case_study` DB constraint so zero identifying client data enters `case_studies`.
3. **pgvector HNSW Search Endpoint**: Deploy `POST /cases/{case_id}/similar-cases` (OFF by default, requires explicit `opt_in=true`) returning top 5 precedents with verifiable citations and source links.

## Phase 3: Client Portal & Governance Automation (Weeks 8–10)
1. **Self-Service Client Role (`client`)**: Enable MFA login for clients restricted by PostgreSQL RLS (`client_select_self`) to view only their own case timeline and consent records.
2. **DPDP Act 2023 / GDPR Consent & Erasure Workflows**: Automate retention-window alerts, legal-hold checks, and admin-triggered crypto-shredding (`POST /admin/clients/{id}/crypto-shred`).
3. **External Penetration Test & Bar Compliance Sign-off**: Execute full security test suite, DAST/SAST in CI/CD, and third-party VAPT prior to production cutover.
