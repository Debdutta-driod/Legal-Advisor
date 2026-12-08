-- Migration 001: Database Roles, Extensions, and Least-Privilege Baseline
-- Executed by migration owner (`postgres` / `app_migrator`) ONLY during provisioning.

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Least-Privilege Roles
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_advisor_ro') THEN
        CREATE ROLE app_advisor_ro NOLOGIN NOINHERIT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_admin_meta') THEN
        CREATE ROLE app_admin_meta NOLOGIN NOINHERIT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_ingest_rw') THEN
        CREATE ROLE app_ingest_rw NOLOGIN NOINHERIT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_audit_writer') THEN
        CREATE ROLE app_audit_writer NOLOGIN NOINHERIT;
    END IF;
END $$;

-- Lock down public schema defaults
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO app_advisor_ro, app_admin_meta, app_ingest_rw, app_audit_writer;
