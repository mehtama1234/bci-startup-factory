-- NeuroForge OS v4.0 Idempotent PostgreSQL Multi-Tenant Schema with Row-Level Security (RLS)
CREATE TABLE IF NOT EXISTS nf_projects (
    project_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    owner_actor TEXT NOT NULL,
    name TEXT NOT NULL,
    modality TEXT NOT NULL,
    indication TEXT NOT NULL,
    channels INTEGER NOT NULL DEFAULT 64,
    spec_json TEXT NOT NULL DEFAULT '{}',
    created_at DOUBLE PRECISION NOT NULL,
    updated_at DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS nf_project_runs (
    run_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES nf_projects(project_id) ON DELETE CASCADE,
    tenant_id TEXT NOT NULL,
    actor TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    arguments_json TEXT NOT NULL,
    result_json TEXT NOT NULL,
    passed BOOLEAN NOT NULL,
    receipt_sha256 TEXT NOT NULL,
    created_at DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS nf_usage_events (
    event_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    actor TEXT NOT NULL,
    event_type TEXT NOT NULL,
    units INTEGER NOT NULL DEFAULT 1,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS nf_revoked_tokens (
    jti TEXT PRIMARY KEY,
    revoked_at DOUBLE PRECISION NOT NULL
);

ALTER TABLE nf_projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE nf_project_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE nf_usage_events ENABLE ROW LEVEL SECURITY;
