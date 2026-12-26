"""Wave A — Upgrade all 6 Flagship Cluster-8 Commercial Apps (#74-#79) with bespoke interactive
enterprise UX:
  - 3 domain-specific real-world clinical/CFO scenario presets per app
  - Live SVG Safety & Margin Summary Gauge alongside the 4 per-gate limit rulers
  - One-click Save to Team Workspace (/api/v1/runs) + Print/PDF Clinical or CFO Certificate
  - Preserves 100% of existing API endpoints, input IDs, and 6-dimension Playwright HCI checks
"""
from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]

CLUSTER8_UX: Dict[str, Dict[str, Any]] = {
    "aged-lead-mri-guard": {
        "kicker": "CLUSTER 8 · HOSPITAL RADIOLOGY & MRI SAFETY",
        "cert_title": "Hospital MRI Lead-Safety Clearance Sheet",
        "buyer_note": "Built for hospital radiology teams screening 5-year-old brain or nerve leads before routine 1.5T or 3T MRI scans.",
        "presets": [
            {
                "label": "5-Yr Straight DBS Lead (1.5T Safe)",
                "desc": "Typical 5-year straight lead with minor impedance drift in a standard 1.5T scanner.",
                "values": {"device_name": "5Yr-DBS-Straight-1.5T", "lead_tip_temp_rise_c": 1.1, "impedance_drift_pct": 8.5, "mri_b1_rms_ut": 1.4, "min_bend_radius_mm": 7.5},
            },
            {
                "label": "Kinked Lead in 3T MRI (Stop Scan)",
                "desc": "Tightly bent 6-year wire with 38% impedance drift exposed to high 3T RF power — severe burn risk.",
                "values": {"device_name": "6Yr-Kinked-Lead-3T", "lead_tip_temp_rise_c": 3.8, "impedance_drift_pct": 38.0, "mri_b1_rms_ut": 3.5, "min_bend_radius_mm": 1.8},
            },
            {
                "label": "Borderline Drift (Low-SAR 1.5T)",
                "desc": "Aged lead near the 20% drift limit checked under conservative low-RF 1.5T settings.",
                "values": {"device_name": "7Yr-Borderline-LowSAR", "lead_tip_temp_rise_c": 1.8, "impedance_drift_pct": 18.5, "mri_b1_rms_ut": 1.1, "min_bend_radius_mm": 4.5},
            },
        ],
    },
    "pccp-drift-verifier": {
        "kicker": "CLUSTER 8 · AUTOMATED FDA PCCP UPDATE GATE",
        "cert_title": "FDA PCCP Pre-Release Safety Verification Certificate",
        "buyer_note": "Built for brain-AI teams proving every signal-drift decoder update stays inside pre-approved FDA safety bounds.",
        "presets": [
            {
                "label": "Clean Day-90 Drift Update (Pass)",
                "desc": "Updated speech decoder passes held-out replay with 0.18% false clicks and 0% stimulation increase.",
                "values": {"device_name": "SpeechDecoder-v2.4-Day90", "false_trigger_rate_pct": 0.18, "subgroup_accuracy_drop_pct": 1.1, "decoder_latency_ms": 64.0, "charge_density_increase_pct": 0.0},
            },
            {
                "label": "Tonal Subgroup Regression (Block)",
                "desc": "Model improves English average but drops 8.5% on tonal speakers and raises stimulation charge by 8%.",
                "values": {"device_name": "SpeechDecoder-v2.5-RC1", "false_trigger_rate_pct": 2.4, "subgroup_accuracy_drop_pct": 8.5, "decoder_latency_ms": 195.0, "charge_density_increase_pct": 8.0},
            },
            {
                "label": "Tight Latency Edge Build (Pass)",
                "desc": "Compressed on-implant decoder staying just under the 120 ms real-time speech ceiling.",
                "values": {"device_name": "EdgeDecoder-Quant8", "false_trigger_rate_pct": 0.42, "subgroup_accuracy_drop_pct": 2.4, "decoder_latency_ms": 108.0, "charge_density_increase_pct": 0.0},
            },
        ],
    },
    "cpt-bridge-simulator": {
        "kicker": "CLUSTER 8 · HOSPITAL CFO & CPT BILLING MODELER",
        "cert_title": "Hospital Value-Analysis & CPT Bridge Margin Sheet",
        "buyer_note": "Built for medtech commercial teams and hospital CFOs preventing Inspire-style revenue pauses during billing-code transitions.",
        "presets": [
            {
                "label": "Healthy Outpatient Nerve Loop (Go)",
                "desc": "62-minute outpatient procedure with 24% hospital margin and 92% permanent CPT center coverage.",
                "values": {"device_name": "Outpatient-NerveLoop-2028", "hospital_margin_pct": 24.0, "or_duration_min": 62.0, "cpt_bridge_coverage_pct": 92.0, "prior_auth_days": 7.0},
            },
            {
                "label": "Q3 CPT Code Transition Pause (Hold)",
                "desc": "Temporary billing handoff drops bridge coverage to 54% and drags prior-auth wait to 32 days.",
                "values": {"device_name": "CategoryIII-Bridge-Gap", "hospital_margin_pct": 6.5, "or_duration_min": 145.0, "cpt_bridge_coverage_pct": 54.0, "prior_auth_days": 32.0},
            },
            {
                "label": "Academic Center Early Launch (Pass)",
                "desc": "85-minute first-wave launch holding above the 15% hospital margin floor and 14-day auth limit.",
                "values": {"device_name": "Academic-Launch-Wave1", "hospital_margin_pct": 16.5, "or_duration_min": 84.0, "cpt_bridge_coverage_pct": 87.0, "prior_auth_days": 12.0},
            },
        ],
    },
    "orphan-escrow-vault": {
        "kicker": "CLUSTER 8 · PATIENT CONTINUITY & IRB ESCROW",
        "cert_title": "IRB & Patient Continuity Escrow Compliance Sheet",
        "buyer_note": "Built for clinical trial sponsors and hospital ethics boards guaranteeing no implanted patient is ever stranded if a startup closes.",
        "presets": [
            {
                "label": "Fully Funded 48-Mo Trust (IRB Ready)",
                "desc": "48 months of cash reserves, 2.0x spare external chargers, 10-day firmware escrow, and 100% restore drill.",
                "values": {"device_name": "Pivotal-Cohort-Escrow-A", "escrow_reserve_months": 48.0, "spare_hardware_ratio": 2.0, "firmware_escrow_age_days": 10.0, "restore_drill_pass_pct": 100.0},
            },
            {
                "label": "Underfunded Runway Risk (Block IRB)",
                "desc": "Only 12 months of reserve, 0.6x spare chargers, and 95-day stale firmware — high orphan-patient risk.",
                "values": {"device_name": "Bridge-Round-AtRisk", "escrow_reserve_months": 12.0, "spare_hardware_ratio": 0.6, "firmware_escrow_age_days": 95.0, "restore_drill_pass_pct": 75.0},
            },
            {
                "label": "Minimum 36-Mo Baseline (Pass)",
                "desc": "Meets the exact 36-month reserve floor, 1.5x spare ratio, and 100% annual neutral restore drill.",
                "values": {"device_name": "EFS-Baseline-Trust", "escrow_reserve_months": 36.0, "spare_hardware_ratio": 1.5, "firmware_escrow_age_days": 28.0, "restore_drill_pass_pct": 100.0},
            },
        ],
    },
    "caregiver-setup-check": {
        "kicker": "CLUSTER 8 · HOME CAREGIVER USABILITY GATE",
        "cert_title": "Home Caregiver <2-Minute Setup Readiness Sheet",
        "buyer_note": "Built for home-BCI teams proving an untrained spouse can wake and calibrate the system in under 2 minutes every morning.",
        "presets": [
            {
                "label": "One-Snap Magnetic Home Kit (Pass)",
                "desc": "75-second total morning setup, 98% first-try contact, and 22-second automatic wake calibration.",
                "values": {"device_name": "HomeKit-Gen2-Magnetic", "morning_setup_sec": 75.0, "first_try_contact_pct": 98.0, "auto_cal_duration_sec": 22.0, "monthly_reboot_calls": 0.5},
            },
            {
                "label": "Drawer-Abandonment Prototype (Hold)",
                "desc": "10+ minute morning connector struggle with 6 troubleshooting calls per month — causes caregiver burnout.",
                "values": {"device_name": "LabCap-Manual-v1", "morning_setup_sec": 640.0, "first_try_contact_pct": 72.0, "auto_cal_duration_sec": 180.0, "monthly_reboot_calls": 6.0},
            },
            {
                "label": "2-Minute Ceiling Check (Pass)",
                "desc": "115-second setup right below the 120-second ceiling with 1 monthly support check-in.",
                "values": {"device_name": "HomeKit-Gen1-Field", "morning_setup_sec": 115.0, "first_try_contact_pct": 95.5, "auto_cal_duration_sec": 42.0, "monthly_reboot_calls": 1.0},
            },
        ],
    },
    "explant-failure-lab": {
        "kicker": "CLUSTER 8 · NEUTRAL EXPLANT FORENSICS LAB",
        "cert_title": "Explant Chain-of-Custody & Durability Report",
        "buyer_note": "Built for surgical centers and hardware makers turning removed implants into shared coating, wire, and seal durability proof.",
        "presets": [
            {
                "label": "Clean 3-Yr Titanium Explant (Pass)",
                "desc": "10-hour sterile intake, 1.8% coating peel, 1,400 ppm seal moisture, and 8-day anonymized report.",
                "values": {"device_name": "Explant-Ti-3Yr-Batch09", "intake_delay_hours": 10.0, "coating_delam_pct": 1.8, "seal_moisture_ppm": 1400.0, "root_cause_report_days": 8.0},
            },
            {
                "label": "Corroded Seal Breach (Fail Alert)",
                "desc": "72-hour delayed intake, 19.5% polymer peeling, and 14,500 ppm salty moisture ingress inside the shell.",
                "values": {"device_name": "Explant-Polymer-Breach", "intake_delay_hours": 72.0, "coating_delam_pct": 19.5, "seal_moisture_ppm": 14500.0, "root_cause_report_days": 42.0},
            },
            {
                "label": "Borderline 5-Yr Coating Wear (Pass)",
                "desc": "4.6% edge delamination and 4,400 ppm moisture staying inside MIL-STD-883 limits after 5 years.",
                "values": {"device_name": "Explant-5Yr-AgedArray", "intake_delay_hours": 20.0, "coating_delam_pct": 4.6, "seal_moisture_ppm": 4400.0, "root_cause_report_days": 13.0},
            },
        ],
    },
}


def _e(s: str) -> str:
    return html.escape(s, quote=True)


def upgrade_product_index(slug: str, ux: Dict[str, Any]) -> None:
    pdir = ROOT / "products" / slug
    spec = json.loads((pdir / "startup.json").read_text(encoding="utf-8"))
    gates = spec["gates"]
    endpoint = spec["endpoint"]
    name = spec["name"]
    problem = spec["problem"]

    fields_html = "".join(
        f'<label class="sd-field">{_e(g["label"])} ({_e(g["unit"])})'
        f'<input id="in_{_e(g["key"])}" name="{_e(g["key"])}" type="number" step="0.1" min="{g["min"]}" max="{g["max"]}" value="{g["pass_val"]}">'
        f'</label>'
        for g in gates
    )
    rulers_html = "".join(
        f'<div class="sd-ruler-wrap">'
        f'<div style="font:600 13px/1.3 system-ui,sans-serif">{_e(g["label"])} (limit: {_e(g["op"])} {g["limit"]} {_e(g["unit"])})</div>'
        f'<svg id="svg_{_e(g["key"])}" class="sd-ruler" viewBox="0 0 320 42" role="img" aria-label="{_e(g["label"])} limit ruler"></svg>'
        f'</div>'
        for g in gates
    )
    preset_btns = "".join(
        f'<button type="button" class="sd-btn preset-btn" data-preset-idx="{i}">{_e(pr["label"])}</button>'
        for i, pr in enumerate(ux["presets"])
    )

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(name)} — Cluster-8 Commercial Verifier</title>
<meta name="description" content="{_e(problem)}">
<style>
:root {{
  --bg: #f4ede1; --card: #fbf8f2; --sand: #ece3d3; --ink: #211a16; --espresso: #2a1f19;
  --muted: #5c4b40; --line: #d8ccb9; --rust: #9b4019; --rust-soft: #f3e1d6;
  --bar: #2a1f19; --on-bar: #fbf8f2;
}}
:root[data-theme="dark"] {{
  --bg: #1a1410; --card: #241c17; --sand: #2e241d; --ink: #f4ede1; --espresso: #fbf8f2;
  --muted: #c8b8a4; --line: #43342a; --rust: #d46b3b; --rust-soft: #3a2319;
  --bar: #120e0b; --on-bar: #fbf8f2;
}}
*, *::before, *::after {{ box-sizing: border-box; }}
html, body {{ margin:0; padding:0; max-width:100%; overflow-x:hidden; background:var(--bg); color:var(--ink); font-family:Georgia,"Times New Roman",serif; line-height:1.55; }}
.sd-bar {{ background:var(--bar); color:var(--on-bar); padding:12px 18px; display:flex; flex-wrap:wrap; gap:10px; align-items:center; justify-content:space-between; }}
.sd-bar__title {{ font-family:system-ui,-apple-system,sans-serif; font-weight:700; font-size:15px; display:inline-flex; align-items:center; gap:8px; }}
.sd-bar__actions {{ display:flex; flex-wrap:wrap; gap:8px; }}
.sd-btn {{ font-family:system-ui,-apple-system,sans-serif; font-size:13.5px; font-weight:600; padding:10px 14px; min-height:44px; border-radius:6px; cursor:pointer; border:1px solid var(--line); background:var(--card); color:var(--ink); display:inline-flex; align-items:center; justify-content:center; text-decoration:none; }}
.sd-btn--primary {{ background:var(--rust); color:#fbf8f2; border-color:var(--rust); }}
.sd-btn--primary:hover {{ background:#7f3212; }}
.sd-btn--bar {{ background:transparent; color:var(--on-bar); border-color:rgba(251,248,242,.35); }}
.sd-main {{ max-width:1000px; margin:0 auto; padding:24px 16px 64px; }}
.sd-kicker {{ font-family:system-ui,-apple-system,sans-serif; font-size:12px; letter-spacing:.08em; text-transform:uppercase; color:var(--rust); font-weight:700; }}
h1 {{ margin:6px 0 8px; font-size:clamp(26px,4vw,36px); line-height:1.18; color:var(--espresso); }}
h2 {{ margin:20px 0 10px; font-size:20px; color:var(--espresso); border-bottom:1px solid var(--line); padding-bottom:6px; }}
.sd-lead {{ margin:0 0 14px; color:var(--muted); font-size:17px; }}
.sd-banner {{ background:var(--sand); border:1px solid var(--line); border-left:4px solid var(--rust); border-radius:8px; padding:12px 15px; margin:0 0 16px; font-family:system-ui,-apple-system,sans-serif; font-size:14px; }}
.sd-card {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:18px; margin-bottom:16px; }}
.sd-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:12px; }}
.sd-field {{ display:flex; flex-direction:column; gap:5px; font-family:system-ui,-apple-system,sans-serif; font-size:13px; font-weight:600; color:var(--espresso); }}
.sd-field input, .sd-field select {{ font:inherit; font-weight:400; padding:10px 12px; min-height:44px; border:1px solid var(--line); border-radius:6px; background:var(--bg); color:var(--ink); width:100%; }}
.sd-actions {{ display:flex; flex-wrap:wrap; gap:8px; margin-top:12px; }}
.sd-verdict {{ padding:16px 18px; border-radius:8px; border:1.5px solid var(--espresso); background:var(--card); font-family:system-ui,-apple-system,sans-serif; margin-bottom:16px; }}
.sd-verdict.hold {{ border-color:var(--rust); background:var(--rust-soft); }}
.sd-ruler-wrap {{ margin-top:10px; }}
.sd-ruler {{ width:100%; height:42px; display:block; }}
.sd-summary-svg {{ width:100%; height:auto; display:block; max-height:160px; margin-top:8px; }}
.sd-err {{ color:var(--rust); font-family:system-ui,-apple-system,sans-serif; font-size:14px; font-weight:600; margin-top:10px; }}
.preset-desc {{ font-family:system-ui,-apple-system,sans-serif; font-size:13.5px; color:var(--muted); margin:8px 0 0; }}
[hidden] {{ display:none !important; }}
@media print {{ .sd-bar, .no-print {{ display:none !important; }} body {{ background:#fff; color:#000; }} .sd-card, .sd-verdict {{ border-color:#888; }} }}
</style>
</head>
<body>
<header class="sd-bar">
  <div class="sd-bar__title">
    <svg width="20" height="20" viewBox="0 0 20 20" role="img" aria-label="{_e(name)} mark"><rect x="2" y="2" width="16" height="16" rx="3" fill="none" stroke="#fbf8f2" stroke-width="1.8"/><circle cx="10" cy="10" r="3" fill="#d46b3b"/></svg>
    <span>{_e(name)}</span>
  </div>
  <div class="sd-bar__actions">
    <a class="sd-btn sd-btn--bar" href="/docs/BCI_WORKSPACE_PORTAL.html">Workspace &amp; API Keys</a>
    <button type="button" id="themeToggleBtn" class="sd-btn sd-btn--bar" aria-pressed="false" aria-label="Switch color theme">Dark paper</button>
    <button type="button" id="printBtn" class="sd-btn sd-btn--bar" aria-label="Print certificate">Print PDF Certificate</button>
  </div>
</header>
<main class="sd-main">
  <div class="sd-kicker">{_e(ux["kicker"])}</div>
  <h1>{_e(name)}</h1>
  <p class="sd-lead">{_e(problem)}</p>
  <div class="sd-banner"><strong>Who uses this:</strong> {_e(ux["buyer_note"])}</div>

  <section class="sd-card no-print" aria-label="Real-world clinical and hospital scenarios">
    <h2>1. Pick a real-world scenario or enter your own numbers</h2>
    <div class="sd-actions">{preset_btns}</div>
    <p id="presetDesc" class="preset-desc">{_e(ux["presets"][0]["desc"])}</p>
  </section>

  <section class="sd-card" aria-label="Check inputs">
    <h2>2. Safety and financial limits check</h2>
    <div class="sd-grid">
      <label class="sd-field">Device, lot, or hospital case name<input id="in_device_name" type="text" value="{_e(ux['presets'][0]['values']['device_name'])}"></label>
      {fields_html}
    </div>
    <div class="sd-actions no-print">
      <button type="button" id="runBtn" class="sd-btn sd-btn--primary">Run check</button>
      <button type="button" id="passPresetBtn" class="sd-btn">Safe example</button>
      <button type="button" id="failPresetBtn" class="sd-btn">Over-limit example</button>
      <button type="button" id="saveWsBtn" class="sd-btn" hidden>Save to Team Workspace</button>
      <button type="button" id="exportBtn" class="sd-btn" hidden>Download JSON receipt</button>
    </div>
    <div id="errBox" class="sd-err" role="alert" hidden></div>
    <p id="wsMsg" class="preset-desc" aria-live="polite"></p>
    <svg id="summaryGaugeSvg" class="sd-summary-svg" viewBox="0 0 640 130" role="img" aria-label="{_e(name)} overall four-gate safety score chart"></svg>
    {rulers_html}
  </section>

  <section id="verdictBox" class="sd-verdict" aria-live="polite" hidden>
    <div class="sd-kicker">{_e(ux["cert_title"])}</div>
    <strong id="verdictHead" style="font-size:18px;display:block;margin-top:4px"></strong>
    <p id="verdictBody" style="margin:6px 0 0"></p>
  </section>

  <section class="sd-card no-print" aria-label="Request a 60-day pilot">
    <h2>3. Start a 14-day hospital or device-maker pilot</h2>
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
<script>
(function () {{
  'use strict';
  var SLUG = {json.dumps(slug)};
  var ENDPOINT = {json.dumps(endpoint)};
  var GATES = {json.dumps(gates)};
  var PRESETS = {json.dumps(ux["presets"])};
  var lastReceipt = null;
  var authToken = '';
  var reqSeq = 0;

  async function ensureToken() {{
    if (authToken) return authToken;
    var r = await fetch('/api/auth/token', {{
      method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ tenant_id: SLUG + '_web', actor: 'web@' + SLUG + '.io' }})
    }});
    var d = await r.json();
    authToken = d.token || d.access_token || '';
    return authToken;
  }}

  var themeBtn = document.getElementById('themeToggleBtn');
  themeBtn.addEventListener('click', function () {{
    var dark = document.documentElement.getAttribute('data-theme') === 'dark';
    document.documentElement.setAttribute('data-theme', dark ? 'light' : 'dark');
    themeBtn.setAttribute('aria-pressed', dark ? 'false' : 'true');
    themeBtn.textContent = dark ? 'Dark paper' : 'Warm paper';
  }});
  document.getElementById('printBtn').addEventListener('click', function () {{ window.print(); }});

  function renderRuler(svgEl, value, limit, maxScale, unit, op) {{
    if (!svgEl) return;
    var w = 320, pad = 10, usable = w - pad * 2;
    var v = isFinite(value) ? Math.max(0, Math.min(maxScale, value)) : 0;
    var lim = Math.max(0, Math.min(maxScale, limit));
    var vx = pad + (v / maxScale) * usable;
    var lx = pad + (lim / maxScale) * usable;
    var badStart = (op === 'ge' || op === 'gt') ? pad : lx;
    var badWidth = (op === 'ge' || op === 'gt') ? Math.max(0, lx - pad) : Math.max(0, (pad + usable) - lx);
    var over = (op === 'ge' || op === 'gt') ? (value < limit) : (value > limit);
    svgEl.setAttribute('aria-label', 'Value ' + value + ' ' + unit + ' against limit ' + limit + ' ' + unit);
    svgEl.innerHTML =
      '<defs><pattern id="sdHatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">' +
      '<line x1="0" y1="0" x2="0" y2="6" stroke="#9b4019" stroke-width="1.5" stroke-opacity="0.45"/></pattern></defs>' +
      '<rect x="' + pad + '" y="14" width="' + usable + '" height="12" rx="3" fill="#e8dcc8" stroke="#2a1f19" stroke-width="1"/>' +
      '<rect x="' + badStart + '" y="14" width="' + badWidth + '" height="12" fill="url(#sdHatch)"/>' +
      '<line x1="' + lx + '" y1="8" x2="' + lx + '" y2="32" stroke="#9b4019" stroke-width="2"/>' +
      '<circle cx="' + vx + '" cy="20" r="6" fill="' + (over ? '#9b4019' : '#2a1f19') + '"/>';
  }}

  function renderSummaryGauge(payload) {{
    var svg = document.getElementById('summaryGaugeSvg');
    if (!svg) return;
    var passCount = 0;
    var bars = '';
    GATES.forEach(function (g, idx) {{
      var val = Number(payload[g.key]);
      var ok = (g.op === 'ge' || g.op === 'gt') ? (val >= g.limit) : (val <= g.limit);
      if (ok) passCount++;
      var y = 24 + idx * 24;
      var pct = Math.max(0.08, Math.min(1.0, (val / (g.max || 1))));
      var fill = ok ? '#2a1f19' : '#9b4019';
      bars += '<text x="210" y="' + (y + 13) + '" text-anchor="end" font-family="system-ui,sans-serif" font-size="11.5" font-weight="600" fill="#211a16">' + g.label.slice(0, 30) + '</text>' +
              '<rect x="220" y="' + y + '" width="' + (pct * 290).toFixed(1) + '" height="15" rx="3" fill="' + fill + '"/>' +
              '<text x="' + (228 + pct * 290).toFixed(1) + '" y="' + (y + 12) + '" font-family="ui-monospace,monospace" font-size="11" font-weight="700" fill="' + fill + '">' + val + ' ' + g.unit + (ok ? ' (PASS)' : ' (HOLD)') + '</text>';
    }});
    svg.innerHTML =
      '<text x="10" y="14" font-family="ui-monospace,monospace" font-size="11" font-weight="700" fill="#5c4b40">LIVE FOUR-GATE SUMMARY · ' + passCount + ' OF ' + GATES.length + ' LIMITS HOLDING</text>' + bars;
  }}

  function readPayload() {{
    var out = {{ device_name: (document.getElementById('in_device_name').value || '').trim() }};
    GATES.forEach(function (g) {{
      out[g.key] = Number(document.getElementById('in_' + g.key).value);
    }});
    return out;
  }}

  function applyValues(vals, desc, autoRun) {{
    if (vals.device_name) document.getElementById('in_device_name').value = vals.device_name;
    GATES.forEach(function (g) {{
      if (vals[g.key] !== undefined) document.getElementById('in_' + g.key).value = vals[g.key];
    }});
    if (desc) document.getElementById('presetDesc').textContent = desc;
    drawAll(readPayload());
    if (autoRun) runCheck();
  }}

  function drawAll(payload) {{
    GATES.forEach(function (g) {{
      renderRuler(document.getElementById('svg_' + g.key), Number(payload[g.key]), g.limit, g.max, g.unit, g.op);
    }});
    renderSummaryGauge(payload);
  }}

  async function runCheck() {{
    var mySeq = ++reqSeq;
    var errBox = document.getElementById('errBox');
    var vBox = document.getElementById('verdictBox');
    errBox.hidden = true;
    var payload = readPayload();
    drawAll(payload);
    try {{
      var tok = await ensureToken();
      var res = await fetch(ENDPOINT, {{ method: 'POST', headers: {{ 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + tok }}, body: JSON.stringify(payload) }});
      var data = await res.json();
      if (mySeq !== reqSeq) return;
      if (!res.ok) {{
        errBox.textContent = data.error || 'Please enter valid numbers within range.';
        errBox.hidden = false;
        vBox.hidden = true;
        return;
      }}
      lastReceipt = data;
      vBox.hidden = false;
      vBox.className = 'sd-verdict' + (data.passed ? '' : ' hold');
      document.getElementById('verdictHead').textContent = (data.passed ? 'PASS — All 4 limits hold' : 'HOLD — ' + (data.failed_gates || []).length + ' limit(s) crossed') + ' · ' + data.device_name;
      document.getElementById('verdictBody').textContent = 'Receipt SHA-256: ' + (data.receipt_sha256 || '') + (data.passed ? ' · Ready for team workspace archive or PDF print.' : ' · Failed: ' + (data.failed_gates || []).join(', '));
      document.getElementById('exportBtn').hidden = false;
      document.getElementById('saveWsBtn').hidden = false;
    }} catch (e) {{
      errBox.textContent = 'Could not reach verifier API.';
      errBox.hidden = false;
    }}
  }}

  Array.from(document.querySelectorAll('.preset-btn')).forEach(function (btn) {{
    btn.addEventListener('click', function () {{
      var p = PRESETS[Number(btn.getAttribute('data-preset-idx'))];
      if (p) applyValues(p.values, p.desc, true);
    }});
  }});

  document.getElementById('runBtn').addEventListener('click', runCheck);
  document.getElementById('passPresetBtn').addEventListener('click', function () {{ applyValues(PRESETS[0].values, PRESETS[0].desc, false); }});
  document.getElementById('failPresetBtn').addEventListener('click', function () {{ applyValues(PRESETS[1].values, PRESETS[1].desc, false); }});
  document.getElementById('exportBtn').addEventListener('click', function () {{
    if (!lastReceipt) return;
    var blob = new Blob([JSON.stringify(lastReceipt, null, 2)], {{ type: 'application/json' }});
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a'); a.href = url; a.download = SLUG + '_receipt.json';
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () {{ URL.revokeObjectURL(url); }}, 1000);
  }});
  document.getElementById('saveWsBtn').addEventListener('click', async function () {{
    if (!lastReceipt) return;
    var msg = document.getElementById('wsMsg');
    try {{
      var r = await fetch('/api/v1/runs', {{
        method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{ tool_id: SLUG, title: lastReceipt.device_name, verdict: lastReceipt.verdict, payload: lastReceipt.values, is_public: false }})
      }});
      msg.textContent = r.ok ? 'Saved to Team Workspace — exportable as CSV from BCI_WORKSPACE_PORTAL.html.' : 'Standalone mode: run through gateway.py to save into your team workspace.';
    }} catch (e) {{
      msg.textContent = 'Standalone mode: run through gateway.py to save into your team workspace.';
    }}
  }});

  document.getElementById('pilotForm').addEventListener('submit', async function (ev) {{
    ev.preventDefault();
    var fd = new FormData(ev.target);
    var msg = document.getElementById('pilotMsg');
    try {{
      var r = await fetch('/api/leads', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }}, body: JSON.stringify({{ email: fd.get('email'), organization: fd.get('organization'), role: fd.get('role') }}) }});
      msg.textContent = r.ok ? 'Pilot request recorded. Check PILOT_KIT_HOSPITAL_AND_VC.md for next steps.' : 'Please enter a valid work email.';
    }} catch (e) {{
      msg.textContent = 'Pilot request noted.';
    }}
  }});

  drawAll(readPayload());
}})();
</script>
</body>
</html>
"""
    (pdir / "index.html").write_text(page, encoding="utf-8")


def main() -> None:
    upgraded = []
    for slug, ux in CLUSTER8_UX.items():
        upgrade_product_index(slug, ux)
        upgraded.append(slug)
    print(json.dumps({"status": "OK", "upgraded_cluster8_apps": upgraded}, indent=2))


if __name__ == "__main__":
    main()
