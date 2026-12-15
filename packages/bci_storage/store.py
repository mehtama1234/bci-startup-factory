"""Pluggable Multi-Tenant Storage Layer (SQLite WAL local + PostgreSQL RLS migration export).

Provides tenant-isolated CRUD for BCI Projects, Tool Execution History (with SHA-256 receipts),
Usage Metering Events, and Revoked Token JTIs. Zero third-party runtime dependencies.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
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
            CREATE TABLE IF NOT EXISTS nf_users (
                user_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'founder',
                tier TEXT NOT NULL DEFAULT 'pro',
                created_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_nf_users_email ON nf_users(email);
            CREATE TABLE IF NOT EXISTS nf_api_keys (
                key_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                actor TEXT NOT NULL,
                label TEXT NOT NULL,
                key_prefix TEXT NOT NULL,
                key_hash TEXT UNIQUE NOT NULL,
                role TEXT NOT NULL DEFAULT 'founder',
                tier TEXT NOT NULL DEFAULT 'pro',
                revoked INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_nf_api_keys_tenant ON nf_api_keys(tenant_id);
            CREATE TABLE IF NOT EXISTS nf_webhooks (
                webhook_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                url TEXT NOT NULL,
                secret TEXT NOT NULL,
                events_json TEXT NOT NULL DEFAULT '["run.completed"]',
                active INTEGER NOT NULL DEFAULT 1,
                created_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_nf_webhooks_tenant ON nf_webhooks(tenant_id);
            CREATE TABLE IF NOT EXISTS nf_subscriptions (
                tenant_id TEXT PRIMARY KEY,
                plan_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                customer_email TEXT NOT NULL DEFAULT '',
                stripe_session_id TEXT NOT NULL DEFAULT '',
                updated_at REAL NOT NULL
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

    def register_user(
        self,
        email: str,
        password: str,
        tenant_id: Optional[str] = None,
        role: str = "founder",
        tier: str = "pro",
    ) -> Dict[str, Any]:
        clean_email = email.strip().lower()
        if "@" not in clean_email or len(clean_email) < 5:
            raise ValueError("invalid_email")
        if len(password) < 8:
            raise ValueError("password_too_short_min_8")
        salt = os.urandom(16).hex()
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 120_000).hex()
        uid = f"usr_{uuid.uuid4().hex[:12]}"
        tid = (tenant_id or f"org_{uuid.uuid4().hex[:10]}").strip()
        now = time.time()
        with self._lock:
            existing = self._conn.execute("SELECT 1 FROM nf_users WHERE email = ?", (clean_email,)).fetchone()
            if existing is not None:
                raise ValueError("email_already_registered")
            self._conn.execute(
                """INSERT INTO nf_users (user_id, tenant_id, email, password_salt, password_hash, role, tier, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (uid, tid, clean_email, salt, dk, role, tier, now),
            )
            self._conn.commit()
        return {"user_id": uid, "tenant_id": tid, "email": clean_email, "role": role, "tier": tier, "created_at": now}

    def authenticate_user(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        clean_email = email.strip().lower()
        with self._lock:
            row = self._conn.execute("SELECT * FROM nf_users WHERE email = ?", (clean_email,)).fetchone()
        if row is None:
            return None
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(row["password_salt"]),
            120_000,
        ).hex()
        if not hmac.compare_digest(dk, row["password_hash"]):
            return None
        return {
            "user_id": row["user_id"],
            "tenant_id": row["tenant_id"],
            "email": row["email"],
            "role": row["role"],
            "tier": row["tier"],
        }

    def latest_tenant_run(self, tenant_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM nf_project_runs WHERE tenant_id = ? ORDER BY created_at DESC LIMIT 1",
                (tenant_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "run_id": row["run_id"],
            "project_id": row["project_id"],
            "tenant_id": row["tenant_id"],
            "actor": row["actor"],
            "tool_name": row["tool_name"],
            "arguments": json.loads(row["arguments_json"]),
            "result": json.loads(row["result_json"]),
            "passed": bool(row["passed"]),
            "receipt_sha256": row["receipt_sha256"],
            "created_at": row["created_at"],
        }

    def list_tenant_runs(self, tenant_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """SELECT run_id, project_id, tenant_id, actor, tool_name, passed, receipt_sha256, created_at
                   FROM nf_project_runs WHERE tenant_id = ?
                   ORDER BY created_at DESC LIMIT ?""",
                (tenant_id, int(limit)),
            ).fetchall()
        return [
            {
                "run_id": r["run_id"],
                "project_id": r["project_id"],
                "tenant_id": r["tenant_id"],
                "actor": r["actor"],
                "tool_name": r["tool_name"],
                "passed": bool(r["passed"]),
                "receipt_sha256": r["receipt_sha256"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    def verify_run_receipt(self, tenant_id: str, run_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            r = self._conn.execute(
                "SELECT * FROM nf_project_runs WHERE tenant_id = ? AND run_id = ?",
                (tenant_id, run_id),
            ).fetchone()
        if r is None:
            return None
        recomputed = hashlib.sha256(
            f"{r['tenant_id']}|{r['project_id']}|{r['tool_name']}|{r['arguments_json']}|{r['result_json']}".encode("utf-8")
        ).hexdigest()
        valid = hmac.compare_digest(recomputed, r["receipt_sha256"])
        return {
            "run_id": r["run_id"],
            "project_id": r["project_id"],
            "tool_name": r["tool_name"],
            "stored_sha256": r["receipt_sha256"],
            "recomputed_sha256": recomputed,
            "integrity_valid": valid,
        }

    def create_api_key(
        self,
        tenant_id: str,
        actor: str,
        label: str = "CI/CD Key",
        role: str = "founder",
        tier: str = "pro",
    ) -> Dict[str, Any]:
        clean_label = (label or "API Key").strip()[:80]
        raw_secret = f"nf_live_{os.urandom(18).hex()}"
        key_hash = hashlib.sha256(raw_secret.encode("utf-8")).hexdigest()
        key_prefix = raw_secret[:14]
        key_id = f"key_{uuid.uuid4().hex[:12]}"
        now = time.time()
        with self._lock:
            self._conn.execute(
                """INSERT INTO nf_api_keys
                   (key_id, tenant_id, actor, label, key_prefix, key_hash, role, tier, revoked, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?)""",
                (key_id, tenant_id, actor, clean_label, key_prefix, key_hash, role, tier, now),
            )
            self._conn.commit()
        return {
            "key_id": key_id,
            "tenant_id": tenant_id,
            "actor": actor,
            "label": clean_label,
            "key_prefix": key_prefix,
            "api_key": raw_secret,
            "role": role,
            "tier": tier,
            "created_at": now,
        }

    def list_api_keys(self, tenant_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """SELECT key_id, tenant_id, actor, label, key_prefix, role, tier, revoked, created_at
                   FROM nf_api_keys WHERE tenant_id = ? ORDER BY created_at DESC""",
                (tenant_id,),
            ).fetchall()
        return [
            {
                "key_id": r["key_id"],
                "label": r["label"],
                "key_prefix": r["key_prefix"],
                "actor": r["actor"],
                "role": r["role"],
                "tier": r["tier"],
                "revoked": bool(r["revoked"]),
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    def revoke_api_key(self, tenant_id: str, key_id: str) -> bool:
        with self._lock:
            cur = self._conn.execute(
                "UPDATE nf_api_keys SET revoked = 1 WHERE tenant_id = ? AND key_id = ?",
                (tenant_id, key_id),
            )
            self._conn.commit()
            return cur.rowcount > 0

    def verify_api_key(self, raw_key: str) -> Optional[Dict[str, Any]]:
        if not raw_key or not raw_key.startswith("nf_live_"):
            return None
        kh = hashlib.sha256(raw_key.strip().encode("utf-8")).hexdigest()
        with self._lock:
            r = self._conn.execute(
                "SELECT * FROM nf_api_keys WHERE key_hash = ? AND revoked = 0",
                (kh,),
            ).fetchone()
        if r is None:
            return None
        return {
            "tenant_id": r["tenant_id"],
            "sub": r["actor"],
            "role": r["role"],
            "tier": r["tier"],
            "auth_type": "api_key",
            "key_id": r["key_id"],
        }

    def create_webhook(
        self,
        tenant_id: str,
        url: str,
        events: Optional[List[str]] = None,
        secret: Optional[str] = None,
    ) -> Dict[str, Any]:
        clean_url = url.strip()
        if not (clean_url.startswith("https://") or clean_url.startswith("http://")):
            raise ValueError("webhook_url_must_start_with_http_or_https")
        wid = f"whk_{uuid.uuid4().hex[:12]}"
        sec = (secret or f"whsec_{os.urandom(16).hex()}").strip()
        evs = events if isinstance(events, list) and events else ["run.completed"]
        now = time.time()
        with self._lock:
            self._conn.execute(
                """INSERT INTO nf_webhooks (webhook_id, tenant_id, url, secret, events_json, active, created_at)
                   VALUES (?, ?, ?, ?, ?, 1, ?)""",
                (wid, tenant_id, clean_url, sec, json.dumps(evs), now),
            )
            self._conn.commit()
        return {
            "webhook_id": wid,
            "tenant_id": tenant_id,
            "url": clean_url,
            "signing_secret": sec,
            "events": evs,
            "active": True,
            "created_at": now,
        }

    def list_webhooks(self, tenant_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT webhook_id, url, secret, events_json, active, created_at FROM nf_webhooks WHERE tenant_id = ? ORDER BY created_at DESC",
                (tenant_id,),
            ).fetchall()
        return [
            {
                "webhook_id": r["webhook_id"],
                "url": r["url"],
                "secret_prefix": r["secret"][:12] + "...",
                "events": json.loads(r["events_json"]),
                "active": bool(r["active"]),
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    def sign_webhook_test(
        self,
        tenant_id: str,
        webhook_id: str,
        event_type: str = "run.completed",
        payload: Optional[Dict[str, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        with self._lock:
            r = self._conn.execute(
                "SELECT * FROM nf_webhooks WHERE tenant_id = ? AND webhook_id = ? AND active = 1",
                (tenant_id, webhook_id),
            ).fetchone()
        if r is None:
            return None
        body = {
            "event_id": f"evt_{uuid.uuid4().hex[:12]}",
            "event_type": event_type,
            "tenant_id": tenant_id,
            "created_at": round(time.time(), 3),
            "data": payload or {"status": "test_ok"},
        }
        canonical = json.dumps(body, sort_keys=True).encode("utf-8")
        sig = hmac.new(r["secret"].encode("utf-8"), canonical, hashlib.sha256).hexdigest()
        return {
            "webhook_id": webhook_id,
            "target_url": r["url"],
            "signature_header": f"sha256={sig}",
            "payload": body,
            "dry_run": True,
        }

    def upsert_subscription(
        self,
        tenant_id: str,
        plan_id: str,
        status: str = "active",
        customer_email: str = "",
        stripe_session_id: str = "",
    ) -> Dict[str, Any]:
        now = time.time()
        with self._lock:
            self._conn.execute(
                """INSERT INTO nf_subscriptions (tenant_id, plan_id, status, customer_email, stripe_session_id, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(tenant_id) DO UPDATE SET
                     plan_id=excluded.plan_id,
                     status=excluded.status,
                     customer_email=excluded.customer_email,
                     stripe_session_id=excluded.stripe_session_id,
                     updated_at=excluded.updated_at""",
                (tenant_id, plan_id, status, customer_email, stripe_session_id, now),
            )
            self._conn.commit()
        return {"tenant_id": tenant_id, "plan_id": plan_id, "status": status, "customer_email": customer_email, "stripe_session_id": stripe_session_id, "updated_at": now}

    def get_subscription(self, tenant_id: str) -> Dict[str, Any]:
        with self._lock:
            r = self._conn.execute("SELECT * FROM nf_subscriptions WHERE tenant_id = ?", (tenant_id,)).fetchone()
        if r is None:
            return {"tenant_id": tenant_id, "plan_id": "free", "status": "none", "customer_email": "", "stripe_session_id": "", "updated_at": 0.0}
        return {
            "tenant_id": r["tenant_id"],
            "plan_id": r["plan_id"],
            "status": r["status"],
            "customer_email": r["customer_email"],
            "stripe_session_id": r["stripe_session_id"],
            "updated_at": r["updated_at"],
        }

    def purge_tenant_data(self, tenant_id: str) -> Dict[str, Any]:
        """GDPR / HIPAA right-to-be-forgotten: delete all tenant data and emit a cryptographic purge receipt."""
        now = time.time()
        counts: Dict[str, int] = {}
        with self._lock:
            for tbl in ("nf_project_runs", "nf_projects", "nf_usage_events", "nf_api_keys", "nf_webhooks", "nf_subscriptions"):
                cur = self._conn.execute(f"DELETE FROM {tbl} WHERE tenant_id = ?", (tenant_id,))
                counts[tbl] = int(cur.rowcount)
            self._conn.commit()
        receipt = hashlib.sha256(f"PURGE|{tenant_id}|{now}|{json.dumps(counts, sort_keys=True)}".encode("utf-8")).hexdigest()
        return {"tenant_id": tenant_id, "purged_tables": counts, "purged_at": now, "purge_receipt_sha256": receipt}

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
