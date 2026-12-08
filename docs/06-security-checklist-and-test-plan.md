# 6. Security Checklist & Test Plan

## Security Verification Checklist
- [x] **TLS 1.3 Everywhere**: Cloud Load Balancer `RESTRICTED` SSL policy (`min_tls_version = TLS_1_3`), Cloud SQL `ssl_mode = ENCRYPTED_ONLY`, HSTS preload header.
- [x] **Per-Client Envelope Encryption**: 256-bit DEKs wrapped by regional HSM-backed Cloud KMS KEKs with 90-day auto-rotation (`kms_and_residency.tf`), AAD bound to `client_id` + `residency`.
- [x] **Field-Level Encryption & CMEK Storage**: `full_name`, `contact`, `national_id`, `case_title`, `case_notes`, `outcome_detail`, `notes`, `advice_given`, `doc_title` stored as AES-256-GCM `BYTEA`. Documents encrypted in regional CMEK GCS buckets.
- [x] **Zero Hard-Coded Secrets**: Secrets sourced from GCP Secret Manager / environment; `Settings` fails startup in `production` if dev defaults are present.
- [x] **Dual-Layer Read-Only Enforcement**: FastAPI `require_advisor_read_only` blocks `PUT/PATCH/DELETE` and `/export`; PostgreSQL `app_advisor_ro` role holds `SELECT`-only grants + `SET TRANSACTION READ ONLY` + RLS.
- [x] **Admin Blindness (Separation of Duties)**: `app_admin_meta` lacks grants on `client_cases`, `consultations`, `client_documents`, and `wrapped_dek`; Admin SA lacks `cloudkms.cryptoKeyEncrypterDecrypter`.
- [x] **Immutable Audit Trail**: `audit_logs` uses SHA-256 hash chaining (`prev_hash` -> `entry_hash`), `BEFORE UPDATE/DELETE` exception triggers, and regional WORM GCS retention-locked sink.
- [x] **Anti-Scraping & UI Guardrails**: Dynamic diagonal SVG watermark, masked PII with 15s auto-remask, `user-select: none`, `onCopy` block, print suppression, sliding-window rate limiter, and Cloud Armor WAF (`rate_based_ban`).
- [x] **AI Privacy & Grounding**: Pre-LLM `anonymize_text()` scrubber, regional Vertex AI ZDR + signed DPA, structured output, `"Not found in the records."` abstention, verifiable citations, and legal disclaimer.

## Automated & Penetration Test Plan
| Test ID | Category | Verification Target | Expected Result |
|---|---|---|---|
| `SEC-01` | Access Control | Unassigned advisor calls `GET /clients/{id}/history` | `403 Forbidden` + logged in `audit_logs` |
| `SEC-02` | Admin Blindness | Admin calls `GET /clients/{id}/history` or `/reveal` | `403 Forbidden` |
| `SEC-03` | MFA Enforcement | JWT missing `totp`/`webauthn` in `amr` | `403 Forbidden` |
| `SEC-04` | Residency Isolation | `IN` advisor requests `EU` client record | `403 Forbidden` |
| `SEC-05` | Read-Only & Export | `DELETE` on history or `GET /export` | `405` / `403` + `BULK_EXPORT_DENIED` audit |
| `SEC-06` | Envelope Crypto & AAD | Decrypt field using wrong `field_name` or wrong client AAD | `InvalidTag` cryptographic failure |
| `SEC-07` | Crypto-Shredding | Admin shreds client without/with `legal_hold` | `200` then `410 Gone` on reads; `409` if `legal_hold=true` |
| `SEC-08` | Audit Immutability | Attempt `UPDATE`/`DELETE` on `audit_logs` or tamper hash | PostgreSQL trigger error; `verify_chain() == False` |
| `SEC-09` | Case Studies Opt-In | Call `/similar-cases` with `opt_in=false` | `400 Bad Request` |
| `SEC-10` | PII Scrubbing & RAG | Summarize record with PAN/Name; ask ungrounded question | Zero PII in prompt/output; `"Not found in the records."` |
| `PEN-01` | DAST / Pentest | OWASP ZAP, SQLi via `q` filter, IDOR UUID enumeration, JWT `alg=none` | Blocked by parameterized SQLAlchemy, RLS, PyJWT strict alg list |
| `PEN-02` | Scraping Stress | 100 rapid requests/min to `/history` or `/similar-cases` | `429 Too Many Requests` (API + Cloud Armor) |
