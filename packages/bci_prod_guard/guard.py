"""Production Security, RBAC, Stateless HMAC-SHA256 Token Engine & Quota Metering Guard (Package #178).

Zero third-party runtime dependencies:
  - Stateless URL-safe base64 HMAC-SHA256 signed tokens with jti, exp, tenant_id, actor, role, tier
  - Role-Based Access Control (RBAC): admin, founder, engineer, clinician, investor, auditor
  - Per-tenant quota checks & Stripe-ready usage metering
  - Token revocation checking against persistent store
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
import uuid
from typing import Any, Callable, Dict, Optional, Set


ROLE_PERMISSIONS: Dict[str, Set[str]] = {
    "admin": {"project:read", "project:write", "tool:run", "export:download", "usage:read", "token:revoke"},
    "founder": {"project:read", "project:write", "tool:run", "export:download", "usage:read", "token:revoke"},
    "member": {"project:read", "project:write", "tool:run", "export:download", "usage:read"},
    "engineer": {"project:read", "project:write", "tool:run", "export:download", "usage:read"},
    "clinician": {"project:read", "tool:run", "export:download", "usage:read"},
    "investor": {"project:read", "export:download", "usage:read"},
    "auditor": {"project:read", "usage:read"},
    "viewer": {"project:read", "usage:read"},
}

TIER_QUOTAS: Dict[str, int] = {
    "starter": 250,
    "pro": 5_000,
    "enterprise": 100_000,
}


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(s: str) -> bytes:
    pad = "=" * ((4 - len(s) % 4) % 4)
    return base64.urlsafe_b64decode((s + pad).encode("ascii"))


class ProdSecurityGuard:
    """Stateless HMAC-SHA256 token signer/verifier with RBAC and tenant quota enforcement."""

    def __init__(
        self,
        secret: Optional[str] = None,
        is_revoked_fn: Optional[Callable[[str], bool]] = None,
    ) -> None:
        self._secret = (secret or os.environ.get("NEUROFORGE_JWT_SECRET") or "neuroforge-v4-dev-signing-secret-rotate-in-prod").encode("utf-8")
        self._is_revoked_fn = is_revoked_fn

    def issue_token(
        self,
        tenant_id: str,
        actor: str,
        role: str = "founder",
        tier: str = "pro",
        ttl_seconds: int = 86_400,
    ) -> Dict[str, Any]:
        role_norm = role.lower().strip()
        if role_norm not in ROLE_PERMISSIONS:
            raise ValueError(f"Unsupported role '{role}'. Allowed: {sorted(ROLE_PERMISSIONS)}")
        now = int(time.time())
        jti = f"jti_{uuid.uuid4().hex[:16]}"
        header = {"alg": "HS256", "typ": "JWT"}
        claims = {
            "jti": jti,
            "sub": actor,
            "tenant_id": tenant_id,
            "role": role_norm,
            "tier": tier if tier in TIER_QUOTAS else "starter",
            "iat": now,
            "exp": now + int(ttl_seconds),
        }
        h_b64 = _b64url_encode(json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8"))
        c_b64 = _b64url_encode(json.dumps(claims, separators=(",", ":"), sort_keys=True).encode("utf-8"))
        sig = hmac.new(self._secret, f"{h_b64}.{c_b64}".encode("ascii"), hashlib.sha256).digest()
        token = f"{h_b64}.{c_b64}.{_b64url_encode(sig)}"
        return {"token": token, "jti": jti, "claims": claims}

    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        try:
            parts = token.strip().split(".")
            if len(parts) != 3:
                return None
            h_b64, c_b64, s_b64 = parts
            expected = hmac.new(self._secret, f"{h_b64}.{c_b64}".encode("ascii"), hashlib.sha256).digest()
            provided = _b64url_decode(s_b64)
            if not hmac.compare_digest(expected, provided):
                return None
            claims = json.loads(_b64url_decode(c_b64).decode("utf-8"))
            if int(claims.get("exp", 0)) < int(time.time()):
                return None
            jti = str(claims.get("jti", ""))
            if self._is_revoked_fn and jti and self._is_revoked_fn(jti):
                return None
            return claims
        except Exception:
            return None

    @staticmethod
    def has_permission(role: str, permission: str) -> bool:
        return permission in ROLE_PERMISSIONS.get(role.lower().strip(), set())

    @staticmethod
    def check_quota(tier: str, current_units: int, requested_units: int = 1) -> Dict[str, Any]:
        limit = TIER_QUOTAS.get(tier, TIER_QUOTAS["starter"])
        allowed = (current_units + requested_units) <= limit
        return {
            "tier": tier,
            "quota_limit_units": limit,
            "current_units": current_units,
            "remaining_units": max(0, limit - current_units),
            "allowed": allowed,
        }
