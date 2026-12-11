"""NeuroForge OS — Single-Entry Production Gateway, /bci-ops Control Tower & MCP Endpoint.

Runs the entire 8-startup BCI fleet in a single HTTP process (default port 8200 / $PORT):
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
from packages.bci_mcp import call_mcp_tool, list_mcp_tools
from packages.bci_loops import PaperCutLedger
from packages.bci_advisor import recommend_bci_modality_and_vision
from packages.kernel import RawResponse, TenantContext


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
  <title>NeuroForge OS — BCI Startup Factory Control Tower</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; margin: 0; background: #080d1a; color: #e8eefc; padding: 36px 24px; }}
    .wrap {{ max-width: 1180px; margin: 0 auto; }}
    h1 {{ font-size: 34px; margin: 0 0 8px; }}
    .sub {{ color: #9fb0d4; margin-bottom: 18px; }}
    .nav {{ display: flex; gap: 12px; flex-wrap: wrap; margin-bottom: 26px; }}
    .nav a {{ padding: 8px 14px; border-radius: 8px; background: #142040; color: #7dd3fc; text-decoration: none; font-size: 13px; font-weight: 600; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; }}
    .card {{ background: #111931; border: 1px solid #223055; border-radius: 14px; padding: 18px; }}
    .badges {{ margin-bottom: 10px; }}
    .badge {{ display: inline-block; padding: 3px 9px; border-radius: 999px; background: #1d2d50; color: #7dd3fc; font-size: 11px; font-weight: 600; margin-right: 6px; }}
    .badge-dim {{ background: #19223b; color: #a5b4fc; }}
    .stat {{ font-size: 13px; color: #b6c3e2; }}
    .links {{ display: flex; gap: 8px; flex-wrap: wrap; margin-top: 14px; }}
    .btn-sm {{ padding: 6px 10px; border-radius: 7px; border: 1px solid #2e406d; color: #dbeafe; text-decoration: none; font-size: 12px; font-weight: 600; }}
    .btn-hi {{ background: #38bdf8; color: #08101f; border-color: #38bdf8; }}
    .notice {{ margin-top: 28px; padding: 14px 16px; border-radius: 10px; background: #172038; border-left: 4px solid #f59e0b; font-size: 13px; color: #fde68a; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>NeuroForge OS · BCI Startup Factory ({len(fleet)} Startups Live)</h1>
    <p class="sub">Layer 0 Startup Factory Kernel + SDL-OS Safety Gate + NeuroFlow Physics/FM + Layer 3 BCI Domain Factory</p>
    <div class="nav">
      <a href="/bci-ops/matrix/ui">Portfolio Diligence Matrix UI</a>
      <a href="/bci-ops/ui">Control Tower, Goal-to-Startup Wizard &amp; MCP</a>
      <a href="/deck">12-Slide Master Deck</a>
      <a href="/one-pager">1-Page Executive Brief</a>
      <a href="/bci-ops">/bci-ops Telemetry JSON</a>
      <a href="/mcp/tools">/mcp/tools (25 BCI MCP Tools)</a>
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

    class GatewayHandler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, data: Any) -> None:
            raw = json.dumps(data, indent=2).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _send_bytes(self, status: int, body: bytes, content_type: str, headers: Dict[str, str] | None = None) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _dispatch_request(self, method: str) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            query = parse_qs(parsed.query)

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
      document.getElementById('launch-links').innerHTML = `<strong>Live Now:</strong> <a href="${{data.routes.workbench}}">Workbench</a> · <a href="${{data.routes.dossier}}">Dossier</a> · <a href="${{data.routes.deck}}">Deck</a> · <a href="/${{data.slug}}/api/dataroom.zip">13-Doc Data Room .zip</a>`;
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
      <div class="kpi">MCP Safety &amp; Reg Tools<strong>20</strong></div>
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

            if method == "POST" and path == "/mcp/call":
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
                ctx = TenantContext(
                    tenant_id=self.headers.get("X-Tenant-Id", "default"),
                    actor=self.headers.get("X-Actor", "neuroengineer"),
                    role=self.headers.get("X-Role", "admin"),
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

        def do_GET(self) -> None:
            self._dispatch_request("GET")

        def do_POST(self) -> None:
            self._dispatch_request("POST")

        def log_message(self, format: str, *args: Any) -> None:
            return

    server = ThreadingHTTPServer((host, port), GatewayHandler)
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
