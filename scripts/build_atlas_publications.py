"""Generate the first-principles, plain-English 7-Layer BCI White Paper and Executive Deck Suite.

Reads all 8 canonical atlas_data/*.json files and generates:
  1. docs/BCI_ATLAS_WHITEPAPER.html       (8-chapter monograph, print-to-PDF ready)
  2. docs/decks/index.html                (Directory of White Paper + 3 Master Decks + 15 Startup Decks)
  3. docs/decks/studio-investor-deck.html (12-slide Studio / Fund Investor Deck)
  4. docs/decks/hospital-acquirer-deck.html (10-slide Hospital & Medtech Acquirer Deck)
  5. docs/decks/technical-regulatory-deck.html (10-slide Technical & Regulatory Diligence Deck)
  6. docs/decks/<slug>.html               (15 auto-generated 8-slide per-startup deal decks)

Writing rules enforced by construction and tested by verify_bci_atlas.py:
  - Simple everyday words, first-principles explanations, zero buzzwords, zero clichés.
  - Calm archival paper palette (docs/sd-kit/ v0.5.0) + native research-dark Warm Dark toggle.
  - Zero green colors anywhere.
  - Explicit Truth-in-Evidence provenance boundaries on every document.
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
import honest_labels as H  # noqa: E402

FACTORY_ROOT = Path(__file__).resolve().parents[1]
ATLAS_DIR = FACTORY_ROOT / "atlas_data"
DOCS_DIR = FACTORY_ROOT / "docs"
DECKS_DIR = DOCS_DIR / "decks"


def _load(name: str) -> Dict[str, Any]:
    return json.loads((ATLAS_DIR / name).read_text(encoding="utf-8"))


def _esc(val: Any) -> str:
    return html.escape(str(val if val is not None else ""))


def _shared_head(title: str, sd_prefix: str, extra_css: str = "") -> str:
    return f"""<!doctype html>
<html lang="en" data-theme="research-light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{_esc(title)}</title>
  <link rel="stylesheet" href="{sd_prefix}sd-kit/tokens.css" />
  <link rel="stylesheet" href="{sd_prefix}kit/tokens.css" />
  <link rel="stylesheet" href="{sd_prefix}sd-kit/kit-bridge-sd.css" />
  <link rel="stylesheet" href="{sd_prefix}sd-kit/fonts.css" />
  <link rel="stylesheet" href="{sd_prefix}sd-kit/signal-desk-ui.css" />
  <link rel="stylesheet" href="{sd_prefix}sd-kit/bci-sense-board.css" />
  <script src="{sd_prefix}sd-kit/sense-cmdk.js" defer></script>
  <script>
    (function () {{
      try {{
        var saved = localStorage.getItem("sd_theme");
        document.documentElement.setAttribute("data-theme", saved === "research-dark" ? "research-dark" : "research-light");
      }} catch (_) {{}}
    }})();
  </script>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    html, body {{
      margin: 0; padding: 0; max-width: 100%; overflow-x: clip;
      background: var(--page); color: var(--ink);
      font-family: var(--font-body); font-size: 16px; line-height: 1.6;
    }}
    .pub-top {{
      position: sticky; top: 0; z-index: 40;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
      padding: 10px 18px; background: var(--espresso); color: var(--on-espresso);
      border-bottom: 1px solid var(--band-line); font-family: var(--font-label);
    }}
    .pub-top a {{ color: var(--peach); text-decoration: none; font-weight: 600; font-size: 13.5px; margin-right: 12px; }}
    .pub-top a:hover {{ text-decoration: underline; }}
    .pub-btn {{
      min-height: 36px; padding: 6px 12px; border-radius: 4px;
      border: 1px solid var(--band-accent); background: transparent; color: var(--peach);
      font-family: var(--font-mono); font-size: 12.5px; font-weight: 600; cursor: pointer;
    }}
    .pub-btn:hover {{ background: var(--paper); color: var(--ink); }}
    .pub-badge {{
      display: inline-block; padding: 2px 9px; border-radius: 999px;
      border: 1px solid var(--line-strong); background: var(--sand); color: var(--ink);
      font-family: var(--font-mono); font-size: 11.5px; font-weight: 600; margin: 0 6px 4px 0;
    }}
    .pub-badge--rust {{ background: var(--rust); color: var(--on-rust); border-color: var(--rust); }}
    .pub-badge--espresso {{ background: var(--espresso); color: var(--on-espresso); border-color: var(--espresso); }}
    .pub-notice {{
      padding: 12px 14px; border: 1.5px dashed var(--control-border);
      background: var(--sand); border-radius: var(--radius-inner); font-size: 13.5px;
    }}
    table.pub-table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
    table.pub-table th, table.pub-table td {{
      text-align: left; vertical-align: top; padding: 9px 10px; border-bottom: 1px solid var(--line);
    }}
    table.pub-table th {{
      font-family: var(--font-label); font-size: 12px; text-transform: uppercase;
      letter-spacing: 0.04em; background: var(--sand); color: var(--ink);
    }}
    .pub-table-wrap {{ overflow-x: auto; border: 1px solid var(--line); border-radius: var(--radius-inner); background: var(--paper); }}
    .pub-grid-2 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }}
    .pub-grid-3 {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }}
    .pub-box {{
      background: var(--sand); border: 1px solid var(--line);
      border-radius: var(--radius-inner); padding: 14px 16px;
    }}
    .pub-box h3, .pub-box h4 {{ margin: 0 0 6px; font-family: var(--font-display); font-size: 17px; }}
    .pub-box p, .pub-box ul {{ margin: 0; font-size: 14.5px; }}
    .pub-box ul {{ padding-left: 18px; }}
    @media (max-width: 820px) {{ .pub-grid-2, .pub-grid-3 {{ grid-template-columns: 1fr; }} }}
    @media print {{
      .no-print {{ display: none !important; }}
      html, body {{ background: #ffffff !important; color: #14100d !important; font-size: 10.5pt; }}
      .pub-box, .wp-chapter, .slide {{ break-inside: avoid; page-break-inside: avoid; border-color: #3a2e26 !important; }}
    }}
    {extra_css}
  </style>
</head>"""


def _theme_script() -> str:
    return """<script>
  (function () {
    var btn = document.getElementById("pubThemeBtn");
    function sync() {
      var dark = document.documentElement.getAttribute("data-theme") === "research-dark";
      if (btn) btn.textContent = dark ? "Paper light" : "Warm dark";
    }
    if (btn) {
      btn.addEventListener("click", function () {
        var next = document.documentElement.getAttribute("data-theme") === "research-dark" ? "research-light" : "research-dark";
        document.documentElement.setAttribute("data-theme", next);
        try { localStorage.setItem("sd_theme", next); } catch (_) {}
        sync();
      });
    }
    sync();
  })();
</script>"""


def _whitepaper_script() -> str:
    return """<script>
  (function () {
    var bar = document.getElementById("wp-progress");
    window.addEventListener("scroll", function () {
      if (!bar) return;
      var h = document.documentElement.scrollHeight - window.innerHeight;
      bar.style.width = (h > 0 ? Math.min(100, Math.max(0, (window.scrollY / h) * 100)) : 0).toFixed(1) + "%";
    }, { passive: true });

    var sl = document.getElementById("wp-heat-slider");
    var box = document.getElementById("wp-thermal-sim");
    var mwEl = document.getElementById("wp-heat-mw");
    var vEl = document.getElementById("wp-heat-verdict");
    var nEl = document.getElementById("wp-heat-note");
    function updateHeat() {
      if (!sl) return;
      var mw = Number(sl.value) || 28;
      var dt = mw * 0.033;
      var fail = dt > 2.0;
      if (mwEl) mwEl.textContent = mw + " mW";
      if (box) box.classList.toggle("is-conflict", fail);
      if (vEl) {
        vEl.className = "pub-badge " + (fail ? "pub-badge--rust" : "pub-badge--espresso");
        vEl.textContent = fail
          ? "CONFLICT · +" + dt.toFixed(2) + " °C (SAFETY SHUTOFF TRIGGERED)"
          : "SAFE · +" + dt.toFixed(2) + " °C (Within 2.0 °C Cap)";
      }
      if (nEl) {
        nEl.textContent = fail
          ? "Hardware thermal watchdog trips immediately: " + mw + " mW heats cortex by +" + dt.toFixed(2) + " °C, violating the 2.0 °C ISO 14708-3 safety ceiling."
          : "At " + mw + " mW, local brain tissue warms by roughly +" + dt.toFixed(2) + " °C—safely below the 2.0 °C ISO 14708-3 safety ceiling.";
      }
    }
    if (sl) sl.addEventListener("input", updateHeat);
    var bSafe = document.getElementById("wp-heat-safe-btn");
    var bFail = document.getElementById("wp-heat-fail-btn");
    if (bSafe) bSafe.addEventListener("click", function () { sl.value = "28"; updateHeat(); });
    if (bFail) bFail.addEventListener("click", function () { sl.value = "76"; updateHeat(); });
    updateHeat();

    var fIds = ["wf-tot", "wf-elig", "wf-will", "wf-pay"];
    function updateFunnel() {
      var tot = Number((document.getElementById("wf-tot") || {}).value || 1000000);
      var elig = Number((document.getElementById("wf-elig") || {}).value || 35);
      var will = Number((document.getElementById("wf-will") || {}).value || 12);
      var pay = Number((document.getElementById("wf-pay") || {}).value || 35);
      var treated = Math.round(tot * (elig / 100) * (will / 100) * (pay / 100));
      var pct = ((treated / Math.max(1, tot)) * 100).toFixed(2);
      var el = function (id, txt) { var x = document.getElementById(id); if (x) x.textContent = txt; };
      el("wf-tot-v", tot.toLocaleString());
      el("wf-elig-v", elig + "%");
      el("wf-will-v", will + "%");
      el("wf-pay-v", pay + "%");
      el("wf-out", "Realistic Years 1-3 Treated Patients: " + treated.toLocaleString() + " (" + pct + "% of headline total)");
    }
    fIds.forEach(function (id) {
      var x = document.getElementById(id);
      if (x) x.addEventListener("input", updateFunnel);
    });
    updateFunnel();
  })();
</script>"""


def _svg_three_wave_ladder(cap_profiles: List[Dict[str, Any]], names: Dict[str, str]) -> str:
    w1 = [p for p in cap_profiles if p["funding_wave"] == "wave_1_fast_cash"]
    w2 = [p for p in cap_profiles if p["funding_wave"] == "wave_2_de_novo_hde"]
    w3 = [p for p in cap_profiles if p["funding_wave"] == "wave_3_class_iii_pma"]
    c1 = sum(p["seed_to_first_revenue_usd_m"] for p in w1)
    c2 = sum(p["seed_to_first_revenue_usd_m"] for p in w2)
    c3 = sum(p["seed_to_first_revenue_usd_m"] for p in w3)
    return f"""<svg viewBox="0 0 840 218" style="width:100%;height:auto;display:block;" role="img" aria-label="Three-wave cash flow ladder showing fast Class II wedges funding Class III brain implants">
  <rect x="8" y="14" width="256" height="190" rx="8" fill="var(--sand)" stroke="var(--rust)" stroke-width="2"/>
  <text x="22" y="38" font-family="var(--font-mono)" font-size="11" font-weight="700" fill="var(--rust-dark)">WAVE 1 · FAST CASH (6-22 MO)</text>
  <text x="22" y="59" font-family="var(--font-display)" font-size="15.5" font-weight="700" fill="var(--ink)">{len(w1)} Startups · ~${c1:.1f}M Total</text>
  <text x="22" y="82" font-family="var(--font-body)" font-size="12" fill="var(--ink)">Software, chips, ICU caps &amp; 30-day</text>
  <text x="22" y="98" font-family="var(--font-body)" font-size="12" fill="var(--ink)">surgical film. Clear FDA 510(k) fast</text>
  <text x="22" y="114" font-family="var(--font-body)" font-size="12" fill="var(--ink)">and bill existing hospital codes.</text>
  <text x="22" y="142" font-family="var(--font-mono)" font-size="10.5" fill="var(--muted)">{', '.join(names[p['startup_id']].split()[0] for p in w1[:3])}</text>
  <text x="22" y="158" font-family="var(--font-mono)" font-size="10.5" fill="var(--muted)">{', '.join(names[p['startup_id']].split()[0] for p in w1[3:])}</text>
  <text x="22" y="186" font-family="var(--font-label)" font-size="11.5" font-weight="700" fill="var(--rust-dark)">Generates early hospital cash</text>

  <line x1="268" y1="108" x2="288" y2="108" stroke="var(--ink)" stroke-width="2"/>
  <polygon points="288,103 296,108 288,113" fill="var(--ink)"/>

  <rect x="298" y="14" width="244" height="190" rx="8" fill="var(--sand)" stroke="var(--espresso)" stroke-width="1.8"/>
  <text x="312" y="38" font-family="var(--font-mono)" font-size="11" font-weight="700" fill="var(--ink)">WAVE 2 · DE NOVO / HDE (34-54 MO)</text>
  <text x="312" y="59" font-family="var(--font-display)" font-size="15.5" font-weight="700" fill="var(--ink)">{len(w2)} Startups · ~${c2:.1f}M Total</text>
  <text x="312" y="82" font-family="var(--font-body)" font-size="12" fill="var(--ink)">Outpatient focused ultrasound and</text>
  <text x="312" y="98" font-family="var(--font-body)" font-size="12" fill="var(--ink)">dry-AMD retinal vision chips.</text>
  <text x="312" y="114" font-family="var(--font-body)" font-size="12" fill="var(--ink)">Focused trials (38-65 patients).</text>
  <text x="312" y="142" font-family="var(--font-mono)" font-size="10.5" fill="var(--muted)">{', '.join(names[p['startup_id']] for p in w2)}</text>
  <text x="312" y="186" font-family="var(--font-label)" font-size="11.5" font-weight="700" fill="var(--ink)">Proves clinic &amp; eye-center scale</text>

  <line x1="546" y1="108" x2="566" y2="108" stroke="var(--ink)" stroke-width="2"/>
  <polygon points="566,103 574,108 566,113" fill="var(--ink)"/>

  <rect x="576" y="14" width="256" height="190" rx="8" fill="var(--sand)" stroke="var(--espresso)" stroke-width="1.8"/>
  <text x="590" y="38" font-family="var(--font-mono)" font-size="11" font-weight="700" fill="var(--ink)">WAVE 3 · CLASS III PMA (58-96 MO)</text>
  <text x="590" y="59" font-family="var(--font-display)" font-size="15.5" font-weight="700" fill="var(--ink)">{len(w3)} Implants · ~${c3:.0f}M Total</text>
  <text x="590" y="82" font-family="var(--font-body)" font-size="12" fill="var(--ink)">Permanent brain, vein, spine, and</text>
  <text x="590" y="98" font-family="var(--font-body)" font-size="12" fill="var(--ink)">nerve implants. Funded with</text>
  <text x="590" y="114" font-family="var(--font-body)" font-size="12" fill="var(--ink)">partners, grants &amp; M&amp;A paths.</text>
  <text x="590" y="142" font-family="var(--font-mono)" font-size="10.5" fill="var(--muted)">SpikeLink, VenoLink, SteerDBS,</text>
  <text x="590" y="158" font-family="var(--font-mono)" font-size="10.5" fill="var(--muted)">VagusPulse, NeuroShield, BBB...</text>
  <text x="590" y="186" font-family="var(--font-label)" font-size="11.5" font-weight="700" fill="var(--ink)">Multi-billion medtech exit tier</text>
</svg>"""


def _svg_honest_patient_funnel() -> str:
    return """<svg viewBox="0 0 840 248" style="width:100%;height:auto;display:block;" role="img" aria-label="Honest patient funnel showing why 1,000,000 headline patients shrink to roughly 10,000 treated in Years 1 to 3">
  <text x="12" y="22" font-family="var(--font-mono)" font-size="11.5" font-weight="700" fill="var(--rust-dark)">ILLUSTRATIVE FIRST-PRINCIPLES FUNNEL · WHY HEADLINE DISEASE COUNTS SHRINK FAST</text>

  <rect x="12" y="38" width="600" height="30" rx="5" fill="var(--espresso)"/>
  <text x="24" y="57" font-family="var(--font-label)" font-size="12.5" font-weight="700" fill="var(--on-espresso)">1. Total people with condition (headline pitch number)</text>
  <text x="624" y="57" font-family="var(--font-mono)" font-size="12" font-weight="700" fill="var(--ink)">100% (e.g. 1,000,000)</text>

  <rect x="12" y="78" width="380" height="30" rx="5" fill="var(--espresso)" fill-opacity="0.82"/>
  <text x="24" y="97" font-family="var(--font-label)" font-size="12.5" font-weight="600" fill="var(--on-espresso)">2. Meet strict medical &amp; age safety rules</text>
  <text x="404" y="97" font-family="var(--font-mono)" font-size="12" fill="var(--ink)">~35% (350,000)</text>

  <rect x="12" y="118" width="230" height="30" rx="5" fill="var(--espresso)" fill-opacity="0.65"/>
  <text x="24" y="137" font-family="var(--font-label)" font-size="12" font-weight="600" fill="var(--on-espresso)">3. Near a trained center</text>
  <text x="254" y="137" font-family="var(--font-mono)" font-size="12" fill="var(--ink)">~12% (120,000)</text>

  <rect x="12" y="158" width="132" height="30" rx="5" fill="var(--rust)" fill-opacity="0.78"/>
  <text x="22" y="177" font-family="var(--font-label)" font-size="11.5" font-weight="700" fill="var(--on-rust)">4. Say yes</text>
  <text x="156" y="177" font-family="var(--font-mono)" font-size="12" fill="var(--ink)">~4% willing to accept surgery (40,000)</text>

  <rect x="12" y="198" width="66" height="30" rx="5" fill="var(--rust)"/>
  <text x="20" y="217" font-family="var(--font-label)" font-size="11" font-weight="700" fill="var(--on-rust)">5. Paid</text>
  <text x="90" y="217" font-family="var(--font-mono)" font-size="12" font-weight="700" fill="var(--rust-dark)">~1% to 2% approved &amp; treated in Years 1-3 (10,000-20,000)</text>
</svg>"""


def _svg_ten_year_lifecycle() -> str:
    return """<svg viewBox="0 0 840 198" style="width:100%;height:auto;display:block;" role="img" aria-label="10-year brain implant lifecycle from Day 1 surgery to Year 10 upgrade or removal">
  <line x1="48" y1="64" x2="792" y2="64" stroke="var(--line-strong)" stroke-width="3"/>

  <circle cx="88" cy="64" r="14" fill="var(--rust)" stroke="var(--paper)" stroke-width="2.5"/>
  <text x="88" y="36" text-anchor="middle" font-family="var(--font-mono)" font-size="11" font-weight="700" fill="var(--rust-dark)">DAY 1</text>
  <text x="88" y="98" text-anchor="middle" font-family="var(--font-display)" font-size="13.5" font-weight="700" fill="var(--ink)">Surgery &amp; Setup</text>
  <text x="88" y="116" text-anchor="middle" font-family="var(--font-body)" font-size="11.5" fill="var(--muted)">Fit inside OR hour;</text>
  <text x="88" y="131" text-anchor="middle" font-family="var(--font-body)" font-size="11.5" fill="var(--muted)">pass safety check.</text>

  <circle cx="268" cy="64" r="14" fill="var(--espresso)" stroke="var(--line-strong)" stroke-width="2"/>
  <text x="268" y="36" text-anchor="middle" font-family="var(--font-mono)" font-size="11" font-weight="700" fill="var(--ink)">MONTHS 1-6</text>
  <text x="268" y="98" text-anchor="middle" font-family="var(--font-display)" font-size="13.5" font-weight="700" fill="var(--ink)">Scar &amp; Drift</text>
  <text x="268" y="116" text-anchor="middle" font-family="var(--font-body)" font-size="11.5" fill="var(--muted)">Tissue wraps leads;</text>
  <text x="268" y="131" text-anchor="middle" font-family="var(--font-body)" font-size="11.5" fill="var(--muted)">auto-tuning kicks in.</text>

  <circle cx="456" cy="64" r="14" fill="var(--espresso)" stroke="var(--line-strong)" stroke-width="2"/>
  <text x="456" y="36" text-anchor="middle" font-family="var(--font-mono)" font-size="11" font-weight="700" fill="var(--ink)">YEARS 1-5</text>
  <text x="456" y="98" text-anchor="middle" font-family="var(--font-display)" font-size="13.5" font-weight="700" fill="var(--ink)">Real-Life Tests</text>
  <text x="456" y="116" text-anchor="middle" font-family="var(--font-body)" font-size="11.5" fill="var(--muted)">MRIs, falls, wireless</text>
  <text x="456" y="131" text-anchor="middle" font-family="var(--font-body)" font-size="11.5" fill="var(--muted)">security &amp; daily home use.</text>

  <circle cx="644" cy="64" r="14" fill="var(--espresso)" stroke="var(--line-strong)" stroke-width="2"/>
  <text x="644" y="36" text-anchor="middle" font-family="var(--font-mono)" font-size="11" font-weight="700" fill="var(--ink)">YEARS 5-8</text>
  <text x="644" y="98" text-anchor="middle" font-family="var(--font-display)" font-size="13.5" font-weight="700" fill="var(--ink)">Battery / Upgrade</text>
  <text x="644" y="116" text-anchor="middle" font-family="var(--font-body)" font-size="11.5" fill="var(--muted)">Swap battery or hub</text>
  <text x="644" y="131" text-anchor="middle" font-family="var(--font-body)" font-size="11.5" fill="var(--muted)">without touching cortex.</text>

  <circle cx="776" cy="64" r="14" fill="var(--rust)" stroke="var(--paper)" stroke-width="2.5"/>
  <text x="776" y="36" text-anchor="middle" font-family="var(--font-mono)" font-size="11" font-weight="700" fill="var(--rust-dark)">YEAR 10+</text>
  <text x="776" y="98" text-anchor="middle" font-family="var(--font-display)" font-size="13.5" font-weight="700" fill="var(--ink)">Safe Continuity</text>
  <text x="776" y="116" text-anchor="middle" font-family="var(--font-body)" font-size="11.5" fill="var(--muted)">Escrowed keys &amp; local</text>
  <text x="776" y="131" text-anchor="middle" font-family="var(--font-body)" font-size="11.5" fill="var(--muted)">offline fallback mode.</text>

  <text x="12" y="178" font-family="var(--font-mono)" font-size="11" fill="var(--muted)">First-principles rule: A brain implant is a 10-year patient promise, not a 90-day lab demo.</text>
</svg>"""


def build_whitepaper(data: Dict[str, Any]) -> str:
    startups = data["startups"]["startups"]
    ours = [s for s in startups if s["cohort"] == "ours"]
    peers = [s for s in startups if s["cohort"] == "peer"]
    names = {s["id"]: s["name"] for s in startups}
    patents = data["patents"]["layers"]
    lit_entries = data["literature"]["entries"]
    trials = data["trials"]["trials"]
    reg = data["reg"]
    cap = data["cap"]
    sc = data["sc"]

    clinic_ready_cnt = sum(1 for e in lit_entries if e.get("translation_readiness") == "clinic_ready")
    lab_only_cnt = len(lit_entries) - clinic_ready_cnt

    extra_css = """
    .wp-shell { max-width: 920px; margin: 0 auto; padding: 26px 18px 72px; display: flex; flex-direction: column; gap: 22px; }
    .wp-chapter { background: var(--paper); border: 1.5px solid var(--line); border-radius: var(--radius); padding: 24px 26px; }
    .wp-kicker { margin: 0 0 6px; font-family: var(--font-mono); font-size: 12px; color: var(--rust-dark); letter-spacing: 0.05em; }
    .wp-h1 { margin: 0 0 10px; font-family: var(--font-display); font-size: 36px; line-height: 1.15; }
    .wp-h2 { margin: 0 0 10px; font-family: var(--font-display); font-size: 24px; line-height: 1.25; border-bottom: 1px solid var(--line); padding-bottom: 8px; }
    .wp-lead { margin: 0 0 12px; font-size: 17px; color: var(--ink); }
    .wp-kpi-row { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin: 14px 0; }
    .wp-kpi { background: var(--sand); border: 1px solid var(--line); border-top: 3px solid var(--rust); border-radius: var(--radius-inner); padding: 10px 12px; }
    .wp-kpi strong { display: block; font-family: var(--font-display); font-size: 26px; color: var(--rust-dark); line-height: 1.1; }
    .wp-kpi span { font-family: var(--font-label); font-size: 12.5px; color: var(--muted); }
    .wp-progress { position: fixed; top: 0; left: 0; height: 3px; width: 0; background: var(--rust); z-index: 60; transition: width 120ms ease; }
    .wp-sim-box { margin-top: 14px; padding: 16px 18px; background: var(--sand); border: 1.5px solid var(--line-strong); border-radius: var(--radius-inner); }
    .wp-sim-box.is-conflict { border-style: double; border-width: 4px; border-color: var(--rust); }
    @media (max-width: 720px) { .wp-kpi-row { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    """

    our_rows = "".join(
        f"<tr><td><strong>{_esc(s['name'])}</strong></td><td>{_esc(s['modality_label'])}</td>"
        f"<td>{_esc(s['playbook']['problem_solved'])}</td><td>{_esc(s['playbook']['monetization'])}</td></tr>"
        for s in ours
    )
    pat_rows = "".join(
        f"<tr><td><strong>{_esc(l['name'])}</strong></td><td>{l['crowdedness_score_0_to_100']}/100</td>"
        f"<td>{l['white_space_score_0_to_100']}/100</td><td>{_esc((l.get('design_around_notes') or [''])[0])}</td></tr>"
        for l in patents
    )
    trial_rows = "".join(
        f"<tr><td><a href=\"{_esc(t['clinicaltrials_url'])}\" target=\"_blank\" rel=\"noopener noreferrer\" style=\"color:var(--rust-dark);font-family:var(--font-mono);font-weight:700;\">{_esc(t['nct_id'])}</a></td>"
        f"<td><strong>{_esc(t['short_name'])}</strong><div style=\"font-size:12px;color:var(--muted);\">{_esc(t['stage_label'])}</div></td>"
        f"<td>{_esc(t['enrollment_summary'])}</td><td>{_esc(t['verified_readout_or_bar'])}</td></tr>"
        for t in trials[:12]
    )
    code_rows = "".join(
        f"<tr><td><strong>{_esc(c['code'])}</strong></td><td>{_esc(c['plain_description'])}</td><td>{_esc(c['hospital_economics_plain'])}</td></tr>"
        for c in reg["reimbursement_codes"]
    )
    acq_rows = "".join(
        f"<tr><td><strong>{_esc(a['name'])}</strong></td><td>{_esc(a['verified_ma_benchmark'])}</td><td>{_esc(a['trigger_milestone_plain'])}</td></tr>"
        for a in cap["strategic_acquirers"]
    )
    sc_rows = "".join(
        f"<tr><td><strong>{_esc(n['name'])}</strong></td><td>{n['typical_lead_time_weeks']} weeks</td><td>{n['bottleneck_risk_0_to_100']}/100</td><td>{_esc(n['shared_pooling_opportunity_plain'])}</td></tr>"
        for n in sc["supply_chain_nodes"]
    )

    body = f"""
<body>
  <div id="wp-progress" class="wp-progress no-print" aria-hidden="true"></div>
  <header class="pub-top sd-espresso-bar no-print">
    <div style="display:flex;align-items:center;flex-wrap:wrap;gap:4px;">
      <a href="BCI_INTELLIGENCE_ATLAS.html"><span class="sd-ico sm" style="-webkit-mask-image:url('sd-kit/icons/compass.svg');mask-image:url('sd-kit/icons/compass.svg');" aria-hidden="true"></span> 7-Layer Atlas</a>
      <a href="BCI_KNOWLEDGE_GRAPH.html"><span class="sd-ico sm" style="-webkit-mask-image:url('sd-kit/icons/flow.svg');mask-image:url('sd-kit/icons/flow.svg');" aria-hidden="true"></span> Knowledge Graph</a>
      <a href="decks/index.html"><span class="sd-ico sm" style="-webkit-mask-image:url('sd-kit/icons/columns.svg');mask-image:url('sd-kit/icons/columns.svg');" aria-hidden="true"></span> 90 Decks <span class="hk-pill hk-label">Planning estimate</span></a>
      <a href="BCI_PLAIN_GLOSSARY.html"><span class="sd-ico sm" style="-webkit-mask-image:url('sd-kit/icons/reading.svg');mask-image:url('sd-kit/icons/reading.svg');" aria-hidden="true"></span> Glossary</a>
    </div>
    <div style="display:flex;gap:8px;">
      <button type="button" class="pub-btn" onclick="window.print()"><span class="sd-ico sm" style="-webkit-mask-image:url('sd-kit/icons/print.svg');mask-image:url('sd-kit/icons/print.svg');" aria-hidden="true"></span> Print / Save PDF</button>
      <button type="button" class="pub-btn" id="pubThemeBtn">Warm dark</button>
    </div>
  </header>
  <main class="wp-shell">
    <section class="wp-chapter sd-espresso-band" style="border-top:4px solid var(--rust);">
      <p class="sd-band-kicker"><span class="sd-ico sm" style="-webkit-mask-image:url('sd-kit/icons/document.svg');mask-image:url('sd-kit/icons/document.svg');" aria-hidden="true"></span> NEUROFORGE PLAIN-ENGLISH MONOGRAPH · 2026 EDITION · FIRST PRINCIPLES</p>
      <h1 class="wp-h1" style="color:var(--on-espresso);">The State of Brain-Computer Interfaces: Science, Patents, Trials &amp; Hospital Economics</h1>
      <p class="wp-lead" style="color:var(--on-espresso-muted);">
        Most writing about brain-computer interfaces (BCIs) is full of hype and vague promises. This paper strips all of that away.
        It explains in plain everyday English what problems brain devices actually solve, why the physics and biology are hard,
        what patents block newcomers, what human trials have actually proved, and how hospitals decide whether to pay for a device.
      </p>
      <div class="sd-kf-grid">
        <div class="sd-kf-card"><div class="sd-kf-top"><div class="sd-kf-val">{len(startups)}</div><span class="sd-kf-tag reading">Our reading</span></div><div class="sd-kf-title">15 NeuroForge + {len(peers)} Real-World Peers</div></div>
        <div class="sd-kf-card"><div class="sd-kf-top"><div class="sd-kf-val">{len(trials)}</div><span class="sd-kf-tag public">Public evidence</span></div><div class="sd-kf-title">Verified ClinicalTrials.gov Studies</div></div>
        <div class="sd-kf-card"><div class="sd-kf-top"><div class="sd-kf-val">{sum(len(l['verified_families']) for l in patents)}</div><span class="sd-kf-tag public">Public evidence</span></div><div class="sd-kf-title">Verified Patent Families (6 Layers)</div></div>
        <div class="sd-kf-card"><div class="sd-kf-top"><div class="sd-kf-val">{len(reg['reimbursement_codes'])}</div><span class="sd-kf-tag public">Public evidence</span></div><div class="sd-kf-title">Verified CMS Medicare Billing Rails</div></div>
      </div>
      <div class="pub-notice" style="background:rgba(251,247,240,0.08);border-color:var(--peach);color:var(--on-espresso);">
        <strong style="color:var(--peach);">Truth-in-Evidence Charter:</strong> Every public patent number, paper DOI, ClinicalTrials.gov NCT ID, FDA approval code,
        Medicare billing code, and funding round in this paper is verified from public records. All 15 NeuroForge OS startups are
        engineering simulations and planning models—never FDA-cleared products or audited revenue.
      </div>
    </section>

    <section class="wp-chapter">
      <p class="wp-kicker">CHAPTER 1 · FIRST PRINCIPLES</p>
      <h2 class="wp-h2">1. What Problem Brain Devices Solve — And Why Most Fail</h2>
      <p>
        At its core, every brain-computer interface does one of two jobs: <strong>listen</strong> to tiny electrical or blood-flow signals
        from the brain, or <strong>write</strong> small, safe electrical or sound pulses back into a nerve circuit to calm seizures,
        ease tremors, block pain, or open the blood-brain barrier so cancer drugs can get in.
      </p>
      <p>
        Building a brain device is hard for four simple physical reasons, not because software is missing:
      </p>
      <div class="pub-grid-2">
        <div class="pub-box">
          <h3>Heat &amp; Tissue Limits</h3>
          <p>Brain tissue cooks if an implant warms it by more than 2 degrees Celsius. Too much electrical charge corrodes metal contacts and scars nearby neurons.</p>
        </div>
        <div class="pub-box">
          <h3>Body Fluid vs. Electronics</h3>
          <p>The human body is warm salt water. Any tiny crack in a metal-to-ceramic seal ruins the chip inside within months instead of lasting 10 years.</p>
        </div>
        <div class="pub-box">
          <h3>The Skull Blocks Signals</h3>
          <p>Outside-the-head sensors are safe and fast to approve, but bone blurs the signal. Open-brain surgery gives sharp signals, but requires years of safety trials.</p>
        </div>
        <div class="pub-box">
          <h3>FDA Approval Is Not Payment</h3>
          <p>A hospital will not buy a cleared device if Medicare and insurers do not pay enough to cover the kit, the operating room hour, and the doctor's time.</p>
        </div>
      </div>

      <div id="wp-thermal-sim" class="wp-sim-box no-print">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;">
          <div>
            <p class="wp-kicker" style="margin:0 0 2px;">TRY IT LIVE · 2.0 &deg;C BRAIN-HEAT SAFETY GATE</p>
            <strong style="font-family:var(--font-display);font-size:18px;">Drag Implant Power &amp; Test a Real Safety Shutoff</strong>
          </div>
          <div style="display:flex;gap:8px;">
            <button type="button" class="pub-btn" style="color:var(--ink);border-color:var(--line-strong);" id="wp-heat-safe-btn">Safe Baseline (28 mW)</button>
            <button type="button" class="pub-btn" style="color:var(--rust-dark);border-color:var(--rust);" id="wp-heat-fail-btn">Test a Failure (76 mW)</button>
          </div>
        </div>
        <div style="margin-top:10px;display:flex;flex-wrap:wrap;align-items:center;gap:14px;">
          <label for="wp-heat-slider" style="font-family:var(--font-mono);font-size:13px;">Implant Power: <strong id="wp-heat-mw">28 mW</strong></label>
          <input id="wp-heat-slider" type="range" min="10" max="85" step="1" value="28" style="flex:1 1 220px;" />
          <span id="wp-heat-verdict" class="pub-badge pub-badge--espresso">SAFE · +0.92 &deg;C (Within 2.0 &deg;C Cap)</span>
        </div>
        <p id="wp-heat-note" style="margin:8px 0 0;font-size:13.5px;color:var(--muted);">At 28 mW, local brain tissue warms by roughly 0.92 &deg;C—safely below the 2.0 &deg;C ISO 14708-3 safety ceiling.</p>
      </div>
    </section>

    <section class="wp-chapter">
      <p class="wp-kicker">CHAPTER 2 · OUR 15 VS. 23 REAL-WORLD PEERS</p>
      <h2 class="wp-h2">2. Where the Market Is Crowded vs. Where Open Wedges Exist</h2>
      <p>
        We mapped all 15 NeuroForge OS startups directly against 23 real-world peers (including Neuralink, Synchron, Precision Neuroscience,
        Paradromics, Blackrock Neurotech, Science Corp, ONWARD Medical, NeuroPace, SetPoint Medical, Ceribell, Insightec, and Carthera).
        Two zones are heavily crowded: open-skull motor thread implants (where Neuralink alone has raised over $900M) and consumer wellness EEG headbands.
      </p>
      <p>
        Our strategy is to pair fast-revenue hospital tools (bedside ICU seizure headbands, 30-day surgical mapping films, regulatory QMS software,
        and shared low-power neural chips) with focused clinical implants that plug straight into existing Medicare hospital billing codes.
      </p>
      <div class="pub-table-wrap">
        <table class="pub-table">
          <thead><tr><th>Our Startup</th><th>Hardware Type</th><th>Plain-English Problem Solved</th><th>Illustrative Revenue Model</th></tr></thead>
          <tbody>{our_rows}</tbody>
        </table>
      </div>
    </section>

    <section class="wp-chapter">
      <p class="wp-kicker">CHAPTER 3 · PATENTS &amp; DESIGN-AROUND ROOM</p>
      <h2 class="wp-h2">3. What Patents Block — And Where You Can Still Build</h2>
      <p>
        Across 6 core hardware layers and 27 verified patent families, early leaders hold strong patents on specific mechanical tricks
        (such as robotic sewing-needle thread insertion or stent-mounted electrodes inside brain veins). That does not close the field:
        real room remains in impedance-aware surface films, shared low-power analog chips, closed-loop safety shutoffs, and acoustic cavitation guards.
        <em>(Engineering IP orientation only — never legal freedom-to-operate advice.)</em>
      </p>
      <div class="pub-table-wrap">
        <table class="pub-table">
          <thead><tr><th>Technology Layer</th><th>Crowdedness</th><th>Open Space</th><th>Plain-English Design-Around Note</th></tr></thead>
          <tbody>{pat_rows}</tbody>
        </table>
      </div>
    </section>

    <section class="wp-chapter">
      <p class="wp-kicker">CHAPTER 4 · SCIENCE REALITY CHECK</p>
      <h2 class="wp-h2">4. What Science Proved in Clinics vs. What Is Still Lab-Only</h2>
      <p>
        We reviewed {len(lit_entries)} verified studies across 9 flagship journals (<em>Nature</em>, <em>Nature BME</em>, <em>Nature Neuroscience</em>,
        <em>Science</em>, <em>Science Translational Medicine</em>, <em>NEJM</em>, <em>Lancet Neurology</em>, <em>J. Neural Engineering</em>, <em>IEEE TBME/TNSRE</em>)
        and 5 major conferences (SfN, BCI Society, IEEE NER/EMBC, NANS, CNS). Exactly <strong>{clinic_ready_cnt}</strong> tracks are clinic-ready today,
        while <strong>{lab_only_cnt}</strong> remain lab-only demonstrations.
      </p>
      <div class="pub-grid-2">
        <div class="pub-box">
          <h3>Clinic-Ready Today ({clinic_ready_cnt} Verified Tracks)</h3>
          <p>Rapid 5-minute ICU seizure EEG, temporary 30-day surgical brain-surface mapping, closed-loop epilepsy implants, vagus-nerve arthritis implants, non-invasive spinal rehab, and dry-AMD subretinal reading chips.</p>
        </div>
        <div class="pub-box">
          <h3>Still Lab-Only ({lab_only_cnt} Verified Tracks)</h3>
          <p>Living cell-hybrid brain interfaces, high-channel permanent wireless implants with 10-year zero-drift guarantees, and non-invasive deep-brain psychiatric ultrasound with nationwide insurer coverage.</p>
        </div>
      </div>
    </section>

    <section class="wp-chapter">
      <p class="wp-kicker">CHAPTER 5 · HUMAN CLINICAL TRIALS</p>
      <h2 class="wp-h2">5. The Real Human-Data Bar (22 Verified NCT Studies)</h2>
      <p>
        Regulators and hospital doctors do not buy slide decks; they read ClinicalTrials.gov endpoints. Below are 12 of the 22 verified
        real-world studies that set the safety and efficacy bar every new BCI team must meet or beat.
      </p>
      <div class="pub-table-wrap">
        <table class="pub-table">
          <thead><tr><th>NCT ID</th><th>Trial &amp; Stage</th><th>Enrollment</th><th>Verified Readout or Bar</th></tr></thead>
          <tbody>{trial_rows}</tbody>
        </table>
      </div>
    </section>

    <section class="wp-chapter">
      <p class="wp-kicker">CHAPTER 6 · FDA APPROVAL &amp; MEDICARE PAYMENT</p>
      <h2 class="wp-h2">6. How Devices Clear the FDA — And How Hospitals Actually Get Paid</h2>
      <p>
        A Class II 510(k) device (like Precision Neuroscience's Layer 7-T <code>K242618</code> or Ceribell's ICU EEG <code>K241589</code>) can reach hospitals
        in roughly 18 months for ~$4M in evidence. A permanent Class III brain implant (like NeuroPace <code>P100026</code> or SetPoint Medical <code>P240039</code>)
        typically takes 6+ years and ~$65M. Equally important: devices that map to an existing Medicare CPT or MS-DRG billing code sell years faster.
      </p>
      <div class="pub-table-wrap">
        <table class="pub-table">
          <thead><tr><th>Verified Billing Code</th><th>What It Pays For</th><th>Hospital Money Math</th></tr></thead>
          <tbody>{code_rows}</tbody>
        </table>
      </div>
    </section>

    <section class="wp-chapter">
      <p class="wp-kicker">CHAPTER 7 · CAPITAL, EXITS &amp; SHARED SUPPLY CHAIN</p>
      <h2 class="wp-h2">7. The 3-Wave Portfolio Ladder &amp; Why Shared Factories Win</h2>
      <p>
        Public markets and big medtech buyers reward proven hospital revenue: Ceribell went public on Nasdaq (<code>CBLL</code>, $207.3M IPO),
        Boston Scientific bought Axonics for ~$3.7B, and Precision Neuroscience doubled to a $1B valuation after its 510(k) clearance.
        Running all 15 startups on one shared platform lets fast-cash Wave 1 tools build revenue in 6 to 22 months while pooling wafer shuttles,
        ceramic feedthroughs, and GLP animal lab slots across the whole fleet.
      </p>
      {_svg_three_wave_ladder(cap['startup_capital_profiles'], names)}
      <h3 style="font-family:var(--font-display);margin:18px 0 8px;">Who Acquires Successful BCI Companies</h3>
      <div class="pub-table-wrap">
        <table class="pub-table">
          <thead><tr><th>Strategic Buyer</th><th>Verified Benchmark</th><th>What Triggers a Buyout</th></tr></thead>
          <tbody>{acq_rows}</tbody>
        </table>
      </div>
      <h3 style="font-family:var(--font-display);margin:18px 0 8px;">Physical Supply-Chain Pooling Across Our Fleet</h3>
      <div class="pub-table-wrap">
        <table class="pub-table">
          <thead><tr><th>Supply-Chain Bottleneck</th><th>Lead Time</th><th>Risk</th><th>Shared Pooling Advantage</th></tr></thead>
          <tbody>{sc_rows}</tbody>
        </table>
      </div>
    </section>

    <section class="wp-chapter">
      <p class="wp-kicker">CHAPTER 8 · VERIFICATION &amp; AUDIT TRAIL</p>
      <h2 class="wp-h2">8. Live Software Verification &amp; Cryptographic Integrity</h2>
      <p>
        Every fact in this paper comes from 8 version-controlled JSON files under <code>atlas_data/</code>, hashed with SHA-256 in
        <code>atlas_manifest.json</code> and tested automatically in GitHub Actions CI. External engineers and AI agents can query all
        7 layers live over <code>POST /atlas/mcp</code> (8 JSON-RPC 2.0 tools) or via the zero-dependency Python SDK (<code>packages/atlas_sdk</code>).
      </p>
    </section>

    <section class="wp-chapter">
      <p class="wp-kicker">CHAPTER 9 · THE 10-YEAR REALITY</p>
      <h2 class="wp-h2">9. What Happens 3 to 10 Years After Surgery?</h2>
      <p>
        Most brain-device demos celebrate Day 1. The real test happens in Year 5. The human brain treats any foreign wire or film
        like a splinter and slowly wraps it in glial scar tissue, raising electrical resistance and dulling signals. Tiny wires also
        flex millions of times with every heartbeat, and implanted batteries wear out.
      </p>
      {_svg_ten_year_lifecycle()}
      <div class="pub-grid-2" style="margin-top:14px;">
        <div class="pub-box">
          <h3>Safe Removal &amp; Upgrade</h3>
          <p>Modular designs keep the battery and radio in an easy-to-reach chest or skull-surface hub so doctors can swap worn electronics without disturbing fragile brain tissue.</p>
        </div>
        <div class="pub-box">
          <h3>Bankruptcy Protection</h3>
          <p>Hospital ethics boards now ask directly: if your startup shuts down in Year 4, who keeps the patient's implant working? Early retinal-implant patients lost support when a pioneer company folded.</p>
        </div>
      </div>
    </section>

    <section class="wp-chapter">
      <p class="wp-kicker">CHAPTER 10 · THE HONEST PATIENT FUNNEL</p>
      <h2 class="wp-h2">10. Why "Millions of Patients" Shrinks to Thousands</h2>
      <p>
        Founders often quote giant disease totals ("5 million stroke survivors"). In real clinical medicine, that headline number
        drops sharply at every practical step: medical eligibility, distance to a trained hospital, willingness to accept surgery,
        and insurance prior authorization. A sound business must still make money on the real Year 1–3 treated cohort, not the headline number.
      </p>
      {_svg_honest_patient_funnel()}
      <div class="wp-sim-box no-print" id="wp-funnel-calc">
        <p class="wp-kicker" style="margin:0 0 4px;">INTERACTIVE FIRST-PRINCIPLES CALCULATOR</p>
        <strong style="font-family:var(--font-display);font-size:18px;">Test Your Own Honest Patient Funnel (Years 1-3)</strong>
        <div class="pub-grid-2" style="margin-top:10px;">
          <label style="font-family:var(--font-mono);font-size:12.5px;">Headline Patients: <strong id="wf-tot-v">1,000,000</strong><br/>
            <input id="wf-tot" type="range" min="50000" max="3000000" step="50000" value="1000000" style="width:100%;" />
          </label>
          <label style="font-family:var(--font-mono);font-size:12.5px;">Medical Eligibility (%): <strong id="wf-elig-v">35%</strong><br/>
            <input id="wf-elig" type="range" min="5" max="80" step="5" value="35" style="width:100%;" />
          </label>
          <label style="font-family:var(--font-mono);font-size:12.5px;">Near Trained Center &amp; Willing (%): <strong id="wf-will-v">12%</strong><br/>
            <input id="wf-will" type="range" min="2" max="50" step="2" value="12" style="width:100%;" />
          </label>
          <label style="font-family:var(--font-mono);font-size:12.5px;">Insurer Paid &amp; Treated (%): <strong id="wf-pay-v">35%</strong><br/>
            <input id="wf-pay" type="range" min="10" max="90" step="5" value="35" style="width:100%;" />
          </label>
        </div>
        <p id="wf-out" style="margin:10px 0 0;font-size:14.5px;font-weight:700;color:var(--rust-dark);">Realistic Years 1-3 Treated Patients: 14,700 (1.47% of headline total)</p>
      </div>
    </section>

    <section class="wp-chapter">
      <p class="wp-kicker">CHAPTER 11 · HOSPITAL &amp; HOME WORKFLOW</p>
      <h2 class="wp-h2">11. Who Runs the Device at 7:00 AM?</h2>
      <p>
        A brain device fails commercially if it requires a PhD engineer sitting in the hospital room or living room every morning.
        In the ICU, a tired nurse has <strong>5 minutes</strong> to put a headband on a seizing patient. In the operating room, a neurosurgeon
        will not add 45 unpaid minutes to a brain tumor resection. At home, a paralyzed patient's family caregiver needs one-button
        startup and automatic charging—not daily troubleshooting.
      </p>
    </section>

    <section class="wp-chapter">
      <p class="wp-kicker">CHAPTER 12 · SIGNAL DRIFT &amp; SELF-UPDATING SOFTWARE</p>
      <h2 class="wp-h2">12. Why Brain Signals Change Every Week</h2>
      <p>
        The brain is alive and plastic, not a fixed USB cable. Sleep quality, medication, tiny micromotions of the implant, and
        normal learning shift which neurons fire for the same word or hand movement from week to week. Modern decoders must adapt
        quietly in the background while staying inside strict FDA Predetermined Change Control Plan (PCCP) safety guardrails so
        software updates can never unlock unsafe stimulation levels.
      </p>
    </section>

    <section class="wp-chapter">
      <p class="wp-kicker">CHAPTER 13 · EVERYDAY LIFE PHYSICS</p>
      <h2 class="wp-h2">13. MRIs, Falls, Heat &amp; Security Scanners Outside the Lab</h2>
      <p>
        Patients live normal lives: they get older, slip and fall, need 1.5T or 3T MRI scans for knees or strokes, and walk through
        airport and retail security gates. Metal leads inside an MRI magnet can act like an antenna and heat surrounding brain tissue.
        Designing for MRI-conditional safety, impact-resistant cranial housings, and electromagnetic immunity from Day 1 avoids
        painful redesigns after first-in-human trials.
      </p>
    </section>

    <section class="wp-chapter">
      <p class="wp-kicker">CHAPTER 14 · CYBERSECURITY &amp; BRAIN-DATA OWNERSHIP</p>
      <h2 class="wp-h2">14. Wireless Attack Surface &amp; Who Owns Your Brain Data</h2>
      <p>
        Any wireless brain implant or ICU monitor is a radio-connected computer attached to a human nervous system. Under FDA Section 524B
        medical-device cybersecurity rules, devices must enforce hardware-backed authentication, encrypted telemetry, signed firmware updates,
        and physical hardware safety clamps that no remote radio command can override. Just as important: raw neural recordings must belong
        to the patient, with local-first processing so private thoughts never require an external cloud server to function.
      </p>
    </section>

    <section class="wp-chapter">
      <p class="wp-kicker">CHAPTER 15 · PATIENT TRUST AS A BUSINESS MOAT</p>
      <h2 class="wp-h2">15. The "Keep-It-Running" Compact</h2>
      <p>
        Trust is not a soft PR line in neurotechnology—it is a concrete speed advantage. Committing upfront to escrowed firmware keys,
        offline local-only fallback decoders (so a patient's implant still works even without a cloud subscription), and a dedicated
        long-term maintenance reserve directly accelerates hospital IRB approvals, neurosurgeon referrals, and patient trial enrollment.
      </p>
      <div class="pub-notice">
        <strong>Explore Interactive Views:</strong>
        <a href="BCI_INTELLIGENCE_ATLAS.html" style="color:var(--rust-dark);font-weight:700;">Interactive 7-Layer Atlas</a> &middot;
        <a href="decks/index.html" style="color:var(--rust-dark);font-weight:700;">4 Master Decks + 15 Startup Decks</a> &middot;
        <a href="memos/index.html" style="color:var(--rust-dark);font-weight:700;">38 Standalone Diligence Memos</a>
      </div>
    </section>
  </main>
  {_theme_script()}
  {_whitepaper_script()}
</body>
</html>
"""
    return _shared_head("The State of Brain-Computer Interfaces (2026) · Plain-English White Paper", "", extra_css) + body


def _render_deck_html(title: str, subtitle: str, slides: List[Dict[str, str]], sd_prefix: str = "../") -> str:
    extra_css = """
    .deck-shell { max-width: 1080px; margin: 0 auto; padding: 22px 18px 64px; display: flex; flex-direction: column; gap: 20px; }
    .slide {
      background: var(--paper); border: 1.5px solid var(--line-strong); border-top: 4px solid var(--espresso);
      border-radius: var(--radius); padding: 26px 30px; min-height: 460px;
      display: flex; flex-direction: column; justify-content: space-between; gap: 14px;
    }
    .slide--cover {
      border-top: 5px solid var(--rust);
      background: var(--espresso);
      color: var(--on-espresso);
      border-color: var(--espresso-deep, #241c17);
    }
    .slide--cover .slide-kicker { color: var(--peach); }
    .slide--cover .slide-h { color: var(--on-espresso); }
    .slide--cover p, .slide--cover li { color: var(--on-espresso-muted); }
    .slide--cover .pub-box { background: rgba(251,247,240,0.08); border-color: rgba(227,185,143,0.35); color: var(--on-espresso); }
    .slide--cover .pub-box h3, .slide--cover .pub-box h4 { color: var(--peach); }
    .slide--cover .pub-notice { background: rgba(251,247,240,0.08); border-color: var(--peach); color: var(--on-espresso); }
    .slide--cover .slide-foot { border-top-color: rgba(227,185,143,0.28); color: var(--on-espresso-muted); }
    body.stage-mode .deck-shell { min-height: calc(100vh - 110px); justify-content: center; padding-bottom: 84px; }
    body.stage-mode .slide { display: none; min-height: 540px; }
    body.stage-mode .slide.is-active { display: flex; }
    body.grid-mode .deck-shell { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
    body.grid-mode .slide { display: flex !important; min-height: 240px; cursor: pointer; }
    .stage-bar {
      position: fixed; bottom: 0; left: 0; right: 0; z-index: 45;
      display: flex; align-items: center; justify-content: space-between; gap: 12px;
      padding: 8px 18px; background: var(--espresso); color: var(--on-espresso);
      border-top: 1px solid var(--band-line); font-family: var(--font-mono); font-size: 12.5px;
    }
    .stage-progress { flex: 1 1 200px; height: 5px; background: var(--band-line); border-radius: 999px; overflow: hidden; }
    .stage-progress__fill { height: 100%; background: var(--peach); transition: width 160ms ease; }
    .slide-kicker { margin: 0 0 6px; font-family: var(--font-mono); font-size: 12px; color: var(--rust-dark); letter-spacing: 0.05em; }
    .slide-h { margin: 0 0 10px; font-family: var(--font-display); font-size: 30px; line-height: 1.18; }
    .slide-foot {
      display: flex; justify-content: space-between; align-items: center; gap: 10px;
      padding-top: 10px; border-top: 1px solid var(--line);
      font-family: var(--font-mono); font-size: 11.5px; color: var(--muted);
    }
    @media print {
      @page { size: landscape; margin: 0.4in; }
      body.stage-mode .deck-shell, body.grid-mode .deck-shell { display: block !important; max-width: 100%; padding: 0; gap: 0; }
      body.stage-mode .slide, body.grid-mode .slide { display: flex !important; page-break-after: always; break-after: page; min-height: 6.4in; border-width: 1px; }
      .stage-bar { display: none !important; }
    }
    """
    total = len(slides)
    slides_html = []
    for idx, sl in enumerate(slides, 1):
        cls = "slide slide--cover" if idx == 1 else "slide"
        slides_html.append(
            f'<section class="{cls}" id="slide-{idx}">'
            f'<div>'
            f'<p class="slide-kicker">SLIDE {idx:02d} OF {total:02d} · {_esc(sl["kicker"])}</p>'
            f'<h2 class="slide-h">{_esc(sl["title"])}</h2>'
            f'{sl["body"]}'
            f'</div>'
            f'<div class="slide-foot"><span>{_esc(title)}</span><span>Plain-English First Principles · Provenance Tagged · {idx}/{total}</span></div>'
            f'</section>'
        )
    body = f"""
<body class="stage-mode">
  <header class="pub-top sd-espresso-bar no-print">
    <div style="display:flex;align-items:center;flex-wrap:wrap;gap:4px;">
      <a href="index.html"><span class="sd-ico sm" style="-webkit-mask-image:url('{sd_prefix}sd-kit/icons/columns.svg');mask-image:url('{sd_prefix}sd-kit/icons/columns.svg');" aria-hidden="true"></span> All 90 Decks <span class="hk-pill hk-label">Planning estimate</span></a>
      <a href="{sd_prefix}BCI_ATLAS_WHITEPAPER.html"><span class="sd-ico sm" style="-webkit-mask-image:url('{sd_prefix}sd-kit/icons/document.svg');mask-image:url('{sd_prefix}sd-kit/icons/document.svg');" aria-hidden="true"></span> White Paper</a>
      <a href="{sd_prefix}BCI_INTELLIGENCE_ATLAS.html"><span class="sd-ico sm" style="-webkit-mask-image:url('{sd_prefix}sd-kit/icons/compass.svg');mask-image:url('{sd_prefix}sd-kit/icons/compass.svg');" aria-hidden="true"></span> 7-Layer Atlas</a>
      <a href="{sd_prefix}BCI_KNOWLEDGE_GRAPH.html"><span class="sd-ico sm" style="-webkit-mask-image:url('{sd_prefix}sd-kit/icons/flow.svg');mask-image:url('{sd_prefix}sd-kit/icons/flow.svg');" aria-hidden="true"></span> Knowledge Graph</a>
    </div>
    <div style="display:flex;gap:8px;">
      <button type="button" class="pub-btn" id="deckModeBtn">Scroll view</button>
      <button type="button" class="pub-btn" id="deckGridBtn"><span class="sd-ico sm" style="-webkit-mask-image:url('{sd_prefix}sd-kit/icons/layers.svg');mask-image:url('{sd_prefix}sd-kit/icons/layers.svg');" aria-hidden="true"></span> Grid (G)</button>
      <button type="button" class="pub-btn" onclick="window.print()"><span class="sd-ico sm" style="-webkit-mask-image:url('{sd_prefix}sd-kit/icons/print.svg');mask-image:url('{sd_prefix}sd-kit/icons/print.svg');" aria-hidden="true"></span> Print PDF</button>
      <button type="button" class="pub-btn" id="pubThemeBtn">Warm dark</button>
    </div>
  </header>
  <main class="deck-shell">
    <div class="pub-notice no-print" id="deckIntroBanner"><strong>{_esc(title)}</strong> — {_esc(subtitle)} (Use <strong>&larr; / &rarr;</strong> keys to present, <strong>G</strong> for grid, or <strong>Print PDF</strong>.)</div>
    {''.join(slides_html)}
  </main>
  <footer class="stage-bar no-print" id="stageBar" aria-label="Slide presentation controls">
    <button type="button" class="pub-btn" id="slidePrevBtn">&larr; Prev</button>
    <span id="slideCounter">Slide 1 / {total}</span>
    <div class="stage-progress"><div class="stage-progress__fill" id="stageFill" style="width:{100/max(1,total):.1f}%"></div></div>
    <button type="button" class="pub-btn" id="slideNextBtn">Next &rarr;</button>
  </footer>
  {_theme_script()}
  <script>
    (function () {{
      var slides = Array.prototype.slice.call(document.querySelectorAll(".slide"));
      var cur = 0;
      function show(idx) {{
        cur = Math.max(0, Math.min(slides.length - 1, idx));
        slides.forEach(function (s, i) {{ s.classList.toggle("is-active", i === cur); }});
        var c = document.getElementById("slideCounter");
        var f = document.getElementById("stageFill");
        if (c) c.textContent = "Slide " + (cur + 1) + " / " + slides.length;
        if (f) f.style.width = (((cur + 1) / Math.max(1, slides.length)) * 100).toFixed(1) + "%";
      }}
      function setMode(mode) {{
        document.body.classList.remove("stage-mode", "grid-mode");
        var bar = document.getElementById("stageBar");
        var mBtn = document.getElementById("deckModeBtn");
        if (mode === "stage") {{
          document.body.classList.add("stage-mode");
          if (bar) bar.style.display = "flex";
          if (mBtn) mBtn.textContent = "Scroll view";
        }} else if (mode === "grid") {{
          document.body.classList.add("grid-mode");
          if (bar) bar.style.display = "none";
          if (mBtn) mBtn.textContent = "Stage mode";
        }} else {{
          if (bar) bar.style.display = "none";
          if (mBtn) mBtn.textContent = "Stage mode";
        }}
      }}
      slides.forEach(function (s, i) {{
        s.addEventListener("click", function () {{
          if (document.body.classList.contains("grid-mode")) {{
            show(i);
            setMode("stage");
          }}
        }});
      }});
      var prev = document.getElementById("slidePrevBtn");
      var next = document.getElementById("slideNextBtn");
      var mBtn = document.getElementById("deckModeBtn");
      var gBtn = document.getElementById("deckGridBtn");
      if (prev) prev.addEventListener("click", function () {{ show(cur - 1); }});
      if (next) next.addEventListener("click", function () {{ show(cur + 1); }});
      if (mBtn) mBtn.addEventListener("click", function () {{
        setMode(document.body.classList.contains("stage-mode") ? "scroll" : "stage");
      }});
      if (gBtn) gBtn.addEventListener("click", function () {{
        setMode(document.body.classList.contains("grid-mode") ? "stage" : "grid");
      }});
      document.addEventListener("keydown", function (ev) {{
        if (ev.key === "ArrowRight" || ev.key === "PageDown") {{ show(cur + 1); }}
        else if (ev.key === "ArrowLeft" || ev.key === "PageUp") {{ show(cur - 1); }}
        else if (ev.key.toLowerCase() === "g") {{ setMode(document.body.classList.contains("grid-mode") ? "stage" : "grid"); }}
        else if (ev.key.toLowerCase() === "f") {{ if (!document.fullscreenElement && document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(function () {{}}); else if (document.fullscreenElement && document.exitFullscreen) document.exitFullscreen().catch(function () {{}}); }}
      }});
      show(0);
    }})();
  </script>
</body>
</html>
"""
    return _shared_head(title, sd_prefix, extra_css) + body


def build_studio_investor_deck(data: Dict[str, Any]) -> str:
    startups = data["startups"]["startups"]
    names = {s["id"]: s["name"] for s in startups}
    cap = data["cap"]
    trials = data["trials"]["trials"]
    patents = data["patents"]["layers"]
    reg = data["reg"]
    sc = data["sc"]

    w1_rows = "".join(
        f"<tr><td><strong>{_esc(names[p['startup_id']])}</strong></td><td>${p['seed_to_first_revenue_usd_m']}M</td>"
        f"<td>{p['estimated_months_to_first_dollar']} mo</td><td>${p['peak_5yr_arr_illustrative_usd_m']}M</td></tr>"
        for p in cap["startup_capital_profiles"] if p["funding_wave"] == "wave_1_fast_cash"
    )
    comp_cards = "".join(
        f'<div class="pub-box"><h4>{_esc(c["name"])}</h4><p><strong>{_esc(c["market_status"])}</strong> · {_esc(c["headline_capital"])}</p>'
        f'<p style="margin-top:6px;">{_esc(c["capital_lesson_plain"])}</p></div>'
        for c in cap["public_and_private_comps"][:6]
    )
    slides = [
        {
            "kicker": "BCI VENTURE FACTORY THESIS",
            "title": "One Shared Brain-Device Factory Beats 15 Standalone Startups",
            "body": '<p style="font-size:18px;">Standalone brain-implant startups waste years and tens of millions rebuilding the exact same safety checks, FDA folders, and low-power chips. We build that backbone once and launch 15 focused companies on top of it.</p>'
                    '<div class="pub-grid-3" style="margin-top:16px;">'
                    '<div class="pub-box"><h4>15 Internal Startups</h4><p>Spanning fast 510(k) ICU tools, surgical films, OEM chips, ultrasound, and permanent implants.</p></div>'
                    '<div class="pub-box"><h4>23 Real-World Peers Mapped</h4><p>Benchmarked head-to-head against Neuralink, Synchron, Precision, Ceribell, NeuroPace, and SetPoint.</p></div>'
                    '<div class="pub-box"><h4>7 Verified Data Layers</h4><p>Startups, 27 patent families, 30 papers, 22 NCT trials, 9 CMS codes, M&amp;A comps, and supply chain.</p></div></div>',
        },
        {
            "kicker": "THE CORE PROBLEM",
            "title": "Why Building a Brain Startup Usually Takes 7 to 10 Years",
            "body": '<div class="pub-grid-2">'
                    '<div class="pub-box"><h4>1. Every Team Rebuilds the Same Safety Plumbing</h4><p>Heat limits (under 2 C), electrical charge caps, MRI heating checks, and 21 CFR 812 FDA files get rewritten from scratch at every company.</p></div>'
                    '<div class="pub-box"><h4>2. Open-Skull Implants Burn Huge Cash Before Revenue</h4><p>Neuralink has raised over $900M. Most venture funds cannot wait 7 years with zero hospital sales to find out if Medicare will pay.</p></div>'
                    '<div class="pub-box"><h4>3. Single-Source Vendors Stall Hardware</h4><p>Ceramic feedthroughs (26 weeks), neural CMOS chips (24 weeks), and large-animal GLP surgical labs (22 weeks) bottleneck solo teams.</p></div>'
                    '<div class="pub-box"><h4>4. Clearances Without Billing Codes Stall in Hospitals</h4><p>Winning FDA clearance does not guarantee hospital adoption unless an existing CPT, MS-DRG, or NTAP payment rail covers the procedure.</p></div></div>',
        },
        {
            "kicker": "OUR SOLUTION · THE 3-WAVE LADDER",
            "title": "Fast-Cash Class II Tools First, High-Upside Implants Second",
            "body": _svg_three_wave_ladder(cap["startup_capital_profiles"], names) +
                    '<p style="margin-top:12px;">Instead of betting everything on one 7-year brain surgery, Wave 1 software, chips, and bedside ICU tools reach hospital revenue in 6 to 22 months while de-risking the shared platform.</p>',
        },
        {
            "kicker": "WAVE 1 FAST-CASH ENGINE",
            "title": "Five Wave 1 Companies Reach Revenue in 6 to 22 Months",
            "body": f'<div class="pub-table-wrap"><table class="pub-table"><thead><tr><th>Wave 1 Startup</th><th>Est. Capital to 1st Dollar</th><th>Est. Months</th><th>Illustrative 5-Yr ARR</th></tr></thead><tbody>{w1_rows}</tbody></table></div>'
                    '<p style="margin-top:12px;font-size:13.5px;color:var(--muted);">Illustrative commercial planning model — not audited revenue or FDA clearance. Anchored to Ceribell (510(k)) and Precision Neuroscience (K242618) timelines.</p>',
        },
        {
            "kicker": "MARKET PROOF · PUBLIC & PRIVATE COMPS",
            "title": "Real-World Investors & Public Markets Already Price This Ladder",
            "body": f'<div class="pub-grid-3">{comp_cards}</div>',
        },
        {
            "kicker": "PATENT REALITY (NOT LEGAL ADVICE)",
            "title": "Where Patents Are Crowded vs. Where We Have Clear Room",
            "body": '<div class="pub-grid-2">' + "".join(
                f'<div class="pub-box"><h4>{_esc(l["name"])}</h4><p><strong>Crowdedness:</strong> {l["crowdedness_score_0_to_100"]}/100 · <strong>Open Space:</strong> {l["white_space_score_0_to_100"]}/100</p>'
                f'<p style="margin-top:6px;">{_esc((l.get("design_around_notes") or [""])[0])}</p></div>'
                for l in patents[:4]
            ) + '</div>',
        },
        {
            "kicker": "SCIENCE REALITY CHECK",
            "title": "Separating Clinic-Ready Science from Lab-Only Hype",
            "body": '<div class="pub-grid-2">'
                    '<div class="pub-box"><h4>Clinic-Ready Now</h4><ul>'
                    '<li>5-minute nurse-applied ICU seizure EEG (Ceribell DECIDE)</li>'
                    '<li>30-day thin-film cortical mapping (Precision K242618)</li>'
                    '<li>Closed-loop epilepsy brain implants (NeuroPace P100026)</li>'
                    '<li>Bioelectronic vagus-nerve arthritis implants (SetPoint P240039)</li>'
                    '<li>Dry-AMD subretinal reading chips (Science PRIMAvera)</li></ul></div>'
                    '<div class="pub-box"><h4>Still Lab-Only (Needs Longer Horizon)</h4><ul>'
                    '<li>Living cell-hybrid neural interfaces (dual CDRH+CBER)</li>'
                    '<li>10-year zero-drift 1,000-channel wireless spike implants</li>'
                    '<li>Outpatient non-ablative deep-brain ultrasound coverage</li></ul></div></div>',
        },
        {
            "kicker": "HUMAN CLINICAL TRIAL BAR",
            "title": "22 Verified ClinicalTrials.gov Studies Define the Target Endpoints",
            "body": '<div class="pub-grid-2">' + "".join(
                f'<div class="pub-box"><h4>{_esc(t["nct_id"])} · {_esc(t["short_name"])}</h4>'
                f'<p><strong>{_esc(t["stage_label"])}</strong> ({_esc(t["enrollment_summary"])})</p>'
                f'<p style="margin-top:4px;">{_esc(t["verified_readout_or_bar"])}</p></div>'
                for t in trials[:4]
            ) + '</div>',
        },
        {
            "kicker": "FDA & MEDICARE PAYMENT MATH",
            "title": "Every Startup Maps to a Real FDA Path & Hospital Payment Rail",
            "body": '<div class="pub-grid-2">' + "".join(
                f'<div class="pub-box"><h4>{_esc(c["code"])}</h4><p>{_esc(c["plain_description"])}</p>'
                f'<p style="margin-top:6px;"><strong>Why Hospitals Care:</strong> {_esc(c["hospital_economics_plain"])}</p></div>'
                for c in reg["reimbursement_codes"][:4]
            ) + '</div>',
        },
        {
            "kicker": "STRATEGIC EXITS",
            "title": "Six Medtech Majors Actively Acquire Proven Neurotech Franchises",
            "body": '<div class="pub-grid-3">' + "".join(
                f'<div class="pub-box"><h4>{_esc(a["name"])}</h4><p><strong>Benchmark:</strong> {_esc(a["verified_ma_benchmark"])}</p>'
                f'<p style="margin-top:6px;">{_esc(a["trigger_milestone_plain"])}</p></div>'
                for a in cap["strategic_acquirers"]
            ) + '</div>',
        },
        {
            "kicker": "OPERATIONAL ADVANTAGE",
            "title": "Shared Factories, Shared Chips & Shared GLP Lab Contracts",
            "body": '<div class="pub-grid-2">' + "".join(
                f'<div class="pub-box"><h4>{_esc(n["name"])} ({n["typical_lead_time_weeks"]} wks)</h4>'
                f'<p>{_esc(n["shared_pooling_opportunity_plain"])}</p></div>'
                for n in sc["supply_chain_nodes"][:4]
            ) + '</div>',
        },
        {
            "kicker": "CAPITAL ALLOCATION & NEXT STEPS",
            "title": "A $120M Studio Envelope Funds 7 Startups Through First Revenue",
            "body": '<div class="pub-grid-2">'
                    '<div class="pub-box"><h4>Immediate Wave 1 + Wave 2 Deployment ($98.5M)</h4><p>Funds all 5 fast-cash Wave 1 companies (IDE-Pilot QMS, NeuroASIC Forge, RapidEEG ICU, CortexFilm Studio, OptiNeuro ICU) plus SonoFocus OS and RetinaPulse Clinical, leaving $21.5M in reserve.</p></div>'
                    '<div class="pub-box"><h4>Truth-in-Evidence &amp; Live Diligence Room</h4><p>Every assumption, NCT ID, FDA code, and SHA-256 checksum can be audited live in our 7-Layer Atlas, 38 standalone memos, and 8-tool MCP server.</p></div></div>',
        },
    ]
    return _render_deck_html(
        "BCI Venture Factory — Studio Investor Deck",
        "12 plain-English slides explaining the 3-wave portfolio strategy, market comps, patent room, and capital efficiency.",
        slides,
    )


def build_hospital_acquirer_deck(data: Dict[str, Any]) -> str:
    reg = data["reg"]
    cap = data["cap"]
    sc = data["sc"]
    trials = data["trials"]["trials"]
    slides = [
        {
            "kicker": "HOSPITAL & STRATEGIC PARTNER BRIEF",
            "title": "Why Hospitals Buy Our Tools — And Why Medtech Majors Acquire Them",
            "body": '<p style="font-size:18px;">Hospital leaders do not buy brain technology because it sounds futuristic. They buy when a device saves ICU bed days, speeds up brain surgery, bills under an existing Medicare code, and keeps patients safe.</p>',
        },
        {
            "kicker": "ICU & OR PAIN POINTS",
            "title": "Three Expensive Daily Problems Inside Every Neuro Hospital",
            "body": '<div class="pub-grid-3">'
                    '<div class="pub-box"><h4>Silent ICU Seizures</h4><p>Waiting 4 to 12 hours for a standard EEG tech risks brain injury and triggers $25k+ emergency transfers. RapidEEG ICU answers in 5 minutes.</p></div>'
                    '<div class="pub-box"><h4>Slow Brain Tumor Mapping</h4><p>Coarse surgical grids slow awake tumor operations. Thin-film 1,024-channel mapping (like K242618) locates speech borders faster.</p></div>'
                    '<div class="pub-box"><h4>High-Cost Chronic Care</h4><p>Drug-resistant epilepsy, severe paralysis, and biologic-refractory arthritis cost payers $60k-$100k+ per patient every year.</p></div></div>',
        },
        {
            "kicker": "PROVEN MEDICARE BILLING RAILS",
            "title": "Existing CPT & MS-DRG Codes Protect Hospital Margin on Day 1",
            "body": '<div class="pub-grid-2">' + "".join(
                f'<div class="pub-box"><h4>{_esc(c["code"])}</h4><p>{_esc(c["plain_description"])}</p><p style="margin-top:4px;">{_esc(c["hospital_economics_plain"])}</p></div>'
                for c in reg["reimbursement_codes"][:4]
            ) + '</div>',
        },
        {
            "kicker": "IMPLANTABLE HOSPITAL ECONOMICS",
            "title": "High-Value Inpatient & Outpatient Neurosurgical Payment Rails",
            "body": '<div class="pub-grid-2">' + "".join(
                f'<div class="pub-box"><h4>{_esc(c["code"])}</h4><p>{_esc(c["plain_description"])}</p><p style="margin-top:4px;">{_esc(c["hospital_economics_plain"])}</p></div>'
                for c in reg["reimbursement_codes"][4:8]
            ) + '</div>',
        },
        {
            "kicker": "FDA PRECEDENT LADDER",
            "title": "Real 2024-2026 FDA Clearances De-Risk Every Modality",
            "body": '<div class="pub-grid-2">'
                    '<div class="pub-box"><h4>Class II Fast Clearances</h4><p><strong>Precision K242618</strong> (30-day cortical film, 2025), <strong>Ceribell K241589/K251936/K261101</strong> (ICU EEG &amp; delirium), and <strong>ONWARD DEN240014</strong> (De Novo spinal rehab, 2024).</p></div>'
                    '<div class="pub-box"><h4>Class III Full Approvals</h4><p><strong>SetPoint P240039</strong> (vagus-nerve arthritis PMA, July 2025), <strong>NeuroPace P100026</strong> (epilepsy RNS), and <strong>Insightec P150038</strong> (focused ultrasound).</p></div></div>',
        },
        {
            "kicker": "CLINICAL EVIDENCE BENCHMARKS",
            "title": "Built to Match or Beat Verified ClinicalTrials.gov Safety Bars",
            "body": '<div class="pub-grid-2">' + "".join(
                f'<div class="pub-box"><h4>{_esc(t["nct_id"])} · {_esc(t["short_name"])}</h4><p>{_esc(t["primary_endpoint_plain"])}</p></div>'
                for t in trials[7:11]
            ) + '</div>',
        },
        {
            "kicker": "ANCHOR TRIAL CENTERS",
            "title": "Six Premier US Neurosurgery & Neuro-ICU Trial Partners",
            "body": '<div class="pub-grid-3">' + "".join(
                f'<div class="pub-box"><h4>{_esc(st["name"])}</h4><p><strong>{_esc(st["location"])}</strong> · {_esc(st["specialty"])}</p></div>'
                for st in sc["clinical_trial_sites"]
            ) + '</div>',
        },
        {
            "kicker": "MEDTECH ACQUIRER FIT (PART 1)",
            "title": "Natural Bolt-On Acquisitions for Boston Scientific, Medtronic & Stryker",
            "body": '<div class="pub-grid-3">' + "".join(
                f'<div class="pub-box"><h4>{_esc(a["name"])}</h4><p>{_esc(a["verified_ma_benchmark"])}</p><p style="margin-top:6px;">{_esc(a["trigger_milestone_plain"])}</p></div>'
                for a in cap["strategic_acquirers"][:3]
            ) + '</div>',
        },
        {
            "kicker": "MEDTECH ACQUIRER FIT (PART 2)",
            "title": "Natural Bolt-On Acquisitions for Abbott, LivaNova & Integra/Natus",
            "body": '<div class="pub-grid-3">' + "".join(
                f'<div class="pub-box"><h4>{_esc(a["name"])}</h4><p>{_esc(a["verified_ma_benchmark"])}</p><p style="margin-top:6px;">{_esc(a["trigger_milestone_plain"])}</p></div>'
                for a in cap["strategic_acquirers"][3:6]
            ) + '</div>',
        },
        {
            "kicker": "HOW TO PARTNER",
            "title": "Three Ways Hospitals & Strategic Buyers Work With Us Today",
            "body": '<div class="pub-grid-3">'
                    '<div class="pub-box"><h4>1. Pilot Fast Class II Tools</h4><p>Evaluate RapidEEG ICU and CortexFilm Studio workflows using our pre-built clinical economics models.</p></div>'
                    '<div class="pub-box"><h4>2. Co-Sponsor EFS / IDE Trials</h4><p>Use our ready-to-audit 14-document IDE evidence folder to cut IRB and FDA Q-Sub preparation time in half.</p></div>'
                    '<div class="pub-box"><h4>3. License Shared Silicon &amp; QMS</h4><p>Adopt NeuroASIC Forge AFE dies or IDE-Pilot QMS software across your internal neuromodulation pipeline.</p></div></div>',
        },
    ]
    return _render_deck_html(
        "Hospital ROI & Medtech Acquirer Deck",
        "10 plain-English slides covering Medicare billing codes, hospital purchasing math, anchor trial sites, and strategic M&A fit.",
        slides,
    )


def build_technical_regulatory_deck(data: Dict[str, Any]) -> str:
    patents = data["patents"]["layers"]
    sc = data["sc"]
    reg = data["reg"]
    slides = [
        {
            "kicker": "TECHNICAL & REGULATORY DILIGENCE",
            "title": "Inside the 7-Layer Verification OS & Engineering Guardrails",
            "body": '<p style="font-size:18px;">This deck explains in plain technical terms how NeuroForge OS checks brain-device physics, tracks patent boundaries, manages physical manufacturing lead times, and locks every record with SHA-256 verification.</p>',
        },
        {
            "kicker": "ENGINEERING SAFETY FIRST",
            "title": "188 Deterministic Physics, Signal & Regulatory Tools",
            "body": '<div class="pub-grid-2">'
                    '<div class="pub-box"><h4>Hard Physics Shutoffs</h4><p>Every implant design is checked against the 2.0 C brain heating cap, Shannon electrical charge-density limits, MRI RF heating, and ISO 10993 biocompatibility rules.</p></div>'
                    '<div class="pub-box"><h4>Automated FDA IDE Evidence</h4><p>Generates traceable 21 CFR 812/820 Design History File drafts, Q-Sub packages, and PCCP decoder drift logs before touching animal labs.</p></div></div>',
        },
        {
            "kicker": "PATENT LAYERS 1-3 (NOT LEGAL ADVICE)",
            "title": "Electrodes, Hermetic Packaging & Wireless Power Boundaries",
            "body": '<div class="pub-grid-3">' + "".join(
                f'<div class="pub-box"><h4>{_esc(l["name"])}</h4><p><strong>Crowd:</strong> {l["crowdedness_score_0_to_100"]}/100 · <strong>Open:</strong> {l["white_space_score_0_to_100"]}/100</p>'
                f'<p style="margin-top:6px;">{_esc((l.get("design_around_notes") or [""])[0])}</p></div>'
                for l in patents[:3]
            ) + '</div>',
        },
        {
            "kicker": "PATENT LAYERS 4-6 (NOT LEGAL ADVICE)",
            "title": "CMOS Chips, Closed-Loop Stimulation & Focused Ultrasound",
            "body": '<div class="pub-grid-3">' + "".join(
                f'<div class="pub-box"><h4>{_esc(l["name"])}</h4><p><strong>Crowd:</strong> {l["crowdedness_score_0_to_100"]}/100 · <strong>Open:</strong> {l["white_space_score_0_to_100"]}/100</p>'
                f'<p style="margin-top:6px;">{_esc((l.get("design_around_notes") or [""])[0])}</p></div>'
                for l in patents[3:6]
            ) + '</div>',
        },
        {
            "kicker": "FIVE FDA LANES",
            "title": "Matching Each Hardware Class to the Fastest Valid FDA Lane",
            "body": '<div class="pub-table-wrap"><table class="pub-table"><thead><tr><th>FDA Lane</th><th>Typical Years</th><th>Typical Cost</th><th>Clinical Burden</th></tr></thead><tbody>' + "".join(
                f"<tr><td><strong>{_esc(p['name'])}</strong></td><td>{p['typical_years_to_clearance']} yrs</td><td>~${p['typical_evidence_cost_usd_m']}M</td><td>{p['clinical_trial_burden_0_to_100']}/100</td></tr>"
                for p in reg["pathways"]
            ) + '</tbody></table></div>',
        },
        {
            "kicker": "MANUFACTURING REALITY",
            "title": "Six Physical Supply-Chain Lead Times We Plan Around Early",
            "body": '<div class="pub-grid-3">' + "".join(
                f'<div class="pub-box"><h4>{_esc(n["name"])}</h4><p><strong>{n["typical_lead_time_weeks"]} weeks</strong> · Risk {n["bottleneck_risk_0_to_100"]}/100</p>'
                f'<p style="margin-top:6px;">{_esc(n["shared_pooling_opportunity_plain"])}</p></div>'
                for n in sc["supply_chain_nodes"]
            ) + '</div>',
        },
        {
            "kicker": "PROGRAMMATIC & AGENT ACCESS",
            "title": "8-Tool JSON-RPC 2.0 MCP Server & Zero-Dependency Python SDK",
            "body": '<div class="pub-grid-2">'
                    '<div class="pub-box"><h4>Live MCP Endpoint (POST /atlas/mcp)</h4><p>Exposes <code>atlas_search</code>, <code>atlas_get_dossier</code>, <code>atlas_compare_startups</code>, <code>atlas_check_patent_layer</code>, <code>atlas_simulate_portfolio</code>, <code>atlas_supply_chain_bottlenecks</code>, <code>atlas_score_new_venture</code>, and <code>atlas_verify_integrity</code>.</p></div>'
                    '<div class="pub-box"><h4>Typed Python SDK (packages/atlas_sdk)</h4><p>Zero external dependencies. Lets diligence engineers, scripts, and CI gates query all 7 layers offline in milliseconds.</p></div></div>',
        },
        {
            "kicker": "CRYPTOGRAPHIC INTEGRITY",
            "title": "SHA-256 Provenance Manifest Prevents Silent Data Drift",
            "body": '<div class="pub-box"><h4>Live Verification via GET /atlas/manifest</h4>'
                    '<p>Every canonical JSON dataset in <code>atlas_data/</code>, its static mirror in <code>docs/atlas_data/</code>, and all 38 standalone diligence memos in <code>docs/memos/</code> are hashed with SHA-256 and verified on every GitHub Actions CI run.</p></div>',
        },
        {
            "kicker": "STRICT TRUTH-IN-EVIDENCE",
            "title": "Clear Boundaries Between Public Facts and Engineering Models",
            "body": '<div class="pub-grid-2">'
                    '<div class="pub-box"><h4>Verified Public Records</h4><p>Tagged <code>verified_primary_public</code>: exact USPTO patent numbers, paper DOIs, ClinicalTrials.gov NCT IDs, FDA K/DEN/P numbers, CMS codes, and public funding rounds.</p></div>'
                    '<div class="pub-box"><h4>Internal Models &amp; Plans</h4><p>Tagged <code>in_silico_engineering_model</code> or <code>illustrative_commercial_model</code>: never presented as FDA clearances, human outcomes, or audited revenue.</p></div></div>',
        },
        {
            "kicker": "VERIFIED BY AUTOMATED CI",
            "title": "Every Commit Passes 57 Factory Suites + Playwright DPR-2",
            "body": '<div class="pub-box"><h4>Continuous Quality Gate</h4>'
                    '<p>GitHub Actions runs all 57 NeuroForge OS factory suites, 188 MCP tool checks, 8 Atlas MCP tool checks, schema/cliché lints, and headless Chromium DPR-2 visual checks (Light, Warm Dark, Mobile, Print) on every push.</p></div>',
        },
    ]
    return _render_deck_html(
        "Technical & Regulatory Diligence Deck",
        "10 plain-English slides covering physics safety gates, patent design-around, FDA lanes, supply-chain pooling, MCP SDK, and SHA-256 verification.",
        slides,
    )


def build_hard_questions_deck() -> str:
    slides = [
        {
            "kicker": "DECK D · FIRST-PRINCIPLES REALITY CHECK",
            "title": "The 7 Hard Real-World Questions Every Brain Startup Must Answer",
            "body": '<p style="font-size:18px;">Almost every pitch deck talks about Day-1 lab demos and giant disease totals. Hospital doctors, patients, and experienced investors ask 7 much harder questions before they say yes.</p>',
        },
        {
            "kicker": "QUESTION 1 · YEAR 3 TO YEAR 10",
            "title": "What Happens When Scar Tissue Forms & Batteries Wear Out?",
            "body": _svg_ten_year_lifecycle() +
                    '<p style="margin-top:12px;">The brain wraps foreign wires in scar tissue and wires flex with every heartbeat. Modular skull/chest hubs let doctors swap worn electronics without disturbing brain tissue.</p>',
        },
        {
            "kicker": "QUESTION 2 · THE HONEST PATIENT FUNNEL",
            "title": "Why '1 Million Patients' Shrinks to ~10,000 in Years 1 to 3",
            "body": _svg_honest_patient_funnel() +
                    '<p style="margin-top:10px;">A real business must make money on the 1% to 2% of patients who pass safety rules, live near a trained center, want surgery, and get insurer approval.</p>',
        },
        {
            "kicker": "QUESTION 3 · 7:00 AM WORKFLOW",
            "title": "Can a Tired Nurse or Family Caregiver Run It Without a PhD?",
            "body": '<div class="pub-grid-3">'
                    '<div class="pub-box"><h4>ICU Nurse (5 Minutes)</h4><p>RapidEEG ICU headband goes on in 5 minutes with zero hair shaving and zero special tech setup.</p></div>'
                    '<div class="pub-box"><h4>Neurosurgeon (Zero Extra OR Drag)</h4><p>CortexFilm Studio and VenoLink Stent-16 fit existing tumor-mapping and stroke-catheter lab routines.</p></div>'
                    '<div class="pub-box"><h4>Family Caregiver (One Button)</h4><p>Home implants must charge wirelessly and wake up with one button—never 30 minutes of daily wiring.</p></div></div>',
        },
        {
            "kicker": "QUESTION 4 · SIGNAL DRIFT",
            "title": "How Do You Handle Brain Signals That Shift Every Week?",
            "body": '<div class="pub-grid-2">'
                    '<div class="pub-box"><h4>Why Signals Drift</h4><p>Sleep, medication, tiny implant shifts, and natural brain rewiring change neuron firing patterns week to week.</p></div>'
                    '<div class="pub-box"><h4>Safe Auto-Tuning (FDA PCCP)</h4><p>Background recalibration removes daily dot-staring chores while staying inside strict FDA Predetermined Change Control safety bounds.</p></div></div>',
        },
        {
            "kicker": "QUESTION 5 · OUTSIDE THE LAB",
            "title": "MRIs, Falls, Fever & Airport Scanners in Everyday Life",
            "body": '<div class="pub-grid-2">'
                    '<div class="pub-box"><h4>MRI Heating Physics</h4><p>Metal leads inside a 1.5T or 3T MRI magnet act like an antenna. Designing MRI-conditional leads upfront prevents painful post-trial redesigns.</p></div>'
                    '<div class="pub-box"><h4>Physical &amp; Radio Durability</h4><p>Cranial housings must survive real-world bumps and reject everyday electromagnetic noise from phones and store security gates.</p></div></div>',
        },
        {
            "kicker": "QUESTION 6 · WIRELESS CYBERSECURITY",
            "title": "Stopping Bad Radio Signals & Protecting Brain-Data Ownership",
            "body": '<div class="pub-grid-2">'
                    '<div class="pub-box"><h4>Hardware Safety Clamps (FDA 524B)</h4><p>Signed firmware, encrypted links, and physical current/heat shutoff circuits ensure no remote radio attack can deliver an unsafe pulse.</p></div>'
                    '<div class="pub-box"><h4>Local-First Data Ownership</h4><p>Raw brain signals stay under patient control and decode locally—never locked behind a mandatory cloud subscription.</p></div></div>',
        },
        {
            "kicker": "QUESTION 7 · COMPANY CONTINUITY",
            "title": "What Happens to Implanted Patients If a Startup Shuts Down?",
            "body": '<div class="pub-grid-2">'
                    '<div class="pub-box"><h4>The Historical Warning</h4><p>Early retinal-implant patients lost technical support when a pioneer company ran out of cash—making IRBs and patients rightly cautious.</p></div>'
                    '<div class="pub-box"><h4>The Keep-It-Running Compact</h4><p>Escrowed firmware keys, offline local fallback mode, and a ring-fenced maintenance reserve turn patient trust into faster IRB approval.</p></div></div>',
        },
        {
            "kicker": "HOW WE ENGINEER FOR ALL 7",
            "title": "Built Into Our Shared Platform Before First-in-Human Surgery",
            "body": '<div class="pub-box"><h4>Platform-Wide Guardrails</h4>'
                    '<p>Because all 15 NeuroForge startups share the same 188 physics/safety checks, FDA IDE QMS templates, MRI/thermal models, and local-first decoder architecture, every team answers all 7 hard questions from Day 1 instead of patching them in Year 5.</p></div>',
        },
        {
            "kicker": "AUDIT EVERYTHING LIVE",
            "title": "Read the Full 15-Chapter White Paper & Live 7-Layer Atlas",
            "body": '<div class="pub-box"><h4>Direct Links</h4>'
                    '<p><a href="../BCI_ATLAS_WHITEPAPER.html" style="color:var(--rust-dark);font-weight:700;">15-Chapter Plain-English White Paper &rarr;</a> &middot; '
                    '<a href="../BCI_INTELLIGENCE_ATLAS.html" style="color:var(--rust-dark);font-weight:700;">Live 7-Layer BCI Intelligence Atlas &rarr;</a> &middot; '
                    '<a href="index.html" style="color:var(--rust-dark);font-weight:700;">All 19 Executive &amp; Startup Decks &rarr;</a></p></div>',
        },
    ]
    return _render_deck_html(
        "The 7 Hard Real-World Questions — First-Principles BCI Deck",
        "10 plain-English slides covering 10-year implant reality, the honest patient funnel, nurse/caregiver workflow, signal drift, MRIs, cybersecurity, and patient continuity.",
        slides,
    )


def build_startup_deck(s: Dict[str, Any], d: Dict[str, Any], names: Dict[str, str]) -> str:
    pb = s["playbook"]
    pat = d["patent_summary"]
    lit = d["literature_summary"]
    ct = d["clinical_trials_summary"]
    reg = d["regulatory_summary"]
    cap = d["capital_summary"]
    sc = d["supply_chain_summary"]

    peers_str = ", ".join(names.get(pid, pid) for pid in s.get("peer_links", [])) or "Open modality wedge"
    trials_li = "".join(
        f'<li><strong>{_esc(t["nct_id"])}</strong> ({_esc(t["stage_label"])}): {_esc(t["short_name"])} — {_esc(t["enrollment_summary"])}</li>'
        for t in ct.get("trials", [])
    ) or "<li>No direct NCT trial linked yet for this modality.</li>"
    nodes_li = "".join(
        f'<li><strong>{_esc(n["name"])}</strong> — {n["lead_time_weeks"]} weeks lead time (risk {n["bottleneck_risk"]}/100)</li>'
        for n in sc.get("nodes", [])
    ) or "<li>Standard medical contract manufacturing supply chain.</li>"
    sites_str = ", ".join(f"{st['name']} ({st['location']})" for st in sc.get("target_sites", [])) or "Leading US academic neurosurgery centers"

    slides = [
        {
            "kicker": f"STARTUP DEAL DECK · {s['modality_label'].upper()}",
            "title": f"{s['name']} — Plain-English Executive Brief",
            "body": f'<p style="font-size:18px;">{_esc(pb["problem_solved"])}</p>'
                    f'<div class="pub-box" style="margin-top:14px;"><h4>{_esc(H.LBL_STAGE)}</h4><p>{_esc(s["stage_summary"])}</p>'
                    f'<p style="margin-top:6px;"><strong>{_esc(H.LBL_ROUTE)}:</strong> {_esc(H.route_text(s))}</p>'
                    f'<p style="margin-top:8px;"><a href="../startups/{_esc(s["id"])}.html" style="color:var(--rust-dark);font-weight:700;">{_esc(H.PRODUCT_PAGE_TEXT)}</a></p></div>',
        },
        {
            "kicker": "WHY IT IS HARD & OUR EDGE",
            "title": "The Real Engineering Bottleneck — And How We Solve It",
            "body": f'<div class="pub-grid-2"><div class="pub-box"><h4>Why It Is Actually Hard</h4><p>{_esc(pb["why_hard"])}</p></div>'
                    f'<div class="pub-box"><h4>Our Planned Advantage (computer model only)</h4><p>{_esc(pb["unique_value"])}</p></div></div>',
        },
        {
            "kicker": "BUYER, MONEY & CHANNELS",
            "title": "Who Pays, Why They Care & How We Reach Them",
            "body": f'<div class="pub-grid-2"><div class="pub-box"><h4>Target Buyer &amp; Intended Value</h4><p><strong>{_esc(pb["target_buyer"])}</strong> — {_esc(H.LBL_BENEFIT)}: {_esc(pb["why_care_and_buyer"])}</p></div>'
                    f'<div class="pub-box"><h4>{_esc(H.LBL_MONEY)}</h4><p>{_esc(pb["monetization"])}</p>'
                    f'<ul style="margin-top:8px;">{"".join(f"<li>{_esc(c)}</li>" for c in pb["distribution_channels"])}</ul></div></div>',
        },
        {
            "kicker": "COMPETITION & PATENT ROOM",
            "title": f"Peers ({peers_str}) & Patent Design-Around",
            "body": f'<div class="pub-grid-2"><div class="pub-box"><h4>Nearest Real-World Peers</h4><p>{_esc(peers_str)}</p></div>'
                    f'<div class="pub-box"><h4>Patent Crowdedness &amp; Design-Around</h4>'
                    f'<p><strong>Crowdedness:</strong> {pat["max_crowdedness_0_to_100"]}/100 · <strong>Open Space:</strong> {pat["max_white_space_0_to_100"]}/100</p>'
                    f'<p style="margin-top:6px;">{_esc((pat.get("design_around_alerts") or [""])[0])}</p></div></div>',
        },
        {
            "kicker": "SCIENCE & CLINICAL TRIAL BAR",
            "title": "Published Science Signals & Other Companies' Trials",
            "body": f'<div class="pub-grid-2"><div class="pub-box"><h4>Science Tailwinds vs. Threats</h4>'
                    f'<p><strong>{lit["accelerating_count"]}</strong> linked tailwinds (<strong>{lit["clinic_ready_count"]}</strong> clinic-ready) · <strong>{lit["threatening_count"]}</strong> threats.</p></div>'
                    f'<div class="pub-box"><h4>Other Companies&#x27; ClinicalTrials.gov Studies (benchmarks, not ours)</h4><ul>{trials_li}</ul></div></div>',
        },
        {
            "kicker": "FDA PATH & HOSPITAL BILLING",
            "title": "Planned FDA Route, Billing Codes & Intended Hospital Benefit",
            "body": f'<div class="pub-grid-2"><div class="pub-box"><h4>Planned FDA Route (not filed) &amp; Precedent</h4><p><strong>{_esc(H.LBL_ROUTE)}: {_esc(H.route_text(s, reg["fda_pathway_name"]))}</strong></p>'
                    f'<p style="margin-top:6px;"><strong>{_esc(H.LBL_PRECEDENT)}:</strong> {_esc(reg["nearest_fda_precedent"])}</p></div>'
                    f'<div class="pub-box"><h4>Billing Codes It Plans to Use &amp; Intended Benefit</h4><p>{"".join(f"<span class=pub-badge>{_esc(c)}</span>" for c in reg["target_billing_codes"])}</p>'
                    f'<p style="margin-top:6px;"><strong>{_esc(H.LBL_BENEFIT)}:</strong> {_esc(reg["hospital_roi_driver_plain"])}</p>'
                    f'<p style="margin-top:6px;font-size:13px;color:var(--muted);"><strong>Main Bottleneck:</strong> {_esc(reg["biggest_reimbursement_bottleneck"])}</p></div></div>',
        },
        {
            "kicker": "SUPPLY CHAIN & TRIAL SITES",
            "title": "Manufacturing Lead Times & Anchor Hospital Sites",
            "body": f'<div class="pub-grid-2"><div class="pub-box"><h4>Shared Supply-Chain Nodes</h4><ul>{nodes_li}</ul></div>'
                    f'<div class="pub-box"><h4>Target US Academic Trial Centers</h4><p>{_esc(sites_str)}</p></div></div>',
        },
        {
            "kicker": "CAPITAL PLAN & STRATEGIC EXITS",
            "title": "Example Budget, Timeline & Possible Acquirers",
            "body": f'<div class="pub-grid-2"><div class="pub-box"><h4>Example Capital Plan (example figures, not a forecast)</h4>'
                    f'<p><strong>{_esc(H.LBL_BUDGET)}:</strong> ~${cap.get("seed_to_first_revenue_usd_m")}M · <strong>{_esc(H.LBL_MONTHS)}:</strong> {reg.get("estimated_months_to_first_dollar")} mo · <strong>Clinical Risk:</strong> {cap.get("clinical_risk_0_to_100")}/100</p>'
                    f'<p style="margin-top:6px;"><strong>{_esc(H.LBL_CAP_NOTE)}:</strong> {_esc(cap.get("capital_note_plain", ""))}</p></div>'
                    f'<div class="pub-box"><h4>{_esc(H.LBL_ACQUIRERS)}</h4><p>{_esc(", ".join(cap.get("likely_strategic_acquirers", [])) or "Specialty medtech acquirers")}</p>'
                    f'<p style="margin-top:8px;"><a href="../memos/{_esc(s["id"])}.html" style="color:var(--rust-dark);font-weight:700;">Open Full 7-Layer Diligence Memo &rarr;</a></p></div></div>',
        },
    ]
    # Every slide body above shows data fields verbatim; the labels around them are the honest framing for an idea
    # that is untested in people, has filed nothing with a regulator and has no sales.
    return _render_deck_html(
        f"{s['name']} — 8-Slide Plain-English Deal Deck",
        f"Data-driven 8-slide brief for {s['name']} ({s['modality_label']}), synced directly from atlas_data/*.json.",
        slides,
    )


def build_decks_index(ours: List[Dict[str, Any]]) -> str:
    extra_css = ".idx-shell { max-width: 1020px; margin: 0 auto; padding: 26px 18px 64px; display: flex; flex-direction: column; gap: 18px; }"
    startup_cards = "".join(
        f'<div class="pub-box"><h4><a href="{_esc(s["id"])}.html" style="color:var(--rust-dark);text-decoration:none;">{_esc(s["name"])} &rarr;</a></h4>'
        f'<p style="font-size:12.5px;color:var(--muted);margin-bottom:6px;">{_esc(s["modality_label"])} · {_esc(H.route_label(s))}</p>'
        f'<p>{_esc(s["playbook"]["problem_solved"][:135])}...</p></div>'
        for s in ours
    )
    body = f"""
<body>
  <header class="pub-top no-print">
    <div>
      <a href="../BCI_INTELLIGENCE_ATLAS.html">&larr; 7-Layer BCI Intelligence Atlas</a>
      <a href="../BCI_ATLAS_WHITEPAPER.html">Flagship White Paper</a>
      <a href="../memos/index.html">38 Diligence Memos</a>
    </div>
    <button type="button" class="pub-btn" id="pubThemeBtn">Warm dark</button>
  </header>
  <main class="idx-shell">
    <section class="pub-box" style="background:var(--paper);border-top:4px solid var(--rust);padding:22px 24px;">
      <p style="margin:0 0 6px;font-family:var(--font-mono);font-size:12px;color:var(--rust-dark);">FIRST-PRINCIPLES PUBLICATIONS HUB · ZERO BUZZWORDS</p>
      <h1 style="margin:0 0 8px;font-family:var(--font-display);font-size:32px;">Plain-English White Paper &amp; 19 Executive Decks</h1>
      <p style="margin:0;">Every document below is generated directly from our verified 7-layer Atlas (38 startups, 27 patent families, 30 papers, 22 NCT trials, 9 CMS billing codes, M&amp;A comps, and supply chain). Press Print on any deck for clean 1-slide-per-page PDF export.</p>
    </section>

    <section class="pub-grid-2">
      <div class="pub-box" style="background:var(--paper);">
        <h3><a href="../BCI_ATLAS_WHITEPAPER.html" style="color:var(--rust-dark);text-decoration:none;">Flagship White Paper (15 Chapters) &rarr;</a></h3>
        <p>The State of Brain-Computer Interfaces (2026): Science, Patents, Trials, Hospital Economics &amp; the 7 Hard Real-World Questions in plain everyday English.</p>
      </div>
      <div class="pub-box" style="background:var(--paper);">
        <h3><a href="studio-investor-deck.html" style="color:var(--rust-dark);text-decoration:none;">Deck A · Studio Investor Deck (12 Slides) &rarr;</a></h3>
        <p>Why one shared brain-device factory beats 15 standalone startups, featuring the 3-Wave Cash-Flow Ladder and $120M studio allocation.</p>
      </div>
      <div class="pub-box" style="background:var(--paper);">
        <h3><a href="hospital-acquirer-deck.html" style="color:var(--rust-dark);text-decoration:none;">Deck B · Hospital &amp; Acquirer Deck (10 Slides) &rarr;</a></h3>
        <p>Medicare billing codes, hospital purchasing math, 6 anchor trial centers, and bolt-on M&amp;A fit for Boston Scientific, Medtronic, Stryker, and Abbott.</p>
      </div>
      <div class="pub-box" style="background:var(--paper);">
        <h3><a href="technical-regulatory-deck.html" style="color:var(--rust-dark);text-decoration:none;">Deck C · Technical &amp; Regulatory Deck (10 Slides) &rarr;</a></h3>
        <p>188 physics/safety tools, 6 patent design-around layers, supply-chain lead times, 8-tool MCP server, and SHA-256 verification.</p>
      </div>
      <div class="pub-box" style="background:var(--paper);grid-column:1 / -1;border-left:4px solid var(--rust);">
        <h3><a href="real-world-hard-questions-deck.html" style="color:var(--rust-dark);text-decoration:none;">Deck D · The 7 Hard Real-World Questions (10 Slides) &rarr;</a></h3>
        <p>10-year scar tissue &amp; battery reality, the honest patient funnel, 7:00 AM nurse/caregiver workflow, weekly signal drift, MRI safety, FDA 524B cybersecurity, and bankruptcy protection.</p>
      </div>
    </section>

    <section>
      <h2 style="font-family:var(--font-display);margin:8px 0 12px;">15 Per-Startup Plain-English Deal Decks (8 Slides Each)</h2>
      <div class="pub-grid-3">{startup_cards}</div>
    </section>
  </main>
  {_theme_script()}
</body>
</html>
"""
    return _shared_head("Plain-English BCI White Paper & 18 Executive Decks · NeuroForge OS", "../", extra_css) + body


def main(startup_decks_only: bool = False) -> int:
    """startup_decks_only=True rewrites only the 15 studio-idea decks (docs/decks/<id>.html), leaving the white paper,
    master decks and docs/decks/index.html (which later passes have enhanced) untouched."""
    data = {
        "startups": _load("startups.json"),
        "patents": _load("patents.json"),
        "literature": _load("literature.json"),
        "trials": _load("clinical_trials.json"),
        "reg": _load("regulatory_reimbursement.json"),
        "cap": _load("capital_ma.json"),
        "sc": _load("supply_chain_sites.json"),
        "matrix": _load("strategy_matrix.json"),
    }
    DECKS_DIR.mkdir(parents=True, exist_ok=True)
    startups = data["startups"]["startups"]
    names = {s["id"]: s["name"] for s in startups}
    dossiers = {d["startup_id"]: d for d in data["matrix"]["dossiers"]}
    ours = [s for s in startups if s["cohort"] == "ours"]
    if startup_decks_only:
        for s in ours:
            (DECKS_DIR / f"{s['id']}.html").write_text(build_startup_deck(s, dossiers[s["id"]], names), encoding="utf-8")
        print(f"[OK] Generated {len(ours)} Startup Decks in docs/decks/ (startup decks only)")
        return 0

    wp_path = DOCS_DIR / "BCI_ATLAS_WHITEPAPER.html"
    wp_path.write_text(build_whitepaper(data), encoding="utf-8")

    (DECKS_DIR / "studio-investor-deck.html").write_text(build_studio_investor_deck(data), encoding="utf-8")
    (DECKS_DIR / "hospital-acquirer-deck.html").write_text(build_hospital_acquirer_deck(data), encoding="utf-8")
    (DECKS_DIR / "technical-regulatory-deck.html").write_text(build_technical_regulatory_deck(data), encoding="utf-8")
    (DECKS_DIR / "real-world-hard-questions-deck.html").write_text(build_hard_questions_deck(), encoding="utf-8")

    for s in ours:
        (DECKS_DIR / f"{s['id']}.html").write_text(build_startup_deck(s, dossiers[s["id"]], names), encoding="utf-8")

    (DECKS_DIR / "index.html").write_text(build_decks_index(ours), encoding="utf-8")
    print(f"[OK] Generated White Paper + 3 Master Decks + {len(ours)} Startup Decks + index in docs/decks/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(startup_decks_only="--startup-decks-only" in sys.argv[1:]))
