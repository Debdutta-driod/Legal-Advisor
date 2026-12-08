# 1. System Architecture & Data-Flow Diagrams

## Architectural Principles
- **Jurisdiction-Pinned Multi-Region Cells**: Because data residency is governed by the court where the user intends to file (`IN` -> `asia-south1`, `EU` -> `europe-west3`, `US` -> `us-east4`), client PII, case records, GCS buckets, Cloud KMS key rings, Cloud SQL instances, and Vertex AI inference are pinned inside the matching regional cell. No cross-region replication of decrypted PII occurs.
- **Zero-Trust Read-Only Enforcement**: Legal Advisors receive read-only access enforced at **three layers**: (1) UI guardrails (watermarking, masked PII, no bulk export), (2) FastAPI RBAC + HTTP method restrictions, and (3) PostgreSQL `app_advisor_ro` role with Row-Level Security (RLS).
- **Split-Key Separation of Duties**: Admins manage advisors, client assignments, retention policies, and audit logs, but are blocked from Cloud KMS `decrypt` permissions and `app_advisor_ro` data views—preventing insider plaintext access.

## System Architecture Diagram (GCP Multi-Region)

```mermaid
flowchart TB
    subgraph ClientSide["Advisor / Admin Browser (React + TS + Tailwind)"]
        UI["Read-Only UI + Dynamic Watermark + Copy Guard"]
    end

    subgraph Edge["GCP Global Edge & Identity"]
        LB["Cloud Load Balancing (TLS 1.3 Restricted Policy) + Cloud Armor WAF"]
        IdP["GCP Identity Platform / OIDC + Mandatory MFA (TOTP/WebAuthn)"]
    end

    subgraph RegionalCell["Regional Residency Cell (e.g. asia-south1 / europe-west3 / us-east4)"]
        API["FastAPI Backend (Cloud Run, VPC Direct Egress)"]
        Redis["Memorystore Redis (Rate Limiter & Session/Device Revocation)"]
        KMS["Cloud KMS (Regional KEK, 90-day Auto Rotation)"]
        
        subgraph DB["Cloud SQL PostgreSQL 16 + pgvector (TLS 1.3)"]
            PII["Encrypted Client/Case Tables (RLS + app_advisor_ro SELECT-only)"]
            VEC["Anonymized Case Studies + Embeddings (pgvector HNSW)"]
            AUD["Append-Only Hash-Chained Audit Log"]
        end

        GCS_DOCS["GCS Client Docs (CMEK + Per-Client DEK Envelope)"]
        GCS_WORM["GCS Immutable Audit Archive (Retention Bucket Lock)"]
        VERTEX["Vertex AI Regional Endpoint (Gemini + Text Embeddings, VPC-SC, ZDR + DPA)"]
    end

    UI -->|"TLS 1.3 + OIDC JWT"| LB
    UI <-->|"OIDC + MFA Auth Code + PKCE"| IdP
    LB --> API
    API --> Redis
    API -->|"Unwrap Client DEK"| KMS
    API -->|"SET app.current_user_id / role"| DB
    API -->|"Single-Doc Decrypted Stream"| GCS_DOCS
    API -->|"PII-Redacted Prompt (ZDR)"| VERTEX
    AUD -->|"Hourly Log Sink"| GCS_WORM
```

## Encryption & Decryption Data-Flow Diagram

```mermaid
sequenceDiagram
    autonumber
    actor Advisor as Legal Advisor (MFA Verified)
    participant API as FastAPI Backend (Cloud Run)
    participant KMS as Regional Cloud KMS (KEK)
    participant DB as Regional Cloud SQL (app_advisor_ro + RLS)
    participant GCS as Regional GCS (Client Docs)
    participant Redact as PII Scrubber (In-Memory)
    participant LLM as Regional Vertex AI (ZDR + DPA)

    Note over Advisor,LLM: Flow A: Read-Only Client History Lookup (< 3s)
    Advisor->>API: GET /api/v1/clients/{id}/history (JWT + Device Header + TLS 1.3)
    API->>API: Verify OIDC JWT, MFA 'amr', Session Timeout, Rate Limit
    API->>DB: BEGIN; SET LOCAL app.current_user_id, app.current_role, app.region
    DB-->>API: RLS checks advisor_client_assignments -> returns ciphertext + wrapped_dek
    API->>KMS: Decrypt(wrapped_dek, aad=client_id+region)
    KMS-->>API: Plaintext 256-bit Client DEK (in-memory only, zero disk write)
    API->>API: AES-256-GCM Decrypt fields (name, notes, consultation text)
    API->>DB: INSERT INTO audit_logs (hash-chained entry, separate connection)
    API-->>Advisor: Masked/Watermarked JSON (plaintext DEK zeroed from RAM)

    Note over Advisor,LLM: Flow B: RAG History Summary (< 8s)
    Advisor->>API: POST /api/v1/clients/{id}/ai/summary
    API->>DB: Fetch assigned client history + decrypt in-memory via Client DEK
    API->>Redact: Scrub names, IDs, contacts, exact DOB -> [CLIENT_1], [ID_REDACTED]
    Redact-->>API: Pseudonymized factual timeline + record IDs
    API->>LLM: Prompt (System Grounding Rules + Redacted Context) via Private VPC-SC
    LLM-->>API: Structured JSON (Summary, Key Facts, Timeline, Outcome, Sources)
    API-->>Advisor: Grounded Response + Confidence Note + Legal Disclaimer

    Note over Advisor,LLM: Flow C: Similar Case Studies (OFF by default, Explicit Trigger)
    Advisor->>API: POST /api/v1/cases/{case_id}/similar-cases (opt_in=true)
    API->>Redact: Strip ALL client identifiers -> extract abstract legal issues & court
    API->>LLM: Embed abstract query vector (no PII)
    API->>DB: pgvector cosine search on anonymized case_studies (public/licensed/internal)
    DB-->>API: Top 5 pre-anonymized judgments + citations + source URLs
    API-->>Advisor: Top 5 Case Studies + Relevance Reason + Verifiable Citations
```
