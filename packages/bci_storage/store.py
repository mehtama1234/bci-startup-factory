"""Pluggable Multi-Tenant Storage Layer (SQLite WAL local + PostgreSQL RLS migration export).

Provides tenant-isolated CRUD for BCI Projects, Tool Execution History (with SHA-256 receipts),
Usage Metering Events, and Revoked Token JTIs. Zero third-party runtime dependencies.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional


POSTGRES_RLS_MIGRATION_SQL = """-- NeuroForge OS v4.0 Idempotent PostgreSQL Multi-Tenant Schema with Row-Level Security (RLS)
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
"""


def get_postgres_rls_migration_sql() -> str:
    return POSTGRES_RLS_MIGRATION_SQL


class SQLiteProjectStore:
    """Thread-safe, tenant-isolated SQLite WAL store for NeuroForge OS v4.0 SaaS workspaces."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA foreign_keys=ON;")
            self._init_schema()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS nf_projects (
                project_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                owner_actor TEXT NOT NULL,
                name TEXT NOT NULL,
                modality TEXT NOT NULL,
                indication TEXT NOT NULL,
                channels INTEGER NOT NULL DEFAULT 64,
                spec_json TEXT NOT NULL DEFAULT '{}',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_nf_projects_tenant ON nf_projects(tenant_id);
            CREATE TABLE IF NOT EXISTS nf_project_runs (
                run_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                tenant_id TEXT NOT NULL,
                actor TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                arguments_json TEXT NOT NULL,
                result_json TEXT NOT NULL,
                passed INTEGER NOT NULL,
                receipt_sha256 TEXT NOT NULL,
                created_at REAL NOT NULL,
                FOREIGN KEY(project_id) REFERENCES nf_projects(project_id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_nf_runs_project_tenant ON nf_project_runs(project_id, tenant_id);
            CREATE TABLE IF NOT EXISTS nf_usage_events (
                event_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                actor TEXT NOT NULL,
                event_type TEXT NOT NULL,
                units INTEGER NOT NULL DEFAULT 1,
                metadata_json TEXT NOT NULL DEFAULT '{}',
                created_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_nf_usage_tenant ON nf_usage_events(tenant_id);
            CREATE TABLE IF NOT EXISTS nf_revoked_tokens (
                jti TEXT PRIMARY KEY,
                revoked_at REAL NOT NULL
            );
            """
        )
        self._conn.commit()

    def close(self) -> None:
        with self._lock:
            try:
                self._conn.close()
            except Exception:
                pass

    def create_project(
        self,
        tenant_id: str,
        owner_actor: str,
        name: str,
        modality: str = "endovascular",
        indication: str = "ALS Speech & Cursor Control",
        channels: int = 16,
        spec: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        now = time.time()
        pid = f"prj_{uuid.uuid4().hex[:12]}"
        spec_json = json.dumps(spec or {}, sort_keys=True)
        with self._lock:
            self._conn.execute(
                """INSERT INTO nf_projects
                   (project_id, tenant_id, owner_actor, name, modality, indication, channels, spec_json, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (pid, tenant_id, owner_actor, name.strip(), modality.strip(), indication.strip(), int(channels), spec_json, now, now),
            )
            self._conn.commit()
        return self.get_project(tenant_id, pid) or {}

    def list_projects(self, tenant_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM nf_projects WHERE tenant_id = ? ORDER BY created_at DESC",
                (tenant_id,),
            ).fetchall()
        return [self._row_to_project(r) for r in rows]

    def get_project(self, tenant_id: str, project_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM nf_projects WHERE tenant_id = ? AND project_id = ?",
                (tenant_id, project_id),
            ).fetchone()
        return self._row_to_project(row) if row else None

    def record_run(
        self,
        tenant_id: str,
        project_id: str,
        actor: str,
        tool_name: str,
        arguments: Dict[str, Any],
        result: Dict[str, Any],
    ) -> Dict[str, Any]:
        now = time.time()
        rid = f"run_{uuid.uuid4().hex[:12]}"
        passed = bool(
            result.get("passed", result.get("safe", result.get("certified", result.get("ready", True))))
        )
        arg_s = json.dumps(arguments, sort_keys=True)
        res_s = json.dumps(result, sort_keys=True)
        receipt = hashlib.sha256(f"{tenant_id}|{project_id}|{tool_name}|{arg_s}|{res_s}".encode("utf-8")).hexdigest()
        with self._lock:
            self._conn.execute(
                """INSERT INTO nf_project_runs
                   (run_id, project_id, tenant_id, actor, tool_name, arguments_json, result_json, passed, receipt_sha256, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (rid, project_id, tenant_id, actor, tool_name, arg_s, res_s, 1 if passed else 0, receipt, now),
            )
            self._conn.execute(
                "UPDATE nf_projects SET updated_at = ? WHERE project_id = ? AND tenant_id = ?",
                (now, project_id, tenant_id),
            )
            self._conn.commit()
        return {
            "run_id": rid,
            "project_id": project_id,
            "tenant_id": tenant_id,
            "actor": actor,
            "tool_name": tool_name,
            "passed": passed,
            "receipt_sha256": receipt,
            "created_at": now,
            "result": result,
        }

    def list_runs(self, tenant_id: str, project_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """SELECT * FROM nf_project_runs
                   WHERE tenant_id = ? AND project_id = ?
                   ORDER BY created_at DESC LIMIT ?""",
                (tenant_id, project_id, int(limit)),
            ).fetchall()
        out = []
        for r in rows:
            out.append(
                {
                    "run_id": r["run_id"],
                    "project_id": r["project_id"],
                    "tenant_id": r["tenant_id"],
                    "actor": r["actor"],
                    "tool_name": r["tool_name"],
                    "arguments": json.loads(r["arguments_json"]),
                    "result": json.loads(r["result_json"]),
                    "passed": bool(r["passed"]),
                    "receipt_sha256": r["receipt_sha256"],
                    "created_at": r["created_at"],
                }
            )
        return out

    def record_usage(
        self,
        tenant_id: str,
        actor: str,
        event_type: str,
        units: int = 1,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        now = time.time()
        eid = f"usg_{uuid.uuid4().hex[:12]}"
        with self._lock:
            self._conn.execute(
                """INSERT INTO nf_usage_events (event_id, tenant_id, actor, event_type, units, metadata_json, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (eid, tenant_id, actor, event_type, int(units), json.dumps(metadata or {}, sort_keys=True), now),
            )
            self._conn.commit()
        return {"event_id": eid, "tenant_id": tenant_id, "event_type": event_type, "units": int(units), "created_at": now}

    def usage_summary(self, tenant_id: str) -> Dict[str, Any]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT event_type, SUM(units) AS total_units, COUNT(*) AS calls FROM nf_usage_events WHERE tenant_id = ? GROUP BY event_type",
                (tenant_id,),
            ).fetchall()
        by_type = {r["event_type"]: {"units": int(r["total_units"]), "calls": int(r["calls"])} for r in rows}
        total_units = sum(v["units"] for v in by_type.values())
        return {"tenant_id": tenant_id, "total_units": total_units, "by_event_type": by_type}

    def revoke_token(self, jti: str) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO nf_revoked_tokens (jti, revoked_at) VALUES (?, ?)",
                (jti, time.time()),
            )
            self._conn.commit()

    def is_token_revoked(self, jti: str) -> bool:
        with self._lock:
            row = self._conn.execute("SELECT 1 FROM nf_revoked_tokens WHERE jti = ?", (jti,)).fetchone()
        return row is not None

    @staticmethod
    def _row_to_project(r: sqlite3.Row) -> Dict[str, Any]:
        return {
            "project_id": r["project_id"],
            "tenant_id": r["tenant_id"],
            "owner_actor": r["owner_actor"],
            "name": r["name"],
            "modality": r["modality"],
            "indication": r["indication"],
            "channels": int(r["channels"]),
            "spec": json.loads(r["spec_json"]),
            "created_at": r["created_at"],
            "updated_at": r["updated_at"],
        }
