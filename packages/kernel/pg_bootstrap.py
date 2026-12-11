"""PostgreSQL 17 NOBYPASSRLS multi-tenant bootstrap migration & DDL invariant verifier.

Zero-external-dependency Python 3 stdlib module unifying the production DDL for:
- ``sf_app_role`` (NOSUPERUSER NOBYPASSRLS runtime role)
- ``audit_ledger`` (tamper-evident SHA-256 hash-chained ledger)
- ``tenants`` (tenant registry & SHA-256 hashed API keys)
- ``tenant_entitlements`` (plan quotas & Stripe subscription state)
- ``async_jobs`` (multi-tenant async job queue with ``FOR UPDATE SKIP LOCKED``)
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

PG17_TABLES: Tuple[str, ...] = (
    "audit_ledger",
    "tenants",
    "tenant_entitlements",
    "async_jobs",
)

PG17_ASYNC_JOBS_CLAIM_SQL: str = """
WITH next_job AS (
    SELECT job_id
    FROM async_jobs
    WHERE status = 'queued'
    ORDER BY created_at ASC
    FOR UPDATE SKIP LOCKED
    LIMIT 1
)
UPDATE async_jobs AS q
SET status = 'running',
    updated_at = EXTRACT(EPOCH FROM NOW())
FROM next_job
WHERE q.job_id = next_job.job_id
RETURNING q.job_id, q.tenant_id, q.domain, q.job_type, q.status,
          q.idempotency_key, q.progress_pct, q.progress_message,
          q.payload_json, q.result_json, q.error_text,
          q.created_at, q.updated_at;
""".strip()

_PG17_MIGRATION_SQL: str = """-- Startup Factory PostgreSQL 17 Idempotent Multi-Tenant Bootstrap Migration
-- Enforces NOBYPASSRLS runtime role (sf_app_role) + ENABLE/FORCE ROW LEVEL SECURITY
-- bound to transaction-local `SET LOCAL app.tenant_id`.

DO $$
DECLARE
    v_app_pw TEXT := COALESCE(
        NULLIF(current_setting('app.sf_app_password', true), ''),
        'sf_app_dev_pass'
    );
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'sf_app_role') THEN
        EXECUTE format(
            'CREATE ROLE sf_app_role LOGIN PASSWORD %L NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE NOREPLICATION',
            v_app_pw
        );
    ELSE
        EXECUTE format(
            'ALTER ROLE sf_app_role LOGIN PASSWORD %L NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE NOREPLICATION',
            v_app_pw
        );
    END IF;
END $$;

REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO sf_app_role;

-- ---------------------------------------------------------------------------
-- 1. audit_ledger: Tamper-evident SHA-256 hash-chained audit & provenance log
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS audit_ledger (
    seq BIGSERIAL PRIMARY KEY,
    timestamp DOUBLE PRECISION NOT NULL,
    tenant_id TEXT NOT NULL,
    domain TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    resource_id TEXT NOT NULL,
    payload_json JSONB NOT NULL,
    prev_hash CHAR(64) NOT NULL,
    entry_hash CHAR(64) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_ledger_tenant_seq
    ON audit_ledger (tenant_id, seq DESC);

ALTER TABLE audit_ledger ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_ledger FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS audit_ledger_tenant_isolation ON audit_ledger;
CREATE POLICY audit_ledger_tenant_isolation ON audit_ledger
    USING (tenant_id = current_setting('app.tenant_id', true))
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true));

-- ---------------------------------------------------------------------------
-- 2. tenants: Self-serve tenant onboarding & SHA-256 hashed API key registry
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tenants (
    tenant_id TEXT PRIMARY KEY,
    org_name TEXT NOT NULL,
    email TEXT NOT NULL,
    plan TEXT NOT NULL,
    role TEXT NOT NULL,
    api_key_hash TEXT NOT NULL UNIQUE,
    api_key_prefix TEXT NOT NULL,
    created_at DOUBLE PRECISION NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_tenants_created_at
    ON tenants (created_at DESC, tenant_id ASC);

ALTER TABLE tenants ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenants FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenants_tenant_isolation ON tenants;
CREATE POLICY tenants_tenant_isolation ON tenants
    USING (tenant_id = current_setting('app.tenant_id', true))
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true));

-- ---------------------------------------------------------------------------
-- 3. tenant_entitlements: Plan quotas & Stripe subscription entitlement state
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tenant_entitlements (
    tenant_id TEXT PRIMARY KEY,
    plan TEXT NOT NULL DEFAULT 'pilot',
    monthly_event_quota BIGINT,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    stripe_customer_id TEXT,
    stripe_subscription_id TEXT,
    last_event_id TEXT,
    created_at DOUBLE PRECISION NOT NULL,
    updated_at DOUBLE PRECISION NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_tenant_entitlements_customer
    ON tenant_entitlements (stripe_customer_id);

CREATE INDEX IF NOT EXISTS idx_tenant_entitlements_subscription
    ON tenant_entitlements (stripe_subscription_id);

ALTER TABLE tenant_entitlements ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_entitlements FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_entitlements_isolation ON tenant_entitlements;
CREATE POLICY tenant_entitlements_isolation ON tenant_entitlements
    USING (tenant_id = current_setting('app.tenant_id', true))
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true));

-- ---------------------------------------------------------------------------
-- 4. async_jobs: Multi-tenant async job queue with FOR UPDATE SKIP LOCKED
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS async_jobs (
    job_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    domain TEXT NOT NULL DEFAULT 'default',
    job_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued',
    idempotency_key TEXT,
    progress_pct DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    progress_message TEXT NOT NULL DEFAULT '',
    payload_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    result_json JSONB,
    error_text TEXT,
    created_at DOUBLE PRECISION NOT NULL,
    updated_at DOUBLE PRECISION NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_async_jobs_claim
    ON async_jobs (status, created_at ASC)
    WHERE status = 'queued';

CREATE INDEX IF NOT EXISTS idx_async_jobs_tenant_time
    ON async_jobs (tenant_id, created_at DESC);

ALTER TABLE async_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE async_jobs FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS async_jobs_tenant_isolation ON async_jobs;
CREATE POLICY async_jobs_tenant_isolation ON async_jobs
    USING (tenant_id = current_setting('app.tenant_id', true))
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true));

CREATE OR REPLACE FUNCTION claim_next_async_job()
RETURNS SETOF async_jobs
LANGUAGE sql
AS $$
    WITH next_job AS (
        SELECT job_id
        FROM async_jobs
        WHERE status = 'queued'
        ORDER BY created_at ASC
        FOR UPDATE SKIP LOCKED
        LIMIT 1
    )
    UPDATE async_jobs AS q
    SET status = 'running',
        updated_at = EXTRACT(EPOCH FROM NOW())
    FROM next_job
    WHERE q.job_id = next_job.job_id
    RETURNING q.*;
$$;

-- ---------------------------------------------------------------------------
-- 5. Least-privilege DML grants to sf_app_role
-- ---------------------------------------------------------------------------
GRANT SELECT, INSERT ON audit_ledger TO sf_app_role;
GRANT USAGE, SELECT ON SEQUENCE audit_ledger_seq_seq TO sf_app_role;

GRANT SELECT, INSERT, UPDATE ON tenants TO sf_app_role;
GRANT SELECT, INSERT, UPDATE ON tenant_entitlements TO sf_app_role;
GRANT SELECT, INSERT, UPDATE ON async_jobs TO sf_app_role;
GRANT EXECUTE ON FUNCTION claim_next_async_job() TO sf_app_role;
"""


def render_pg17_migration_sql() -> str:
    """Return the idempotent PostgreSQL 17 multi-tenant bootstrap migration script."""
    return _PG17_MIGRATION_SQL


def verify_pg17_ddl_invariants(sql: str) -> Dict[str, Any]:
    """Deterministically verify mandatory PG17 multi-tenant security invariants in DDL."""
    text = str(sql or "")
    norm = re.sub(r"\s+", " ", text).strip()

    checks: Dict[str, bool] = {
        "sf_app_role": bool(re.search(r"\bsf_app_role\b", norm)),
        "NOBYPASSRLS": bool(re.search(r"\bNOBYPASSRLS\b", norm, flags=re.IGNORECASE)),
        "ENABLE ROW LEVEL SECURITY": bool(
            re.search(r"\bENABLE\s+ROW\s+LEVEL\s+SECURITY\b", norm, flags=re.IGNORECASE)
        ),
        "FORCE ROW LEVEL SECURITY": bool(
            re.search(r"\bFORCE\s+ROW\s+LEVEL\s+SECURITY\b", norm, flags=re.IGNORECASE)
        ),
        "current_setting('app.tenant_id', true)": bool(
            re.search(
                r"current_setting\s*\(\s*'app\.tenant_id'\s*,\s*true\s*\)",
                norm,
                flags=re.IGNORECASE,
            )
        ),
        "FOR UPDATE SKIP LOCKED": bool(
            re.search(r"\bFOR\s+UPDATE\s+SKIP\s+LOCKED\b", norm, flags=re.IGNORECASE)
        ),
    }

    for table in PG17_TABLES:
        tbl_re = re.escape(table)
        checks[f"table:{table}"] = bool(
            re.search(rf"\bCREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?{tbl_re}\b", norm, flags=re.IGNORECASE)
        )
        checks[f"enable_rls:{table}"] = bool(
            re.search(
                rf"\bALTER\s+TABLE\s+{tbl_re}\s+ENABLE\s+ROW\s+LEVEL\s+SECURITY\b",
                norm,
                flags=re.IGNORECASE,
            )
        )
        checks[f"force_rls:{table}"] = bool(
            re.search(
                rf"\bALTER\s+TABLE\s+{tbl_re}\s+FORCE\s+ROW\s+LEVEL\s+SECURITY\b",
                norm,
                flags=re.IGNORECASE,
            )
        )
        checks[f"policy:{table}"] = bool(
            re.search(
                rf"\bCREATE\s+POLICY\s+\w+\s+ON\s+{tbl_re}\b[^;]*?"
                rf"USING\s*\(\s*tenant_id\s*=\s*current_setting\s*\(\s*'app\.tenant_id'\s*,\s*true\s*\)\s*\)",
                norm,
                flags=re.IGNORECASE,
            )
        )

    missing: List[str] = [name for name, passed in checks.items() if not passed]
    return {
        "valid": len(missing) == 0,
        "checks": checks,
        "missing": missing,
    }


__all__ = [
    "PG17_ASYNC_JOBS_CLAIM_SQL",
    "PG17_TABLES",
    "render_pg17_migration_sql",
    "verify_pg17_ddl_invariants",
]
