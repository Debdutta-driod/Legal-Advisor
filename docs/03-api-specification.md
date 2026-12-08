# 3. API Specification (REST + JSON, TLS 1.3 + OIDC MFA)

Base URL: `https://api.lexvault.example/api/v1`  
Required Headers on all authenticated calls:
- `Authorization: Bearer <OIDC_JWT_WITH_MFA_AMR>`
- `X-Device-Id: <client-device-identifier>`

## Endpoints Summary

| Method & Path | Allowed Roles | Purpose | Latency SLA |
|---|---|---|---|
| `GET /auth/session` | `advisor`, `admin`, `client` | Verify MFA session, residency, device fingerprint | `< 300ms` |
| `POST /auth/logout` | `advisor`, `admin`, `client` | Revoke active session token | `< 300ms` |
| `GET /clients/{client_id}/history` | `advisor` (assigned), `client` (self) | Read-only searchable/filterable timeline | `< 3s` |
| `GET /clients/{client_id}/reveal?field=` | `advisor` (assigned) | Audited single-field PII unmask (`full_name`, `contact`, `national_id`) | `< 1s` |
| `GET /clients/{client_id}/documents/{doc_id}/view` | `advisor` (assigned) | Single-document decrypted inline stream (no bulk export) | `< 3s` |
| `GET/POST /clients/{client_id}/export` | *Blocked (`403`)* | Explicitly denies and audit-logs bulk export attempts | Immediate |
| `POST /cases/{case_id}/similar-cases` | `advisor` (assigned) | **OFF by default** (`opt_in: true` required). Top 5 anonymized precedents | `< 8s` |
| `POST /clients/{client_id}/ai/summary` | `advisor` (assigned) | Grounded RAG summary / Q&A over shown history via regional Vertex AI ZDR | `< 8s` |
| `POST /admin/assignments` | `admin` | Assign/expire advisor access to a client in same region | `< 1s` |
| `POST /admin/clients/{client_id}/crypto-shred` | `admin` | Crypto-shred client DEK (blocked if `legal_hold=true`) | `< 1s` |
| `GET /admin/audit-logs` | `admin` | Read regional hash-chained immutable audit logs | `< 2s` |

## Example Request / Response Payloads

### `GET /api/v1/clients/{client_id}/history?case_type=Contract+Dispute&status=settled`
**Response (`200 OK`)**:
```json
{
  "client": {
    "client_id": "00000000-0000-0000-0000-000000000101",
    "client_code": "CL-IN-00101",
    "residency": "IN",
    "filing_court": "High Court of Delhi",
    "full_name_masked": "********hta",
    "contact_masked": "*********2345",
    "national_id_masked": "******234F",
    "legal_hold": false,
    "consent_active": true
  },
  "cases": [
    {
      "case_id": "00000000-0000-0000-0000-000000000201",
      "case_number_mask": "CS-2023-***42",
      "case_title": "Aarav Mehta software vendor breach of SLA",
      "case_type": "Contract Dispute",
      "court_name": "High Court of Delhi",
      "jurisdiction": "Delhi, India",
      "filed_date": "2023-04-12",
      "closed_date": "2024-01-18",
      "status": "settled",
      "outcome_category": "Settled"
    }
  ],
  "watermark_text": "CONFIDENTIAL READ-ONLY | adv1@lexvault.example | SID:8f31a92c | 2026-12-08 04:45 UTC",
  "read_only": true,
  "response_ms": 14.2
}
```

### `POST /api/v1/cases/{case_id}/similar-cases`
**Request**:
```json
{
  "opt_in": true,
  "focus_query": "liquidated damages SLA breach",
  "source_filters": ["public_judgment", "licensed_db", "anonymized_internal"]
}
```
**Response (`200 OK`)**:
```json
{
  "source_case_id": "00000000-0000-0000-0000-000000000201",
  "results": [
    {
      "case_study_id": "...",
      "anonymized_title": "Enterprise Client v. Software Vendor 1",
      "summary": "Software vendor breached SLA delivery milestones; court evaluated liquidated damages under Section 74.",
      "jurisdiction": "Delhi, India",
      "court": "High Court of Delhi",
      "year": 2023,
      "outcome": "Partial refund awarded following mediation.",
      "relevance_reason": "Matched legal domain (Contract Dispute); same jurisdiction (Delhi, India)",
      "similarity_score": 0.91,
      "source_type": "public_judgment",
      "neutral_citation": "2023 DHC 1001",
      "source_url": "https://legal-corpus.example.org/judgments/2023-dhc-1001"
    }
  ],
  "anonymized_query_used": "Contract Dispute Delhi, India [PARTY_1] software vendor breach of SLA...",
  "disclaimer": "AI output supports, but does not replace, professional legal judgment.",
  "response_ms": 18.7
}
```

### `POST /api/v1/clients/{client_id}/ai/summary`
**Request**: `{ "question": "What was the outcome of the software vendor dispute?" }`  
**Response (`200 OK`)**:
```json
{
  "summary": "...",
  "key_facts": ["..."],
  "timeline": ["..."],
  "outcome": "Outcome: Settled - Mediated settlement with 60% fee refund.",
  "relevance": "Directly grounded in retrieved client case, consultation, and document records.",
  "confidence_note": "Grounded in 3 retrieved record entries with zero external extrapolation.",
  "sources_used": [
    { "record_id": "...", "record_type": "case", "label": "CS-2023-***42 (Contract Dispute)" }
  ],
  "disclaimer": "AI output supports, but does not replace, professional legal judgment.",
  "pii_redacted_before_llm": true,
  "vertex_region": "asia-south1",
  "zero_data_retention": true,
  "response_ms": 22.1
}
```
