"""Production HTTP Auth Enforcement Middleware for Startup Factory Gateway.

Bridges ``EnterpriseAuthService`` into HTTP request handling (such as
``gateway.py``) with opt-in production RBAC enforcement controlled by
``SF_ENFORCE_AUTH=1`` (defaulting to ``False`` for seamless local demo mode).

Zero external dependencies (Python 3 stdlib only).
"""
from __future__ import annotations

import os
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from .enterprise_auth import EnterpriseAuthService

PROTECTED_ROUTE_RULES: List[Tuple[str, str, str]] = [
    ("POST", "/api/factory/auth/keys", "admin:keys"),
    ("POST", "/api/factory/auth/tokens", "admin:keys"),
    ("POST", "/api/factory/billing/tenants", "admin:tenants"),
    ("POST", "/api/factory/governance/decide", "decide:hitl"),
    ("POST", "/api/factory/webhooks/", "admin:governance"),
    ("POST", "/api/factory/watchdog/sweep", "admin:audit"),
    ("GET", "/api/factory/export-bundle/", "export:spinout"),
    ("GET", "/api/factory/iac-pack/", "export:iac"),
    ("GET", "/api/factory/diligence-pack/", "export:diligence"),
]


class GatewayAuthMiddleware:
    """Opt-in HTTP RBAC & tenant-isolation enforcement middleware."""

    def __init__(
        self,
        auth_service: EnterpriseAuthService,
        *,
        enforce: Optional[bool] = None,
        rules: Optional[Sequence[Tuple[str, str, str]]] = None,
    ) -> None:
        self.auth_service = auth_service
        if enforce is None:
            self.enforce = os.environ.get("SF_ENFORCE_AUTH", "0").strip() == "1"
        else:
            self.enforce = bool(enforce)
        self.rules: List[Tuple[str, str, str]] = (
            list(rules) if rules is not None else list(PROTECTED_ROUTE_RULES)
        )

    def required_permission(self, method: str, path: str) -> Optional[str]:
        """Return the required RBAC permission for ``(method, path)``, or ``None`` if public."""
        norm_method = str(method or "").strip().upper()
        clean_path = str(path or "").split("?", 1)[0].strip()
        if not norm_method or not clean_path:
            return None

        for rule_method, prefix, permission in self.rules:
            if rule_method.upper() != norm_method:
                continue
            if prefix.endswith("/"):
                if clean_path.startswith(prefix):
                    return permission
            else:
                if clean_path == prefix or clean_path.startswith(prefix + "/"):
                    return permission
        return None

    @staticmethod
    def _extract_credentials(
        headers: Optional[Mapping[str, str]],
    ) -> Tuple[Optional[str], Optional[str]]:
        """Extract ``(auth_scheme, credential)`` using case-insensitive header lookup."""
        if not headers:
            return None, None

        lower_headers: Dict[str, str] = {}
        for key, value in headers.items():
            if value is None:
                continue
            lower_headers[str(key).strip().lower()] = str(value).strip()

        auth_header = lower_headers.get("authorization", "")
        if auth_header:
            parts = auth_header.split(None, 1)
            if len(parts) == 2 and parts[0].lower() == "bearer" and parts[1].strip():
                return "bearer", parts[1].strip()

        api_key = lower_headers.get("x-api-key", "")
        if api_key:
            return "api_key", api_key

        return None, None

    def check_request(
        self,
        method: str,
        path: str,
        headers: Optional[Mapping[str, str]],
        *,
        target_tenant: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Evaluate authentication and RBAC authorization for an incoming HTTP request."""
        perm = self.required_permission(method, path)
        if not self.enforce or perm is None:
            return {
                "allowed": True,
                "enforced": False,
                "status": 200,
                "principal": None,
            }

        scheme, credential = self._extract_credentials(headers)
        if not scheme or not credential:
            return {
                "allowed": False,
                "enforced": True,
                "status": 401,
                "error": "missing_credentials",
            }

        try:
            if scheme == "bearer":
                principal = self.auth_service.verify_session_token(credential)
            else:
                principal = self.auth_service.verify_api_key(credential)
        except (PermissionError, ValueError) as exc:
            return {
                "allowed": False,
                "enforced": True,
                "status": 401,
                "error": str(exc),
            }

        try:
            self.auth_service.authorize(
                principal,
                perm,
                target_tenant=target_tenant,
            )
        except PermissionError as exc:
            return {
                "allowed": False,
                "enforced": True,
                "status": 403,
                "error": str(exc),
                "required_permission": perm,
            }

        return {
            "allowed": True,
            "enforced": True,
            "status": 200,
            "principal": principal,
            "required_permission": perm,
        }
