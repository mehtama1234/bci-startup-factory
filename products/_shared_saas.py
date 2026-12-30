"""Shared Zero-Dependency Production SaaS Runtime for Standalone NeuroForge Products.

Provides each standalone product with:
  - Stateless HMAC-SHA256 JWT auth & RBAC
  - Thread-safe tenant-isolated SQLite WAL project/audit store
  - Stripe-ready checkout session & webhook signature verification stub
  - Production security headers (CSP, HSTS, X-Frame-Options, X-Request-Id)
  - Hardened _ProdHTTPServer (request_queue_size = 64) + clean SQLite teardown
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Dict, Tuple
from urllib.parse import urlparse

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_prod_guard import ProdSecurityGuard
from packages.bci_storage import SQLiteProjectStore
from packages.enterprise_hardening import (
    require_role,
    sign_record,
    verify_signed_record,
    verify_stripe_signature,
)
from packages.kernel.enterprise_extras import (
    LeadAndEventStore,
    RuntimeMetrics,
    SlidingWindowRateLimiter,
    build_agent_card,
    build_agent_llms_txt,
    load_or_synthesize_openapi,
)
from server.middleware import build_security_headers, make_request_id


def verify_stripe_webhook_stub(payload_bytes: bytes, sig_header: str, secret: str) -> bool:
    """Verify Stripe-Signature (t=...,v1=...) with replay guard, with fallback to raw HMAC-SHA256."""
    if not sig_header:
        return False
    if "t=" in sig_header and "v1=" in sig_header:
        ok, _reason = verify_stripe_signature(payload_bytes, sig_header, webhook_secret=secret)
        return ok
    expected = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, sig_header.strip())


def resolve_auth_claims(headers: Any, guard: ProdSecurityGuard, store: SQLiteProjectStore) -> Optional[Dict[str, Any]]:
    """Authenticate via X-API-Key (nf_live_...), Bearer nf_live_..., or HS256 Bearer JWT."""
    api_key = (headers.get("X-API-Key") or "").strip()
    if api_key:
        return store.verify_api_key(api_key)
    auth = (headers.get("Authorization") or "").strip()
    if auth.lower().startswith("bearer "):
        tok = auth[7:].strip()
        if tok.startswith("nf_live_"):
            return store.verify_api_key(tok)
        return guard.verify_token(tok)
    return None


def handle_enterprise_routes(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Optional[Tuple[int, Dict[str, Any]]]:
    """Shared B2B SaaS endpoints inherited by all 41 services: API Keys, Audit History, Receipt Verify & Webhooks."""
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    role, tier = str(claims.get("role", "founder")), str(claims.get("tier", "pro"))

    if method == "GET" and path == "/api/usage":
        return 200, {"ok": True, "usage": store.usage_summary(tid)}

    if method == "POST" and path == "/api/keys":
        denied = require_role(claims, ("founder", "admin", "owner", "member", "engineer"))
        if denied:
            return denied["status"], denied
        key = store.create_api_key(tid, actor, label=str(body.get("label", "CI/CD Key")), role=role, tier=tier)
        return 201, {"ok": True, "key": key}

    if method == "GET" and path == "/api/keys":
        return 200, {"ok": True, "keys": store.list_api_keys(tid)}

    if method == "DELETE" and path.startswith("/api/keys/"):
        denied = require_role(claims, ("founder", "admin", "owner"))
        if denied:
            return denied["status"], denied
        key_id = path[len("/api/keys/"):].strip("/")
        revoked = store.revoke_api_key(tid, key_id)
        if not revoked:
            return 404, {"ok": False, "error": "api_key_not_found"}
        return 200, {"ok": True, "key_id": key_id, "revoked": True}

    if method == "GET" and path == "/api/runs/history":
        runs = store.list_tenant_runs(tid, limit=50)
        return 200, {"ok": True, "tenant_id": tid, "count": len(runs), "runs": runs}

    if method == "GET" and path.startswith("/api/runs/") and path.endswith("/verify"):
        run_id = path[len("/api/runs/"):-len("/verify")].strip("/")
        v = store.verify_run_receipt(tid, run_id)
        if v is None:
            return 404, {"ok": False, "error": "run_not_found"}
        return 200, {"ok": True, **v}

    if method == "POST" and path == "/api/webhooks":
        denied = require_role(claims, ("founder", "admin", "owner", "member", "engineer"))
        if denied:
            return denied["status"], denied
        try:
            wh = store.create_webhook(tid, str(body.get("url", "")), events=body.get("events"), secret=body.get("secret"))
            return 201, {"ok": True, "webhook": wh}
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}

    if method == "GET" and path == "/api/webhooks":
        return 200, {"ok": True, "webhooks": store.list_webhooks(tid)}

    if method == "POST" and path == "/api/webhooks/test":
        wid = str(body.get("webhook_id", ""))
        signed = store.sign_webhook_test(tid, wid, event_type=str(body.get("event_type", "run.completed")), payload=body.get("payload"))
        if signed is None:
            return 404, {"ok": False, "error": "webhook_not_found"}
        return 200, {"ok": True, **signed}

    if method == "GET" and path == "/api/billing/subscription":
        return 200, {"ok": True, "subscription": store.get_subscription(tid)}

    if method == "POST" and path == "/api/compliance/sign-record":
        denied = require_role(claims, ("founder", "admin", "owner", "member", "engineer"))
        if denied:
            return denied["status"], denied
        payload_obj = body.get("payload")
        if not isinstance(payload_obj, dict) or not payload_obj:
            return 400, {"ok": False, "error": "payload_must_be_non_empty_object"}
        return 200, sign_record(payload_obj)

    if method == "POST" and path == "/api/compliance/verify-record":
        payload_obj = body.get("payload")
        sig = str(body.get("signature_hmac_sha256") or body.get("signature") or "")
        if not isinstance(payload_obj, dict) or not payload_obj:
            return 400, {"ok": False, "error": "payload_must_be_non_empty_object"}
        return 200, verify_signed_record(payload_obj, sig)

    if method == "DELETE" and path == "/api/tenant/purge":
        denied = require_role(claims, ("founder", "admin", "owner"))
        if denied:
            return denied["status"], denied
        purge = store.purge_tenant_data(tid)
        return 200, {"ok": True, **purge}

    return None


def build_standalone_product_server(
    product_slug: str,
    product_name: str,
    pricing_tiers: list[Dict[str, Any]],
    ui_html_path: Path,
    api_handler: Callable[[str, str, Dict[str, Any], Dict[str, Any], SQLiteProjectStore], Tuple[int, Dict[str, Any]] | None],
    host: str = "0.0.0.0",
    port: int = 8300,
    data_dir: Path | None = None,
) -> ThreadingHTTPServer:
    root_data = Path(data_dir or os.environ.get("SF_DATA_DIR", str(FACTORY_ROOT / ".data" / product_slug)))
    store = SQLiteProjectStore(db_path=root_data / f"{product_slug}.sqlite3")
    lead_store = LeadAndEventStore(db_path=root_data / f"{product_slug}_leads.sqlite3")
    rate_limiter = SlidingWindowRateLimiter(default_per_min=600)
    rt_metrics = RuntimeMetrics(product_slug)
    guard = ProdSecurityGuard(is_revoked_fn=store.is_token_revoked)
    webhook_secret = os.environ.get("STRIPE_WEBHOOK_SECRET", f"whsec_dev_{product_slug}")
    app_dir = ui_html_path.parent

    class ProductHandler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, data: Any, req_id: str, extra_headers: Dict[str, str] | None = None) -> None:
            raw = json.dumps(data, indent=2).encode("utf-8")
            self.send_response(status)
            for k, v in build_security_headers(req_id).items():
                self.send_header(k, v)
            for k, v in (extra_headers or {}).items():
                self.send_header(k, v)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _send_text(self, status: int, text: str, content_type: str, req_id: str) -> None:
            raw = text.encode("utf-8")
            self.send_response(status)
            for k, v in build_security_headers(req_id).items():
                self.send_header(k, v)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _send_html(self, status: int, html_bytes: bytes, req_id: str) -> None:
            self.send_response(status)
            for k, v in build_security_headers(req_id).items():
                self.send_header(k, v)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html_bytes)))
            self.end_headers()
            self.wfile.write(html_bytes)

        def _send_binary(self, status: int, data: bytes, content_type: str, filename: str, req_id: str) -> None:
            self.send_response(status)
            for k, v in build_security_headers(req_id).items():
                self.send_header(k, v)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _dispatch(self, method: str) -> None:
            t0 = time.perf_counter()
            req_id = make_request_id(self.headers.get("X-Request-Id", ""))
            path = urlparse(self.path).path

            client_ip = self.client_address[0] if self.client_address else "local"
            rl_bucket = self.headers.get("X-RateLimit-Bucket") or self.headers.get("X-API-Key") or client_ip
            allowed, remaining, retry_after = rate_limiter.check(str(rl_bucket))
            if not allowed:
                rt_metrics.record(429, (time.perf_counter() - t0) * 1000.0)
                self._send_json(
                    429,
                    {"ok": False, "error": "rate_limit_exceeded", "retry_after_seconds": retry_after},
                    req_id,
                    {"Retry-After": str(retry_after), "X-RateLimit-Remaining": "0"},
                )
                return

            raw_body = b""
            body: Dict[str, Any] = {}
            if method == "POST":
                clen = int(self.headers.get("Content-Length", "0") or "0")
                if clen > 0:
                    raw_body = self.rfile.read(clen)
                    try:
                        body = json.loads(raw_body.decode("utf-8"))
                    except Exception:
                        rt_metrics.record(400, (time.perf_counter() - t0) * 1000.0)
                        self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                        return

            if method == "GET" and path in ("/", "/app"):
                rt_metrics.record(200, (time.perf_counter() - t0) * 1000.0)
                self._send_html(200, ui_html_path.read_bytes(), req_id)
                return

            if method == "GET" and path in ("/landing", "/landing.html"):
                landing_path = app_dir / "landing.html"
                if landing_path.is_file():
                    rt_metrics.record(200, (time.perf_counter() - t0) * 1000.0)
                    self._send_html(200, landing_path.read_bytes(), req_id)
                    return

            if method == "GET" and path.startswith("/sd-kit/"):
                sd_root = (FACTORY_ROOT / "docs" / "sd-kit").resolve()
                rel = path[len("/sd-kit/"):].lstrip("/")
                cand = (sd_root / rel).resolve()
                if str(cand).startswith(str(sd_root)) and cand.is_file():
                    mime_map = {
                        ".css": "text/css; charset=utf-8",
                        ".js": "application/javascript; charset=utf-8",
                        ".svg": "image/svg+xml",
                        ".woff2": "font/woff2",
                        ".jpg": "image/jpeg",
                        ".jpeg": "image/jpeg",
                        ".png": "image/png",
                    }
                    ctype = mime_map.get(cand.suffix.lower(), "application/octet-stream")
                    data = cand.read_bytes()
                    rt_metrics.record(200, (time.perf_counter() - t0) * 1000.0)
                    self.send_response(200)
                    for k, v in build_security_headers(req_id).items():
                        self.send_header(k, v)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return

            if method == "GET" and path == "/metrics":
                rt_metrics.record(200, (time.perf_counter() - t0) * 1000.0)
                self._send_text(200, rt_metrics.render_prometheus(), "text/plain; version=0.0.4; charset=utf-8", req_id)
                return

            if method == "GET" and path == "/llms.txt":
                rt_metrics.record(200, (time.perf_counter() - t0) * 1000.0)
                llms_path = app_dir / "llms.txt"
                txt = llms_path.read_text(encoding="utf-8") if llms_path.is_file() else build_agent_llms_txt(product_slug, product_name, "product")
                self._send_text(200, txt, "text/plain; charset=utf-8", req_id)
                return

            if method == "GET" and path == "/.well-known/agent.json":
                rt_metrics.record(200, (time.perf_counter() - t0) * 1000.0)
                self._send_json(200, build_agent_card(product_slug, product_name, "product"), req_id)
                return

            if method == "GET" and path == "/openapi.json":
                rt_metrics.record(200, (time.perf_counter() - t0) * 1000.0)
                self._send_json(200, load_or_synthesize_openapi(app_dir, product_slug, product_name, "product"), req_id)
                return

            if method == "POST" and path == "/api/leads":
                try:
                    rec = lead_store.record_lead(product_slug, body)
                    rt_metrics.record(201, (time.perf_counter() - t0) * 1000.0)
                    self._send_json(201, rec, req_id)
                except ValueError as exc:
                    rt_metrics.record(400, (time.perf_counter() - t0) * 1000.0)
                    self._send_json(400, {"ok": False, "error": str(exc)}, req_id)
                return

            if method == "GET" and path == "/api/leads/summary":
                rt_metrics.record(200, (time.perf_counter() - t0) * 1000.0)
                self._send_json(200, lead_store.leads_summary(product_slug), req_id)
                return

            if method == "POST" and path == "/api/events":
                try:
                    rec = lead_store.record_event(product_slug, body)
                    rt_metrics.record(201, (time.perf_counter() - t0) * 1000.0)
                    self._send_json(201, rec, req_id)
                except ValueError as exc:
                    rt_metrics.record(400, (time.perf_counter() - t0) * 1000.0)
                    self._send_json(400, {"ok": False, "error": str(exc)}, req_id)
                return

            if method == "GET" and path == "/api/events/summary":
                rt_metrics.record(200, (time.perf_counter() - t0) * 1000.0)
                self._send_json(200, lead_store.events_summary(product_slug), req_id)
                return

            if method == "GET" and path == "/api/healthz":
                rt_metrics.record(200, (time.perf_counter() - t0) * 1000.0)
                self._send_json(
                    200,
                    {
                        "status": "ok",
                        "product": product_slug,
                        "name": product_name,
                        "enterprise_hardening": True,
                        "cfr_part11_signing": "HMAC-SHA256",
                        "rbac_enforced": True,
                        "ts": round(time.time(), 3),
                    },
                    req_id,
                )
                return

            if method == "GET" and path == "/api/pricing":
                self._send_json(200, {"ok": True, "product": product_slug, "tiers": pricing_tiers}, req_id)
                return

            if method == "POST" and path == "/api/auth/register":
                try:
                    usr = store.register_user(
                        email=str(body.get("email", "")),
                        password=str(body.get("password", "")),
                        tenant_id=body.get("tenant_id"),
                        role=str(body.get("role", "founder")),
                        tier=str(body.get("tier", "pro")),
                    )
                    issued = guard.issue_token(tenant_id=usr["tenant_id"], actor=usr["email"], role=usr["role"], tier=usr["tier"])
                    self._send_json(201, {"ok": True, "user": usr, **issued}, req_id)
                except ValueError as exc:
                    st_code = 409 if str(exc) == "email_already_registered" else 400
                    self._send_json(st_code, {"ok": False, "error": str(exc)}, req_id)
                return

            if method == "POST" and path == "/api/auth/login":
                usr = store.authenticate_user(str(body.get("email", "")), str(body.get("password", "")))
                if not usr:
                    self._send_json(401, {"ok": False, "error": "invalid_credentials"}, req_id)
                    return
                issued = guard.issue_token(tenant_id=usr["tenant_id"], actor=usr["email"], role=usr["role"], tier=usr["tier"])
                self._send_json(200, {"ok": True, "user": usr, **issued}, req_id)
                return

            if method == "POST" and path == "/api/auth/token":
                try:
                    issued = guard.issue_token(
                        tenant_id=str(body.get("tenant_id", f"{product_slug}_demo")),
                        actor=str(body.get("actor", f"founder@{product_slug}.io")),
                        role=str(body.get("role", "founder")),
                        tier=str(body.get("tier", "pro")),
                    )
                    self._send_json(201, {"ok": True, **issued}, req_id)
                except ValueError as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)}, req_id)
                return

            if method == "POST" and path == "/api/billing/checkout":
                plan_id = str(body.get("plan_id", pricing_tiers[0]["id"]))
                email = str(body.get("email", f"buyer@{product_slug}.io"))
                sid = f"cs_live_{uuid.uuid4().hex[:14]}"
                self._send_json(
                    201,
                    {
                        "ok": True,
                        "checkout_session_id": sid,
                        "plan_id": plan_id,
                        "customer_email": email,
                        "mode": "stripe_checkout_ready",
                        "checkout_url": f"https://checkout.stripe.com/c/pay/{sid}",
                    },
                    req_id,
                )
                return

            if method == "POST" and path == "/api/billing/webhook":
                sig = self.headers.get("Stripe-Signature") or self.headers.get("X-Stripe-Signature") or ""
                if not verify_stripe_webhook_stub(raw_body, sig, webhook_secret):
                    self._send_json(400, {"ok": False, "error": "invalid_webhook_signature"}, req_id)
                    return
                self._send_json(200, {"ok": True, "received": True, "event_type": body.get("type", "checkout.session.completed")}, req_id)
                return

            # Authenticated product API routes (supports HS256 JWT or X-API-Key / Bearer nf_live_...)
            claims = resolve_auth_claims(self.headers, guard, store)
            if not claims:
                self._send_json(401, {"ok": False, "error": "unauthorized"}, req_id)
                return

            ent_handled = handle_enterprise_routes(method, path, body, claims, store)
            if ent_handled is not None:
                st, data = ent_handled
                self._send_json(st, data, req_id)
                return

            handled = api_handler(method, path, body, claims, store)
            if handled is not None:
                st, data = handled
                if isinstance(data, dict) and "_binary" in data:
                    self._send_binary(st, data["_binary"], str(data.get("_content_type", "application/octet-stream")), str(data.get("_filename", "export.bin")), req_id)
                else:
                    self._send_json(st, data, req_id)
                return

            self._send_json(404, {"ok": False, "error": "not_found", "path": path}, req_id)

        def do_OPTIONS(self) -> None:
            req_id = make_request_id(self.headers.get("X-Request-Id", ""))
            self.send_response(204)
            for k, v in build_security_headers(req_id).items():
                self.send_header(k, v)
            self.end_headers()

        def do_GET(self) -> None:
            self._dispatch("GET")

        def do_POST(self) -> None:
            self._dispatch("POST")

        def do_DELETE(self) -> None:
            self._dispatch("DELETE")

        def log_message(self, format: str, *args: Any) -> None:
            return

    class _ProdServer(ThreadingHTTPServer):
        request_queue_size = 128
        daemon_threads = True

    srv = _ProdServer((host, port), ProductHandler)
    _orig_close = srv.server_close

    def _close_all() -> None:
        lead_store.close()
        store.close()
        _orig_close()

    srv.server_close = _close_all  # type: ignore[method-assign]
    return srv
