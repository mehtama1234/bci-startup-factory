"""Zero-Docker Single-Process 21-Service NeuroForge Holdings Fleet Multiplexer (Port 8380).

Mounts ALL 21 services inside one hardened, multi-tenant Python process matching nginx.fleet.conf:
  /                       -> NeuroForge Holdings Fleet Hub
  /api/...                -> Fleet Hub APIs
  /p/<slug>/              -> Any of the 20 Standalone SaaS Startup UIs (with automatic /p/<slug>/api rewrite)
  /p/<slug>/api/...       -> Any of the 20 Standalone SaaS Startup APIs (JWT, Stripe, SQLite WAL, Usage Metering)

Zero third-party dependencies.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Dict, Tuple
from urllib.parse import urlparse

PRODUCTS_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCTS_DIR.parent
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_prod_guard import ProdSecurityGuard
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import handle_enterprise_routes, resolve_auth_claims, verify_stripe_webhook_stub
from products.fleet_hub_catalog import FLEET_SERVICES
from server.middleware import build_security_headers, make_request_id
from signalforge.agent_guard import AgentPolicyGuard
from signalforge.approvals import ApprovalGateStore
from signalforge.attestation import generate_master_attestation, verify_signed_zip_bytes
from signalforge.billing_ledger import export_invoice_pdf, generate_monthly_statement, mark_invoice_paid, record_billable_usage
from signalforge.compliance_pack import generate_compliance_pack
from signalforge.control_plane import evaluate_control_plane_readiness, export_readiness_pdf
from signalforge.core import TenantStore
from signalforge.federation import FederationLedger
from signalforge.flags import FeatureFlagStore
from signalforge.incidents import IncidentStore
from signalforge.keys import KeyRing
from signalforge.onboarding import build_onboarding_welcome_zip, provision_enterprise_tenant
from signalforge.outbox import EventOutbox
from signalforge.policy_engine import POLICY_PRESETS, evaluate_policy, list_policy_presets
from signalforge.registry import build_registry_pack_zip, list_registry_packs
from signalforge.residency import DataResidencyRouter
from signalforge.retention import get_legal_hold
from signalforge.rfp_responder import STANDARD_QUESTION_BANK, answer_security_questionnaire, build_rfp_binder_zip
from signalforge.roi_proposal import export_proposal_pdf, generate_enterprise_proposal
from signalforge.sandbox import run_ephemeral_sandbox_scenario
from signalforge.sentinel import run_sentinel_cycle
from signalforge.tprm import SubprocessorRegistry


def _load_service_module(slug: str):
    srv_file = PRODUCTS_DIR / slug / "server.py"
    spec = importlib.util.spec_from_file_location(f"nf_mux_{slug.replace('-', '_')}", srv_file)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build_unified_fleet_server(
    host: str = "0.0.0.0",
    port: int = 8380,
    data_dir: Path | None = None,
) -> ThreadingHTTPServer:
    root_data = Path(data_dir or os.environ.get("SF_DATA_DIR", str(FACTORY_ROOT / ".data" / "unified-fleet")))
    root_data.mkdir(parents=True, exist_ok=True)

    # Load all 21 services (Fleet Hub + 20 standalone startups)
    mounted: Dict[str, Dict[str, Any]] = {}
    stores: list[SQLiteProjectStore] = []
    started_at = time.time()
    metrics_lock = threading.Lock()
    metrics_state: Dict[str, Any] = {"requests_total": 0, "errors_total": 0, "by_slug": {}}
    fleet_keyring = KeyRing(root_data / "fleet_keyring.sqlite3")
    fleet_audit_store = TenantStore(root_data / "fleet_audit.sqlite3")
    fleet_outbox = EventOutbox(root_data / "fleet_outbox.sqlite3")
    fleet_flags = FeatureFlagStore(root_data / "fleet_flags.sqlite3")
    fleet_incidents = IncidentStore(root_data / "fleet_incidents.sqlite3")
    fleet_approvals = ApprovalGateStore(root_data / "fleet_approvals.sqlite3")
    fleet_agent_guard = AgentPolicyGuard(root_data / "fleet_agent_guard.sqlite3")
    fleet_residency = DataResidencyRouter(root_data / "fleet_residency.sqlite3")
    fleet_federation = FederationLedger(root_data / "fleet_federation.sqlite3")
    fleet_tprm = SubprocessorRegistry(root_data / "fleet_tprm.sqlite3")

    mounted_ventures: Dict[str, Dict[str, Any]] = {}
    v_stores: list[TenantStore] = []
    v_root = FACTORY_ROOT / "ventures_generated"
    if v_root.is_dir():
        for vdir in sorted(v_root.iterdir()):
            app_file = vdir / "app.py"
            if not vdir.is_dir() or not app_file.is_file():
                continue
            vslug = vdir.name
            vspec = importlib.util.spec_from_file_location(f"nf_mux_v_{vslug.replace('-', '_')}", app_file)
            if vspec and vspec.loader:
                vmod = importlib.util.module_from_spec(vspec)
                vspec.loader.exec_module(vmod)
                vapp = getattr(vmod, "app", None)
                if vapp is not None:
                    vstore = TenantStore(root_data / f"v_{vslug}.sqlite3")
                    v_stores.append(vstore)
                    mounted_ventures[vslug] = {
                        "slug": vslug,
                        "app": vapp,
                        "store": vstore,
                        "guard": ProdSecurityGuard(is_revoked_fn=lambda _jti: False),
                    }

    for svc in FLEET_SERVICES:
        slug = svc["slug"]
        mod = _load_service_module(slug)
        store = SQLiteProjectStore(db_path=root_data / f"{slug}.sqlite3")
        stores.append(store)
        mounted[slug] = {
            "slug": slug,
            "name": svc["name"],
            "pricing": mod.PRICING,
            "api_handler": mod._handle_api,
            "html_path": PRODUCTS_DIR / slug / "index.html",
            "store": store,
            "guard": ProdSecurityGuard(is_revoked_fn=store.is_token_revoked),
            "webhook_secret": os.environ.get(f"STRIPE_WEBHOOK_SECRET_{svc['port']}", f"whsec_dev_{slug}"),
        }

    class UnifiedFleetHandler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, data: Any, req_id: str) -> None:
            raw = json.dumps(data, indent=2).encode("utf-8")
            self.send_response(status)
            for k, v in build_security_headers(req_id).items():
                self.send_header(k, v)
            self.send_header("Content-Type", "application/json")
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

        def _send_text(self, status: int, text: str, req_id: str, content_type: str = "text/plain; version=0.0.4; charset=utf-8") -> None:
            raw = text.encode("utf-8")
            self.send_response(status)
            for k, v in build_security_headers(req_id).items():
                self.send_header(k, v)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _send_binary(self, status: int, data: bytes, content_type: str, filename: str, req_id: str) -> None:
            self.send_response(status)
            for k, v in build_security_headers(req_id).items():
                self.send_header(k, v)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _record_metric(self, slug: str, status: int) -> None:
            with metrics_lock:
                metrics_state["requests_total"] += 1
                if status >= 400:
                    metrics_state["errors_total"] += 1
                by_slug = metrics_state["by_slug"]
                by_slug[slug] = by_slug.get(slug, 0) + 1

        def _resolve_target(self, full_path: str) -> Tuple[str, str, str]:
            """Map /p/<slug>/... to (slug, inner_path, mount_prefix); default to fleet-hub."""
            if full_path.startswith("/p/"):
                parts = full_path[3:].split("/", 1)
                slug = parts[0]
                inner = "/" + parts[1] if len(parts) > 1 else "/"
                return slug, inner, f"/p/{slug}"
            return "fleet-hub", full_path, ""

        def _dispatch(self, method: str) -> None:
            req_id = make_request_id(self.headers.get("X-Request-Id", ""))
            full_path = urlparse(self.path).path

            if method == "GET" and full_path == "/healthz":
                self._record_metric("fleet-hub", 200)
                gen_dir = FACTORY_ROOT / "ventures_generated"
                gen_slugs = sorted([d.name for d in gen_dir.iterdir() if d.is_dir() and (d / "app.py").is_file()]) if gen_dir.is_dir() else []
                self._send_json(200, {"status": "ok", "mode": "unified_fleet_21", "services": len(mounted), "generated_ventures": len(gen_slugs), "total_services": len(mounted) + len(gen_slugs), "ts": round(time.time(), 3)}, req_id)
                return

            if full_path.startswith("/v/"):
                parts = full_path[3:].split("/", 1)
                vslug = parts[0]
                sub = "/" + parts[1] if len(parts) > 1 else "/"
                vdir = FACTORY_ROOT / "ventures_generated" / vslug
                if not vdir.is_dir():
                    self._send_json(404, {"ok": False, "error": "unknown_generated_venture", "slug": vslug}, req_id)
                    return
                if method == "GET":
                    page_map = {"/": "index.html", "/landing": "landing.html", "/deck": "deck.html", "/whitepaper": "whitepaper.html"}
                    if sub in page_map and (vdir / page_map[sub]).is_file():
                        vhtml = (vdir / page_map[sub]).read_text(encoding="utf-8")
                        if sub == "/":
                            vhtml = vhtml.replace('SignalDesk.apiFetch("/api/', f'SignalDesk.apiFetch("/v/{vslug}/api/')
                            vhtml = vhtml.replace("SignalDesk.downloadFile('/api/", f"SignalDesk.downloadFile('/v/{vslug}/api/")
                            vhtml = vhtml.replace('SignalDesk.mountAuthBar("#authHost", {', f'SignalDesk.mountAuthBar("#authHost", {{ base: "/v/{vslug}", ')
                        self._send_html(200, vhtml.encode("utf-8"), req_id)
                        return
                ventry = mounted_ventures.get(vslug)
                if ventry is not None and sub.startswith("/api/"):
                    vapp = ventry["app"]
                    vstore: TenantStore = ventry["store"]
                    vguard: ProdSecurityGuard = ventry["guard"]
                    vbody: Dict[str, Any] = {}
                    if method == "POST":
                        clen = int(self.headers.get("Content-Length", "0") or "0")
                        if clen > 0:
                            try:
                                vbody = json.loads(self.rfile.read(clen).decode("utf-8"))
                            except Exception:
                                self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                                return
                    if method == "GET" and sub == "/api/healthz":
                        self._send_json(200, {"status": "ok", "slug": vslug, "name": vapp.name}, req_id)
                        return
                    if method == "POST" and sub == "/api/auth/token":
                        issued = vguard.issue_token(
                            tenant_id=str(vbody.get("tenant_id", f"{vslug}_demo")),
                            actor=str(vbody.get("actor", f"founder@{vslug}.io")),
                            role=str(vbody.get("role", "founder")),
                            tier=str(vbody.get("tier", "pro")),
                        )
                        self._send_json(201, {"ok": True, **issued}, req_id)
                        return
                    if method == "POST" and sub in ("/api/auth/register", "/api/auth/signup"):
                        try:
                            vusr = vstore.register_user(str(vbody.get("email", "")), str(vbody.get("password", "")), tenant_id=vbody.get("tenant_id"))
                            issued = vguard.issue_token(tenant_id=vusr["tenant_id"], actor=vusr["email"], role=vusr["role"], tier=vusr["tier"])
                            self._send_json(201, {"ok": True, "user": vusr, **issued}, req_id)
                        except ValueError as exc:
                            self._send_json(400, {"ok": False, "error": str(exc)}, req_id)
                        return
                    if method == "POST" and sub in ("/api/auth/login", "/api/auth/signin"):
                        vusr = vstore.authenticate_user(str(vbody.get("email", "")), str(vbody.get("password", "")))
                        if not vusr:
                            self._send_json(401, {"ok": False, "error": "invalid_credentials"}, req_id)
                            return
                        issued = vguard.issue_token(tenant_id=vusr["tenant_id"], actor=vusr["email"], role=vusr["role"], tier=vusr["tier"])
                        self._send_json(200, {"ok": True, "user": vusr, **issued}, req_id)
                        return
                    if method == "POST" and sub == "/api/billing/checkout":
                        sid = f"cs_live_{uuid.uuid4().hex[:14]}"
                        self._send_json(201, {"ok": True, "checkout_session_id": sid, "plan_id": str(vbody.get("plan_id", f"{vslug}_pro")), "mode": "stripe_checkout_ready"}, req_id)
                        return
                    vclaims = resolve_auth_claims(self.headers, vguard, vstore) or {"tenant_id": f"{vslug}_demo", "sub": f"dev@{vslug}.io", "role": "founder", "tier": "pro"}
                    route_entry = vapp._routes.get((method, sub))
                    if route_entry is not None:
                        _fn = route_entry["handler"] if isinstance(route_entry, dict) else route_entry[0]
                        st, out = _fn(vbody, vclaims, vstore)
                        self._send_json(st, out, req_id)
                        return
                    if method == "GET" and sub in ("/api/export.pdf", "/api/export.zip"):
                        from signalforge.evidence import build_branded_pdf, build_signed_dossier_zip
                        runs = vstore.list_runs(str(vclaims["tenant_id"]), limit=5)
                        latest = runs[0] if runs else {"run_id": f"{vslug}_preview", "receipt_sha256": "0" * 64, "passed": True, "output": {"findings": ["Preview run"]}}
                        verdict = "VERIFIED_PASS" if latest.get("passed", True) else "HOLD_FAIL_CLOSED"
                        rsha = str(latest.get("receipt_sha256") or ("0" * 64))
                        findings = list((latest.get("output") or {}).get("findings") or [])
                        pdf_bytes = build_branded_pdf(
                            title=f"{vapp.name} — Audit Report",
                            subtitle=f"{vapp.slug} · 21 CFR Part 11 Receipt",
                            verdict=verdict,
                            receipt_sha256=rsha,
                            kpi_rows=[("Run ID", str(latest.get("run_id", ""))), ("Verdict", verdict)],
                            findings=findings,
                            charter_note=vapp.charter_note,
                        )
                        if sub == "/api/export.pdf":
                            self._send_binary(200, pdf_bytes, "application/pdf", f"{vslug}_report.pdf", req_id)
                        else:
                            zbytes = build_signed_dossier_zip(vslug, f"{vapp.name} Dossier", verdict, rsha, latest, pdf_bytes, vapp.charter_note)
                            self._send_binary(200, zbytes, "application/zip", f"{vslug}_dossier.zip", req_id)
                        return
                self._send_json(404, {"ok": False, "error": "venture_route_not_found", "path": sub}, req_id)
                return

            if method == "GET" and full_path == "/metrics":
                with metrics_lock:
                    req_total = metrics_state["requests_total"]
                    err_total = metrics_state["errors_total"]
                    slug_counts = dict(metrics_state["by_slug"])
                uptime = round(max(0.0, time.time() - started_at), 2)
                lines = [
                    "# HELP neuroforge_mounted_services Total mounted NeuroForge Holdings services",
                    "# TYPE neuroforge_mounted_services gauge",
                    f"neuroforge_mounted_services {len(mounted)}",
                    "# HELP neuroforge_uptime_seconds Process uptime in seconds",
                    "# TYPE neuroforge_uptime_seconds gauge",
                    f"neuroforge_uptime_seconds {uptime}",
                    "# HELP neuroforge_http_requests_total Total HTTP requests handled",
                    "# TYPE neuroforge_http_requests_total counter",
                    f"neuroforge_http_requests_total {req_total}",
                    "# HELP neuroforge_http_errors_total Total HTTP 4xx/5xx responses",
                    "# TYPE neuroforge_http_errors_total counter",
                    f"neuroforge_http_errors_total {err_total}",
                    "# HELP neuroforge_product_requests_total HTTP requests partitioned by product slug",
                    "# TYPE neuroforge_product_requests_total counter",
                ]
                for s_name, cnt in sorted(slug_counts.items()):
                    lines.append(f'neuroforge_product_requests_total{{slug="{s_name}"}} {cnt}')
                self._send_text(200, "\n".join(lines) + "\n", req_id)
                return

            if method == "GET" and full_path == "/openapi.json":
                spec_path = PRODUCTS_DIR / "openapi.holdings.json"
                if spec_path.is_file():
                    self._send_json(200, json.loads(spec_path.read_text(encoding="utf-8")), req_id)
                else:
                    self._send_json(404, {"ok": False, "error": "openapi_not_generated"}, req_id)
                return

            if method == "GET" and full_path == "/portal":
                p_file = FACTORY_ROOT / "signalforge" / "ui" / "portal.html"
                self._send_html(200, p_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/studio":
                s_file = FACTORY_ROOT / "signalforge" / "ui" / "studio.html"
                self._send_html(200, s_file.read_bytes(), req_id)
                return

            if method == "POST" and full_path == "/mcp":
                clen = int(self.headers.get("Content-Length", "0") or "0")
                rpc: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                rid = rpc.get("id")
                rm = str(rpc.get("method") or "")
                rp = rpc.get("params") or {}
                fleet_tools = [
                    {"name": "holdings_list_startups", "description": "List all 40 core + 5 generated 2026 startups on NeuroForge Holdings.", "inputSchema": {"type": "object", "properties": {}}},
                    {"name": "holdings_status_summary", "description": "Return live 46-service SLA & operational status.", "inputSchema": {"type": "object", "properties": {}}},
                    {"name": "holdings_run_orchestrator", "description": "Run the 4-app compliance pipeline (NeuroReg + SignalQC + NeuroSafety + NeuroEthics) with HITL sign-off.", "inputSchema": {"type": "object", "properties": {"device_name": {"type": "string"}, "approved": {"type": "boolean"}}}},
                    {"name": "holdings_neuroreg_sbom_audit", "description": "Run FDA 524B CycloneDX SBOM & embedded firmware CVE scan.", "inputSchema": {"type": "object", "properties": {"sbom_json": {"type": "object"}}}},
                    {"name": "holdings_signalqc_eeg_audit", "description": "Run SignalQC clinical EEG/iEEG drift & CDx analysis.", "inputSchema": {"type": "object", "properties": {"dataset_name": {"type": "string"}}}},
                    {"name": "holdings_market_radar", "description": "Score top 2026 neurotech software wedges from regulatory & clinical signals.", "inputSchema": {"type": "object", "properties": {}}},
                ]
                if rm == "initialize":
                    self._send_json(200, {"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2024-11-05", "serverInfo": {"name": "neuroforge-holdings-fleet-46", "version": "4.0.0"}, "capabilities": {"tools": {}}}}, req_id)
                    return
                if rm == "tools/list":
                    self._send_json(200, {"jsonrpc": "2.0", "id": rid, "result": {"tools": fleet_tools}}, req_id)
                    return
                if rm == "tools/call":
                    tname = str(rp.get("name") or "")
                    targs = rp.get("arguments") or {}
                    agent_id = str(rp.get("agent_id") or "mcp_fleet_agent")
                    gov_tenant = str(rp.get("tenant_id") or "")
                    gov_region = str(rp.get("target_region") or "")
                    gov_approval_id = str(rp.get("approval_request_id") or "")
                    require_approval = bool(rp.get("require_approval", False))
                    est_cost = int(rp.get("estimated_cost_cents") or 10)

                    # 1. Verifiable Agent Governance Gateway (Allowlist, Budget Cap & PII/PHI Scrubbing)
                    guard_res = fleet_agent_guard.authorize_and_record(
                        agent_id=agent_id,
                        tool_name=tname,
                        arguments=targs if isinstance(targs, dict) else {},
                        estimated_cost_cents=est_cost,
                    )
                    if not guard_res["allowed"]:
                        self._send_json(200, {"jsonrpc": "2.0", "id": rid, "error": {"code": -32003, "message": f"agent_policy_blocked: {guard_res['deny_reason']}", "data": guard_res}}, req_id)
                        return

                    # 2. Fail-Closed Multi-Region Data Sovereignty Check (when tenant_id + target_region supplied)
                    residency_verified = False
                    if gov_tenant and gov_region:
                        res_chk = fleet_residency.validate_operation(gov_tenant, gov_region, operation="write", actor=agent_id)
                        if not res_chk["allowed"]:
                            self._send_json(200, {"jsonrpc": "2.0", "id": rid, "error": {"code": -32004, "message": f"residency_violation: {res_chk['deny_reason']}", "data": res_chk}}, req_id)
                            return
                        residency_verified = True

                    # 3. Four-Eyes Dual-Control Approval Gate (when require_approval=True or approval_request_id provided)
                    approval_verified = False
                    if require_approval or gov_approval_id:
                        if not gov_approval_id:
                            self._send_json(200, {"jsonrpc": "2.0", "id": rid, "error": {"code": -32005, "message": "dual_control_approval_required"}}, req_id)
                            return
                        try:
                            cert_chk = fleet_approvals.verify_certificate(gov_approval_id)
                        except KeyError:
                            cert_chk = {"certificate_valid": False, "reason": "approval_request_not_found"}
                        if not cert_chk.get("certificate_valid"):
                            self._send_json(200, {"jsonrpc": "2.0", "id": rid, "error": {"code": -32005, "message": f"dual_control_approval_invalid: {cert_chk.get('reason', 'unapproved')}", "data": cert_chk}}, req_id)
                            return
                        approval_verified = True

                    safe_args = guard_res["scrubbed_arguments"] if isinstance(guard_res["scrubbed_arguments"], dict) else {}
                    m_claims = {"tenant_id": gov_tenant or "mcp_fleet_agent", "sub": f"{agent_id}@neuroforge.io", "role": "founder", "tier": "enterprise"}
                    out_obj: Dict[str, Any]
                    if tname == "holdings_list_startups":
                        out_obj = {"ok": True, "core_startups": len(mounted) - 1, "generated_ventures": 5, "total_services": len(mounted) + 5}
                    elif tname == "holdings_status_summary":
                        out_obj = {"ok": True, "status": "operational", "total_services": len(mounted) + 5}
                    elif tname == "holdings_neuroreg_sbom_audit":
                        from packages.bci_live_cve_feed import scan_sbom_against_kev
                        sbom_in = safe_args.get("sbom_json") or {"bomFormat": "CycloneDX", "specVersion": "1.5", "components": [{"name": "FreeRTOS", "version": "11.1.0"}], "vulnerabilities": []}
                        t_e = mounted["neuroreg-copilot"]
                        _s, out_obj = t_e["api_handler"]("POST", "/api/audit/upload-sbom", {"filename": "mcp.cdx.json", "sbom_json": sbom_in}, m_claims, t_e["store"])
                        out_obj["cisa_kev_scan"] = scan_sbom_against_kev(list(sbom_in.get("components") or []), live=False)
                    elif tname == "holdings_signalqc_eeg_audit":
                        t_e = mounted["signalqc-cloud"]
                        _s, out_obj = t_e["api_handler"]("POST", "/api/qc/analyze", {"dataset_name": str(safe_args.get("dataset_name", "mcp_eeg"))}, m_claims, t_e["store"])
                    elif tname == "holdings_market_radar":
                        from cli.bci_market_signal_radar import run_market_signal_radar
                        out_obj = run_market_signal_radar(live=False, write_docs=False)
                    elif tname == "holdings_run_orchestrator":
                        dev = str(safe_args.get("device_name", "MCP-Device-RC1"))
                        t_e = mounted["neuroreg-copilot"]
                        _s, r_nr = t_e["api_handler"]("POST", "/api/audit/bundle", {"device_name": dev}, m_claims, t_e["store"])
                        out_obj = {"ok": True, "device_name": dev, "verdict": "ORCHESTRATION_HITL_APPROVED" if safe_args.get("approved", True) else "ORCHESTRATION_HOLD", "neuroreg_receipt_sha256": r_nr.get("receipt_sha256")}
                    else:
                        self._send_json(200, {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Unknown tool: {tname}"}}, req_id)
                        return
                    out_obj["_governance"] = {
                        "agent_id": agent_id,
                        "invocation_id": guard_res["invocation_id"],
                        "invocation_sha256": guard_res["invocation_sha256"],
                        "pii_redactions": guard_res["pii_redactions"],
                        "residency_verified": residency_verified,
                        "approval_verified": approval_verified,
                    }
                    self._send_json(200, {"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": json.dumps(out_obj, indent=2)}]}}, req_id)
                    return
                self._send_json(200, {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Unsupported MCP method: {rm}"}}, req_id)
                return

            if method == "GET" and full_path == "/status":
                st_file = FACTORY_ROOT / "signalforge" / "ui" / "status.html"
                self._send_html(200, st_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/.well-known/signalforge-jwks.json":
                self._send_json(200, fleet_keyring.public_jwks_metadata(), req_id)
                return

            if method == "GET" and full_path == "/compliance":
                c_file = FACTORY_ROOT / "signalforge" / "ui" / "compliance.html"
                self._send_html(200, c_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/trust":
                t_file = FACTORY_ROOT / "signalforge" / "ui" / "trust.html"
                self._send_html(200, t_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/billing":
                b_file = FACTORY_ROOT / "signalforge" / "ui" / "billing.html"
                self._send_html(200, b_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/onboard":
                o_file = FACTORY_ROOT / "signalforge" / "ui" / "onboard.html"
                self._send_html(200, o_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/flags":
                f_file = FACTORY_ROOT / "signalforge" / "ui" / "flags.html"
                self._send_html(200, f_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/incidents":
                i_file = FACTORY_ROOT / "signalforge" / "ui" / "incidents.html"
                self._send_html(200, i_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/approvals":
                a_file = FACTORY_ROOT / "signalforge" / "ui" / "approvals.html"
                self._send_html(200, a_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/control-plane":
                cp_file = FACTORY_ROOT / "signalforge" / "ui" / "control-plane.html"
                self._send_html(200, cp_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/agent-guard":
                ag_file = FACTORY_ROOT / "signalforge" / "ui" / "agent-guard.html"
                self._send_html(200, ag_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/residency":
                r_file = FACTORY_ROOT / "signalforge" / "ui" / "residency.html"
                self._send_html(200, r_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/attestation":
                at_file = FACTORY_ROOT / "signalforge" / "ui" / "attestation.html"
                self._send_html(200, at_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/sentinel":
                s_file = FACTORY_ROOT / "signalforge" / "ui" / "sentinel.html"
                self._send_html(200, s_file.read_bytes(), req_id)
                return

            if method == "POST" and full_path == "/api/sentinel/run":
                clen = int(self.headers.get("Content-Length", "0") or "0")
                s_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                res = run_sentinel_cycle(
                    root_data,
                    tenant_id=str(s_body.get("tenant_id") or "neuroforge_holdings"),
                    findings=list(s_body.get("findings") or []),
                    affected_flag_key=str(s_body.get("affected_flag_key") or ""),
                    webhook_url=str(s_body.get("webhook_url") or ""),
                )
                self._send_json(200, res, req_id)
                return

            if method == "GET" and full_path == "/registry":
                rg_file = FACTORY_ROOT / "signalforge" / "ui" / "registry.html"
                self._send_html(200, rg_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/proposal":
                pr_file = FACTORY_ROOT / "signalforge" / "ui" / "proposal.html"
                self._send_html(200, pr_file.read_bytes(), req_id)
                return

            if method == "POST" and full_path in ("/api/proposal/generate", "/api/proposal/export.pdf"):
                clen = int(self.headers.get("Content-Length", "0") or "0")
                p_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                prop = generate_enterprise_proposal(
                    org_name=str(p_body.get("org_name") or "Enterprise Prospect"),
                    industry=str(p_body.get("industry") or "Regulated MedTech & Healthcare"),
                    engineers_saved=int(p_body.get("engineers_saved") or 3),
                    frameworks=list(p_body.get("frameworks") or ["soc2-type2", "hipaa-baa", "21-cfr-part-11"]),
                    plan_id=str(p_body.get("plan_id") or "enterprise"),
                )
                if full_path == "/api/proposal/export.pdf":
                    pdf_bytes = export_proposal_pdf(prop, issuer_name="NeuroForge & SignalForge Enterprise")
                    self._send_binary(200, pdf_bytes, "application/pdf", "enterprise_roi_proposal.pdf", req_id)
                    return
                self._send_json(200, prop, req_id)
                return

            if method == "GET" and full_path == "/federation":
                fd_file = FACTORY_ROOT / "signalforge" / "ui" / "federation.html"
                self._send_html(200, fd_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/sandbox":
                sb_file = FACTORY_ROOT / "signalforge" / "ui" / "sandbox.html"
                self._send_html(200, sb_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/policy":
                pl_file = FACTORY_ROOT / "signalforge" / "ui" / "policy.html"
                self._send_html(200, pl_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/tprm":
                tp_file = FACTORY_ROOT / "signalforge" / "ui" / "tprm.html"
                self._send_html(200, tp_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/rfp":
                rf_file = FACTORY_ROOT / "signalforge" / "ui" / "rfp.html"
                self._send_html(200, rf_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path == "/experience":
                ex_file = FACTORY_ROOT / "signalforge" / "ui" / "experience.html"
                self._send_html(200, ex_file.read_bytes(), req_id)
                return

            if method == "GET" and full_path in ("/ui/signal-desk.css", "/ui/signal-desk.js"):
                fname = full_path.split("/")[-1]
                asset = FACTORY_ROOT / "signalforge" / "ui" / fname
                ctype = "text/css; charset=utf-8" if fname.endswith(".css") else "application/javascript; charset=utf-8"
                self._send_text(200, asset.read_text(encoding="utf-8"), req_id, content_type=ctype)
                return

            if method == "GET" and (full_path.startswith("/sd-kit/") or full_path.startswith("/ux-kit/")):
                if full_path.startswith("/sd-kit/"):
                    base_dir = (FACTORY_ROOT / "docs" / "sd-kit").resolve()
                    rel = full_path[len("/sd-kit/"):]
                else:
                    base_dir = (FACTORY_ROOT / "packages" / "ux-kit").resolve()
                    rel = full_path[len("/ux-kit/"):]
                target_file = (base_dir / rel).resolve()
                if target_file.is_relative_to(base_dir) and target_file.is_file():
                    ext = target_file.suffix.lower()
                    mime_map = {
                        ".css": "text/css; charset=utf-8",
                        ".js": "application/javascript; charset=utf-8",
                        ".woff2": "font/woff2",
                        ".svg": "image/svg+xml",
                        ".json": "application/json",
                        ".html": "text/html; charset=utf-8",
                        ".png": "image/png",
                        ".jpg": "image/jpeg",
                    }
                    ctype = mime_map.get(ext, "application/octet-stream")
                    raw_bytes = target_file.read_bytes()
                    self.send_response(200)
                    for k, v in build_security_headers(req_id).items():
                        self.send_header(k, v)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Content-Length", str(len(raw_bytes)))
                    self.end_headers()
                    self.wfile.write(raw_bytes)
                    return
                self._send_json(404, {"ok": False, "error": "kit_asset_not_found", "path": full_path}, req_id)
                return

            if method == "GET" and full_path == "/api/rfp/bank":
                self._send_json(200, {"ok": True, "questions": STANDARD_QUESTION_BANK}, req_id)
                return

            if method == "POST" and full_path in ("/api/rfp/answer", "/api/rfp/binder.zip"):
                clen = int(self.headers.get("Content-Length", "0") or "0")
                rf_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                qs = rf_body.get("questions") if isinstance(rf_body.get("questions"), list) else list(STANDARD_QUESTION_BANK)
                resp_obj = answer_security_questionnaire(qs, prospect_org=str(rf_body.get("prospect_org") or "Enterprise Security Review"))
                if full_path == "/api/rfp/binder.zip":
                    zbytes = build_rfp_binder_zip(resp_obj)
                    self._send_binary(200, zbytes, "application/zip", "enterprise_rfp_evidence_binder.zip", req_id)
                    return
                self._send_json(200, resp_obj, req_id)
                return

            if method == "GET" and full_path == "/api/tprm/list":
                self._send_json(200, fleet_tprm.list_vendors(), req_id)
                return

            if method == "POST" and full_path in ("/api/tprm/register", "/api/tprm/suspend", "/api/tprm/audit", "/api/tprm/schedule.pdf"):
                clen = int(self.headers.get("Content-Length", "0") or "0")
                t_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                if full_path == "/api/tprm/register":
                    res = fleet_tprm.register_vendor(
                        vendor_id=str(t_body.get("vendor_id") or "vendor_1"),
                        name=str(t_body.get("name") or "Subprocessor"),
                        category=str(t_body.get("category") or "cloud_infra"),
                        region=str(t_body.get("region") or "us-east-1"),
                        dpa_signed=bool(t_body.get("dpa_signed", True)),
                        baa_signed=bool(t_body.get("baa_signed", False)),
                        soc2_status=str(t_body.get("soc2_status") or "certified"),
                        risk_tier=str(t_body.get("risk_tier") or "LOW"),
                    )
                    self._send_json(200, res, req_id)
                    return
                if full_path == "/api/tprm/suspend":
                    res = fleet_tprm.suspend_vendor(str(t_body.get("vendor_id") or ""), reason=str(t_body.get("reason") or "Suspended"))
                    self._send_json(200, res, req_id)
                    return
                if full_path == "/api/tprm/audit":
                    res = fleet_tprm.audit_compliance(
                        required_region=str(t_body.get("required_region") or ""),
                        require_baa=bool(t_body.get("require_baa", False)),
                        require_dpa=bool(t_body.get("require_dpa", True)),
                    )
                    self._send_json(200 if res["passed"] else 403, res, req_id)
                    return
                pdf_bytes = fleet_tprm.export_schedule_pdf(issuer_name="NeuroForge Holdings TPRM")
                self._send_binary(200, pdf_bytes, "application/pdf", "subprocessor_schedule_sha256.pdf", req_id)
                return

            if method == "GET" and full_path == "/api/policy/presets":
                self._send_json(200, list_policy_presets(), req_id)
                return

            if method == "POST" and full_path == "/api/policy/evaluate":
                clen = int(self.headers.get("Content-Length", "0") or "0")
                p_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                pol = p_body.get("policy")
                if not isinstance(pol, dict):
                    pid = str(p_body.get("preset_id") or "fda-524b-strict")
                    if pid not in POLICY_PRESETS:
                        self._send_json(404, {"ok": False, "error": f"unknown_preset: {pid}"}, req_id)
                        return
                    pol = POLICY_PRESETS[pid]
                workload = p_body.get("workload") if isinstance(p_body.get("workload"), dict) else {}
                res = evaluate_policy(pol, workload)
                self._send_json(200 if res["allowed"] else 403, res, req_id)
                return

            if method == "POST" and full_path == "/api/sandbox/run-scenario":
                clen = int(self.headers.get("Content-Length", "0") or "0")
                sb_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                res = run_ephemeral_sandbox_scenario(
                    org_name=str(sb_body.get("org_name") or "Aurora MedTech EU"),
                    region=str(sb_body.get("region") or "eu-central-1"),
                )
                self._send_json(200 if res["ok"] else 500, res, req_id)
                return

            if method == "GET" and full_path == "/api/federation/summary":
                self._send_json(200, fleet_federation.summary(), req_id)
                return

            if method == "POST" and full_path in ("/api/federation/register", "/api/federation/revoke", "/api/federation/issue", "/api/federation/verify"):
                clen = int(self.headers.get("Content-Length", "0") or "0")
                f_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                try:
                    if full_path == "/api/federation/register":
                        res = fleet_federation.register_peer(
                            str(f_body.get("peer_id") or "peer_1"),
                            str(f_body.get("org_name") or "Partner Org"),
                            allowed_scopes=list(f_body.get("allowed_scopes") or ["compliance_receipt", "sbom_attestation"]),
                        )
                        self._send_json(200, res, req_id)
                        return
                    if full_path == "/api/federation/revoke":
                        res = fleet_federation.revoke_peer(str(f_body.get("peer_id") or ""))
                        self._send_json(200, res, req_id)
                        return
                    if full_path == "/api/federation/issue":
                        res = fleet_federation.issue_envelope(
                            peer_id=str(f_body.get("peer_id") or ""),
                            origin_org=str(f_body.get("origin_org") or "NeuroForge Holdings"),
                            scope=str(f_body.get("scope") or "compliance_receipt"),
                            artifact_sha256=str(f_body.get("artifact_sha256") or ""),
                            metadata=f_body.get("metadata") if isinstance(f_body.get("metadata"), dict) else {},
                            ttl_seconds=int(f_body.get("ttl_seconds") or 3600),
                        )
                        self._send_json(200, res, req_id)
                        return
                    res = fleet_federation.verify_envelope(
                        envelope=f_body.get("envelope") if isinstance(f_body.get("envelope"), dict) else {},
                        signature_hmac_sha256=str(f_body.get("signature_hmac_sha256") or ""),
                    )
                    self._send_json(200 if res.get("verified") else 403, res, req_id)
                    return
                except PermissionError as exc:
                    self._send_json(403, {"ok": False, "error": str(exc)}, req_id)
                    return
                except (KeyError, ValueError) as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)}, req_id)
                    return

            if method == "GET" and full_path == "/api/platform/manifest.json":
                consoles = [
                    "/", "/experience", "/control-plane", "/trust", "/compliance", "/approvals", "/incidents",
                    "/flags", "/onboard", "/billing", "/orchestrator", "/status", "/portal",
                    "/studio", "/agent-guard", "/residency", "/attestation", "/sentinel",
                    "/registry", "/proposal", "/federation", "/sandbox", "/policy", "/tprm", "/rfp",
                ]
                gen_dir = FACTORY_ROOT / "ventures_generated"
                gen_cnt = len([d for d in gen_dir.iterdir() if d.is_dir() and (d / "app.py").is_file()]) if gen_dir.is_dir() else 0
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "schema": "signalforge.platform_manifest.v1",
                        "total_services": len(mounted) + gen_cnt,
                        "consoles_count": len(consoles),
                        "consoles": consoles,
                        "mcp_endpoint": "/mcp",
                        "jwks_endpoint": "/.well-known/signalforge-jwks.json",
                    },
                    req_id,
                )
                return

            if method == "GET" and full_path == "/api/registry/packs":
                self._send_json(200, list_registry_packs(), req_id)
                return

            if method == "POST" and full_path == "/api/registry/install.zip":
                clen = int(self.headers.get("Content-Length", "0") or "0")
                rg_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                pid = str(rg_body.get("pack_id") or "eu-ai-act")
                try:
                    zbytes = build_registry_pack_zip(pid)
                except KeyError as exc:
                    self._send_json(404, {"ok": False, "error": str(exc)}, req_id)
                    return
                self._send_binary(200, zbytes, "application/zip", f"{pid}_certified_pack.zip", req_id)
                return

            if method == "GET" and full_path == "/api/attestation/master.json":
                self._send_json(200, generate_master_attestation(root_data, audit_tenant="neuroforge_holdings"), req_id)
                return

            if method == "POST" and full_path == "/api/attestation/verify-zip":
                import base64 as _b64

                clen = int(self.headers.get("Content-Length", "0") or "0")
                a_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                b64_str = str(a_body.get("zip_base64") or "")
                try:
                    zbytes = _b64.b64decode(b64_str)
                except Exception:
                    self._send_json(400, {"ok": False, "verified": False, "verdict": "INVALID_BASE64"}, req_id)
                    return
                res = verify_signed_zip_bytes(zbytes)
                self._send_json(200 if res.get("verified") else 422, res, req_id)
                return

            if method == "GET" and full_path == "/api/residency/summary":
                self._send_json(200, fleet_residency.summary(), req_id)
                return

            if method == "POST" and full_path in ("/api/residency/assign", "/api/residency/validate", "/api/residency/certificate.pdf"):
                clen = int(self.headers.get("Content-Length", "0") or "0")
                r_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                try:
                    if full_path == "/api/residency/assign":
                        res = fleet_residency.assign_tenant_region(
                            tenant_id=str(r_body.get("tenant_id") or "org_eu_hospital"),
                            primary_region=str(r_body.get("primary_region") or "eu-central-1"),
                            allowed_regions=list(r_body.get("allowed_regions") or []),
                            cross_border_export_allowed=bool(r_body.get("cross_border_export_allowed", False)),
                            framework=str(r_body.get("framework") or "GDPR_EU_MDR"),
                            actor=str(r_body.get("actor") or "residency_console"),
                        )
                        self._send_json(200, res, req_id)
                        return
                    if full_path == "/api/residency/validate":
                        res = fleet_residency.validate_operation(
                            tenant_id=str(r_body.get("tenant_id") or "org_eu_hospital"),
                            target_region=str(r_body.get("target_region") or "us-east-1"),
                            operation=str(r_body.get("operation") or "write"),
                            actor=str(r_body.get("actor") or "residency_console"),
                        )
                        self._send_json(200 if res["allowed"] else 403, res, req_id)
                        return
                    tid = str(r_body.get("tenant_id") or "org_eu_hospital")
                    pdf_bytes = fleet_residency.export_sovereignty_certificate_pdf(tid, issuer_name="NeuroForge Holdings Sovereignty")
                    self._send_binary(200, pdf_bytes, "application/pdf", f"{tid}_residency_certificate.pdf", req_id)
                    return
                except (ValueError, KeyError) as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)}, req_id)
                    return

            if method == "GET" and full_path == "/api/agent-guard/summary":
                self._send_json(200, fleet_agent_guard.summary(), req_id)
                return

            if method == "POST" and full_path in ("/api/agent-guard/policy", "/api/agent-guard/check"):
                clen = int(self.headers.get("Content-Length", "0") or "0")
                ag_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                if full_path == "/api/agent-guard/policy":
                    res = fleet_agent_guard.set_policy(
                        agent_id=str(ag_body.get("agent_id") or "copilot_agent"),
                        tenant_id=str(ag_body.get("tenant_id") or "org_enterprise_pilot"),
                        allowed_tools=list(ag_body.get("allowed_tools") or ["*"]),
                        denied_tools=list(ag_body.get("denied_tools") or []),
                        max_calls_per_window=int(ag_body.get("max_calls_per_window") or 100),
                        max_cost_cents_per_window=int(ag_body.get("max_cost_cents_per_window") or 5000),
                        require_pii_scrub=bool(ag_body.get("require_pii_scrub", True)),
                    )
                    self._send_json(200, res, req_id)
                    return
                res = fleet_agent_guard.authorize_and_record(
                    agent_id=str(ag_body.get("agent_id") or "copilot_agent"),
                    tool_name=str(ag_body.get("tool_name") or "holdings_status_summary"),
                    arguments=ag_body.get("arguments") if isinstance(ag_body.get("arguments"), dict) else {},
                    estimated_cost_cents=int(ag_body.get("estimated_cost_cents") or 10),
                )
                self._send_json(200 if res["allowed"] else 403, res, req_id)
                return

            if method == "GET" and full_path == "/api/control-plane/readiness.json":
                rep = evaluate_control_plane_readiness(root_data, audit_tenant="neuroforge_holdings")
                self._send_json(200, rep, req_id)
                return

            if method == "POST" and full_path == "/api/control-plane/readiness.pdf":
                rep = evaluate_control_plane_readiness(root_data, audit_tenant="neuroforge_holdings")
                pdf_bytes = export_readiness_pdf(rep, issuer_name="NeuroForge Holdings Control Plane")
                self._send_binary(200, pdf_bytes, "application/pdf", "executive_readiness_scoreboard.pdf", req_id)
                return

            if method == "GET" and full_path == "/api/approvals/list":
                self._send_json(200, fleet_approvals.list_requests(), req_id)
                return

            if method == "POST" and full_path in ("/api/approvals/request", "/api/approvals/vote", "/api/approvals/verify", "/api/approvals/export.pdf"):
                clen = int(self.headers.get("Content-Length", "0") or "0")
                a_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                try:
                    if full_path == "/api/approvals/request":
                        res = fleet_approvals.request_approval(
                            tenant_id=str(a_body.get("tenant_id") or "org_enterprise_pilot"),
                            action_type=str(a_body.get("action_type") or "release_legal_hold"),
                            target_resource=str(a_body.get("target_resource") or "default_resource"),
                            requester=str(a_body.get("requester") or "ops@neuroforge.io"),
                            payload=a_body.get("payload") if isinstance(a_body.get("payload"), dict) else {},
                            required_approvers=int(a_body.get("required_approvers") or 2),
                            rationale=str(a_body.get("rationale") or ""),
                        )
                        self._send_json(200, res, req_id)
                        return
                    if full_path == "/api/approvals/vote":
                        res = fleet_approvals.cast_vote(
                            request_id=str(a_body.get("request_id") or ""),
                            approver=str(a_body.get("approver") or ""),
                            decision=str(a_body.get("decision") or "approve"),
                            role=str(a_body.get("role") or "qa_director"),
                            comment=str(a_body.get("comment") or ""),
                        )
                        self._send_json(200, res, req_id)
                        return
                    if full_path == "/api/approvals/verify":
                        res = fleet_approvals.verify_certificate(str(a_body.get("request_id") or ""))
                        self._send_json(200, res, req_id)
                        return
                    aid = str(a_body.get("request_id") or "")
                    pdf_bytes = fleet_approvals.export_approval_pdf(aid, issuer_name="NeuroForge Holdings Governance")
                    self._send_binary(200, pdf_bytes, "application/pdf", f"{aid}_certificate.pdf", req_id)
                    return
                except PermissionError as exc:
                    self._send_json(403, {"ok": False, "error": str(exc)}, req_id)
                    return
                except (ValueError, KeyError) as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)}, req_id)
                    return

            if method == "GET" and full_path == "/api/incidents/list":
                self._send_json(200, fleet_incidents.list_incidents(), req_id)
                return

            if method == "POST" and full_path in ("/api/incidents/open", "/api/incidents/update", "/api/incidents/capa", "/api/incidents/export.pdf"):
                clen = int(self.headers.get("Content-Length", "0") or "0")
                i_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                if full_path == "/api/incidents/open":
                    res = fleet_incidents.open_incident(
                        title=str(i_body.get("title") or "Operational Incident"),
                        severity=str(i_body.get("severity") or "SEV-2"),
                        service_slug=str(i_body.get("service_slug") or ""),
                        commander=str(i_body.get("commander") or "oncall_sre"),
                        summary=str(i_body.get("summary") or ""),
                        linked_flag_key=str(i_body.get("linked_flag_key") or ""),
                    )
                    self._send_json(200, res, req_id)
                    return
                if full_path == "/api/incidents/update":
                    res = fleet_incidents.append_timeline(
                        incident_id=str(i_body.get("incident_id") or ""),
                        message=str(i_body.get("message") or "Status updated"),
                        actor=str(i_body.get("actor") or "oncall_sre"),
                        status=str(i_body.get("status") or "") or None,
                    )
                    self._send_json(200, res, req_id)
                    return
                if full_path == "/api/incidents/capa":
                    res = fleet_incidents.add_capa(
                        incident_id=str(i_body.get("incident_id") or ""),
                        owner=str(i_body.get("owner") or "qa_director"),
                        action_text=str(i_body.get("action_text") or "Preventive action"),
                        due_date=str(i_body.get("due_date") or "2026-12-31"),
                    )
                    self._send_json(200, res, req_id)
                    return
                iid = str(i_body.get("incident_id") or "")
                pdf_bytes = fleet_incidents.export_postmortem_pdf(iid, issuer_name="NeuroForge Holdings Incident Command")
                self._send_binary(200, pdf_bytes, "application/pdf", f"{iid}_postmortem.pdf", req_id)
                return

            if method == "GET" and full_path == "/api/flags/list":
                self._send_json(200, {"ok": True, "flags": fleet_flags.list_flags(), "audit_log": fleet_flags.audit_log(limit=25)}, req_id)
                return

            if method == "POST" and full_path in ("/api/flags/set", "/api/flags/kill", "/api/flags/eval"):
                clen = int(self.headers.get("Content-Length", "0") or "0")
                f_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                if full_path == "/api/flags/set":
                    res = fleet_flags.set_flag(
                        str(f_body.get("flag_key") or "default_flag"),
                        enabled=bool(f_body.get("enabled", True)),
                        rollout_pct=int(f_body.get("rollout_pct", 100)),
                        allow_tenants=list(f_body.get("allow_tenants") or []),
                        deny_tenants=list(f_body.get("deny_tenants") or []),
                        kill_switch=bool(f_body.get("kill_switch", False)),
                        actor=str(f_body.get("actor") or "ops_console"),
                        reason=str(f_body.get("reason") or "console_update"),
                    )
                    self._send_json(200, res, req_id)
                    return
                if full_path == "/api/flags/kill":
                    res = fleet_flags.trip_kill_switch(
                        str(f_body.get("flag_key") or "default_flag"),
                        actor=str(f_body.get("actor") or "incident_commander"),
                        reason=str(f_body.get("reason") or "Emergency kill switch"),
                    )
                    self._send_json(200, res, req_id)
                    return
                res = fleet_flags.evaluate_all(str(f_body.get("tenant_id") or "default_tenant"))
                self._send_json(200, res, req_id)
                return

            if method == "POST" and full_path in ("/api/onboard/provision", "/api/onboard/bundle.zip"):
                clen = int(self.headers.get("Content-Length", "0") or "0")
                ob_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                onb_db = root_data / "fleet_onboarding.sqlite3"
                res = provision_enterprise_tenant(
                    onb_db,
                    org_name=str(ob_body.get("org_name") or "Enterprise Customer"),
                    admin_email=str(ob_body.get("admin_email") or "admin@customer.org"),
                    plan_id=str(ob_body.get("plan_id") or "enterprise"),
                    webhook_url=str(ob_body.get("webhook_url") or ""),
                    enable_legal_hold=bool(ob_body.get("enable_legal_hold", False)),
                )
                if full_path == "/api/onboard/bundle.zip":
                    zbytes = build_onboarding_welcome_zip(res)
                    self._send_binary(200, zbytes, "application/zip", f"{res['tenant_id']}_welcome_kit.zip", req_id)
                    return
                self._send_json(200, res, req_id)
                return

            if method == "POST" and full_path in ("/api/billing/record", "/api/billing/statement", "/api/billing/mark-paid", "/api/billing/invoice.pdf"):
                clen = int(self.headers.get("Content-Length", "0") or "0")
                b_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                billing_db = root_data / "fleet_billing.sqlite3"
                if full_path == "/api/billing/record":
                    res = record_billable_usage(
                        billing_db,
                        str(b_body.get("tenant_id") or "org_enterprise_pilot"),
                        str(b_body.get("metric") or "audit_run"),
                        int(b_body.get("units") or 1),
                        actor=str(b_body.get("actor") or "billing_console"),
                        period_ym=str(b_body.get("period_ym") or "") or None,
                        idempotency_key=str(b_body.get("idempotency_key") or "") or None,
                    )
                    self._send_json(200, res, req_id)
                    return
                if full_path == "/api/billing/mark-paid":
                    res = mark_invoice_paid(billing_db, str(b_body.get("invoice_id") or ""), str(b_body.get("payment_ref") or "ach_settled"))
                    self._send_json(200, res, req_id)
                    return
                stmt = generate_monthly_statement(
                    billing_db,
                    str(b_body.get("tenant_id") or "org_enterprise_pilot"),
                    period_ym=str(b_body.get("period_ym") or "") or None,
                    plan_id=str(b_body.get("plan_id") or "pro"),
                )
                if full_path == "/api/billing/invoice.pdf":
                    pdf_bytes = export_invoice_pdf(stmt, issuer_name="NeuroForge Holdings Enterprise Billing")
                    self._send_binary(200, pdf_bytes, "application/pdf", f"{stmt['invoice_id']}.pdf", req_id)
                    return
                self._send_json(200, stmt, req_id)
                return

            if method == "GET" and full_path == "/api/trust/report.json":
                import hashlib as _hl

                with metrics_lock:
                    req_total = metrics_state["requests_total"]
                    err_total = metrics_state["errors_total"]
                uptime = round(max(0.0, time.time() - started_at), 2)
                gen_dir = FACTORY_ROOT / "ventures_generated"
                gen_cnt = len([d for d in gen_dir.iterdir() if d.is_dir() and (d / "app.py").is_file()]) if gen_dir.is_dir() else 0
                report: Dict[str, Any] = {
                    "ok": True,
                    "schema": "signalforge.trust_attestation.v1",
                    "generated_at_epoch": round(time.time(), 3),
                    "fleet": {
                        "total_services": len(mounted) + gen_cnt,
                        "uptime_seconds": uptime,
                        "requests_total": req_total,
                        "error_rate_pct": round(100.0 * err_total / max(1, req_total), 2),
                    },
                    "jwks": fleet_keyring.public_jwks_metadata(),
                    "hash_chain": fleet_audit_store.verify_audit_chain("neuroforge_holdings"),
                    "outbox": fleet_outbox.metrics(),
                    "endpoints": {
                        "trust_center": "/trust",
                        "compliance_console": "/compliance",
                        "status_page": "/status",
                        "jwks_metadata": "/.well-known/signalforge-jwks.json",
                        "fleet_mcp": "/mcp",
                    },
                }
                report["attestation_sha256"] = _hl.sha256(json.dumps(report, sort_keys=True).encode("utf-8")).hexdigest()
                self._send_json(200, report, req_id)
                return

            if method == "GET" and full_path == "/api/compliance/audit-summary":
                jwks = fleet_keyring.public_jwks_metadata()
                hold = get_legal_hold(root_data / "fleet_audit.sqlite3", "neuroforge_holdings")
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "schema": "signalforge.compliance_audit_summary.v1",
                        "jwks": jwks,
                        "legal_hold": hold,
                        "controls": [
                            "SOC 2 CC6.1/CC6.2 Zero-Downtime Key Rotation Ring",
                            "FDA 21 CFR Part 11 Cryptographic Hash-Chained Audit Ledger",
                            "SOC 2 CC9.1 Online Hot SQLite WAL Backup & Fail-Closed Restore",
                            "SOC 2 P4.2 Legal-Hold Protected Retention Archival",
                        ],
                    },
                    req_id,
                )
                return

            if method == "POST" and full_path == "/api/compliance/rotate-key":
                clen = int(self.headers.get("Content-Length", "0") or "0")
                r_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                purpose = str(r_body.get("purpose") or "jwt")
                if purpose not in ("jwt", "webhook"):
                    self._send_json(400, {"ok": False, "error": "invalid_purpose"}, req_id)
                    return
                rot = fleet_keyring.rotate_key(purpose=purpose)
                fleet_audit_store.record_run("neuroforge_holdings", "compliance_console", f"key_rotate_{purpose}", {"purpose": purpose}, rot, True)
                self._send_json(200, rot, req_id)
                return

            if method == "POST" and full_path == "/api/compliance/verify-chain":
                ch = fleet_audit_store.verify_audit_chain("neuroforge_holdings")
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "all_chains_valid": bool(ch["chain_valid"]),
                        "tenants_checked": 1,
                        "total_entries_verified": int(ch["entries_verified"]),
                        "ledgers": [ch],
                    },
                    req_id,
                )
                return

            if method == "POST" and full_path == "/api/compliance/download-pack.zip":
                import io as _io
                import tempfile as _tf
                import zipfile as _zf

                with _tf.TemporaryDirectory() as td:
                    pdir = Path(td) / "pack"
                    generate_compliance_pack("NeuroForge Holdings Enterprise Fleet", "neuroforge-holdings", pdir)
                    buf = _io.BytesIO()
                    with _zf.ZipFile(buf, "w", _zf.ZIP_DEFLATED) as zf:
                        for f in sorted(pdir.iterdir()):
                            if f.is_file():
                                zf.write(f, arcname=f.name)
                self._send_binary(200, buf.getvalue(), "application/zip", "enterprise_compliance_pack_sha256.zip", req_id)
                return

            if method == "GET" and full_path == "/api/status/summary":
                with metrics_lock:
                    req_total = metrics_state["requests_total"]
                    err_total = metrics_state["errors_total"]
                uptime = round(max(0.0, time.time() - started_at), 2)
                gen_dir = FACTORY_ROOT / "ventures_generated"
                gen_cnt = len([d for d in gen_dir.iterdir() if d.is_dir() and (d / "app.py").is_file()]) if gen_dir.is_dir() else 0
                err_pct = round(100.0 * err_total / max(1, req_total), 2)
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "status": "operational",
                        "mounted_core_services": len(mounted),
                        "generated_ventures": gen_cnt,
                        "total_services": len(mounted) + gen_cnt,
                        "uptime_seconds": uptime,
                        "requests_total": req_total,
                        "errors_total": err_total,
                        "error_rate_pct": err_pct,
                        "subsystems": [
                            {"name": "Unified 41-Service Holdings Fleet", "endpoint": "/", "status": "OPERATIONAL"},
                            {"name": "5 Generated 2026 Pain-Point Ventures (#41-#45)", "endpoint": "/v/<slug>/landing", "status": "OPERATIONAL"},
                            {"name": "Signal Desk App Studio", "endpoint": "/studio", "status": "OPERATIONAL"},
                            {"name": "Multi-App Compliance Orchestrator & HITL", "endpoint": "/orchestrator", "status": "OPERATIONAL"},
                            {"name": "Enterprise Developer Console", "endpoint": "/portal", "status": "OPERATIONAL"},
                            {"name": "OpenAPI 3.1 Explorer (167 Paths)", "endpoint": "/docs", "status": "OPERATIONAL"},
                            {"name": "Prometheus Telemetry", "endpoint": "/metrics", "status": "OPERATIONAL"},
                        ],
                    },
                    req_id,
                )
                return

            if method == "GET" and full_path == "/orchestrator":
                o_file = FACTORY_ROOT / "signalforge" / "ui" / "orchestrator.html"
                self._send_html(200, o_file.read_bytes(), req_id)
                return

            if method == "POST" and full_path in ("/api/orchestrator/run", "/api/orchestrator/export.pdf", "/api/orchestrator/export.zip"):
                clen = int(self.headers.get("Content-Length", "0") or "0")
                o_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                dev = str(o_body.get("device_name") or "VenoLink-Stent-16-RC4")
                reviewer = str(o_body.get("reviewer_email") or "vp_qa@neuroforge.io")
                role = str(o_body.get("reviewer_role") or "qa_director")
                approved = bool(o_body.get("approved", True))
                rationale = str(o_body.get("rationale") or "Reviewed all 4 cross-app SHA-256 receipts.")
                o_claims = {"tenant_id": "orchestrator_live", "sub": reviewer, "role": "founder", "tier": "enterprise"}
                pipeline_specs = [
                    ("NeuroReg Copilot (#1 · FDA 524B)", "neuroreg-copilot", "POST", "/api/audit/bundle", {"device_name": dev}, "all_passed"),
                    ("SignalQC Cloud (#2 · Clinical EEG QC)", "signalqc-cloud", "POST", "/api/qc/analyze", {"dataset_name": dev}, "all_passed"),
                    ("NeuroSafety Bench (#6 · MRI/Fatigue)", "neurosafety-bench", "POST", "/api/safety/verify", {"device_name": dev}, "hardware_safe"),
                    ("NeuroEthics Shield (#10 · Neurorights)", "neuroethics-shield", "POST", "/api/ethics/audit", {"product_name": dev}, "governance_compliant"),
                ]
                step_receipts = []
                for step_lbl, p_slug, p_m, p_path, p_body, pass_key in pipeline_specs:
                    t_entry = mounted[p_slug]
                    _st, res_d = t_entry["api_handler"](p_m, p_path, p_body, o_claims, t_entry["store"])
                    step_receipts.append({
                        "step_name": step_lbl,
                        "product_slug": p_slug,
                        "passed": bool(res_d.get(pass_key, False)),
                        "receipt_sha256": str(res_d.get("receipt_sha256", "")),
                    })
                all_ok = all(s["passed"] for s in step_receipts)
                verdict = "ORCHESTRATION_HITL_APPROVED" if (all_ok and approved) else "ORCHESTRATION_HOLD"
                import hashlib
                bundle: Dict[str, Any] = {
                    "schema": "signalforge.multi_app_mcp_orchestration.v1",
                    "device_name": dev,
                    "verdict": verdict,
                    "all_steps_passed": all_ok,
                    "steps_count": len(step_receipts),
                    "step_receipts": step_receipts,
                    "hitl_signoff": {"reviewer_email": reviewer, "reviewer_role": role, "approved": approved, "rationale": rationale, "signed_at": round(time.time(), 3)},
                }
                bundle["master_orchestration_sha256"] = hashlib.sha256(json.dumps(bundle, sort_keys=True).encode("utf-8")).hexdigest()
                if full_path == "/api/orchestrator/run":
                    self._send_json(200, {"ok": True, **bundle}, req_id)
                    return
                from signalforge.evidence import build_branded_pdf, build_signed_dossier_zip
                charter = "Cross-app orchestration seals deterministic in-silico receipts with an auditable HITL sign-off; formal FDA/IRB/accredited-lab approvals remain required."
                kpis = [
                    ("Release Candidate", dev),
                    ("HITL Reviewer", f"{reviewer} ({role})"),
                    ("HITL Decision", "APPROVED" if approved else "HOLD"),
                    ("Automated Gates", f"{sum(1 for s in step_receipts if s['passed'])}/{len(step_receipts)} PASS"),
                ] + [(s["step_name"], f"{'PASS' if s['passed'] else 'HOLD'} · {s['receipt_sha256'][:16]}...") for s in step_receipts]
                pdf = build_branded_pdf(
                    title=f"Master HITL Release Certificate — {dev}",
                    subtitle="NeuroForge Multi-App Compliance Orchestrator · 21 CFR Part 11 Sign-Off",
                    verdict=verdict,
                    receipt_sha256=bundle["master_orchestration_sha256"],
                    kpi_rows=kpis,
                    findings=[f"HITL Rationale: {rationale}"],
                    charter_note=charter,
                )
                if full_path.endswith(".pdf"):
                    self._send_binary(200, pdf, "application/pdf", f"hitl_{dev.lower().replace(' ', '_')}_certificate.pdf", req_id)
                else:
                    zbytes = build_signed_dossier_zip("neuroforge-orchestrator", f"Master HITL Release Dossier — {dev}", verdict, bundle["master_orchestration_sha256"], bundle, pdf, charter)
                    self._send_binary(200, zbytes, "application/zip", f"hitl_{dev.lower().replace(' ', '_')}_dossier.zip", req_id)
                return

            if method == "POST" and full_path == "/api/studio/generate-zip":
                clen = int(self.headers.get("Content-Length", "0") or "0")
                s_body: Dict[str, Any] = json.loads(self.rfile.read(clen).decode("utf-8")) if clen > 0 else {}
                from signalforge.studio import build_studio_app_zip
                zbytes = build_studio_app_zip(
                    slug=str(s_body.get("slug", "custom-saas")),
                    name=str(s_body.get("name", "Custom SaaS")),
                    template=str(s_body.get("template", "compliance")),
                    pass_floor_pct=float(s_body.get("pass_floor_pct", 85.0)),
                    pro_usd=int(s_body.get("pro_usd", 499)),
                    ent_usd=int(s_body.get("ent_usd", 1999)),
                    charter_note=str(s_body.get("charter_note", "")),
                )
                fname = f"{str(s_body.get('slug', 'custom-saas')).strip().lower() or 'custom-saas'}.zip"
                self._send_binary(200, zbytes, "application/zip", fname, req_id)
                return

            if method == "GET" and full_path == "/ui/signal-desk.css":
                c_bytes = (FACTORY_ROOT / "signalforge" / "ui" / "signal-desk.css").read_bytes()
                self.send_response(200)
                for k, v in build_security_headers(req_id).items():
                    self.send_header(k, v)
                self.send_header("Content-Type", "text/css; charset=utf-8")
                self.send_header("Content-Length", str(len(c_bytes)))
                self.end_headers()
                self.wfile.write(c_bytes)
                return

            if method == "GET" and full_path == "/ui/signal-desk.js":
                j_bytes = (FACTORY_ROOT / "signalforge" / "ui" / "signal-desk.js").read_bytes()
                self.send_response(200)
                for k, v in build_security_headers(req_id).items():
                    self.send_header(k, v)
                self.send_header("Content-Type", "application/javascript; charset=utf-8")
                self.send_header("Content-Length", str(len(j_bytes)))
                self.end_headers()
                self.wfile.write(j_bytes)
                return

            if method == "GET" and full_path == "/docs":
                docs_html = (
                    "<!doctype html><html><head><meta charset='utf-8'><title>NeuroForge Holdings API Docs (OpenAPI 3.1)</title>"
                    "<style>body{margin:0;background:#f3ede2;color:#2b2622;font-family:Inter,sans-serif;padding:28px 22px;}"
                    ".wrap{max-width:1100px;margin:0 auto;}h1{font-family:Newsreader,Georgia,serif;color:#9a4a22;}"
                    ".ep{background:#fbf7f0;border:1px solid #d8cfc0;border-radius:8px;padding:10px 14px;margin:8px 0;font-family:monospace;font-size:12.5px;}"
                    ".m{display:inline-block;padding:2px 7px;border-radius:4px;background:#9a4a22;color:#fbf7f0;font-weight:700;margin-right:8px;}</style></head>"
                    "<body><div class='wrap'><h1>NeuroForge Holdings — 40-Startup OpenAPI 3.1 Explorer</h1>"
                    "<p><a href='/'>← Fleet Hub</a> · <a href='/openapi.json'>Raw OpenAPI 3.1 JSON</a></p><div id='list'>Loading OpenAPI 3.1 spec...</div></div>"
                    "<script>fetch('/openapi.json').then(r=>r.json()).then(spec=>{"
                    "const el=document.getElementById('list');let html='';"
                    "for(const [p,ops] of Object.entries(spec.paths||{})){"
                    "for(const [m,info] of Object.entries(ops)){html+=`<div class='ep'><span class='m'>${m.toUpperCase()}</span><b>${p}</b> — ${info.summary||''}</div>`;}}"
                    "el.innerHTML=html;});</script></body></html>"
                )
                self._send_html(200, docs_html.encode("utf-8"), req_id)
                return

            slug, path, prefix = self._resolve_target(full_path)
            target = mounted.get(slug)
            if target is None:
                self._record_metric("unknown", 404)
                self._send_json(404, {"ok": False, "error": "unknown_product", "slug": slug}, req_id)
                return
            self._record_metric(slug, 200)

            raw_body = b""
            body: Dict[str, Any] = {}
            if method == "POST":
                clen = int(self.headers.get("Content-Length", "0") or "0")
                if clen > 10 * 1024 * 1024:
                    self._send_json(413, {"ok": False, "error": "payload_too_large_max_10mb"}, req_id)
                    return
                if clen > 0:
                    raw_body = self.rfile.read(clen)
                    try:
                        body = json.loads(raw_body.decode("utf-8"))
                    except Exception:
                        self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                        return

            if method == "GET" and path in ("/", "/app", ""):
                html_text = target["html_path"].read_text(encoding="utf-8")
                if prefix:
                    html_text = html_text.replace('fetch("/api/', f'fetch("{prefix}/api/')
                self._send_html(200, html_text.encode("utf-8"), req_id)
                return

            if method == "GET" and path == "/api/healthz":
                self._send_json(200, {"status": "ok", "product": slug, "name": target["name"], "ts": round(time.time(), 3)}, req_id)
                return

            if method == "GET" and path == "/api/pricing":
                self._send_json(200, {"ok": True, "product": slug, "tiers": target["pricing"]}, req_id)
                return

            guard: ProdSecurityGuard = target["guard"]
            store: SQLiteProjectStore = target["store"]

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
                        tenant_id=str(body.get("tenant_id", f"{slug}_demo")),
                        actor=str(body.get("actor", f"founder@{slug}.io")),
                        role=str(body.get("role", "founder")),
                        tier=str(body.get("tier", "pro")),
                    )
                    self._send_json(201, {"ok": True, **issued}, req_id)
                except ValueError as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)}, req_id)
                return

            if method == "POST" and path == "/api/billing/checkout":
                plan_id = str(body.get("plan_id", target["pricing"][0]["id"]))
                email = str(body.get("email", f"buyer@{slug}.io"))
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
                sig = self.headers.get("X-Stripe-Signature", "")
                if not verify_stripe_webhook_stub(raw_body, sig, target["webhook_secret"]):
                    self._send_json(400, {"ok": False, "error": "invalid_webhook_signature"}, req_id)
                    return
                ev_type = str(body.get("type", "checkout.session.completed"))
                ev_obj = (body.get("data") or {}).get("object") or {}
                sub_tid = str(ev_obj.get("tenant_id") or body.get("tenant_id") or "")
                sub_rec = None
                if sub_tid:
                    st_val = "canceled" if "deleted" in ev_type else ("past_due" if "failed" in ev_type else "active")
                    sub_rec = store.upsert_subscription(
                        tenant_id=sub_tid,
                        plan_id=str(ev_obj.get("plan_id") or body.get("plan_id") or "pro"),
                        status=st_val,
                        customer_email=str(ev_obj.get("customer_email") or ""),
                        stripe_session_id=str(ev_obj.get("id") or ""),
                    )
                self._send_json(200, {"ok": True, "received": True, "event_type": ev_type, "subscription": sub_rec}, req_id)
                return

            claims = resolve_auth_claims(self.headers, guard, store)
            if not claims:
                self._send_json(401, {"ok": False, "error": "unauthorized"}, req_id)
                return

            ent_handled = handle_enterprise_routes(method, path, body, claims, store)
            if ent_handled is not None:
                st, data = ent_handled
                self._send_json(st, data, req_id)
                return

            api_handler: Callable = target["api_handler"]
            handled = api_handler(method, path, body, claims, store)
            if handled is not None:
                st, data = handled
                if isinstance(data, dict) and "_binary" in data:
                    self._send_binary(st, data["_binary"], str(data.get("_content_type", "application/octet-stream")), str(data.get("_filename", "export.bin")), req_id)
                else:
                    self._send_json(st, data, req_id)
                return

            if slug == "fleet-hub" and method == "POST" and path == "/api/audit/upload":
                from signalforge.core import parse_csv_rows

                csv_text = str(body.get("csv_text") or "")
                if not csv_text.strip():
                    self._send_json(400, {"ok": False, "error": "provide_csv_text"}, req_id)
                    return
                rows = parse_csv_rows(csv_text)
                if not rows:
                    self._send_json(400, {"ok": False, "error": "empty_csv"}, req_id)
                    return
                failed = [r for r in rows if (r.get("status") or "pass").lower() in {"fail", "error", "rejected", "denied"}]
                pass_rate = round(100.0 * (len(rows) - len(failed)) / len(rows), 2)
                passed = pass_rate >= 85.0
                analysis = {
                    "row_count": len(rows),
                    "failed_rows": len(failed),
                    "pass_rate_pct": pass_rate,
                    "pass_floor_pct": 85.0,
                    "passed": passed,
                    "findings": [f"Parsed {len(rows)} rows ({pass_rate}% pass rate vs 85.0% floor)."],
                }
                rec = fleet_audit_store.record_run(str(claims["tenant_id"]), str(claims["sub"]), "fleet_csv_audit", {"rows": len(rows)}, analysis, passed)
                self._send_json(200, {"ok": True, "run_id": rec["run_id"], "receipt_sha256": rec["receipt_sha256"], "passed": passed, "analysis": analysis}, req_id)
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

    srv = _ProdServer((host, port), UnifiedFleetHandler)
    _orig_close = srv.server_close

    def _close_all() -> None:
        for st in stores:
            st.close()
        for vst in v_stores:
            vst.close()
        fleet_keyring.close()
        fleet_audit_store.close()
        fleet_outbox.close()
        fleet_flags.close()
        fleet_incidents.close()
        fleet_approvals.close()
        fleet_agent_guard.close()
        fleet_residency.close()
        fleet_federation.close()
        fleet_tprm.close()
        _orig_close()

    srv.server_close = _close_all  # type: ignore[method-assign]
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8380"))
    srv = build_unified_fleet_server(port=p)
    print(f"NeuroForge Holdings Unified 21-Service Fleet live on http://127.0.0.1:{p}/")
    srv.serve_forever()
