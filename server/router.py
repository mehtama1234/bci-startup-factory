"""Modular Versioned /api/v1/ Production Router for NeuroForge OS v4.0.

Enforces stateless HMAC-JWT authentication, RBAC permissions, strict multi-tenant isolation,
per-tenant usage metering, and live project tool execution / eSTAR / CycloneDX SBOM export.
"""
from __future__ import annotations

import time
from typing import Any, Dict, Optional, Tuple

from packages.bci_cyber_524b import audit_fda_524b_cybersecurity
from packages.bci_fda_estar_export import generate_fda_estar_manifest
from packages.bci_mcp import call_mcp_tool, list_mcp_tools
from packages.bci_prod_guard import ProdSecurityGuard
from packages.bci_storage import SQLiteProjectStore


class V1ApiRouter:
    """Modular, framework-agnostic /api/v1/ request router (used by both gateway.py and WSGI)."""

    def __init__(self, store: SQLiteProjectStore, guard: Optional[ProdSecurityGuard] = None) -> None:
        self.store = store
        self.guard = guard or ProdSecurityGuard(is_revoked_fn=store.is_token_revoked)

    def _auth_claims(self, headers: Dict[str, str]) -> Optional[Dict[str, Any]]:
        auth = ""
        for k, v in headers.items():
            if k.lower() == "authorization":
                auth = v
                break
        if auth.lower().startswith("bearer "):
            return self.guard.verify_token(auth[7:].strip())
        return None

    def dispatch(
        self,
        method: str,
        path: str,
        headers: Dict[str, str],
        body: Dict[str, Any],
    ) -> Optional[Tuple[int, Dict[str, Any]]]:
        """Handle /api/v1/* requests. Returns (status_code, json_payload) or None if not matched."""
        if not path.startswith("/api/v1/"):
            return None

        # Kubernetes Liveness & Readiness Probes (unauthenticated)
        if method == "GET" and path == "/api/v1/healthz":
            return 200, {"status": "alive", "service": "neuroforge-os-v4", "ts": round(time.time(), 3)}

        if method == "GET" and path == "/api/v1/readyz":
            tools = list_mcp_tools()
            return 200, {
                "status": "ready",
                "service": "neuroforge-os-v4",
                "mcp_tools_loaded": tools["tool_count"],
                "storage_backend": "sqlite-wal",
            }

        # Issue stateless signed JWT token for tenant workspace
        if method == "POST" and path == "/api/v1/auth/token":
            tenant_id = str(body.get("tenant_id", "")).strip() or "tenant_demo"
            actor = str(body.get("actor", "")).strip() or "founder@neuroforge.bio"
            role = str(body.get("role", "founder")).strip()
            tier = str(body.get("tier", "pro")).strip()
            ttl = int(body.get("ttl_seconds", 86_400))
            try:
                issued = self.guard.issue_token(tenant_id=tenant_id, actor=actor, role=role, tier=tier, ttl_seconds=ttl)
                return 201, {"ok": True, **issued}
            except ValueError as exc:
                return 400, {"ok": False, "error": str(exc)}

        # All remaining /api/v1/* endpoints require a valid, non-revoked Bearer token
        claims = self._auth_claims(headers)
        if not claims:
            return 401, {"ok": False, "error": "unauthorized_or_revoked_token"}

        tenant_id = str(claims["tenant_id"])
        actor = str(claims["sub"])
        role = str(claims["role"])
        tier = str(claims.get("tier", "starter"))

        if method == "POST" and path == "/api/v1/auth/revoke":
            if not self.guard.has_permission(role, "token:revoke"):
                return 403, {"ok": False, "error": "forbidden_role_permission", "required": "token:revoke"}
            self.store.revoke_token(str(claims["jti"]))
            return 200, {"ok": True, "revoked_jti": claims["jti"]}

        if method == "GET" and path == "/api/v1/usage":
            if not self.guard.has_permission(role, "usage:read"):
                return 403, {"ok": False, "error": "forbidden_role_permission", "required": "usage:read"}
            summary = self.store.usage_summary(tenant_id)
            quota = self.guard.check_quota(tier, summary["total_units"], 0)
            return 200, {"ok": True, "usage": summary, "quota": quota}

        if method == "GET" and path == "/api/v1/projects":
            if not self.guard.has_permission(role, "project:read"):
                return 403, {"ok": False, "error": "forbidden_role_permission", "required": "project:read"}
            return 200, {"ok": True, "tenant_id": tenant_id, "projects": self.store.list_projects(tenant_id)}

        if method == "POST" and path == "/api/v1/projects":
            if not self.guard.has_permission(role, "project:write"):
                return 403, {"ok": False, "error": "forbidden_role_permission", "required": "project:write"}
            name = str(body.get("name", "")).strip()
            if not name:
                return 400, {"ok": False, "error": "project_name_required"}
            proj = self.store.create_project(
                tenant_id=tenant_id,
                owner_actor=actor,
                name=name,
                modality=str(body.get("modality", "endovascular")),
                indication=str(body.get("indication", "ALS Speech & Cursor Control")),
                channels=int(body.get("channels", 16)),
                spec=body.get("spec") if isinstance(body.get("spec"), dict) else {},
            )
            self.store.record_usage(tenant_id, actor, "project_create", units=1, metadata={"project_id": proj["project_id"]})
            return 201, {"ok": True, "project": proj}

        if path.startswith("/api/v1/projects/"):
            rest = path[len("/api/v1/projects/"):].strip("/")
            parts = rest.split("/")
            pid = parts[0]

            # Strict tenant isolation: another tenant's project_id returns 404
            proj = self.store.get_project(tenant_id, pid)
            if not proj:
                return 404, {"ok": False, "error": "project_not_found"}

            if method == "GET" and len(parts) == 1:
                if not self.guard.has_permission(role, "project:read"):
                    return 403, {"ok": False, "error": "forbidden_role_permission", "required": "project:read"}
                return 200, {"ok": True, "project": proj, "runs": self.store.list_runs(tenant_id, pid)}

            if method == "POST" and len(parts) == 2 and parts[1] == "run":
                if not self.guard.has_permission(role, "tool:run"):
                    return 403, {"ok": False, "error": "forbidden_role_permission", "required": "tool:run"}
                usage = self.store.usage_summary(tenant_id)
                q = self.guard.check_quota(tier, usage["total_units"], 1)
                if not q["allowed"]:
                    return 429, {"ok": False, "error": "tenant_quota_exceeded", "quota": q}
                tool_name = str(body.get("tool", "")).strip()
                args = body.get("arguments") if isinstance(body.get("arguments"), dict) else {}
                try:
                    res = call_mcp_tool(tool_name, args)["result"]
                except Exception as exc:
                    return 400, {"ok": False, "error": str(exc)}
                run_rec = self.store.record_run(tenant_id, pid, actor, tool_name, args, res)
                self.store.record_usage(tenant_id, actor, "mcp_tool_run", units=1, metadata={"tool": tool_name, "project_id": pid})
                return 200, {"ok": True, "run": run_rec}

            if method == "GET" and len(parts) == 3 and parts[1] == "export" and parts[2] == "estar":
                if not self.guard.has_permission(role, "export:download"):
                    return 403, {"ok": False, "error": "forbidden_role_permission", "required": "export:download"}
                manifest = generate_fda_estar_manifest(startup_slug=proj["name"].lower().replace(" ", "-"))
                manifest["project_id"] = pid
                manifest["tenant_id"] = tenant_id
                self.store.record_usage(tenant_id, actor, "export_estar", units=1, metadata={"project_id": pid})
                return 200, {"ok": True, "estar_manifest": manifest}

            if method == "GET" and len(parts) == 3 and parts[1] == "export" and parts[2] == "sbom":
                if not self.guard.has_permission(role, "export:download"):
                    return 403, {"ok": False, "error": "forbidden_role_permission", "required": "export:download"}
                cyber = audit_fda_524b_cybersecurity(device_name=proj["name"])
                self.store.record_usage(tenant_id, actor, "export_sbom", units=1, metadata={"project_id": pid})
                return 200, {"ok": True, "project_id": pid, "tenant_id": tenant_id, "cyclonedx_sbom": cyber["cyclonedx_sbom"], "cyber_audit_sha256": cyber["cyber_audit_sha256"]}

        return 404, {"ok": False, "error": "v1_route_not_found", "path": path}
