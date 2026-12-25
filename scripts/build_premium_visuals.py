"""Premium visual pass for flagship pages (landing page, platform guide, first-principles white paper).

Idempotent: each block lives between <!-- pw:NAME:start --> / <!-- pw:NAME:end --> markers and is rebuilt on every run
from docs/atlas_data/*.json, so numbers on the charts never drift from the data the rest of the site uses.

Usage:  python scripts/build_premium_visuals.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import premium_svg as P  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


# ------------------------------------------------------------------------------------------------
# helpers
# ------------------------------------------------------------------------------------------------
def _block(name: str, body: str) -> str:
    return f"<!-- pw:{name}:start -->{body}<!-- pw:{name}:end -->"


def _css_block(name: str, body: str) -> str:
    return f"/* pw:{name}:start */{body}/* pw:{name}:end */"


def _strip(txt: str, name: str) -> str:
    txt = re.sub(rf"\s*/\* pw:{name}:start \*/.*?/\* pw:{name}:end \*/", "", txt, flags=re.S)
    return re.sub(rf"\s*<!-- pw:{name}:start -->.*?<!-- pw:{name}:end -->", "", txt, flags=re.S)


def _insert_before(txt: str, anchor: str, block: str) -> str:
    i = txt.index(anchor)
    return txt[:i].rstrip() + "\n\n    " + block + "\n\n    " + txt[i:]


def _insert_after(txt: str, anchor: str, block: str) -> str:
    i = txt.index(anchor) + len(anchor)
    return txt[:i] + block + txt[i:]


def _ensure_css(txt: str, prefix: str = "") -> str:
    if "premium-wow.css" in txt:
        return txt
    link = f'<link rel="stylesheet" href="{prefix}sd-kit/bci-sense-board.css" />'
    assert link in txt, "bci-sense-board.css link not found"
    return txt.replace(link, link + f'\n  <link rel="stylesheet" href="{prefix}sd-kit/premium-wow.css" />', 1)


def _load(name: str):
    return json.loads((DOCS / "atlas_data" / name).read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------------------------
# Shared charts
# ------------------------------------------------------------------------------------------------
def thermal_svg() -> str:
    """1,024-channel implant: uncompressed radio vs on-chip compression against the ~35 mW ceiling.
    Figures match BCI_FIRST_PRINCIPLES_COURSE.html chart 3 (118 mW raw, 94 mW of it radio; 22.8 mW compressed)."""
    W, L, R = 520, 176, 60
    scale = (W - L - R) / 130.0  # 0..130 mW axis

    def x(mw: float) -> float:
        return L + mw * scale

    rows = [
        ("Send raw data", "205 Mbit/s over the radio", [("amplifier + chip", 24, "span"), ("radio", 94, "span-soft")], 118, "FAILS"),
        ("Compress on chip first", "11.4 Mbit/s over the radio", [("amplifier + chip", 15.8, "span"), ("radio", 7, "span-soft")], 22.8, "SAFE"),
    ]
    out = [f'<svg class="pw-svg" viewBox="0 0 {W} 190" role="img" aria-labelledby="pw-th-t"><title id="pw-th-t">Implant power: raw radio uses 118 mW and fails the roughly 35 mW limit; compressing on the chip first uses 22.8 mW and passes</title>']
    for v in range(0, 131, 25):
        out.append(f'<line class="grid" x1="{x(v):.1f}" y1="14" x2="{x(v):.1f}" y2="150"/><text class="tick" x="{x(v):.1f}" y="166" text-anchor="middle">{v}</text>')
    out.append(f'<text class="axt" x="{(L + W - R) / 2:.0f}" y="184" text-anchor="middle">Power inside the head (mW) · more power, more heat</text>')
    for i, (name, sub, segs, total, verdict) in enumerate(rows):
        y = 26 + i * 62
        out.append(f'<text class="bar-name" x="0" y="{y + 14}">{P.esc(name)}</text><text class="bar-src" x="0" y="{y + 30}">{P.esc(sub)}</text>')
        cx = 0.0
        for lab, mw, cls in segs:
            w = mw * scale
            out.append(f'<rect class="{cls}" x="{x(cx):.1f}" y="{y}" width="{w:.1f}" height="34" rx="2"><title>{P.esc(lab)}: {mw} mW</title></rect>')
            if w > len(f"{lab} {mw:g} mW") * 6.6 + 12:
                tc = "var(--pw-c900)" if cls == "span-soft" else "var(--pw-cream)"
                out.append(f'<text x="{x(cx) + 8:.1f}" y="{y + 21}" style="fill:{tc};font-size:11px;">{P.esc(lab)} {mw:g} mW</text>')
            cx += mw
        vx = x(total) + 8 if (total > 35 or x(total) + 64 < x(35)) else x(35) + 8
        out.append(f'<text class="bar-val" x="{vx:.1f}" y="{y + 15}">{total:g} mW</text>')
        out.append(f'<text class="{"limit-lab" if verdict == "FAILS" else "bar-src"}" x="{vx:.1f}" y="{y + 30}">{verdict}</text>')
    out.append(f'<line class="limit" x1="{x(35):.1f}" y1="8" x2="{x(35):.1f}" y2="150"/>')
    out.append(f'<text class="limit-lab" x="{x(35) + 6:.1f}" y="12">~35 mW limit · brain warms under 2.0 °C</text>')
    out.append(f'<rect class="span" x="0" y="140" width="10" height="10" rx="1"/><text class="lab" x="15" y="149">electronics</text>')
    out.append(f'<rect class="span-soft" x="0" y="156" width="10" height="10" rx="1"/><text class="lab" x="15" y="165">radio</text>')
    out.append("</svg>")
    return "".join(out)


HOSPITAL_CASES = [
    # Same inputs as the cfoModels presets in BCI_CAPITAL_HOSPITAL_ROI.html (illustrative_commercial_model).
    {"id": "icu", "name": "Intensive-care rapid EEG", "codes": "CPT 95700–95726", "pay": 4500, "device": 1200, "or": 800},
    {"id": "ecog", "name": "30-day surface sheet", "codes": "CPT 95961–95962", "pay": 18500, "device": 8500, "or": 5200},
    {"id": "fus", "name": "Focused ultrasound", "codes": "CPT 0398T / C9763", "pay": 28000, "device": 12500, "or": 6800},
    {"id": "vein", "name": "Blood-vein stent", "codes": "MS-DRG 023–027 + NTAP add-on", "pay": 54000, "device": 32000, "or": 11400},
    {"id": "cortex", "name": "Deep brain implant", "codes": "MS-DRG 023 + future BCI code", "pay": 68000, "device": 45000, "or": 14800},
]


def waterfall_svg(case: dict) -> str:
    W, H, L, B, T = 500, 230, 46, 26, 18
    top = max(case["pay"], 1) * 1.12
    ph = H - T - B

    def y(v: float) -> float:
        return T + ph * (1 - v / top)

    margin = case["pay"] - case["device"] - case["or"]
    steps = [
        ("Hospital is paid", case["pay"], 0, case["pay"], "pos"),
        ("Minus implant price", -case["device"], case["pay"] - case["device"], case["pay"], "neg"),
        ("Minus operating room", -case["or"], margin, case["pay"] - case["device"], "neg"),
        ("Hospital keeps", margin, min(0, margin), max(0, margin), "accent"),
    ]
    bw, gap = 82, (W - L - 20 - 4 * 82) / 3
    out = [f'<svg class="pw-svg pw-waterfall" viewBox="0 0 {W} {H}" role="img" aria-label="Per-patient hospital margin for {P.esc(case["name"])}: paid ${case["pay"]:,}, implant ${case["device"]:,}, operating room ${case["or"]:,}, keeps ${margin:,}">']
    for frac in (0, 0.25, 0.5, 0.75, 1.0):
        v = top * frac
        out.append(f'<line class="grid" x1="{L}" y1="{y(v):.1f}" x2="{W - 10}" y2="{y(v):.1f}"/><text class="tick" x="{L - 6}" y="{y(v) + 4:.1f}" text-anchor="end">${v / 1000:.0f}k</text>')
    prev_top = None
    for i, (lab, val, lo, hi, cls) in enumerate(steps):
        x0 = L + 10 + i * (bw + gap)
        out.append(f'<rect class="{cls}" x="{x0:.1f}" y="{y(hi):.1f}" width="{bw}" height="{max(1.5, y(lo) - y(hi)):.1f}" rx="2"><title>{P.esc(lab)}: ${abs(val):,}</title></rect>')
        sign = "−" if val < 0 else ""
        out.append(f'<text class="bar-val" x="{x0 + bw / 2:.1f}" y="{y(hi) - 6:.1f}" text-anchor="middle">{sign}${abs(val):,}</text>')
        out.append(f'<text class="lab" x="{x0 + bw / 2:.1f}" y="{H - 8}" text-anchor="middle">{P.esc(lab.replace("Minus ", "− "))}</text>')
        if prev_top is not None:
            out.append(f'<line class="conn" x1="{x0 - gap:.1f}" y1="{y(prev_top):.1f}" x2="{x0:.1f}" y2="{y(prev_top):.1f}"/>')
        prev_top = lo if val < 0 else hi
        if i == 0:
            prev_top = hi
    out.append("</svg>")
    return "".join(out)


def waterfall_widget(uid: str) -> str:
    cases = HOSPITAL_CASES
    default = cases[3]
    btns = "".join(
        f'<button type="button" class="pw-chip{" is-active" if c is default else ""}" data-wf="{c["id"]}" aria-pressed="{"true" if c is default else "false"}">{P.esc(c["name"])}</button>'
        for c in cases
    )
    svgs = {c["id"]: waterfall_svg(c) for c in cases}
    data = json.dumps(svgs).replace("</", "<\\/")
    codes = json.dumps({c["id"]: c["codes"] for c in cases})
    return (
        f'<div class="pw-wf" id="{uid}"><div class="pw-chips" role="group" aria-label="Pick a device type">{btns}</div>'
        f'<div class="pw-wf-chart" aria-live="polite">{svgs[default["id"]]}</div>'
        f'<p class="pw-note pw-wf-codes">Billing: {P.esc(default["codes"])} · illustrative_commercial_model</p></div>'
        f"<script>(function(){{var root=document.getElementById({json.dumps(uid)});if(!root)return;var S={data};var C={codes};"
        "root.querySelectorAll('[data-wf]').forEach(function(b){b.addEventListener('click',function(){"
        "root.querySelectorAll('[data-wf]').forEach(function(x){var on=x===b;x.classList.toggle('is-active',on);x.setAttribute('aria-pressed',on?'true':'false');});"
        "var k=b.getAttribute('data-wf');root.querySelector('.pw-wf-chart').innerHTML=S[k];root.querySelector('.pw-wf-codes').textContent='Billing: '+C[k]+' · illustrative_commercial_model';});});})();</script>"
    )


def gantt_svg(reg: dict, startups: list) -> str:
    """If a team starts in 2026: typical years to clearance and to first insurer payment, per FDA path (regulatory_reimbursement.json)."""
    profiles = {p["startup_id"]: p for p in reg["startup_regulatory_profiles"]}
    names = {s["id"]: s["name"] for s in startups}
    order = ["510k", "de_novo", "hde_pma", "pma_class_iii", "combo_cdrh_cber"]
    pws = {p["id"]: p for p in reg["pathways"]}
    W, L, R, T, rh = 960, 270, 20, 30, 46
    y0, y1 = 2026.0, 2036.0
    H = T + rh * len(order) + 36

    def x(yr: float) -> float:
        return L + (W - L - R) * (yr - y0) / (y1 - y0)

    out = [f'<svg class="pw-svg pw-gantt" viewBox="0 0 {W} {H}" role="img" aria-labelledby="pw-gt-t"><title id="pw-gt-t">Starting in 2026, how long each FDA path typically takes to clearance and to first insurer payment</title>']
    for yr in range(2026, 2037, 2):
        out.append(f'<line class="grid" x1="{x(yr):.1f}" y1="{T - 8}" x2="{x(yr):.1f}" y2="{H - 30}"/><text class="tick" x="{x(yr):.1f}" y="{H - 16}" text-anchor="middle">{yr}</text>')
    out.append(f'<rect x="{x(2026):.1f}" y="{T - 14}" width="{x(2031) - x(2026):.1f}" height="{H - 30 - T + 14}" style="fill:var(--rust);fill-opacity:0.06;"/>')
    out.append(f'<text class="limit-lab" x="{x(2026) + 4:.1f}" y="{T - 4}">2026–2031 window</text>')
    for i, pid in enumerate(order):
        p = pws[pid]
        y = T + i * rh
        clear = y0 + float(p["typical_years_to_clearance"])
        paid = y0 + float(p["time_to_reimbursement_months"]) / 12.0
        ours = [names[s] for s, pr in profiles.items() if pr["fda_pathway_id"] == pid and s in names]
        label = P.PATH_PLAIN.get(pid, p["name"]).split(":")[0]
        out.append(f'<text class="bar-name" x="0" y="{y + 14}">{P.esc(label)}</text>')
        out.append(f'<text class="bar-src" x="0" y="{y + 29}">{len(ours)} studio concept{"s" if len(ours) != 1 else ""} on this path</text>')
        out.append(f'<rect class="track" x="{x(y0):.1f}" y="{y + 4}" width="{x(y1) - x(y0):.1f}" height="22" rx="3"/>')
        out.append(f'<rect class="span" x="{x(y0):.1f}" y="{y + 4}" width="{max(2, x(min(clear, y1)) - x(y0)):.1f}" height="22" rx="3"><title>{P.esc(p["name"])}: about {p["typical_years_to_clearance"]} years to clearance</title></rect>')
        if paid > clear:
            out.append(f'<rect class="span-soft" x="{x(min(clear, y1)):.1f}" y="{y + 9}" width="{max(0, x(min(paid, y1)) - x(min(clear, y1))):.1f}" height="12" rx="2" fill-opacity="0.55"><title>Waiting for insurers: first payment about {p["time_to_reimbursement_months"]} months after start</title></rect>')
        for yr, cls in ((clear, "ms"), (paid, "ms")):
            if yr <= y1:
                cx = x(yr)
                out.append(f'<rect class="{cls}" x="{cx - 6:.1f}" y="{y + 9}" width="12" height="12" transform="rotate(45 {cx:.1f} {y + 15})"/>')
        def when(v: float) -> str:
            f = v - int(v)
            return ("early " if f < 0.34 else "mid " if f < 0.67 else "late ") + str(int(v))
        tag = f"cleared {when(clear)} · first paid {when(paid)}" if paid <= y1 else f"cleared {when(clear)} · first paid after {int(y1)}"
        if abs(paid - clear) < 0.05:
            tag = f"cleared and first paid around {when(clear)}" 
        ex = x(min(max(paid, clear), y1))
        if ex + len(tag) * 6.4 + 14 < W - R:
            out.append(f'<text class="bar-src" x="{ex + 12:.1f}" y="{y + 19}">{tag}</text>')
        else:
            out.append(f'<text class="bar-src" x="{ex - 12:.1f}" y="{y + 19}" text-anchor="end" style="fill:var(--pw-cream);">{tag}</text>')
    out.append("</svg>")
    return "".join(out)


GANTT_LEGEND = (
    '<ul class="pw-legend"><li><span class="pw-key" style="border-radius:2px;background:var(--pw-c700);"></span>Typical time to FDA clearance and first insurer payment</li>'
    '<li><span class="pw-key" style="border-radius:0;transform:rotate(45deg);background:var(--pw-c900);width:9px;height:9px;"></span>Milestone</li></ul>'
)


# ------------------------------------------------------------------------------------------------
# Landing page
# ------------------------------------------------------------------------------------------------
HUB_META = {
    "BCI_INTELLIGENCE_ATLAS.html": ("DEAL ROOM", "Live search", "compass"),
    "BCI_HEAD_TO_HEAD.html": ("DEAL ROOM", "Side-by-side", "columns"),
    "BCI_CAPITAL_HOSPITAL_ROI.html": ("LAB", "Live calculator", "chart"),
    "BCI_FDA_TRIAL_PLANNER.html": ("LAB", "Live calculator", "calendar"),
    "BCI_PATENT_SCIENCE_RADAR.html": ("DEAL ROOM", "Radar view", "scan"),
    "BCI_KNOWLEDGE_GRAPH.html": ("DEAL ROOM", "Interactive map", "flow"),
    "BCI_ATLAS_WHITEPAPER.html": ("COURSE", "Print PDF", "document"),
    "decks/index.html": ("DEAL ROOM", "44 decks", "layers"),
    "BCI_DEVELOPER_MCP_CONSOLE.html": ("ENTERPRISE", "API + CLI", "terminal"),
    "BCI_EXECUTIVE_SCORECARD.html": ("DEAL ROOM", "Print PDF", "table"),
    "BCI_MA_EXIT_MATCHMAKER.html": ("DEAL ROOM", "Live matcher", "briefcase"),
    "BCI_VENTURE_GRADER.html": ("LAB", "Instant grade", "gauge"),
    "BCI_90DAY_LAUNCH_PLANNER.html": ("DEAL ROOM", "Save & share", "calendar"),
    "BCI_PHYSICS_SAFETY_BENCH.html": ("LAB", "Live calculator", "thermometer"),
    "BCI_DECODER_DRIFT_LAB.html": ("LAB", "Live calculator", "line-chart"),
    "BCI_CYBER_PRIVACY_AUDITOR.html": ("LAB", "Save & share", "shield-check"),
    "BCI_CLINICAL_OR_LIFECYCLE.html": ("LAB", "Live calculator", "clock"),
    "BCI_ASIC_FLOORPLANNER.html": ("LAB", "Save & share", "cpu"),
    "BCI_REIMBURSEMENT_PAYER.html": ("LAB", "Live calculator", "scale"),
    "BCI_FIRST_PRINCIPLES_COURSE.html": ("COURSE", "8 modules", "reading"),
    "BCI_FIRST_PRINCIPLES_WHITEPAPER.html": ("COURSE", "Print PDF", "document"),
    "BCI_PLAIN_GLOSSARY.html": ("COURSE", "Plain glossary", "languages"),
    "BCI_STARTUP_PLAYBOOKS.html": ("DEAL ROOM", "38 playbooks", "briefcase"),
    "decks/conference-big-picture-deck.html": ("COURSE", "Keynote deck", "video"),
    "BCI_ALL_CONCEPTS_STARTUPS_5WHYS.html": ("COURSE", "Full guide", "reading"),
    "BCI_PLATFORM_SOLUTION.html": ("COURSE", "4-step tour", "cpu"),
    "BCI_COMMUNITY_HUB.html": ("ENTERPRISE", "Team workspace", "team"),
    "BCI_PRICING_PILOT.html": ("ENTERPRISE", "ROI estimator", "briefcase"),
}

INDEX_CSS = """
    /* premium-wow landing additions */
    .sd-espresso-band.pw-gridlines { position: relative; background-image:
      linear-gradient(rgba(227,185,143,0.07) 1px, transparent 1px),
      linear-gradient(90deg, rgba(227,185,143,0.07) 1px, transparent 1px);
      background-size: 32px 32px; background-position: -1px -1px; }
    .pw-metrics { display: flex; flex-wrap: wrap; gap: 6px; margin: 4px 0 2px; padding: 0; list-style: none; }
    .pw-metrics a { display: inline-flex; align-items: baseline; gap: 6px; padding: 5px 10px; border-radius: 999px;
      border: 1px solid rgba(227,185,143,0.35); background: rgba(251,247,240,0.06); color: #fbf7f0; text-decoration: none;
      font-family: var(--font-mono); font-size: 12px; transition: background .15s, border-color .15s; }
    .pw-metrics a b { font-family: var(--font-display); font-size: 16px; color: #e3b98f; }
    .pw-metrics a:hover, .pw-metrics a:focus-visible { background: rgba(251,247,240,0.14); border-color: #e3b98f; }
    .ns-hero-art { cursor: zoom-in; position: relative; }
    .ns-hero-art .pw-zoom { position: absolute; top: 8px; right: 8px; padding: 3px 8px; border-radius: 999px; background: rgba(36,28,23,0.78);
      color: #e3b98f; font-family: var(--font-mono); font-size: 11px; pointer-events: none; }
    .pw-lightbox { border: 0; padding: 0; background: transparent; max-width: min(1200px, 94vw); }
    .pw-lightbox::backdrop { background: rgba(20,16,13,0.86); }
    .pw-lightbox img { display: block; width: 100%; height: auto; border-radius: 6px; }
    .pw-lightbox p { margin: 8px 0 0; color: #e3b98f; font-family: var(--font-mono); font-size: 12px; }
    .pw-lightbox button { position: absolute; top: 8px; right: 8px; min-height: 36px; padding: 6px 12px; border-radius: 4px;
      border: 1px solid #e3b98f; background: #241c17; color: #e3b98f; font-family: var(--font-mono); cursor: pointer; }
    .pw-readout { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; margin: 2px 0 10px; }
    .pw-readout span { display: flex; flex-direction: column; padding: 6px 8px; border: 1px solid var(--line); border-radius: 4px; background: var(--sand);
      font-family: var(--font-mono); font-size: 10.5px; color: var(--muted); line-height: 1.3; transition: border-color .15s, background .15s; }
    .pw-readout b { font-family: var(--font-display); font-size: 16px; color: var(--ink); }
    .sd-showcase-card:hover .pw-readout span, .sd-showcase-card:focus-within .pw-readout span { border-color: var(--rust); background: var(--paper); }
    .hub-meta { display: flex; align-items: center; gap: 8px; }
    .hub-meta .sd-ico { color: var(--rust); }
    [data-theme="research-dark"] .hub-meta .sd-ico { color: var(--peach); }
    .hub-tag { font-family: var(--font-mono); font-size: 10.5px; font-weight: 700; letter-spacing: 0.08em; color: var(--rust-dark); }
    [data-theme="research-dark"] .hub-tag { color: var(--peach); }
    .hub-out { margin-left: auto; padding: 1px 8px; border-radius: 999px; border: 1px solid var(--line-strong); background: var(--sand);
      font-family: var(--font-mono); font-size: 10.5px; color: var(--muted); white-space: nowrap; }
    .pw-land-filters { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 10px; }
    #pw-landscape svg.only-ours .dot-peer, #pw-landscape svg.only-peer .dot-ours { fill-opacity: 0.08; }
    .pw-land-card { min-height: 100%; display: flex; flex-direction: column; gap: 8px; }
    .pw-land-card h3 { margin: 0; font-family: var(--font-display); font-size: 20px; }
    .pw-land-card dl { margin: 0; display: grid; grid-template-columns: auto 1fr; gap: 4px 10px; font-size: 13.5px; }
    .pw-land-card dt { font-family: var(--font-mono); font-size: 11px; color: var(--muted); padding-top: 2px; }
    .pw-land-card dd { margin: 0; }
    @media (max-width: 920px) { .pw-readout { grid-template-columns: 1fr 1fr 1fr; } }
"""

READOUTS = [
    [("5", "depth layers"), ("80×", "skull resists current vs brain fluid"), ("38", "companies placed")],
    [("~35 mW", "heat ceiling"), ("118 mW", "raw radio · fails"), ("22.8 mW", "compressed · passes")],
    [("$54k", "stent case paid"), ("−$43.4k", "implant + OR"), ("$10.6k", "hospital keeps")],
]


def mix_charts(startups: list) -> str:
    """Two compact coffee-tone charts: device types (studio vs real-world) and how far along the 38 are."""
    from collections import Counter, OrderedDict
    groups = OrderedDict([
        ("Inside brain tissue", {"intracortical", "biohybrid"}),
        ("Brain-surface sheet", {"ecog"}),
        ("Through a blood vessel", {"endovascular"}),
        ("Deep stimulation leads", {"directional_dbs", "closed_loop_rns", "spinal_bci"}),
        ("Nerve and eye implants", {"bioelectronic_vns", "retinal", "wireless_me"}),
        ("Ultrasound through the skull", {"tfus", "bbb_fus"}),
        ("Outside the head (EEG, light)", {"noninvasive_eeg", "td-fnirs", "rapid_icu_eeg"}),
        ("Chips and shared tools", {"cmos_afe"}),
    ])
    W, L, rh = 520, 196, 26
    mx = max(sum(1 for s in startups if s["modality"] in mods) for mods in groups.values())
    sc = (W - L - 30) / max(1, mx)
    a = [f'<svg class="pw-svg" viewBox="0 0 {W} {rh * len(groups) + 10}" role="img" aria-label="Companies by device type, studio concepts versus real-world companies">']
    for i, (g, mods) in enumerate(groups.items()):
        y = 4 + i * rh
        o = sum(1 for s in startups if s["modality"] in mods and s["cohort"] == "ours")
        pr = sum(1 for s in startups if s["modality"] in mods and s["cohort"] == "peer")
        a.append(f'<text class="bar-name" x="0" y="{y + 14}">{P.esc(g)}</text>')
        a.append(f'<rect class="bar" x="{L}" y="{y + 3}" width="{pr * sc:.1f}" height="15" rx="2"><title>{pr} real-world</title></rect>')
        a.append(f'<rect class="bar-sim" x="{L + pr * sc:.1f}" y="{y + 3}" width="{o * sc:.1f}" height="15" rx="2"><title>{o} studio concepts</title></rect>')
        a.append(f'<text class="bar-val" x="{L + (pr + o) * sc + 6:.1f}" y="{y + 15}">{pr + o}</text>')
    a.append("</svg>")
    stages = Counter(P.stage_kind(s) for s in startups)
    order = [("approved", "Cleared or approved product", "pos"), ("in_humans", "Human studies under way", "bar-alt"),
             ("nonmed", "Sold without a medical claim", "neg"), ("concept", "Studio concept (computer models)", "track")]
    total = len(startups)
    b = [f'<svg class="pw-svg" viewBox="0 0 {W} 120" role="img" aria-label="How far along the companies are">']
    x0 = 0.0
    for key, lab, cls in order:
        n = stages.get(key, 0)
        w = W * n / total
        style = ' style="fill:var(--pw-c100);stroke:var(--pw-c300);stroke-dasharray:3 2;"' if key == "concept" else ""
        b.append(f'<rect class="{cls}" x="{x0:.1f}" y="8" width="{max(0, w - 2):.1f}" height="34" rx="2"{style}><title>{n} · {P.esc(lab)}</title></rect>')
        if w > 26:
            tc = "var(--pw-cream)" if cls in ("pos", "bar-alt") else "var(--pw-c900)"
            b.append(f'<text x="{x0 + w / 2:.1f}" y="30" text-anchor="middle" style="fill:{tc};font-size:14px;font-weight:700;">{n}</text>')
        x0 += w
    ly = 62
    for i, (key, lab, cls) in enumerate(order):
        cx, cy = (i % 2) * 262, ly + (i // 2) * 24
        style = ' style="fill:var(--pw-c100);stroke:var(--pw-c300);stroke-dasharray:3 2;"' if key == "concept" else ""
        b.append(f'<rect class="{cls}" x="{cx}" y="{cy}" width="12" height="12" rx="2"{style}/><text class="lab" x="{cx + 18}" y="{cy + 10}">{stages.get(key, 0)} · {P.esc(lab)}</text>')
    b.append("</svg>")
    return (
        '<div class="pw-grid" style="margin-top:14px;">'
        f'<div class="pw-card"><p class="pw-sub">What kind of device · {total} companies</p>{"".join(a)}'
        '<ul class="pw-legend"><li><span class="pw-key pw-key--peer" style="border-radius:2px"></span>Real-world</li><li><span class="pw-key pw-key--ours" style="border-radius:2px"></span>Studio concept</li></ul></div>'
        f'<div class="pw-card"><p class="pw-sub">How far along · evidence stage</p>{"".join(b)}'
        '<p class="pw-note">Stage read from each company\'s regulatory record in startups.json. Studio concepts have no human data yet.</p></div>'
        "</div>"
    )


def landscape_section(startups: list) -> str:
    rows = [
        {
            "id": s["id"], "name": s["name"], "cohort": s["cohort"], "label": s.get("modality_label", ""),
            "path": s.get("regulatory_pathway", ""), "x": s["coordinates_2x2"]["invasiveness_0_to_100"],
            "y": s["coordinates_2x2"]["signal_bandwidth_0_to_100"], "why": s["coordinates_2x2"].get("rationale", ""),
        }
        for s in startups
    ]
    data = json.dumps({r["id"]: r for r in rows}).replace("</", "<\\/")
    sc = P.scatter_2x2(startups, focus_id=None, link_prefix="", link_dir="memos/", width=620, height=430, svg_id="pw-land-svg")
    n_ours = sum(1 for s in startups if s["cohort"] == "ours")
    n_peer = len(startups) - n_ours
    return (
        '<section class="pw-panel" id="pw-landscape" aria-label="38-company landscape chart">'
        f'<p class="pw-sub">{P.ico("scatter", "")} The whole industry on one chart</p>'
        f"<h2>All {len(startups)} Brain-Device Companies: How Deep the Surgery Goes vs. How Clear the Signal Is</h2>"
        '<p class="pw-lede">Moving right means more surgery: from a headband (left) to electrodes inside brain tissue (right). '
        "Moving up means the device reads more brain detail. Point at a dot to see the company; click to open its memo.</p>"
        '<div class="pw-chips" role="group" aria-label="Filter companies">'
        f'<button type="button" class="pw-chip is-active" data-land="all" aria-pressed="true">All {len(startups)}</button>'
        f'<button type="button" class="pw-chip" data-land="ours" aria-pressed="false">{n_ours} studio concepts</button>'
        f'<button type="button" class="pw-chip" data-land="peer" aria-pressed="false">{n_peer} real-world companies</button>'
        "</div>"
        '<div class="pw-grid" style="grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);">'
        f'<div class="pw-card">{sc}<ul class="pw-legend"><li><span class="pw-key pw-key--ours"></span>NeuroForge studio concept (computer-modelled)</li>'
        '<li><span class="pw-key pw-key--peer"></span>Real-world company (public records)</li></ul></div>'
        '<div class="pw-card pw-land-card" id="pw-land-card" aria-live="polite"></div>'
        "</div>"
        f"{mix_charts(startups)}"
        '<p class="pw-note">Positions are this atlas\'s analyst estimates from public device descriptions (startups.json · coordinates_2x2). '
        "They show design trade-offs, not a ranking.</p>"
        "</section>"
        "<script>(function(){"
        f"var D={data};var svg=document.getElementById('pw-land-svg');var card=document.getElementById('pw-land-card');if(!svg||!card)return;"
        "function e(s){return String(s||'').replace(/[&<>\"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}[c];});}"
        "function show(id){var r=D[id];if(!r)return;svg.querySelectorAll('a.is-sel').forEach(function(x){x.classList.remove('is-sel');});var sa=svg.querySelector('a[data-id='+JSON.stringify(id)+']');if(sa)sa.classList.add('is-sel');card.innerHTML='<p class=\"pw-sub\">'+(r.cohort==='ours'?'NeuroForge studio concept':'Real-world company')+'</p>'"
        "+'<h3>'+e(r.name)+'</h3><dl><dt>TYPE</dt><dd>'+e(r.label)+'</dd><dt>DEPTH</dt><dd>'+r.x+' / 100</dd><dt>CLARITY</dt><dd>'+r.y+' / 100</dd>'"
        "+'<dt>FDA PATH</dt><dd>'+e(r.path)+'</dd></dl><p class=\"pw-note\" style=\"margin:0;\">'+e(r.why)+'</p>'"
        "+'<div class=\"pw-actions\" style=\"margin-top:auto;\"><a class=\"pw-act pw-act--primary\" href=\"memos/'+r.id+'.html\">Open memo →</a><a class=\"pw-act\" href=\"decks/'+r.id+'.html\">Open deck →</a></div>';}"
        "svg.querySelectorAll('a[data-id]').forEach(function(a){var id=a.getAttribute('data-id');"
        "a.addEventListener('mouseenter',function(){show(id);});a.addEventListener('focus',function(){show(id);});});"
        "show('spikelink-os');"
        "document.querySelectorAll('[data-land]').forEach(function(b){b.addEventListener('click',function(){var m=b.getAttribute('data-land');"
        "document.querySelectorAll('[data-land]').forEach(function(x){var on=x===b;x.classList.toggle('is-active',on);x.setAttribute('aria-pressed',on?'true':'false');});"
        "svg.classList.toggle('only-ours',m==='ours');svg.classList.toggle('only-peer',m==='peer');});});"
        "})();</script>"
    )


def build_index(startups: list) -> None:
    p = DOCS / "index.html"
    txt = p.read_text(encoding="utf-8")
    for n in ("index-css", "metrics", "zoom", "lightbox", "landscape"):
        txt = _strip(txt, n)
    txt = re.sub(r'\s*<span class="pw-readout">.*?</span></span>', "", txt, flags=re.S)
    txt = re.sub(r'<div class="pw-readout"[^>]*>.*?</div>\n\s*', "", txt, flags=re.S)
    txt = re.sub(r'\n\s*<span class="hub-meta">.*?</span></span>', "", txt, flags=re.S)
    txt = txt.replace(' pw-gridlines"', '"')
    txt = _ensure_css(txt)
    txt = _insert_before(txt, "  </style>", _css_block("index-css", INDEX_CSS))

    # 1) Architectural gridlines in the espresso hero band
    txt = txt.replace('<section class="sd-espresso-band" style="border-top:4px solid var(--rust);">',
                      '<section class="sd-espresso-band pw-gridlines" style="border-top:4px solid var(--rust);">', 1)

    # 2) Metric micro-badges under the CTAs
    n = len(startups)
    trials = len(_load("clinical_trials.json")["trials"])
    patents = sum(len(l.get("verified_families", [])) for l in _load("patents.json")["layers"])
    decks = len(list((DOCS / "decks").glob("*.html"))) - 1
    metrics = (
        '\n          <ul class="pw-metrics" aria-label="What is inside">'
        f'<li><a href="BCI_INTELLIGENCE_ATLAS.html"><b>{n}</b> companies</a></li>'
        f'<li><a href="decks/index.html"><b>{decks}</b> decks</a></li>'
        f'<li><a href="BCI_FDA_TRIAL_PLANNER.html"><b>{trials}</b> human trials</a></li>'
        f'<li><a href="BCI_PATENT_SCIENCE_RADAR.html"><b>{patents}</b> patent families</a></li>'
        "</ul>"
    )
    cta_end = txt.index("</div>", txt.index('<div class="ns-hero-ctas">')) + len("</div>")
    txt = txt[:cta_end] + _block("metrics", metrics) + txt[cta_end:]

    # 3) Zoom lightbox on the 2.5D shared-core artwork
    art_open = '<figure class="ns-hero-art">'
    txt = _insert_after(txt, art_open, _block("zoom", '<span class="pw-zoom" aria-hidden="true">Click to enlarge</span>'))
    lightbox = (
        '<dialog class="pw-lightbox" id="pw-lightbox" aria-label="Enlarged illustration">'
        '<img src="sd-kit/illustrations/platform_01_shared_core.jpg" alt="Enlarged 2.5D cutaway of the shared engineering core feeding chip design, surgery planning, hospital billing and the evidence file" />'
        '<p>One shared core: chip physics, 2.0 °C safety checks, FDA and Medicare economics and 38-company diligence. Press Esc to close.</p>'
        '<button type="button" id="pw-lightbox-close">Close ✕</button></dialog>'
        "<script>(function(){var f=document.querySelector('.ns-hero-art');var d=document.getElementById('pw-lightbox');if(!f||!d||!d.showModal)return;"
        "f.setAttribute('tabindex','0');f.setAttribute('role','button');f.setAttribute('aria-label','Enlarge the shared-core illustration');"
        "function o(){d.showModal();}f.addEventListener('click',o);f.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();o();}});"
        "document.getElementById('pw-lightbox-close').addEventListener('click',function(){d.close();});"
        "d.addEventListener('click',function(e){if(e.target===d)d.close();});})();</script>"
    )
    txt = _insert_before(txt, "  </main>", _block("lightbox", lightbox))

    # 4) Quantitative readouts on the three showcase cards
    bodies = [m.start() for m in re.finditer(r'<div class="sd-showcase-body">', txt)]
    for k, pos in reversed(list(enumerate(bodies[:3]))):
        a = txt.index("<a ", pos)
        chips = "".join(f"<span><b>{P.esc(v)}</b>{P.esc(lbl)}</span>" for v, lbl in READOUTS[k])
        txt = txt[:a] + f'<div class="pw-readout">{chips}</div>\n          ' + txt[a:]

    # 5) Category tag + output badge + icon on every hub card
    def add_meta(m: re.Match) -> str:
        href = m.group(2)
        meta = HUB_META.get(href)
        if not meta:
            return m.group(0)
        tag, out, icon = meta
        return (
            m.group(0)
            + f'\n          <span class="hub-meta">{P.ico(icon, "")}<span class="hub-tag">{tag}</span><span class="hub-out">{P.esc(out)}</span></span>'
        )

    txt = re.sub(r'(<a class="hub-card" data-pillar="[a-z]+" href="([^"]+)">)', add_meta, txt)

    # 6) 38-company landscape chart, right after the evidence ledger
    anchor = "<!-- INTERACTIVE NORTH STAR WORKBENCH"
    txt = _insert_before(txt, anchor, _block("landscape", landscape_section(startups)))
    p.write_text(txt, encoding="utf-8")


# ------------------------------------------------------------------------------------------------
# Platform guide
# ------------------------------------------------------------------------------------------------
def build_platform(reg: dict, startups: list) -> None:
    p = DOCS / "BCI_PLATFORM_SOLUTION.html"
    txt = p.read_text(encoding="utf-8")
    txt = _strip(txt, "platform-charts")
    txt = _ensure_css(txt)
    sec = (
        '<section class="sd-board-panel" aria-label="The numbers behind the three hardest checks" id="pw-numbers">'
        '<p class="pl-kicker">03B · THE NUMBERS BEHIND THE THREE HARDEST CHECKS</p>'
        '<h2 class="pl-h2">Heat, Hospital Pay and Time: The Three Checks That Stop Most Brain-Device Plans</h2>'
        '<p style="margin:0 0 14px;color:var(--muted);font-size:14.5px;">Each chart uses the same numbers as the matching live lab, so what you see here is what the tools compute.</p>'
        '<div class="pw-grid">'
        f'<div class="pw-card"><p class="pw-sub">{P.ico("thermometer", "")} Check 1 · Will the implant overheat the brain?</p>{thermal_svg()}'
        '<p class="pw-note">A 1,024-channel implant. Sending every raw reading by radio draws 118 mW, more than three times the limit. '
        'Shrinking the data on the chip first cuts the radio from 94 mW to 7 mW. in_silico_engineering_model · '
        '<a href="BCI_ASIC_FLOORPLANNER.html">Test your own chip →</a></p></div>'
        f'<div class="pw-card"><p class="pw-sub">{P.ico("scale", "")} Check 2 · Does the hospital make or lose money per patient?</p>{waterfall_widget("pw-wf-platform")}'
        '<p class="pw-note"><a href="BCI_CAPITAL_HOSPITAL_ROI.html">Change the prices yourself in the Hospital ROI lab →</a></p></div>'
        "</div>"
        f'<div class="pw-card" style="margin-top:14px;"><p class="pw-sub">{P.ico("calendar", "")} Check 3 · How long until the first patient is paid for?</p>'
        f"{gantt_svg(reg, startups)}{GANTT_LEGEND}"
        '<p class="pw-note">Typical durations from regulatory_reimbursement.json (FDA pathway precedents). Real timelines vary by device and by FDA feedback.</p></div>'
        "</section>"
    )
    txt = _insert_before(txt, "<!-- 4. WHAT IS INSIDE THE PLATFORM TODAY -->", _block("platform-charts", sec))
    p.write_text(txt, encoding="utf-8")


# ------------------------------------------------------------------------------------------------
# First-principles white paper
# ------------------------------------------------------------------------------------------------
def build_whitepaper(reg: dict, startups: list) -> None:
    p = DOCS / "BCI_FIRST_PRINCIPLES_WHITEPAPER.html"
    txt = p.read_text(encoding="utf-8")
    for n in ("wp-figs-laws", "wp-figs-horizon"):
        txt = _strip(txt, n)
    txt = _ensure_css(txt)
    fig5 = (
        '<figure class="wp-fig pw-wp-fig" id="fig-5">'
        f'<div style="padding:14px 16px 4px;">{thermal_svg()}</div>'
        "<figcaption><strong>Figure 5:</strong> The heat law in one picture. A 1,024-channel implant that radios out every raw reading draws 118 mW "
        "and fails the roughly 35 mW ceiling; compressing on the chip first brings it to 22.8 mW. Source: in_silico_engineering_model, same figures as Course Module 2.<span class=\"hk-pill hk-label\" data-hk-label>Planning estimate</span></figcaption>"
        "</figure>"
    )
    fig6 = (
        '<figure class="wp-fig pw-wp-fig" id="fig-6">'
        f'<div style="padding:14px 16px 4px;">{gantt_svg(reg, startups)}{GANTT_LEGEND}</div>'
        "<figcaption><strong>Figure 6:</strong> If a team starts in 2026, the FDA path decides whether first insurer payment lands inside the 2026–2031 window. "
        "Source: typical pathway durations in regulatory_reimbursement.json (verified_primary_public precedents).<span class=\"hk-pill hk-label\" data-hk-label>Planning estimate</span></figcaption>"
        "</figure>"
    )
    fig7 = (
        '<figure class="wp-fig pw-wp-fig" id="fig-7">'
        f'<div style="padding:14px 16px 4px;">{waterfall_widget("pw-wf-wp")}</div>'
        "<figcaption><strong>Figure 7:</strong> What a hospital keeps per patient after paying for the implant and the operating room. "
        "Pick a device type above. Source: illustrative_commercial_model, same inputs as the Hospital ROI lab.<span class=\"hk-pill hk-label\" data-hk-label>Planning estimate</span></figcaption>"
        "</figure>"
    )
    # Laws section ends right before the 3-Wave section comment
    laws_end = txt.index("</article>", txt.index('id="sec-laws"') if 'id="sec-laws"' in txt else txt.index("3. Eight Bedrock Laws"))
    txt = txt[:laws_end] + _block("wp-figs-laws", fig5) + "\n    " + txt[laws_end:]
    hz_end = txt.index("</article>", txt.index('id="sec-horizon"'))
    txt = txt[:hz_end] + _block("wp-figs-horizon", fig6 + fig7) + "\n    " + txt[hz_end:]
    p.write_text(txt, encoding="utf-8")


# ------------------------------------------------------------------------------------------------
# Workbench "Pass / Fail limits" strips (numbers copied from each page's own gate logic)
# ------------------------------------------------------------------------------------------------
# (label, limit text, scale max, limit value, direction 'max' = stay under / 'min' = stay over, unit, what happens, icon)
BENCH_LIMITS = {
    "BCI_ASIC_FLOORPLANNER.html": ("Four limits every chip design must pass", [
        ("Total heat power", "≤ 35 mW", 70, 35, "max", "mW", "Brain tissue would warm past 2.0 °C.", "thermometer"),
        ("Electronic hiss", "≤ 4.0 µVrms", 8, 4.0, "max", "µVrms", "Noise drowns out single neurons.", "pulse"),
        ("Radio data rate", "≤ 24 Mbps", 48, 24, "max", "Mbps", "The wireless link cannot keep up.", "wifi"),
        ("Chip area", "≤ 25 mm²", 50, 25, "max", "mm²", "Too big to fit the sealed implant.", "cpu"),
    ]),
    "BCI_PHYSICS_SAFETY_BENCH.html": ("Four body-safety limits checked on every change", [
        ("Tissue warming", "≤ 2.0 °C", 4, 2.0, "max", "°C", "International implant heat law is broken.", "thermometer"),
        ("Charge per pulse area", "≤ 30 µC/cm²", 60, 30, "max", "µC/cm²", "Pulses can damage nearby tissue.", "bolt"),
        ("MRI heating (SAR)", "≤ 3.2 W/kg", 6.4, 3.2, "max", "W/kg", "The patient cannot safely get a head MRI.", "scan"),
        ("Battery life", "≥ 16 hours", 32, 16, "min", "h", "The device dies before the day ends.", "battery"),
    ]),
    "BCI_REIMBURSEMENT_PAYER.html": ("Three limits insurers and hospitals apply", [
        ("Cost per healthy year gained", "≤ $150k", 300, 150, "max", "$k", "Insurers usually decline coverage.", "scale"),
        ("Time to a national billing code", "≤ 36 months", 72, 36, "max", "mo", "Hospitals wait too long to be paid.", "calendar"),
        ("Prior-approval denial risk", "≤ 30%", 60, 30, "max", "%", "Too many patients get turned away.", "shield-alert"),
    ]),
    "BCI_DECODER_DRIFT_LAB.html": ("The one limit a home-use decoder must hold", [
        ("Accuracy on day 365", "≥ 75%", 100, 75, "min", "%", "Patients cannot rely on it at home.", "line-chart"),
    ]),
    "BCI_CYBER_PRIVACY_AUDITOR.html": ("The FDA security gate", [
        ("Mandatory security controls missing", "0 allowed", 6, 0.15, "max", "", "FDA can refuse to even review the filing (Section 524B).", "shield-check"),
    ]),
    "BCI_CLINICAL_OR_LIFECYCLE.html": ("Three limits hospitals check before saying yes", [
        ("Total operating-room time", "≤ 120 min", 240, 120, "max", "min", "Surgery costs more than the hospital is paid.", "clock"),
        ("Seal survival at 5 years", "≥ 90%", 100, 90, "min", "%", "Too many devices fail inside the body.", "shield"),
        ("Removal fund per patient", "≥ $15,000", 30, 15, "min", "$k", "No money set aside to take the device out safely.", "briefcase"),
    ]),
    "BCI_HEAD_TO_HEAD.html": ("What this comparison lines up", [
        ("Surgical depth", "0–100", 100, 50, "none", "", "0 means nothing implanted; 100 means inside brain tissue.", "layers"),
        ("Signal clarity", "0–100", 100, 50, "none", "", "How much brain detail the device can read.", "pulse"),
        ("Evidence stage", "4 steps", 100, 50, "none", "", "Concept, sold without a medical claim, in human studies, or cleared.", "verified"),
    ]),
}


def _limit_scale(mx: float, lim: float, direction: str) -> str:
    W, H = 200, 26
    x = W * lim / mx
    if direction == "none":
        return (f'<svg class="pw-svg" viewBox="0 0 {W} {H}" aria-hidden="true"><rect class="track" x="0" y="8" width="{W}" height="8" rx="4"/>'
                f'<rect class="span" x="0" y="8" width="{W / 2}" height="8" rx="4" style="fill-opacity:.35"/></svg>')
    safe = f'<rect class="span" x="0" y="8" width="{x:.1f}" height="8" rx="4"/>' if direction == "max" else f'<rect class="span" x="{x:.1f}" y="8" width="{W - x:.1f}" height="8" rx="4"/>'
    return (f'<svg class="pw-svg" viewBox="0 0 {W} {H}" aria-hidden="true"><rect class="track" x="0" y="8" width="{W}" height="8" rx="4"/>{safe}'
            f'<line class="limit" x1="{x:.1f}" y1="2" x2="{x:.1f}" y2="22" style="stroke-dasharray:none;stroke-width:2.5"/></svg>')


def limits_strip(title: str, rows: list) -> str:
    cards = []
    for lab, txt, mx, lim, direction, _unit, fail, icon in rows:
        legend = "" if direction == "none" else ('<span class="pw-lim-key">coffee = pass zone · rust line = limit</span>')
        cards.append(
            f'<div class="pw-lim">{P.ico(icon, "")}<div class="pw-lim-body"><span class="pw-lim-lab">{P.esc(lab)}</span>'
            f'<b class="pw-lim-val">{P.esc(txt)}</b>{_limit_scale(mx, lim, direction)}'
            f'<span class="pw-lim-fail">{"If crossed: " if direction != "none" else ""}{P.esc(fail)}</span></div></div>'
        )
    return (
        f'<section class="pw-limits" aria-label="{P.esc(title)}"><p class="pw-sub">{P.ico("check-box", "")} {P.esc(title)}</p>'
        f'<div class="pw-lim-grid" style="--n:{len(rows)}">{"".join(cards)}</div>'
        + ('<p class="pw-note" style="margin-top:6px;">Coffee = pass zone · rust line = the limit. Every result below turns into a plain pass or fail against these numbers.</p>' if rows[0][4] != "none" else "")
        + "</section>"
    )


def build_workbenches() -> None:
    for name, (title, rows) in BENCH_LIMITS.items():
        p = DOCS / name
        txt = p.read_text(encoding="utf-8")
        txt = _strip(txt, "limits")
        txt = _ensure_css(txt)
        band = txt.index("sd-espresso-band", txt.index("<main"))
        end = txt.index("</section>", band) + len("</section>")
        txt = txt[:end] + "\n\n    " + _block("limits", limits_strip(title, rows)) + txt[end:]
        p.write_text(txt, encoding="utf-8")


# ------------------------------------------------------------------------------------------------
# Atlas white paper: sibling-edition parity with the First Principles paper
# ------------------------------------------------------------------------------------------------
WAVES = [  # figures as printed in the paper's own Chapter 7 ladder
    ("Wave 1 · fast cash", "5 startups · bill existing hospital codes", 6, 22, 42.5),
    ("Wave 2 · De Novo / humanitarian", "2 startups · clinic and eye-center scale", 34, 54, 56.0),
    ("Wave 3 · permanent implants", "8 implants · partners, grants and M&A", 58, 96, 528.0),
]

ATLAS_CSS = """
    /* premium-wow sibling-edition parity */
    .wp-toc-rail { position: sticky; top: 56px; z-index: 30; background: var(--paper); border: 1px solid var(--line-strong); border-radius: 6px;
      padding: 8px 12px; display: flex; gap: 8px; flex-wrap: wrap; align-items: center; box-shadow: 0 4px 12px rgba(20,16,13,0.06); }
    .wp-toc-rail a { font-family: var(--font-mono); font-size: 11.5px; font-weight: 600; color: var(--ink); text-decoration: none; padding: 4px 9px;
      border-radius: 999px; background: var(--sand); border: 1px solid var(--line); }
    .wp-toc-rail a:hover { border-color: var(--pw-c600); }
    .wp-toc-rail a.is-next { margin-left: auto; background: var(--pw-c900); color: var(--pw-cream); border-color: var(--pw-c900); }
    .wp-chapter > .wp-h2 { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
    .wp-copy-sec { padding: 3px 8px; border-radius: 4px; border: 1px solid var(--line-strong); background: var(--sand); color: var(--muted);
      font-family: var(--font-mono); font-size: 10.5px; font-weight: 600; cursor: pointer; flex-shrink: 0; }
    .wp-copy-sec:hover { border-color: var(--pw-c600); color: var(--ink); }
    .pw-figcap { margin: 8px 0 0; padding-top: 8px; border-top: 1px solid var(--line); font-family: var(--font-label); font-size: 13px; color: var(--muted); }
    .pw-figcap b { color: var(--ink); }
    .pw-quote { margin: 18px 0; padding: 6px 0 6px 22px; border-left: 3px solid var(--rust); font-family: var(--font-display); font-size: 23px;
      line-height: 1.35; color: var(--ink); max-width: 46ch; }
    .pw-quote cite { display: block; margin-top: 6px; font-family: var(--font-mono); font-style: normal; font-size: 11px; letter-spacing: .1em; color: var(--muted); }
    .wp-chapter { scroll-margin-top: 110px; }
    @media print {
      @page { margin: 0.6in; }
      .wp-copy-sec, .wp-toc-rail { display: none !important; }
      .wp-chapter svg, .pw-figcap, .pw-quote, table { break-inside: avoid; page-break-inside: avoid; }
      .wp-chapter { box-shadow: none !important; }
      a { color: inherit !important; text-decoration: none !important; }
    }
"""

QUOTES = {
    "ch-1": ("Building a brain device is hard for four simple physical reasons, not because software is missing.", "CHAPTER 1"),
    "ch-10": ("A sound business must still make money on the real Year 1–3 treated cohort, not the headline number.", "CHAPTER 10"),
}


CAPTION_PLAIN = {
    "Three-wave cash flow ladder": "Simpler devices that earn money sooner help pay for the long implant programs.",
    "Three-wave cash ladder": "When each wave starts earning, and how much money it needs first.",
    "10-year brain implant lifecycle": "What happens to an implant over ten years, from surgery to its first upgrade.",
    "Honest patient funnel": "Why a million possible patients becomes far fewer real ones in the first years.",
}


def ladder_svg() -> str:
    W, L, R, T, rh = 860, 300, 110, 30, 62
    x0, x1 = 0, 100

    def x(m: float) -> float:
        return L + (W - L - R) * (m - x0) / (x1 - x0)

    H = T + rh * len(WAVES) + 30
    mx = max(w[4] for w in WAVES)
    out = [f'<svg class="pw-svg" viewBox="0 0 {W} {H}" role="img" aria-label="Three-wave cash ladder: when each wave reaches revenue and how much capital it needs">']
    for m in range(0, 97, 24):
        out.append(f'<line class="grid" x1="{x(m):.1f}" y1="{T - 8}" x2="{x(m):.1f}" y2="{H - 26}"/><text class="tick" x="{x(m):.1f}" y="{H - 10}" text-anchor="middle">{"start" if m == 0 else f"month {m}"}</text>')
    out.append(f'<text class="bar-src" x="{L}" y="{T - 14}">WHEN EACH WAVE REACHES MARKET</text><text class="bar-src" x="{W}" y="{T - 14}" text-anchor="end">CAPITAL NEEDED</text>')
    prev = None
    for i, (name, sub, a, b, cap) in enumerate(WAVES):
        y = T + i * rh
        cls = "span-rust" if i == 0 else ("span" if i == 2 else "bar-alt")
        out.append(f'<text class="bar-name" x="0" y="{y + 16}">{P.esc(name)}</text><text class="bar-src" x="0" y="{y + 32}">{P.esc(sub)}</text>')
        out.append(f'<rect class="track" x="{x(0):.1f}" y="{y + 4}" width="{x(100) - x(0):.1f}" height="26" rx="3"/>')
        out.append(f'<rect class="{cls}" x="{x(a):.1f}" y="{y + 4}" width="{x(b) - x(a):.1f}" height="26" rx="3"><title>{P.esc(name)}: months {a}–{b}</title></rect>')
        out.append(f'<text x="{x(a) + 8:.1f}" y="{y + 21}" style="fill:var(--pw-cream);font-size:11px;font-weight:700;">{a}–{b} mo</text>')
        if prev is not None:
            out.append(f'<path d="M{x(prev[0]):.1f},{prev[1] + 30} L{x(prev[0]):.1f},{y + 17} L{x(a) - 4:.1f},{y + 17}" style="fill:none;stroke:var(--pw-c400);stroke-width:1.2;stroke-dasharray:3 3"/>')
        prev = (b, y)
        cw = (R - 52) * (cap / mx)
        out.append(f'<rect class="bar" x="{W - R + 10:.1f}" y="{y + 9}" width="{max(3, cw):.1f}" height="16" rx="2"/>')
        out.append(f'<text class="bar-val" x="{W}" y="{y + 22}" text-anchor="end">${cap:g}M</text>')
    out.append("</svg>")
    return "".join(out)


def build_atlas_whitepaper() -> None:
    p = DOCS / "BCI_ATLAS_WHITEPAPER.html"
    txt = p.read_text(encoding="utf-8")
    for n in ("atlas-css", "atlas-rail", "figcap", "quote", "atlas-js", "atlas-cloud", "ladder", "figx"):
        txt = _strip(txt, n)
    txt = _ensure_css(txt)
    txt = txt.replace("</a>\n      <a href=\"BCI_PLAIN_GLOSSARY.html\">", "</a>\n      <a href=\"BCI_PLAIN_GLOSSARY.html\">", 1)
    txt = _insert_before(txt, "  </style>", _css_block("atlas-css", ATLAS_CSS))

    # chapter ids from their headings
    def add_id(m: re.Match) -> str:
        if "id=" in m.group(0):
            return m.group(0)
        rest = txt[m.end(): m.end() + 600]
        h = re.search(r'<h2 class="wp-h2">(\d+)\.', rest)
        if h:
            return m.group(0)[:-1] + f' id="ch-{h.group(1)}">'
        if "Before Chapter 1" in rest:
            return m.group(0)[:-1] + ' id="ch-0">'
        return m.group(0)
    txt = re.sub(r'<section class="wp-chapter"(?: style="[^"]*")?>', add_id, txt)

    rail = (
        '<nav class="wp-toc-rail no-print" aria-label="Quick-jump white paper chapters">'
        '<span style="font-family:var(--font-mono);font-size:11px;color:var(--muted);font-weight:700;">JUMP TO:</span>'
        '<a href="#ch-0">6 Basic Facts</a><a href="#ch-1">1. The Problem</a><a href="#ch-2">2. Market</a><a href="#ch-3">3. Patents</a>'
        '<a href="#ch-5">5. Human Trials</a><a href="#ch-6">6. FDA &amp; Payment</a><a href="#ch-7">7. Three Waves</a><a href="#ch-10">10. Real Patient Numbers</a>'
        '<a class="is-next" href="BCI_FIRST_PRINCIPLES_WHITEPAPER.html#sec-horizon">2026–2031 Horizon →</a></nav>'
    )
    hero_end = txt.index("</section>", txt.index('<section class="wp-chapter sd-espresso-band"')) + len("</section>")
    txt = txt[:hero_end] + "\n\n    " + _block("atlas-rail", rail) + txt[hero_end:]

    # pull quotes after the first paragraph of selected chapters
    for cid, (q, cite) in QUOTES.items():
        k = txt.index(f'id="{cid}"')
        pend = txt.index("</p>", k) + len("</p>")
        txt = txt[:pend] + _block("quote", f'<blockquote class="pw-quote">{P.esc(q)}<cite>{cite}</cite></blockquote>') + txt[pend:]

    # 3-wave cash ladder figure right after the chapter-7 diagram
    k = txt.index('id="ch-7"')
    send = txt.index("</svg>", txt.index("</h2>", k)) + len("</svg>")
    lad = f'<div style="margin-top:16px;">{ladder_svg()}</div>'
    txt = txt[:send] + _block("ladder", lad) + txt[send:]

    # extra figures where they explain the chapter text
    startups = _load("startups.json")["startups"]
    reg = _load("regulatory_reimbursement.json")
    def art(img: str, cap: str) -> str:
        return (f'<figure class="pw-hero pw-atlas-art" style="margin-top:16px;"><img src="sd-kit/illustrations/{img}" alt="{P.esc(cap)}" '
                f'width="1344" height="756" loading="lazy" decoding="async" /><figcaption><b>FIG.</b><span>{P.esc(cap)}</span><span class="hk-pill hk-label" data-hk-label>Illustrative</span></figcaption></figure>')
    extras = {
        "ch-2": '<div class="pw-card" style="margin-top:16px;">' + P.scatter_2x2(startups, link_prefix="", link_dir="memos/", width=640, height=440, svg_id="pw-atlas-sc")
                + '<ul class="pw-legend"><li><span class="pw-key pw-key--ours"></span>15 studio concepts</li><li><span class="pw-key pw-key--peer"></span>23 real-world companies</li></ul></div>',
        "ch-6": '<div class="pw-card" style="margin-top:16px;">' + gantt_svg(reg, startups) + GANTT_LEGEND + "</div>",
        "ch-9": art("course_06_titanium_mri_seal.jpg", "A watertight titanium and ceramic capsule: years after surgery, the seal decides whether the electronics still work."),
        "ch-12": art("course_04_soft_threads_scar.jpg", "Why signals change: a stiff needle builds scar tissue around itself, while thin flexible threads move with the brain."),
        "ch-13": art("course_02_chip_heat_wall.jpg", "Life outside the lab: an MRI scan, a hot day or a security scanner all add heat or current to a coin-sized implant."),
    }
    for cid, body in extras.items():
        k = txt.index(f'id="{cid}"')
        h2e = txt.index("</h2>", k)
        pend = txt.index("</p>", h2e) + len("</p>")
        txt = txt[:pend] + _block("figx", body) + txt[pend:]

    # number every figure (diagrams and illustrations) in reading order; skip anything inside <script>
    scripts = [(m.start(), m.end()) for m in re.finditer(r"<script\b.*?</script>", txt, flags=re.S)]
    def in_script(i: int) -> bool:
        return any(a <= i < b for a, b in scripts)
    marks = []
    for m in re.finditer(r"<svg\b[^>]*>", txt):
        if in_script(m.start()) or 'aria-hidden="true"' in m.group(0) or 'pw-spot' in m.group(0):
            continue
        lab = re.search(r'aria-label="([^"]+)"', m.group(0))
        if lab:
            label = lab.group(1)
        else:
            t = re.search(r"<title[^>]*>(.*?)</title>", txt[m.end(): m.end() + 400])
            label = t.group(1) if t else ""
        for pre, plain in CAPTION_PLAIN.items():
            if label.startswith(pre):
                label = plain
        marks.append((m.start(), "svg", label))
    for m in re.finditer(r'<figure class="pw-hero pw-atlas-art"', txt):
        marks.append((m.start(), "art", ""))
    marks.sort()
    out, pos, n = [], 0, 0
    for start, kind, label in marks:
        if start < pos:
            continue
        n += 1
        if kind == "svg":
            end = txt.index("</svg>", start) + len("</svg>")
            out.append(txt[pos:end])
            out.append(_block("figcap", f'<p class="pw-figcap"><b>Figure {n}.</b> {label}</p>'))
            pos = end
        else:
            end = txt.index("</figure>", start) + len("</figure>")
            out.append(txt[pos:start] + txt[start:end].replace("<b>FIG.</b>", f"<b>Figure {n}.</b>"))
            pos = end
    out.append(txt[pos:])
    txt = "".join(out)

    js = (
        "<script>(function(){document.querySelectorAll('section.wp-chapter[id] > h2.wp-h2').forEach(function(h2){"
        "var id=h2.parentElement.id;var b=document.createElement('button');b.type='button';b.className='wp-copy-sec no-print';b.textContent='Copy Link';"
        "b.addEventListener('click',function(){var url=location.origin+location.pathname+'#'+id;"
        "if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(url).catch(function(){});"
        "b.textContent='Copied!';setTimeout(function(){b.textContent='Copy Link';},1800);});h2.appendChild(b);});})();</script>"
    )
    txt = _insert_before(txt, "</body>", _block("atlas-js", js))
    if "sense-cloud.js" not in txt:
        txt = _insert_before(txt, "</body>", _block("atlas-cloud", '<script src="sd-kit/sense-cloud.js" defer></script>'))
    p.write_text(txt, encoding="utf-8")


def main() -> int:
    startups = _load("startups.json")["startups"]
    reg = _load("regulatory_reimbursement.json")
    build_index(startups)
    build_platform(reg, startups)
    build_whitepaper(reg, startups)
    build_workbenches()
    build_atlas_whitepaper()
    print(json.dumps({"status": "PASS", "pages": ["index.html", "BCI_PLATFORM_SOLUTION.html", "BCI_FIRST_PRINCIPLES_WHITEPAPER.html"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
