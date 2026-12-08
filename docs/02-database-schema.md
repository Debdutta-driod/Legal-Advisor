# 2. Database Schema & Role Permissions Design

The complete executable PostgreSQL 16 + `pgvector` migrations live in:
- [001_roles_and_extensions.sql](file:///C:/Users/debdu/.gemini/antigravity/scratch/legal-advisor-app/database/migrations/001_roles_and_extensions.sql)
- [002_schema_and_rls.sql](file:///C:/Users/debdu/.gemini/antigravity/scratch/legal-advisor-app/database/migrations/002_schema_and_rls.sql)
- [003_audit_immutability.sql](file:///C:/Users/debdu/.gemini/antigravity/scratch/legal-advisor-app/database/migrations/003_audit_immutability.sql)

## Key Security Properties
1. **Four Separated PostgreSQL Roles**:
   - `app_advisor_ro`: Has **ONLY `SELECT`** on `clients`, `client_encryption_keys`, `client_cases`, `consultations`, `client_documents`, `consent_records`, and `case_studies`. Any attempted `INSERT`/`UPDATE`/`DELETE` fails natively at PostgreSQL privilege check.
   - `app_admin_meta`: Can manage `users`, `user_devices`, and `advisor_client_assignments`, and read `audit_logs`. Has **column-restricted** `SELECT` on `clients` (`client_code`, `residency`, `retention_until`, `legal_hold`) and **ZERO access** to `full_name_enc`, `contact_enc`, `national_id_enc`, `client_cases`, `consultations`, `client_documents`, or `wrapped_dek`.
   - `app_audit_writer`: Append-only `INSERT` on `audit_logs`, reinforced by `BEFORE UPDATE` and `BEFORE DELETE` triggers that raise an exception even for super-privileged mistakes.
   - `app_ingest_rw`: Isolated to controlled data-ingestion/crypto-shredding workers, never used by advisor API web requests.
2. **PostgreSQL Row-Level Security (RLS)**:
   - Every advisor query opens a transaction and executes `SET LOCAL app.current_user_id`, `SET LOCAL app.current_role`, and `SET LOCAL app.residency_region`.
   - RLS enforces `EXISTS (SELECT 1 FROM advisor_client_assignments ... WHERE is_active = TRUE)` **and** `residency = current_setting('app.residency_region')`.
3. **Crypto-Shredding Support (DPDP Act 2023 / GDPR Art. 17)**:
   - Each client has a dedicated 256-bit DEK in `client_encryption_keys` wrapped by the regional Cloud KMS KEK. Setting `shredded_at` and wiping `wrapped_dek` renders all historical field ciphertexts and GCS document blobs permanently unreadable while preserving non-identifying audit integrity.
