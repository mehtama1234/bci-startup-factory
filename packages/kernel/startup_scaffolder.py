"""Declarative One-Command Startup Scaffolder for the NeuroForge BCI Startup Factory.

Generates a complete, runnable, hardened, House-styled startup from a single `startup.json` spec:
  - startup.json (single source of truth)
  - server.py (powered by packages.kernel.validation + products._shared_saas)
  - index.html (House Design Style, SVG limit rulers, presets, theme/print/export, pilot form)
  - README.md, openapi.json, llms.txt, Dockerfile
  - tests/test_<slug>_full_suite.py (powered by packages.bci_qa.full_suite_harness)
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[2]
UX_KIT_DIR = ROOT / "packages" / "ux-kit"


def default_startup_spec(slug: str, name: str, problem: str = "") -> Dict[str, Any]:
    clean_slug = re.sub(r"[^a-z0-9-]+", "-", slug.strip().lower()).strip("-")
    if not clean_slug or len(clean_slug) < 3:
        raise ValueError("slug must be at least 3 lowercase letters/numbers/hyphens")
    clean_name = name.strip() or clean_slug.replace("-", " ").title()
    clean_problem = problem.strip() or (
        f"Teams building {clean_name} check safety and performance limits by hand in spreadsheets and catch limit failures too late."
    )
    return {
        "schema_version": "1.0",
        "slug": clean_slug,
        "name": clean_name,
        "problem": clean_problem,
        "endpoint": f"/api/{clean_slug.replace('-', '_')}/verify",
        "port": 8499,
        "gates": [
            {
                "key": "temp_rise_c",
                "label": "Peak temperature rise",
                "op": "le",
                "limit": 2.0,
                "min": 0.0,
                "max": 10.0,
                "unit": "C",
                "pass_val": 1.1,
                "fail_val": 3.4,
            },
            {
                "key": "latency_ms",
                "label": "End-to-end delay",
                "op": "le",
                "limit": 40.0,
                "min": 0.1,
                "max": 500.0,
                "unit": "ms",
                "pass_val": 18.0,
                "fail_val": 75.0,
            },
            {
                "key": "retention_pct",
                "label": "12-month retention",
                "op": "ge",
                "limit": 85.0,
                "min": 0.0,
                "max": 100.0,
                "unit": "%",
                "pass_val": 93.0,
                "fail_val": 71.0,
            },
        ],
    }


def scaffold_startup(spec: Dict[str, Any], target_dir: Path, test_file_path: Path) -> Dict[str, str]:
    slug = spec["slug"]
    name = spec["name"]
    problem = spec["problem"]
    endpoint = spec["endpoint"]
    port = int(spec.get("port", 8499))
    gates: List[Dict[str, Any]] = spec["gates"]

    target_dir.mkdir(parents=True, exist_ok=True)
    test_file_path.parent.mkdir(parents=True, exist_ok=True)

    # 1. startup.json
    spec_path = target_dir / "startup.json"
    spec_path.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")

    # 2. server.py (uses shared validation.py + _shared_saas.py)
    server_src = f'''"""Standalone hardened server for {name} ({slug}) — generated from startup.json."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

APP_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = Path({json.dumps(str(ROOT))})
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.kernel.validation import (
    GateRule,
    ValidationError,
    enforce_json_object,
    evaluate_gates,
    parse_clean_text,
    parse_finite_float,
)
from products._shared_saas import build_standalone_product_server

SPEC = json.loads((APP_DIR / "startup.json").read_text(encoding="utf-8"))
GATE_RULES: List[GateRule] = [
    GateRule(key=g["key"], label=g["label"], op=g["op"], limit=float(g["limit"]), unit=g.get("unit", ""))
    for g in SPEC["gates"]
]
PRICING_TIERS = [
    {{"id": "pilot", "name": "60-Day Pilot", "price_usd_mo": 1500, "checks_mo": 500}},
    {{"id": "site", "name": "Site License", "price_usd_mo": 4500, "checks_mo": 5000}},
]


def evaluate_payload(body: Any) -> Tuple[int, Dict[str, Any]]:
    if not isinstance(body, dict):
        return 400, {{"ok": False, "error": "invalid_json_object"}}
    try:
        device_name = parse_clean_text(body, "device_name", min_len=1, max_len=80, default="{name} Unit-1")
        parsed_vals: Dict[str, Any] = {{}}
        for g in SPEC["gates"]:
            parsed_vals[g["key"]] = parse_finite_float(
                body,
                g["key"],
                min_val=float(g["min"]),
                max_val=float(g["max"]),
                default=float(g["pass_val"]),
                strict_positive=(float(g["min"]) > 0.0),
            )
    except ValidationError as exc:
        return 400, {{"ok": False, "error": exc.code, "detail": exc.message}}

    verdict = evaluate_gates(parsed_vals, GATE_RULES)
    receipt_src = json.dumps({{"slug": SPEC["slug"], "device_name": device_name, "values": parsed_vals, "verdict": verdict}}, sort_keys=True)
    receipt_sha256 = hashlib.sha256(receipt_src.encode("utf-8")).hexdigest()
    return 200, {{
        "ok": True,
        "slug": SPEC["slug"],
        "device_name": device_name,
        "values": parsed_vals,
        **verdict,
        "receipt_sha256": receipt_sha256,
    }}


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: Any) -> Optional[Tuple[int, Dict[str, Any]]]:
    if method == "POST" and path == SPEC["endpoint"]:
        status, res = evaluate_payload(body)
        if status == 200:
            tid, actor = str(claims["tenant_id"]), str(claims["sub"])
            proj = store.create_project(tid, actor, str(res["device_name"]), SPEC["slug"], SPEC["name"], 64)
            rec = store.record_run(tid, proj["project_id"], actor, SPEC["slug"], body, res)
            store.record_usage(tid, actor, SPEC["slug"], 1)
            res["project_id"] = proj["project_id"]
            res["run_id"] = rec["run_id"]
            res["receipt_sha256"] = rec["receipt_sha256"]
        return status, res
    return None


def build_server(host: str = "0.0.0.0", port: int = {port}, data_dir: Optional[Path] = None):
    srv = build_standalone_product_server(
        product_slug=SPEC["slug"],
        product_name=SPEC["name"],
        pricing_tiers=PRICING_TIERS,
        ui_html_path=APP_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    orig_cls = srv.RequestHandlerClass

    class _StrictHandler(orig_cls):
        def do_POST(self) -> None:  # type: ignore[override]
            clen_raw = self.headers.get("Content-Length", "0") or "0"
            try:
                clen = int(clen_raw)
                if clen < 0:
                    raise ValueError("negative")
            except ValueError:
                self._send_json(400, {{"ok": False, "error": "invalid_content_length"}}, "req_bad_len")
                return
            if clen > 1_048_576:
                self._send_json(413, {{"ok": False, "error": "payload_too_large"}}, "req_too_big")
                return
            raw = self.rfile.read(clen) if clen > 0 else b""
            if raw:
                try:
                    enforce_json_object(raw)
                except ValidationError as exc:
                    self._send_json(400, {{"ok": False, "error": exc.code}}, "req_bad_json")
                    return
            import io
            self.rfile = io.BytesIO(raw)
            super().do_POST()

    srv.RequestHandlerClass = _StrictHandler
    srv.request_queue_size = 128
    srv.socket.listen(128)
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", str({port})))
    server = build_server(port=p)
    print(f"{{SPEC['name']}} listening on http://127.0.0.1:{{p}}")
    server.serve_forever()
'''
    (target_dir / "server.py").write_text(server_src, encoding="utf-8")

    # 3. index.html (House Design Style powered by shared UX kit)
    shell_css = (UX_KIT_DIR / "startup_shell.css").read_text(encoding="utf-8")
    shell_js = (UX_KIT_DIR / "startup_shell.js").read_text(encoding="utf-8")
    fields_html = []
    rulers_html = []
    for g in gates:
        fields_html.append(
            f'<label class="sd-field">{html.escape(g["label"])} ({html.escape(g["unit"])})'
            f'<input id="in_{g["key"]}" name="{g["key"]}" type="number" step="0.1" min="{g["min"]}" max="{g["max"]}" value="{g["pass_val"]}"></label>'
        )
        rulers_html.append(
            f'<div class="sd-ruler-wrap"><div style="font:600 13px/1.3 system-ui,sans-serif">{html.escape(g["label"])} (limit: {g["op"]} {g["limit"]} {html.escape(g["unit"])})</div>'
            f'<svg id="svg_{g["key"]}" class="sd-ruler" viewBox="0 0 320 42" role="img" aria-label="{html.escape(g["label"])} limit ruler"></svg></div>'
        )

    index_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(name)}</title>
<meta name="description" content="{html.escape(problem)}">
<style>{shell_css}</style>
</head>
<body>
<header class="sd-bar">
  <div class="sd-bar__title">
    <svg width="20" height="20" viewBox="0 0 20 20" role="img" aria-label="{html.escape(name)} mark"><rect x="2" y="2" width="16" height="16" rx="3" fill="none" stroke="#fbf8f2" stroke-width="1.8"/><circle cx="10" cy="10" r="3" fill="#d46b3b"/></svg>
    <span>{html.escape(name)}</span>
  </div>
  <div class="sd-bar__actions">
    <button type="button" id="themeToggleBtn" class="sd-btn sd-btn--bar" aria-pressed="false" aria-label="Switch color theme">Dark paper</button>
    <button type="button" id="printBtn" class="sd-btn sd-btn--bar" aria-label="Print report">Print</button>
  </div>
</header>
<main class="sd-main">
  <div class="sd-kicker">{html.escape(slug)}</div>
  <h1>{html.escape(name)}</h1>
  <p class="sd-lead">{html.escape(problem)}</p>

  <section class="sd-card" aria-label="Check inputs">
    <h2>1. Enter numbers and run check</h2>
    <div class="sd-grid">
      <label class="sd-field">Device or unit name<input id="in_device_name" type="text" value="{html.escape(name)} Unit-1"></label>
      {"".join(fields_html)}
    </div>
    <div class="sd-actions">
      <button type="button" id="runBtn" class="sd-btn sd-btn--primary">Run check</button>
      <button type="button" id="passPresetBtn" class="sd-btn">Safe example</button>
      <button type="button" id="failPresetBtn" class="sd-btn">Over-limit example</button>
      <button type="button" id="exportBtn" class="sd-btn" hidden>Download JSON receipt</button>
    </div>
    <div id="errBox" class="sd-err" role="alert" hidden></div>
    {"".join(rulers_html)}
  </section>

  <section id="verdictBox" class="sd-verdict" aria-live="polite" hidden>
    <strong id="verdictHead"></strong>
    <p id="verdictBody" style="margin:6px 0 0"></p>
  </section>

  <section class="sd-card no-print" aria-label="Request a 60-day pilot">
    <h2>2. Request a 60-day pilot</h2>
    <form id="pilotForm" class="sd-grid" novalidate>
      <label class="sd-field">Work email<input type="email" name="email" required placeholder="name@organization.org"></label>
      <label class="sd-field">Organization<input type="text" name="organization" placeholder="Hospital or company"></label>
      <label class="sd-field">Role
        <select name="role"><option value="engineer">Engineer</option><option value="clinician">Clinician</option><option value="founder">Founder</option><option value="investor">Investor</option></select>
      </label>
      <div class="sd-field" style="justify-content:flex-end"><button type="submit" class="sd-btn sd-btn--primary">Request pilot</button></div>
    </form>
    <p id="pilotMsg" aria-live="polite" style="margin:8px 0 0;font-family:system-ui,sans-serif;font-size:14px"></p>
  </section>
</main>
<script>{shell_js}</script>
<script>
(function(){{
  var SPEC = {json.dumps(spec)};
  var token = "";
  var lastReceipt = null;
  NeuroForgeShell.initThemeToggle("themeToggleBtn");
  NeuroForgeShell.wirePilotForm("pilotForm", "pilotMsg", SPEC.slug);
  document.getElementById("printBtn").addEventListener("click", function(){{ window.print(); }});

  function drawAll() {{
    SPEC.gates.forEach(function(g){{
      var v = parseFloat(document.getElementById("in_" + g.key).value);
      NeuroForgeShell.renderLimitRulerSvg(document.getElementById("svg_" + g.key), v, g.limit, g.max, g.unit, g.op);
    }});
  }}
  SPEC.gates.forEach(function(g){{ document.getElementById("in_" + g.key).addEventListener("input", drawAll); }});
  drawAll();

  function setPreset(useFail) {{
    SPEC.gates.forEach(function(g){{
      document.getElementById("in_" + g.key).value = useFail ? g.fail_val : g.pass_val;
    }});
    drawAll();
  }}
  document.getElementById("passPresetBtn").addEventListener("click", function(){{ setPreset(false); }});
  document.getElementById("failPresetBtn").addEventListener("click", function(){{ setPreset(true); }});
  document.getElementById("exportBtn").addEventListener("click", function(){{
    if(lastReceipt) NeuroForgeShell.downloadJsonReceipt(SPEC.slug, lastReceipt);
  }});

  function ensureToken() {{
    if(token) return Promise.resolve(token);
    return fetch("/api/auth/token", {{ method:"POST", headers:{{"Content-Type":"application/json"}}, body: JSON.stringify({{tenant_id: SPEC.slug + "_web", actor: "web@" + SPEC.slug + ".io"}}) }})
      .then(function(r){{ return r.json(); }})
      .then(function(d){{ token = d.token || d.access_token || ""; return token; }});
  }}

  document.getElementById("runBtn").addEventListener("click", function(){{
    var errBox = document.getElementById("errBox");
    var vBox = document.getElementById("verdictBox");
    errBox.hidden = true;
    var payload = {{ device_name: document.getElementById("in_device_name").value.trim() }};
    for(var i = 0; i < SPEC.gates.length; i++){{
      var g = SPEC.gates[i];
      var val = parseFloat(document.getElementById("in_" + g.key).value);
      if(!isFinite(val)){{ errBox.textContent = "Enter a valid number for " + g.label + "."; errBox.hidden = false; return; }}
      payload[g.key] = val;
    }}
    ensureToken().then(function(tok){{
      return fetch(SPEC.endpoint, {{ method:"POST", headers:{{"Content-Type":"application/json","Authorization":"Bearer " + tok}}, body: JSON.stringify(payload) }});
    }}).then(function(r){{ return r.json().then(function(d){{ return {{ok:r.ok, data:d}}; }}); }})
    .then(function(res){{
      if(!res.ok){{ errBox.textContent = "Check rejected: " + (res.data.error || "invalid input"); errBox.hidden = false; return; }}
      lastReceipt = res.data;
      vBox.hidden = false;
      vBox.className = "sd-verdict" + (res.data.passed ? "" : " hold");
      document.getElementById("verdictHead").textContent = res.data.passed ? "PASS — all limits met" : "HOLD — limit exceeded (" + res.data.failed_gates.join(", ") + ")";
      document.getElementById("verdictBody").textContent = "Signed receipt SHA-256: " + res.data.receipt_sha256;
      document.getElementById("exportBtn").hidden = false;
    }});
  }});
}})();
</script>
</body>
</html>
"""
    (target_dir / "index.html").write_text(index_html, encoding="utf-8")

    # 4. openapi.json, llms.txt, README.md, Dockerfile
    openapi = {
        "openapi": "3.1.0",
        "info": {"title": name, "version": "4.0.0", "description": problem, "x-startup-slug": slug},
        "paths": {
            "/api/healthz": {"get": {"summary": "Health check", "responses": {"200": {"description": "OK"}}}},
            endpoint: {"post": {"summary": f"Run {name} verification check", "responses": {"200": {"description": "Signed verdict"}, "400": {"description": "Validation error"}}}},
            "/api/leads": {"post": {"summary": "Submit pilot request", "responses": {"201": {"description": "Recorded"}}}},
        },
    }
    (target_dir / "openapi.json").write_text(json.dumps(openapi, indent=2) + "\n", encoding="utf-8")
    (target_dir / "llms.txt").write_text(
        f"# {name} ({slug})\n\n> {problem}\n\n- OpenAPI: /openapi.json\n- Verify endpoint: POST {endpoint}\n- Pilot intake: POST /api/leads\n",
        encoding="utf-8",
    )
    (target_dir / "README.md").write_text(
        f"# {name}\n\n{problem}\n\n## Run\n```bash\npython {target_dir.name}/server.py\n```\n",
        encoding="utf-8",
    )
    (target_dir / "Dockerfile").write_text(
        f"FROM python:3.12-slim\nWORKDIR /app\nCOPY . /app\nEXPOSE {port}\nCMD [\"python\", \"server.py\"]\n",
        encoding="utf-8",
    )

    # 5. Generated 6-Dimension QA Suite (~45 lines powered by full_suite_harness.py!)
    pass_payload = {"device_name": f"{name} Safe", **{g["key"]: g["pass_val"] for g in gates}}
    fail_payload = {"device_name": f"{name} OverLimit", **{g["key"]: g["fail_val"] for g in gates}}
    g0 = gates[0]
    g1 = gates[1] if len(gates) > 1 else gates[0]
    g2 = gates[2] if len(gates) > 2 else gates[0]

    test_src = f'''"""Auto-generated 6-Dimension + OWASP QA Suite for {name} ({slug})."""
from __future__ import annotations

import importlib.util
import json
import random
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

FACTORY_ROOT = Path({json.dumps(str(ROOT))})
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_qa.full_suite_harness import MutantSpec, run_full_6dim_suite
from packages.kernel.validation import GateRule, evaluate_gates

spec_loader = importlib.util.spec_from_file_location("mod_{slug.replace('-', '_')}", {json.dumps(str(target_dir / "server.py"))})
assert spec_loader and spec_loader.loader
srv_mod = importlib.util.module_from_spec(spec_loader)
sys.modules[spec_loader.name] = srv_mod
spec_loader.loader.exec_module(srv_mod)

PASS_PAYLOAD = {json.dumps(pass_payload)}
FAIL_PAYLOAD = {json.dumps(fail_payload)}


def _fuzz_gen(rng: random.Random, idx: int) -> Tuple[Dict[str, Any], bool]:
    if idx < 48:
        p: Dict[str, Any] = {{"device_name": f"Unit-{{idx}}"}}
        for g in srv_mod.SPEC["gates"]:
            p[g["key"]] = round(rng.uniform(float(g["min"]), float(g["max"])), 3)
        return p, True
    bad_cases = [
        {{**PASS_PAYLOAD, {json.dumps(g0["key"])}: True}},
        {{**PASS_PAYLOAD, {json.dumps(g0["key"])}: -5.0}},
        {{**PASS_PAYLOAD, {json.dumps(g1["key"])}: "not_a_number"}},
        {{**PASS_PAYLOAD, "device_name": "bad\\r\\ninject"}},
    ]
    return bad_cases[idx % len(bad_cases)], False


def _mutants():
    g0_key, g0_lim = {json.dumps(g0["key"])}, {float(g0["limit"])}
    g1_key, g1_lim = {json.dumps(g1["key"])}, {float(g1["limit"])}
    g2_key, g2_lim = {json.dumps(g2["key"])}, {float(g2["limit"])}
    return [
        MutantSpec("M1_always_pass", lambda b: (200, {{"passed": True}}), FAIL_PAYLOAD, 200, False),
        MutantSpec("M2_relax_gate0", lambda b: (200, evaluate_gates(b, [GateRule(g0_key, "g0", "le", g0_lim * 100.0)])), FAIL_PAYLOAD, 200, False),
        MutantSpec("M3_relax_gate1", lambda b: (200, evaluate_gates(b, [GateRule(g1_key, "g1", "le", g1_lim * 100.0)])), FAIL_PAYLOAD, 200, False),
        MutantSpec("M4_relax_gate2", lambda b: (200, evaluate_gates(b, [GateRule(g2_key, "g2", "ge", 0.0)])), FAIL_PAYLOAD, 200, False),
        MutantSpec("M5_allow_bool", lambda b: (200, {{"passed": True}}), {{**PASS_PAYLOAD, g0_key: True}}, 400, None),
        MutantSpec("M6_allow_negative", lambda b: (200, {{"passed": True}}), {{**PASS_PAYLOAD, g0_key: -1.0}}, 400, None),
    ]


def main() -> None:
    report = run_full_6dim_suite(
        slug=srv_mod.SPEC["slug"],
        build_server_fn=srv_mod.build_server,
        endpoint=srv_mod.SPEC["endpoint"],
        pass_payload=PASS_PAYLOAD,
        fail_payload=FAIL_PAYLOAD,
        fuzz_generator=_fuzz_gen,
        mutants=_mutants(),
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
'''
    test_file_path.write_text(test_src, encoding="utf-8")

    return {
        "spec": str(spec_path),
        "server": str(target_dir / "server.py"),
        "ui": str(target_dir / "index.html"),
        "openapi": str(target_dir / "openapi.json"),
        "llms": str(target_dir / "llms.txt"),
        "readme": str(target_dir / "README.md"),
        "dockerfile": str(target_dir / "Dockerfile"),
        "test_suite": str(test_file_path),
    }
