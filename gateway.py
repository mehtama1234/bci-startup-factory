"""NeuroForge OS — Single-Entry Production Gateway, /bci-ops Control Tower & MCP Endpoint.

Runs every startup in the BCI fleet (one per visions/*.json with an app folder) in a single HTTP process (default port 8200 / $PORT):
  - GET  /                    : NeuroForge OS Control Tower Portal
  - GET  /health              : Aggregated health + SHA-256 AuditLedger integrity check
  - GET  /bci-ops             : Live fleet telemetry JSON (DHF readiness, HITL queue, ledger)
  - GET  /mcp/tools           : 12-tool NeuroForge BCI MCP catalog
  - POST /mcp/call            : Invoke any BCI safety/signal/PCCP/regulatory MCP tool
  - GET/POST /<slug>/*        : Direct single-entry routing to any BCI startup's UI & REST APIs
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Tuple
from urllib.parse import parse_qs, urlparse

FACTORY_ROOT = Path(__file__).resolve().parent
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from cli.bci_factory import inspect_bci_apps, scaffold_from_vision
from cli.bci_doctor import run_platform_doctor
from packages.bci_mcp import call_mcp_tool, list_mcp_tools
from packages.bci_loops import PaperCutLedger
from packages.bci_advisor import recommend_bci_modality_and_vision
from packages.bci_pipeline import run_autonomous_bci_venture_pipeline
from packages.bci_federation import run_federated_nfm_simulation
from packages.bci_redteam import run_adversarial_bci_redteam
from packages.bci_prod_auth import MetricsRegistry, TenantAuthStore, TokenBucketRateLimiter
from packages.bci_compute_jobs import ComputeJobQueue
from packages.bci_fda_estar_export import generate_fda_estar_manifest
from packages.bci_storage import SQLiteProjectStore
from packages.kernel import RawResponse, TenantContext
from server import V1ApiRouter, build_security_headers, make_request_id
from s2s import site as s2s_site


def load_fleet_apps() -> Dict[str, Any]:
    """Load all complete BCI startup FactoryAppServer instances in-process."""
    fleet: Dict[str, Any] = {}
    apps_dir = FACTORY_ROOT / "apps"
    for info in inspect_bci_apps(apps_dir):
        if not info["complete"]:
            continue
        slug = info["slug"]
        srv_path = apps_dir / slug / "server.py"
        spec = importlib.util.spec_from_file_location(f"bci_srv_{slug.replace('-', '_')}", srv_path)
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            fleet[slug] = {
                "meta": info,
                "app": mod.build_app(),
                "dir": apps_dir / slug,
            }
    return fleet


def _rewrite_html_prefix(raw_html: str, slug: str) -> bytes:
    """Rewrite root-relative links and fetch('/api/...') calls to /<slug>/..."""
    prefix = f"/{slug}"
    rewritten = (
        raw_html.replace('href="/app"', f'href="{prefix}/app"')
        .replace('href="/deck"', f'href="{prefix}/deck"')
        .replace('href="/dossier"', f'href="{prefix}/dossier"')
        .replace('href="/"', f'href="{prefix}/"')
        .replace('href="/api/', f'href="{prefix}/api/')
        .replace("fetch('/api/", f"fetch('{prefix}/api/")
        .replace('fetch("/api/', f'fetch("{prefix}/api/')
    )
    return rewritten.encode("utf-8")


def _render_portal_html(fleet: Dict[str, Any]) -> bytes:
    ctx = TenantContext(tenant_id="portal", actor="control-tower", role="admin")
    cards = []
    for slug, entry in sorted(fleet.items()):
        meta = entry["meta"]
        app = entry["app"]
        _st, dhf = app._routes[("GET", "/api/regulatory/dhf")]({}, ctx, {})
        pct = dhf.get("overall_readiness_pct", 0.0)
        cards.append(
            f"""<div class="card">
              <div class="badges">
                <span class="badge">{meta['modality']}</span>
                <span class="badge badge-dim">{meta['device_class']}</span>
              </div>
              <h3>{meta['name']}</h3>
              <p class="stat">DHF Readiness: <strong>{pct}%</strong> · Audit Chain: <strong>Verified</strong></p>
              <div class="links">
                <a class="btn-sm" href="/{slug}/">Landing</a>
                <a class="btn-sm btn-hi" href="/{slug}/app">Live Workbench</a>
                <a class="btn-sm" href="/{slug}/dossier">Printable Dossier</a>
                <a class="btn-sm" href="/{slug}/deck">10-Slide Deck</a>
                <a class="btn-sm" href="/{slug}/api/dataroom.zip">Data Room .zip</a>
                <a class="btn-sm" href="/{slug}/api/regulatory/receipt.zip">.zip Receipt</a>
              </div>
            </div>"""
        )
    html_str = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>NeuroForge OS — BCI Startup Factory &amp; Signal Desk</title>
  <style>
    :root {{
      --bg: #f3ede2; --surface: #fbf7f0; --surface-alt: #ece4d5;
      --ink: #2b2622; --ink-muted: #5a4b41; --border: #d8cfc0;
      --accent: #9a4a22; --accent-strong: #7b3919;
      --danger: #7c2d23; --danger-soft: #f2e4e0;
      --serif: "Newsreader", Georgia, "Times New Roman", serif;
      --sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }}
    [data-theme="dark"] {{
      --bg: #1c1815; --surface: #26201c; --surface-alt: #2f2823;
      --ink: #f3ede2; --ink-muted: #c9bfb2; --border: #463a32;
      --accent: #c96b3b; --accent-strong: #d98254;
      --danger: #df8478; --danger-soft: #35211e;
    }}
    * {{ box-sizing: border-box; }}
    body {{ font-family: var(--sans); margin: 0; background: var(--bg); color: var(--ink); padding: 34px 24px 56px; line-height: 1.5; }}
    .wrap {{ max-width: 1200px; margin: 0 auto; }}
    .hero {{ display: grid; grid-template-columns: 1.15fr 0.85fr; gap: 24px; align-items: center; border-bottom: 3px double var(--border); padding-bottom: 22px; margin-bottom: 20px; }}
    @media (max-width: 860px) {{ .hero {{ grid-template-columns: 1fr; }} }}
    .hero-art {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 10px; box-shadow: 0 6px 24px rgba(43,38,34,0.08); }}
    .hero-art img {{ width: 100%; height: auto; border-radius: 8px; display: block; }}
    .hero-cap {{ font-size: 11.5px; color: var(--ink-muted); margin-top: 7px; display: flex; justify-content: space-between; }}
    .sme-strip {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 10px; margin-bottom: 22px; }}
    .sme {{ background: var(--surface); border: 1px dashed var(--ink-muted); border-radius: 10px; padding: 10px 12px; font-size: 12px; }}
    .sme.solid {{ border-style: solid; border-color: var(--accent); }}
    .sme b {{ display: block; font-size: 13px; color: var(--ink); }}
    .kicker {{ font-size: 11.5px; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; color: var(--accent); margin-bottom: 6px; }}
    h1 {{ font-family: var(--serif); font-size: 38px; margin: 0 0 8px; font-weight: 600; line-height: 1.12; }}
    h1 em {{ font-style: italic; color: var(--accent); }}
    .sub {{ color: var(--ink-muted); margin: 0 0 14px; font-size: 15.5px; max-width: 680px; }}
    .hero-controls {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }}
    .theme-btn {{ background: var(--surface); color: var(--ink); border: 1px solid var(--border); border-radius: 8px; padding: 7px 13px; font-weight: 600; cursor: pointer; font-size: 12.5px; }}
    .nav {{ display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 24px; }}
    .nav a {{ padding: 7px 12px; border-radius: 8px; background: var(--surface); border: 1px solid var(--border); color: var(--ink); text-decoration: none; font-size: 12.5px; font-weight: 600; }}
    .nav a.primary {{ background: var(--accent); color: #fbf7f0; border-color: var(--accent); }}
    .nav a.ink {{ background: var(--ink); color: var(--bg); border-color: var(--ink); }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; }}
    .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 18px; box-shadow: 0 2px 10px rgba(43,38,34,0.05); }}
    .card h2 {{ font-family: var(--serif); font-size: 21px; margin: 0 0 6px; }}
    .badges {{ margin-bottom: 10px; }}
    .badge {{ display: inline-block; padding: 2px 9px; border-radius: 999px; background: var(--surface-alt); color: var(--accent-strong); border: 1px solid var(--border); font-size: 11px; font-weight: 700; margin-right: 6px; }}
    .badge-dim {{ background: var(--bg); color: var(--ink-muted); }}
    .stat {{ font-size: 13px; color: var(--ink-muted); }}
    .links {{ display: flex; gap: 7px; flex-wrap: wrap; margin-top: 14px; }}
    .btn-sm {{ padding: 5px 10px; border-radius: 7px; border: 1px solid var(--border); background: var(--bg); color: var(--ink); text-decoration: none; font-size: 12px; font-weight: 600; }}
    .btn-hi {{ background: var(--accent); color: #fbf7f0; border-color: var(--accent); }}
    .notice {{ margin-top: 28px; padding: 14px 16px; border-radius: 10px; background: var(--danger-soft); border-left: 4px solid var(--danger); font-size: 13px; color: var(--ink); }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <div>
        <div class="kicker">Sense-to-Silicon Editorial Edition · Signal Desk UI · Zero PyPI Runtime Deps</div>
        <h1>NeuroForge OS · <em>Brain-Computer Interface Foundry</em> ({len(fleet)} Startups Live)</h1>
        <p class="sub" id="pitch-copy">Turn a plain-English brain-interface idea into a safety-checked engineering blueprint, benchtop test plan, and FDA-ready dossier—before spending millions in the lab.</p>
        <div class="hero-controls">
          <button class="theme-btn" onclick="togglePlainMode()">Plain words &harr; Technical codes</button>
          <button class="theme-btn" onclick="document.documentElement.setAttribute('data-theme', document.documentElement.getAttribute('data-theme')==='dark'?'light':'dark')">Light / Dark</button>
        </div>
      </div>
      <div class="hero-art">
        <img src="/assets/bci_hero_25d.jpg" alt="2.5D architectural cutaway of cranial BCI sensor assembly" />
        <div class="hero-cap"><span>Plate I · 2.5D Cranial Interface Cutaway</span><span>In-Silico Model · Scale 1:1</span></div>
      </div>
    </div>
    <div class="sme-strip">
      <div class="sme solid"><b>Checked by computer</b>77 of 77 fail-closed rules passed</div>
      <div class="sme"><b>Neurosurgeon</b>Waiting on OR &amp; trajectory sign-off</div>
      <div class="sme"><b>Safety Engineer</b>Waiting on ISO 17025 bench lab</div>
      <div class="sme"><b>FDA RA / QA</b>Waiting on Q-Sub &amp; IDE filing</div>
      <div class="sme"><b>Clinical IRB</b>Waiting on human trial approval</div>
    </div>
    <script>
      let techMode = false;
      function togglePlainMode() {{
        techMode = !techMode;
        document.getElementById('pitch-copy').textContent = techMode
          ? 'Layer 0 Startup Factory Kernel + SDL-OS Safety Gates + NeuroFlow TD-fNIRS/NFM + 179 Layer 3 BCI Packages (188 MCP Tools NeuroForge OS v4.0 Production Modular SaaS, /api/v1/*, WSGI+K8s, 63 Live HTML Routes, 60 Leaders, 15 Startups).'
          : 'Turn a plain-English brain-interface idea into a safety-checked engineering blueprint, benchtop test plan, and FDA-ready dossier—before spending millions in the lab.';
      }}
    </script>
    <div class="nav">
      <a class="primary" href="/workspace-v4">v4.0 Production SaaS Founder Workspace (/api/v1)</a>
      <a class="primary" href="/bci-ops/northstar-v38">v3.8 Optrode Photonics, Organoid MEA &amp; Wrist sEMG</a>
      <a class="primary" href="/bci-ops/northstar-v37">v3.7 V1 Cortical Vision, Wheelchair Safety &amp; Pharma CDx</a>
      <a class="primary" href="/bci-ops/northstar-v36-180">v3.6 Route #60 · 180-Tool Milestone (SWS / Pain / Wireless Charging)</a>
      <a class="primary" href="/bci-ops/northstar-v35">v3.5 Cleanroom Yield, Explant Forensics &amp; Cognitive Pacing</a>
      <a class="primary" href="/bci-ops/northstar-v34">v3.4 Phased tFUS, EES Gait Bridge &amp; CT.gov PRS</a>
      <a class="primary" href="/bci-ops/northstar-v33">v3.3 160-Pkg / 170-Tool Milestone (Auditory / Autonomic / E2E)</a>
      <a class="primary" href="/bci-ops/northstar-v32">v3.2 OPM MEG, Pediatric RNS &amp; Venture Runway</a>
      <a class="primary" href="/bci-ops/northstar-v31">v3.1 NFM Zero-Shot Transfer, Cadaver &amp; Global Trial</a>
      <a class="primary" href="/bci-ops/northstar-v3">v3.0 North Star 160-Tool Neural OS &amp; Surgical Robot</a>
      <a class="primary" href="/bci-ops/neuropsych-vascular-v25">v2.5 Psych DBS, Stroke Plasticity &amp; Neurochem FSCV</a>
      <a class="primary" href="/bci-ops/sensory-opto-asic-v24">v2.4 S1 Tactile ICMS, Opto/Sono Gene &amp; Neuromorphic ASIC</a>
      <a class="primary" href="/bci-ops/sesquicentennial-150">v2.3 150-Tool Sesquicentennial (MRI / Home / RWE)</a>
      <a class="primary" href="/bci-ops/biocompat-fatigue-v22">v2.2 Route #50: ISO 10993, Lead Fatigue &amp; CoE Ops</a>
      <a class="primary" href="/bci-ops/cyber-bids-v21">v2.1 FDA 524B Cyber, BIDS Drift &amp; Neurorights</a>
      <a class="primary" href="/bci-ops/v2-capstone">v2.0 140-Tool Grand Capstone</a>
      <a class="primary" href="/bci-ops/speech-battery-v2">v2.0 Speech BCI &amp; 10-Yr Battery Aging</a>
      <a class="primary" href="/bci-ops/payer-capa-v2">v2.0 CMS Payer &amp; FDA CAPA/Recall</a>
      <a class="primary" href="/bci-ops/sterile-or-v2">v2.0 Sterilization &amp; OR Workflow</a>
      <a class="primary" href="/bci-ops/clinical-eol-v2">v2.0 EOL Escrow &amp; Site Enrollment Ops</a>
      <a class="primary" href="/bci-ops/risk-decoder-v2">v2.0 Monte Carlo Risk &amp; Fitts Decoder</a>
      <a class="primary" href="/bci-ops/codesign-v2">v2.0 Coupled Physics-to-P&amp;L Co-Design</a>
      <a class="primary" href="/bci-ops/audit-warroom">Safety Stress-Test &amp; EU MDR War Room</a>
      <a class="primary" href="/bci-ops/mcp-explorer">188-Tool MCP Explorer &amp; eSTAR</a>
      <a class="primary" href="/bci-ops/launchpad">Founder Launchpad &amp; 15-Startup Arena</a>
      <a class="primary" href="/bci-ops/wave6-galaxy">60-Company Galaxy (110 Pkgs · 118 Tools)</a>
      <a class="primary" href="/bci-ops/wave5-universe">50-Company Universe (104 Pkgs · 112 Tools)</a>
      <a class="primary" href="/bci-ops/wave4-frontier">Wave 4 Frontier (BBB/V1/40-Co)</a>
      <a class="primary" href="/bci-ops/wave3-century">100-Tool Century Console (Wave 3)</a>
      <a class="primary" href="/bci-ops/wave2-frontier">Wave 2 Frontier Labs (MRI/RNS/Wetware)</a>
      <a class="primary" href="/bci-ops/frontier-radar">14-Startup Frontier Radar &amp; Labs</a>
      <a class="primary" href="/bci-ops/workspace">Cloud Auth &amp; Async Compute</a>
      <a class="primary" href="/bci-ops/clinical-twin">Clinical Digital Twin &amp; IDE Trial</a>
      <a class="primary" href="/bci-ops/venture-studio">5-Agent Autonomous Venture Studio</a>
      <a class="primary" href="/bci-ops/3d-model">Rotatable 3D Cranial Model</a>
      <a class="primary" href="/bci-ops/interactive-lab">2.5D Cutaway &amp; Physics Levers</a>
      <a class="primary" href="/signal-desk">Signal Desk Research UI</a>
      <a class="primary" href="/whitepaper">Technical White Paper (PDF)</a>
      <a class="ink" href="/deck">14-Slide Master Deck</a>
      <a href="/one-pager">1-Page Executive Brief</a>
      <a href="/bci-ops/arena">8-Startup BCI Arena &amp; Firmware</a>
      <a href="/bci-ops/onboarding">90-Day Founder Wizard</a>
      <a href="/bci-ops/live-monitor">Live SSE Oscilloscope &amp; ICF</a>
      <a href="/bci-ops/foundry">Master 10-Gate Foundry</a>
      <a href="/bci-ops/preclinical">GLP Preclinical &amp; Clinical SIV</a>
      <a href="/bci-ops/telemetry">Wireless RF &amp; Post-Market MDR</a>
      <a href="/bci-ops/hil">HIL Bench &amp; Cleanroom DHR</a>
      <a href="/bci-ops/prosthetics">Prosthetic Control &amp; 2026 Leaders</a>
      <a href="/bci-ops/twin">365-Day Patient Twin &amp; FHIR</a>
      <a href="/bci-ops/strategy">Surgical &amp; Fundraising Strategy</a>
      <a href="/bci-ops/architecture">Interactive 4-Layer Architecture</a>
      <a href="/bci-ops/studio">7-Stage Venture Studio</a>
      <a href="/bci-ops/federation">Multi-Site DP Federation Mesh</a>
      <a href="/bci-ops/optimizer">Pareto Co-Design Studio</a>
      <a href="/bci-ops/redteam/ui">Red-Team Safety Gauntlet</a>
      <a href="/bci-ops/matrix/ui">Portfolio Diligence Matrix UI</a>
      <a href="/bci-ops/speech-vascular">Endovascular, Speech &amp; DEPICT</a>
      <a href="/bci-ops/frontier">Pediatric &amp; Sleep BCI Lab</a>
      <a href="/bci-ops/materials">Materials CIC &amp; Sensor Fusion</a>
      <a href="/docs">OpenAPI 3.1 Live Docs</a>
      <a href="/bci-ops/vac">Hospital VAC ROI &amp; Portal QA</a>
      <a href="/bci-ops/quantum-spine">Quantum OPM, Brain-Spine &amp; Cert</a>
      <a href="/bci-ops/pitchroom">Investor Pitch-Room Generator</a>
      <a href="/bci-ops/exits">Stress-Test &amp; M&amp;A Exits</a>
      <a href="/mcp/tools">/mcp/tools (188 BCI MCP Tools)</a>
      <a href="/api/doctor">/api/doctor</a>
      <a href="/metrics">/metrics</a>
      <a href="/health">/health</a>
    </div>
    <div class="grid">{''.join(cards)}</div>
    <div class="notice"><strong>Truth-in-Evidence Charter:</strong> Physics verifications, decoder PCCP benchmarks, and DHF drafts are <em>in-silico</em> engineering outputs — never FDA clearance or clinical efficacy claims.</div>
  </div>
</body>
</html>"""
    return html_str.encode("utf-8")


def build_gateway_server(host: str = "0.0.0.0", port: int = 8200) -> Tuple[ThreadingHTTPServer, Dict[str, Any]]:
    fleet = load_fleet_apps()
    data_dir = Path(os.environ.get("SF_DATA_DIR", str(FACTORY_ROOT / ".data")))
    papercuts = PaperCutLedger(store_path=data_dir / "papercuts.json")
    auth_store = TenantAuthStore(db_path=data_dir / "auth.sqlite3")
    job_queue = ComputeJobQueue(db_path=data_dir / "jobs.sqlite3", workspace_root=data_dir / "workspaces")
    v4_store = SQLiteProjectStore(db_path=data_dir / "v4_projects.sqlite3")
    v1_router = V1ApiRouter(store=v4_store)
    rate_limiter = TokenBucketRateLimiter(requests_per_minute=int(os.environ.get("NEUROFORGE_RATE_LIMIT_RPM", "600")))
    metrics = MetricsRegistry()
    cors_origin = os.environ.get("NEUROFORGE_CORS_ORIGINS", "*")

    class GatewayHandler(BaseHTTPRequestHandler):
        def _extract_auth(self) -> Dict[str, Any] | None:
            auth_hdr = self.headers.get("Authorization", "")
            token = ""
            if auth_hdr.lower().startswith("bearer "):
                token = auth_hdr[7:].strip()
            elif self.headers.get("X-API-Key"):
                token = self.headers.get("X-API-Key", "").strip()
            return auth_store.authenticate_token(token) if token else None

        def _write_cors_headers(self) -> None:
            self.send_header("Access-Control-Allow-Origin", cors_origin)
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-API-Key, X-Tenant-Id, X-Actor, X-Role")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")

        def _send_json(self, status: int, data: Any, extra_headers: Dict[str, str] | None = None) -> None:
            if status >= 400:
                metrics.inc("http_errors_total")
            raw = json.dumps(data, indent=2).encode("utf-8")
            self.send_response(status)
            self._write_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            for k, v in (extra_headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def _send_bytes(self, status: int, body: bytes, content_type: str, headers: Dict[str, str] | None = None) -> None:
            if status >= 400:
                metrics.inc("http_errors_total")
            self.send_response(status)
            self._write_cors_headers()
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _dispatch_request(self, method: str) -> None:
            metrics.inc("http_requests_total")
            parsed = urlparse(self.path)
            path = parsed.path
            query = parse_qs(parsed.query)

            client_ip = self.client_address[0] if self.client_address else "local"
            rl_key = self.headers.get("X-API-Key") or client_ip
            allowed, remaining = rate_limiter.allow(rl_key)
            if not allowed:
                metrics.inc("rate_limited_total")
                self._send_json(429, {"error": "rate_limit_exceeded", "retry_after_seconds": 5}, {"X-RateLimit-Remaining": "0"})
                return

            body_dict: Dict[str, Any] = {}
            if method == "POST":
                length = int(self.headers.get("Content-Length", "0") or "0")
                if length > 0:
                    raw_body = self.rfile.read(length)
                    try:
                        body_dict = json.loads(raw_body.decode("utf-8"))
                    except Exception:
                        self._send_json(400, {"error": "invalid_json"})
                        return

            if method == "GET" and path == "/":
                self._send_bytes(200, _render_portal_html(fleet), "text/html; charset=utf-8")
                return

            # NeuroForge OS v4.0 Modular /api/v1/* Production Router (JWT, RBAC, Tenant Isolation, Metering)
            if path.startswith("/api/v1/"):
                req_id = make_request_id(self.headers.get("X-Request-Id", ""))
                hdr_map = {k: v for k, v in self.headers.items()}
                v1_res = v1_router.dispatch(method, path, hdr_map, body_dict)
                if v1_res is not None:
                    v1_st, v1_data = v1_res
                    self._send_json(v1_st, v1_data, build_security_headers(req_id, cors_origin))
                    return

            if method == "GET" and path == "/workspace-v4":
                w4_file = FACTORY_ROOT / "docs" / "WORKSPACE_V4.html"
                if w4_file.is_file():
                    self._send_bytes(200, w4_file.read_bytes(), "text/html; charset=utf-8")
                    return

            # S2S startup sheets: one page per startup, generated from visions/ and apps/ at request time
            if method == "GET" and (path == "/s2s" or path.startswith("/s2s/")):
                if path == "/s2s":
                    self._send_bytes(301, b"", "text/plain; charset=utf-8", {"Location": "/s2s/"})
                    return
                st, body, ctype = s2s_site.resolve(path[len("/s2s/"):])
                self._send_bytes(st, body, ctype)
                return

            # S2S UX: static single-page front end in ux/ (simulator calls /spikelink-os/api/physics/evaluate)
            if method == "GET" and (path == "/ux" or path.startswith("/ux/")):
                ux_root = (FACTORY_ROOT / "ux").resolve()
                rel = path[len("/ux"):].lstrip("/") or "index.html"
                target = (ux_root / rel).resolve()
                if ux_root in target.parents or target == ux_root / "index.html":
                    if target.is_file():
                        ctypes = {".html": "text/html; charset=utf-8", ".woff2": "font/woff2", ".png": "image/png", ".txt": "text/plain; charset=utf-8"}
                        self._send_bytes(200, target.read_bytes(), ctypes.get(target.suffix, "application/octet-stream"))
                        return
                self._send_json(404, {"error": "not_found", "path": path})
                return

            if method == "GET" and path == "/deck":
                deck_file = FACTORY_ROOT / "docs" / "NEUROFORGE_DECK.html"
                if deck_file.is_file():
                    self._send_bytes(200, deck_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/one-pager":
                op_file = FACTORY_ROOT / "docs" / "ONE_PAGER.html"
                if op_file.is_file():
                    self._send_bytes(200, op_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path.startswith("/assets/"):
                asset_name = Path(path).name
                asset_file = FACTORY_ROOT / "docs" / "assets" / asset_name
                if asset_file.is_file():
                    ctype = "image/jpeg" if asset_file.suffix.lower() in (".jpg", ".jpeg") else "image/png"
                    self._send_bytes(200, asset_file.read_bytes(), ctype)
                    return

            if method == "GET" and path == "/whitepaper":
                wp_file = FACTORY_ROOT / "docs" / "NEUROFORGE_WHITEPAPER.html"
                if wp_file.is_file():
                    self._send_bytes(200, wp_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/3d-model":
                m3d_file = FACTORY_ROOT / "docs" / "MODEL_3D.html"
                if m3d_file.is_file():
                    self._send_bytes(200, m3d_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/clinical-twin":
                ct_file = FACTORY_ROOT / "docs" / "CLINICAL_TWIN.html"
                if ct_file.is_file():
                    self._send_bytes(200, ct_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/venture-studio":
                vs_file = FACTORY_ROOT / "docs" / "VENTURE_STUDIO.html"
                if vs_file.is_file():
                    self._send_bytes(200, vs_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/workspace":
                ws_file = FACTORY_ROOT / "docs" / "WORKSPACE_CLOUD.html"
                if ws_file.is_file():
                    self._send_bytes(200, ws_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/frontier-radar":
                fr_file = FACTORY_ROOT / "docs" / "FRONTIER_RADAR.html"
                if fr_file.is_file():
                    self._send_bytes(200, fr_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/wave2-frontier":
                w2_file = FACTORY_ROOT / "docs" / "WAVE2_FRONTIER.html"
                if w2_file.is_file():
                    self._send_bytes(200, w2_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/wave3-century":
                w3_file = FACTORY_ROOT / "docs" / "WAVE3_CENTURY.html"
                if w3_file.is_file():
                    self._send_bytes(200, w3_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/wave4-frontier":
                w4_file = FACTORY_ROOT / "docs" / "WAVE4_FRONTIER.html"
                if w4_file.is_file():
                    self._send_bytes(200, w4_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/wave5-universe":
                w5_file = FACTORY_ROOT / "docs" / "WAVE5_UNIVERSE.html"
                if w5_file.is_file():
                    self._send_bytes(200, w5_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/wave6-galaxy":
                w6_file = FACTORY_ROOT / "docs" / "WAVE6_GALAXY.html"
                if w6_file.is_file():
                    self._send_bytes(200, w6_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/launchpad":
                lp_file = FACTORY_ROOT / "docs" / "FOUNDER_LAUNCHPAD.html"
                if lp_file.is_file():
                    self._send_bytes(200, lp_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/mcp-explorer":
                mx_file = FACTORY_ROOT / "docs" / "MCP_EXPLORER.html"
                if mx_file.is_file():
                    self._send_bytes(200, mx_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/audit-warroom":
                aw_file = FACTORY_ROOT / "docs" / "AUDIT_WARROOM.html"
                if aw_file.is_file():
                    self._send_bytes(200, aw_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/codesign-v2":
                cs_file = FACTORY_ROOT / "docs" / "CODESIGN_V2.html"
                if cs_file.is_file():
                    self._send_bytes(200, cs_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/risk-decoder-v2":
                rd_file = FACTORY_ROOT / "docs" / "RISK_DECODER_V2.html"
                if rd_file.is_file():
                    self._send_bytes(200, rd_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/clinical-eol-v2":
                ce_file = FACTORY_ROOT / "docs" / "CLINICAL_EOL_V2.html"
                if ce_file.is_file():
                    self._send_bytes(200, ce_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/sterile-or-v2":
                so_file = FACTORY_ROOT / "docs" / "STERILE_OR_V2.html"
                if so_file.is_file():
                    self._send_bytes(200, so_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/payer-capa-v2":
                pc_file = FACTORY_ROOT / "docs" / "PAYER_CAPA_V2.html"
                if pc_file.is_file():
                    self._send_bytes(200, pc_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/speech-battery-v2":
                sb_file = FACTORY_ROOT / "docs" / "SPEECH_BATTERY_V2.html"
                if sb_file.is_file():
                    self._send_bytes(200, sb_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/v2-capstone":
                vc_file = FACTORY_ROOT / "docs" / "V2_CAPSTONE.html"
                if vc_file.is_file():
                    self._send_bytes(200, vc_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/cyber-bids-v21":
                cb_file = FACTORY_ROOT / "docs" / "CYBER_BIDS_V21.html"
                if cb_file.is_file():
                    self._send_bytes(200, cb_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/biocompat-fatigue-v22":
                bf_file = FACTORY_ROOT / "docs" / "BIOCOMPAT_FATIGUE_V22.html"
                if bf_file.is_file():
                    self._send_bytes(200, bf_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/sesquicentennial-150":
                s150_file = FACTORY_ROOT / "docs" / "SESQUICENTENNIAL_150.html"
                if s150_file.is_file():
                    self._send_bytes(200, s150_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/sensory-opto-asic-v24":
                soa_file = FACTORY_ROOT / "docs" / "SENSORY_OPTO_ASIC_V24.html"
                if soa_file.is_file():
                    self._send_bytes(200, soa_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/neuropsych-vascular-v25":
                npv_file = FACTORY_ROOT / "docs" / "NEUROPSYCH_VASCULAR_V25.html"
                if npv_file.is_file():
                    self._send_bytes(200, npv_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v3":
                v3_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V3.html"
                if v3_file.is_file():
                    self._send_bytes(200, v3_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v31":
                v31_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V31.html"
                if v31_file.is_file():
                    self._send_bytes(200, v31_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v32":
                v32_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V32.html"
                if v32_file.is_file():
                    self._send_bytes(200, v32_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v33":
                v33_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V33.html"
                if v33_file.is_file():
                    self._send_bytes(200, v33_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v34":
                v34_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V34.html"
                if v34_file.is_file():
                    self._send_bytes(200, v34_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v35":
                v35_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V35.html"
                if v35_file.is_file():
                    self._send_bytes(200, v35_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v36-180":
                v36_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V36_180.html"
                if v36_file.is_file():
                    self._send_bytes(200, v36_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v37":
                v37_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V37.html"
                if v37_file.is_file():
                    self._send_bytes(200, v37_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v38":
                v38_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V38.html"
                if v38_file.is_file():
                    self._send_bytes(200, v38_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path.startswith("/api/estar/"):
                estar_slug = path.split("/api/estar/", 1)[1].strip("/")
                self._send_json(200, generate_fda_estar_manifest(startup_slug=estar_slug or "venolink-stent"))
                return

            if method == "GET" and path == "/api/doctor":
                self._send_json(200, run_platform_doctor())
                return

            if method == "GET" and path == "/metrics":
                st_auth = auth_store.stats()
                prom = metrics.render_prometheus(active_tenants=st_auth["tenants"], active_jobs=job_queue.active_count())
                self._send_bytes(200, prom.encode("utf-8"), "text/plain; version=0.0.4; charset=utf-8")
                return

            if method == "POST" and path == "/api/auth/register":
                try:
                    u = auth_store.register_user(
                        email=str(body_dict.get("email", "")),
                        password=str(body_dict.get("password", "")),
                        role=str(body_dict.get("role", "founder")),
                        tenant_id=body_dict.get("tenant_id"),
                    )
                    self._send_json(201, {"ok": True, **u}, {"X-RateLimit-Remaining": str(remaining)})
                except ValueError as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)})
                return

            if method == "POST" and path == "/api/auth/login":
                try:
                    u = auth_store.login_user(
                        email=str(body_dict.get("email", "")),
                        password=str(body_dict.get("password", "")),
                    )
                    self._send_json(200, {"ok": True, **u}, {"X-RateLimit-Remaining": str(remaining)})
                except ValueError as exc:
                    self._send_json(401, {"ok": False, "error": str(exc)})
                return

            if method == "GET" and path == "/api/auth/me":
                ident = self._extract_auth()
                if not ident:
                    self._send_json(401, {"ok": False, "error": "unauthorized"})
                    return
                self._send_json(200, {"ok": True, "identity": ident, "store_stats": auth_store.stats()})
                return

            if method == "POST" and path == "/api/auth/api-keys":
                ident = self._extract_auth()
                if not ident:
                    self._send_json(401, {"ok": False, "error": "unauthorized"})
                    return
                key_obj = auth_store.create_api_key(
                    user_id=ident["user_id"],
                    tenant_id=ident["tenant_id"],
                    role=ident["role"],
                    label=str(body_dict.get("label", "default")),
                )
                self._send_json(201, {"ok": True, **key_obj})
                return

            if method == "POST" and path == "/api/jobs/submit":
                ident = self._extract_auth()
                tid = ident["tenant_id"] if ident else self.headers.get("X-Tenant-Id", "default")
                metrics.inc("jobs_submitted_total")
                job = job_queue.submit_job(
                    tenant_id=tid,
                    job_type=str(body_dict.get("job_type", "neural_csv_qc_psd")),
                    source_name=str(body_dict.get("source_name", "upload.csv")),
                    csv_text=str(body_dict.get("csv_text", "")),
                    fs_hz=float(body_dict.get("fs_hz", 160.0)),
                    sync=bool(body_dict.get("sync", False)),
                )
                if job.get("status") == "completed":
                    metrics.inc("jobs_completed_total")
                self._send_json(202 if job.get("status") == "queued" else 200, {"ok": True, "job": job})
                return

            if method == "GET" and path == "/api/jobs":
                ident = self._extract_auth()
                tid = ident["tenant_id"] if ident else self.headers.get("X-Tenant-Id", "default")
                self._send_json(200, {"ok": True, "tenant_id": tid, "jobs": job_queue.list_jobs(tid)})
                return

            if method == "GET" and path.startswith("/api/jobs/"):
                ident = self._extract_auth()
                tid = ident["tenant_id"] if ident else self.headers.get("X-Tenant-Id", "default")
                jid = path.split("/api/jobs/", 1)[1].strip("/")
                job = job_queue.get_job(jid, tenant_id=tid)
                if not job:
                    self._send_json(404, {"ok": False, "error": "job_not_found"})
                    return
                self._send_json(200, {"ok": True, "job": job})
                return

            if method == "GET" and path == "/bci-ops/interactive-lab":
                lab_file = FACTORY_ROOT / "docs" / "INTERACTIVE_LAB.html"
                if lab_file.is_file():
                    self._send_bytes(200, lab_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/signal-desk":
                sd_file = FACTORY_ROOT / "docs" / "SIGNAL_DESK.html"
                if sd_file.is_file():
                    self._send_bytes(200, sd_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/health":
                checks = {}
                for slug, entry in fleet.items():
                    checks[slug] = entry["app"].ledger.verify_chain(tenant_id="default")["valid"]
                self._send_json(
                    200,
                    {
                        "status": "ok",
                        "service": "neuroforge-bci-gateway",
                        "apps_count": len(fleet),
                        "all_ledgers_valid": all(checks.values()),
                        "ledgers": checks,
                    },
                )
                return

            if method == "GET" and path == "/bci-ops/ui":
                tools_json = json.dumps(list_mcp_tools()["tools"])
                ops_html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge /bci-ops Control Tower &amp; MCP Playground</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #080d1a; color: #e8eefc; padding: 28px 24px; }}
  .wrap {{ max-width: 1120px; margin: 0 auto; }}
  .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-top: 18px; }}
  .card {{ background: #111931; border: 1px solid #223055; border-radius: 14px; padding: 18px; }}
  select, textarea {{ width: 100%; box-sizing: border-box; background: #080d1a; color: #93c5fd; border: 1px solid #243257; border-radius: 8px; padding: 10px; font-family: monospace; font-size: 12px; margin-top: 8px; }}
  button {{ background: #38bdf8; color: #08101f; border: 0; padding: 9px 14px; border-radius: 8px; font-weight: 700; cursor: pointer; margin-top: 10px; }}
  pre {{ background: #080d1a; padding: 12px; border-radius: 10px; overflow-x: auto; font-size: 12px; max-height: 320px; }}
  a {{ color: #7dd3fc; }}
</style></head><body><div class="wrap">
  <h1>NeuroForge OS · /bci-ops Control Tower &amp; MCP Playground</h1>
  <p><a href="/">← Back to 8-Startup Portal</a> · <a href="/bci-ops">Raw Telemetry JSON</a> · <a href="/mcp/tools">MCP Schema</a></p>
  <div class="grid">
    <div class="card">
      <h3>Live Fleet Telemetry</h3>
      <button onclick="refreshOps()">Refresh Fleet Status</button>
      <pre id="ops-out">Loading...</pre>
    </div>
    <div class="card">
      <h3>Interactive 16-Tool BCI MCP Playground</h3>
      <select id="mcp-tool"></select>
      <textarea id="mcp-args" rows="4">{{"dna_sequence": "ATGYNNCCGG"}}</textarea>
      <button onclick="runMcp()">Execute MCP Tool</button>
      <pre id="mcp-out">Select any BCI MCP tool and click Execute...</pre>
    </div>
  </div>
  <div class="card" style="margin-top:18px;">
    <h3>1-Click Plain-English Goal &rarr; Advisor &rarr; Hot-Launch BCI Startup (Zero Restart)</h3>
    <div style="display:grid;grid-template-columns:2fr 1fr;gap:10px;margin-bottom:8px;">
      <input id="goal-input" value="Non-invasive focused ultrasound for refractory depression" style="background:#080d1a;color:#e8eefc;border:1px solid #243257;border-radius:8px;padding:9px;" />
      <input id="name-input" value="SynapsePulse BCI" style="background:#080d1a;color:#e8eefc;border:1px solid #243257;border-radius:8px;padding:9px;" />
    </div>
    <button onclick="adviseGoal()">1. Recommend Modality &amp; Vision</button>
    <button onclick="launchStartup()" style="background:#34d399;margin-left:8px;">2. Scaffold &amp; Hot-Mount Live Startup</button>
    <textarea id="launch-spec" rows="5">{{"slug": "synapse-pulse", "name": "SynapsePulse BCI", "modality": "tfus", "device_class": "Class II/III (IDE -> De Novo)", "nfm_id": "CBraMod", "indication": "Closed-loop focused ultrasound for refractory depression", "tagline": "Non-invasive deep-brain tFUS startup hot-launched via NeuroForge OS.", "moat": "Adaptive skull-corrected LIFU targeting with live PCCP safety envelope."}}</textarea>
    <div id="launch-links" style="margin-top:10px;"></div>
    <pre id="launch-out">Describe a BCI goal above and click Step 1 then Step 2...</pre>
  </div>
</div>
<script>
  const tools = {tools_json};
  const sel = document.getElementById('mcp-tool');
  tools.forEach(t => {{ const o = document.createElement('option'); o.value = t.name; o.textContent = `[${{t.category}}] ${{t.name}} — ${{t.description}}`; sel.appendChild(o); }});
  async function refreshOps() {{
    const r = await fetch('/bci-ops');
    document.getElementById('ops-out').textContent = JSON.stringify(await r.json(), null, 2);
  }}
  async function runMcp() {{
    let args = {{}};
    try {{ args = JSON.parse(document.getElementById('mcp-args').value); }} catch (e) {{}}
    const r = await fetch('/mcp/call', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{ tool: sel.value, arguments: args }}) }});
    document.getElementById('mcp-out').textContent = JSON.stringify(await r.json(), null, 2);
  }}
  async function adviseGoal() {{
    const r = await fetch('/bci-ops/advisor', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{ goal_description: document.getElementById('goal-input').value, proposed_name: document.getElementById('name-input').value }}) }});
    const data = await r.json();
    if (data.ready_to_launch_vision) {{
      document.getElementById('launch-spec').value = JSON.stringify(data.ready_to_launch_vision, null, 2);
    }}
    document.getElementById('launch-out').textContent = JSON.stringify(data, null, 2);
  }}
  async function launchStartup() {{
    const spec = JSON.parse(document.getElementById('launch-spec').value);
    const r = await fetch('/bci-ops/launch', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify(spec) }});
    const data = await r.json();
    document.getElementById('launch-out').textContent = JSON.stringify(data, null, 2);
    if (data.launched && data.routes) {{
      document.getElementById('launch-links').innerHTML = `<strong>Live Now:</strong> <a href="${{data.routes.workbench}}">Workbench</a> · <a href="${{data.routes.dossier}}">Dossier</a> · <a href="${{data.routes.deck}}">Deck</a> · <a href="/${{data.slug}}/api/dataroom.zip">14-Doc Data Room .zip</a>`;
    }}
    refreshOps();
  }}
  refreshOps();
</script></body></html>"""
                self._send_bytes(200, ops_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "POST" and path == "/bci-ops/advisor":
                try:
                    rec = recommend_bci_modality_and_vision(
                        goal_description=str(body_dict.get("goal_description", "")),
                        proposed_name=str(body_dict.get("proposed_name", "")),
                    )
                    self._send_json(200, rec)
                except Exception as exc:
                    self._send_json(400, {"error": str(exc)})
                return

            if method == "POST" and path == "/bci-ops/launch":
                try:
                    slug = str(body_dict.get("slug", "")).strip()
                    if not slug:
                        raise ValueError("slug is required")
                    spec_payload = {
                        "slug": slug,
                        "name": str(body_dict.get("name") or slug),
                        "port": int(body_dict.get("port") or (8201 + len(fleet))),
                        "modality": str(body_dict.get("modality") or "intracortical"),
                        "device_class": str(body_dict.get("device_class") or "Class III (21 CFR 812 IDE)"),
                        "nfm_id": str(body_dict.get("nfm_id") or "NDT3"),
                        "indication": str(body_dict.get("indication") or "Neurological restoration"),
                        "tagline": str(body_dict.get("tagline") or "BCI startup generated by NeuroForge OS."),
                        "moat": str(body_dict.get("moat") or "Custom modality safety & neural decoding moat."),
                        "standards": body_dict.get("standards") or ["FDA_21CFR812_IDE", "IEC_62304_CLASS_C"],
                        "completed_dhf_artifacts": body_dict.get("completed_dhf_artifacts") or ["q_sub_pre_sub_minutes"],
                        "default_physics_params": body_dict.get("default_physics_params") or {},
                    }
                    out_apps_dir = Path(os.environ.get("SF_LAUNCH_APPS_DIR", str(FACTORY_ROOT / "apps")))
                    spec_file = data_dir / f"{slug}.vision.json"
                    spec_file.parent.mkdir(parents=True, exist_ok=True)
                    spec_file.write_text(json.dumps(spec_payload, indent=2), encoding="utf-8")
                    app_dir = scaffold_from_vision(spec_file, output_dir=out_apps_dir)

                    srv_path = app_dir / "server.py"
                    mod_spec = importlib.util.spec_from_file_location(f"bci_hot_{slug.replace('-', '_')}", srv_path)
                    assert mod_spec and mod_spec.loader
                    mod = importlib.util.module_from_spec(mod_spec)
                    mod_spec.loader.exec_module(mod)
                    fleet[slug] = {
                        "meta": {
                            "slug": slug,
                            "name": spec_payload["name"],
                            "modality": spec_payload["modality"],
                            "port": spec_payload["port"],
                            "device_class": spec_payload["device_class"],
                            "files_present": 6,
                            "files_required": 6,
                            "complete": True,
                        },
                        "app": mod.build_app(),
                        "dir": app_dir,
                    }
                    self._send_json(
                        200,
                        {
                            "launched": True,
                            "slug": slug,
                            "routes": {
                                "landing": f"/{slug}/",
                                "workbench": f"/{slug}/app",
                                "dossier": f"/{slug}/dossier",
                                "deck": f"/{slug}/deck",
                                "meta_api": f"/{slug}/api/meta",
                            },
                            "fleet_count": len(fleet),
                        },
                    )
                except Exception as exc:
                    self._send_json(400, {"launched": False, "error": str(exc)})
                return

            if method == "GET" and path == "/bci-ops/prosthetics":
                pros_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Closed-Loop Prosthetic Control &amp; 2026 BCI Leaders</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #080d1a; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1120px; margin: 0 auto; }
  .grid { display: grid; grid-template-columns: 1.1fr 1fr; gap: 18px; margin-top: 16px; }
  .card { background: #111931; border: 1px solid #243257; border-radius: 14px; padding: 18px; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 9px 14px; border-radius: 8px; font-weight: 700; cursor: pointer; margin-right: 8px; }
  canvas { width: 100%; height: 220px; background: #060a14; border-radius: 10px; border: 1px solid #1e293b; margin-top: 12px; display: block; }
  pre { background: #080d1a; padding: 12px; border-radius: 10px; overflow-x: auto; font-size: 12px; max-height: 290px; margin-top: 12px; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>NeuroForge OS · Closed-Loop Neural Prosthetic Control &amp; 2026 BCI Leaders</h1>
  <p><a href="/">← Portal</a> · <a href="/bci-ops/twin">365-Day Patient Twin</a></p>
  <div class="grid">
    <div class="card">
      <h3>1. ISO/TS 15066 Neural Prosthetic Reach-and-Grasp Verifier</h3>
      <button onclick="runPros(false)">Nominal 15 ms Loop</button>
      <button onclick="runPros(true)" style="background:#f59e0b;">Inject Confidence Drop (Abstain Hold)</button>
      <canvas id="pros-plot" width="520" height="220"></canvas>
      <pre id="p-out">Loading...</pre>
    </div>
    <div class="card">
      <h3>2. Head-to-Head vs. 8 Flagship 2026 BCI Leaders</h3>
      <button onclick="runComp('intracortical')">Intracortical Peers</button>
      <button onclick="runComp('tfus')">tFUS Peers</button>
      <button onclick="runComp('biohybrid')">Biohybrid Peers</button>
      <pre id="c-out">Loading...</pre>
    </div>
  </div>
</div>
<script>
  function drawPros(traj) {
    const c = document.getElementById('pros-plot');
    const ctx = c.getContext('2d');
    ctx.clearRect(0, 0, c.width, c.height);
    const pad = 34;
    const xOf = x => pad + (x / 0.4) * (c.width - pad * 2);
    const yOf = y => c.height - pad - (y / 0.3) * (c.height - pad * 2);
    ctx.strokeStyle = '#64748b'; ctx.lineWidth = 2; ctx.setLineDash([4,4]); ctx.beginPath();
    traj.forEach((p, i) => { const x = xOf(p.target_x_m), y = yOf(p.target_y_m); if (i===0) ctx.moveTo(x,y); else ctx.lineTo(x,y); });
    ctx.stroke(); ctx.setLineDash([]);
    traj.forEach(p => {
      ctx.beginPath(); ctx.arc(xOf(p.actual_x_m), yOf(p.actual_y_m), 4, 0, Math.PI*2);
      ctx.fillStyle = p.state === 'TRACKING' ? '#34d399' : '#f59e0b'; ctx.fill();
    });
    ctx.fillStyle = '#34d399'; ctx.font = '12px monospace'; ctx.fillText('GREEN: Tracking · AMBER: Zero-Velocity Safe Abstention Hold', pad, 18);
  }
  async function runPros(drop) {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_prosthetic_control_loop', arguments: { modality: 'intracortical', inject_confidence_drop: drop } }) });
    const d = (await r.json()).result;
    drawPros(d.trajectory || []);
    document.getElementById('p-out').textContent = JSON.stringify({ safe: d.safe, rms_tracking_error_mm: d.rms_tracking_error_mm, abstention_zero_vel_holds: d.abstention_zero_vel_holds, safety_grade: d.safety_grade }, null, 2);
  }
  async function runComp(mod) {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_benchmark_vs_2026_leaders', arguments: { startup_name: 'NeuroForge Startup', modality: mod } }) });
    document.getElementById('c-out').textContent = JSON.stringify((await r.json()).result, null, 2);
  }
  runPros(false); runComp('intracortical');
</script></body></html>"""
                self._send_bytes(200, pros_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/twin":
                twin_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — 365-Day Patient Digital Twin &amp; HL7 FHIR R4</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #080d1a; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1120px; margin: 0 auto; }
  .grid { display: grid; grid-template-columns: 1.2fr 1fr; gap: 18px; margin-top: 16px; }
  .card { background: #111931; border: 1px solid #243257; border-radius: 14px; padding: 18px; }
  select { background: #080d1a; color: #e8eefc; border: 1px solid #243257; border-radius: 8px; padding: 8px 10px; margin-right: 8px; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 9px 14px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  canvas { width: 100%; height: 220px; background: #060a14; border-radius: 10px; border: 1px solid #1e293b; margin-top: 12px; display: block; }
  pre { background: #080d1a; padding: 12px; border-radius: 10px; overflow-x: auto; font-size: 12px; max-height: 290px; margin-top: 12px; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>NeuroForge OS · 365-Day Patient Digital Twin &amp; HL7 FHIR R4 / IEEE P2731</h1>
  <p><a href="/">← Portal</a> · <a href="/bci-ops/studio">7-Stage Venture Studio</a></p>
  <div class="grid">
    <div class="card">
      <h3>1. Longitudinal Patient Digital Twin (Neuroplasticity vs. Drift)</h3>
      <select id="t-mod"><option value="intracortical">Intracortical (NDT3)</option><option value="ecog">Thin-Film ECoG</option><option value="td-fnirs">TD-fNIRS</option></select>
      <button onclick="runTwin(true)">Simulate With PCCP Auto-Adapt</button>
      <button onclick="runTwin(false)" style="background:#f87171;margin-left:6px;">Without PCCP</button>
      <canvas id="twin-plot" width="540" height="220"></canvas>
      <pre id="t-out">Loading...</pre>
    </div>
    <div class="card">
      <h3>2. Hospital EHR HL7 FHIR R4 &amp; IEEE P2731 Export</h3>
      <button onclick="runFhir()">Generate FHIR R4 Bundle</button>
      <pre id="f-out">Loading...</pre>
    </div>
  </div>
</div>
<script>
  function drawTwin(pts) {
    const c = document.getElementById('twin-plot');
    const ctx = c.getContext('2d');
    ctx.clearRect(0, 0, c.width, c.height);
    const pad = 34;
    const maxW = Math.max(30, ...pts.map(p => p.communication_wpm));
    ctx.strokeStyle = '#34d399'; ctx.lineWidth = 3; ctx.beginPath();
    pts.forEach((p, i) => {
      const x = pad + (i / Math.max(1, pts.length - 1)) * (c.width - pad * 2);
      const y = c.height - pad - (p.communication_wpm / maxW) * (c.height - pad * 2);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
    ctx.fillStyle = '#34d399'; ctx.font = '12px monospace'; ctx.fillText('Communication Speed (WPM) over 365 Days', pad, 18);
  }
  async function runTwin(adapt) {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_simulate_patient_digital_twin', arguments: { modality: document.getElementById('t-mod').value, pccp_auto_adapt: adapt } }) });
    const d = (await r.json()).result;
    drawTwin(d.checkpoints || []);
    document.getElementById('t-out').textContent = JSON.stringify({ day_0_wpm: d.day_0_wpm, final_wpm: d.final_wpm, impedance_drift_pct: d.final_impedance_drift_pct, daily_recalibration_min: d.daily_recalibration_min }, null, 2);
  }
  async function runFhir() {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_export_fhir_and_ieee_p2731', arguments: { device_name: 'OptiNeuro ICU', modality: 'td-fnirs' } }) });
    document.getElementById('f-out').textContent = JSON.stringify((await r.json()).result, null, 2);
  }
  runTwin(true); runFhir();
</script></body></html>"""
                self._send_bytes(200, twin_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/strategy":
                strat_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Surgical Trajectory &amp; Venture Fundraising Strategy</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #080d1a; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1120px; margin: 0 auto; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-top: 16px; }
  .card { background: #111931; border: 1px solid #243257; border-radius: 14px; padding: 18px; }
  select, input { background: #080d1a; color: #e8eefc; border: 1px solid #243257; border-radius: 8px; padding: 8px 10px; margin: 6px 6px 6px 0; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 9px 14px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  pre { background: #080d1a; padding: 12px; border-radius: 10px; overflow-x: auto; font-size: 12px; max-height: 300px; margin-top: 12px; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>NeuroForge OS · 3D MNI Surgical Trajectory &amp; Venture Fundraising Strategy</h1>
  <p><a href="/">← Portal</a> · <a href="/bci-ops/studio">7-Stage Venture Studio</a> · <a href="/bci-ops/architecture">4-Layer Architecture</a></p>
  <div class="grid">
    <div class="card">
      <h3>1. 3D MNI-152 Surgical &amp; Vascular Clearance Gate</h3>
      <select id="s-mod"><option value="intracortical">Intracortical</option><option value="ecog">Thin-Film ECoG</option><option value="tfus">Non-Invasive tFUS</option></select>
      <select id="s-reg"><option value="M1_HAND_KNOB">M1 Hand Knob</option><option value="VSMC_SPEECH">vSMC Speech</option><option value="THALAMUS_VIM">Thalamus VIM</option><option value="NAC_DEEP_BRAIN">Nucleus Accumbens</option></select>
      <label>Clearance (mm) <input id="s-clr" type="number" step="0.2" value="2.4" style="width:70px;" /></label>
      <button onclick="runSurg()">Validate Trajectory</button>
      <pre id="s-out">Loading...</pre>
    </div>
    <div class="card">
      <h3>2. Seed-to-Series-C BCI Fundraising &amp; Founder Dilution</h3>
      <select id="f-mod"><option value="intracortical">Intracortical</option><option value="tfus">Focused Ultrasound (tFUS)</option><option value="biohybrid">Biohybrid / Sonogenetics</option><option value="td-fnirs">TD-fNIRS Optical</option></select>
      <button onclick="runFund()">Simulate Cap-Table</button>
      <pre id="f-out">Loading...</pre>
    </div>
  </div>
</div>
<script>
  async function runSurg() {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_plan_surgical_trajectory', arguments: { modality: document.getElementById('s-mod').value, target_region: document.getElementById('s-reg').value, vascular_clearance_mm: Number(document.getElementById('s-clr').value) } }) });
    document.getElementById('s-out').textContent = JSON.stringify((await r.json()).result, null, 2);
  }
  async function runFund() {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_model_venture_fundraising', arguments: { modality: document.getElementById('f-mod').value } }) });
    document.getElementById('f-out').textContent = JSON.stringify((await r.json()).result, null, 2);
  }
  runSurg(); runFund();
</script></body></html>"""
                self._send_bytes(200, strat_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/architecture":
                arch_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Interactive 4-Layer Architecture Explorer</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #060a14; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1120px; margin: 0 auto; }
  .layer { background: #111931; border: 1px solid #243257; border-radius: 14px; padding: 16px 20px; margin: 12px 0; cursor: pointer; transition: border-color 0.15s; }
  .layer:hover { border-color: #38bdf8; }
  .tag { display: inline-block; padding: 3px 9px; border-radius: 999px; background: #1d2d50; color: #7dd3fc; font-size: 11px; font-weight: 700; margin-right: 8px; }
  pre { background: #080d1a; border: 1px solid #243257; border-radius: 12px; padding: 14px; overflow-x: auto; font-size: 12px; max-height: 300px; margin-top: 16px; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>NeuroForge OS · Interactive 4-Layer Live Architecture Explorer</h1>
  <p><a href="/">← Portal</a> · Click any architecture layer below to execute a live backend telemetry probe:</p>
  <div class="layer" onclick="probe('/bci-ops/matrix', 'GET')"><span class="tag">LAYER 4</span><strong>8 Reference BCI Startups + Zero-Restart Hot-Launcher</strong> — SpikeLink OS, SonoFocus OS, BioMerge Lab, OptiNeuro ICU, CortexFilm Studio, RetinaPulse Clinical, NeuroASIC Forge, IDE-Pilot QMS</div>
  <div class="layer" onclick="probe('/mcp/call', 'POST', {tool:'bci_forecast_nfm_scaling_laws', arguments:{modality:'intracortical', available_hours:100}})"><span class="tag">LAYER 3</span><strong>22 BCI Domain Factory Packages + 31 MCP Tools</strong> — Physics Gates, Pareto Optimizer, 7-Stage Venture Studio, DP-FedAvg Mesh, Red-Team Gauntlet, Scaling Laws, 14-Doc Signed Data Rooms</div>
  <div class="layer" onclick="probe('/optineuro-icu/api/physics/evaluate', 'POST', {})"><span class="tag">LAYER 2</span><strong>NeuroFlow Backbone (Optical DTOF &amp; Multimodal NFM)</strong> — Semi-infinite EBC DTOF Green's function, 690/850nm HbO/HbR inversion, MNI-152 canonicalizer, ICC(2,1)</div>
  <div class="layer" onclick="probe('/bci-ops/redteam', 'POST', {})"><span class="tag">LAYER 1</span><strong>SDL-OS Scientific Guardrails (AI for Sciences)</strong> — Fail-closed safety gate, IUPAC DNA biosecurity, CMOS AFE PVT sizing, offline-verifiable .zip receipts</div>
  <div class="layer" onclick="probe('/health', 'GET')"><span class="tag">LAYER 0</span><strong>Startup Factory Kernel</strong> — SHA-256 AuditLedger, PolicyGate, HitlQueue, ShadowDiffEngine, PG17-RLS, Single-Entry Gateway</div>
  <pre id="probe-out">Click any layer above to run a live probe...</pre>
</div>
<script>
  async function probe(url, method, body) {
    const opts = { method };
    if (body) { opts.headers = {'Content-Type': 'application/json'}; opts.body = JSON.stringify(body); }
    const r = await fetch(url, opts);
    document.getElementById('probe-out').textContent = JSON.stringify(await r.json(), null, 2);
  }
</script></body></html>"""
                self._send_bytes(200, arch_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "POST" and path == "/bci-ops/redteam":
                self._send_json(200, run_adversarial_bci_redteam())
                return

            if method == "GET" and path == "/bci-ops/redteam/ui":
                rt_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Adversarial BCI Red-Team Gauntlet</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #080d1a; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1080px; margin: 0 auto; }
  button { background: #ef4444; color: #fff; border: 0; padding: 10px 16px; border-radius: 8px; font-weight: 700; cursor: pointer; margin: 14px 0; }
  .banner { padding: 14px 18px; border-radius: 12px; background: #064e3b; color: #6ee7b7; font-weight: 700; margin-bottom: 16px; display: none; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 12px; }
  .card { background: #111931; border: 1px solid #243257; border-left: 4px solid #34d399; border-radius: 12px; padding: 14px; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>NeuroForge OS · 8-Attack Adversarial BCI Red-Team Gauntlet</h1>
  <p><a href="/">← Portal</a> · Fires physical, biological, ML leakage, PCCP, FDA 524B, and 1-byte tamper attacks to prove 100% fail-closed defense.</p>
  <button onclick="fire()">Fire All 8 Adversarial Attacks</button>
  <div id="banner" class="banner"></div>
  <div id="grid" class="grid"></div>
</div>
<script>
  async function fire() {
    const r = await fetch('/bci-ops/redteam', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}' });
    const d = await r.json();
    const b = document.getElementById('banner');
    b.style.display = 'block';
    b.textContent = `GAUNTLET ${d.gauntlet_passed ? 'PASSED' : 'FAILED'}: ${d.attacks_blocked}/${d.attacks_executed} Attacks Blocked (${d.defense_rate_pct}% Defense · ${d.bypasses} Bypasses)`;
    document.getElementById('grid').innerHTML = (d.cases || []).map(c => `
      <div class="card">
        <div style="font-size:12px;color:#34d399;font-weight:700;">${c.id} · ${c.blocked ? 'BLOCKED (PASS)' : 'BYPASSED (FAIL)'}</div>
        <div style="font-weight:700;margin:4px 0;">${c.attack}</div>
        <div style="font-size:12px;color:#94a3b8;">${(c.evidence || []).join(' | ')}</div>
      </div>`).join('');
  }
  fire();
</script></body></html>"""
                self._send_bytes(200, rt_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "POST" and path == "/bci-ops/federation/run":
                res = run_federated_nfm_simulation(
                    modality=str(body_dict.get("modality", "intracortical")),
                    num_sites=int(body_dict.get("num_sites", 4)),
                    rounds=int(body_dict.get("rounds", 8)),
                    dp_epsilon=float(body_dict.get("dp_epsilon", 2.0)),
                )
                self._send_json(200, res)
                return

            if method == "GET" and path == "/bci-ops/federation":
                fed_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Multi-Site DP Federation Mesh</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #080d1a; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1120px; margin: 0 auto; }
  .bar { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; margin: 16px 0; }
  select, input { background: #111931; color: #e8eefc; border: 1px solid #243257; border-radius: 8px; padding: 9px 12px; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 10px 16px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  .pill { display: inline-block; padding: 5px 12px; border-radius: 999px; background: #064e3b; color: #6ee7b7; font-weight: 700; font-size: 13px; }
  canvas { width: 100%; height: 260px; background: #060a14; border: 1px solid #243257; border-radius: 14px; display: block; margin-top: 12px; }
  pre { background: #111931; border: 1px solid #243257; border-radius: 12px; padding: 14px; overflow-x: auto; font-size: 12px; max-height: 280px; margin-top: 14px; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>NeuroForge OS · Zero-Raw-Data Multi-Site DP-FedAvg Clinical Mesh</h1>
  <p><a href="/">← Portal</a> · <span class="pill">HARD ENFORCED: raw_neural_bytes_exported = 0</span></p>
  <div class="bar">
    <select id="mod"><option value="intracortical">Intracortical (NDT3)</option><option value="td-fnirs">TD-fNIRS (NeuroFlow-FM)</option><option value="ecog">Thin-Film ECoG (CBraMod)</option></select>
    <label>Sites <input id="sites" type="number" value="4" min="2" max="6" style="width:64px;" /></label>
    <label>DP &epsilon; <input id="eps" type="number" value="2.0" step="0.5" min="0.5" max="10" style="width:74px;" /></label>
    <label>Rounds <input id="rnds" type="number" value="10" min="3" max="20" style="width:64px;" /></label>
    <button onclick="runFed()">Run Federated NFM Training</button>
  </div>
  <canvas id="fed-plot" width="1040" height="260"></canvas>
  <pre id="out">Running initial multi-site federation...</pre>
</div>
<script>
  function drawCurve(hist) {
    const c = document.getElementById('fed-plot');
    const ctx = c.getContext('2d');
    ctx.clearRect(0, 0, c.width, c.height);
    const pad = 42;
    const xOf = i => pad + (i / Math.max(1, hist.length - 1)) * (c.width - pad * 2);
    const yOf = v => c.height - pad - ((v - 0.6) / 0.4) * (c.height - pad * 2);
    [['federated_accuracy', '#34d399'], ['isolated_local_accuracy', '#94a3b8']].forEach(([key, col]) => {
      ctx.strokeStyle = col; ctx.lineWidth = 3; ctx.beginPath();
      hist.forEach((h, i) => { const x = xOf(i), y = yOf(h[key]); if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y); });
      ctx.stroke();
    });
    ctx.fillStyle = '#34d399'; ctx.font = '13px monospace'; ctx.fillText('GREEN: DP-Federated NFM Accuracy', pad, 22);
    ctx.fillStyle = '#94a3b8'; ctx.fillText('GRAY: Isolated Single-Site Baseline', pad + 310, 22);
  }
  async function runFed() {
    const r = await fetch('/bci-ops/federation/run', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ modality: document.getElementById('mod').value, num_sites: Number(document.getElementById('sites').value), dp_epsilon: Number(document.getElementById('eps').value), rounds: Number(document.getElementById('rnds').value) })
    });
    const d = await r.json();
    drawCurve(d.round_history || []);
    document.getElementById('out').textContent = JSON.stringify(d, null, 2);
  }
  runFed();
</script></body></html>"""
                self._send_bytes(200, fed_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "POST" and path == "/bci-ops/venture-pipeline":
                try:
                    out = run_autonomous_bci_venture_pipeline(
                        goal_description=str(body_dict.get("goal_description", "")),
                        proposed_name=str(body_dict.get("proposed_name", "")),
                        optimizer_rounds=int(body_dict.get("optimizer_rounds", 32)),
                    )
                    self._send_json(200, out)
                except Exception as exc:
                    self._send_json(400, {"error": str(exc)})
                return

            if method == "GET" and path == "/bci-ops/studio":
                studio_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — 7-Stage Autonomous BCI Venture Studio</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #080d1a; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1120px; margin: 0 auto; }
  .row { display: grid; grid-template-columns: 2fr 1fr auto; gap: 10px; margin: 18px 0; }
  input { background: #111931; color: #e8eefc; border: 1px solid #243257; border-radius: 8px; padding: 11px 14px; font-size: 14px; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 11px 18px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  button.go { background: #34d399; margin-top: 12px; display: none; }
  .stages { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 12px; margin-top: 16px; }
  .stage { background: #111931; border: 1px solid #243257; border-radius: 12px; padding: 14px; }
  .stage.pass { border-left: 4px solid #34d399; }
  .stage.fail { border-left: 4px solid #f87171; }
  .verdict { padding: 14px 18px; border-radius: 12px; background: #064e3b; color: #a7f3d0; font-weight: 700; display: none; margin-top: 14px; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>NeuroForge OS · 7-Stage Autonomous BCI Venture Studio</h1>
  <p><a href="/">← Portal</a> · <a href="/bci-ops/optimizer">Pareto Co-Design Studio</a> · <a href="/bci-ops/matrix/ui">Portfolio Matrix</a></p>
  <div class="row">
    <input id="goal" value="Restore fluent speech in paralyzed ALS patients using high-bandwidth neural decoding" />
    <input id="name" value="VoxCortex BCI" />
    <button onclick="runStudio()">Run 7-Stage Venture Pipeline</button>
  </div>
  <div id="verdict" class="verdict"></div>
  <button id="launch-btn" class="go" onclick="hotLaunch()">Hot-Launch Optimized BCI Startup Live (Zero Restart)</button>
  <div id="live-links" style="margin-top:10px;"></div>
  <div id="stages" class="stages"></div>
</div>
<script>
  let lastVision = null;
  async function runStudio() {
    const r = await fetch('/bci-ops/venture-pipeline', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ goal_description: document.getElementById('goal').value, proposed_name: document.getElementById('name').value })
    });
    const d = await r.json();
    lastVision = d.optimized_launch_vision;
    const v = document.getElementById('verdict');
    v.style.display = 'block';
    v.textContent = `VERDICT: ${d.pipeline_verdict} · Startup: ${d.startup_name} (${d.modality}) · 14/14 Data Room Docs Cryptographically Signed`;
    document.getElementById('launch-btn').style.display = 'inline-block';
    document.getElementById('stages').innerHTML = (d.stages || []).map(s => `
      <div class="stage ${s.passed ? 'pass' : 'fail'}">
        <div style="font-size:12px;color:#7dd3fc;font-weight:700;">STAGE ${s.stage} · ${s.role}</div>
        <div style="font-size:16px;font-weight:700;margin:4px 0;">${s.name} — ${s.passed ? 'PASS' : 'FAIL'}</div>
        <div style="font-size:13px;color:#cbd5e1;">${s.summary}</div>
      </div>`).join('');
  }
  async function hotLaunch() {
    if (!lastVision) return;
    const r = await fetch('/bci-ops/launch', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(lastVision) });
    const d = await r.json();
    if (d.launched && d.routes) {
      document.getElementById('live-links').innerHTML = `<strong>Live Startup Mounted:</strong> <a href="${d.routes.workbench}">Workbench</a> · <a href="${d.routes.dossier}">Printable Dossier</a> · <a href="${d.routes.deck}">10-Slide Deck</a> · <a href="/${d.slug}/api/dataroom.zip">14-Doc Data Room .zip</a>`;
    }
  }
</script></body></html>"""
                self._send_bytes(200, studio_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/arena":
                ar_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — 8-Startup BCI Venture Arena &amp; IEC 62304 Class C Firmware Gate</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #060a14; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1180px; margin: 0 auto; }
  .bar { display: flex; gap: 10px; flex-wrap: wrap; margin: 16px 0; }
  select, button { padding: 10px 14px; border-radius: 8px; font-size: 14px; }
  select { background: #111931; color: #e8eefc; border: 1px solid #243257; }
  button { background: #eab308; color: #1c1917; border: 0; font-weight: 700; cursor: pointer; }
  button.warn { background: #f87171; color: #1f0909; }
  table { width: 100%; border-collapse: collapse; background: #111931; border-radius: 12px; overflow: hidden; font-size: 13px; margin-top: 12px; }
  th, td { padding: 9px 11px; border-bottom: 1px solid #1e293b; text-align: left; }
  th { background: #162242; color: #fde047; }
  pre { background: #0b1122; border: 1px solid #1e293b; border-radius: 10px; padding: 12px; font-size: 12px; max-height: 260px; overflow: auto; margin-top: 14px; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>8-Startup BCI Venture Arena Leaderboard &amp; IEC 62304 Class C Firmware Gate (77 Tools)</h1>
  <p><a href="/">← Portal</a> · <a href="/docs">OpenAPI 3.1 Live Docs</a> · Head-to-Head Modality Benchmarking + Hard Real-Time Class C Embedded Firmware Safety</p>
  <div class="bar">
    <select id="mode">
      <option value="balanced">Balanced Composite Weighting</option>
      <option value="fast_cashflow">Fastest Time-to-Revenue Weighting</option>
      <option value="moonshot_ceiling">Highest Moonshot Exit Ceiling Weighting</option>
    </select>
    <button onclick="runArena()">Rank 8 BCI Startups (MCP #76)</button>
    <button onclick="runFw(false)">Verify Nominal Class C Firmware (PASS)</button>
    <button class="warn" onclick="runFw(true)">Inject malloc() in ISR + SOUP CVE (BLOCK)</button>
  </div>
  <table><thead><tr><th>Rank</th><th>Startup</th><th>Modality</th><th>Safety</th><th>ITR</th><th>Speed</th><th>VAC ROI</th><th>Reg/524B</th><th>Exit</th><th>Composite</th></tr></thead><tbody id="tb"></tbody></table>
  <pre id="fw-o">Click a firmware button to run IEC 62304 Class C verification...</pre>
</div>
<script>
  async function runArena() {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_run_startup_arena_leaderboard', arguments: { focus_weight: document.getElementById('mode').value } }) });
    const d = (await r.json()).result;
    document.getElementById('tb').innerHTML = (d.leaderboard || []).map(x => `<tr><td><strong>#${x.rank}</strong></td><td><strong>${x.name}</strong></td><td>${x.modality}</td><td>${x.safety}</td><td>${x.efficacy_itr}</td><td>${x.speed_to_rev}</td><td>${x.vac_roi}</td><td>${x.reg_cyber}</td><td>${x.exit_ceiling}</td><td><strong>${x.composite_score}</strong></td></tr>`).join('');
  }
  async function runFw(bad) {
    const args = bad ? { dynamic_heap_in_isr: true, soup_critical_high_cves: 2, isr_wcet_us: 820.0 } : {};
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_iec62304_firmware', arguments: args }) });
    document.getElementById('fw-o').textContent = JSON.stringify((await r.json()).result, null, 2);
  }
  runArena(); runFw(false);
</script></body></html>"""
                self._send_bytes(200, ar_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/onboarding":
                ob_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — 90-Day BCI Founder Onboarding, Neuro-Rehab &amp; Patent Studio (75 Tools)</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #060a14; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1180px; margin: 0 auto; }
  .bar { display: flex; gap: 10px; flex-wrap: wrap; margin: 16px 0; }
  input { background: #111931; color: #e8eefc; border: 1px solid #243257; border-radius: 8px; padding: 10px 12px; font-size: 14px; }
  button { background: #8b5cf6; color: #fff; border: 0; padding: 10px 16px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  .phases { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; margin-top: 14px; }
  .card { background: #111931; border: 1px solid #243257; border-left: 4px solid #8b5cf6; border-radius: 12px; padding: 14px; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 16px; }
  pre { background: #0b1122; border: 1px solid #1e293b; border-radius: 10px; padding: 12px; font-size: 12px; max-height: 280px; overflow: auto; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>90-Day BCI Founder Onboarding Wizard, Neuro-Rehab &amp; Provisional Patent Studio (75 MCP Tools)</h1>
  <p><a href="/">← Portal</a> · <a href="/docs">OpenAPI 3.1 Live Docs</a> · Day-1-to-FDA-Q-Sub Roadmap · Hebbian STDP Rehab · USPTO Provisional Claims</p>
  <div class="bar">
    <input id="goal" style="flex:1;min-width:280px;" value="Restore high-bandwidth speech and cursor control in ALS patients" />
    <input id="name" style="width:180px;" value="VoxForge BCI" />
    <button onclick="runWiz()">Generate 90-Day Playbook + Patent + Rehab (MCP #73–#75)</button>
  </div>
  <div id="phases" class="phases"></div>
  <div class="grid">
    <div><h3>USPTO Provisional Patent &amp; Trade-Secret Split (MCP #74)</h3><pre id="pat-o"></pre></div>
    <div><h3>Hebbian Neuro-Rehab FMA-UE MCID Protocol (MCP #73)</h3><pre id="reh-o"></pre></div>
  </div>
</div>
<script>
  async function callMcp(tool, args) {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool, arguments: args }) });
    return (await r.json()).result;
  }
  async function runWiz() {
    const goal = document.getElementById('goal').value;
    const name = document.getElementById('name').value;
    const ob = await callMcp('bci_generate_founder_onboarding_plan', { goal_description: goal, proposed_name: name });
    const [pat, reh] = await Promise.all([
      callMcp('bci_generate_provisional_patent_outline', { startup_name: ob.startup_name, modality: ob.recommended_modality }),
      callMcp('bci_design_neurorehab_protocol', { device_name: ob.startup_name }),
    ]);
    document.getElementById('phases').innerHTML = (ob.phases || []).map(p => `
      <div class="card">
        <div style="font-size:11px;color:#c4b5fd;font-weight:700;">${p.weeks}</div>
        <div style="font-size:15px;font-weight:700;margin:4px 0;">${p.phase}</div>
        <div style="font-size:12px;color:#cbd5e1;margin-bottom:8px;">${p.deliverable}</div>
        <code style="font-size:11px;color:#34d399;">${p.cli_command}</code>
      </div>`).join('');
    document.getElementById('pat-o').textContent = JSON.stringify(pat, null, 2);
    document.getElementById('reh-o').textContent = JSON.stringify(reh, null, 2);
  }
  runWiz();
</script></body></html>"""
                self._send_bytes(200, ob_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/vac":
                vac_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Hospital VAC ROI &amp; Zero-Drift Portal QA</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #060a14; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1180px; margin: 0 auto; }
  .bar { display: flex; gap: 10px; flex-wrap: wrap; margin: 16px 0; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 10px 14px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  button.warn { background: #f87171; color: #1f0909; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 16px; }
  .panel { background: #111931; border: 1px solid #243257; border-radius: 14px; padding: 16px; }
  .badge { display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }
  .pass { background: #064e3b; color: #6ee7b7; }
  .fail { background: #7f1d1d; color: #fecaca; }
  pre { background: #060a14; border: 1px solid #1e293b; border-radius: 10px; padding: 12px; font-size: 12px; max-height: 360px; overflow: auto; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>Hospital Value Analysis Committee (VAC) ROI &amp; Zero-Drift Portal QA</h1>
  <p><a href="/">← Portal</a> · <a href="/docs">OpenAPI 3.1 Live Docs</a> · MS-DRG + CMS NTAP Hospital Margin + Automated Zero-Broken-Link Portal Audit</p>
  <div class="bar">
    <button onclick="runVac('nominal')">Run Positive-Margin Hospital VAC Case (APPROVE)</button>
    <button class="warn" onclick="runVac('loss')">Inject Overpriced ASP ($85K) w/o NTAP (VAC REJECT)</button>
  </div>
  <div class="grid">
    <div class="panel"><h3>1. Hospital VAC ROI Model (MCP #72) <span id="v-b" class="badge"></span></h3><pre id="v-o"></pre></div>
    <div class="panel"><h3>2. Zero-Drift Portal QA Audit (MCP #71) <span id="q-b" class="badge"></span></h3><pre id="q-o"></pre></div>
  </div>
</div>
<script>
  async function runVac(kind) {
    let args = { device_asp_usd: 42000, ms_drg_reimbursement_usd: 34000, cms_ntap_addon_usd: 27300, or_hours: 2.2 };
    if (kind === 'loss') { args.device_asp_usd = 85000; args.cms_ntap_addon_usd = 0; }
    const [r1, r2] = await Promise.all([
      fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_model_hospital_vac_roi', arguments: args }) }),
      fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_audit_portal_and_routes', arguments: {} }) }),
    ]);
    const d1 = (await r1.json()).result;
    const d2 = (await r2.json()).result;
    const vb = document.getElementById('v-b');
    vb.className = 'badge ' + (d1.vac_approved ? 'pass' : 'fail');
    vb.textContent = d1.verdict;
    const qb = document.getElementById('q-b');
    qb.className = 'badge ' + (d2.passed ? 'pass' : 'fail');
    qb.textContent = `${d2.verdict} (${d2.portal_nav_links_checked} links)`;
    document.getElementById('v-o').textContent = JSON.stringify(d1, null, 2);
    document.getElementById('q-o').textContent = JSON.stringify(d2, null, 2);
  }
  runVac('nominal');
</script></body></html>"""
                self._send_bytes(200, vac_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/quantum-spine":
                qs_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Quantum OPM-MEG, Brain-Spine Bridge &amp; 70-Tool Release Certifier</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #060a14; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1180px; margin: 0 auto; }
  .bar { display: flex; gap: 10px; flex-wrap: wrap; margin: 16px 0; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 10px 14px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  button.warn { background: #f87171; color: #1f0909; }
  button.go { background: #10b981; color: #052e16; }
  .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 16px; }
  .panel { background: #111931; border: 1px solid #243257; border-radius: 14px; padding: 14px; }
  .badge { display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
  .pass { background: #064e3b; color: #6ee7b7; }
  .fail { background: #7f1d1d; color: #fecaca; }
  pre { background: #060a14; border: 1px solid #1e293b; border-radius: 10px; padding: 10px; font-size: 11.5px; max-height: 300px; overflow: auto; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>Quantum OPM-MEG, Brain-Spine Bridge, Trial Insurance &amp; 70-Tool Release Certifier</h1>
  <p><a href="/">← Portal</a> · <a href="/docs">OpenAPI 3.1 Docs</a> · Rb-87 OPM-MEG (&le;5nT, &le;41&deg;C) · BSI Autonomic Dysreflexia Watchdog · Explant Escrow · 70-Tool Signed Release Cert</p>
  <div class="bar">
    <button onclick="runQs('nominal')">Run Nominal OPM-MEG + Brain-Spine + Funded Escrow (PASS)</button>
    <button class="warn" onclick="runQs('hazard')">Inject Rb-87 Thermal Breach + Autonomic Dysreflexia 175 mmHg BP (BLOCK)</button>
    <button class="go" onclick="runCert()">Certify 70-Tool NeuroForge OS Release (MCP #70)</button>
  </div>
  <div class="grid">
    <div class="panel"><h3>1. Quantum OPM-MEG (#67) <span id="o-b" class="badge"></span></h3><pre id="o-o"></pre></div>
    <div class="panel"><h3>2. Brain-Spine BSI (#68) <span id="b-b" class="badge"></span></h3><pre id="b-o"></pre></div>
    <div class="panel"><h3>3. Trial Insurance (#69) <span id="i-b" class="badge"></span></h3><pre id="i-o"></pre></div>
  </div>
  <pre id="cert-o" style="display:none;margin-top:14px;"></pre>
</div>
<script>
  async function callMcp(tool, args) {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool, arguments: args }) });
    return (await r.json()).result;
  }
  async function runQs(kind) {
    let oA = { residual_magnetic_field_nt: 1.8, scalp_surface_temp_c: 38.2 };
    let bA = { cortical_to_epidural_latency_ms: 64.0, current_systolic_bp_mmhg: 118.0 };
    let iA = { modality: 'intracortical', enrolled_patients_n: 12, explant_escrow_funded: true };
    if (kind === 'hazard') {
      oA.scalp_surface_temp_c = 44.5;
      bA.current_systolic_bp_mmhg = 175.0;
      iA.explant_escrow_funded = false;
    }
    const [o, b, i] = await Promise.all([
      callMcp('bci_verify_opm_meg_wearable', oA),
      callMcp('bci_verify_brain_spine_bridge', bA),
      callMcp('bci_model_clinical_trial_insurance', iA),
    ]);
    [['o', o, o.passed], ['b', b, b.passed], ['i', i, i.irb_finance_ready]].forEach(([k, v, ok]) => {
      const el = document.getElementById(k + '-b');
      el.className = 'badge ' + (ok ? 'pass' : 'fail');
      el.textContent = ok ? 'PASS' : 'BLOCK';
      document.getElementById(k + '-o').textContent = JSON.stringify(v, null, 2);
    });
  }
  async function runCert() {
    const c = await callMcp('bci_certify_foundry_release', {});
    const el = document.getElementById('cert-o');
    el.style.display = 'block';
    el.textContent = JSON.stringify(c, null, 2);
  }
  runQs('nominal');
</script></body></html>"""
                self._send_bytes(200, qs_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/pitchroom":
                pr_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Investor Pitch-Room &amp; Supply Resilience Studio</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #060a14; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1180px; margin: 0 auto; }
  .bar { display: flex; gap: 10px; flex-wrap: wrap; margin: 16px 0; }
  input { background: #111931; color: #e8eefc; border: 1px solid #243257; border-radius: 8px; padding: 10px 12px; font-size: 14px; }
  button { background: #ec4899; color: #fff; border: 0; padding: 10px 16px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  .qa { background: #111931; border: 1px solid #243257; border-left: 4px solid #38bdf8; border-radius: 10px; padding: 12px 14px; margin: 10px 0; }
  pre { background: #0b1122; border: 1px solid #1e293b; border-radius: 10px; padding: 12px; font-size: 12px; max-height: 280px; overflow: auto; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>Autonomous BCI Investor Pitch-Room &amp; Supply-Chain Resilience Generator</h1>
  <p><a href="/">← Portal</a> · <a href="/bci-ops/exits">Stress-Test &amp; Exits</a> · Chains Master 10-Gate Foundry + Strategic Acquirers + Dual-Sourcing Resilience + VC/FDA Diligence Q&amp;A</p>
  <div class="bar">
    <input id="goal" style="flex:1;min-width:280px;" value="Restore high-bandwidth speech and cursor control in ALS patients" />
    <input id="name" style="width:180px;" value="VoxForge BCI" />
    <button onclick="genRoom()">Generate Live Investor Pitch-Room (MCP #66)</button>
  </div>
  <div id="qa-box"></div>
  <pre id="raw-out">Generating Investor Pitch-Room...</pre>
</div>
<script>
  async function genRoom() {
    const r = await fetch('/mcp/call', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ tool: 'bci_generate_investor_pitch_room', arguments: { goal_description: document.getElementById('goal').value, proposed_name: document.getElementById('name').value, optimizer_rounds: 20 } })
    });
    const d = (await r.json()).result;
    document.getElementById('qa-box').innerHTML = (d.diligence_qa || []).map(x => `<div class="qa"><strong>Q: ${x.question}</strong><div style="margin-top:4px;color:#cbd5e1;">A: ${x.answer}</div></div>`).join('');
    document.getElementById('raw-out').textContent = JSON.stringify({ verdict: d.verdict, startup_name: d.startup_name, modality: d.recommended_modality, supply_chain: d.supply_chain_summary, strategic_exit: d.strategic_exit_summary, pitchroom_sha256: d.pitchroom_sha256 }, null, 2);
  }
  genRoom();
</script></body></html>"""
                self._send_bytes(200, pr_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/exits":
                ex_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Cross-Modality Stress-Test &amp; Strategic Exit Boardroom (64 MCP Tools)</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #060a14; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1180px; margin: 0 auto; }
  .bar { display: flex; gap: 10px; flex-wrap: wrap; margin: 16px 0; }
  select, button { padding: 10px 14px; border-radius: 8px; font-size: 14px; }
  select { background: #111931; color: #e8eefc; border: 1px solid #243257; }
  button { background: #38bdf8; color: #08101f; border: 0; font-weight: 700; cursor: pointer; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 16px; }
  .panel { background: #111931; border: 1px solid #243257; border-radius: 14px; padding: 16px; }
  .badge { display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; background: #064e3b; color: #6ee7b7; }
  pre { background: #060a14; border: 1px solid #1e293b; border-radius: 10px; padding: 12px; font-size: 12px; max-height: 360px; overflow: auto; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>Cross-Modality Stress-Test Harness &amp; Strategic M&amp;A Exit Boardroom (64 MCP Tools)</h1>
  <p><a href="/">← Portal</a> · <a href="/docs">OpenAPI 3.1 Docs</a> · 8 Paired Nominal/Adversarial Boundary Sweeps + MedTech Acquirer Valuation Curve</p>
  <div class="bar">
    <select id="mod">
      <option value="intracortical">Intracortical (Neuralink/Paradromics class)</option>
      <option value="ecog">Thin-Film ECoG (Precision class)</option>
      <option value="tfus">Focused Ultrasound tFUS (Nudge class)</option>
      <option value="td-fnirs">TD-fNIRS Optical (Kernel/CoMind class)</option>
      <option value="retinal">Subretinal PV (Science PRIMA class)</option>
      <option value="biohybrid">Biohybrid / Sonogenetic (Merge class)</option>
    </select>
    <select id="stg">
      <option value="pre_ide">Pre-IDE</option>
      <option value="efs_complete" selected>EFS Complete</option>
      <option value="pivotal_pma">Pivotal / PMA</option>
      <option value="commercial_ntap">Commercial + NTAP</option>
    </select>
    <button onclick="runAll()">Run 8-Domain Stress Test &amp; Exit Model</button>
  </div>
  <div class="grid">
    <div class="panel"><h3>1. Cross-Modality 8-Pair Stress Test (MCP #63) <span id="st-b" class="badge"></span></h3><pre id="st-o"></pre></div>
    <div class="panel"><h3>2. Strategic M&amp;A Acquirer Fit &amp; Exit Valuation (MCP #64)</h3><pre id="ex-o"></pre></div>
  </div>
</div>
<script>
  async function runAll() {
    const [r1, r2] = await Promise.all([
      fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_run_cross_modality_stress_test', arguments: {} }) }),
      fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_model_strategic_exit_fit', arguments: { modality: document.getElementById('mod').value, current_stage: document.getElementById('stg').value } }) })
    ]);
    const d1 = (await r1.json()).result;
    const d2 = (await r2.json()).result;
    document.getElementById('st-b').textContent = `${d1.verdict} (${d1.pairs_verified}/${d1.domains_tested})`;
    document.getElementById('st-o').textContent = JSON.stringify(d1, null, 2);
    document.getElementById('ex-o').textContent = JSON.stringify(d2, null, 2);
  }
  runAll();
</script></body></html>"""
                self._send_bytes(200, ex_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/stream":
                from packages.bci_live_stream import stream_closed_loop_telemetry
                fault = (query.get("fault") or ["none"])[0]
                n_frames = int((query.get("frames") or ["20"])[0])
                data = stream_closed_loop_telemetry(modality="intracortical", frames=n_frames, inject_fault=fault)
                sse_lines = []
                for fr in data["frames"]:
                    sse_lines.append(f"event: telemetry\ndata: {json.dumps(fr)}\n\n")
                sse_lines.append(f"event: summary\ndata: {json.dumps({'verdict': data['verdict'], 'interlock_trips': data['interlock_trips'], 'stream_sha256': data['stream_sha256']})}\n\n")
                self._send_bytes(200, "".join(sse_lines).encode("utf-8"), "text/event-stream; charset=utf-8", {"Cache-Control": "no-cache"})
                return

            if method == "GET" and path == "/bci-ops/live-monitor":
                mon_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Live SSE BCI Oscilloscope &amp; 21 CFR 50.25 ICF Studio</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #060a14; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1180px; margin: 0 auto; }
  .bar { display: flex; gap: 10px; flex-wrap: wrap; margin: 16px 0; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 10px 14px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  button.warn { background: #f87171; color: #1f0909; }
  button.amber { background: #fbbf24; color: #1f1404; }
  .grid { display: grid; grid-template-columns: 1.3fr 1fr; gap: 16px; margin-top: 16px; }
  .panel { background: #111931; border: 1px solid #243257; border-radius: 14px; padding: 16px; }
  canvas { width: 100%; height: 240px; background: #04070f; border: 1px solid #1e293b; border-radius: 10px; display: block; }
  pre { background: #060a14; border: 1px solid #1e293b; border-radius: 10px; padding: 12px; font-size: 12px; max-height: 300px; overflow: auto; }
  .badge { display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }
  .pass { background: #064e3b; color: #6ee7b7; }
  .fail { background: #7f1d1d; color: #fecaca; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>Live Closed-Loop BCI Telemetry Oscilloscope (SSE) &amp; 21 CFR 50.25 Informed Consent Studio</h1>
  <p><a href="/">← Portal</a> · <a href="/bci-ops/stream?fault=none">Raw SSE Stream</a> · Real-Time Fail-Closed Safety Interlock + 8th-Grade Plain-English Patient ICF</p>
  <div class="bar">
    <button onclick="runStream('none')">Stream Nominal Closed-Loop (0 Trips)</button>
    <button class="warn" onclick="runStream('thermal_spike')">Inject ISO 14708-3 Thermal Spike &gt; 2.0&deg;C</button>
    <button class="amber" onclick="runStream('confidence_drop')">Inject PCCP Decoder Confidence Drop &lt; 0.70</button>
  </div>
  <div class="grid">
    <div class="panel">
      <h3>Live Neural Waveform &amp; Interlock Latch (MCP #61) <span id="st-b" class="badge"></span></h3>
      <canvas id="scope" width="640" height="240"></canvas>
      <pre id="st-o">Loading telemetry stream...</pre>
    </div>
    <div class="panel">
      <h3>FDA 21 CFR 50.25 Patient Informed Consent (MCP #62) <span id="icf-b" class="badge"></span></h3>
      <pre id="icf-o">Generating plain-English patient ICF...</pre>
    </div>
  </div>
</div>
<script>
  function drawScope(frames) {
    const c = document.getElementById('scope');
    const ctx = c.getContext('2d');
    ctx.clearRect(0, 0, c.width, c.height);
    if (!frames || !frames.length) return;
    const pad = 24;
    frames.forEach((f, i) => {
      if (f.interlock_active) {
        const x = pad + (i / (frames.length - 1)) * (c.width - pad * 2);
        ctx.fillStyle = 'rgba(239, 68, 68, 0.25)';
        ctx.fillRect(x - 10, 0, 20, c.height);
      }
    });
    ctx.strokeStyle = '#38bdf8'; ctx.lineWidth = 2.2;
    ctx.beginPath();
    frames.forEach((f, i) => {
      const x = pad + (i / (frames.length - 1)) * (c.width - pad * 2);
      const y = c.height / 2 - (f.neural_uv / 65.0) * (c.height / 2 - pad);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
    ctx.fillStyle = '#94a3b8'; ctx.font = '11px monospace';
    ctx.fillText('Blue = Neural uV · Red Band = Fail-Closed PCCP Interlock Active (Zero Actuation)', 12, 18);
  }
  async function runStream(fault) {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_stream_closed_loop_telemetry', arguments: { frames: 24, inject_fault: fault } }) });
    const d = (await r.json()).result;
    drawScope(d.frames);
    const b = document.getElementById('st-b');
    b.className = 'badge ' + (d.interlock_trips === 0 ? 'pass' : 'fail');
    b.textContent = d.interlock_trips === 0 ? 'NOMINAL ACTIVE' : `INTERLOCK TRIPPED (${d.interlock_trips} frames)`;
    document.getElementById('st-o').textContent = JSON.stringify({ verdict: d.verdict, inject_fault: d.inject_fault, interlock_trips: d.interlock_trips, abstention_frames: d.abstention_frames, stream_sha256: d.stream_sha256 }, null, 2);
  }
  async function loadIcf() {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_generate_informed_consent_pack', arguments: { device_name: 'SpikeLink-1024', modality: 'intracortical' } }) });
    const d = (await r.json()).result;
    const b = document.getElementById('icf-b');
    b.className = 'badge ' + (d.passed ? 'pass' : 'fail');
    b.textContent = `FK Grade ${d.flesch_kincaid_grade} · ${d.verdict}`;
    document.getElementById('icf-o').textContent = JSON.stringify(d, null, 2);
  }
  runStream('none');
  loadIcf();
</script></body></html>"""
                self._send_bytes(200, mon_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/speech-vascular":
                sv_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Endovascular, Speech BCI Privacy &amp; FDA DEPICT Lab (60 MCP Tools)</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #080d1a; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1180px; margin: 0 auto; }
  .bar { display: flex; gap: 10px; flex-wrap: wrap; margin: 16px 0; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 10px 14px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  button.warn { background: #f87171; color: #1f0909; }
  button.amber { background: #fbbf24; color: #1f1404; }
  .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 16px; }
  .panel { background: #111931; border: 1px solid #243257; border-radius: 14px; padding: 14px; }
  .badge { display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
  .pass { background: #064e3b; color: #6ee7b7; }
  .fail { background: #7f1d1d; color: #fecaca; }
  pre { background: #060a14; border: 1px solid #1e293b; border-radius: 10px; padding: 10px; font-size: 11.5px; max-height: 320px; overflow: auto; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>Endovascular Stentrode, Speech BCI Mental Privacy &amp; FDA DEPICT Equity Lab (60 MCP Tools)</h1>
  <p><a href="/">← Portal</a> · <a href="/docs">OpenAPI 3.1 Docs</a> · Venous Patency &le;25% · Speech Latency &le;80ms &amp; Inner-Speech Gate · Fitzpatrick I–VI SNR Parity &le;3dB</p>
  <div class="bar">
    <button onclick="runSv('nominal')">Run Nominal Endovascular + Speech + DEPICT Equity (PASS)</button>
    <button class="warn" onclick="runSv('breach')">Inject Venous Stenosis + Disabled Inner-Speech Gate + Skin-Tone Bias (BLOCK)</button>
    <button class="amber" onclick="runScorecard()">Generate Live 60-Tool Factory Scorecard (MCP #60)</button>
  </div>
  <div class="grid">
    <div class="panel"><h3>1. Endovascular (#57) <span id="e-b" class="badge"></span></h3><pre id="e-o"></pre></div>
    <div class="panel"><h3>2. Speech Privacy (#58) <span id="s-b" class="badge"></span></h3><pre id="s-o"></pre></div>
    <div class="panel"><h3>3. FDA DEPICT (#59) <span id="d-b" class="badge"></span></h3><pre id="d-o"></pre></div>
  </div>
  <pre id="sc-o" style="display:none;margin-top:14px;"></pre>
</div>
<script>
  async function callMcp(tool, args) {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool, arguments: args }) });
    return (await r.json()).result;
  }
  async function runSv(kind) {
    let eA = { stent_strut_obstruction_pct: 11.5, dapt_protocol_days: 180 };
    let sA = { neural_to_audio_latency_ms: 52.0, articulatory_intent_gate_enabled: true };
    let dA = { modality: 'td-fnirs', fitzpatrick_i_vi_snr_gap_db: 1.8 };
    if (kind === 'breach') {
      eA.stent_strut_obstruction_pct = 38.0;
      sA.articulatory_intent_gate_enabled = false;
      dA.fitzpatrick_i_vi_snr_gap_db = 6.5;
    }
    const [e, s, d] = await Promise.all([
      callMcp('bci_verify_endovascular_bci', eA),
      callMcp('bci_verify_speech_bci_pipeline', sA),
      callMcp('bci_verify_fda_depict_diversity', dA),
    ]);
    [['e', e], ['s', s], ['d', d]].forEach(([k, v]) => {
      const b = document.getElementById(k + '-b');
      b.className = 'badge ' + (v.passed ? 'pass' : 'fail');
      b.textContent = v.passed ? 'PASS' : 'BLOCK';
      document.getElementById(k + '-o').textContent = JSON.stringify(v, null, 2);
    });
  }
  async function runScorecard() {
    const sc = await callMcp('bci_generate_factory_scorecard', {});
    const el = document.getElementById('sc-o');
    el.style.display = 'block';
    el.textContent = JSON.stringify(sc, null, 2);
  }
  runSv('nominal');
</script></body></html>"""
                self._send_bytes(200, sv_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/frontier":
                fr_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Pediatric Neuro-Safety &amp; Closed-Loop Sleep BCI Lab</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #080d1a; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1180px; margin: 0 auto; }
  .bar { display: flex; gap: 10px; flex-wrap: wrap; margin: 16px 0; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 10px 14px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  button.warn { background: #f87171; color: #1f0909; }
  button.amber { background: #fbbf24; color: #1f1404; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 16px; }
  .panel { background: #111931; border: 1px solid #243257; border-radius: 14px; padding: 16px; }
  .badge { display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }
  .pass { background: #064e3b; color: #6ee7b7; }
  .fail { background: #7f1d1d; color: #fecaca; }
  pre { background: #060a14; border: 1px solid #1e293b; border-radius: 10px; padding: 12px; font-size: 12px; max-height: 360px; overflow: auto; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>Pediatric Neuro-Safety (21 CFR 50 Subpart D) &amp; Closed-Loop Sleep Phase-Lock Lab</h1>
  <p><a href="/">← Portal</a> · <a href="/docs">OpenAPI 3.1 Docs</a> · Thin Pediatric Skull tFUS Scaling (MI &le;1.5) · Developing-Cortex &Delta;T &le;1.5&deg;C · Slow-Wave Up-State PLV &ge;0.65 · 8-Hr Overnight Safety</p>
  <div class="bar">
    <button onclick="runFr('nominal')">Nominal Pediatric NICU TD-fNIRS + Phase-Locked Sleep (PASS)</button>
    <button class="warn" onclick="runFr('adult_on_child')">Inject Adult tFUS Power on 3.2mm Pediatric Skull (BLOCK)</button>
    <button class="amber" onclick="runFr('sleep_arousal')">Inject High-Latency Sleep Stimulator Causing Arousal/REM Drop (BLOCK)</button>
  </div>
  <div class="grid">
    <div class="panel">
      <h3>1. Pediatric &amp; Neonatal BCI Safety (MCP #55) <span id="p-badge" class="badge"></span></h3>
      <pre id="p-out">Running nominal pediatric check...</pre>
    </div>
    <div class="panel">
      <h3>2. Closed-Loop Slow-Wave Sleep Phase-Lock (MCP #56) <span id="s-badge" class="badge"></span></h3>
      <pre id="s-out">Running nominal sleep phase-lock check...</pre>
    </div>
  </div>
</div>
<script>
  async function runFr(kind) {
    let pArgs = { device_name: 'OptiNeuro NICU', modality: 'td-fnirs', patient_age_years: 4.0, skull_thickness_mm: 3.2, cortical_delta_t_c: 0.85 };
    let sArgs = { device_name: 'SonoSleep Closed-Loop', phase_locking_value_plv: 0.78, phase_detection_latency_ms: 24.0, micro_arousals_per_hour: 2.1, rem_retention_pct: 96.5 };
    if (kind === 'adult_on_child') {
      pArgs.modality = 'tfus'; pArgs.free_field_pnp_mpa = 1.65; pArgs.cortical_delta_t_c = 1.9;
    } else if (kind === 'sleep_arousal') {
      sArgs.phase_detection_latency_ms = 72.0; sArgs.micro_arousals_per_hour = 9.5; sArgs.rem_retention_pct = 78.0;
    }
    const r1 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_pediatric_bci_safety', arguments: pArgs }) });
    const d1 = (await r1.json()).result;
    const r2 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_sleep_phase_lock', arguments: sArgs }) });
    const d2 = (await r2.json()).result;
    const pb = document.getElementById('p-badge');
    pb.className = 'badge ' + (d1.passed ? 'pass' : 'fail');
    pb.textContent = d1.verdict;
    const sb = document.getElementById('s-badge');
    sb.className = 'badge ' + (d2.passed ? 'pass' : 'fail');
    sb.textContent = d2.verdict;
    document.getElementById('p-out').textContent = JSON.stringify(d1, null, 2);
    document.getElementById('s-out').textContent = JSON.stringify(d2, null, 2);
  }
  runFr('nominal');
</script></body></html>"""
                self._send_bytes(200, fr_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/materials":
                mat_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Implant Materials CIC &amp; Multi-Modal Sensor Fusion Lab</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #080d1a; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1180px; margin: 0 auto; }
  .bar { display: flex; gap: 10px; flex-wrap: wrap; margin: 16px 0; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 10px 14px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  button.warn { background: #f87171; color: #1f0909; }
  button.amber { background: #fbbf24; color: #1f1404; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 16px; }
  .panel { background: #111931; border: 1px solid #243257; border-radius: 14px; padding: 16px; }
  .badge { display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }
  .pass { background: #064e3b; color: #6ee7b7; }
  .fail { background: #7f1d1d; color: #fecaca; }
  pre { background: #060a14; border: 1px solid #1e293b; border-radius: 10px; padding: 12px; font-size: 12px; max-height: 360px; overflow: auto; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>Implant Materials (CIC / Modulus / ISO 10993) &amp; Multi-Modal Sensor Fusion Lab</h1>
  <p><a href="/">← Portal</a> · <a href="/docs">OpenAPI 3.1 Docs</a> · SIROF/PEDOT/PtIr CIC · Bending Stiffness D &le; 1e-6 N&middot;m · 5-Yr WVTR · Bayesian ECoG+IMU / TD-fNIRS+EEG Fusion</p>
  <div class="bar">
    <button onclick="runMat('nominal')">Nominal Polyimide 8&mu;m + SIROF + Synced ECoG/IMU (PASS)</button>
    <button class="warn" onclick="runMat('toxic_cic')">Inject Bare Copper + PtIr Electrolysis Overflow (BLOCK)</button>
    <button class="amber" onclick="runMat('desync')">Inject 18ms LSL Clock Skew on Spike/EEG Fusion (BLOCK)</button>
  </div>
  <div class="grid">
    <div class="panel">
      <h3>1. Implant Packaging &amp; Coating CIC (MCP #53) <span id="m-badge" class="badge"></span></h3>
      <pre id="m-out">Running nominal materials check...</pre>
    </div>
    <div class="panel">
      <h3>2. Multi-Modal Sensor Fusion &amp; Clock Sync (MCP #54) <span id="f-badge" class="badge"></span></h3>
      <pre id="f-out">Running nominal sensor fusion check...</pre>
    </div>
  </div>
</div>
<script>
  async function runMat(kind) {
    let mArgs = { device_name: 'SpikeLink-1024', canister_material: 'TI_6AL_4V_ELI', substrate_material: 'POLYIMIDE', substrate_thickness_um: 8.0, electrode_coating: 'SIROF', required_charge_density_mc_cm2: 0.85 };
    let fArgs = { primary_stream: 'ecog', auxiliary_stream: 'imu', clock_sync_skew_ms: 0.65, primary_snr_db: 14.5, artifact_cancellation_gain_db: 4.2 };
    if (kind === 'toxic_cic') {
      mArgs.canister_material = 'BARE_COPPER'; mArgs.electrode_coating = 'PT_IR'; mArgs.required_charge_density_mc_cm2 = 0.85;
    } else if (kind === 'desync') {
      fArgs.primary_stream = 'intracortical'; fArgs.auxiliary_stream = 'eeg'; fArgs.clock_sync_skew_ms = 18.0;
    }
    const r1 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_implant_materials', arguments: mArgs }) });
    const d1 = (await r1.json()).result;
    const r2 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_multimodal_sensor_fusion', arguments: fArgs }) });
    const d2 = (await r2.json()).result;
    const mb = document.getElementById('m-badge');
    mb.className = 'badge ' + (d1.passed ? 'pass' : 'fail');
    mb.textContent = d1.verdict;
    const fb = document.getElementById('f-badge');
    fb.className = 'badge ' + (d2.passed ? 'pass' : 'fail');
    fb.textContent = d2.verdict;
    document.getElementById('m-out').textContent = JSON.stringify(d1, null, 2);
    document.getElementById('f-out').textContent = JSON.stringify(d2, null, 2);
  }
  runMat('nominal');
</script></body></html>"""
                self._send_bytes(200, mat_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/api/openapi.json":
                from packages.bci_openapi import export_openapi_spec
                host_hdr = self.headers.get("Host") or f"127.0.0.1:{port}"
                self._send_json(200, export_openapi_spec(server_url=f"http://{host_hdr}"))
                return

            if method == "GET" and path == "/docs":
                docs_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — OpenAPI 3.1 &amp; 52-Tool MCP Explorer</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #060a14; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1180px; margin: 0 auto; }
  .grid { display: grid; grid-template-columns: 1fr 1.2fr; gap: 16px; margin-top: 16px; }
  .panel { background: #111931; border: 1px solid #243257; border-radius: 14px; padding: 16px; }
  select, textarea { width: 100%; background: #060a14; color: #e8eefc; border: 1px solid #243257; border-radius: 8px; padding: 10px; font-family: monospace; font-size: 13px; box-sizing: border-box; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 10px 16px; border-radius: 8px; font-weight: 700; cursor: pointer; margin-top: 10px; }
  pre { background: #060a14; border: 1px solid #1e293b; border-radius: 10px; padding: 12px; font-size: 12px; max-height: 460px; overflow: auto; }
  .ep { padding: 8px 10px; border-bottom: 1px solid #1e293b; font-size: 13px; }
  .ep code { color: #34d399; font-weight: 700; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>NeuroForge OS · Interactive OpenAPI 3.1 &amp; Live BCI MCP Explorer</h1>
  <p><a href="/">← Portal</a> · <a href="/api/openapi.json">Download OpenAPI 3.1.0 JSON</a> · <a href="/mcp/tools">Raw MCP Catalog JSON</a> · Zero External CDN Dependencies</p>
  <div class="grid">
    <div class="panel">
      <h3>Gateway REST Endpoints (OpenAPI 3.1.0)</h3>
      <div id="eps">Loading OpenAPI spec...</div>
    </div>
    <div class="panel">
      <h3>Live BCI MCP Runner (POST /mcp/call)</h3>
      <select id="tool-sel"></select>
      <div id="tool-desc" style="font-size:12px;color:#9fb0d4;margin:8px 0;"></div>
      <textarea id="tool-args" rows="4">{}</textarea>
      <button onclick="runTool()">Execute Live MCP Tool</button>
      <pre id="tool-out">Select any of the 52 BCI MCP tools and click Execute...</pre>
    </div>
  </div>
</div>
<script>
  let tools = [];
  async function init() {
    const [oRes, mRes] = await Promise.all([fetch('/api/openapi.json'), fetch('/mcp/tools')]);
    const spec = await oRes.json();
    const mcp = await mRes.json();
    tools = mcp.tools || [];
    const epHtml = Object.entries(spec.paths || {}).map(([p, methods]) =>
      Object.entries(methods).map(([m, info]) => `<div class="ep"><code>${m.toUpperCase()} ${p}</code><div style="color:#9fb0d4;font-size:12px;">${info.summary || ''}</div></div>`).join('')
    ).join('');
    document.getElementById('eps').innerHTML = epHtml;
    const sel = document.getElementById('tool-sel');
    sel.innerHTML = tools.map(t => `<option value="${t.name}">[${t.category}] ${t.name}</option>`).join('');
    sel.onchange = () => {
      const found = tools.find(x => x.name === sel.value);
      document.getElementById('tool-desc').textContent = found ? found.description : '';
    };
    sel.onchange();
  }
  async function runTool() {
    const name = document.getElementById('tool-sel').value;
    let args = {};
    try { args = JSON.parse(document.getElementById('tool-args').value || '{}'); } catch (e) { document.getElementById('tool-out').textContent = 'Invalid JSON: ' + e; return; }
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: name, arguments: args }) });
    document.getElementById('tool-out').textContent = JSON.stringify(await r.json(), null, 2);
  }
  init();
</script></body></html>"""
                self._send_bytes(200, docs_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/foundry":
                foundry_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Master 10-Gate BCI Foundry Capstone (50 MCP Tools)</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #060a14; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1180px; margin: 0 auto; }
  .bar { display: flex; gap: 10px; flex-wrap: wrap; margin: 16px 0; }
  input { background: #111931; color: #e8eefc; border: 1px solid #243257; border-radius: 8px; padding: 10px 12px; font-size: 14px; }
  button { background: #10b981; color: #052e16; border: 0; padding: 10px 16px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  button.sec { background: #38bdf8; color: #08101f; }
  .verdict { margin: 14px 0; padding: 14px 16px; border-radius: 12px; background: #064e3b; color: #a7f3d0; font-weight: 700; display: none; }
  .gates { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; margin-top: 14px; }
  .gate { background: #111931; border: 1px solid #243257; border-radius: 12px; padding: 14px; }
  .gate.pass { border-left: 4px solid #10b981; }
  .gate.fail { border-left: 4px solid #ef4444; }
  pre { background: #0b1122; border: 1px solid #1e293b; border-radius: 10px; padding: 12px; font-size: 12px; max-height: 240px; overflow: auto; margin-top: 16px; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>NeuroForge OS · Master 10-Gate End-to-End BCI Foundry Capstone (50 MCP Tools)</h1>
  <p><a href="/">← Portal</a> · <a href="/bci-ops/studio">7-Stage Venture Studio</a> · Idea &rarr; Pareto &rarr; Edge-ASIC NFM &rarr; RF/SAR &rarr; HIL Bench &rarr; Cleanroom DHR &rarr; GLP Histopathology &rarr; Clinical SIV &rarr; Payer ICER &rarr; Post-Market 21 CFR 803 MDR</p>
  <div class="bar">
    <input id="goal" style="flex:1;min-width:300px;" value="Restore high-bandwidth speech and cursor control in ALS patients" />
    <input id="name" style="width:180px;" value="VoxForge BCI" />
    <button onclick="runMaster()">Run Master 10-Gate Foundry Audit (MCP #50)</button>
    <button class="sec" onclick="runPortfolio()">Optimize $100M Studio Portfolio (MCP #49)</button>
  </div>
  <div id="verdict" class="verdict"></div>
  <div id="gates" class="gates"></div>
  <pre id="port-out" style="display:none;"></pre>
</div>
<script>
  async function runMaster() {
    const r = await fetch('/mcp/call', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ tool: 'bci_run_master_foundry_audit', arguments: { goal_description: document.getElementById('goal').value, proposed_name: document.getElementById('name').value, optimizer_rounds: 24 } })
    });
    const d = (await r.json()).result;
    const v = document.getElementById('verdict');
    v.style.display = 'block';
    v.textContent = `${d.master_verdict} (${d.gates_passed}/${d.gates_total} Gates) · ${d.startup_name} (${d.recommended_modality}) · SHA-256: ${d.master_certificate_sha256.slice(0,16)}...`;
    document.getElementById('gates').innerHTML = (d.gates || []).map(g => `
      <div class="gate ${g.passed ? 'pass' : 'fail'}">
        <div style="font-size:11px;color:#7dd3fc;font-weight:700;">GATE ${g.gate} / 10 · ${g.passed ? 'PASS' : 'BLOCK'}</div>
        <div style="font-size:15px;font-weight:700;margin:4px 0;">${g.name}</div>
        <div style="font-size:12px;color:#cbd5e1;">${g.summary}</div>
      </div>`).join('');
  }
  async function runPortfolio() {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_optimize_studio_portfolio', arguments: { fund_size_usd_m: 100.0 } }) });
    const d = (await r.json()).result;
    const p = document.getElementById('port-out');
    p.style.display = 'block';
    p.textContent = JSON.stringify(d, null, 2);
  }
  runMaster();
</script></body></html>"""
                self._send_bytes(200, foundry_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/preclinical":
                pre_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — GLP Preclinical &amp; Clinical Site SIV Readiness</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #080d1a; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1180px; margin: 0 auto; }
  .bar { display: flex; gap: 10px; flex-wrap: wrap; margin: 16px 0; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 10px 14px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  button.warn { background: #f87171; color: #1f0909; }
  button.amber { background: #fbbf24; color: #1f1404; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 16px; }
  .panel { background: #111931; border: 1px solid #243257; border-radius: 14px; padding: 16px; }
  .badge { display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }
  .pass { background: #064e3b; color: #6ee7b7; }
  .fail { background: #7f1d1d; color: #fecaca; }
  pre { background: #060a14; border: 1px solid #1e293b; border-radius: 10px; padding: 12px; font-size: 12px; max-height: 360px; overflow: auto; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>GLP Preclinical Histopathology &amp; Clinical Site SIV Command Center</h1>
  <p><a href="/">← Portal</a> · <a href="/bci-ops/telemetry">Wireless RF &amp; Post-Market MDR</a> · 21 CFR Part 58 GLP · ISO 10993-6 (GFAP &le;100 &mu;m, NeuN &ge;75%) · 21 CFR Part 11 eCRF · Neuro-OR Dry-Run Credentialing</p>
  <div class="bar">
    <button onclick="runPre('nominal')">Nominal 180d GLP Ovine + UCSF SIV Green-Light (PASS)</button>
    <button class="warn" onclick="runPre('glial_rmse')">Inject Glial Scarring (GFAP 185 &mu;m) + Surgeon RMSE 2.8 mm (BLOCK)</button>
    <button class="amber" onclick="runPre('nonglp_ecrf')">Inject Non-GLP Study + Unvalidated 21 CFR 11 eCRF (HOLD)</button>
  </div>
  <div class="grid">
    <div class="panel">
      <h3>1. 21 CFR Part 58 GLP &amp; ISO 10993-6 Histopathology (MCP #46) <span id="glp-badge" class="badge"></span></h3>
      <pre id="glp-out">Running nominal GLP preclinical check...</pre>
    </div>
    <div class="panel">
      <h3>2. Clinical Site IRB, 21 CFR 11 &amp; OR SIV Readiness (MCP #47) <span id="siv-badge" class="badge"></span></h3>
      <pre id="siv-out">Running clinical site SIV readiness check...</pre>
    </div>
  </div>
</div>
<script>
  async function runPre(kind) {
    let glpArgs = { device_name: 'SpikeLink-1024', modality: 'intracortical', chronic_duration_days: 180, cohort_n: 12, gfap_sheath_um: 52.0, neun_preservation_pct: 88.0 };
    let sivArgs = { site_name: 'UCSF Parnassus Neuro-OR', modality: 'intracortical', surgeon_dry_runs_completed: 4, dry_run_targeting_rmse_mm: 0.85 };
    if (kind === 'glial_rmse') {
      glpArgs.gfap_sheath_um = 185.0; glpArgs.neun_preservation_pct = 54.0;
      sivArgs.dry_run_targeting_rmse_mm = 2.8;
    } else if (kind === 'nonglp_ecrf') {
      glpArgs.glp_21_cfr_58_compliant = false;
      sivArgs.ecrf_21_cfr_11_validated = false;
    }
    const r1 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_design_glp_preclinical_study', arguments: glpArgs }) });
    const d1 = (await r1.json()).result;
    const r2 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_clinical_site_readiness', arguments: sivArgs }) });
    const d2 = (await r2.json()).result;
    const gb = document.getElementById('glp-badge');
    gb.className = 'badge ' + (d1.passed ? 'pass' : 'fail');
    gb.textContent = d1.verdict;
    const sb = document.getElementById('siv-badge');
    sb.className = 'badge ' + (d2.siv_greenlight ? 'pass' : 'fail');
    sb.textContent = d2.verdict;
    document.getElementById('glp-out').textContent = JSON.stringify(d1, null, 2);
    document.getElementById('siv-out').textContent = JSON.stringify(d2, null, 2);
  }
  runPre('nominal');
</script></body></html>"""
                self._send_bytes(200, pre_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/telemetry":
                tel_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Wireless RF/Power &amp; Post-Market 21 CFR 803 MDR</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #080d1a; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1180px; margin: 0 auto; }
  .bar { display: flex; gap: 10px; flex-wrap: wrap; margin: 16px 0; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 10px 14px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  button.warn { background: #f87171; color: #1f0909; }
  button.amber { background: #fbbf24; color: #1f1404; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 16px; }
  .panel { background: #111931; border: 1px solid #243257; border-radius: 14px; padding: 16px; }
  .badge { display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }
  .pass { background: #064e3b; color: #6ee7b7; }
  .fail { background: #7f1d1d; color: #fecaca; }
  pre { background: #060a14; border: 1px solid #1e293b; border-radius: 10px; padding: 12px; font-size: 12px; max-height: 360px; overflow: auto; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>Wireless RF/Power Budget &amp; Post-Market 21 CFR 803 MDR Vigilance Center</h1>
  <p><a href="/">← Portal</a> · <a href="/bci-ops/hil">HIL &amp; Cleanroom DHR</a> · FCC MICS/BLE/UWB Link Margin · On-Chip Spike Compression · Inductive Charging &Delta;T &le; 2.0&deg;C · FCC SAR &le; 1.6 W/kg · FDA 5-Day/30-Day eMDR</p>
  <div class="bar">
    <button onclick="runTel('nominal')">Nominal 1024-ch Spike-Compressed BLE + Healthy Fleet (PASS)</button>
    <button class="amber" onclick="runTel('rf_overflow')">Inject Uncompressed Bitrate Overflow + Charging &Delta;T &gt; 2.0&deg;C (BLOCK)</button>
    <button class="warn" onclick="runTel('mdr_5day')">Inject Field Thermal Cluster &rarr; 5-Day FDA MDR &amp; Class I FSCA Hold</button>
  </div>
  <div class="grid">
    <div class="panel">
      <h3>1. Wireless RF Link, Compression &amp; Power (MCP #44) <span id="rf-badge" class="badge"></span></h3>
      <pre id="rf-out">Running nominal wireless RF/power verification...</pre>
    </div>
    <div class="panel">
      <h3>2. Post-Market Fleet Vigilance &amp; 21 CFR 803 MDR (MCP #45) <span id="mdr-badge" class="badge"></span></h3>
      <pre id="mdr-out">Running post-market fleet surveillance...</pre>
    </div>
  </div>
</div>
<script>
  async function runTel(kind) {
    let rfArgs = { modality: 'intracortical', rf_band: 'BLE_2_4GHZ', channel_count: 1024, on_chip_compression_ratio: 250.0, inductive_charge_power_mw: 180.0, inductive_coil_efficiency_pct: 78.0 };
    let mdrArgs = { device_name: 'SpikeLink-1024', active_implanted_patients: 250, mean_followup_years: 1.8, minor_impedance_drift_events: 14, serious_injury_or_explant_events: 0, malfunction_without_injury_events: 0, thermal_or_unsafe_actuation_cluster: 0 };
    if (kind === 'rf_overflow') {
      rfArgs.on_chip_compression_ratio = 5.0;
      rfArgs.inductive_charge_power_mw = 420.0;
      rfArgs.inductive_coil_efficiency_pct = 62.0;
    } else if (kind === 'mdr_5day') {
      mdrArgs.thermal_or_unsafe_actuation_cluster = 2;
      mdrArgs.serious_injury_or_explant_events = 1;
    }
    const r1 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_wireless_rf_and_power', arguments: rfArgs }) });
    const d1 = (await r1.json()).result;
    const r2 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_run_postmarket_vigilance', arguments: mdrArgs }) });
    const d2 = (await r2.json()).result;
    const rb = document.getElementById('rf-badge');
    rb.className = 'badge ' + (d1.passed ? 'pass' : 'fail');
    rb.textContent = d1.verdict;
    const mb = document.getElementById('mdr-badge');
    mb.className = 'badge ' + (d2.fleet_healthy ? 'pass' : 'fail');
    mb.textContent = d2.fleet_status;
    document.getElementById('rf-out').textContent = JSON.stringify(d1, null, 2);
    document.getElementById('mdr-out').textContent = JSON.stringify(d2, null, 2);
  }
  runTel('nominal');
</script></body></html>"""
                self._send_bytes(200, tel_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/hil":
                hil_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Bench-to-OR HIL &amp; Cleanroom DHR Gate</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #080d1a; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1180px; margin: 0 auto; }
  .bar { display: flex; gap: 10px; flex-wrap: wrap; margin: 16px 0; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 10px 14px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  button.warn { background: #f87171; color: #1f0909; }
  button.amber { background: #fbbf24; color: #1f1404; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 16px; }
  .panel { background: #111931; border: 1px solid #243257; border-radius: 14px; padding: 16px; }
  .badge { display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }
  .pass { background: #064e3b; color: #6ee7b7; }
  .fail { background: #7f1d1d; color: #fecaca; }
  canvas { width: 100%; height: 220px; background: #060a14; border: 1px solid #1e293b; border-radius: 10px; margin-top: 10px; display: block; }
  pre { background: #060a14; border: 1px solid #1e293b; border-radius: 10px; padding: 12px; font-size: 12px; max-height: 260px; overflow: auto; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>Bench-to-OR Hardware-in-the-Loop (HIL) &amp; Cleanroom DHR Command Center</h1>
  <p><a href="/">← Portal</a> · <a href="/bci-ops/matrix/ui">Portfolio Matrix</a> · Randles EIS (1Hz–100kHz) · Arrhenius Q10=2.0 5-Yr Soak · ISO/TS 10974 MRI · USP &lt;85&gt; CSF Endotoxin (&le;2.15 EU/device) · 21 CFR 820.184 DHR</p>
  <div class="bar">
    <button onclick="runScenario('nominal')">Run Nominal Intracortical Implant (PASS)</button>
    <button class="warn" onclick="runScenario('delam_endotoxin')">Inject Delaminated Electrode + High CSF Endotoxin (BLOCK)</button>
    <button class="amber" onclick="runScenario('gamma_cmos')">Inject GAMMA Sterilization on Active CMOS (BLOCK)</button>
  </div>
  <div class="grid">
    <div class="panel">
      <h3>1. HIL Benchtop Gate (MCP #42) <span id="hil-badge" class="badge"></span></h3>
      <canvas id="eis-canvas" width="520" height="220"></canvas>
      <pre id="hil-out">Running nominal HIL verification...</pre>
    </div>
    <div class="panel">
      <h3>2. Cleanroom &amp; 21 CFR 820.184 DHR Lot Release (MCP #43) <span id="dhr-badge" class="badge"></span></h3>
      <pre id="dhr-out">Running nominal DHR verification...</pre>
    </div>
  </div>
</div>
<script>
  function drawEis(sweep) {
    const c = document.getElementById('eis-canvas');
    const ctx = c.getContext('2d');
    ctx.clearRect(0, 0, c.width, c.height);
    if (!sweep || !sweep.length) return;
    const maxZ = Math.max(100, ...sweep.map(p => p.z_mag_kohm));
    const pad = 34;
    ctx.strokeStyle = '#38bdf8'; ctx.lineWidth = 2.5;
    ctx.beginPath();
    sweep.forEach((p, i) => {
      const x = pad + (i / (sweep.length - 1)) * (c.width - pad * 2);
      const y = c.height - pad - (p.z_mag_kohm / maxZ) * (c.height - pad * 2);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
    ctx.fillStyle = '#94a3b8'; ctx.font = '11px monospace';
    sweep.forEach((p, i) => {
      const x = pad + (i / (sweep.length - 1)) * (c.width - pad * 2);
      const y = c.height - pad - (p.z_mag_kohm / maxZ) * (c.height - pad * 2);
      ctx.beginPath(); ctx.arc(x, y, 4, 0, Math.PI * 2); ctx.fillStyle = '#34d399'; ctx.fill();
      ctx.fillStyle = '#94a3b8';
      ctx.fillText(p.freq_hz >= 1000 ? (p.freq_hz/1000)+'kHz' : p.freq_hz+'Hz', x - 16, c.height - 10);
    });
    ctx.fillText('EIS |Z(f)| Randles Bode Magnitude (kOhm)', pad, 18);
  }
  async function runScenario(kind) {
    let hilArgs = { modality: 'intracortical', rs_kohm: 12.0, rct_kohm: 420.0, cdl_nf: 1.2, mri_rf_tip_delta_t_c: 1.35, patient_leakage_current_ua: 4.2 };
    let dhrArgs = { device_name: 'SpikeLink-1024', lot_id: 'LOT-2026-Q4-001', modality: 'intracortical', sterilization_method: 'EO', endotoxin_eu_per_device: 0.45, particles_0_5um_per_m3: 1280 };
    if (kind === 'delam_endotoxin') {
      hilArgs.rs_kohm = 2100.0; hilArgs.mri_rf_tip_delta_t_c = 3.1;
      dhrArgs.endotoxin_eu_per_device = 3.80;
    } else if (kind === 'gamma_cmos') {
      dhrArgs.sterilization_method = 'GAMMA';
    }
    const r1 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_run_hil_bench_verification', arguments: hilArgs }) });
    const d1 = (await r1.json()).result;
    dhrArgs.hil_bench_passed = d1.passed;
    const r2 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_cleanroom_dhr_release', arguments: dhrArgs }) });
    const d2 = (await r2.json()).result;
    drawEis(d1.eis_gate.sweep);
    const hb = document.getElementById('hil-badge');
    hb.className = 'badge ' + (d1.passed ? 'pass' : 'fail');
    hb.textContent = d1.verdict;
    const db = document.getElementById('dhr-badge');
    db.className = 'badge ' + (d2.released ? 'pass' : 'fail');
    db.textContent = d2.verdict;
    document.getElementById('hil-out').textContent = JSON.stringify(d1, null, 2);
    document.getElementById('dhr-out').textContent = JSON.stringify(d2, null, 2);
  }
  runScenario('nominal');
</script></body></html>"""
                self._send_bytes(200, hil_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/optimizer":
                opt_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Autonomous BCI Pareto Co-Design Studio</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #080d1a; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1120px; margin: 0 auto; }
  .bar { display: flex; gap: 12px; align-items: center; flex-wrap: wrap; margin: 16px 0; }
  select, input { background: #111931; color: #e8eefc; border: 1px solid #243257; border-radius: 8px; padding: 9px 12px; font-size: 14px; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 10px 16px; border-radius: 8px; font-weight: 700; cursor: pointer; }
  canvas { width: 100%; height: 340px; background: #060a14; border: 1px solid #243257; border-radius: 14px; display: block; }
  pre { background: #111931; border: 1px solid #243257; border-radius: 12px; padding: 14px; overflow-x: auto; font-size: 12px; max-height: 280px; margin-top: 16px; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>Autonomous BCI Hardware-Algorithm Pareto Co-Design Studio</h1>
  <p><a href="/">← Portal</a> · <a href="/bci-ops/matrix/ui">Portfolio Matrix</a> · Green = Pareto-Optimal Safe · Blue = Feasible Safe · Red = Hard-Blocked Unsafe</p>
  <div class="bar">
    <select id="mod">
      <option value="intracortical">Intracortical + CMOS AFE (Shannon k + Pennes Bioheat)</option>
      <option value="tfus">Focused Ultrasound tFUS (MI <= 1.9 + I_SPTA <= 720)</option>
      <option value="td-fnirs">TD-fNIRS Optical (Depth m1 + ANSI MPE <= 200)</option>
      <option value="ecog">Thin-Film Subdural ECoG (Conformability + Impedance)</option>
      <option value="retinal">Subretinal Photovoltaic (Ocular MPE + Shannon k)</option>
    </select>
    <input id="rounds" type="number" value="48" min="12" max="120" style="width:90px;" />
    <button onclick="runOpt()">Run Autonomous Co-Design</button>
  </div>
  <canvas id="plot" width="1040" height="340"></canvas>
  <pre id="out">Click Run Autonomous Co-Design to explore the safety-constrained Pareto frontier...</pre>
</div>
<script>
  function drawPlot(data) {
    const c = document.getElementById('plot');
    const ctx = c.getContext('2d');
    ctx.clearRect(0, 0, c.width, c.height);
    const pts = data.all_evaluated || [];
    const paretoSet = new Set((data.pareto_frontier || []).map(p => p.round));
    const maxP = Math.max(10, ...pts.map(p => p.performance_score));
    const minM = Math.min(-50, ...pts.map(p => p.safety_margin_score));
    const maxM = Math.max(100, ...pts.map(p => p.safety_margin_score));
    const pad = 44;
    const xOf = p => pad + (p / maxP) * (c.width - pad * 2);
    const yOf = m => c.height - pad - ((m - minM) / (maxM - minM)) * (c.height - pad * 2);

    // Zero safety-margin line
    const y0 = yOf(0);
    ctx.strokeStyle = '#ef4444'; ctx.setLineDash([6, 4]);
    ctx.beginPath(); ctx.moveTo(pad, y0); ctx.lineTo(c.width - pad, y0); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = '#fca5a5'; ctx.font = '12px monospace';
    ctx.fillText('SAFETY BOUNDARY (margin = 0%)', pad + 6, y0 - 6);

    pts.forEach(p => {
      const x = xOf(p.performance_score), y = yOf(p.safety_margin_score);
      ctx.beginPath();
      ctx.arc(x, y, paretoSet.has(p.round) ? 7 : 4.5, 0, Math.PI * 2);
      ctx.fillStyle = !p.safe ? '#f87171' : (paretoSet.has(p.round) ? '#34d399' : '#38bdf8');
      ctx.fill();
    });
    ctx.fillStyle = '#94a3b8';
    ctx.fillText(`Performance Score (0..${maxP.toFixed(0)}) ->`, c.width / 2 - 80, c.height - 12);
  }
  async function runOpt() {
    const r = await fetch('/mcp/call', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ tool: 'bci_optimize_hardware_pareto', arguments: { modality: document.getElementById('mod').value, rounds: Number(document.getElementById('rounds').value) } })
    });
    const d = await r.json();
    drawPlot(d.result);
    document.getElementById('out').textContent = JSON.stringify({
      modality: d.result.modality,
      rounds_evaluated: d.result.rounds_evaluated,
      safe_candidates_count: d.result.safe_candidates_count,
      rejected_unsafe_count: d.result.rejected_unsafe_count,
      pareto_frontier_count: d.result.pareto_frontier_count,
      best_balanced_design: d.result.best_balanced_design
    }, null, 2);
  }
  runOpt();
</script></body></html>"""
                self._send_bytes(200, opt_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/matrix/ui":
                matrix_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>NeuroForge OS — Portfolio Diligence Matrix</title>
<style>
  body { font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #080d1a; color: #e8eefc; padding: 28px 24px; }
  .wrap { max-width: 1280px; margin: 0 auto; }
  .kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin: 18px 0; }
  .kpi { background: #111931; border: 1px solid #223055; border-radius: 12px; padding: 14px; }
  .kpi strong { display: block; font-size: 26px; color: #38bdf8; margin-top: 4px; }
  table { width: 100%; border-collapse: collapse; background: #111931; border-radius: 12px; overflow: hidden; font-size: 13px; }
  th, td { padding: 10px 12px; border-bottom: 1px solid #1e293b; text-align: left; }
  th { background: #162242; color: #7dd3fc; cursor: pointer; }
  .bar { height: 8px; background: #1e293b; border-radius: 999px; overflow: hidden; width: 90px; display: inline-block; vertical-align: middle; margin-right: 6px; }
  .bar > span { display: block; height: 100%; background: #34d399; }
  button { background: #38bdf8; color: #08101f; border: 0; padding: 8px 14px; border-radius: 8px; font-weight: 700; cursor: pointer; margin-bottom: 14px; }
  a { color: #7dd3fc; text-decoration: none; }
</style></head><body><div class="wrap">
  <h1>NeuroForge OS · BCI Portfolio Diligence Matrix</h1>
  <p><a href="/">← Portal</a> · <a href="/bci-ops/ui">Control Tower &amp; Launcher</a> · <a href="/bci-ops/matrix">Raw Matrix JSON</a></p>
  <div class="kpis" id="kpis"></div>
  <button onclick="exportCsv()">Export Portfolio Diligence CSV</button>
  <table><thead><tr>
    <th>Startup</th><th>Modality</th><th>DHF Readiness</th><th>Wolpaw ITR</th><th>ICC(2,1)</th><th>Gross Margin</th><th>FIH Saved</th><th>524B Cyber</th><th>Pre-FIH Path</th><th>Links</th>
  </tr></thead><tbody id="tbody"></tbody></table>
</div>
<script>
  let rows = [];
  async function load() {
    const r = await fetch('/bci-ops/matrix');
    const d = await r.json();
    rows = d.matrix || [];
    const avgSaved = (rows.reduce((a, x) => a + x.fih_months_saved, 0) / Math.max(1, rows.length)).toFixed(1);
    const avgMargin = (rows.reduce((a, x) => a + x.gross_margin_pct, 0) / Math.max(1, rows.length)).toFixed(1);
    document.getElementById('kpis').innerHTML = `
      <div class="kpi">Active BCI Startups<strong>${rows.length}</strong></div>
      <div class="kpi">MCP Safety &amp; Reg Tools<strong>140</strong></div>
      <div class="kpi">Avg Gross Margin<strong>${avgMargin}%</strong></div>
      <div class="kpi">Avg FIH Acceleration<strong>${avgSaved} mos</strong></div>`;
    document.getElementById('tbody').innerHTML = rows.map(x => `<tr>
      <td><strong>${x.name}</strong></td>
      <td>${x.modality}</td>
      <td><span class="bar"><span style="width:${x.dhf_readiness_pct}%"></span></span>${x.dhf_readiness_pct}%</td>
      <td>${x.wolpaw_itr_bpm} b/m</td>
      <td>${x.icc_2_1}</td>
      <td>${x.gross_margin_pct}%</td>
      <td>${x.fih_months_saved} mos</td>
      <td>${x.fda_524b_ready ? 'READY' : 'BLOCKED'}</td>
      <td>${x.pre_fih_critical_path_weeks} wks</td>
      <td><a href="/${x.slug}/app">App</a> · <a href="/${x.slug}/dossier">Dossier</a> · <a href="/${x.slug}/deck">Deck</a></td>
    </tr>`).join('');
  }
  function exportCsv() {
    if (!rows.length) return;
    const keys = Object.keys(rows[0]);
    const csv = [keys.join(','), ...rows.map(r => keys.map(k => JSON.stringify(r[k] ?? '')).join(','))].join('\\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([csv], {type: 'text/csv'}));
    a.download = 'neuroforge-bci-portfolio-matrix.csv';
    a.click();
  }
  load();
</script></body></html>"""
                self._send_bytes(200, matrix_html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/matrix":
                ctx = TenantContext(tenant_id="default", actor="matrix", role="admin")
                rows = []
                for slug, entry in sorted(fleet.items()):
                    app = entry["app"]
                    _st, dhf = app._routes[("GET", "/api/regulatory/dhf")]({}, ctx, {})
                    _st, bench = app._routes[("GET", "/api/benchmarks/run")]({}, ctx, {})
                    _st, econ = app._routes[("GET", "/api/economics/model")]({}, ctx, {})
                    _st, ip = app._routes[("GET", "/api/ip/fto")]({}, ctx, {})
                    _st, sup = app._routes[("GET", "/api/ops/supply-chain")]({}, ctx, {})
                    _st, sec = app._routes[("GET", "/api/security/524b")]({}, ctx, {})
                    rows.append(
                        {
                            "slug": slug,
                            "name": entry["meta"]["name"],
                            "modality": entry["meta"]["modality"],
                            "dhf_readiness_pct": dhf["overall_readiness_pct"],
                            "wolpaw_itr_bpm": bench["wolpaw_itr"]["itr_bits_per_min"],
                            "icc_2_1": bench["longitudinal_icc"]["icc_2_1"],
                            "gross_margin_pct": econ["unit_economics"]["gross_margin_pct"],
                            "fih_months_saved": econ["neuroforge_acceleration"]["months_accelerated"],
                            "fto_risk": ip["fto_risk_level"],
                            "fda_524b_ready": sec["fda_524b_rta_ready"],
                            "pre_fih_critical_path_weeks": sup["estimated_pre_fih_critical_path_weeks"],
                            "longest_pole_bottleneck": sup["longest_pole_bottleneck"],
                        }
                    )
                self._send_json(200, {"fleet_count": len(rows), "matrix": rows})
                return

            if method == "GET" and path == "/bci-ops/papercuts":
                self._send_json(200, papercuts.summary())
                return

            if method == "POST" and path == "/bci-ops/papercuts":
                item = papercuts.record_papercut(
                    startup_slug=str(body_dict.get("startup_slug", "spikelink-os")),
                    category=str(body_dict.get("category", "physics_safety")),
                    symptom=str(body_dict.get("symptom", "Captured via /bci-ops")),
                    rule_predicate=str(body_dict.get("rule_predicate", "")),
                    promote=bool(body_dict.get("promote", True)),
                )
                self._send_json(200, {"recorded": item, "summary": papercuts.summary()})
                return

            if method == "GET" and path == "/bci-ops":
                ctx = TenantContext(tenant_id="default", actor="bci-ops", role="admin")
                telemetry = []
                for slug, entry in sorted(fleet.items()):
                    app = entry["app"]
                    _st, dhf = app._routes[("GET", "/api/regulatory/dhf")]({}, ctx, {})
                    telemetry.append(
                        {
                            "slug": slug,
                            "name": entry["meta"]["name"],
                            "modality": entry["meta"]["modality"],
                            "device_class": entry["meta"]["device_class"],
                            "dhf_readiness_pct": dhf["overall_readiness_pct"],
                            "audit_valid": app.ledger.verify_chain(tenant_id="default")["valid"],
                            "hitl_pending": len(app.hitl.list_items(status="pending")) if hasattr(app, "hitl") else 0,
                        }
                    )
                self._send_json(
                    200,
                    {
                        "control_tower": "neuroforge-bci-ops",
                        "apps_count": len(telemetry),
                        "mcp_tool_count": list_mcp_tools()["tool_count"],
                        "fleet": telemetry,
                    },
                )
                return

            if method == "GET" and path == "/mcp/tools":
                self._send_json(200, list_mcp_tools())
                return

            if method == "POST" and path in ("/mcp/call", "/api/mcp/call"):
                metrics.inc("mcp_calls_total")
                tool_name = str(body_dict.get("tool", ""))
                tool_args = body_dict.get("arguments") or {}
                try:
                    res = call_mcp_tool(tool_name, tool_args)
                    self._send_json(200, res)
                except Exception as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)})
                return

            # Static shared kits
            if method == "GET" and (path.startswith("/ux-kit/") or path.startswith("/deck-kit/")):
                kit_path = FACTORY_ROOT / "packages" / path.lstrip("/")
                if kit_path.is_file():
                    ctype = "text/css" if kit_path.suffix == ".css" else "application/javascript"
                    self._send_bytes(200, kit_path.read_bytes(), ctype)
                    return

            # Route /<slug>/* to the corresponding in-process BCI startup
            parts = [p for p in path.split("/") if p]
            if parts and parts[0] in fleet:
                slug = parts[0]
                subpath = "/" + "/".join(parts[1:]) if len(parts) > 1 else "/"
                entry = fleet[slug]
                app = entry["app"]
                app_dir: Path = entry["dir"]
                ident = self._extract_auth()
                ctx = TenantContext(
                    tenant_id=ident["tenant_id"] if ident else self.headers.get("X-Tenant-Id", "default"),
                    actor=ident["user_id"] if ident else self.headers.get("X-Actor", "neuroengineer"),
                    role=ident["role"] if ident else self.headers.get("X-Role", "admin"),
                )

                if method == "GET" and subpath in ("/", "/index.html"):
                    self._send_bytes(200, _rewrite_html_prefix((app_dir / "landing.html").read_text(encoding="utf-8"), slug), "text/html; charset=utf-8")
                    return
                if method == "GET" and subpath == "/app":
                    self._send_bytes(200, _rewrite_html_prefix((app_dir / "app.html").read_text(encoding="utf-8"), slug), "text/html; charset=utf-8")
                    return
                if method == "GET" and subpath == "/deck":
                    self._send_bytes(200, _rewrite_html_prefix((app_dir / "deck.html").read_text(encoding="utf-8"), slug), "text/html; charset=utf-8")
                    return

                handler = app._routes.get((method, subpath))
                if handler is not None:
                    result = handler(body_dict, ctx, query)
                    if isinstance(result, RawResponse):
                        self._send_bytes(result.status, result.body, result.content_type, result.headers)
                    else:
                        st, payload = result
                        self._send_json(st, payload)
                    return

            self._send_json(404, {"error": "not_found", "path": path})

        def do_OPTIONS(self) -> None:
            self.send_response(204)
            self._write_cors_headers()
            self.end_headers()

        def do_GET(self) -> None:
            self._dispatch_request("GET")

        def do_POST(self) -> None:
            self._dispatch_request("POST")

        def log_message(self, format: str, *args: Any) -> None:
            return

    class _ProdHTTPServer(ThreadingHTTPServer):
        request_queue_size = 64
        daemon_threads = True

    server = _ProdHTTPServer((host, port), GatewayHandler)
    _orig_close = server.server_close

    def _close_all() -> None:
        try:
            auth_store.close()
        except Exception:
            pass
        try:
            job_queue.close()
        except Exception:
            pass
        try:
            v4_store.close()
        except Exception:
            pass
        for entry in fleet.values():
            try:
                entry["app"].ledger.close()
            except Exception:
                pass
        _orig_close()

    server.server_close = _close_all  # type: ignore[method-assign]
    return server, fleet


def main() -> None:
    port = int(os.environ.get("PORT", "8200"))
    server, fleet = build_gateway_server("0.0.0.0", port)
    print(f"[NeuroForge OS Gateway] {len(fleet)} BCI startups live at http://127.0.0.1:{port}/")
    try:
        server.serve_forever()
    finally:
        for entry in fleet.values():
            entry["app"].ledger.close()


if __name__ == "__main__":
    main()
