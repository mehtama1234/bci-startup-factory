"""Self-Serve Tenant Onboarding, API Key Hashing & JWT Issuance Registry."""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .auth import TenantContext
from .billing import PLANS
from .jwt_auth import issue_token


def _slugify_org(org_name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", org_name.strip().lower()).strip("-")
    return slug[:16] or "org"


class TenantRegistry:
    """SQLite-backed tenant registry issuing HS256 JWTs and SHA-256 hashed API keys."""

    def __init__(
        self,
        db_path: str | Path = ":memory:",
        jwt_secret: str = "factory-dev-jwt-secret",
    ) -> None:
        if not jwt_secret or not str(jwt_secret).strip():
            raise ValueError("jwt_secret must be non-empty")
        self._db_path = str(db_path)
        self.jwt_secret = str(jwt_secret)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False, timeout=10.0)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tenants (
                    tenant_id TEXT PRIMARY KEY,
                    org_name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    plan TEXT NOT NULL,
                    role TEXT NOT NULL,
                    api_key_hash TEXT NOT NULL UNIQUE,
                    api_key_prefix TEXT NOT NULL,
                    created_at REAL NOT NULL
                )
                """
            )
            self._conn.commit()

    def register_tenant(
        self,
        org_name: str,
        email: str,
        plan: str = "pilot",
        role: str = "admin",
    ) -> Dict[str, Any]:
        """Register a tenant, store SHA-256 hash of sf_live_ API key, and issue HS256 JWT."""
        clean_org = str(org_name or "").strip()
        clean_email = str(email or "").strip()
        clean_plan = str(plan or "pilot").strip().lower()
        clean_role = str(role or "admin").strip().lower()

        if not clean_org:
            raise ValueError("org_name must be non-empty")
        if not clean_email or "@" not in clean_email:
            raise ValueError("valid email is required")
        if clean_plan not in PLANS:
            raise ValueError(f"Unknown plan: {plan}")
        if not clean_role:
            raise ValueError("role must be non-empty")

        tenant_id = f"tenant-{_slugify_org(clean_org)}-{secrets.token_hex(4)}"
        api_key = f"sf_live_{secrets.token_hex(24)}"
        api_key_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()
        api_key_prefix = f"{api_key[:14]}..."
        jwt_token = issue_token(
            tenant_id=tenant_id,
            actor=clean_email,
            role=clean_role,
            secret=self.jwt_secret,
        )
        created_at = round(time.time(), 6)

        with self._lock:
            self._conn.execute(
                """
                INSERT INTO tenants
                    (tenant_id, org_name, email, plan, role, api_key_hash, api_key_prefix, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tenant_id,
                    clean_org,
                    clean_email,
                    clean_plan,
                    clean_role,
                    api_key_hash,
                    api_key_prefix,
                    created_at,
                ),
            )
            self._conn.commit()

        return {
            "tenant_id": tenant_id,
            "org_name": clean_org,
            "email": clean_email,
            "plan": clean_plan,
            "role": clean_role,
            "api_key": api_key,
            "jwt_token": jwt_token,
            "created_at": created_at,
        }

    def verify_api_key(self, api_key: str) -> Optional[TenantContext]:
        """Verify an sf_live_ API key against SHA-256 hashes and return TenantContext if valid."""
        if not isinstance(api_key, str) or not api_key.strip():
            return None
        candidate_hash = hashlib.sha256(api_key.strip().encode("utf-8")).hexdigest()

        with self._lock:
            row = self._conn.execute(
                "SELECT tenant_id, email, role, api_key_hash FROM tenants WHERE api_key_hash = ?",
                (candidate_hash,),
            ).fetchone()

        if row is None:
            return None
        if not hmac.compare_digest(row["api_key_hash"], candidate_hash):
            return None
        return TenantContext(
            tenant_id=row["tenant_id"],
            actor=row["email"],
            role=row["role"],
        )

    def get_tenant(self, tenant_id: str) -> Optional[Dict[str, Any]]:
        """Return safe tenant summary (never returning raw API key or hash)."""
        clean_id = str(tenant_id or "").strip()
        if not clean_id:
            return None
        with self._lock:
            row = self._conn.execute(
                """
                SELECT tenant_id, org_name, email, plan, role, api_key_prefix, created_at
                FROM tenants
                WHERE tenant_id = ?
                """,
                (clean_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "tenant_id": row["tenant_id"],
            "org_name": row["org_name"],
            "email": row["email"],
            "plan": row["plan"],
            "role": row["role"],
            "api_key_prefix": row["api_key_prefix"],
            "created_at": row["created_at"],
        }

    def list_tenants(self) -> List[Dict[str, Any]]:
        """Return safe summaries of all registered tenants (never returning raw API keys)."""
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT tenant_id, org_name, email, plan, role, api_key_prefix, created_at
                FROM tenants
                ORDER BY created_at DESC, tenant_id ASC
                """
            ).fetchall()
        return [
            {
                "tenant_id": row["tenant_id"],
                "org_name": row["org_name"],
                "email": row["email"],
                "plan": row["plan"],
                "role": row["role"],
                "api_key_prefix": row["api_key_prefix"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def close(self) -> None:
        with self._lock:
            self._conn.close()
