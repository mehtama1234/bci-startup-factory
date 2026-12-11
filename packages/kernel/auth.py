"""Multi-tenant Auth & RBAC context compatible with PostgreSQL 17 RLS (NOBYPASSRLS)."""
from __future__ import annotations

import json
import os
import threading
from dataclasses import dataclass
from typing import Any, Dict, Iterable, Mapping, Optional, Tuple

DEFAULT_DEV_JWT_SECRET = "factory-dev-jwt-secret"
_JWKS_VERIFIER_LOCK = threading.Lock()
_JWKS_VERIFIER_CACHE: Dict[Tuple[str, str, str, str], Any] = {}


@dataclass(frozen=True)
class TenantContext:
    tenant_id: str
    actor: str
    role: str  # viewer | operator | reviewer | admin

    def pg_rls_session_sql(self) -> Tuple[str, Tuple[str, str]]:
        return (
            "SELECT set_config('app.tenant_id', %s, true), set_config('app.actor_role', %s, true);",
            (self.tenant_id, self.role),
        )


def _oidc_jwks_url() -> str:
    return (
        os.environ.get("SDL_OIDC_JWKS_URL", "").strip()
        or os.environ.get("OIDC_JWKS_URL", "").strip()
    )


def _oidc_jwks_json() -> str:
    return os.environ.get("SDL_OIDC_JWKS_JSON", "").strip()


def _is_oidc_configured() -> bool:
    return bool(_oidc_jwks_url() or _oidc_jwks_json())


def _static_service_tokens_allowed() -> bool:
    for var_name in ("SF_ALLOW_STATIC_SERVICE_TOKENS", "FACTORY_ALLOW_STATIC_SERVICE_TOKENS"):
        raw = os.environ.get(var_name)
        if raw is not None and raw.strip():
            return raw.strip().lower() not in ("false", "0", "no", "off")
    return True


def _load_env_api_keys() -> Dict[str, TenantContext]:
    if not _static_service_tokens_allowed():
        return {}
    raw = os.environ.get("FACTORY_API_KEYS", "").strip()
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    if not isinstance(parsed, dict):
        return {}
    out: Dict[str, TenantContext] = {}
    for k, v in parsed.items():
        if isinstance(k, str) and isinstance(v, dict) and v.get("tenant_id"):
            out[k] = TenantContext(
                tenant_id=str(v["tenant_id"]).strip(),
                actor=str(v.get("actor", "api-key@factory.local")).strip(),
                role=str(v.get("role", "reviewer")).strip().lower(),
            )
    return out


def get_auth_status() -> Dict[str, Any]:
    """Report active authentication mode with explicit local-demo disclosure when OIDC is unset."""
    jwks_url = _oidc_jwks_url()
    jwks_json = _oidc_jwks_json()
    oidc_configured = bool(jwks_url or jwks_json)
    issuer = (
        os.environ.get("SDL_OIDC_ISSUER", "").strip()
        or os.environ.get("OIDC_ISSUER", "").strip()
    )
    audience = (
        os.environ.get("SDL_OIDC_AUDIENCE", "").strip()
        or os.environ.get("OIDC_AUDIENCE", "").strip()
    )
    require_auth = os.environ.get("REQUIRE_AUTH", "").strip().lower() == "true"
    static_allowed = _static_service_tokens_allowed()

    if oidc_configured:
        disclosure = f"OIDC JWKS verification active ({jwks_url or 'inline JWKS JSON'})."
    else:
        disclosure = (
            "OIDC JWKS is not configured (SDL_OIDC_JWKS_URL unset); "
            "running in local demo header/HS256 fallback mode."
        )

    return {
        "mode": "oidc_jwks" if oidc_configured else "local_demo_fallback",
        "oidc_configured": oidc_configured,
        "jwks_url": jwks_url or None,
        "issuer": issuer or None,
        "audience": audience or None,
        "require_auth": require_auth,
        "static_service_tokens_allowed": static_allowed,
        "honest_disclosure": disclosure,
    }


def _extract_role_claim(claims: Mapping[str, Any]) -> str:
    raw_role = claims.get("role")
    if isinstance(raw_role, str) and raw_role.strip():
        return raw_role.strip().lower()
    raw_roles = claims.get("roles")
    if isinstance(raw_roles, list):
        for r in raw_roles:
            if isinstance(r, str) and r.strip():
                return r.strip().lower()
    return "viewer"


def _get_cached_jwks_verifier() -> Any:
    from .jwt_auth import JWKSVerifier

    jwks_url = _oidc_jwks_url()
    jwks_json = _oidc_jwks_json()
    issuer = (
        os.environ.get("SDL_OIDC_ISSUER", "").strip()
        or os.environ.get("OIDC_ISSUER", "").strip()
    )
    audience = (
        os.environ.get("SDL_OIDC_AUDIENCE", "").strip()
        or os.environ.get("OIDC_AUDIENCE", "").strip()
    )
    cache_key = (jwks_url, jwks_json, issuer, audience)
    with _JWKS_VERIFIER_LOCK:
        verifier = _JWKS_VERIFIER_CACHE.get(cache_key)
        if verifier is None:
            if len(_JWKS_VERIFIER_CACHE) >= 16:
                _JWKS_VERIFIER_CACHE.clear()
            verifier = JWKSVerifier(
                jwks_url=jwks_url or None,
                jwks_json=jwks_json or None,
                issuer=issuer or None,
                audience=audience or None,
            )
            _JWKS_VERIFIER_CACHE[cache_key] = verifier
        return verifier


def parse_tenant_context(
    headers: Dict[str, str],
    default_tenant: str = "tenant-demo",
    *,
    jwt_secret: Optional[str] = None,
    api_keys: Optional[Mapping[str, Any]] = None,
    require_auth: Optional[bool] = None,
    jwks_verifier: Optional[Any] = None,
) -> TenantContext:
    """Resolve TenantContext from Bearer JWT (OIDC JWKS or HS256), X-API-Key, or dev headers.

    Precedence:
      1. ``Authorization: Bearer <jwt>`` (dispatches RS256/EdDSA to JWKSVerifier when OIDC
         is configured, or HS256 via ``jwt_secret`` / ``JWT_SECRET`` env; rejects default dev
         HS256 secret when OIDC JWKS is configured)
      2. ``X-API-Key: <key>`` (constant-time lookup via ``api_keys`` or ``FACTORY_API_KEYS`` env
         when ``SF_ALLOW_STATIC_SERVICE_TOKENS`` is not false)
      3. Dev header fallback (``X-Tenant-Id`` / ``X-Actor-Id`` / ``X-Actor-Role``) when
         ``REQUIRE_AUTH`` env is not ``"true"`` (and ``require_auth`` is not ``True``).
    """
    from .jwt_auth import JWKSVerifier, parse_jwt_header, verify_api_key, verify_token

    norm = {k.lower(): v for k, v in headers.items()}

    auth_header = (norm.get("authorization") or "").strip()
    if auth_header:
        parts = auth_header.split(None, 1)
        if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
            raise ValueError("malformed Authorization header: expected Bearer token")
        token = parts[1].strip()
        header = parse_jwt_header(token)
        alg = str(header.get("alg") or "").strip()
        oidc_configured = bool(jwks_verifier is not None or _is_oidc_configured())

        if alg in ("RS256", "EdDSA"):
            if not oidc_configured:
                raise ValueError(f"OIDC JWKS is not configured for {alg} Bearer authentication")
            verifier = jwks_verifier if jwks_verifier is not None else _get_cached_jwks_verifier()
            claims = verifier.verify(token)
        elif alg == "HS256":
            secret = jwt_secret if jwt_secret is not None else os.environ.get("JWT_SECRET", "")
            if oidc_configured and (not secret or secret == DEFAULT_DEV_JWT_SECRET):
                raise ValueError(
                    "default dev HS256 secret is rejected when OIDC JWKS is configured"
                )
            if not secret:
                raise ValueError("JWT_SECRET is not configured for Bearer authentication")
            claims = verify_token(token, secret)
        else:
            raise ValueError(f"unsupported JWT algorithm: {alg}")

        tenant_id = str(
            claims.get("tenant_id") or claims.get("workspace") or claims.get("org_id") or ""
        ).strip()
        actor = str(
            claims.get("actor") or claims.get("sub") or claims.get("email") or ""
        ).strip()
        role = _extract_role_claim(claims)
        if not tenant_id or not actor:
            raise ValueError("JWT missing required tenant_id or actor claims")
        return TenantContext(tenant_id=tenant_id, actor=actor, role=role)

    api_key = (norm.get("x-api-key") or "").strip()
    if api_key:
        if api_keys is None and not _static_service_tokens_allowed():
            raise ValueError("static service tokens are disabled (SF_ALLOW_STATIC_SERVICE_TOKENS=false)")
        resolved_keys = api_keys if api_keys is not None else _load_env_api_keys()
        ctx = verify_api_key(api_key, resolved_keys)
        if ctx is None:
            raise ValueError("invalid API key")
        return ctx

    auth_required = (
        require_auth
        if require_auth is not None
        else os.environ.get("REQUIRE_AUTH", "").strip().lower() == "true"
    )
    if auth_required:
        raise ValueError("authentication required: provide Authorization Bearer token or X-API-Key")

    return TenantContext(
        tenant_id=norm.get("x-tenant-id", default_tenant).strip() or default_tenant,
        actor=norm.get("x-actor-id", "operator@factory.local").strip() or "operator@factory.local",
        role=norm.get("x-actor-role", "reviewer").strip().lower() or "reviewer",
    )


def require_role(ctx: TenantContext, allowed: Iterable[str]) -> bool:
    allowed_set = {r.lower() for r in allowed}
    return ctx.role.lower() in allowed_set or ctx.role.lower() == "admin"
