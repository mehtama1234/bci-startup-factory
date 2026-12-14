"""Generate OpenAPI 3.1 Spec (products/openapi.holdings.json) & Static GitHub Pages Showcase (site/holdings.html) for all 40 Standalone SaaS Startups.

Zero third-party dependencies. Reads directly from products/fleet_hub_catalog.py for zero drift.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from products.fleet_hub_catalog import FLEET_SERVICES  # noqa: E402


def build_openapi_spec() -> Dict[str, Any]:
    startups = [s for s in FLEET_SERVICES if s["slug"] != "fleet-hub"]
    paths: Dict[str, Any] = {
        "/healthz": {"get": {"summary": "Unified Fleet Health", "tags": ["Holdings Fleet Hub"], "responses": {"200": {"description": "OK"}}}},
        "/api/auth/token": {"post": {"summary": "Issue HS256 JWT Token", "tags": ["Auth & Billing"], "responses": {"201": {"description": "JWT Issued"}}}},
        "/api/billing/checkout": {"post": {"summary": "Create Stripe Checkout Session", "tags": ["Auth & Billing"], "responses": {"201": {"description": "Checkout Session"}}}},
        "/api/billing/webhook": {"post": {"summary": "Verify HMAC-SHA256 Stripe Webhook", "tags": ["Auth & Billing"], "responses": {"200": {"description": "Accepted"}}}},
        "/api/fleet/catalog": {"get": {"summary": "List All 40 Standalone SaaS Startups", "tags": ["Holdings Fleet Hub"], "security": [{"BearerAuth": []}], "responses": {"200": {"description": "Catalog"}}}},
        "/api/fleet/simulate-arr": {"post": {"summary": "Simulate 40-Startup Portfolio ARR & Valuation", "tags": ["Holdings Fleet Hub"], "security": [{"BearerAuth": []}], "responses": {"200": {"description": "ARR Simulation"}}}},
        "/api/fleet/ops-audit": {"get": {"summary": "Run 41-Service Production Readiness Audit", "tags": ["Holdings Fleet Hub"], "security": [{"BearerAuth": []}], "responses": {"200": {"description": "Signed Ops Audit"}}}},
    }

    for s in startups:
        slug = s["slug"]
        ep_parts = str(s["endpoint"]).split(" ", 1)
        method = ep_parts[0].lower()
        ep_path = ep_parts[1].strip()
        full_ep = f"/p/{slug}{ep_path}"
        paths[f"/p/{slug}/api/healthz"] = {
            "get": {"summary": f"{s['name']} Health", "tags": [s["category"]], "responses": {"200": {"description": "OK"}}}
        }
        paths[f"/p/{slug}/api/pricing"] = {
            "get": {"summary": f"{s['name']} Pricing Tiers (${s['pro_usd']}/${s['ent_usd']} mo)", "tags": [s["category"]], "responses": {"200": {"description": "Pricing"}}}
        }
        paths[full_ep] = {
            method: {
                "summary": f"{s['name']} — Primary Verification Engine",
                "tags": [s["category"]],
                "security": [{"BearerAuth": []}],
                "responses": {"200": {"description": "Signed Engine Output with SHA-256 Receipt"}, "401": {"description": "Unauthorized"}},
            }
        }

    return {
        "openapi": "3.1.0",
        "info": {
            "title": "NeuroForge Holdings — 40-Startup Neurotech SaaS Fleet API",
            "version": "4.0.0",
            "description": (
                "Unified OpenAPI 3.1 specification for NeuroForge Holdings Fleet Hub (8300) and all "
                f"{len(startups)} standalone production neurotech SaaS startups (8301-8340), served via "
                "products/unified_fleet_server.py (8380) or products/nginx.fleet.conf."
            ),
        },
        "servers": [{"url": "http://127.0.0.1:8380", "description": "Zero-Docker Unified 41-Service Local Server"}],
        "components": {
            "securitySchemes": {
                "BearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
            }
        },
        "paths": paths,
    }


def build_static_holdings_html() -> str:
    startups = [s for s in FLEET_SERVICES if s["slug"] != "fleet-hub"]
    catalog_json = json.dumps(startups)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>NeuroForge Holdings · 40 Standalone Production Neurotech SaaS Startups</title>
  <style>
    :root {{ --bg:#f3ede2; --surface:#fbf7f0; --ink:#2b2622; --muted:#5a4b41; --border:#d8cfc0; --accent:#9a4a22; --danger:#7c2d23; --danger-soft:#f2e4e0; --serif:"Newsreader",Georgia,serif; --sans:"Inter",-apple-system,sans-serif; --mono:"JetBrains Mono",ui-monospace,monospace; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font-family:var(--sans); padding:28px 22px 64px; line-height:1.5; }}
    .wrap {{ max-width:1240px; margin:0 auto; }}
    .hero {{ border-bottom:3px double var(--border); padding-bottom:18px; margin-bottom:20px; }}
    .kicker {{ font-size:11px; font-weight:700; letter-spacing:0.1em; text-transform:uppercase; color:var(--accent); }}
    h1 {{ font-family:var(--serif); font-size:38px; margin:4px 0 8px; }}
    .sub {{ color:var(--muted); max-width:860px; margin:0 0 12px; }}
    .links {{ display:flex; flex-wrap:wrap; gap:10px; }}
    .btn {{ padding:8px 14px; border-radius:8px; border:1px solid var(--border); background:var(--surface); color:var(--ink); font-weight:600; text-decoration:none; font-size:13px; cursor:pointer; }}
    .btn-primary {{ background:var(--accent); color:#fbf7f0; border-color:var(--accent); }}
    .kpi-bar {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:12px; margin-bottom:18px; }}
    .kpi {{ background:var(--surface); border:1px solid var(--border); border-radius:10px; padding:14px; }}
    .kpi-lbl {{ font-size:11px; text-transform:uppercase; letter-spacing:0.06em; color:var(--muted); }}
    .kpi-val {{ font-family:var(--serif); font-size:26px; font-weight:700; color:var(--accent); margin-top:2px; }}
    .sim {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:16px; margin-bottom:18px; display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; align-items:end; }}
    label {{ font-size:11.5px; color:var(--muted); font-weight:600; display:block; }}
    input {{ width:100%; padding:8px 10px; border-radius:7px; border:1px solid var(--border); background:var(--bg); margin-top:4px; color:var(--ink); }}
    .pills {{ display:flex; flex-wrap:wrap; gap:8px; margin-bottom:16px; }}
    .pill {{ padding:6px 12px; border-radius:999px; border:1px solid var(--border); background:var(--surface); cursor:pointer; font-size:12px; font-weight:600; color:var(--ink); }}
    .pill.active {{ background:var(--accent); color:#fbf7f0; border-color:var(--accent); }}
    .fleet {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(275px,1fr)); gap:14px; margin-bottom:20px; }}
    .pcard {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:14px; }}
    .pcard .cat {{ font-size:10.5px; text-transform:uppercase; letter-spacing:0.08em; color:var(--accent); font-weight:700; }}
    .pcard h3 {{ font-family:var(--serif); font-size:18px; margin:4px 0; }}
    .pcard .meta {{ font-family:var(--mono); font-size:11px; color:var(--muted); margin:4px 0 0; }}
    .notice {{ padding:12px 14px; border-radius:10px; background:var(--danger-soft); border-left:4px solid var(--danger); font-size:12.5px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <div class="kicker">NeuroForge Holdings · Public Portfolio Showcase · 40 Standalone SaaS Startups</div>
      <h1>40 Production-Ready Neurotech SaaS Startups</h1>
      <p class="sub">Zero-PyPI-dependency, multi-tenant, Stripe-ready neurotech SaaS fleet with HS256 JWT auth, SQLite WAL / PostgreSQL RLS, non-root Dockerfiles, Render/Fly/Kubernetes blueprints, OpenAPI 3.1 spec, and 23/23 automated verification suites.</p>
      <div class="links">
        <a class="btn btn-primary" href="https://github.com/mehtama1234/bci-startup-factory" target="_blank">GitHub Repository &rarr;</a>
        <a class="btn" href="https://github.com/mehtama1234/bci-startup-factory/blob/main/docs/holdings_pack/HOLDINGS_EXECUTIVE_MEMO.md" target="_blank">40-Startup Investor Memo</a>
        <a class="btn" href="https://github.com/mehtama1234/bci-startup-factory/blob/main/products/openapi.holdings.json" target="_blank">OpenAPI 3.1 Spec</a>
        <a class="btn" href="index.html">NeuroForge OS v4.0 Showcase</a>
      </div>
    </div>

    <div class="kpi-bar">
      <div class="kpi"><div class="kpi-lbl">Standalone SaaS Startups</div><div class="kpi-val">{len(startups)}</div></div>
      <div class="kpi"><div class="kpi-lbl">Simulated Portfolio ARR</div><div class="kpi-val" id="k-arr">--</div></div>
      <div class="kpi"><div class="kpi-lbl">Gross Profit ARR</div><div class="kpi-val" id="k-gp">--</div></div>
      <div class="kpi"><div class="kpi-lbl">Implied Holding-Co Value</div><div class="kpi-val" id="k-val">--</div></div>
      <div class="kpi"><div class="kpi-lbl">Paying Accounts</div><div class="kpi-val" id="k-accts">--</div></div>
    </div>

    <div class="sim">
      <div><label>Pro Accounts / Startup</label><input id="pro" type="number" value="8" oninput="sim()" /></div>
      <div><label>Enterprise Accounts / Startup</label><input id="ent" type="number" value="2" oninput="sim()" /></div>
      <div><label>Gross Margin (%)</label><input id="gm" type="number" value="84" oninput="sim()" /></div>
      <div><label>ARR Multiple (x)</label><input id="mult" type="number" step="0.5" value="10" oninput="sim()" /></div>
    </div>

    <div class="pills" id="pills"></div>
    <div class="fleet" id="fleet"></div>

    <div class="notice"><strong>Truth-in-Evidence Charter:</strong> All 40 standalone neurotech SaaS startups run deterministic <em>in-silico</em> engineering, compliance, and financial sensitivity models—not FDA clearances, clinical efficacy claims, or guaranteed revenues. Live Stripe/JWT credentials and human regulatory/clinical sign-off are required before commercial use.</div>
  </div>
  <script>
    const catalog = {catalog_json};
    let activeCat = "All";
    const fmt = n => "$" + Math.round(n).toLocaleString();
    function renderPills() {{
      const cats = ["All", ...new Set(catalog.map(p => p.category))];
      document.getElementById("pills").innerHTML = cats.map(c => `<button class="pill ${{c===activeCat?'active':''}}" onclick="setCat('${{c}}')">${{c}}</button>`).join("");
    }}
    function setCat(c) {{ activeCat = c; renderPills(); renderFleet(); }}
    function renderFleet() {{
      const items = activeCat === "All" ? catalog : catalog.filter(p => p.category === activeCat);
      document.getElementById("fleet").innerHTML = items.map(p => `
        <div class="pcard">
          <div class="cat">#${{p.id}} · ${{p.category}} · Port ${{p.port}}</div>
          <h3>${{p.name}}</h3>
          <div class="meta">${{p.endpoint}}<br/>Pro $${{p.pro_usd}}/mo · Ent $${{p.ent_usd}}/mo<br/>Route: /p/${{p.slug}}/</div>
        </div>`).join("");
    }}
    function sim() {{
      const pro = Math.max(0, Number(document.getElementById("pro").value || 0));
      const ent = Math.max(0, Number(document.getElementById("ent").value || 0));
      const gm = Math.min(95, Math.max(50, Number(document.getElementById("gm").value || 84)));
      const mult = Math.max(1, Number(document.getElementById("mult").value || 10));
      const mrr = catalog.reduce((acc, p) => acc + pro * p.pro_usd + ent * p.ent_usd, 0);
      const arr = mrr * 12;
      document.getElementById("k-arr").textContent = fmt(arr);
      document.getElementById("k-gp").textContent = fmt(arr * (gm / 100));
      document.getElementById("k-val").textContent = fmt(arr * mult);
      document.getElementById("k-accts").textContent = (pro + ent) * catalog.length;
    }}
    renderPills(); renderFleet(); sim();
  </script>
</body>
</html>
"""


def build_postman_collection() -> Dict[str, Any]:
    """Build a Postman v2.1 collection covering Fleet Hub + all 40 standalone SaaS startups."""
    folders = []
    for svc in FLEET_SERVICES:
        slug = svc["slug"]
        prefix = "" if slug == "fleet-hub" else f"/p/{slug}"
        ep_parts = str(svc["endpoint"]).split(" ", 1)
        method = ep_parts[0].upper()
        ep_path = ep_parts[1].strip()
        items = [
            {
                "name": "Health Check",
                "request": {"method": "GET", "url": "{{base_url}}" + f"{prefix}/api/healthz"},
            },
            {
                "name": "Issue HS256 JWT",
                "request": {
                    "method": "POST",
                    "header": [{"key": "Content-Type", "value": "application/json"}],
                    "body": {"mode": "raw", "raw": json.dumps({"tenant_id": f"{slug}_demo", "actor": f"founder@{slug}.io", "role": "founder"})},
                    "url": "{{base_url}}" + f"{prefix}/api/auth/token",
                },
            },
            {
                "name": f"Primary Engine ({ep_path})",
                "request": {
                    "method": method,
                    "header": [
                        {"key": "Content-Type", "value": "application/json"},
                        {"key": "Authorization", "value": "Bearer {{bearer_token}}"},
                    ],
                    "body": {"mode": "raw", "raw": "{}"},
                    "url": "{{base_url}}" + f"{prefix}{ep_path}",
                },
            },
        ]
        folders.append({"name": f"#{svc['id']} {svc['name']} (:{svc['port']})", "item": items})

    return {
        "info": {
            "name": "NeuroForge Holdings — 40-Startup Neurotech SaaS Fleet",
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
            "description": "Zero-dependency Postman v2.1 collection for Fleet Hub (8300) and all 40 standalone SaaS startups (8301-8340).",
        },
        "variable": [
            {"key": "base_url", "value": "http://127.0.0.1:8380"},
            {"key": "bearer_token", "value": ""},
        ],
        "item": folders,
    }


def main() -> int:
    spec = build_openapi_spec()
    openapi_path = FACTORY_ROOT / "products" / "openapi.holdings.json"
    openapi_path.write_text(json.dumps(spec, indent=2), encoding="utf-8")

    html = build_static_holdings_html()
    site_path = FACTORY_ROOT / "site" / "holdings.html"
    site_path.write_text(html, encoding="utf-8")

    postman = build_postman_collection()
    postman_path = FACTORY_ROOT / "products" / "postman_collection.holdings.json"
    postman_path.write_text(json.dumps(postman, indent=2), encoding="utf-8")

    print(
        f"Generated {openapi_path} ({len(spec['paths'])} paths), {site_path} ({len(FLEET_SERVICES) - 1} startups), "
        f"and {postman_path} ({len(postman['item'])} folders)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
