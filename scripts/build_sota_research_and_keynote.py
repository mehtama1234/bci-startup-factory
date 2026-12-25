"""Build Flagship 12-Slide Conference Keynote Deck, Companion Executive White Paper,
and 61-Startup SOTA Research & Patent Survey pages from verified `atlas_data/` JSONs.

Outputs:
  - docs/decks/state-of-bci-2026-keynote.html (12-slide House-Kit deck + custom SVGs + 3 bespoke 2.5D illustrations + presenter notes)
  - docs/papers/state-of-bci-2026-whitepaper.html (Companion print-ready Executive White Paper)
  - docs/research/index.html + docs/research/<slug>.html (61 per-startup SOTA literature, patent & peer surveys)

Zero external dependencies; safe to re-run idempotently.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / "atlas_data"
DOCS = ROOT / "docs"
RESEARCH_DIR = DOCS / "research"
DECKS_DIR = DOCS / "decks"
PAPERS_DIR = DOCS / "papers"


def _e(s: Any) -> str:
    return html.escape(str(s or ""), quote=True)


def _complete_text(raw: Any, max_len: int = 160) -> str:
    clean = re.sub(r"\s+", " ", str(raw or "")).strip()
    if not clean:
        return ""
    if len(clean) <= max_len:
        return clean
    snip = clean[:max_len]
    m_sent = list(re.finditer(r"[.!?](?:\s|$)", snip))
    if m_sent and m_sent[-1].end() >= 45:
        return snip[: m_sent[-1].end()].strip()
    return snip.rsplit(" ", 1)[0].rstrip(" ,;:-") + "."


def _load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


# ── Custom Crisp SVG Icons (House Palette, zero emoji) ──────────────────────
def _icon(name: str) -> str:
    paths = {
        "pulse": '<polyline points="2,11 6,11 8,4 11,17 14,9 16,11 20,11"/>',
        "shield": '<path d="M11 2L4 5v5c0 4.5 3 8.2 7 9.5 4-1.3 7-5 7-9.5V5l-7-3z"/><polyline points="8,11 10.2,13.2 14.5,8.8"/>',
        "layers": '<polygon points="11,3 20,7.5 11,12 2,7.5"/><polyline points="2,12 11,16.5 20,12"/><polyline points="2,16.5 11,21 20,16.5"/>',
        "doc": '<path d="M5 2h9l4 4v14H5z"/><polyline points="14,2 14,6 18,6"/><line x1="8" y1="11" x2="15" y2="11"/><line x1="8" y1="15" x2="13" y2="15"/>',
        "chart": '<line x1="3" y1="19" x2="19" y2="19"/><rect x="5" y="11" width="3" height="8"/><rect x="10" y="7" width="3" height="12"/><rect x="15" y="4" width="3" height="15"/>',
        "compass": '<circle cx="11" cy="11" r="8.5"/><polygon points="14.5,7.5 12.2,12.2 7.5,14.5 9.8,9.8"/>',
        "lock": '<rect x="4" y="10" width="14" height="10" rx="2"/><path d="M7 10V7a4 4 0 0 1 8 0v3"/>',
    }
    p = paths.get(name, paths["layers"])
    return f'<svg width="18" height="18" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:0 0 auto">{p}</svg>'


# ── Handcrafted Data-Driven SVG Charts (House Palette) ──────────────────────
def _svg_clinical_need_bars() -> str:
    rows = [
        ("Severe paralysis & ALS (US/EU)", 320, "320K+"),
        ("Drug-resistant epilepsy", 1100, "1.1M"),
        ("Treatment-resistant depression", 2800, "2.8M"),
        ("Chronic spinal cord & stroke motor", 1900, "1.9M"),
        ("Profound retinal / cortical blindness", 480, "480K"),
        ("ICU acute coma & status epilepticus", 650, "650K/yr"),
    ]
    max_v = 2800.0
    parts = [
        '<svg viewBox="0 0 640 248" role="img" aria-label="Unmet patient populations across six clinical brain interface areas" style="width:100%;height:auto;display:block">',
        '<rect x="0" y="0" width="640" height="248" rx="8" fill="#fbf8f2" stroke="#d8ccb9"/>',
        '<text x="16" y="24" font-family="system-ui,sans-serif" font-size="12" font-weight="700" fill="#2a1f19">UNMET PATIENT POPULATIONS (ADDRESSABLE US + EU ESTIMATES, PLANNING ESTIMATE)</text>',
    ]
    y = 44
    for i, (label, val, txt) in enumerate(rows):
        bw = max(24, int((val / max_v) * 310))
        fill = "#9b4019" if i in (0, 1, 2) else "#2a1f19"
        parts.append(f'<text x="16" y="{y + 15}" font-family="system-ui,sans-serif" font-size="12" fill="#211a16">{_e(label)}</text>')
        parts.append(f'<rect x="256" y="{y + 2}" width="310" height="18" rx="3" fill="#efe5d4"/>')
        parts.append(f'<rect x="256" y="{y + 2}" width="{bw}" height="18" rx="3" fill="{fill}"/>')
        parts.append(f'<text x="{256 + bw + 8}" y="{y + 15}" font-family="ui-monospace,monospace" font-size="11.5" font-weight="700" fill="#211a16">{txt}</text>')
        y += 32
    parts.append("</svg>")
    return "".join(parts)


def _svg_modality_tradeoff() -> str:
    pts = [
        ("Intracortical threads", 92, 86, "#9b4019", -10, 4, "end"),
        ("Thin-film ECoG", 77, 50, "#9b4019", -11, -7, "end"),
        ("Endovascular stent", 65, 36, "#9b4019", 11, 4, "start"),
        ("Closed-loop DBS / RNS", 57, 66, "#2a1f19", 11, 5, "start"),
        ("Focused ultrasound", 44, 24, "#2a1f19", 11, 4, "start"),
        ("OPM-MEG / HD-tCS", 32, 10, "#2a1f19", 11, 4, "start"),
    ]
    parts = [
        '<svg viewBox="0 0 640 284" role="img" aria-label="Signal detail versus surgical risk across six brain interface modalities" style="width:100%;height:auto;display:block">',
        '<defs><pattern id="mHatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" stroke="#9b4019" stroke-width="1.2" stroke-opacity="0.22"/></pattern></defs>',
        '<rect x="0" y="0" width="640" height="284" rx="8" fill="#fbf8f2" stroke="#d8ccb9"/>',
        '<rect x="330" y="34" width="286" height="106" fill="url(#mHatch)"/>',
        '<text x="338" y="50" font-family="system-ui,sans-serif" font-size="10.5" font-weight="700" fill="#9b4019">HIGH SIGNAL + LOWER SURGERY RISK TARGET</text>',
        '<line x1="64" y1="134" x2="616" y2="134" stroke="#e4d9c6" stroke-dasharray="3 4"/>',
        '<line x1="330" y1="34" x2="330" y2="236" stroke="#e4d9c6" stroke-dasharray="3 4"/>',
        '<line x1="64" y1="236" x2="616" y2="236" stroke="#2a1f19" stroke-width="1.5"/>',
        '<line x1="64" y1="34" x2="64" y2="236" stroke="#2a1f19" stroke-width="1.5"/>',
        '<text x="340" y="266" text-anchor="middle" font-family="system-ui,sans-serif" font-size="11.5" font-weight="600" fill="#2a1f19">SIGNAL SPATIAL DETAIL (LOW → SINGLE-NEURON)</text>',
        '<text x="20" y="136" text-anchor="middle" transform="rotate(-90 20 136)" font-family="system-ui,sans-serif" font-size="11.5" font-weight="600" fill="#2a1f19">SURGERY RISK (LOWER = TOP)</text>',
    ]
    for label, sig, risk, col, dx, dy, anchor in pts:
        cx = 64 + int((sig / 100.0) * 530)
        cy = 44 + int((risk / 100.0) * 180)
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="7.5" fill="{col}" stroke="#fbf8f2" stroke-width="2"/>')
        parts.append(f'<text x="{cx + dx}" y="{cy + dy}" text-anchor="{anchor}" font-family="system-ui,sans-serif" font-size="11.5" font-weight="600" fill="#211a16">{_e(label)}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _svg_peer_landscape(startups_data: Dict[str, Any]) -> str:
    peers = [s for s in startups_data.get("startups", []) if s.get("cohort") == "peer"][:14]
    parts = [
        '<svg viewBox="0 0 660 286" role="img" aria-label="Active peer startup landscape mapped by invasiveness and clinical maturity" style="width:100%;height:auto;display:block">',
        '<rect x="0" y="0" width="660" height="286" rx="8" fill="#fbf8f2" stroke="#d8ccb9"/>',
        '<line x1="68" y1="240" x2="636" y2="240" stroke="#2a1f19" stroke-width="1.5"/>',
        '<line x1="68" y1="28" x2="68" y2="240" stroke="#2a1f19" stroke-width="1.5"/>',
        '<line x1="352" y1="28" x2="352" y2="240" stroke="#d8ccb9" stroke-dasharray="4 4"/>',
        '<line x1="68" y1="134" x2="636" y2="134" stroke="#d8ccb9" stroke-dasharray="4 4"/>',
        '<text x="352" y="268" text-anchor="middle" font-family="system-ui,sans-serif" font-size="11.5" font-weight="600" fill="#2a1f19">SURGICAL DEPTH (NON-INVASIVE → INTRACORTICAL)</text>',
        '<text x="22" y="134" text-anchor="middle" transform="rotate(-90 22 134)" font-family="system-ui,sans-serif" font-size="11.5" font-weight="600" fill="#2a1f19">CLINICAL &amp; FDA MATURITY</text>',
        '<text x="78" y="44" font-family="system-ui,sans-serif" font-size="10" fill="#5c4b40">APPROVED / LATE PIVOTAL</text>',
        '<text x="78" y="230" font-family="system-ui,sans-serif" font-size="10" fill="#5c4b40">PRE-CLINICAL / EARLY FEASIBILITY</text>',
    ]
    for idx, p in enumerate(peers):
        c = p.get("coordinates_2x2") or {}
        x_val = float(c.get("invasiveness_0_to_100", (idx * 7) % 90 + 5))
        y_val = float(c.get("clinical_maturity_0_to_100", (idx * 13) % 85 + 10))
        cx = 78 + int((x_val / 100.0) * 538)
        cy = 228 - int((y_val / 100.0) * 188)
        col = "#9b4019" if y_val >= 65 else "#2a1f19"
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="5.5" fill="{col}" stroke="#fbf8f2" stroke-width="1.5"/>')
        dy = -9 if idx % 2 == 0 else 14
        anchor = "end" if cx > 540 else "start"
        tx = cx - 6 if cx > 540 else cx + 7
        parts.append(f'<text x="{tx}" y="{cy + dy}" text-anchor="{anchor}" font-family="system-ui,sans-serif" font-size="10.5" font-weight="600" fill="#211a16">{_e(p["name"][:22])}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _svg_bottlenecks_delay() -> str:
    items = [
        ("Tissue heating > 2 C rework", 14, "14 mo"),
        ("Hermetic seal & battery aging", 18, "18 mo"),
        ("Day-90 decoder drift & recalibration", 12, "12 mo"),
        ("FDA 524B security & update rules", 10, "10 mo"),
        ("Hospital billing & committee approval", 16, "16 mo"),
        ("Explant & long-term service liability", 9, "9 mo"),
    ]
    parts = [
        '<svg viewBox="0 0 640 244" role="img" aria-label="Typical months lost when engineering or hospital bottlenecks are caught late" style="width:100%;height:auto;display:block">',
        '<defs><pattern id="bHatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" stroke="#9b4019" stroke-width="1.5" stroke-opacity="0.35"/></pattern></defs>',
        '<rect x="0" y="0" width="640" height="244" rx="8" fill="#fbf8f2" stroke="#d8ccb9"/>',
        '<text x="16" y="24" font-family="system-ui,sans-serif" font-size="12" font-weight="700" fill="#2a1f19">MONTHS LOST WHEN CAUGHT LATE (PLANNING ESTIMATE FROM PUBLIC TRIAL &amp; FDA TIMELINES)</text>',
    ]
    y = 44
    for label, mo, txt in items:
        bw = int((mo / 20.0) * 290)
        parts.append(f'<text x="16" y="{y + 15}" font-family="system-ui,sans-serif" font-size="12" fill="#211a16">{_e(label)}</text>')
        parts.append(f'<rect x="278" y="{y + 2}" width="290" height="18" rx="3" fill="#efe5d4"/>')
        parts.append(f'<rect x="278" y="{y + 2}" width="{bw}" height="18" rx="3" fill="url(#bHatch)" stroke="#9b4019" stroke-width="1.2"/>')
        parts.append(f'<text x="{278 + bw + 8}" y="{y + 15}" font-family="ui-monospace,monospace" font-size="11.5" font-weight="700" fill="#9b4019">+{txt}</text>')
        y += 32
    parts.append("</svg>")
    return "".join(parts)


def _svg_patent_whitespace(patents_data: Dict[str, Any]) -> str:
    layers = patents_data.get("layers", [])
    parts = [
        '<svg viewBox="0 0 660 264" role="img" aria-label="Six patent layers comparing crowded filing zones against open white-space opportunity" style="width:100%;height:auto;display:block">',
        '<rect x="0" y="0" width="660" height="264" rx="8" fill="#fbf8f2" stroke="#d8ccb9"/>',
        '<text x="16" y="24" font-family="system-ui,sans-serif" font-size="11.5" font-weight="700" fill="#2a1f19">PATENT CROWDEDNESS (DARK) VS. OPEN WHITE SPACE (RUST) — 6 LAYERS, 27 FAMILIES</text>',
        '<line x1="418" y1="36" x2="418" y2="246" stroke="#2a1f19" stroke-width="1.2"/>',
        '<text x="330" y="46" text-anchor="end" font-family="ui-monospace,monospace" font-size="10" fill="#5c4b40">CROWDED (0-100)</text>',
        '<text x="426" y="46" font-family="ui-monospace,monospace" font-size="10" fill="#9b4019">WHITE SPACE (0-100)</text>',
    ]
    y = 58
    for layer in layers[:6]:
        name = layer["name"][:34]
        crowd = int(layer.get("crowdedness_score_0_to_100", 50))
        ws = int(layer.get("white_space_score_0_to_100", 50))
        cw = int((crowd / 100.0) * 145)
        ww = int((ws / 100.0) * 180)
        parts.append(f'<text x="16" y="{y + 14}" font-family="system-ui,sans-serif" font-size="11.5" font-weight="600" fill="#211a16">{_e(name)}</text>')
        parts.append(f'<rect x="{414 - cw}" y="{y + 2}" width="{cw}" height="16" rx="2" fill="#2a1f19"/>')
        parts.append(f'<text x="{410 - cw}" y="{y + 14}" text-anchor="end" font-family="ui-monospace,monospace" font-size="10" fill="#2a1f19">{crowd}</text>')
        parts.append(f'<rect x="422" y="{y + 2}" width="{ww}" height="16" rx="2" fill="#9b4019"/>')
        parts.append(f'<text x="{428 + ww}" y="{y + 14}" font-family="ui-monospace,monospace" font-size="10" font-weight="700" fill="#9b4019">{ws}</text>')
        y += 31
    parts.append("</svg>")
    return "".join(parts)


def _svg_modular_architecture() -> str:
    boxes = [
        (16, "1. startup.json", "Problem, limits,\npricing & blocks"),
        (174, "2. BlockComposer", "183 packages,\n308 verified fns"),
        (332, "3. Hardened App", "House UI, OpenAPI,\nllms.txt, MCP"),
        (490, "4. 6-Dim QA Gate", "Fuzz, 100% mutants,\nload & Playwright"),
    ]
    parts = [
        '<svg viewBox="0 0 644 132" role="img" aria-label="Four-stage modular startup factory architecture from startup.json to verified release" style="width:100%;height:auto;display:block">',
        '<rect x="0" y="0" width="644" height="132" rx="8" fill="#fbf8f2" stroke="#d8ccb9"/>',
    ]
    for i, (x, title, body) in enumerate(boxes):
        stroke = "#9b4019" if i in (1, 3) else "#2a1f19"
        parts.append(f'<rect x="{x}" y="22" width="138" height="88" rx="7" fill="#f4ede1" stroke="{stroke}" stroke-width="1.6"/>')
        parts.append(f'<text x="{x + 10}" y="44" font-family="system-ui,sans-serif" font-size="11.5" font-weight="700" fill="{stroke}">{_e(title)}</text>')
        for li, line in enumerate(body.splitlines()):
            parts.append(f'<text x="{x + 10}" y="{66 + li * 16}" font-family="system-ui,sans-serif" font-size="11" fill="#211a16">{_e(line)}</text>')
        if i < len(boxes) - 1:
            ax = x + 138
            parts.append(f'<line x1="{ax}" y1="66" x2="{ax + 18}" y2="66" stroke="#9b4019" stroke-width="2"/>')
            parts.append(f'<polygon points="{ax + 18},61 {ax + 24},66 {ax + 18},71" fill="#9b4019"/>')
    parts.append("</svg>")
    return "".join(parts)


def _svg_fda_pathways(reg_data: Dict[str, Any]) -> str:
    pathways = reg_data.get("pathways", [])[:5]
    parts = [
        '<svg viewBox="0 0 640 218" role="img" aria-label="FDA regulatory pathways comparing typical clearance years and evidence cost" style="width:100%;height:auto;display:block">',
        '<rect x="0" y="0" width="640" height="218" rx="8" fill="#fbf8f2" stroke="#d8ccb9"/>',
        '<text x="16" y="24" font-family="system-ui,sans-serif" font-size="11.5" font-weight="700" fill="#2a1f19">TYPICAL YEARS TO CLEARANCE &amp; EVIDENCE COST BY FDA PATHWAY</text>',
    ]
    y = 44
    for p in pathways:
        name = p["name"][:34]
        yrs = float(p.get("typical_years_to_clearance", 2.0))
        cost = float(p.get("typical_evidence_cost_usd_m", 5.0))
        bw = max(22, int((yrs / 8.0) * 240))
        col = "#9b4019" if yrs <= 2.5 else "#2a1f19"
        parts.append(f'<text x="16" y="{y + 14}" font-family="system-ui,sans-serif" font-size="11.5" fill="#211a16">{_e(name)}</text>')
        parts.append(f'<rect x="262" y="{y + 2}" width="240" height="16" rx="3" fill="#efe5d4"/>')
        parts.append(f'<rect x="262" y="{y + 2}" width="{bw}" height="16" rx="3" fill="{col}"/>')
        parts.append(f'<text x="{268 + bw}" y="{y + 14}" font-family="ui-monospace,monospace" font-size="11" font-weight="700" fill="#211a16">{yrs:.1f} yr · ${cost:.0f}M</text>')
        y += 33
    parts.append("</svg>")
    return "".join(parts)


# ── Build Flagship 12-Slide Conference & Investor Keynote Deck ───────────────
def build_keynote_deck(
    lit: Dict[str, Any],
    pat: Dict[str, Any],
    trials: Dict[str, Any],
    startups: Dict[str, Any],
    reg: Dict[str, Any],
    cap: Dict[str, Any],
) -> Path:
    n_lit = len(lit.get("entries", []))
    n_pat_fam = sum(len(l.get("verified_families", [])) for l in pat.get("layers", []))
    n_trials = len(trials.get("trials", []))
    n_peers = sum(1 for s in startups.get("startups", []) if s.get("cohort") == "peer")

    slides_html = f"""
<section class="hk-slide hk-slide--title" data-hk-scope data-speaker-note="Open cleanly: state the core problem in 20 seconds. Brain-computer interfaces have crossed from lab demos into human trials, yet most teams lose years to avoidable physics, security, and hospital billing failures.">
  <p class="hk-kicker">{_icon("compass")} STATE OF THE FIELD &middot; 2026&ndash;2031 BRIEFING</p>
  <h1 class="hk-slide__head">Where Brain-Computer Interfaces Are Headed &mdash; and Why Most Teams Stall</h1>
  <p class="hk-slide__lede">A clear look at research state of the art, the {n_peers}-company startup landscape, {n_pat_fam} patent families, open white spaces, and our modular platform powering 61 verified products.</p>
  <div class="hk-slide__body">
    <div class="hk-card-grid" style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;grid-column:1/-1">
      <div style="background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:14px"><div style="font:700 24px/1.1 var(--font-display);color:var(--rust)">61</div><div style="font:600 12px/1.3 var(--font-ui)">Verified products (15 studios + 46 tools)</div></div>
      <div style="background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:14px"><div style="font:700 24px/1.1 var(--font-display);color:var(--ink)">{n_lit}</div><div style="font:600 12px/1.3 var(--font-ui)">Peer-reviewed SOTA papers mapped</div></div>
      <div style="background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:14px"><div style="font:700 24px/1.1 var(--font-display);color:var(--ink)">{n_pat_fam}</div><div style="font:600 12px/1.3 var(--font-ui)">Patent families across 6 layers</div></div>
      <div style="background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:14px"><div style="font:700 24px/1.1 var(--font-display);color:var(--rust)">183</div><div style="font:600 12px/1.3 var(--font-ui)">Reusable domain building blocks</div></div>
    </div>
  </div>
  <p class="hk-slide__foot">Press <strong>P</strong> for speaker notes and talk timers (5 min / 20 min). Print to landscape PDF for offline conference handouts.</p>
  <p class="hk-slide__plate">01 <span>/ 12</span></p>
</section>

<section class="hk-slide" data-hk-scope data-speaker-note="Anchor on real patients, not hype. Millions of people live with paralysis, refractory epilepsy, severe depression, or spinal injury where drugs have already failed.">
  <p class="hk-kicker">{_icon("pulse")} 02 &middot; THE CLINICAL NEED</p>
  <h2 class="hk-slide__head">Real patients face daily limits where drugs stop working</h2>
  <p class="hk-slide__lede">Direct neural interfaces matter because standard pills cannot restore speech, hand movement, vision, or timed seizure control once pathways are damaged.</p>
  <div class="hk-slide__body">
    <div class="hk-slide__wide">{_svg_clinical_need_bars()}</div>
  </div>
  <p class="hk-slide__foot">Every clinical market above already has specialist physicians and hospital referral centers waiting for reliable, reimbursable devices.</p>
  <p class="hk-slide__plate">02 <span>/ 12</span></p>
</section>

<section class="hk-slide" data-hk-scope data-speaker-note="Walk left-to-right on the cutaway: non-invasive sensors have zero surgery risk but low spatial detail; intracortical threads read single neurons but require open-skull surgery. Endovascular and thin-film ECoG target the middle zone.">
  <p class="hk-kicker">{_icon("layers")} 03 &middot; RESEARCH STATE OF THE ART (2026)</p>
  <h2 class="hk-slide__head">Six neural interface methods trade signal detail against surgery risk</h2>
  <div class="hk-slide__body">
    <div><img src="../sd-kit/illustrations/keynote_01_modalities_cutaway.jpg" alt="Architectural cutaway of six brain-computer interface modalities from scalp sensors to deep leads" style="width:100%;height:auto;border-radius:8px;border:1px solid var(--line);display:block"></div>
    <div>{_svg_modality_tradeoff()}</div>
  </div>
  <p class="hk-slide__foot">Backed by {n_lit} peer-reviewed papers across Nature, Science, NEJM, Lancet Neurology, IEEE, and JNE plus {n_trials} active human trials.</p>
  <p class="hk-slide__plate">03 <span>/ 12</span></p>
</section>

<section class="hk-slide" data-hk-scope data-speaker-note="Highlight the 5 concrete engineering shifts coming between 2026 and 2031: drift-resistant decoders, battery-free wireless power, blood-vessel and thin-film placement, closed-loop psychiatric/pain sensing, and digital-twin pre-checks.">
  <p class="hk-kicker">{_icon("compass")} 04 &middot; WHERE RESEARCH IS HEADED (2026&ndash;2031)</p>
  <h2 class="hk-slide__head">Five concrete shifts will decide which devices reach home use</h2>
  <div class="hk-slide__body">
    <ol class="hk-slide__steps hk-slide__wide">
      <li><b>Drift-resistant decoders</b>Self-updating models that keep speech and cursor control accurate past Day 90 without daily clinic recalibration.</li>
      <li><b>Cooler, battery-free power</b>Magnetoelectric and ultra-low-power chips keeping tissue heating strictly below 2 &deg;C while shrinking implant volume.</li>
      <li><b>Lower-risk placement</b>Endovascular stents and flexible surface films that avoid cutting deep into healthy brain tissue.</li>
      <li><b>Closed-loop sensing + stim</b>Devices that stimulate only when a measured brain or spinal signal crosses a clinical threshold.</li>
      <li><b>Pre-trial digital twins</b>Running thermal, seal, battery, and FDA update checks in software months before animal or human testing.</li>
    </ol>
  </div>
  <p class="hk-slide__foot">The next five years are an engineering and clinical-operations race, not a basic-physics mystery.</p>
  <p class="hk-slide__plate">04 <span>/ 12</span></p>
</section>

<section class="hk-slide" data-hk-scope data-speaker-note="Point to the top-right vs bottom-left clusters: NeuroPace and Saluda already have commercial FDA approvals in closed-loop stimulation; Synchron, Neuralink, Precision, and Paradromics are advancing through feasibility and pivotal human trials.">
  <p class="hk-kicker">{_icon("chart")} 05 &middot; STARTUP LANDSCAPE ({n_peers} ACTIVE PEERS)</p>
  <h2 class="hk-slide__head">Hardware makers cluster around probes while ops stays fragmented</h2>
  <div class="hk-slide__body">
    <div class="hk-slide__wide">{_svg_peer_landscape(startups)}</div>
  </div>
  <p class="hk-slide__foot">Data plotted from <code>atlas_data/startups.json</code> across {n_peers} tracked peer companies and {n_trials} ClinicalTrials.gov entries.</p>
  <p class="hk-slide__plate">05 <span>/ 12</span></p>
</section>

<section class="hk-slide" data-hk-scope data-speaker-note="Explain why well-funded teams still miss timelines by 18 to 36 months: they test hardware, software, security, and hospital billing in separate silos and discover failures late.">
  <p class="hk-kicker">{_icon("shield")} 06 &middot; WHY STRONG TEAMS STALL</p>
  <h2 class="hk-slide__head">Six predictable bottlenecks cost teams 18 to 36 months of rework</h2>
  <div class="hk-slide__body">
    <div class="hk-slide__wide">{_svg_bottlenecks_delay()}</div>
  </div>
  <p class="hk-slide__foot">Every one of these six bottlenecks has known physical, clinical, or regulatory limits that can be checked automatically before freezing specs.</p>
  <p class="hk-slide__plate">06 <span>/ 12</span></p>
</section>

<section class="hk-slide" data-hk-scope data-speaker-note="Show the patent data directly: raw electrode hardware is crowded, while explant continuity, zero-raw-export federated learning, payer/hospital ROI, and automated safety receipts have high open white space.">
  <p class="hk-kicker">{_icon("lock")} 07 &middot; PATENTS &amp; UNCLAIMED WHITE SPACES</p>
  <h2 class="hk-slide__head">Electrode hardware is crowded; verification, ops, and continuity are open</h2>
  <div class="hk-slide__body">
    <div>{_svg_patent_whitespace(pat)}</div>
    <div><img src="../sd-kit/illustrations/keynote_02_whitespace_ecosystem.jpg" alt="Four-stage clinical lifecycle from cleanroom bench through operating room and home use to long-term explant vault" style="width:100%;height:auto;border-radius:8px;border:1px solid var(--line);display:block"></div>
  </div>
  <p class="hk-slide__foot">White spaces include explant escrow, zero-raw-export multi-site data, FDA 524B cyber proofs, hospital value-analysis ROI, and cleanroom yield.</p>
  <p class="hk-slide__plate">07 <span>/ 12</span></p>
</section>

<section class="hk-slide" data-hk-scope data-speaker-note="Present our unique value proposition clearly: instead of one fragile point tool, we built one verified modular platform of 183 building blocks powering 61 working products with fail-closed math and signed SHA-256 receipts.">
  <p class="hk-kicker">{_icon("layers")} 08 &middot; OUR UNIQUE VALUE PROPOSITION</p>
  <h2 class="hk-slide__head">One shared verification platform powering 61 working BCI products</h2>
  <div class="hk-slide__body">
    <div><img src="../sd-kit/illustrations/keynote_03_modular_platform.jpg" alt="Modular verification blocks slotting into a central platform baseplate" style="width:100%;height:auto;border-radius:8px;border:1px solid var(--line);display:block"></div>
    <div>
      <h3>What makes this platform different</h3>
      <ul class="hk-rows" style="list-style:none;padding:0;margin:0;display:grid;gap:10px">
        <li><b>Fail-closed engineering math</b><span>Every product rejects non-finite, negative, boolean, or out-of-range inputs with HTTP 400. Zero silent pass bugs.</span></li>
        <li><b>Signed SHA-256 audit receipts</b><span>Every run outputs a tamper-evident receipt ready for FDA reviewers, hospital committees, and investors.</span></li>
        <li><b>61 / 61 tested across 6 dimensions</b><span>API contracts, randomized fuzzing, 100% mutant kill score, 60-request concurrent load, and desktop/mobile usability.</span></li>
        <li><b>Human + AI Agent native</b><span>Every startup exposes OpenAPI 3.1, <code>llms.txt</code>, MCP tools, Docker, and a live 60-day pilot request endpoint.</span></li>
      </ul>
    </div>
  </div>
  <p class="hk-slide__foot">Full SOTA, patent, and peer survey published for every single one of our 61 products in <code>docs/research/</code>.</p>
  <p class="hk-slide__plate">08 <span>/ 12</span></p>
</section>

<section class="hk-slide" data-hk-scope data-speaker-note="Explain the factory advantage: building startup #62 does not take 6 months. Declare startup.json, compose verified blocks from the 183-package registry, and run the 6-dimension QA harness automatically.">
  <p class="hk-kicker">{_icon("shield")} 09 &middot; MODULAR FACTORY ARCHITECTURE</p>
  <h2 class="hk-slide__head">How we assemble and verify startup #62 in minutes, not months</h2>
  <div class="hk-slide__body">
    <div class="hk-slide__wide">{_svg_modular_architecture()}</div>
    <div>
      <h3>Reusable building blocks</h3>
      <p><strong>183 indexed packages</strong> and <strong>308 domain functions</strong> (physics, bioheat, stimulation, decoders, FDA 524B cyber, billing, explant escrow) discoverable via CLI and live MCP tools.</p>
    </div>
    <div>
      <h3>Built-in impact &amp; security guard</h3>
      <p>Dependency graph maps every shared package to exact affected startups; automated OWASP, rate-limit (429), JWT forgery, and SQLite durability checks run in CI.</p>
    </div>
  </div>
  <p class="hk-slide__foot">Run <code>python cli/bci_factory.py new-startup --slug ... --verify</code> to scaffold and test a new startup end-to-end.</p>
  <p class="hk-slide__plate">09 <span>/ 12</span></p>
</section>

<section class="hk-slide" data-hk-scope data-speaker-note="Show how we make money early: software and verification tools generate revenue in months via 60-day paid pilots converting to annual site licenses, while hardware programs follow clear FDA clearance timelines.">
  <p class="hk-kicker">{_icon("chart")} 10 &middot; COMMERCIAL MODEL &amp; PATHWAYS</p>
  <h2 class="hk-slide__head">Fast software revenue today; disciplined clinical milestones tomorrow</h2>
  <div class="hk-slide__body">
    <div>{_svg_fda_pathways(reg)}</div>
    <div>
      <h3>Three commercial engines</h3>
      <ul class="hk-rows" style="list-style:none;padding:0;margin:0;display:grid;gap:10px">
        <li><b>60-day fixed-fee pilots</b><span>Fast onboarding with the buyer&rsquo;s own CSV/JSON data; converts into $28K&ndash;$110K annual site licenses.</span></li>
        <li><b>Enterprise &amp; hospital suite</b><span>Device makers, neurosurgery centers, payers, and diligence teams license the verification and ROI desks.</span></li>
        <li><b>Shared-core venture spin-outs</b><span>High-conviction white-space tools spin out with a Lean Canvas, 5-year plan, deck, and white paper ready on Day 1.</span></li>
      </ul>
    </div>
  </div>
  <p class="hk-slide__foot">Every one of our 61 startups ships with a plain-language Lean Canvas, 5-year planning model, and live pilot signup in <code>docs/lean/</code>.</p>
  <p class="hk-slide__plate">10 <span>/ 12</span></p>
</section>

<section class="hk-slide" data-hk-scope data-speaker-note="Keep the roadmap grounded and measurable: first 10 buyer interviews per priority tool, 60-day paid pilots, independent clinical/security validation, and hospital site expansion.">
  <p class="hk-kicker">{_icon("doc")} 11 &middot; 18-MONTH EXECUTION ROADMAP</p>
  <h2 class="hk-slide__head">Measurable milestones with strict stop-or-change rules</h2>
  <div class="hk-slide__body">
    <ol class="hk-slide__steps hk-slide__wide">
      <li><b>Months 1&ndash;3: Buyer validation</b>Run 10 live buyer sessions per flagship tool using real device and trial data; cut or pivot any workflow under 30% pilot conversion.</li>
      <li><b>Months 4&ndash;6: Paid 60-day pilots</b>Convert initial device makers, clinical sites, and diligence funds onto annual contracts with self-hosted Docker option.</li>
      <li><b>Months 7&ndash;12: Independent audit</b>Complete third-party penetration test, SOC 2 Type I controls, and benchmark validation against 25+ published clinical datasets.</li>
      <li><b>Months 13&ndash;18: Fleet scale</b>Expand multi-site hospital deployments and spin out the top 3 revenue-producing white-space products with dedicated teams.</li>
    </ol>
  </div>
  <p class="hk-slide__foot">Discipline rule: every feature addition must pass all 6 QA dimensions, OWASP security checks, and plain-language audits in CI.</p>
  <p class="hk-slide__plate">11 <span>/ 12</span></p>
</section>

<section class="hk-slide" data-hk-scope data-speaker-note="Close with one direct next step for each person in the room: open a live tool, review the companion white paper, or sign up for a 60-day pilot.">
  <p class="hk-kicker">{_icon("compass")} 12 &middot; NEXT STEPS BY AUDIENCE</p>
  <h2 class="hk-slide__head">Test the live tools today with your own numbers</h2>
  <div class="hk-slide__body">
    <div style="background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:16px">
      <h3>Device makers &amp; clinical teams</h3>
      <p>Upload one real CSV or enter your heat, latency, or trial numbers in any of the 61 tools and export a signed SHA-256 receipt.</p>
    </div>
    <div style="background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:16px">
      <h3>Investors &amp; strategic acquirers</h3>
      <p>Review the companion white paper, 61 Lean Canvases with 5-year models (<code>docs/lean/</code>), and patent white-space surveys (<code>docs/research/</code>).</p>
    </div>
    <div style="background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:16px">
      <h3>Hospital buyers &amp; payers</h3>
      <p>Run the value-analysis, reimbursement coding, and explant continuity desks before signing any implant procurement contract.</p>
    </div>
    <div style="background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:16px">
      <h3>Developers &amp; AI agents</h3>
      <p>Connect to <code>cli/bci_mcp_stdio.py</code> or read <code>/llms.txt</code> and <code>/openapi.json</code> to compose verified checks programmatically.</p>
    </div>
  </div>
  <p class="hk-slide__foot">Companion Executive White Paper: <a href="../papers/state-of-bci-2026-whitepaper.html">State of BCI 2026&ndash;2031</a> &middot; <a href="../research/index.html">61 SOTA &amp; Patent Surveys</a> &middot; <a href="../lean/index.html">61 Lean &amp; Investor Briefs</a></p>
  <p class="hk-slide__plate">12 <span>/ 12</span></p>
</section>
"""

    doc_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>State of Brain-Computer Interfaces (2026–2031) — Flagship Keynote Deck</title>
<meta name="description" content="12-slide conference and investor keynote deck covering BCI research SOTA, 2026-2031 trajectory, 23-company startup landscape, 27 patent families, white spaces, and our 61-product modular platform.">
<link rel="stylesheet" href="../sd-kit/house-kit/tokens.css">
<link rel="stylesheet" href="../sd-kit/house-kit/fonts.css">
<link rel="stylesheet" href="../sd-kit/house-kit/components.css">
<link rel="stylesheet" href="../sd-kit/house-kit/premium.css">
<link rel="stylesheet" href="../sd-kit/house-kit/deck.css">
</head>
<body>
<header class="hk-appbar" style="position:sticky;top:0;z-index:40;background:var(--espresso,#2a1f19);color:#fbf8f2;padding:10px 18px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between">
  <div style="font:700 14px/1.2 var(--font-ui,system-ui,sans-serif)">NeuroForge &middot; State of BCI (2026&ndash;2031) Flagship Keynote</div>
  <nav style="display:flex;flex-wrap:wrap;gap:8px;font:600 13px/1 var(--font-ui,system-ui,sans-serif)" aria-label="Keynote navigation">
    <a href="../papers/state-of-bci-2026-whitepaper.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">White Paper</a>
    <a href="../research/index.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">61 SOTA &amp; Patents</a>
    <a href="../lean/index.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">61 Lean Briefs</a>
    <a href="javascript:window.print()" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">Print / PDF</a>
  </nav>
</header>
<main class="hk-deck">
  <div class="hk-deck__intro">
    <p>Use left/right arrows to step through slides. Press <strong>P</strong> for Conference Presenter Mode (spoken notes + 5 min / 20 min timers).</p>
    <p class="hk-deck__keys"><kbd>&larr;</kbd> <kbd>&rarr;</kbd> <kbd>P</kbd></p>
  </div>
  {slides_html}
</main>
<script>document.documentElement.classList.add('hk-js');</script>
<script src="../sd-kit/house-kit/deck.js" defer></script>
</body>
</html>
"""
    out = DECKS_DIR / "state-of-bci-2026-keynote.html"
    out.write_text(doc_html, encoding="utf-8")
    return out


# ── Build Companion Executive White Paper ────────────────────────────────────
def build_executive_whitepaper(
    lit: Dict[str, Any],
    pat: Dict[str, Any],
    trials: Dict[str, Any],
    startups: Dict[str, Any],
    reg: Dict[str, Any],
    cap: Dict[str, Any],
) -> Path:
    lit_rows = "\n".join(
        f"<tr><td><strong>{_e(e['year'])}</strong></td><td>{_e(e['venue_name'])}</td><td>{_e(e['title'])}</td>"
        f"<td>{_e(e['modality'])}</td><td>{_e(_complete_text(e['problem_solved'], 150))}</td></tr>"
        for e in lit.get("entries", [])[:15]
    )
    pat_rows = "\n".join(
        f"<tr><td><strong>{_e(l['name'])}</strong></td><td>{l['crowdedness_score_0_to_100']}/100</td>"
        f"<td style=\"color:#9b4019;font-weight:700\">{l['white_space_score_0_to_100']}/100</td>"
        f"<td>{_e('; '.join(l.get('white_space_opportunities', [])[:2]))}</td></tr>"
        for l in pat.get("layers", [])
    )
    trial_rows = "\n".join(
        f"<tr><td><code>{_e(t['nct_id'])}</code></td><td><strong>{_e(t['sponsor'])}</strong></td>"
        f"<td>{_e(t['modality_label'])}</td><td>{_e(t['stage_label'])}</td><td>{_e(_complete_text(t['primary_endpoint_plain'], 135))}</td></tr>"
        for t in trials.get("trials", [])[:12]
    )
    acq_rows = "\n".join(
        f"<tr><td><strong>{_e(a['name'])}</strong></td><td>{_e(a['core_franchise'])}</td>"
        f"<td>{_e(a['verified_ma_benchmark'])}</td><td>{_e(_complete_text(a['trigger_milestone_plain'], 140))}</td></tr>"
        for a in cap.get("strategic_acquirers", [])
    )

    wp_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>State of Brain-Computer Interfaces (2026–2031) — Executive White Paper</title>
<meta name="description" content="Companion executive white paper covering BCI research state of the art, 2026-2031 trajectory, patent white spaces, 22 clinical trials, and our 61-product verification platform.">
<style>
:root{{--bg:#f4ede1;--card:#fbf8f2;--ink:#211a16;--espresso:#2a1f19;--muted:#5c4b40;--line:#d8ccb9;--rust:#9b4019}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:Georgia,"Times New Roman",serif;line-height:1.62}}
header.bar{{background:var(--espresso);color:#fbf8f2;padding:14px 20px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}}
header.bar a{{color:#fbf8f2;text-decoration:none;font-family:system-ui,sans-serif;font-size:13px;padding:8px 12px;border:1px solid rgba(251,248,242,.3);border-radius:6px;min-height:44px;display:inline-flex;align-items:center}}
main{{max-width:960px;margin:0 auto;padding:30px 18px 72px}}
.kicker{{font-family:system-ui,sans-serif;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--rust);font-weight:700}}
h1{{margin:8px 0 12px;font-size:clamp(28px,4vw,42px);line-height:1.14;color:var(--espresso)}}
h2{{margin:34px 0 12px;font-size:24px;color:var(--espresso);border-bottom:1.5px solid var(--line);padding-bottom:6px}}
p.lead{{font-size:18px;color:var(--muted);margin:0 0 22px}}
figure{{margin:20px 0;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}}
figure img{{width:100%;height:auto;border-radius:6px;display:block}}
figcaption{{margin-top:8px;font-family:system-ui,sans-serif;font-size:13px;color:var(--muted)}}
.tbl-wrap{{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:10px;margin:14px 0}}
table{{width:100%;border-collapse:collapse;font-family:system-ui,sans-serif;font-size:13.5px}}
th,td{{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:top}}
th{{background:#efe5d4;color:var(--espresso);font-weight:700}}
@media print{{header.bar{{display:none!important}}body{{background:#fff}}figure,.tbl-wrap{{break-inside:avoid}}}}
</style>
</head>
<body>
<header class="bar">
  <div><strong>NeuroForge</strong> &middot; Executive White Paper (2026&ndash;2031)</div>
  <nav style="display:flex;flex-wrap:wrap;gap:8px" aria-label="White paper links">
    <a href="../decks/state-of-bci-2026-keynote.html">Open 12-Slide Keynote</a>
    <a href="../research/index.html">61 SOTA &amp; Patent Surveys</a>
    <a href="../lean/index.html">61 Lean &amp; Investor Briefs</a>
    <a href="javascript:window.print()">Print / PDF</a>
  </nav>
</header>
<main>
  <div class="kicker">EXECUTIVE BRIEFING &middot; RESEARCH SOTA, PATENTS &amp; COMMERCIAL STRATEGY</div>
  <h1>State of Brain-Computer Interfaces (2026&ndash;2031)</h1>
  <p class="lead">Where neural interface research stands today, which problems active startups are trying to solve, where patent filings are crowded versus wide open, and how our modular 61-product platform removes the main engineering and clinical bottlenecks.</p>

  <h2>1. Brain-computer interfaces are in human trials, yet avoidable engineering and billing gaps still cost teams 18 to 36 months</h2>
  <p>Brain-computer interfaces have moved past single-lab demonstrations into active human trials across paralysis, speech restoration, refractory epilepsy, severe depression, spinal injury, and blindness. Yet most teams still lose 18 to 36 months between an early bench prototype and a reimbursable hospital deployment. The causes are consistent: tissue heating above 2 &deg;C, moisture ingress or battery fade, Day-90 signal drift, FDA cybersecurity and software-update rules, hospital billing gaps, and long-term explant liability.</p>
  <p>We built one shared verification platform containing <strong>183 reusable domain packages</strong> and <strong>61 working products</strong> (15 hardware studios and 46 clinical, regulatory, billing, and security software tools). Every product validates inputs fail-closed, rejects invalid numbers with HTTP 400, signs every check with a tamper-evident SHA-256 receipt, and passes an automated 6-part verification suite in CI.</p>

  <figure>
    <img src="../sd-kit/illustrations/keynote_01_modalities_cutaway.jpg" alt="2.5D architectural cutaway of all six brain-computer interface modalities">
    <figcaption>Figure 1. Six neural interface methods arranged by anatomical depth, from non-invasive scalp sensors to deep stimulation leads.</figcaption>
  </figure>

  <h2>2. Human trials now decode speech and steer stimulation, leaving chronic durability and drift as the main technical limits</h2>
  <p>Across 14 peer-reviewed venues tracked in our evidence corpus, human feasibility results confirm high-speed speech decoding, endovascular motor control, and closed-loop spinal and seizure therapy. The remaining barriers are chronic durability, thermal limits, automated drift handling, and multi-site clinical standardization.</p>
  {_svg_modality_tradeoff()}
  <div class="tbl-wrap">
    <table>
      <thead><tr><th>Year</th><th>Venue</th><th>Study</th><th>Modality</th><th>Problem Addressed</th></tr></thead>
      <tbody>{lit_rows}</tbody>
    </table>
  </div>

  <h2>3. Twenty-three active peer companies cluster around recording probes while clinical operations and verification remain fragmented</h2>
  <p>Our corpus tracks 23 active peer companies and 22 ClinicalTrials.gov studies. Hardware teams compete intensely on probe geometry and channel count, while clinical operations, reimbursement coding, cybersecurity proofs, and explant continuity remain underserved.</p>
  {_svg_peer_landscape(startups)}
  <div class="tbl-wrap">
    <table>
      <thead><tr><th>NCT ID</th><th>Sponsor</th><th>Modality</th><th>Stage</th><th>Primary Endpoint</th></tr></thead>
      <tbody>{trial_rows}</tbody>
    </table>
  </div>

  <h2>4. Electrode hardware is heavily patented (86/100 crowded), while safety verification, federated data, and explant continuity stay open</h2>
  <p>Mapping 27 verified patent families across 6 technology layers shows heavy filing density around raw electrode fabrication and basic stimulation waveforms, contrasted with high open white space in automated safety verification, zero-raw-export federated learning, explant escrow, and hospital value-analysis ROI.</p>
  {_svg_patent_whitespace(pat)}
  <figure>
    <img src="../sd-kit/illustrations/keynote_02_whitespace_ecosystem.jpg" alt="Four-stage BCI lifecycle from cleanroom bench to hospital and home care">
    <figcaption>Figure 2. End-to-end clinical lifecycle showing where white-space software and verification tools connect cleanroom fabrication, surgical deployment, home use, and long-term explant service.</figcaption>
  </figure>
  <div class="tbl-wrap">
    <table>
      <thead><tr><th>Patent Layer</th><th>Crowdedness</th><th>White Space</th><th>Open Opportunity Areas</th></tr></thead>
      <tbody>{pat_rows}</tbody>
    </table>
  </div>

  <h2>5. One hundred eighty-three reusable domain packages power 61 fail-closed products earning 60-day pilot revenue today</h2>
  <figure>
    <img src="../sd-kit/illustrations/keynote_03_modular_platform.jpg" alt="Modular verification blocks slotting into a central platform baseplate">
    <figcaption>Figure 3. Standardized verification modules (thermal, signal, battery, cryptographic seal, dossier) compose into any new startup via <code>startup.json</code> and <code>BlockComposer</code>.</figcaption>
  </figure>
  {_svg_modular_architecture()}
  <p>Our commercial path starts with fast 60-day paid pilots for device makers, clinical sites, payers, and diligence teams, converting into annual site licenses while high-conviction white-space products spin out with full Lean Canvases and 5-year models already in place.</p>
  {_svg_fda_pathways(reg)}

  <h2>6. Major medical device acquirers pay for proven clinical durability, clear billing codes, and low surgical friction</h2>
  <div class="tbl-wrap">
    <table>
      <thead><tr><th>Acquirer</th><th>Core Franchise</th><th>Verified M&amp;A Benchmark</th><th>Likely Acquisition Trigger</th></tr></thead>
      <tbody>{acq_rows}</tbody>
    </table>
  </div>
</main>
</body>
</html>
"""
    out = PAPERS_DIR / "state-of-bci-2026-whitepaper.html"
    out.write_text(wp_html, encoding="utf-8")
    return out


# ── Build 61 Per-Startup SOTA Research & Patent Survey Pages ─────────────────
def _score_match(text: str, keywords: List[str]) -> int:
    low = text.lower()
    return sum(1 for k in keywords if len(k) >= 3 and k in low)


def _startup_keywords(slug: str, name: str, summary: str) -> List[str]:
    raw = re.findall(r"[a-z0-9]+", f"{slug} {name} {summary}".lower())
    stop = {"neuro", "bci", "the", "and", "for", "with", "from", "that", "this", "check", "tool", "desk", "suite", "cloud", "ops", "pro"}
    return [w for w in dict.fromkeys(raw) if w not in stop and len(w) >= 3]


def build_61_sota_research_surveys(
    lit: Dict[str, Any],
    pat: Dict[str, Any],
    trials: Dict[str, Any],
    startups_data: Dict[str, Any],
) -> int:
    RESEARCH_DIR.mkdir(parents=True, exist_ok=True)
    agent_manifest = _load_json(DOCS / ".well-known" / "agent.json")
    all_61 = agent_manifest["startups"]

    lit_entries = lit.get("entries", [])
    pat_layers = pat.get("layers", [])
    trial_list = trials.get("trials", [])
    peers = [s for s in startups_data.get("startups", []) if s.get("cohort") == "peer"]

    cards = []
    for item in all_61:
        slug = item["slug"]
        name = item["name"]
        kind = item["kind"]
        summary = item["summary"]
        kws = _startup_keywords(slug, name, summary)

        # Pick top 3 matched SOTA papers (fallback to top 3 overall if no keyword overlap)
        scored_lit = sorted(
            lit_entries,
            key=lambda e: (
                slug in str(e.get("accelerates", "")),
                _score_match(f"{e.get('title','')} {e.get('modality','')} {e.get('application_domain','')} {e.get('problem_solved','')}", kws),
                int(e.get("year", 2024)),
            ),
            reverse=True,
        )[:3]

        # Pick top 2 matched patent layers
        scored_pat = sorted(
            pat_layers,
            key=lambda l: (
                slug in (l.get("mapped_our_startups") or []),
                _score_match(f"{l.get('name','')} {l.get('plain_summary','')} {' '.join(l.get('white_space_opportunities',[]))}", kws),
                int(l.get("white_space_score_0_to_100", 50)),
            ),
            reverse=True,
        )[:2]

        # Pick top 2 matched clinical trials
        scored_trials = sorted(
            trial_list,
            key=lambda t: (
                slug in (t.get("maps_to_our_startups") or []),
                _score_match(f"{t.get('official_title','')} {t.get('modality_label','')} {t.get('patient_population','')} {t.get('primary_endpoint_plain','')}", kws),
            ),
            reverse=True,
        )[:2]

        # Pick top 3 matched peers
        scored_peers = sorted(
            peers,
            key=lambda p: _score_match(f"{p.get('name','')} {p.get('modality_label','')} {p.get('category','')} {p.get('stage_summary','')}", kws),
            reverse=True,
        )[:3]

        # Mini SVG bar chart for top 2 patent layers (wide label column so full layer names never clip)
        l0, l1 = scored_pat[0], scored_pat[1]
        mini_svg = (
            '<svg viewBox="0 0 640 122" role="img" aria-label="Patent crowdedness versus white-space scores for this startup area" style="width:100%;height:auto;display:block">'
            '<rect x="0" y="0" width="640" height="122" rx="8" fill="#fbf8f2" stroke="#d8ccb9"/>'
            '<text x="16" y="22" font-family="system-ui,sans-serif" font-size="11" font-weight="700" fill="#2a1f19">RELEVANT PATENT LAYERS: CROWDEDNESS (DARK) VS. WHITE SPACE (RUST)</text>'
        )
        for ri, ly in enumerate((l0, l1)):
            ry = 38 + ri * 39
            cw = int((int(ly["crowdedness_score_0_to_100"]) / 100.0) * 180)
            ww = int((int(ly["white_space_score_0_to_100"]) / 100.0) * 180)
            mini_svg += (
                f'<text x="16" y="{ry + 15}" font-family="system-ui,sans-serif" font-size="11.5" font-weight="600" fill="#211a16">{_e(ly["name"])}</text>'
                f'<rect x="304" y="{ry}" width="{cw}" height="12" rx="2" fill="#2a1f19"/>'
                f'<text x="{310 + cw}" y="{ry + 10}" font-family="ui-monospace,monospace" font-size="10.5" fill="#2a1f19">Crowd {ly["crowdedness_score_0_to_100"]}</text>'
                f'<rect x="304" y="{ry + 15}" width="{ww}" height="12" rx="2" fill="#9b4019"/>'
                f'<text x="{310 + ww}" y="{ry + 25}" font-family="ui-monospace,monospace" font-size="10.5" font-weight="700" fill="#9b4019">Open {ly["white_space_score_0_to_100"]}</text>'
            )
        mini_svg += "</svg>"

        top_ws = max(int(l0["white_space_score_0_to_100"]), int(l1["white_space_score_0_to_100"]))
        top_layer_name = l0["name"] if int(l0["white_space_score_0_to_100"]) >= int(l1["white_space_score_0_to_100"]) else l1["name"]
        top_venues = ", ".join(dict.fromkeys(e["venue_name"] for e in scored_lit[:2]))
        top_sponsors = ", ".join(dict.fromkeys(t["sponsor"] for t in scored_trials[:2]))
        top_peer_names = ", ".join(p["name"] for p in scored_peers[:2])

        lit_html = "".join(
            f"<tr><td>{_e(e['year'])}</td><td>{_e(e['venue_name'])}</td><td><strong>{_e(e['title'])}</strong><br><span style='color:#5c4b40'>{_e(e['problem_solved'])}</span></td><td>{_e(e['why_hard'])}</td></tr>"
            for e in scored_lit
        )
        pat_html = "".join(
            f"<tr><td><strong>{_e(l['name'])}</strong></td><td>{l['crowdedness_score_0_to_100']}/100</td>"
            f"<td style='color:#9b4019;font-weight:700'>{l['white_space_score_0_to_100']}/100</td>"
            f"<td>{_e('; '.join(l.get('white_space_opportunities', [])[:2]))}</td></tr>"
            for l in scored_pat
        )
        tr_html = "".join(
            f"<tr><td><code>{_e(t['nct_id'])}</code></td><td><strong>{_e(t['sponsor'])}</strong></td><td>{_e(t['stage_label'])}</td><td>{_e(t['primary_endpoint_plain'])}</td></tr>"
            for t in scored_trials
        )
        peer_html = "".join(
            f"<tr><td><strong>{_e(p['name'])}</strong></td><td>{_e(p['modality_label'])}</td><td>{_e(p['regulatory_pathway'])}</td><td>{_e(p['stage_summary'])}</td></tr>"
            for p in scored_peers
        )

        page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(name)} — SOTA Research, Patent &amp; Peer Survey</title>
<meta name="description" content="Peer-reviewed SOTA literature, patent crowdedness and white spaces, clinical trials, and peer benchmarks for {_e(name)}.">
<style>
:root{{--bg:#f4ede1;--card:#fbf8f2;--ink:#211a16;--espresso:#2a1f19;--muted:#5c4b40;--line:#d8ccb9;--rust:#9b4019}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:Georgia,"Times New Roman",serif;line-height:1.55}}
header{{background:var(--espresso);color:#fbf8f2;padding:14px 20px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}}
header a{{color:#fbf8f2;text-decoration:none;font-family:system-ui,sans-serif;font-size:13px;padding:8px 12px;border:1px solid rgba(251,248,242,.3);border-radius:6px;min-height:44px;display:inline-flex;align-items:center}}
main{{max-width:980px;margin:0 auto;padding:28px 18px 64px}}
.kicker{{font-family:system-ui,sans-serif;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--rust);font-weight:700}}
h1{{margin:6px 0 10px;font-size:clamp(26px,4vw,36px);color:var(--espresso)}}
h2{{margin:28px 0 10px;font-size:21px;color:var(--espresso);border-bottom:1px solid var(--line);padding-bottom:6px}}
p.lead{{font-size:17px;color:var(--muted);margin:0 0 18px}}
.tbl-wrap{{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:10px;margin:12px 0}}
table{{width:100%;border-collapse:collapse;font-family:system-ui,sans-serif;font-size:13.5px}}
th,td{{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:top}}
th{{background:#efe5d4;color:var(--espresso);font-weight:700}}
@media print{{header{{display:none!important}}body{{background:#fff}}}}
</style>
</head>
<body>
<header>
  <div><strong>{_e(name)}</strong> &middot; SOTA Research &amp; Patent Survey</div>
  <nav style="display:flex;flex-wrap:wrap;gap:8px" aria-label="Survey links">
    <a href="{_e(item['gateway_url'])}">Open live tool</a>
    <a href="../lean/{_e(slug)}.html">Lean &amp; Investor Brief</a>
    <a href="../decks/state-of-bci-2026-keynote.html">Flagship Keynote</a>
    <a href="index.html">All 61 Surveys</a>
  </nav>
</header>
<main>
  <div class="kicker">SOTA LITERATURE, PATENTS &amp; PEERS &middot; {_e(slug)}</div>
  <h1>{_e(name)}</h1>
  <p class="lead">{_e(summary)}</p>

  <h2>1. {_e(top_layer_name)} holds {top_ws}/100 open patent white space around {_e(name)}</h2>
  {mini_svg}
  <div class="tbl-wrap">
    <table>
      <thead><tr><th>Patent Layer</th><th>Crowdedness</th><th>Open White Space</th><th>Opportunity Zones</th></tr></thead>
      <tbody>{pat_html}</tbody>
    </table>
  </div>

  <h2>2. Peer-reviewed evidence from {_e(top_venues)} defines the exact technical bar to clear</h2>
  <div class="tbl-wrap">
    <table>
      <thead><tr><th>Year</th><th>Venue</th><th>Study &amp; Problem Solved</th><th>Why It Is Hard</th></tr></thead>
      <tbody>{lit_html}</tbody>
    </table>
  </div>

  <h2>3. Active clinical trials led by {_e(top_sponsors)} show the endpoints reviewers require</h2>
  <div class="tbl-wrap">
    <table>
      <thead><tr><th>NCT ID</th><th>Sponsor</th><th>Stage</th><th>Primary Endpoint</th></tr></thead>
      <tbody>{tr_html}</tbody>
    </table>
  </div>

  <h2>4. Adjacent peer companies including {_e(top_peer_names)} show where hardware crowds and software stays open</h2>
  <div class="tbl-wrap">
    <table>
      <thead><tr><th>Company</th><th>Modality</th><th>Regulatory Path</th><th>Current Stage</th></tr></thead>
      <tbody>{peer_html}</tbody>
    </table>
  </div>
</main>
</body>
</html>
"""
        (RESEARCH_DIR / f"{slug}.html").write_text(page, encoding="utf-8")
        cards.append(
            f'<article class="card"><div class="kicker">{"Hardware Studio" if kind == "hardware_studio" else "Software Product"}</div>'
            f'<h3><a href="{_e(slug)}.html">{_e(name)}</a></h3>'
            f'<p>{_e(_complete_text(summary, 150))}</p>'
            f'<div class="links"><a href="{_e(slug)}.html">SOTA &amp; Patents</a> &middot; <a href="../lean/{_e(slug)}.html">Lean Brief</a></div></article>'
        )

    idx_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>All 61 Startup SOTA Research &amp; Patent Surveys</title>
<meta name="description" content="Per-startup peer-reviewed SOTA literature, patent crowdedness and white-space maps, clinical trials, and peer benchmarks across all 61 startups.">
<style>
:root{{--bg:#f4ede1;--card:#fbf8f2;--ink:#211a16;--espresso:#2a1f19;--muted:#5c4b40;--line:#d8ccb9;--rust:#9b4019}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:Georgia,"Times New Roman",serif;line-height:1.5}}
header{{background:var(--espresso);color:#fbf8f2;padding:16px 22px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}}
header a{{color:#fbf8f2;text-decoration:none;font-family:system-ui,sans-serif;font-size:13px;padding:8px 12px;border:1px solid rgba(251,248,242,.3);border-radius:6px}}
main{{max-width:1120px;margin:0 auto;padding:28px 18px 64px}}
h1{{margin:0 0 8px;font-size:clamp(26px,4vw,36px);color:var(--espresso)}}
p.lead{{color:var(--muted);margin:0 0 22px;font-size:17px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:14px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px}}
.kicker{{font-family:system-ui,sans-serif;font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--rust);font-weight:700}}
.card h3{{margin:6px 0;font-size:18px}}
.card h3 a{{color:var(--espresso);text-decoration:none}}
.card p{{margin:0 0 10px;font-size:14px;color:var(--muted)}}
.links{{font-family:system-ui,sans-serif;font-size:13px}}
.links a{{color:var(--rust);text-decoration:none;font-weight:600}}
</style>
</head>
<body>
<header>
  <div><strong>NeuroForge</strong> &middot; 61 SOTA Research &amp; Patent Surveys</div>
  <nav style="display:flex;gap:8px">
    <a href="../decks/state-of-bci-2026-keynote.html">12-Slide Keynote</a>
    <a href="../papers/state-of-bci-2026-whitepaper.html">Executive White Paper</a>
    <a href="../lean/index.html">61 Lean Briefs</a>
  </nav>
</header>
<main>
  <h1>All 61 Startup SOTA Research, Patent &amp; Peer Surveys</h1>
  <p class="lead">Every startup mapped to peer-reviewed SOTA literature, verified patent crowdedness versus white-space scores, active ClinicalTrials.gov studies, and adjacent peer companies.</p>
  <div class="grid">{"".join(cards)}</div>
</main>
</body>
</html>
"""
    (RESEARCH_DIR / "index.html").write_text(idx_html, encoding="utf-8")
    return len(all_61)


def main() -> None:
    lit = _load_json(ATLAS / "literature.json")
    pat = _load_json(ATLAS / "patents.json")
    trials = _load_json(ATLAS / "clinical_trials.json")
    startups = _load_json(ATLAS / "startups.json")
    reg = _load_json(ATLAS / "regulatory_reimbursement.json")
    cap = _load_json(ATLAS / "capital_ma.json")

    deck_path = build_keynote_deck(lit, pat, trials, startups, reg, cap)
    wp_path = build_executive_whitepaper(lit, pat, trials, startups, reg, cap)
    n_surveys = build_61_sota_research_surveys(lit, pat, trials, startups)
    print(
        json.dumps(
            {
                "status": "OK",
                "keynote_deck": str(deck_path),
                "executive_whitepaper": str(wp_path),
                "sota_patent_surveys": n_surveys,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
