# 7. Deployment Guide & Monthly Cost Estimate (GCP Multi-Region)

## Deployment Guide
1. **Provision GCP Infrastructure** (`infra/terraform/`):
   ```bash
   cd infra/terraform
   terraform init
   terraform apply -var="project_id=<YOUR_GCP_PROJECT>"
   ```
2. **Apply Database Migrations per Regional Cloud SQL Instance** (`IN`, `EU`, `US`):
   Run `001_roles_and_extensions.sql`, `002_schema_and_rls.sql`, and `003_audit_immutability.sql` via Cloud SQL Auth Proxy.
3. **Configure OIDC & Secret Manager**:
   - Enable GCP Identity Platform with mandatory TOTP/WebAuthn MFA.
   - Store `audit_hmac_secret` and `email_lookup_hmac_secret` in Secret Manager.
   - Enable **Vertex AI Zero Data Retention** and execute the **Google Cloud Data Processing Addendum (CDPA)**.
4. **CI/CD Security Gates (GitHub Actions / Cloud Build)**:
   - SAST: `bandit`, `semgrep`, `tsc --noEmit`
   - Dependency / Container Scan: `pip-audit`, `npm audit`, `trivy`
   - Automated Security Tests: `pytest` (RBAC, envelope crypto, audit chain, anonymization, RAG grounding)
   - Build & Deploy Cloud Run services pinned to `asia-south1`, `europe-west3`, and `us-east4` with VPC Direct Egress.

## Estimated Monthly GCP Cost (3 Regional Cells: IN, EU, US — MVP Scale ~50 Advisors, ~5,000 Clients)

| Service | Configuration | Est. Monthly Cost (USD) |
|---|---|---|
| **Cloud Run (Backend API)** | 3 regions, min 1 instance (low latency <3s), 2 vCPU / 2 GB | ~$180 – $240 |
| **Cloud SQL PostgreSQL 16** | 3 regional HA instances (`db-custom-2-8192`, 100 GB SSD) | ~$690 – $820 |
| **Memorystore Redis** | 3 basic 1 GB instances (rate limit & session store) | ~$105 |
| **Cloud KMS (HSM KEKs)** | 3 regional keys + 90-day versions + unwrap ops (~500k/mo) | ~$15 |
| **Cloud Storage (Docs + WORM)** | Regional CMEK + 7-year locked audit buckets (~500 GB total) | ~$25 |
| **Cloud Load Balancing + Armor** | Global HTTPS LB (TLS 1.3) + Cloud Armor WAF | ~$55 |
| **Vertex AI (Gemini + Embeddings)** | ~50k RAG summaries + 10k case-study queries/mo (ZDR) | ~$80 – $150 |
| **Total Estimated Monthly Run Rate** | **Full 3-region compliant deployment** | **~$1,150 – $1,410 / mo** |

> *Cost optimization tip for early pilot*: Deploy a single primary filing region first (e.g., `asia-south1` only) to reduce baseline infrastructure cost to **~$420 – $520 / month**, then enable `europe-west3` and `us-east4` Terraform cells as cross-border filings onboard.
