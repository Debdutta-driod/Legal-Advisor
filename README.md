# LexVault — Secure Legal Advisor Application

Zero-trust, read-only Legal Advisor platform built with **FastAPI (Python)**, **React + TypeScript + Tailwind**, **PostgreSQL 16 + pgvector (Row-Level Security)**, **GCP Cloud KMS Envelope Encryption**, and **In-Region Vertex AI (Zero Data Retention)** pinned by court filing jurisdiction (`IN` / `EU` / `US`).

- **Live Preview Hosting (GitHub Pages)**: https://debdutta-droid.github.io/lexvault-legal-advisor/
- **Repository**: https://github.com/Debdutta-droid/lexvault-legal-advisor

> Note: The GitHub Pages link hosts the static Read-Only Advisor UI in preview mode (with built-in sample case data and simulated PII reveal / AI summary / opt-in case-study drawer). Production backend deployment uses GCP Cloud Run + Cloud SQL + Cloud KMS via `infra/terraform/`.

## Deliverables Index
1. [Architecture & Encryption Data-Flow](file:///C:/Users/debdu/.gemini/antigravity/scratch/legal-advisor-app/docs/01-architecture-and-dataflow.md)
2. [Database Schema, RLS & Role Permissions](file:///C:/Users/debdu/.gemini/antigravity/scratch/legal-advisor-app/docs/02-database-schema.md) ([SQL Migrations](file:///C:/Users/debdu/.gemini/antigravity/scratch/legal-advisor-app/database/migrations/002_schema_and_rls.sql))
3. [API Specification](file:///C:/Users/debdu/.gemini/antigravity/scratch/legal-advisor-app/docs/03-api-specification.md)
4. [Phased Implementation Plan](file:///C:/Users/debdu/.gemini/antigravity/scratch/legal-advisor-app/docs/04-implementation-plan.md)
5. Working Code:
   - Backend API & Crypto: `backend/app/`
   - Security & Functional Tests: `backend/tests/`
   - Read-Only Watermarked UI: `frontend/src/`
   - Multi-Region GCP Terraform: `infra/terraform/`
6. [Security Checklist & Test Plan](file:///C:/Users/debdu/.gemini/antigravity/scratch/legal-advisor-app/docs/06-security-checklist-and-test-plan.md)
7. [Deployment Guide & Cost Estimate](file:///C:/Users/debdu/.gemini/antigravity/scratch/legal-advisor-app/docs/07-deployment-and-cost-estimate.md)
