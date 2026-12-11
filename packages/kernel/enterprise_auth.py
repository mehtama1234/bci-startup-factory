"""Enterprise RBAC, API Key & Signed Session Auth Kernel.

Zero-external-dependency Python 3 stdlib module backed by SQLite (default
in-memory or ``SF_DATA_DIR/enterprise_auth.sqlite``) composing ``AuditLedger``
from ``packages.kernel``.

Security properties:
  - API keys are prefixed ``sf_live_`` and returned ONCE at issuance; only the
    SHA-256 digest (``key_hash``) and truncated ``key_fingerprint`` are stored
    in SQLite — plaintext secrets are never persisted or logged.
  - API key verification performs a full-table constant-time digest scan
    (``hmac.compare_digest``) to avoid timing side-channels.
  - Session tokens use compact URL-safe base64 JSON + HMAC-SHA256 signatures
    (``<payload_b64>.<sig_b64>``) with ``jti`` revocation support and strict
    expiry enforcement.
  - Strict 5-role RBAC permission matrix, tenant isolation, and dual-control
    separation of duties (``proposer != approver`` + ``decide:hitl``).
  - Every key/token lifecycle event and every failed/denied auth check is
    appended to the tamper-evident SHA-256 hash-chained ``AuditLedger``.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, FrozenSet, List, Mapping, Optional

from .ledger import AuditLedger

API_KEY_PREFIX = "sf_live_"
AUDIT_DOMAIN = "enterprise_auth"

_VIEWER_PERMS: FrozenSet[str] = frozenset({
    "read:surfaces",
    "read:state",
})
_OPERATOR_PERMS: FrozenSet[str] = _VIEWER_PERMS | frozenset({
    "execute:domain",
    "submit:hitl",
})
_APPROVER_PERMS: FrozenSet[str] = _OPERATOR_PERMS | frozenset({
    "decide:hitl",
    "export:diligence",
})
_CISO_ADMIN_PERMS: FrozenSet[str] = _APPROVER_PERMS | frozenset({
    "admin:governance",
    "export:security_scan",
    "admin:audit",
})
_TENANT_OWNER_PERMS: FrozenSet[str] = _CISO_ADMIN_PERMS | frozenset({
    "export:spinout",
    "export:iac",
    "admin:tenants",
    "admin:keys",
})

ROLE_PERMISSIONS: Dict[str, FrozenSet[str]] = {
    "viewer": _VIEWER_PERMS,
    "operator": _OPERATOR_PERMS,
    "approver": _APPROVER_PERMS,
    "ciso_admin": _CISO_ADMIN_PERMS,
    "tenant_owner": _TENANT_OWNER_PERMS,
}


def _resolve_db_path(db_path: str | Path | None) -> str:
    if db_path is not None:
        raw = str(db_path).strip()
        return raw or ":memory:"
    sf_data_dir = os.environ.get("SF_DATA_DIR", "").strip()
    if sf_data_dir:
        return str(Path(sf_data_dir) / "enterprise_auth.sqlite")
    return ":memory:"


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    if not isinstance(segment, str) or not segment:
        raise ValueError("empty base64url segment")
    pad_len = (-len(segment)) % 4
    padded = segment + ("=" * pad_len)
    try:
        return base64.urlsafe_b64decode(padded.encode("ascii"))
    except (binascii.Error, UnicodeEncodeError, ValueError) as exc:
        raise ValueError("malformed base64url segment") from exc


def _normalize_non_empty(value: str, field_name: str, *, lower: bool = False) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a non-empty string")
    clean = value.strip()
    if not clean:
        raise ValueError(f"{field_name} must be non-empty")
    return clean.lower() if lower else clean


def _normalize_role(role: str) -> str:
    clean = _normalize_non_empty(role, "role", lower=True)
    if clean not in ROLE_PERMISSIONS:
        allowed = ", ".join(ROLE_PERMISSIONS.keys())
        raise ValueError(f"Invalid role {role!r}; expected one of: {allowed}")
    return clean


def _hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def _fingerprint_from_hash(key_hash: str) -> str:
    return f"sha256:{key_hash[:16]}"


class EnterpriseAuthService:
    """SQLite-backed Enterprise RBAC, API Key, and Signed Session Auth Service."""

    def __init__(
        self,
        db_path: str | Path | None = None,
        signing_secret: str | None = None,
    ) -> None:
        resolved = _resolve_db_path(db_path)
        if resolved != ":memory:":
            Path(resolved).parent.mkdir(parents=True, exist_ok=True)
        self._db_path = resolved

        secret_val = (
            signing_secret
            if signing_secret is not None
            else os.environ.get(
                "SF_ENTERPRISE_AUTH_SECRET",
                "factory-enterprise-auth-dev-secret",
            )
        )
        if not isinstance(secret_val, str) or not secret_val.strip():
            raise ValueError("signing_secret must be a non-empty string")
        self._signing_secret = secret_val
        self._signing_secret_bytes = secret_val.encode("utf-8")

        self._lock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = sqlite3.connect(
            self._db_path,
            check_same_thread=False,
            timeout=15.0,
        )
        self._conn.row_factory = sqlite3.Row
        self.ledger = AuditLedger(
            db_path=self._db_path,
            signing_secret=self._signing_secret,
        )
        self._init_schema()

    def __enter__(self) -> "EnterpriseAuthService":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def _require_conn(self) -> sqlite3.Connection:
        if self._conn is None:
            raise RuntimeError("EnterpriseAuthService is closed")
        return self._conn

    def _init_schema(self) -> None:
        with self._lock:
            conn = self._require_conn()
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS api_keys (
                    key_id TEXT PRIMARY KEY,
                    tenant_slug TEXT NOT NULL,
                    actor_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    label TEXT NOT NULL DEFAULT '',
                    key_hash TEXT NOT NULL UNIQUE,
                    key_fingerprint TEXT NOT NULL,
                    scopes_json TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    revoked_at REAL,
                    revoked_by TEXT,
                    revoked_reason TEXT,
                    last_used_at REAL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS revoked_tokens (
                    jti TEXT PRIMARY KEY,
                    revoked_at REAL NOT NULL,
                    reason TEXT NOT NULL DEFAULT '',
                    revoked_by TEXT NOT NULL DEFAULT ''
                )
                """
            )
            conn.commit()

    # ------------------------------------------------------------------
    # API Key Lifecycle
    # ------------------------------------------------------------------

    def create_api_key(
        self,
        tenant_slug: str,
        actor_id: str,
        role: str,
        label: str = "",
    ) -> Dict[str, Any]:
        """Issue a new API key. Plaintext is returned once and NEVER stored."""
        norm_tenant = _normalize_non_empty(tenant_slug, "tenant_slug", lower=True)
        norm_actor = _normalize_non_empty(actor_id, "actor_id")
        norm_role = _normalize_role(role)
        clean_label = str(label or "").strip()

        key_id = f"key_{secrets.token_hex(8)}"
        raw_key = f"{API_KEY_PREFIX}{secrets.token_urlsafe(32)}"
        key_hash = _hash_api_key(raw_key)
        key_fingerprint = _fingerprint_from_hash(key_hash)
        scopes = sorted(ROLE_PERMISSIONS[norm_role])
        scopes_json = json.dumps(scopes, separators=(",", ":"))
        now = round(time.time(), 6)

        with self._lock:
            conn = self._require_conn()
            conn.execute(
                """
                INSERT INTO api_keys (
                    key_id, tenant_slug, actor_id, role, label,
                    key_hash, key_fingerprint, scopes_json,
                    created_at, revoked_at, last_used_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL)
                """,
                (
                    key_id,
                    norm_tenant,
                    norm_actor,
                    norm_role,
                    clean_label,
                    key_hash,
                    key_fingerprint,
                    scopes_json,
                    now,
                ),
            )
            conn.commit()

        entry = self.ledger.append(
            tenant_id=norm_tenant,
            domain=AUDIT_DOMAIN,
            actor=norm_actor,
            action="api_key.created",
            resource_id=key_id,
            payload={
                "key_id": key_id,
                "key_fingerprint": key_fingerprint,
                "role": norm_role,
                "label": clean_label,
                "scopes": scopes,
            },
        )
        return {
            "api_key": raw_key,
            "key_id": key_id,
            "key_fingerprint": key_fingerprint,
            "tenant_slug": norm_tenant,
            "actor_id": norm_actor,
            "role": norm_role,
            "label": clean_label,
            "scopes": scopes,
            "created_at": now,
            "revoked_at": None,
            "last_used_at": None,
            "audit_entry_hash": entry.entry_hash,
        }

    def verify_api_key(self, raw_key: str) -> Dict[str, Any]:
        """Verify an API key via constant-time hash scan; updates ``last_used_at``."""
        if not isinstance(raw_key, str) or not raw_key.startswith(API_KEY_PREFIX):
            self.ledger.append(
                tenant_id="system",
                domain=AUDIT_DOMAIN,
                actor="anonymous",
                action="api_key.verify_failed",
                resource_id="unknown",
                payload={"reason": "malformed_api_key"},
            )
            raise PermissionError("invalid_api_key: malformed API key format")

        candidate_hash = _hash_api_key(raw_key)
        candidate_fp = _fingerprint_from_hash(candidate_hash)

        with self._lock:
            conn = self._require_conn()
            rows = conn.execute(
                """
                SELECT key_id, tenant_slug, actor_id, role, label,
                       key_hash, key_fingerprint, scopes_json,
                       created_at, revoked_at, last_used_at
                FROM api_keys
                """
            ).fetchall()

            matched: Optional[sqlite3.Row] = None
            # Scan all rows without early exit to prevent timing side-channels.
            for row in rows:
                if hmac.compare_digest(row["key_hash"], candidate_hash):
                    matched = row

            if matched is None:
                self.ledger.append(
                    tenant_id="system",
                    domain=AUDIT_DOMAIN,
                    actor="anonymous",
                    action="api_key.verify_failed",
                    resource_id="unknown",
                    payload={
                        "reason": "unknown_api_key",
                        "key_fingerprint": candidate_fp,
                    },
                )
                raise PermissionError("invalid_api_key: unknown API key")

            if matched["revoked_at"] is not None:
                self.ledger.append(
                    tenant_id=matched["tenant_slug"],
                    domain=AUDIT_DOMAIN,
                    actor=matched["actor_id"],
                    action="api_key.verify_failed",
                    resource_id=matched["key_id"],
                    payload={
                        "reason": "revoked_api_key",
                        "key_id": matched["key_id"],
                        "key_fingerprint": matched["key_fingerprint"],
                        "revoked_at": matched["revoked_at"],
                    },
                )
                raise PermissionError(
                    f"revoked_api_key: key {matched['key_id']} has been revoked"
                )

            now = round(time.time(), 6)
            conn.execute(
                "UPDATE api_keys SET last_used_at = ? WHERE key_id = ?",
                (now, matched["key_id"]),
            )
            conn.commit()

        scopes = json.loads(matched["scopes_json"])
        role = matched["role"]
        return {
            "auth_type": "api_key",
            "key_id": matched["key_id"],
            "key_fingerprint": matched["key_fingerprint"],
            "tenant_slug": matched["tenant_slug"],
            "actor_id": matched["actor_id"],
            "role": role,
            "label": matched["label"],
            "scopes": scopes,
            "permissions": sorted(ROLE_PERMISSIONS.get(role, frozenset())),
            "created_at": matched["created_at"],
            "last_used_at": now,
        }

    def revoke_api_key(
        self,
        key_id: str,
        actor_id: str,
        reason: str = "",
    ) -> Dict[str, Any]:
        """Revoke an API key by ``key_id`` and record the revocation in the audit ledger."""
        clean_key_id = _normalize_non_empty(key_id, "key_id")
        clean_actor = _normalize_non_empty(actor_id, "actor_id")
        clean_reason = str(reason or "").strip()

        with self._lock:
            conn = self._require_conn()
            row = conn.execute(
                """
                SELECT key_id, tenant_slug, actor_id, role, key_fingerprint,
                       revoked_at, revoked_by, revoked_reason
                FROM api_keys
                WHERE key_id = ?
                """,
                (clean_key_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f"API key not found: {clean_key_id}")

            already_revoked = row["revoked_at"] is not None
            revoked_at = row["revoked_at"] if already_revoked else round(time.time(), 6)
            if not already_revoked:
                conn.execute(
                    """
                    UPDATE api_keys
                    SET revoked_at = ?, revoked_by = ?, revoked_reason = ?
                    WHERE key_id = ?
                    """,
                    (revoked_at, clean_actor, clean_reason, clean_key_id),
                )
                conn.commit()

        entry = self.ledger.append(
            tenant_id=row["tenant_slug"],
            domain=AUDIT_DOMAIN,
            actor=clean_actor,
            action="api_key.revoked",
            resource_id=clean_key_id,
            payload={
                "key_id": clean_key_id,
                "key_fingerprint": row["key_fingerprint"],
                "key_owner": row["actor_id"],
                "role": row["role"],
                "reason": clean_reason,
                "already_revoked": already_revoked,
            },
        )
        return {
            "key_id": clean_key_id,
            "tenant_slug": row["tenant_slug"],
            "actor_id": row["actor_id"],
            "revoked_by": row["revoked_by"] if already_revoked else clean_actor,
            "reason": row["revoked_reason"] if already_revoked else clean_reason,
            "revoked_at": revoked_at,
            "already_revoked": already_revoked,
            "status": "revoked",
            "audit_entry_hash": entry.entry_hash,
        }

    # ------------------------------------------------------------------
    # Signed Session Token Lifecycle
    # ------------------------------------------------------------------

    def issue_session_token(
        self,
        tenant_slug: str,
        actor_id: str,
        role: str,
        ttl_seconds: int = 3600,
    ) -> Dict[str, Any]:
        """Issue an HMAC-SHA256 signed session token (``<payload_b64>.<sig_b64>``)."""
        norm_tenant = _normalize_non_empty(tenant_slug, "tenant_slug", lower=True)
        norm_actor = _normalize_non_empty(actor_id, "actor_id")
        norm_role = _normalize_role(role)
        if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, (int, float)) or ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be a positive number")

        now = round(time.time(), 6)
        exp = round(now + float(ttl_seconds), 6)
        jti = f"tok_{secrets.token_hex(12)}"

        payload = {
            "jti": jti,
            "iat": now,
            "exp": exp,
            "tenant_slug": norm_tenant,
            "actor_id": norm_actor,
            "role": norm_role,
        }
        payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
        payload_b64 = _b64url_encode(payload_bytes)
        sig_bytes = hmac.new(
            self._signing_secret_bytes,
            payload_b64.encode("ascii"),
            hashlib.sha256,
        ).digest()
        sig_b64 = _b64url_encode(sig_bytes)
        token = f"{payload_b64}.{sig_b64}"

        entry = self.ledger.append(
            tenant_id=norm_tenant,
            domain=AUDIT_DOMAIN,
            actor=norm_actor,
            action="session_token.issued",
            resource_id=jti,
            payload={
                "jti": jti,
                "role": norm_role,
                "iat": now,
                "exp": exp,
                "ttl_seconds": ttl_seconds,
            },
        )
        return {
            "token": token,
            "jti": jti,
            "tenant_slug": norm_tenant,
            "actor_id": norm_actor,
            "role": norm_role,
            "iat": now,
            "exp": exp,
            "ttl_seconds": ttl_seconds,
            "permissions": sorted(ROLE_PERMISSIONS[norm_role]),
            "audit_entry_hash": entry.entry_hash,
        }

    def verify_session_token(
        self,
        token: str,
        *,
        now: float | None = None,
    ) -> Dict[str, Any]:
        """Verify HMAC signature, expiry, and ``jti`` revocation status."""
        if not isinstance(token, str) or not token.strip():
            self.ledger.append(
                tenant_id="system",
                domain=AUDIT_DOMAIN,
                actor="anonymous",
                action="session_token.verify_failed",
                resource_id="unknown",
                payload={"reason": "malformed_token"},
            )
            raise PermissionError("invalid_session_token: malformed token")

        parts = token.strip().split(".")
        if len(parts) != 2 or not parts[0] or not parts[1]:
            self.ledger.append(
                tenant_id="system",
                domain=AUDIT_DOMAIN,
                actor="anonymous",
                action="session_token.verify_failed",
                resource_id="unknown",
                payload={"reason": "malformed_token_segments"},
            )
            raise PermissionError("invalid_session_token: expected <payload_b64>.<sig_b64>")

        payload_b64, sig_b64 = parts
        try:
            actual_sig = _b64url_decode(sig_b64)
        except ValueError:
            self.ledger.append(
                tenant_id="system",
                domain=AUDIT_DOMAIN,
                actor="anonymous",
                action="session_token.verify_failed",
                resource_id="unknown",
                payload={"reason": "malformed_signature_encoding"},
            )
            raise PermissionError("invalid_session_token: malformed signature")

        expected_sig = hmac.new(
            self._signing_secret_bytes,
            payload_b64.encode("ascii"),
            hashlib.sha256,
        ).digest()
        if not hmac.compare_digest(actual_sig, expected_sig):
            self.ledger.append(
                tenant_id="system",
                domain=AUDIT_DOMAIN,
                actor="anonymous",
                action="session_token.verify_failed",
                resource_id="unknown",
                payload={"reason": "invalid_signature"},
            )
            raise PermissionError("invalid_session_token: signature mismatch")

        try:
            payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            self.ledger.append(
                tenant_id="system",
                domain=AUDIT_DOMAIN,
                actor="anonymous",
                action="session_token.verify_failed",
                resource_id="unknown",
                payload={"reason": "malformed_payload"},
            )
            raise PermissionError("invalid_session_token: malformed payload")

        if not isinstance(payload, dict):
            self.ledger.append(
                tenant_id="system",
                domain=AUDIT_DOMAIN,
                actor="anonymous",
                action="session_token.verify_failed",
                resource_id="unknown",
                payload={"reason": "payload_not_object"},
            )
            raise PermissionError("invalid_session_token: payload must be JSON object")

        jti = payload.get("jti")
        tenant_slug = payload.get("tenant_slug")
        actor_id = payload.get("actor_id")
        role = payload.get("role")
        iat = payload.get("iat")
        exp = payload.get("exp")

        if (
            not isinstance(jti, str)
            or not jti.strip()
            or not isinstance(tenant_slug, str)
            or not tenant_slug.strip()
            or not isinstance(actor_id, str)
            or not actor_id.strip()
            or not isinstance(role, str)
            or role not in ROLE_PERMISSIONS
            or isinstance(exp, bool)
            or not isinstance(exp, (int, float))
            or isinstance(iat, bool)
            or not isinstance(iat, (int, float))
        ):
            self.ledger.append(
                tenant_id=str(tenant_slug or "system"),
                domain=AUDIT_DOMAIN,
                actor=str(actor_id or "anonymous"),
                action="session_token.verify_failed",
                resource_id=str(jti or "unknown"),
                payload={"reason": "missing_or_invalid_claims"},
            )
            raise PermissionError("invalid_session_token: missing or invalid claims")

        check_now = time.time() if now is None else float(now)
        if check_now >= float(exp):
            self.ledger.append(
                tenant_id=tenant_slug,
                domain=AUDIT_DOMAIN,
                actor=actor_id,
                action="session_token.verify_failed",
                resource_id=jti,
                payload={"reason": "token_expired", "exp": exp, "checked_at": check_now},
            )
            raise PermissionError(f"expired_session_token: token {jti} has expired")

        with self._lock:
            conn = self._require_conn()
            revoked_row = conn.execute(
                "SELECT jti, revoked_at, reason FROM revoked_tokens WHERE jti = ?",
                (jti,),
            ).fetchone()

        if revoked_row is not None:
            self.ledger.append(
                tenant_id=tenant_slug,
                domain=AUDIT_DOMAIN,
                actor=actor_id,
                action="session_token.verify_failed",
                resource_id=jti,
                payload={
                    "reason": "token_revoked",
                    "revoked_at": revoked_row["revoked_at"],
                    "revocation_reason": revoked_row["reason"],
                },
            )
            raise PermissionError(f"revoked_session_token: token {jti} has been revoked")

        return {
            "auth_type": "session_token",
            "jti": jti,
            "tenant_slug": tenant_slug,
            "actor_id": actor_id,
            "role": role,
            "iat": iat,
            "exp": exp,
            "permissions": sorted(ROLE_PERMISSIONS[role]),
        }

    def revoke_session_token(
        self,
        jti: str,
        actor_id: str,
        reason: str = "",
    ) -> Dict[str, Any]:
        """Revoke a session token by its ``jti``."""
        clean_jti = _normalize_non_empty(jti, "jti")
        clean_actor = _normalize_non_empty(actor_id, "actor_id")
        clean_reason = str(reason or "").strip()

        with self._lock:
            conn = self._require_conn()
            existing = conn.execute(
                "SELECT jti, revoked_at, reason, revoked_by FROM revoked_tokens WHERE jti = ?",
                (clean_jti,),
            ).fetchone()
            already_revoked = existing is not None
            revoked_at = existing["revoked_at"] if already_revoked else round(time.time(), 6)
            if not already_revoked:
                conn.execute(
                    """
                    INSERT INTO revoked_tokens (jti, revoked_at, reason, revoked_by)
                    VALUES (?, ?, ?, ?)
                    """,
                    (clean_jti, revoked_at, clean_reason, clean_actor),
                )
                conn.commit()

        entry = self.ledger.append(
            tenant_id="system",
            domain=AUDIT_DOMAIN,
            actor=clean_actor,
            action="session_token.revoked",
            resource_id=clean_jti,
            payload={
                "jti": clean_jti,
                "reason": clean_reason,
                "already_revoked": already_revoked,
            },
        )
        return {
            "jti": clean_jti,
            "revoked_at": revoked_at,
            "revoked_by": existing["revoked_by"] if already_revoked else clean_actor,
            "reason": existing["reason"] if already_revoked else clean_reason,
            "already_revoked": already_revoked,
            "status": "revoked",
            "audit_entry_hash": entry.entry_hash,
        }

    # ------------------------------------------------------------------
    # RBAC Authorization & Dual-Control Enforcement
    # ------------------------------------------------------------------

    def authorize(
        self,
        principal: Mapping[str, Any],
        required_permission: str,
        *,
        target_tenant: str | None = None,
    ) -> bool:
        """Enforce RBAC permission and strict tenant isolation; raises ``PermissionError`` on denial."""
        if not isinstance(principal, Mapping):
            self.ledger.append(
                tenant_id=str(target_tenant or "system"),
                domain=AUDIT_DOMAIN,
                actor="anonymous",
                action="rbac.authorize_denied",
                resource_id=str(required_permission or "unknown"),
                payload={"reason": "invalid_principal"},
            )
            raise PermissionError("invalid_principal: expected principal mapping")

        principal_tenant = str(principal.get("tenant_slug") or "").strip().lower()
        actor_id = str(principal.get("actor_id") or "anonymous").strip() or "anonymous"
        role = str(principal.get("role") or "").strip().lower()
        perm = str(required_permission or "").strip()

        if not principal_tenant or role not in ROLE_PERMISSIONS:
            self.ledger.append(
                tenant_id=principal_tenant or str(target_tenant or "system"),
                domain=AUDIT_DOMAIN,
                actor=actor_id,
                action="rbac.authorize_denied",
                resource_id=perm or "unknown",
                payload={
                    "reason": "unknown_role_or_tenant",
                    "role": role,
                    "principal_tenant": principal_tenant,
                },
            )
            raise PermissionError(
                f"invalid_principal: unknown role {role!r} or missing tenant_slug"
            )

        if target_tenant is not None:
            norm_target = str(target_tenant).strip().lower()
            if not norm_target or not hmac.compare_digest(principal_tenant, norm_target):
                self.ledger.append(
                    tenant_id=principal_tenant,
                    domain=AUDIT_DOMAIN,
                    actor=actor_id,
                    action="rbac.authorize_denied",
                    resource_id=perm or "unknown",
                    payload={
                        "reason": "cross_tenant_denied",
                        "principal_tenant": principal_tenant,
                        "target_tenant": norm_target,
                        "role": role,
                        "required_permission": perm,
                    },
                )
                raise PermissionError(
                    f"cross_tenant_denied: tenant {principal_tenant!r} cannot access {norm_target!r}"
                )

        granted = ROLE_PERMISSIONS[role]
        scopes = principal.get("scopes")
        if isinstance(scopes, (list, set, frozenset)):
            effective_perms = granted & set(scopes)
        else:
            effective_perms = granted

        if not perm or perm not in effective_perms:
            self.ledger.append(
                tenant_id=principal_tenant,
                domain=AUDIT_DOMAIN,
                actor=actor_id,
                action="rbac.authorize_denied",
                resource_id=perm or "unknown",
                payload={
                    "reason": "missing_permission",
                    "role": role,
                    "required_permission": perm,
                    "target_tenant": target_tenant,
                },
            )
            raise PermissionError(
                f"permission_denied: role {role!r} lacks required permission {perm!r}"
            )

        return True

    def assert_dual_control(
        self,
        proposer_id: str,
        approver_principal: Mapping[str, Any],
    ) -> None:
        """Enforce separation of duties: ``proposer != approver`` AND ``decide:hitl`` permission."""
        clean_proposer = _normalize_non_empty(proposer_id, "proposer_id")
        self.authorize(approver_principal, "decide:hitl")

        approver_id = str(approver_principal.get("actor_id") or "").strip()
        approver_tenant = str(approver_principal.get("tenant_slug") or "system").strip().lower()
        if not approver_id or clean_proposer.lower() == approver_id.lower():
            self.ledger.append(
                tenant_id=approver_tenant,
                domain=AUDIT_DOMAIN,
                actor=approver_id or "anonymous",
                action="rbac.dual_control_denied",
                resource_id="decide:hitl",
                payload={
                    "reason": "proposer_cannot_approve_own_request",
                    "proposer_id": clean_proposer,
                    "approver_id": approver_id,
                },
            )
            raise PermissionError(
                f"dual_control_violation: proposer {clean_proposer!r} cannot approve own request"
            )

    # ------------------------------------------------------------------
    # Security Posture & Lifecycle
    # ------------------------------------------------------------------

    def get_security_posture(self) -> Dict[str, Any]:
        """Return live security posture metrics and SHA-256 audit chain integrity."""
        with self._lock:
            conn = self._require_conn()
            active_keys = conn.execute(
                "SELECT COUNT(*) AS c FROM api_keys WHERE revoked_at IS NULL"
            ).fetchone()["c"]
            revoked_keys = conn.execute(
                "SELECT COUNT(*) AS c FROM api_keys WHERE revoked_at IS NOT NULL"
            ).fetchone()["c"]
            revoked_tokens = conn.execute(
                "SELECT COUNT(*) AS c FROM revoked_tokens"
            ).fetchone()["c"]

        chain = self.ledger.verify_chain()
        return {
            "active_api_keys": int(active_keys),
            "revoked_api_keys": int(revoked_keys),
            "total_api_keys": int(active_keys) + int(revoked_keys),
            "revoked_tokens": int(revoked_tokens),
            "roles_count": len(ROLE_PERMISSIONS),
            "roles": list(ROLE_PERMISSIONS.keys()),
            "audit_chain_valid": bool(chain["valid"]),
            "audit_entries_checked": int(chain["entries_checked"]),
            "audit_head_hash": chain["head_hash"],
        }

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None
        self.ledger.close()
