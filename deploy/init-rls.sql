-- NeuroForge OS PostgreSQL 17 Row-Level Security (NOBYPASSRLS) Tenant Isolation
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'neuroforge_app') THEN
    CREATE ROLE neuroforge_app LOGIN PASSWORD 'neuroforge-app-pw' NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
  END IF;
END
$$;

CREATE TABLE IF NOT EXISTS bci_audit_ledger (
  id BIGSERIAL PRIMARY KEY,
  tenant_id TEXT NOT NULL,
  startup_slug TEXT NOT NULL,
  domain TEXT NOT NULL,
  actor TEXT NOT NULL,
  action TEXT NOT NULL,
  payload JSONB NOT NULL,
  prev_hash TEXT NOT NULL,
  entry_hash TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE bci_audit_ledger ENABLE ROW LEVEL SECURITY;
ALTER TABLE bci_audit_ledger FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS bci_tenant_isolation ON bci_audit_ledger;
CREATE POLICY bci_tenant_isolation ON bci_audit_ledger
  USING (tenant_id = current_setting('app.current_tenant_id', true))
  WITH CHECK (tenant_id = current_setting('app.current_tenant_id', true));

GRANT SELECT, INSERT ON bci_audit_ledger TO neuroforge_app;
GRANT USAGE, SELECT ON SEQUENCE bci_audit_ledger_id_seq TO neuroforge_app;
