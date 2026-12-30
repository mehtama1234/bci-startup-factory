"""Base Stdlib Threading HTTP Server Factory shared by all 5 startups."""
from __future__ import annotations

import json
import mimetypes
import os
import time
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple, Union
from urllib.parse import urlparse, parse_qs

from .auth import TenantContext, get_auth_status, parse_tenant_context
from .billing import BillingEngine, PLANS
from .enterprise_extras import (
    LeadAndEventStore,
    RuntimeMetrics,
    SlidingWindowRateLimiter,
    build_agent_card,
    build_agent_llms_txt,
    load_or_synthesize_openapi,
)
from .ledger import AuditLedger
from .metering import MeteringTracker
from .onboarding import TenantRegistry
from .pg_store import get_persistence_status
from packages.enterprise_hardening import (
    require_role,
    sign_record,
    verify_signed_record,
    verify_stripe_signature,
)
import uuid


@dataclass
class RawResponse:
    status: int
    body: bytes
    content_type: str
    headers: Dict[str, str] = field(default_factory=dict)


RouteHandler = Callable[[Dict[str, Any], TenantContext, Dict[str, list[str]]], Union[Tuple[int, Any], RawResponse]]


def json_response(status: int, data: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    return status, data


class FactoryAppServer:
    """Reusable HTTP/REST + static UI server with built-in /health, /api/audit, /api/metrics, /api/billing/*, /api/tenants/*."""

    def __init__(
        self,
        app_name: str,
        app_dir: Path,
        factory_root: Path,
        ledger: AuditLedger,
        metering: MeteringTracker,
        *,
        billing: Optional[BillingEngine] = None,
        tenants: Optional[TenantRegistry] = None,
        jobs: Optional[Any] = None,
        stripe_api_key: Optional[str] = None,
        webhook_secret: Optional[str] = None,
        jwt_secret: Optional[str] = None,
    ) -> None:
        self.app_name = app_name
        self.app_dir = Path(app_dir)
        self.factory_root = Path(factory_root)
        self.ledger = ledger
        self.metering = metering
        resolved_wh_secret = (
            webhook_secret
            if webhook_secret is not None
            else (os.environ.get("STRIPE_WEBHOOK_SECRET", "").strip() or "whsec_factory_dev")
        )
        resolved_jwt_secret = (
            jwt_secret
            if jwt_secret is not None
            else (os.environ.get("JWT_SECRET", "").strip() or "factory-dev-jwt-secret")
        )
        ledger_db = getattr(ledger, "_db_path", None)
        env_tenants_db = os.environ.get("SF_TENANTS_DB_PATH", "").strip()
        tenants_db = (
            ledger_db
            if isinstance(ledger_db, str) and ledger_db
            else (env_tenants_db or ":memory:")
        )
        self.billing = billing or BillingEngine(
            metering,
            stripe_api_key=stripe_api_key,
            webhook_secret=resolved_wh_secret,
        )
        self.tenants = tenants or TenantRegistry(
            db_path=tenants_db,
            jwt_secret=resolved_jwt_secret,
        )
        leads_db = (
            str(Path(tenants_db).with_name(f"{Path(tenants_db).stem}_leads.sqlite3"))
            if tenants_db != ":memory:"
            else ":memory:"
        )
        self.lead_store = LeadAndEventStore(db_path=leads_db)
        self.rate_limiter = SlidingWindowRateLimiter(default_per_min=600)
        self.rt_metrics = RuntimeMetrics(self.app_name)
        if jobs is not None:
            self.jobs = jobs
        else:
            from packages.science_kernel.jobs import AsyncScienceJobRunner

            self.jobs = AsyncScienceJobRunner(db_path=tenants_db)
        if hasattr(ledger, "close"):
            _orig_close = ledger.close
            close_tenants = tenants is None
            close_jobs = jobs is None

            def _close_with_tenants() -> None:
                try:
                    self.lead_store.close()
                except Exception:
                    pass
                if close_tenants:
                    try:
                        self.tenants.close()
                    except Exception:
                        pass
                if close_jobs:
                    try:
                        self.jobs.close()
                    except Exception:
                        pass
                _orig_close()

            ledger.close = _close_with_tenants  # type: ignore[method-assign]
        self._routes: Dict[Tuple[str, str], RouteHandler] = {}
        self._raw_routes: set[Tuple[str, str]] = set()
        self._prefix_routes: list[Tuple[str, str, Callable[..., Union[Tuple[int, Any], RawResponse]]]] = []
        self._register_kernel_routes()

    def _register_kernel_routes(self) -> None:
        def health(_body: Dict[str, Any], ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            return 200, {
                "status": "ok",
                "service": self.app_name,
                "tenant_id": ctx.tenant_id,
                "timestamp": round(time.time(), 3),
                "audit_valid": self.ledger.verify_chain(tenant_id=ctx.tenant_id)["valid"],
                "persistence_mode": get_persistence_status()["mode"],
                "enterprise_hardening": True,
                "cfr_part11_signing": "HMAC-SHA256",
                "rbac_enforced": True,
            }

        def get_audit(_body: Dict[str, Any], ctx: TenantContext, q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            domain = q.get("domain", [None])[0]
            return 200, {
                "entries": self.ledger.list_entries(
                    tenant_id=ctx.tenant_id,
                    domain=domain,
                    limit=100,
                )
            }

        def verify_audit(_body: Dict[str, Any], ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            return 200, self.ledger.verify_chain(tenant_id=ctx.tenant_id)

        def export_audit(_body: Dict[str, Any], ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            return 200, self.ledger.sign_export(tenant_id=ctx.tenant_id)

        def get_metrics(_body: Dict[str, Any], _ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            return 200, self.metering.snapshot()

        def get_prometheus_metrics(_body: Dict[str, Any], _ctx: TenantContext, _q: Dict[str, list[str]]) -> RawResponse:
            return RawResponse(
                status=200,
                body=self.rt_metrics.render_prometheus().encode("utf-8"),
                content_type="text/plain; version=0.0.4; charset=utf-8",
            )

        def get_llms_txt(_body: Dict[str, Any], _ctx: TenantContext, _q: Dict[str, list[str]]) -> RawResponse:
            p = self.app_dir / "llms.txt"
            txt = p.read_text(encoding="utf-8") if p.is_file() else build_agent_llms_txt(self.app_name, self.app_name, "hardware_studio")
            return RawResponse(status=200, body=txt.encode("utf-8"), content_type="text/plain; charset=utf-8")

        def get_agent_card(_body: Dict[str, Any], _ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            return 200, build_agent_card(self.app_name, self.app_name, "hardware_studio")

        def get_openapi_json(_body: Dict[str, Any], _ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            return 200, load_or_synthesize_openapi(self.app_dir, self.app_name, self.app_name, "hardware_studio")

        def post_lead(body: Dict[str, Any], _ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            try:
                return 201, self.lead_store.record_lead(self.app_name, body)
            except ValueError as exc:
                return 400, {"ok": False, "error": str(exc)}

        def get_leads_summary(_body: Dict[str, Any], _ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            return 200, self.lead_store.leads_summary(self.app_name)

        def post_event(body: Dict[str, Any], _ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            try:
                return 201, self.lead_store.record_event(self.app_name, body)
            except ValueError as exc:
                return 400, {"ok": False, "error": str(exc)}

        def get_events_summary(_body: Dict[str, Any], _ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            return 200, self.lead_store.events_summary(self.app_name)

        def post_compliance_sign(body: Dict[str, Any], ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            denied = require_role({"role": getattr(ctx, "role", "admin")}, ("founder", "admin", "owner", "member", "operator", "engineer", "reviewer"))
            if denied:
                return denied["status"], denied
            payload_obj = body.get("payload")
            if not isinstance(payload_obj, dict) or not payload_obj:
                return 400, {"ok": False, "error": "payload_must_be_non_empty_object"}
            signed = sign_record(payload_obj)
            self.ledger.append(
                tenant_id=ctx.tenant_id,
                domain="compliance",
                actor=ctx.actor,
                action="cfr_part11_record_signed",
                resource_id=signed["signature_hmac_sha256"][:16],
                payload={"key_id": signed["key_id"], "algorithm": signed["algorithm"]},
            )
            return 200, signed

        def post_compliance_verify(body: Dict[str, Any], _ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            payload_obj = body.get("payload")
            sig = str(body.get("signature_hmac_sha256") or body.get("signature") or "")
            if not isinstance(payload_obj, dict) or not payload_obj:
                return 400, {"ok": False, "error": "payload_must_be_non_empty_object"}
            return 200, verify_signed_record(payload_obj, sig)

        self.route("GET", "/metrics", get_prometheus_metrics)
        self.route("GET", "/llms.txt", get_llms_txt)
        self.route("GET", "/.well-known/agent.json", get_agent_card)
        self.route("GET", "/openapi.json", get_openapi_json)
        self.route("POST", "/api/leads", post_lead)
        self.route("GET", "/api/leads/summary", get_leads_summary)
        self.route("POST", "/api/events", post_event)
        self.route("GET", "/api/events/summary", get_events_summary)
        self.route("POST", "/api/compliance/sign-record", post_compliance_sign)
        self.route("POST", "/api/compliance/verify-record", post_compliance_verify)

        def register_tenant(body: Dict[str, Any], _ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            try:
                result = self.tenants.register_tenant(
                    org_name=body.get("org_name", ""),
                    email=body.get("email", ""),
                    plan=body.get("plan", "pilot"),
                    role=body.get("role", "admin"),
                )
            except ValueError as exc:
                return 400, {"error": "invalid_registration", "detail": str(exc)}
            self.ledger.append(
                tenant_id=result["tenant_id"],
                domain="onboarding",
                actor=result["email"],
                action="tenant_registered",
                resource_id=result["tenant_id"],
                payload={
                    "org_name": result["org_name"],
                    "plan": result["plan"],
                    "role": result["role"],
                },
            )
            return 200, result

        def get_billing_plans(_body: Dict[str, Any], _ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            return 200, {"plans": PLANS}

        def get_billing_usage(_body: Dict[str, Any], ctx: TenantContext, q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            tenant_id = (q.get("tenant_id", [None])[0] or ctx.tenant_id).strip()
            plan_id = q.get("plan_id", [None])[0] or q.get("plan", [None])[0]
            if not plan_id:
                tenant_rec = self.tenants.get_tenant(tenant_id)
                plan_id = tenant_rec["plan"] if tenant_rec else "pilot"
            try:
                return 200, self.billing.usage_summary(tenant_id=tenant_id, plan_id=plan_id)
            except ValueError as exc:
                return 400, {"error": "invalid_billing_query", "detail": str(exc)}

        def post_billing_checkout(body: Dict[str, Any], ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            tenant_id = str(body.get("tenant_id") or ctx.tenant_id).strip()
            plan_id = str(body.get("plan_id") or body.get("plan") or "pilot").strip()
            success_url = str(body.get("success_url") or "https://app.startupfactory.local/billing/success").strip()
            cancel_url = str(body.get("cancel_url") or "https://app.startupfactory.local/billing/cancel").strip()
            try:
                session = self.billing.create_checkout_session(
                    tenant_id=tenant_id,
                    plan_id=plan_id,
                    success_url=success_url,
                    cancel_url=cancel_url,
                )
            except ValueError as exc:
                return 400, {"error": "invalid_checkout_request", "detail": str(exc)}
            self.ledger.append(
                tenant_id=tenant_id,
                domain="billing",
                actor=ctx.actor,
                action="checkout_session_created",
                resource_id=session["session_id"],
                payload={
                    "plan_id": session["plan_id"],
                    "amount_usd": session["amount_usd"],
                    "mode": session["mode"],
                },
            )
            return 200, session

        def post_billing_webhook(
            body: Dict[str, Any],
            ctx: TenantContext,
            _q: Dict[str, list[str]],
            *,
            raw_body: Optional[bytes] = None,
            headers: Optional[Dict[str, str]] = None,
        ) -> Tuple[int, Dict[str, Any]]:
            norm_hdrs = {k.lower(): v for k, v in (headers or {}).items()}
            sig_header = norm_hdrs.get("stripe-signature") or norm_hdrs.get("x-stripe-signature") or ""
            payload_bytes = (
                raw_body
                if raw_body is not None
                else json.dumps(body, separators=(",", ":"), sort_keys=True).encode("utf-8")
            )
            wh_verified = self.billing.verify_webhook(payload_bytes, sig_header)
            if not wh_verified and "t=" in sig_header and "v1=" in sig_header:
                wh_verified, _reason = verify_stripe_signature(
                    payload_bytes,
                    sig_header,
                    webhook_secret=getattr(self.billing, "_webhook_secret", None),
                )
            if not wh_verified:
                return 400, {"error": "invalid_signature", "verified": False}
            event_id = str(body.get("id") or f"evt_{int(time.time())}")
            event_type = str(body.get("type") or "stripe.webhook")
            data_obj = body.get("data", {}).get("object", {}) if isinstance(body.get("data"), dict) else {}
            metadata = data_obj.get("metadata", {}) if isinstance(data_obj, dict) else {}
            tenant_id = str(
                (metadata.get("tenant_id") if isinstance(metadata, dict) else None)
                or (data_obj.get("client_reference_id") if isinstance(data_obj, dict) else None)
                or ctx.tenant_id
            )
            self.ledger.append(
                tenant_id=tenant_id,
                domain="billing",
                actor="stripe-webhook",
                action="webhook_verified",
                resource_id=event_id,
                payload={"event_type": event_type, "verified": True},
            )
            return 200, {
                "received": True,
                "verified": True,
                "event_id": event_id,
                "event_type": event_type,
            }

        def post_jobs(body: Dict[str, Any], ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            from packages.science_kernel.jobs import GpuRunnerClient

            job_type = str(body.get("job_type") or "science_task").strip() or "science_task"
            domain = str(body.get("domain") or self.app_name).strip() or self.app_name
            idem_raw = body.get("idempotency_key")
            idempotency_key = str(idem_raw).strip() if isinstance(idem_raw, str) and idem_raw.strip() else None
            payload = body.get("payload") if isinstance(body.get("payload"), dict) else dict(body)

            def _task() -> Dict[str, Any]:
                gpu = GpuRunnerClient()
                if job_type == "gpu_dispatch" or "engine" in payload:
                    return gpu.dispatch(
                        str(payload.get("engine") or "boltz-2"),
                        payload,
                    )
                return {
                    "job_type": job_type,
                    "domain": domain,
                    "payload": payload,
                    "runtime_mode": gpu.health()["mode"],
                    "status": "completed",
                }

            rec = self.jobs.submit(
                tenant_id=ctx.tenant_id,
                job_type=job_type,
                fn=_task,
                domain=domain,
                idempotency_key=idempotency_key,
                payload=payload,
            )
            return 202, {
                **rec,
                "poll_url": f"/api/jobs/{rec['job_id']}",
            }

        def list_jobs(_body: Dict[str, Any], ctx: TenantContext, q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            try:
                limit = int(q.get("limit", ["50"])[0])
            except (TypeError, ValueError):
                limit = 50
            return 200, {
                "tenant_id": ctx.tenant_id,
                "jobs": self.jobs.list_jobs(tenant_id=ctx.tenant_id, limit=limit),
            }

        def get_job(suffix: str, _body: Dict[str, Any], ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            job_id = suffix.strip("/")
            rec = self.jobs.get(job_id, tenant_id=ctx.tenant_id)
            if rec is None:
                return 404, {"error": "job_not_found", "job_id": job_id}
            return 200, rec

        def get_runtime_status(_body: Dict[str, Any], ctx: TenantContext, _q: Dict[str, list[str]]) -> Tuple[int, Dict[str, Any]]:
            from packages.science_kernel.jobs import GpuRunnerClient
            from packages.science_kernel.signing import load_signing_key

            return 200, {
                "service": self.app_name,
                "tenant_id": ctx.tenant_id,
                "persistence": get_persistence_status(),
                "auth": get_auth_status(),
                "signing": load_signing_key().public_summary(),
                "gpu_runner": GpuRunnerClient().health(),
            }

        self.route("GET", "/health", health)
        self.route("GET", "/api/health", health)
        self.route("GET", "/api/audit", get_audit)
        self.route("GET", "/api/audit/verify", verify_audit)
        self.route("GET", "/api/audit/export", export_audit)
        self.route("GET", "/api/metrics", get_metrics)
        self.route("POST", "/api/tenants/register", register_tenant)
        self.route("GET", "/api/billing/plans", get_billing_plans)
        self.route("GET", "/api/billing/usage", get_billing_usage)
        self.route("POST", "/api/billing/checkout", post_billing_checkout)
        self.route("POST", "/api/billing/webhook", post_billing_webhook)
        self.route("POST", "/api/jobs", post_jobs)
        self.route("GET", "/api/jobs", list_jobs)
        self.prefix_route("GET", "/api/jobs/", get_job)
        self.route("GET", "/api/runtime-status", get_runtime_status)

    def route(self, method: str, path: str, fn: RouteHandler) -> None:
        self._routes[(method.upper(), path)] = fn

    def raw_route(
        self,
        method: str,
        path: str,
        fn: Callable[..., Union[Tuple[int, Any], RawResponse]],
    ) -> None:
        """Register a route that receives raw_body and headers without JSON-only body assumptions."""
        key = (method.upper(), path)
        self._routes[key] = fn  # type: ignore[assignment]
        self._raw_routes.add(key)

    def prefix_route(self, method: str, prefix: str, fn: Callable[..., Union[Tuple[int, Any], RawResponse]]) -> None:
        self._prefix_routes.append((method.upper(), prefix, fn))

    def build_http_server(self, host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
        parent = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:
                pass

            def _send_bytes(
                self,
                status: int,
                data: bytes,
                content_type: str,
                extra_headers: Optional[Dict[str, str]] = None,
            ) -> None:
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "SAMEORIGIN")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
                self.send_header("Strict-Transport-Security", "max-age=63072000; includeSubDomains; preload")
                self.send_header(
                    "Content-Security-Policy",
                    "default-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; img-src 'self' data: blob:; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'self';",
                )
                self.send_header("X-Request-Id", getattr(self, "_req_id", f"req_{uuid.uuid4().hex[:16]}"))
                self.send_header("Cache-Control", "no-store")
                if extra_headers:
                    for key, value in extra_headers.items():
                        if key.lower() not in {"content-type", "content-length"}:
                            self.send_header(key, value)
                self.end_headers()
                self.wfile.write(data)

            def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
                raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self._send_bytes(status, raw, "application/json; charset=utf-8")

            def _send_result(self, result: Any) -> None:
                if isinstance(result, RawResponse):
                    self._send_bytes(result.status, result.body, result.content_type, result.headers)
                    return
                status, payload = result
                if isinstance(payload, RawResponse):
                    self._send_bytes(status, payload.body, payload.content_type, payload.headers)
                else:
                    self._send_json(status, payload)

            def _serve_file(self, file_path: Path) -> bool:
                if not file_path.exists() or not file_path.is_file():
                    return False
                if file_path.suffix.lower() == ".md":
                    ctype = "text/markdown; charset=utf-8"
                else:
                    ctype, _ = mimetypes.guess_type(str(file_path))
                    if not ctype:
                        ctype = "application/octet-stream"
                    if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
                        ctype += "; charset=utf-8"
                self._send_bytes(200, file_path.read_bytes(), ctype)
                return True

            def _resolve_tenant_context(self, path: str, raw_headers: Dict[str, str]) -> Optional[TenantContext]:
                norm = {k.lower(): v for k, v in raw_headers.items()}
                if norm.get("authorization"):
                    try:
                        return parse_tenant_context(raw_headers, jwt_secret=parent.tenants.jwt_secret)
                    except ValueError as exc:
                        self._send_json(401, {"error": "unauthorized", "detail": str(exc)})
                        return None
                if norm.get("x-api-key"):
                    ctx = parent.tenants.verify_api_key(norm["x-api-key"])
                    if ctx is not None:
                        return ctx
                    try:
                        return parse_tenant_context(raw_headers, jwt_secret=parent.tenants.jwt_secret)
                    except ValueError as exc:
                        self._send_json(401, {"error": "unauthorized", "detail": str(exc)})
                        return None
                try:
                    return parse_tenant_context(raw_headers, jwt_secret=parent.tenants.jwt_secret)
                except ValueError as exc:
                    if path in (
                        "/health",
                        "/api/health",
                        "/metrics",
                        "/llms.txt",
                        "/.well-known/agent.json",
                        "/openapi.json",
                        "/api/leads",
                        "/api/leads/summary",
                        "/api/events",
                        "/api/events/summary",
                        "/api/tenants/register",
                        "/api/billing/plans",
                        "/api/billing/webhook",
                    ):
                        return TenantContext("tenant-demo", "operator@factory.local", "reviewer")
                    self._send_json(401, {"error": "unauthorized", "detail": str(exc)})
                    return None

            def _handle(self, method: str) -> None:
                t0 = time.perf_counter()
                parsed = urlparse(self.path)
                path = parsed.path
                query = parse_qs(parsed.query)
                raw_headers = dict(self.headers.items())
                ctx = self._resolve_tenant_context(path, raw_headers)
                if ctx is None:
                    return

                if method == "GET":
                    if path in ("/", "/landing", "/landing.html"):
                        if self._serve_file(parent.app_dir / "landing.html"):
                            return
                    if path in ("/app", "/app.html"):
                        if self._serve_file(parent.app_dir / "app.html"):
                            return
                    if path in ("/deck", "/deck.html"):
                        if self._serve_file(parent.app_dir / "deck.html"):
                            return
                    if path in ("/whitepaper", "/whitepaper.html"):
                        if self._serve_file(parent.app_dir / "whitepaper.html"):
                            return
                    if path in ("/WHITEPAPER.md", "/whitepaper.md"):
                        if self._serve_file(parent.app_dir / "WHITEPAPER.md"):
                            return
                    if path in ("/one-pager", "/one-pager.html", "/one_pager.html"):
                        if self._serve_file(parent.app_dir / "one_pager.html"):
                            return
                    if path.startswith("/ux-kit/"):
                        rel = path[len("/ux-kit/"):]
                        if ".." not in rel and self._serve_file(parent.factory_root / "packages" / "ux-kit" / rel):
                            return
                    if path.startswith("/sd-kit/"):
                        rel = path[len("/sd-kit/"):]
                        if ".." not in rel and self._serve_file(parent.factory_root / "docs" / "sd-kit" / rel):
                            return
                    if path.startswith("/deck-kit/"):
                        rel = path[len("/deck-kit/"):]
                        if ".." not in rel and self._serve_file(parent.factory_root / "packages" / "deck-kit" / rel):
                            return
                    if path.startswith("/whitepaper-kit/"):
                        rel = path[len("/whitepaper-kit/"):]
                        if ".." not in rel and self._serve_file(parent.factory_root / "packages" / "whitepaper-kit" / rel):
                            return

                body: Dict[str, Any] = {}
                raw_body = b""
                is_raw_route = (method, path) in parent._raw_routes
                is_webhook = method == "POST" and path == "/api/billing/webhook"
                if method in ("POST", "PUT", "PATCH"):
                    try:
                        length = int(self.headers.get("Content-Length", "0") or "0")
                    except ValueError:
                        self._send_json(
                            400,
                            {
                                "error": "invalid_content_length",
                                "detail": "Content-Length header must be a valid integer.",
                                "guidance": "Send a valid numeric Content-Length header.",
                            },
                        )
                        return
                    if length < 0:
                        self._send_json(
                            400,
                            {
                                "error": "invalid_content_length",
                                "detail": "Content-Length header cannot be negative.",
                                "guidance": "Send a non-negative Content-Length header.",
                            },
                        )
                        return
                    if length > 5_242_880:
                        self.close_connection = True
                        self._send_json(
                            413,
                            {
                                "error": "payload_too_large",
                                "detail": f"Request body ({length} bytes) exceeds the 5 MB (5,242,880 bytes) HTTP transport cap.",
                                "guidance": "Reduce the uploaded file below 2 MB (2,097,152 bytes).",
                            },
                        )
                        return
                    if length > 0:
                        raw_body = self.rfile.read(length)
                        ctype = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
                        if is_raw_route:
                            if ctype == "application/json" or ctype.endswith("+json"):
                                if b"\x00" in raw_body:
                                    self._send_json(
                                        400,
                                        {
                                            "error": "invalid_encoding",
                                            "detail": "JSON request body contains NUL bytes.",
                                            "guidance": "Remove binary or NUL bytes and upload plain UTF-8 text.",
                                        },
                                    )
                                    return
                                try:
                                    decoded_text = raw_body.decode("utf-8")
                                except UnicodeDecodeError:
                                    self._send_json(
                                        400,
                                        {
                                            "error": "invalid_encoding",
                                            "detail": "JSON request body is not valid UTF-8.",
                                            "guidance": "Encode the JSON payload as UTF-8 and upload again.",
                                        },
                                    )
                                    return
                                try:
                                    parsed_json = json.loads(decoded_text)
                                except json.JSONDecodeError as exc:
                                    self._send_json(
                                        400,
                                        {
                                            "error": "malformed_json",
                                            "detail": f"Invalid JSON syntax: {exc.msg}.",
                                            "guidance": "Send a valid JSON object such as {\"filename\": \"sample.csv\", \"content\": \"...\"}.",
                                        },
                                    )
                                    return
                                if not isinstance(parsed_json, dict):
                                    self._send_json(
                                        400,
                                        {
                                            "error": "invalid_json_body",
                                            "detail": "JSON request body must be a JSON object, not a list or scalar.",
                                            "guidance": "Wrap your upload payload in a JSON object {...} with 'filename' and 'content' fields.",
                                        },
                                    )
                                    return
                                body = parsed_json
                        else:
                            try:
                                body = json.loads(raw_body.decode("utf-8"))
                            except (json.JSONDecodeError, UnicodeDecodeError):
                                self._send_json(400, {"error": "invalid_json"})
                                return
                            if not isinstance(body, dict) and not is_webhook:
                                self._send_json(400, {"error": "invalid_json_body", "detail": "JSON request body must be an object"})
                                return

                parent.metering.inc("requests_total")
                handler = parent._routes.get((method, path))
                if handler:
                    try:
                        if is_raw_route or is_webhook:
                            result: Any = handler(body, ctx, query, raw_body=raw_body, headers=raw_headers)  # type: ignore[call-arg]
                        else:
                            result = handler(body, ctx, query)
                    except Exception as exc:  # noqa: BLE001
                        result = (500, {"error": "internal_error", "detail": str(exc)})
                    parent.metering.observe_latency((time.perf_counter() - t0) * 1000.0)
                    self._send_result(result)
                    return

                for m, pref, pfn in parent._prefix_routes:
                    if m == method and path.startswith(pref):
                        suffix = path[len(pref):]
                        try:
                            result = pfn(suffix, body, ctx, query)
                        except Exception as exc:  # noqa: BLE001
                            result = (500, {"error": "internal_error", "detail": str(exc)})
                        parent.metering.observe_latency((time.perf_counter() - t0) * 1000.0)
                        self._send_result(result)
                        return

                self._send_json(404, {"error": "not_found", "path": path})

            def do_GET(self) -> None:
                self._req_id = (self.headers.get("X-Request-Id") or "").strip() or f"req_{uuid.uuid4().hex[:16]}"
                t0 = time.perf_counter()
                client_ip = self.client_address[0] if self.client_address else "local"
                rl_bucket = self.headers.get("X-RateLimit-Bucket") or self.headers.get("X-API-Key") or client_ip
                allowed, _rem, retry_after = parent.rate_limiter.check(str(rl_bucket))
                if not allowed:
                    parent.rt_metrics.record(429, (time.perf_counter() - t0) * 1000.0)
                    self._send_bytes(
                        429,
                        json.dumps({"error": "rate_limit_exceeded", "retry_after_seconds": retry_after}).encode("utf-8"),
                        "application/json; charset=utf-8",
                        {"Retry-After": str(retry_after), "X-RateLimit-Remaining": "0"},
                    )
                    return
                self._handle("GET")
                parent.rt_metrics.record(200, (time.perf_counter() - t0) * 1000.0)

            def do_POST(self) -> None:
                self._req_id = (self.headers.get("X-Request-Id") or "").strip() or f"req_{uuid.uuid4().hex[:16]}"
                t0 = time.perf_counter()
                client_ip = self.client_address[0] if self.client_address else "local"
                rl_bucket = self.headers.get("X-RateLimit-Bucket") or self.headers.get("X-API-Key") or client_ip
                allowed, _rem, retry_after = parent.rate_limiter.check(str(rl_bucket))
                if not allowed:
                    parent.rt_metrics.record(429, (time.perf_counter() - t0) * 1000.0)
                    self._send_bytes(
                        429,
                        json.dumps({"error": "rate_limit_exceeded", "retry_after_seconds": retry_after}).encode("utf-8"),
                        "application/json; charset=utf-8",
                        {"Retry-After": str(retry_after), "X-RateLimit-Remaining": "0"},
                    )
                    return
                self._handle("POST")
                parent.rt_metrics.record(200, (time.perf_counter() - t0) * 1000.0)

            def do_PUT(self) -> None:
                self._req_id = (self.headers.get("X-Request-Id") or "").strip() or f"req_{uuid.uuid4().hex[:16]}"
                self._handle("PUT")

        class _HardenedHTTPServer(ThreadingHTTPServer):
            request_queue_size = 128
            daemon_threads = True

        return _HardenedHTTPServer((host, port), Handler)
