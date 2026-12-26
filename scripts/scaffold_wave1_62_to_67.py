"""Scaffold Wave 1 startups (#62-#67) end-to-end on the NeuroForge modular platform,
including bespoke 30-degree 2.5D house_drawkit drawings and Sense-to-Silicon HTML shells."""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from packages.kernel.startup_scaffolder import scaffold_startup  # noqa: E402
from house_drawkit.scene import Scene  # noqa: E402

SPECS: List[Dict[str, Any]] = [
    {
        "schema_version": "1.0",
        "slug": "opmmeg-shield",
        "name": "OPM-MEG Shield",
        "problem": "Room-temperature quantum brain scanners saturate when room magnetic drift exceeds 1 nanotesla or head movement shifts sensors by more than 2 millimeters.",
        "endpoint": "/api/opmmeg_shield/verify",
        "port": 8362,
        "annual_price": 68000,
        "gates": [
            {"key": "residual_field_nt", "label": "Residual room magnetic field", "op": "le", "limit": 1.0, "min": 0.0, "max": 50.0, "unit": "nT", "pass_val": 0.4, "fail_val": 3.2},
            {"key": "vapor_cell_temp_c", "label": "Helmet skin-side temperature", "op": "le", "limit": 41.0, "min": 20.0, "max": 60.0, "unit": "C", "pass_val": 38.2, "fail_val": 44.5},
            {"key": "head_motion_mm", "label": "Head-motion tracking error", "op": "le", "limit": 2.0, "min": 0.0, "max": 25.0, "unit": "mm", "pass_val": 0.9, "fail_val": 5.4},
            {"key": "seizure_source_error_mm", "label": "Seizure source localization error", "op": "le", "limit": 5.0, "min": 0.0, "max": 30.0, "unit": "mm", "pass_val": 2.6, "fail_val": 9.8},
        ],
        "draw_labels": ("Shielded room", "<= 1 nT drift", "Quantum vapor helmet", "<= 41 C skin", "Motion tracker", "<= 2 mm shift", "Pediatric clinic", "not cleared yet"),
    },
    {
        "schema_version": "1.0",
        "slug": "ultrasound-gene-bbb",
        "name": "SonoGene BBB",
        "problem": "Focused ultrasound opening of the brain blood-vessel wall for gene therapies and antibodies risks vessel bleeding if acoustic pressure or bubble noise runs too high.",
        "endpoint": "/api/ultrasound_gene_bbb/verify",
        "port": 8363,
        "annual_price": 84000,
        "gates": [
            {"key": "mechanical_index", "label": "Ultrasound mechanical index", "op": "le", "limit": 0.80, "min": 0.10, "max": 2.0, "unit": "MI", "pass_val": 0.52, "fail_val": 1.15},
            {"key": "skull_temp_rise_c", "label": "Skull bone warming", "op": "le", "limit": 2.0, "min": 0.0, "max": 10.0, "unit": "C", "pass_val": 1.1, "fail_val": 3.4},
            {"key": "cavitation_noise_db", "label": "Bubble inertial noise rise", "op": "le", "limit": 3.5, "min": 0.0, "max": 20.0, "unit": "dB", "pass_val": 1.8, "fail_val": 6.2},
            {"key": "barrier_reclosure_hours", "label": "Blood-brain barrier reclosure time", "op": "le", "limit": 24.0, "min": 1.0, "max": 96.0, "unit": "h", "pass_val": 12.0, "fail_val": 36.0},
        ],
        "draw_labels": ("Ultrasound transducer", "MI <= 0.80", "Microbubble dose", "noise <= 3.5 dB", "Blood-vessel seal", "closes <= 24 h", "Gene drug trial", "not cleared yet"),
    },
    {
        "schema_version": "1.0",
        "slug": "eareeg-sleep-bench",
        "name": "EarEEG Sleep Bench",
        "problem": "In-ear brain-wave earbuds miss deep sleep stages or wake users up when ear-canal contact dries out, jaw clenching swamps the signal, or sound pulses fire out of phase.",
        "endpoint": "/api/eareeg_sleep_bench/verify",
        "port": 8364,
        "annual_price": 42000,
        "gates": [
            {"key": "contact_impedance_kohm", "label": "Ear-canal contact resistance", "op": "le", "limit": 50.0, "min": 1.0, "max": 500.0, "unit": "kOhm", "pass_val": 22.0, "fail_val": 95.0},
            {"key": "jaw_artifact_rejection_pct", "label": "Jaw-clench noise rejection", "op": "ge", "limit": 90.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 95.5, "fail_val": 72.0},
            {"key": "phase_lock_error_deg", "label": "Slow-wave sound timing error", "op": "le", "limit": 25.0, "min": 0.0, "max": 180.0, "unit": "deg", "pass_val": 11.0, "fail_val": 48.0},
            {"key": "earbud_temp_rise_c", "label": "Overnight ear-canal warming", "op": "le", "limit": 1.5, "min": 0.0, "max": 8.0, "unit": "C", "pass_val": 0.7, "fail_val": 2.6},
        ],
        "draw_labels": ("Ear-canal sensor", "<= 50 kOhm", "Phase-lock sound", "error <= 25 deg", "Jaw-noise filter", ">= 90% clean", "Home sleep study", "not cleared yet"),
    },
    {
        "schema_version": "1.0",
        "slug": "subscalp-seizure-ops",
        "name": "SubScalp Seizure Ops",
        "problem": "Under-the-skin multi-month epilepsy sensors overwhelm neurologists when false alarms exceed one per day or battery life falls short of 18 months.",
        "endpoint": "/api/subscalp_seizure_ops/verify",
        "port": 8365,
        "annual_price": 54000,
        "gates": [
            {"key": "seizure_sensitivity_pct", "label": "True seizure detection rate", "op": "ge", "limit": 85.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 92.0, "fail_val": 68.0},
            {"key": "false_alarms_per_day", "label": "False alerts per day", "op": "le", "limit": 1.0, "min": 0.0, "max": 20.0, "unit": "/day", "pass_val": 0.3, "fail_val": 3.5},
            {"key": "battery_life_months", "label": "Implant battery life", "op": "ge", "limit": 18.0, "min": 1.0, "max": 120.0, "unit": "mo", "pass_val": 28.0, "fail_val": 10.0},
            {"key": "neurologist_review_min_mo", "label": "Doctor monthly review time", "op": "le", "limit": 15.0, "min": 1.0, "max": 180.0, "unit": "min", "pass_val": 8.5, "fail_val": 38.0},
        ],
        "draw_labels": ("Under-skin lead", ">= 18 mo life", "Seizure detector", "<= 1 false/day", "Doctor review log", "<= 15 min/mo", "Clinic rollout", "not cleared yet"),
    },
    {
        "schema_version": "1.0",
        "slug": "home-tdcs-safety",
        "name": "Home tDCS Guard",
        "problem": "Prescription at-home electrical depression headsets risk forehead skin burns if dry sponges push contact resistance too high or current exceeds 2 milliamps.",
        "endpoint": "/api/home_tdcs_safety/verify",
        "port": 8366,
        "annual_price": 38000,
        "gates": [
            {"key": "sponge_impedance_kohm", "label": "Forehead sponge contact resistance", "op": "le", "limit": 15.0, "min": 0.5, "max": 100.0, "unit": "kOhm", "pass_val": 7.5, "fail_val": 28.0},
            {"key": "peak_current_ma", "label": "Maximum scalp current", "op": "le", "limit": 2.0, "min": 0.1, "max": 10.0, "unit": "mA", "pass_val": 1.8, "fail_val": 3.2},
            {"key": "session_duration_min", "label": "Single session duration cap", "op": "le", "limit": 30.0, "min": 5.0, "max": 120.0, "unit": "min", "pass_val": 25.0, "fail_val": 55.0},
            {"key": "weekly_adherence_pct", "label": "Patient weekly session completion", "op": "ge", "limit": 80.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 88.0, "fail_val": 54.0},
        ],
        "draw_labels": ("Saline sponges", "<= 15 kOhm", "Current limiter", "<= 2.0 mA cap", "Session timer", "<= 30 min lock", "Home psychiatry", "not cleared yet"),
    },
    {
        "schema_version": "1.0",
        "slug": "myosleeve-gait-lab",
        "name": "MyoSleeve Gait Lab",
        "problem": "Wearable leg sleeves that read muscle signals and fire walking pulses cause trips if trigger lag passes 35 milliseconds or rapid pulsing fatigues the shin muscle.",
        "endpoint": "/api/myosleeve_gait_lab/verify",
        "port": 8367,
        "annual_price": 48000,
        "gates": [
            {"key": "trigger_latency_ms", "label": "Heel-strike to pulse delay", "op": "le", "limit": 35.0, "min": 1.0, "max": 200.0, "unit": "ms", "pass_val": 18.0, "fail_val": 62.0},
            {"key": "muscle_duty_cycle_pct", "label": "Shin muscle stimulation duty", "op": "le", "limit": 40.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 28.0, "fail_val": 64.0},
            {"key": "toe_clearance_gain_mm", "label": "Foot-lift clearance gain", "op": "ge", "limit": 15.0, "min": 0.0, "max": 80.0, "unit": "mm", "pass_val": 24.0, "fail_val": 6.0},
            {"key": "skin_irritation_pct", "label": "30-day skin redness rate", "op": "le", "limit": 2.0, "min": 0.0, "max": 40.0, "unit": "%", "pass_val": 0.8, "fail_val": 7.5},
        ],
        "draw_labels": ("Muscle sensor pad", "lag <= 35 ms", "Pulse controller", "duty <= 40%", "Ankle lift check", ">= 15 mm gain", "Home walking trial", "not cleared yet"),
    },
]


def _e(s: str) -> str:
    return html.escape(s, quote=True)


def _draw_25d_scene(spec: Dict[str, Any]) -> str:
    a_t, a_v, b_t, b_v, c_t, c_v, d_t, d_v = spec["draw_labels"]
    S = Scene(13, gp=False)
    S.slab(-1.2, -1.2, 11.2, 7.2, 0.45, grid=1.5)
    z0 = 0.45
    S.shadow(0.5, 0.6, 8.8, 4.8, 1.0, 1.0)
    S.sub("input sensor")
    S.box(0.6, 1.2, z0, 2.1, 3.6, 1.2, key=10)
    S.sub("active safety gate")
    S.box(3.4, 1.2, z0, 2.4, 3.6, 1.9, cls="focus", key=20)
    S.halo((4.6, 3.0, z0 + 1.9), 2.3)
    S.sub("output check")
    S.box(6.5, 1.2, z0, 2.0, 3.6, 1.4, key=30)
    S.sub("clinical deployment")
    S.ghost(8.9, 1.6, z0, 1.4, 2.8, 1.1, key=40)
    S.line((2.7, 3.0, z0 + 0.7), (3.4, 3.0, z0 + 0.7), "ln", key=25)
    S.line((5.8, 3.0, z0 + 0.7), (6.5, 3.0, z0 + 0.7), "ln", key=25)
    S.line((8.5, 3.0, z0 + 0.7), (8.9, 3.0, z0 + 0.7), "dash", key=35)
    S.callout((0.6, 1.6, z0 + 1.2), -24, -22, "A", a_t, a_v, side="left")
    S.callout((4.6, 3.0, z0 + 1.9), 0, -44, "B", b_t, b_v, state="focus", side="right")
    S.callout((7.5, 1.6, z0 + 1.4), 16, -24, "C", c_t, c_v, side="right")
    S.callout((9.6, 4.2, z0 + 1.1), 14, 20, "D", d_t, d_v, state="notrun", side="right")
    title = f"{spec['name']} checks physical safety limits from sensor input (A) through the active guard (B) before clinical use (D)"
    caption = f"A to C show the measured safety checks enforced by {spec['name']} (B in rust is the primary check). D is drawn hatched because clinical clearance is not yet completed."
    return S.figure(title, "Teaching picture", 1, caption)


def _create_html_shells(spec: Dict[str, Any], fig_html: str) -> None:
    slug = spec["slug"]
    name = spec["name"]
    prob = spec["problem"]
    price = spec["annual_price"]
    docs = ROOT / "docs"

    # 1. docs/papers/<slug>.html
    paper_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(name)} — Technical White Paper</title>
<meta name="description" content="{_e(prob)}">
<link rel="stylesheet" href="../sd-kit/house-kit/fonts.css">
<link rel="stylesheet" href="../sd-kit/house-kit/tokens.css">
<link rel="stylesheet" href="../sd-kit/house-kit/components.css">
<link rel="stylesheet" href="../sd-kit/house-kit/drawkit/drawkit.css">
<link rel="stylesheet" href="../sd-kit/house-kit/premium.css">
<style>
  body {{ margin:0; background:var(--paper); color:var(--ink); font-family:var(--font-read); line-height:1.6; }}
  header {{ background:var(--bar); color:var(--on-bar); padding:14px 20px; display:flex; flex-wrap:wrap; gap:10px; align-items:center; justify-content:space-between; }}
  header a {{ color:var(--on-bar); text-decoration:none; font-family:var(--font-ui); font-size:13px; padding:8px 12px; border:1px solid var(--bar-line); border-radius:6px; min-height:44px; display:inline-flex; align-items:center; }}
  main {{ max-width:940px; margin:0 auto; padding:28px 18px 64px; }}
  h1,h2 {{ font-family:var(--font-display); color:var(--espresso); }}
  .nf-hk-figwrap .hk-stage, .nf-hk-figwrap svg.dk {{ overflow:visible; }}
</style>
</head>
<body>
<header>
  <div><strong>{_e(name)}</strong> &middot; Technical White Paper</div>
  <nav style="display:flex;flex-wrap:wrap;gap:8px"><a href="/products/{_e(slug)}/landing">Landing Page</a><a href="../decks/{_e(slug)}.html">Slide Deck</a><a href="../lean/{_e(slug)}.html">Lean Brief</a><a href="../research/{_e(slug)}.html">Research Survey</a></nav>
</header>
<main>
  <p class="hk-kicker">REGULATED SOFTWARE &middot; {_e(slug)}</p>
  <h1>{_e(name)}</h1>
  <p class="lead">{_e(prob)}</p>
  <div class="nf-hk-figwrap">{fig_html}</div>
</main>
</body>
</html>
"""
    (docs / "papers" / f"{slug}.html").write_text(paper_html, encoding="utf-8")

    # 2. docs/decks/<slug>.html
    deck_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(name)} — Presentation Deck</title>
<meta name="description" content="{_e(prob)}">
<link rel="stylesheet" href="../sd-kit/house-kit/fonts.css">
<link rel="stylesheet" href="../sd-kit/house-kit/tokens.css">
<link rel="stylesheet" href="../sd-kit/house-kit/components.css">
<link rel="stylesheet" href="../sd-kit/house-kit/drawkit/drawkit.css">
<link rel="stylesheet" href="../sd-kit/house-kit/premium.css">
<link rel="stylesheet" href="../sd-kit/house-kit/deck.css">
<style>.hk-slide .hk-stage, .hk-slide svg.dk {{ overflow:visible; }}</style>
</head>
<body>
<header class="hk-appbar" style="position:sticky;top:0;z-index:40;background:#2a1f19;color:#fbf8f2;padding:10px 18px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between">
  <div style="font:700 14px/1.2 system-ui,sans-serif">{_e(name)} &middot; Presentation Deck</div>
  <nav style="display:flex;gap:8px;font:600 13px/1 system-ui,sans-serif"><a href="../papers/{_e(slug)}.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">White Paper</a><a href="../lean/{_e(slug)}.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">Lean Brief</a></nav>
</header>
<main class="hk-deck">
  <section class="hk-slide hk-slide--title" data-hk-scope data-speaker-note="Introduce {_e(name)} and the exact safety limits it checks before clinical release.">
    <p class="hk-kicker">{_e(slug).upper()} &middot; PRESENTATION DECK</p>
    <h1 class="hk-slide__head">{_e(name)}</h1>
    <p class="hk-slide__lede">{_e(prob)}</p>
    <p class="hk-slide__foot">Press P for presenter notes, timers, and PDF print.</p>
    <p class="hk-slide__plate">01 <span>/ 03</span></p>
  </section>
  <section class="hk-slide" data-hk-scope data-speaker-note="Walk through the 2.5D system architecture and active safety checks.">
    <p class="hk-kicker">SYSTEM ARCHITECTURE · 2.5D CUTAWAY</p>
    <h2 class="hk-slide__head">Every sensor and safety threshold must pass before clinical release</h2>
    <div class="hk-slide__body">{fig_html}</div>
    <p class="hk-slide__foot">Drawn with house_drawkit · Single rust focus mark on the primary guard.</p>
    <p class="hk-slide__plate">02 <span>/ 03</span></p>
  </section>
</main>
<script>document.documentElement.classList.add('hk-js');</script>
<script src="../sd-kit/house-kit/deck.js" defer></script>
</body>
</html>
"""
    (docs / "decks" / f"{slug}.html").write_text(deck_html, encoding="utf-8")

    # 3. docs/research/<slug>.html
    res_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(name)} — Published Research &amp; Peer Survey</title>
<meta name="description" content="{_e(prob)}">
<style>
  body {{ margin:0; padding:0; }}
  header {{ background:#2a1f19; color:#fbf8f2; padding:14px 20px; display:flex; flex-wrap:wrap; gap:10px; align-items:center; justify-content:space-between; }}
  header a {{ color:#fbf8f2; text-decoration:none; font-family:system-ui,sans-serif; font-size:13px; padding:8px 12px; border:1px solid rgba(251,248,242,.3); border-radius:6px; min-height:44px; display:inline-flex; align-items:center; }}
  main {{ max-width:960px; margin:0 auto; padding:28px 18px 64px; }}
</style>
</head>
<body>
<header>
  <div><strong>{_e(name)}</strong> &middot; Published Research Survey</div>
  <nav style="display:flex;gap:8px"><a href="/products/{_e(slug)}/landing">Landing Page</a><a href="../lean/{_e(slug)}.html">Lean Brief</a><a href="index.html">All Surveys</a></nav>
</header>
<main>
  <p class="hk-kicker">PUBLISHED RESEARCH &amp; PEERS &middot; {_e(slug)}</p>
  <h1>{_e(name)}</h1>
  <p class="lead">{_e(prob)}</p>
</main>
</body>
</html>
"""
    (docs / "research" / f"{slug}.html").write_text(res_html, encoding="utf-8")

    # 4. docs/lean/<slug>.html (shell with 5-year table + pilot form; render_from_markdown_ssot fills Sections 1, 2, 5, 6 from content/lean/<slug>.md)
    y_sites = [4, 14, 34, 72, 130]
    y_costs = [580000, 920000, 1480000, 2240000, 3150000]
    y_team = [3, 5, 9, 13, 18]
    rows_html = []
    for idx in range(5):
        rev = y_sites[idx] * price
        cost = y_costs[idx]
        net = rev - cost
        fmt = lambda v: f"-${abs(v)/1e6:.2f}M" if abs(v) >= 1e6 and v < 0 else (f"${v/1e6:.2f}M" if abs(v) >= 1e6 else (f"-${abs(v):,}" if v < 0 else f"${v:,}"))
        cls = "pos" if net >= 0 else "neg"
        rows_html.append(f"<tr><td>Year {idx+1}</td><td>{y_sites[idx]}</td><td>${price:,}</td><td>{fmt(rev)}</td><td>{fmt(cost)}</td><td class=\"{cls}\">{fmt(net)}</td><td>{y_team[idx]}</td></tr>")

    lean_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(name)} — Lean Canvas &amp; Investor Brief</title>
<meta name="description" content="{_e(prob)}">
<style>
  header.bar {{ background:#2a1f19; color:#fbf8f2; padding:14px 20px; display:flex; flex-wrap:wrap; gap:12px; align-items:center; justify-content:space-between; }}
  header.bar a {{ color:#fbf8f2; text-decoration:none; font-family:system-ui,sans-serif; font-size:14px; padding:8px 12px; border:1px solid rgba(251,248,242,.3); border-radius:6px; min-height:44px; display:inline-flex; align-items:center; }}
  main {{ max-width:980px; margin:0 auto; padding:28px 18px 64px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:14px; }}
  .card {{ background:var(--card,#fbf8f2); border:1px solid var(--line,#d8ccb9); border-radius:10px; padding:18px; }}
  .tbl-wrap {{ overflow-x:auto; background:var(--card,#fbf8f2); border:1px solid var(--line,#d8ccb9); border-radius:10px; }}
  table {{ width:100%; border-collapse:collapse; font-family:system-ui,sans-serif; font-size:14px; }}
  th,td {{ text-align:left; padding:10px 12px; border-bottom:1px solid var(--line,#d8ccb9); }}
  th {{ background:#efe5d4; color:#2a1f19; font-weight:700; }}
  td.neg {{ color:#9b4019; font-weight:600; }}
  td.pos {{ color:#2a1f19; font-weight:700; }}
</style>
</head>
<body>
<header class="bar">
  <div><strong>{_e(name)}</strong> &middot; Lean &amp; Investor Brief</div>
  <nav style="display:flex;flex-wrap:wrap;gap:8px"><a href="/products/{_e(slug)}/landing">Landing page</a><a href="../decks/{_e(slug)}.html">Slide deck</a><a href="../papers/{_e(slug)}.html">White paper</a><a href="index.html">All briefs</a></nav>
</header>
<main>
  <p class="hk-kicker">REGULATED SOFTWARE &middot; {_e(slug)}</p>
  <h1>{_e(name)}</h1>
  <p class="lead">{_e(prob)}</p>

  <h2>1. Placeholder</h2>

  <h2>3. Five-year planning model targets ${price:,} annual site contracts with break-even in Year 3 (Our calculation)</h2>
  <div class="tbl-wrap">
    <table>
      <thead><tr><th>Year</th><th>Paid sites</th><th>Annual price</th><th>Revenue</th><th>Operating cost</th><th>Net cash flow</th><th>Team</th></tr></thead>
      <tbody>{"".join(rows_html)}</tbody>
    </table>
  </div>

  <h2 id="pilot-intake">4. Start a 60-day pilot for {_e(name)} with your own real device or clinic numbers</h2>
  <form id="pilotForm" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;background:#fbf8f2;border:1px solid #d8ccb9;border-radius:10px;padding:18px" novalidate>
    <input type="email" name="email" required aria-label="Work email" placeholder="name@organization.org" style="padding:10px 12px;border:1px solid #d8ccb9;border-radius:6px;min-height:44px">
    <input type="text" name="organization" aria-label="Organization" placeholder="Hospital, lab, or company" style="padding:10px 12px;border:1px solid #d8ccb9;border-radius:6px;min-height:44px">
    <button type="submit" style="background:#9b4019;color:#fbf8f2;border:none;border-radius:6px;padding:10px 16px;font-weight:700;cursor:pointer;min-height:44px">Request pilot</button>
  </form>
</main>
</body>
</html>
"""
    (docs / "lean" / f"{slug}.html").write_text(lean_html, encoding="utf-8")


def main() -> None:
    created = []
    for sp in SPECS:
        slug = sp["slug"]
        scaffold_startup(sp, ROOT / "products" / slug, ROOT / "tests" / "products" / f"test_{slug}_full_suite.py")
        fig_html = _draw_25d_scene(sp)
        _create_html_shells(sp, fig_html)
        created.append({"slug": slug, "port": sp["port"], "endpoint": sp["endpoint"]})
    print(json.dumps({"status": "OK", "wave1_startups_created": created}, indent=2))


if __name__ == "__main__":
    main()
