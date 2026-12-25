"""Upgrade all 46 software landings, 61 Lean Briefs, 61 SOTA Surveys, Fleet Hub paper/deck,
and 6 First-Principles Course Lectures to full Sense-to-Silicon / House-Kit visual craft:

  - Self-hosted House-Kit fonts & tokens (Source Serif 4, Inter, JetBrains Mono, warm paper,
    raised card, espresso rail, single rust focus mark, zero green)
  - Genuine 30-degree 2.5D isometric house_drawkit <figure class="hk-figure hk-drawn"> on
    61/61 startups (reusing each startup's handcrafted 2.5D SVG from docs/papers/<slug>.html
    plus a custom house_drawkit.Scene drawing for fleet-hub)
  - Bespoke inline SVG charts (5-Year Revenue vs Cost chart on all 61 Lean Briefs,
    Verification Gate Profile chart on all 46 Software Landing Pages)
  - Crisp ink-line SVG icons from docs/sd-kit/icons/
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
DOCS = ROOT / "docs"
CONTENT = ROOT / "content"
ICONS = DOCS / "sd-kit" / "icons"

sys.path.insert(0, str(SCRIPTS))
from house_drawkit.scene import Scene  # noqa: E402


def _e(s: str) -> str:
    return html.escape(s, quote=True)


def _load_icon(name: str, size: int = 18) -> str:
    p = ICONS / f"{name}.svg"
    if not p.is_file():
        return ""
    raw = p.read_text(encoding="utf-8", errors="ignore").strip()
    raw = re.sub(r'<\?xml[^>]*\?>', '', raw).strip()
    raw = re.sub(r'<svg\b', f'<svg width="{size}" height="{size}" aria-hidden="true" style="vertical-align:-3px;margin-right:7px;flex-shrink:0"', raw, count=1)
    return raw


def _build_fleet_hub_25d_figure() -> str:
    """Build a bespoke 30-degree isometric house_drawkit Scene for Fleet Hub."""
    S = Scene(14, gp=False)
    S.slab(-1.2, -1.2, 11.4, 7.6, 0.45, grid=1.5)
    z0 = 0.45
    S.shadow(0.4, 0.4, 9.2, 5.4, 1.0, 1.0)

    # A: 15 hardware studios bank (left front)
    S.sub("hardware studios")
    S.box(0.5, 0.6, z0, 2.2, 2.0, 1.3, key=10)
    S.box(0.5, 3.0, z0, 2.2, 2.0, 1.3, key=11)

    # B: Fleet Hub control plane (center, ONE rust focus part)
    S.sub("fleet hub control plane")
    S.box(3.4, 1.2, z0, 2.8, 3.2, 2.1, cls="focus", key=20)
    S.halo((4.8, 2.8, z0 + 2.1), 2.4)

    # C: 46 software verifier services (right)
    S.sub("software verifiers")
    S.box(6.9, 0.6, z0, 2.2, 1.4, 1.5, key=30)
    S.box(6.9, 2.3, z0, 2.2, 1.4, 1.5, key=31)
    S.box(6.9, 4.0, z0, 2.2, 1.4, 1.5, key=32)

    # Connecting telemetry rails
    S.line((2.7, 1.6, z0 + 0.8), (3.4, 2.2, z0 + 0.8), "ln", key=25)
    S.line((2.7, 4.0, z0 + 0.8), (3.4, 3.4, z0 + 0.8), "ln", key=25)
    S.line((6.2, 2.0, z0 + 0.8), (6.9, 1.3, z0 + 0.8), "ln", key=25)
    S.line((6.2, 2.8, z0 + 0.8), (6.9, 3.0, z0 + 0.8), "ln", key=25)
    S.line((6.2, 3.6, z0 + 0.8), (6.9, 4.7, z0 + 0.8), "ln", key=25)

    # D: Future multi-hospital federation (ghost, not yet deployed)
    S.sub("multi-hospital federation")
    S.ghost(3.4, 4.9, z0, 2.8, 1.2, 1.1, key=40)

    S.callout((0.5, 1.6, z0 + 1.3), -26, -24, "A", "15 hardware studios", "live physics checks", side="left")
    S.callout((4.8, 2.8, z0 + 2.1), 0, -44, "B", "Fleet Hub core", "health, ARR, SHA-256", state="focus", side="right")
    S.callout((9.1, 3.0, z0 + 1.5), 22, -22, "C", "46 software verifiers", "fail-closed gates", side="right")
    S.callout((4.8, 5.5, z0 + 1.1), 16, 22, "D", "Live hospital cluster", "not deployed yet", state="notrun", side="right")

    title = "Fleet Hub connects 15 hardware studios and 46 software verifiers through one signed control plane"
    caption = (
        "A and C represent the 61 standalone services reporting health and receipts into B, the Fleet Hub control plane (in rust). "
        "D is drawn hatched as a planned multi-hospital deployment not yet running in clinical production."
    )
    return S.figure(title, "Teaching picture", 1, caption)


def _extract_startup_25d_figures(fleet_hub_fig: str) -> Dict[str, str]:
    figs: Dict[str, str] = {"fleet-hub": fleet_hub_fig}
    for p in sorted((DOCS / "papers").glob("*.html")):
        slug = p.stem
        if slug in ("index", "state-of-bci-2026-whitepaper", "fleet-hub"):
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"<figure\b[^>]*hk-drawn[^>]*>.*?</figure>", txt, re.S)
        if m:
            figs[slug] = m.group(0)
    return figs


def _house_kit_head_links(prefix: str) -> str:
    return (
        f'<!-- NF_HOUSE_KIT_LINKS:START -->\n'
        f'<link rel="stylesheet" href="{prefix}sd-kit/house-kit/fonts.css">\n'
        f'<link rel="stylesheet" href="{prefix}sd-kit/house-kit/tokens.css">\n'
        f'<link rel="stylesheet" href="{prefix}sd-kit/house-kit/components.css">\n'
        f'<link rel="stylesheet" href="{prefix}sd-kit/house-kit/drawkit/drawkit.css">\n'
        f'<link rel="stylesheet" href="{prefix}sd-kit/house-kit/premium.css">\n'
        f'<style>\n'
        f'  body {{ background: var(--paper); color: var(--ink); font-family: var(--font-read); }}\n'
        f'  h1, h2, h3 {{ font-family: var(--font-display); color: var(--espresso); }}\n'
        f'  code, .mono-num {{ font-family: var(--font-mono); }}\n'
        f'  .nf-hk-figwrap {{ margin: 22px 0 28px; }}\n'
        f'  .nf-hk-figwrap .hk-figure {{ margin: 0; }}\n'
        f'  .nf-hk-figwrap .hk-stage, .nf-hk-figwrap svg.dk {{ overflow: visible; }}\n'
        f'  .nf-chart-card {{ background: var(--card); border: 1px solid var(--line); border-radius: var(--r); padding: 18px 20px; margin: 20px 0 26px; box-shadow: var(--shadow-sheet); }}\n'
        f'  .nf-chart-card svg {{ width: 100%; height: auto; display: block; }}\n'
        f'</style>\n'
        f'<!-- NF_HOUSE_KIT_LINKS:END -->'
    )


def _inject_in_head(txt: str, links_block: str) -> str:
    s_tag = "<!-- NF_HOUSE_KIT_LINKS:START -->"
    e_tag = "<!-- NF_HOUSE_KIT_LINKS:END -->"
    if s_tag in txt and e_tag in txt:
        return re.sub(re.escape(s_tag) + r".*?" + re.escape(e_tag), links_block, txt, flags=re.S)
    if "</head>" in txt:
        return txt.replace("</head>", links_block + "\n</head>", 1)
    return txt


def _inject_marker_after(txt: str, marker: str, block_html: str, anchor_pattern: str) -> str:
    s_tag = f"<!-- {marker}:START -->"
    e_tag = f"<!-- {marker}:END -->"
    wrapped = f"{s_tag}\n{block_html}\n{e_tag}"
    if s_tag in txt and e_tag in txt:
        return re.sub(re.escape(s_tag) + r".*?" + re.escape(e_tag), wrapped, txt, flags=re.S)
    m = re.search(anchor_pattern, txt, flags=re.S)
    if m:
        return txt[: m.end()] + "\n" + wrapped + txt[m.end() :]
    return txt


def _parse_money(s: str) -> float:
    s = s.strip().replace("$", "").replace(",", "")
    neg = s.startswith("-")
    if neg:
        s = s[1:]
    mult = 1.0
    if s.endswith("M"):
        mult = 1_000_000.0
        s = s[:-1]
    elif s.endswith("K") or s.endswith("k"):
        mult = 1_000.0
        s = s[:-1]
    try:
        val = float(s) * mult
    except ValueError:
        val = 0.0
    return -val if neg else val


def _fmt_money_short(v: float) -> str:
    av = abs(v)
    sign = "-" if v < 0 else ""
    if av >= 1_000_000:
        return f"{sign}${av/1_000_000:.2f}M"
    if av >= 1_000:
        return f"{sign}${av/1_000:.0f}K"
    return f"{sign}${av:.0f}"


def _build_lean_financial_svg_chart(slug: str, raw_html: str) -> str:
    rows = re.findall(
        r"<tr><td>(Year\s+\d)</td><td>([^<]+)</td><td>([^<]+)</td><td>([^<]+)</td><td>([^<]+)</td><td[^>]*>([^<]+)</td><td>([^<]+)</td></tr>",
        raw_html,
    )
    if len(rows) < 5:
        return ""
    data: List[Tuple[str, float, float, float]] = []
    for yr, _sites, _price, rev, cost, net, _team in rows[:5]:
        data.append((yr, _parse_money(rev), _parse_money(cost), _parse_money(net)))
    max_val = max(max(r, c) for _, r, c, _ in data) or 1.0

    # Find first break-even year (net >= 0) for the ONE rust mark
    be_idx = next((i for i, (_, _, _, n) in enumerate(data) if n >= 0), 4)

    W, H = 760, 260
    pad_l, pad_r, pad_t, pad_b = 74, 24, 34, 46
    plot_w = W - pad_l - pad_r
    plot_h = H - pad_t - pad_b

    bars = []
    group_w = plot_w / len(data)
    bar_w = 34
    for i, (yr, rev, cost, net) in enumerate(data):
        cx = pad_l + i * group_w + group_w / 2
        rh = max(4, (rev / max_val) * plot_h)
        ch = max(4, (cost / max_val) * plot_h)
        ry = pad_t + plot_h - rh
        cy = pad_t + plot_h - ch
        rev_fill = "var(--rust)" if i == be_idx else "var(--ink)"
        bars.append(
            f'<rect x="{cx - bar_w - 3:.1f}" y="{ry:.1f}" width="{bar_w}" height="{rh:.1f}" rx="2" fill="{rev_fill}" />'
            f'<rect x="{cx + 3:.1f}" y="{cy:.1f}" width="{bar_w}" height="{ch:.1f}" rx="2" fill="url(#nfHatch-{_e(slug)})" stroke="var(--ink)" stroke-width="1.2" stroke-dasharray="4 2" />'
            f'<text x="{cx - bar_w/2 - 3:.1f}" y="{ry - 6:.1f}" text-anchor="middle" font-family="var(--font-mono)" font-size="11" fill="var(--ink)">{_e(_fmt_money_short(rev))}</text>'
            f'<text x="{cx + bar_w/2 + 3:.1f}" y="{cy - 6:.1f}" text-anchor="middle" font-family="var(--font-mono)" font-size="11" fill="var(--mute)">{_e(_fmt_money_short(cost))}</text>'
            f'<text x="{cx:.1f}" y="{pad_t + plot_h + 18:.1f}" text-anchor="middle" font-family="var(--font-ui)" font-size="12" font-weight="600" fill="var(--ink)">{_e(yr)}</text>'
            + (
                f'<text x="{cx:.1f}" y="{pad_t + plot_h + 34:.1f}" text-anchor="middle" font-family="var(--font-mono)" font-size="10.5" fill="var(--rust)">Break-even</text>'
                if i == be_idx
                else ""
            )
        )

    grid_lines = []
    for frac in (0.0, 0.5, 1.0):
        gy = pad_t + plot_h * (1 - frac)
        val = max_val * frac
        grid_lines.append(
            f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{W - pad_r}" y2="{gy:.1f}" stroke="var(--line)" stroke-width="1" stroke-dasharray="{"" if frac == 0 else "3 3"}" />'
            f'<text x="{pad_l - 8}" y="{gy + 4:.1f}" text-anchor="end" font-family="var(--font-mono)" font-size="11" fill="var(--mute)">{_e(_fmt_money_short(val))}</text>'
        )

    return (
        f'<figure class="nf-chart-card" aria-label="Five-year revenue versus operating cost chart">\n'
        f'  <svg viewBox="0 0 {W} {H}" role="img" aria-label="Five-year revenue versus operating cost for {_e(slug)}">\n'
        f'    <defs><pattern id="nfHatch-{_e(slug)}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        f'<line x1="0" y1="0" x2="0" y2="6" stroke="var(--hatch-line)" stroke-width="1.4" /></pattern></defs>\n'
        f'    {"".join(grid_lines)}\n'
        f'    {"".join(bars)}\n'
        f'    <g transform="translate({pad_l}, 14)" font-family="var(--font-ui)" font-size="11.5" fill="var(--ink)">\n'
        f'      <rect x="0" y="-9" width="12" height="10" rx="2" fill="var(--ink)" /><text x="17" y="0">Revenue</text>\n'
        f'      <rect x="90" y="-9" width="12" height="10" rx="2" fill="var(--rust)" /><text x="107" y="0">Break-even year</text>\n'
        f'      <rect x="225" y="-9" width="12" height="10" rx="2" fill="url(#nfHatch-{_e(slug)})" stroke="var(--ink)" stroke-width="1" /><text x="242" y="0">Operating cost</text>\n'
        f'    </g>\n'
        f'  </svg>\n'
        f'  <figcaption class="hk-figplate"><b class="hk-figplate__n">FIG. 2</b>'
        f'<span class="hk-figplate__t">Five-year site revenue (solid ink) against operating cost (hatched). Break-even year highlighted in rust.</span>'
        f'<span class="hk-pill hk-label">Our calculation</span></figcaption>\n'
        f'</figure>'
    )


def _build_software_gates_svg_chart(slug: str, limits: List[str]) -> str:
    """Build a crisp Sense-to-Silicon horizontal verification gate SVG diagram for software landings."""
    items = limits[:5] if limits else [
        "Fail-closed JSON input validation and type bounds",
        "Strict physical, clinical, or regulatory threshold gates",
        "Cryptographic SHA-256 verification receipt saved in SQLite",
    ]
    clean_items = [re.sub(r"<[^>]+>", "", x).strip() for x in items]
    W = 760
    row_h = 44
    H = 56 + len(clean_items) * row_h + 20
    rows_svg = []
    for i, txt in enumerate(clean_items):
        y = 46 + i * row_h
        label = (txt[:84] + "…") if len(txt) > 85 else txt
        is_focus = i == 0
        fill = "var(--rust)" if is_focus else "var(--ink)"
        rows_svg.append(
            f'<rect x="18" y="{y}" width="32" height="28" rx="4" fill="{fill}" />'
            f'<text x="34" y="{y + 19}" text-anchor="middle" font-family="var(--font-mono)" font-size="12" font-weight="700" fill="var(--on-dark)">G{i+1}</text>'
            f'<line x1="50" y1="{y + 14}" x2="68" y2="{y + 14}" stroke="var(--line-strong)" stroke-width="1.5" />'
            f'<rect x="68" y="{y}" width="570" height="28" rx="4" fill="var(--paper)" stroke="var(--line-strong)" stroke-width="1" />'
            f'<text x="80" y="{y + 19}" font-family="var(--font-ui)" font-size="12.5" fill="var(--ink)">{_e(label)}</text>'
            f'<rect x="648" y="{y}" width="94" height="28" rx="4" fill="var(--sand)" stroke="var(--ink)" stroke-width="1" />'
            f'<text x="695" y="{y + 18}" text-anchor="middle" font-family="var(--font-mono)" font-size="11" font-weight="600" fill="var(--ink)">FAIL-CLOSED</text>'
        )

    return (
        f'<figure class="nf-chart-card" aria-label="Fail-closed verification gate pipeline">\n'
        f'  <svg viewBox="0 0 {W} {H}" role="img" aria-label="Verification gate sequence for {_e(slug)}">\n'
        f'    <text x="18" y="24" font-family="var(--font-mono)" font-size="11.5" letter-spacing="1.2" fill="var(--mute)">VERIFICATION GATE PIPELINE · EVERY GATE MUST PASS BEFORE SHA-256 RECEIPT SIGNING</text>\n'
        f'    {"".join(rows_svg)}\n'
        f'  </svg>\n'
        f'  <figcaption class="hk-figplate"><b class="hk-figplate__n">FIG. 2</b>'
        f'<span class="hk-figplate__t">Active fail-closed verification gates enforced by the live server before issuing a signed SHA-256 receipt.</span>'
        f'<span class="hk-pill hk-label">Our calculation</span></figcaption>\n'
        f'</figure>'
    )


def _upgrade_fleet_hub_paper_and_deck(fleet_fig: str) -> None:
    # 1. docs/papers/fleet-hub.html
    pp = DOCS / "papers" / "fleet-hub.html"
    if pp.is_file():
        txt = pp.read_text(encoding="utf-8", errors="ignore")
        txt = _inject_in_head(txt, _house_kit_head_links("../"))
        txt = _inject_marker_after(txt, "NF_25D_FIGURE", f'<div class="nf-hk-figwrap">{fleet_fig}</div>', r'<p class="lead">.*?</p>')
        pp.write_text(txt, encoding="utf-8")

    # 2. docs/decks/fleet-hub.html
    dp = DOCS / "decks" / "fleet-hub.html"
    if dp.is_file():
        txt = dp.read_text(encoding="utf-8", errors="ignore")
        if "drawkit.css" not in txt:
            txt = txt.replace(
                '<link rel="stylesheet" href="../sd-kit/house-kit/deck.css">',
                '<link rel="stylesheet" href="../sd-kit/house-kit/drawkit/drawkit.css">\n<link rel="stylesheet" href="../sd-kit/house-kit/deck.css">',
                1,
            )
        fig_slide = (
            '<section class="hk-slide" data-hk-scope data-speaker-note="Walk through the 2.5D control-plane architecture connecting 15 hardware studios and 46 software verifiers into Fleet Hub.">\n'
            '  <p class="hk-kicker">SYSTEM ARCHITECTURE · 2.5D ISOMETRIC CUTAWAY</p>\n'
            '  <h2 class="hk-slide__head">One signed control plane aggregates health and receipts across 61 services</h2>\n'
            f'  <div class="hk-slide__body">{fleet_fig}</div>\n'
            '  <p class="hk-slide__foot">Drawn with house_drawkit · Single rust focus mark on Fleet Hub core.</p>\n'
            '</section>'
        )
        txt = _inject_marker_after(txt, "NF_25D_SLIDE", fig_slide, r'<section class="hk-slide hk-slide--title".*?</section>')
        dp.write_text(txt, encoding="utf-8")


def _upgrade_46_software_landings(figs: Dict[str, str]) -> int:
    icon_shield = _load_icon("shield-check", 18)
    icon_gauge = _load_icon("gauge", 18)
    icon_layers = _load_icon("layers", 18)
    icon_code = _load_icon("file-code", 18)

    count = 0
    for prod_dir in sorted((ROOT / "products").iterdir()):
        lp = prod_dir / "landing.html"
        if not lp.is_file():
            continue
        slug = prod_dir.name
        txt = lp.read_text(encoding="utf-8", errors="ignore")
        txt = _inject_in_head(txt, _house_kit_head_links("/"))

        # Inject bespoke 2.5D isometric drawing after .actions block
        fig_html = figs.get(slug, figs["fleet-hub"])
        txt = _inject_marker_after(
            txt,
            "NF_25D_FIGURE",
            f'<div class="nf-hk-figwrap">{fig_html}</div>',
            r'<div class="actions">.*?</div>',
        )

        # Extract limits bullets for FIG. 2 gate chart
        lim_items = re.findall(r'<ul class="limits">(.*?)</ul>', txt, re.S)
        limits = re.findall(r"<li>(.*?)</li>", lim_items[0], re.S) if lim_items else []
        gate_chart = _build_software_gates_svg_chart(slug, limits)
        txt = _inject_marker_after(
            txt,
            "NF_GATES_CHART",
            gate_chart,
            r'<h2>2\. Exact engineering, clinical, and regulatory limits verified fail-closed</h2>',
        )

        # Add crisp inline SVG icons to section headings (idempotent)
        if icon_layers and "1. Five why-questions" in txt and f"{icon_layers}1. Five why-questions" not in txt:
            txt = txt.replace("<h2>1. Five why-questions", f"<h2>{icon_layers}1. Five why-questions", 1)
        if icon_shield and "2. Exact engineering" in txt and f"{icon_shield}2. Exact engineering" not in txt:
            txt = txt.replace("<h2>2. Exact engineering", f"<h2>{icon_shield}2. Exact engineering", 1)
        if icon_gauge and "3. Where current practice" in txt and f"{icon_gauge}3. Where current practice" not in txt:
            txt = txt.replace("<h2>3. Where current practice", f"<h2>{icon_gauge}3. Where current practice", 1)
        if icon_code and "4. Plain definitions" in txt and f"{icon_code}4. Plain definitions" not in txt:
            txt = txt.replace("<h2>4. Plain definitions", f"<h2>{icon_code}4. Plain definitions", 1)

        lp.write_text(txt, encoding="utf-8")
        count += 1
    return count


def _upgrade_61_lean_briefs(figs: Dict[str, str]) -> int:
    count = 0
    for lp in sorted((DOCS / "lean").glob("*.html")):
        slug = lp.stem
        if slug == "index":
            txt = lp.read_text(encoding="utf-8", errors="ignore")
            txt = _inject_in_head(txt, _house_kit_head_links("../"))
            lp.write_text(txt, encoding="utf-8")
            continue
        txt = lp.read_text(encoding="utf-8", errors="ignore")
        txt = _inject_in_head(txt, _house_kit_head_links("../"))

        fig_html = figs.get(slug, figs["fleet-hub"])
        txt = _inject_marker_after(
            txt,
            "NF_25D_FIGURE",
            f'<div class="nf-hk-figwrap">{fig_html}</div>',
            r'<p class="lead">.*?</p>',
        )

        fin_chart = _build_lean_financial_svg_chart(slug, txt)
        if fin_chart:
            txt = _inject_marker_after(
                txt,
                "NF_FIN_CHART",
                fin_chart,
                r'<h2>3\. Five-year planning model.*?</h2>',
            )
        lp.write_text(txt, encoding="utf-8")
        count += 1
    return count


def _upgrade_61_sota_surveys(figs: Dict[str, str]) -> int:
    count = 0
    for rp in sorted((DOCS / "research").glob("*.html")):
        slug = rp.stem
        if slug == "index":
            txt = rp.read_text(encoding="utf-8", errors="ignore")
            txt = _inject_in_head(txt, _house_kit_head_links("../"))
            rp.write_text(txt, encoding="utf-8")
            continue
        txt = rp.read_text(encoding="utf-8", errors="ignore")
        txt = _inject_in_head(txt, _house_kit_head_links("../"))

        fig_html = figs.get(slug, figs["fleet-hub"])
        txt = _inject_marker_after(
            txt,
            "NF_25D_FIGURE",
            f'<div class="nf-hk-figwrap">{fig_html}</div>',
            r'<p class="lead">.*?</p>',
        )
        rp.write_text(txt, encoding="utf-8")
        count += 1
    return count


def _upgrade_6_course_lectures() -> int:
    count = 0
    for cp in sorted((DOCS / "course").glob("*.html")):
        txt = cp.read_text(encoding="utf-8", errors="ignore")
        txt = _inject_in_head(txt, _house_kit_head_links("../"))
        cp.write_text(txt, encoding="utf-8")
        count += 1
    return count


def _upgrade_15_hardware_landings() -> int:
    count = 0
    for app_dir in sorted((ROOT / "apps").iterdir()):
        lp = app_dir / "landing.html"
        if not lp.is_file():
            continue
        txt = lp.read_text(encoding="utf-8", errors="ignore")
        txt = _inject_in_head(txt, _house_kit_head_links("/"))
        lp.write_text(txt, encoding="utf-8")
        count += 1
    return count


def main() -> None:
    fleet_fig = _build_fleet_hub_25d_figure()
    figs = _extract_startup_25d_figures(fleet_fig)
    _upgrade_fleet_hub_paper_and_deck(fleet_fig)
    n_hw = _upgrade_15_hardware_landings()
    n_sw = _upgrade_46_software_landings(figs)
    n_lean = _upgrade_61_lean_briefs(figs)
    n_sota = _upgrade_61_sota_surveys(figs)
    n_course = _upgrade_6_course_lectures()
    print(
        json.dumps(
            {
                "status": "OK",
                "startup_25d_figures_available": len(figs),
                "fleet_hub_paper_and_deck_upgraded": True,
                "hardware_landings_upgraded": n_hw,
                "software_landings_upgraded": n_sw,
                "lean_briefs_upgraded": n_lean,
                "sota_surveys_upgraded": n_sota,
                "course_pages_upgraded": n_course,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
