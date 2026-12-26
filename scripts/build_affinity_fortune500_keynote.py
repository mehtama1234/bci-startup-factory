"""Build the Sense-to-Silicon House-Kit Deep SME Affinity Diagramming & Fortune-500 Earnings Report
AND 14-Slide Expert Keynote Deck directly from the hand-crafted Markdown SSOT:
  - content/research/affinity-diagram-and-fortune500-earnings-2026.md

Outputs:
  - docs/research/affinity-diagram-and-fortune500-earnings-2026.html
  - docs/decks/affinity-diagram-and-fortune500-earnings-2026.html
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parents[1]
MD_PATH = ROOT / "content" / "research" / "affinity-diagram-and-fortune500-earnings-2026.md"
DOCS = ROOT / "docs"
sys.path.insert(0, str(ROOT / "scripts"))
from house_drawkit.scene import Scene  # noqa: E402


def _fig0_market_layers_25d() -> str:
    S = Scene(13, gp=False)
    S.slab(-1.2, -1.2, 11.4, 7.6, 0.45, grid=1.5)
    z0 = 0.45
    S.shadow(0.4, 0.5, 9.2, 5.2, 1.0, 1.0)

    # A: Crowded Brain Probes & Sheets
    S.sub("crowded brain probes")
    S.box(0.5, 1.0, z0, 2.0, 4.2, 1.8, key=10)

    # B: Peripheral Nerve & Bedside AI Revenue Leaders
    S.sub("revenue leaders")
    S.box(3.1, 1.0, z0, 2.0, 4.2, 1.5, key=20)

    # C: Shared Safety, Caregiver, MRI & Billing Layer (ONE rust focus mark)
    S.sub("shared ops gap")
    S.box(5.7, 1.0, z0, 2.2, 4.2, 0.9, cls="focus", key=30)
    S.halo((6.8, 3.1, z0 + 0.9), 2.2)

    # D: Fortune-500 Scale & Permanent Medicare Codes
    S.sub("fortune 500 scale")
    S.ghost(8.4, 1.0, z0, 1.6, 4.2, 1.6, key=40)

    S.line((2.5, 3.1, z0 + 0.6), (3.1, 3.1, z0 + 0.6), "ln", key=25)
    S.line((5.1, 3.1, z0 + 0.6), (5.7, 3.1, z0 + 0.6), "ln", key=25)
    S.line((7.9, 3.1, z0 + 0.6), (8.4, 3.1, z0 + 0.6), "dash", key=35)

    S.callout((0.5, 1.4, z0 + 1.8), -22, -22, "A", "Crowded hardware", "probes & surface sheets", side="left")
    S.callout((4.1, 1.2, z0 + 1.5), -6, -34, "B", "Real revenue today", "bedside AI & nerve loops", side="left")
    S.callout((6.8, 3.1, z0 + 0.9), 0, -44, "C", "The open gap", "safety, setup & billing", state="focus", side="right")
    S.callout((9.2, 4.8, z0 + 1.6), 16, 20, "D", "Fortune-500 scale", "permanent CPT buyouts", state="notrun", side="right")

    title = "Where investor money piles up versus where real hospital cash and open white space sit"
    caption = (
        "A shows crowded open-skull probes and surface sheets; B shows where real margins sit today (bedside AI and peripheral nerves); "
        "C (in rust) is the thin shared safety, caregiver, MRI, and billing layer almost nobody builds; D shows Fortune-500 acquisition scale."
    )
    return S.figure(title, "Teaching picture", 0, caption)


def _seven_truths_grid_html() -> str:
    truths = [
        ("1. Fast nurse setup beats wire count", "Ceribell hits 87–92% gross margin ($115–117M FY26E) with a disposable ICU headband, while open-skull implants take 10+ years to cross $100M."),
        ("2. Nerves outside the skull print real cash", "Medtronic (~$2.07B Neuromod), Inspire ($912M FY25), and LivaNova (~$391M/qtr) prove outpatient neck, chest, and spine implants scale faster than skull surgery."),
        ("3. One billing code moves a billion-dollar firm", "Inspire Medical dipped -7.9% in Q3 2026 during a temporary CPT code handoff ahead of Jan 2028 permanent codes—FDA clearance alone is not enough."),
        ("4. Fortune-500 giants buy winners, not early risk", "Medtronic ($36.4B), Abbott ($44.3B), and Boston Scientific ($20.1B) let startups survive 8-year human trials first, then acquire proven billing-code leaders."),
        ("5. A 78-WPM lab paper is 10 years from home", "Home care fails on 10-year saltwater wire survival, under-2-minute morning spouse setup, routine hospital MRI safety, and repeatable community surgery."),
        ("6. Shared safety & billing ops sit wide open", "Over 60% of startups crowd into 3 hardware races while almost nobody builds the shared MRI, FDA PCCP, caregiver, and billing layer all 85+ teams need."),
        ("7. Nine high-pain problems have near-zero rivals", "Orphan-implant escrow, caregiver setup, tonal-language drift, dark-hair optical bias, pediatric OPM-MEG, explant labs, FDA PCCP, aged-lead MRI, and CPT math."),
    ]
    cards = "".join(
        f'<div class="kcard{" is-rust" if i in (0, 2, 5, 6) else ""}"><b>{_e(t)}</b><p>{_e(d)}</p></div>'
        for i, (t, d) in enumerate(truths)
    )
    return f'<div class="kgrid">{cards}</div>'


def _e(s: str) -> str:
    return html.escape(s, quote=True)


def _md_inline(s: str) -> str:
    esc = _e(s)
    esc = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc)
    esc = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", esc)
    esc = re.sub(r"`([^`]+)`", r"<code>\1</code>", esc)
    return esc


def _md_to_html_blocks(md_body: str) -> str:
    lines = md_body.splitlines()
    out: List[str] = []
    i = 0
    n = len(lines)
    while i < n:
        ln = lines[i].strip()
        if not ln or ln == "---":
            i += 1
            continue
        if ln.startswith("### "):
            out.append(f"<h3>{_md_inline(ln[4:].strip())}</h3>")
            i += 1
            continue
        if ln.startswith("|") and i + 1 < n and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            hdr = [c.strip() for c in ln.strip("|").split("|")]
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            th = "".join(f"<th>{_md_inline(c)}</th>" for c in hdr)
            tr = "".join(
                "<tr>" + "".join(f"<td>{_md_inline(c)}</td>" for c in r) + "</tr>"
                for r in rows
            )
            out.append(f'<div class="tbl-wrap"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>')
            continue
        if ln.startswith("- "):
            items = []
            while i < n and lines[i].strip().startswith("- "):
                items.append(f"<li>{_md_inline(lines[i].strip()[2:].strip())}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        if re.match(r"^\d+\.\s+", ln):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                items.append(f"<li>{_md_inline(re.sub(r'^\\d+\\.\\s+', '', lines[i].strip()))}</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue
        out.append(f"<p>{_md_inline(ln)}</p>")
        i += 1
    return "\n".join(out)


def _fig1_affinity_clusters_svg() -> str:
    # Crowding distribution across the 8 first-principles physical affinity clusters (85 external companies)
    clusters = [
        ("1. Deep-Brain Probes & Vein Leads", 19, "Overcrowded", False),
        ("2. Surface Sheets & Graphene Films", 10, "Overcrowded", False),
        ("3. Focused Ultrasound & Deep Reach", 13, "Moderate", False),
        ("4. Magnetic, Optical & OPM-MEG", 11, "Moderate", False),
        ("5. Clinical EEG & Ear/Sleep Wearables", 21, "Overcrowded", False),
        ("6. Peripheral Nerve & Spinal Loops", 17, "Revenue Leader", False),
        ("7. Vision & Living-Neuron Interfaces", 5, "Thin", False),
        ("8. Shared Clinical Ops, Safety & Billing", 4, "OPEN GAP", True),
    ]
    W, H = 780, 316
    pad_l, pad_r, pad_t = 258, 125, 38
    plot_w = W - pad_l - pad_r
    mx = 22.0
    rows = []
    for idx, (label, cnt, tag, is_focus) in enumerate(clusters):
        y = pad_t + idx * 33
        bw = (cnt / mx) * plot_w
        fill = "var(--rust)" if is_focus else ("var(--espresso)" if tag == "Revenue Leader" else "var(--ink)")
        rows.append(
            f'<text x="{pad_l - 10}" y="{y + 15}" text-anchor="end" font-family="var(--font-ui)" font-size="12" font-weight="600" fill="var(--ink)">{_e(label)}</text>'
            f'<rect x="{pad_l}" y="{y}" width="{bw:.1f}" height="21" rx="3" fill="{fill}" />'
            f'<text x="{pad_l + bw + 8:.1f}" y="{y + 15}" font-family="var(--font-mono)" font-size="11.5" font-weight="700" fill="{fill}">{tag}</text>'
        )
    return (
        f'<figure class="nf-chart-card" aria-label="Eight physical affinity clusters across 158 BCI companies">\n'
        f'  <svg viewBox="0 0 {W} {H}" role="img" aria-label="Relative venture crowding across the eight physical affinity clusters">\n'
        f'    <text x="16" y="22" font-family="var(--font-mono)" font-size="11.5" letter-spacing="1.1" fill="var(--mute)">PHYSICAL AFFINITY CLUSTERS ACROSS 158 COMPANIES (CROWDING VS OPEN GAP)</text>\n'
        f'    {"".join(rows)}\n'
        f'  </svg>\n'
        f'  <figcaption class="hk-figplate"><b class="hk-figplate__n">FIG. 1</b>'
        f'<span class="hk-figplate__t">Capital crowds into electrode probes, surface sheets, and wearables while Cluster 8 (shared safety, MRI checks, FDA PCCP, and hospital billing) stays nearly empty.</span>'
        f'<span class="hk-pill hk-label">Our analysis</span></figcaption>\n'
        f'</figure>'
    )


def _fig2_fortune500_margins_svg() -> str:
    # Verified public FY2025-FY2026 gross margin benchmarks & revenue context (Public record)
    items = [
        ("Ceribell (CBLL)", 89.5, "87–92% GM · $115–117M FY26E", True),
        ("Inspire Medical (INSP)", 84.5, "83–85%+ GM · $912M FY25", False),
        ("NeuroPace (NPCE)", 84.8, "84.8% Q3 26 GM · $101M+ FY25", False),
        ("LivaNova (LIVN)", 69.0, "67–71% GM · ~$391M Q2 26", False),
        ("Medtronic (MDT) Neuromod", 66.0, "~$2.07B Neuromod / $36.36B FY26", False),
        ("Boston Scientific (BSX)", 69.5, "$20.07B FY25 (+19.9% YoY)", False),
        ("Abbott (ABT)", 56.0, "$44.33B FY25 (+5.7% YoY)", False),
    ]
    W, H = 780, 290
    pad_l, pad_r, pad_t = 195, 225, 38
    plot_w = W - pad_l - pad_r
    rows = []
    for idx, (label, gm, note, is_focus) in enumerate(items):
        y = pad_t + idx * 34
        bw = (gm / 100.0) * plot_w
        fill = "var(--rust)" if is_focus else "var(--ink)"
        rows.append(
            f'<text x="{pad_l - 10}" y="{y + 15}" text-anchor="end" font-family="var(--font-ui)" font-size="12" font-weight="600" fill="var(--ink)">{_e(label)}</text>'
            f'<rect x="{pad_l}" y="{y}" width="{bw:.1f}" height="21" rx="3" fill="{fill}" />'
            f'<text x="{pad_l + bw + 8:.1f}" y="{y + 15}" font-family="var(--font-mono)" font-size="11" font-weight="700" fill="{fill}">{_e(note)}</text>'
        )
    return (
        f'<figure class="nf-chart-card" aria-label="FY2025 to FY2026 public medtech gross margins and revenue scale">\n'
        f'  <svg viewBox="0 0 {W} {H}" role="img" aria-label="Gross margin and revenue comparison across Ceribell, Inspire Medical, NeuroPace, LivaNova, Medtronic, Boston Scientific, and Abbott">\n'
        f'    <text x="16" y="22" font-family="var(--font-mono)" font-size="11.5" letter-spacing="1.1" fill="var(--mute)">PUBLIC MEDTECH &amp; FORTUNE-500 BENCHMARKS · GROSS MARGIN &amp; SCALE (FY2025–FY2026)</text>\n'
        f'    {"".join(rows)}\n'
        f'  </svg>\n'
        f'  <figcaption class="hk-figplate"><b class="hk-figplate__n">FIG. 2</b>'
        f'<span class="hk-figplate__t">Non-surgical bedside AI + disposable headbands (Ceribell, 87–92% GM) outpace open-skull implants on gross margin and speed to $100M+ scale.</span>'
        f'<span class="hk-pill hk-label">Public record</span></figcaption>\n'
        f'</figure>'
    )


def _fig3_whitespace_matrix_svg() -> str:
    # 2x2 Opportunity Map: X = Venture Crowding (Low to High), Y = Daily Patient/Hospital Urgency (Low to High)
    W, H = 780, 340
    x0, y0, pw, ph = 78, 42, 660, 246
    # Quadrants
    mid_x = x0 + pw / 2
    mid_y = y0 + ph / 2
    pts = [
        # (name, x_frac [0=open, 1=crowded], y_frac [0=low urgency, 1=high urgency], is_gap)
        ("1. Orphan-Implant Escrow", 0.10, 0.90, True),
        ("2. Caregiver <2-Min Setup", 0.14, 0.80, True),
        ("3. Tonal-Language Drift", 0.18, 0.68, True),
        ("4. Dark/Curly Hair Optical", 0.22, 0.58, True),
        ("5. Pediatric Motion OPM-MEG", 0.28, 0.74, True),
        ("6. Explant Failure Lab", 0.34, 0.86, True),
        ("7. Automated FDA PCCP", 0.36, 0.63, True),
        ("8. Aged-Lead MRI Heating", 0.42, 0.91, True),
        ("9. CPT Billing Transition", 0.44, 0.77, True),
        ("Penetrating Probes", 0.86, 0.82, False),
        ("Surface ECoG Sheets", 0.78, 0.72, False),
        ("Consumer EEG Headbands", 0.88, 0.28, False),
        ("Focused Ultrasound", 0.66, 0.64, False),
    ]
    dots = []
    for name, xf, yf, is_gap in pts:
        cx = x0 + xf * pw
        cy = y0 + (1.0 - yf) * ph
        fill = "var(--rust)" if is_gap else "var(--ink)"
        r = 6.5 if is_gap else 5.5
        tx = cx + 10 if xf < 0.72 else cx - 10
        anchor = "start" if xf < 0.72 else "end"
        dots.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{fill}" />'
            f'<text x="{tx:.1f}" y="{cy + 4:.1f}" text-anchor="{anchor}" font-family="var(--font-ui)" font-size="11.5" font-weight="{"700" if is_gap else "500"}" fill="{fill}">{_e(name)}</text>'
        )
    return (
        f'<figure class="nf-chart-card" aria-label="Nine neglected white-space problems versus crowded hardware races">\n'
        f'  <svg viewBox="0 0 {W} {H}" role="img" aria-label="Two-by-two map showing nine high-urgency low-crowding problems versus crowded hardware categories">\n'
        f'    <text x="16" y="22" font-family="var(--font-mono)" font-size="11.5" letter-spacing="1.1" fill="var(--mute)">OPPORTUNITY MAP · NINE UNSOLVED WHITE-SPACE PROBLEMS VS CROWDED HARDWARE RACES</text>\n'
        f'    <rect x="{x0}" y="{y0}" width="{pw/2:.1f}" height="{ph/2:.1f}" fill="rgba(166,75,42,0.08)" />\n'
        f'    <rect x="{x0}" y="{y0}" width="{pw}" height="{ph}" fill="none" stroke="var(--line-strong)" stroke-width="1.2" />\n'
        f'    <line x1="{mid_x:.1f}" y1="{y0}" x2="{mid_x:.1f}" y2="{y0+ph}" stroke="var(--line-strong)" stroke-dasharray="4 4" />\n'
        f'    <line x1="{x0}" y1="{mid_y:.1f}" x2="{x0+pw}" y2="{mid_y:.1f}" stroke="var(--line-strong)" stroke-dasharray="4 4" />\n'
        f'    <text x="{x0 + 10}" y="{y0 + 18}" font-family="var(--font-mono)" font-size="10.5" font-weight="700" fill="var(--rust)">WHITE SPACE · HIGH URGENCY, ALMOST ZERO FUNDING</text>\n'
        f'    <text x="{mid_x + 10:.1f}" y="{y0 + 18}" font-family="var(--font-mono)" font-size="10.5" font-weight="700" fill="var(--mute)">CROWDED HARDWARE RACES</text>\n'
        f'    <text x="{x0 + pw/2:.1f}" y="{H - 12}" text-anchor="middle" font-family="var(--font-ui)" font-size="12" font-weight="600" fill="var(--mute)">Venture Crowding (Low Left &rarr; High Right)</text>\n'
        f'    <text x="22" y="{y0 + ph/2:.1f}" text-anchor="middle" transform="rotate(-90 22 {y0 + ph/2:.1f})" font-family="var(--font-ui)" font-size="12" font-weight="600" fill="var(--mute)">Patient &amp; Hospital Urgency</text>\n'
        f'    {"".join(dots)}\n'
        f'  </svg>\n'
        f'  <figcaption class="hk-figplate"><b class="hk-figplate__n">FIG. 3</b>'
        f'<span class="hk-figplate__t">Nine daily clinical, equity, MRI-safety, and reimbursement hurdles sit in the upper-left white space with high urgency and almost zero direct competition.</span>'
        f'<span class="hk-pill hk-label">Our analysis</span></figcaption>\n'
        f'</figure>'
    )


def main() -> None:
    raw = MD_PATH.read_text(encoding="utf-8")
    m_h1 = re.search(r"^#\s+(.+)$", raw, re.M)
    h1 = m_h1.group(1).strip() if m_h1 else "158-Company Affinity & Fortune-500 Report"
    m_sum = re.search(r"\*\*Summary:\*\*\s*(.+)$", raw, re.M)
    summary = m_sum.group(1).strip() if m_sum else ""

    parts = re.split(r"^##\s+", raw, flags=re.M)
    intro_md = re.sub(r"^#\s+.+$", "", parts[0], flags=re.M)
    intro_md = re.sub(r"^>\s*\*\*Summary:\*\*.*$", "", intro_md, flags=re.M).strip()
    intro_html = _md_to_html_blocks(intro_md)

    sections: List[Tuple[str, str]] = []
    for p in parts[1:]:
        lines = p.splitlines()
        head = lines[0].strip()
        body = "\n".join(lines[1:]).strip()
        sections.append((head, body))

    fig0 = _fig0_market_layers_25d()
    truths_html = _seven_truths_grid_html()
    fig1 = _fig1_affinity_clusters_svg()
    fig2 = _fig2_fortune500_margins_svg()
    fig3 = _fig3_whitespace_matrix_svg()

    # Build Report HTML
    sec_html_parts: List[str] = []
    for idx, (head, body) in enumerate(sections):
        sec_html_parts.append(f"<h2>{_e(head)}</h2>")
        if idx == 0:
            sec_html_parts.append(fig1)
        elif idx == 1:
            sec_html_parts.append(fig2)
        elif idx == 3:
            sec_html_parts.append(fig3)
        sec_html_parts.append(_md_to_html_blocks(body))

    report_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>158-Company Affinity Diagramming &amp; Fortune-500 Earnings Report (2026)</title>
<meta name="description" content="{_e(summary[:200])}">
<link rel="stylesheet" href="../sd-kit/house-kit/fonts.css">
<link rel="stylesheet" href="../sd-kit/house-kit/tokens.css">
<link rel="stylesheet" href="../sd-kit/house-kit/components.css">
<link rel="stylesheet" href="../sd-kit/house-kit/drawkit/drawkit.css">
<link rel="stylesheet" href="../sd-kit/house-kit/premium.css">
<style>
  body {{ margin:0; background:var(--paper); color:var(--ink); font-family:var(--font-read); line-height:1.62; }}
  header.bar {{ background:var(--bar); color:var(--on-bar); padding:14px 20px; display:flex; flex-wrap:wrap; gap:10px; align-items:center; justify-content:space-between; }}
  header.bar a {{ color:var(--on-bar); text-decoration:none; font-family:var(--font-ui); font-size:13.5px; padding:8px 12px; border:1px solid var(--bar-line); border-radius:var(--r); min-height:44px; display:inline-flex; align-items:center; }}
  main {{ max-width:980px; margin:0 auto; padding:28px 18px 72px; }}
  .kicker {{ font-family:var(--font-mono); font-size:12px; letter-spacing:.08em; text-transform:uppercase; color:var(--rust); font-weight:700; }}
  h1,h2,h3 {{ font-family:var(--font-display); color:var(--espresso); }}
  h1 {{ font-size:clamp(28px,4vw,40px); line-height:1.15; margin:8px 0 14px; }}
  h2 {{ font-size:23px; margin:34px 0 12px; border-bottom:1px solid var(--line); padding-bottom:6px; }}
  h3 {{ font-size:18px; margin:22px 0 8px; color:var(--rust); }}
  .summary {{ background:var(--sand); border:1px solid var(--line); border-left:4px solid var(--rust); border-radius:8px; padding:16px 18px; font-size:16px; margin:16px 0 22px; }}
  .nf-chart-card {{ background:var(--card); border:1px solid var(--line); border-radius:var(--r); padding:18px 20px; margin:20px 0 26px; box-shadow:var(--shadow-sheet); }}
  .nf-chart-card svg {{ width:100%; height:auto; display:block; }}
  .nf-hk-figwrap {{ margin:20px 0 26px; }}
  .nf-hk-figwrap .hk-stage, .nf-hk-figwrap svg.dk {{ overflow:visible; }}
  .kgrid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:12px; margin:16px 0 24px; font-family:var(--font-ui); font-size:14.5px; line-height:1.5; }}
  .kcard {{ background:var(--card); border:1px solid var(--line); border-radius:8px; padding:14px 16px; }}
  .kcard.is-rust {{ border-left:4px solid var(--rust); }}
  .kcard b {{ display:block; font-family:var(--font-display); font-size:16.5px; color:var(--espresso); margin-bottom:4px; }}
  .kcard p {{ margin:0; color:var(--ink); }}
  .tbl-wrap {{ overflow-x:auto; margin:16px 0 22px; }}
  table {{ width:100%; border-collapse:collapse; font-family:var(--font-ui); font-size:13.5px; background:var(--card); border:1px solid var(--line); }}
  th, td {{ text-align:left; padding:10px 12px; border-bottom:1px solid var(--line); vertical-align:top; }}
  th {{ background:var(--sand); color:var(--espresso); font-weight:700; }}
  ul, ol {{ padding-left:22px; display:grid; gap:8px; }}
  @media print {{ header.bar {{ display:none!important; }} body {{ background:#fff; }} }}
</style>
</head>
<body>
<header class="bar">
  <div><strong>NeuroForge</strong> &middot; 158-Company Affinity &amp; Fortune-500 Earnings Report</div>
  <nav style="display:flex;flex-wrap:wrap;gap:8px">
    <a href="../decks/affinity-diagram-and-fortune500-earnings-2026.html">16-Slide Expert Keynote</a>
    <a href="../ecosystem/index.html">85 External Companies</a>
    <a href="../BCI_HEAD_TO_HEAD_V2.html">Compare Any 2 of 158</a>
    <a href="../index.html">Home</a>
  </nav>
</header>
<main data-ssot="content/research/affinity-diagram-and-fortune500-earnings-2026.md">
  <div class="kicker">SME KEYNOTE REPORT · 158 COMPANIES &amp; FY2025–FY2026 10-K FILINGS</div>
  <h1>{_e(h1)}</h1>
  <div class="summary"><strong>Summary:</strong> {_md_inline(summary)}</div>
  <h2>What This Analysis Tells Us in Seven Plain-Word Truths</h2>
  {truths_html}
  <div class="nf-hk-figwrap">{fig0}</div>
  {intro_html}
  {"".join(sec_html_parts)}
</main>
</body>
</html>
"""
    (DOCS / "research" / "affinity-diagram-and-fortune500-earnings-2026.html").write_text(report_html, encoding="utf-8")

    # Build 14-Slide House-Kit Expert Keynote Deck
    slides = [
        (
            "title",
            "SME EXPERT KEYNOTE · 158 COMPANIES & FY2025–FY2026 10-K EARNINGS",
            "Where 158 Brain-Device Companies Actually Bet, How Public Leaders Make Money, and Nine Problems Nobody Solves",
            "A plain-word affinity map across 85 external companies and 73 built concepts, grounded in audited Medtronic, Abbott, Boston Scientific, LivaNova, Inspire, NeuroPace, and Ceribell filings.",
            "Open with the core contrast: billions pour into eight crowded hardware bets while nine daily hospital, caregiver, and billing hurdles stay wide open.",
        ),
        (
            "std",
            "EXECUTIVE SUMMARY · WHAT THIS ANALYSIS TELLS US",
            "Seven plain-word truths that explain where brain-device money actually flows and where the real openings sit",
            truths_html,
            "Walk through the seven plain-word truths on one slide so any executive, investor, or clinician grasps the entire market in 90 seconds.",
        ),
        (
            "std",
            "2.5D MARKET ARCHITECTURE · CAPITAL VS CASH FLOW",
            "Investor capital piles into open-skull probes while hospital cash flows through bedside AI, peripheral nerves, and open ops",
            f'<div class="nf-hk-figwrap">{fig0}</div>',
            "Point left to right across the 2.5D model: A is crowded hardware, B is real revenue today, C in rust is the unbuilt shared safety/setup/billing layer, and D is Fortune-500 scale.",
        ),
        (
            "std",
            "PHYSICAL AFFINITY MAP · 8 CLUSTERS",
            "All 158 brain-device companies cluster into just eight physical bets, leaving hospital operations nearly empty",
            fig1,
            "Walk through FIG. 1: Clusters 1, 2, and 5 attract most venture capital; Cluster 6 drives surgical revenue; Cluster 8 (shared safety, MRI checks, FDA updates, billing) is the open gap.",
        ),
        (
            "std",
            "CLUSTERS 1 TO 4 · INSIDE VS OUTSIDE THE SKULL",
            "Inside the skull faces scar tissue and drift; outside the skull faces thick bone, hair, and head motion",
            '<div class="kgrid">'
            '<div class="kcard"><b>1. Deep Probes &amp; Vein Leads</b><p>Neuralink, Blackrock, Paradromics, Synchron, Axoft. Hard limit: tissue scarring, wire movement, and daily signal drift.</p></div>'
            '<div class="kcard"><b>2. Ultra-Thin Surface Sheets</b><p>Precision Neuroscience, INBRAIN, Neurosoft, Cortec. Hard limit: still needs a skull opening and misses deep single-cell firing.</p></div>'
            '<div class="kcard"><b>3. Focused Ultrasound</b><p>Insightec, Carthera, Nudge, Forest, Merge Labs. Hard limit: uneven skull bone scatters sound waves and risks scalp heat.</p></div>'
            '<div class="kcard"><b>4. Magnetic &amp; Optical</b><p>BrainsWay, Magnus, Kernel, Cerca, FieldLine. Hard limit: dark hair blocks light; slight movement ruins magnetic readings.</p></div>'
            '</div>',
            "Contrast the four cranial clusters: every single one hits a hard physics wall, not a branding problem.",
        ),
        (
            "std",
            "CLUSTERS 5 TO 8 · WHERE REAL REVENUE AND GAPS LIVE",
            "Peripheral nerves outside the skull generate the bulk of real surgical revenue while shared operations stay unbuilt",
            '<div class="kgrid">'
            '<div class="kcard"><b>5. Clinical EEG &amp; Ear Wearables</b><p>Ceribell, UNEEG, Epitel, Beacon, NextSense, Flow. Fast setup wins ICU adoption; sweat and hair limit consumer headsets.</p></div>'
            '<div class="kcard is-rust"><b>6. Peripheral Nerve &amp; Spinal Loops</b><p>Inspire, LivaNova, ONWARD, SetPoint, Saluda, CVRx. Outpatient surgery without opening the skull drives real commercial scale.</p></div>'
            '<div class="kcard"><b>7. Vision &amp; Living Neurons</b><p>Science Corp (PRIMA), Cortical Labs, Cortigent. Restoring functional reading is proven, yet field of view remains narrow.</p></div>'
            '<div class="kcard is-rust"><b>8. Shared Safety, AI &amp; Billing Ops</b><p>Thin middle layer rebuilt from scratch inside every hardware team: MRI heat proof, FDA PCCP checks, and hospital buying math.</p></div>'
            '</div>',
            "Point out why Cluster 6 quietly prints real cash while Cluster 8 represents the highest-leverage software gap.",
        ),
        (
            "std",
            "FORTUNE-500 & PUBLIC MEDTECH EARNINGS · PUBLIC RECORD",
            "Public medical-device earnings prove hospitals pay highest margins for fast bedside software, not open-skull surgery",
            fig2,
            "Walk through FIG. 2 using exact FY2025-FY2026 filings: Ceribell hits 87-92% gross margin on $115-117M FY26E without surgery; Inspire hit $912M at 83-85%+ GM.",
        ),
        (
            "std",
            "THE FORTUNE-500 APPROACH · MEDTRONIC, ABBOTT, BOSTON SCIENTIFIC",
            "Medtronic ($36.4B), Abbott ($44.3B), and Boston Scientific ($20.1B) let startups absorb ten years of trial risk first",
            '<div class="kgrid">'
            '<div class="kcard"><b>Medtronic (FY2026 10-K)</b><p>$36.364B total sales (+8.4%), $4.801B net income. Neuroscience = $10.3B; Neuromodulation = 20.1% (~$2.07B), up from 19.6%.</p></div>'
            '<div class="kcard"><b>Abbott (FY2025 10-K)</b><p>$44.328B sales (+5.7%), $6.524B GAAP net earnings. Proclaim/Eterna spinal, DRG, and directional DBS sell through mature hospital accounts.</p></div>'
            '<div class="kcard"><b>Boston Scientific (FY2025 10-K)</b><p>$20.074B sales (+19.9%), $2.898B net income. Acquired Axonics after trial proof to scale pelvic nerve implants through its sales force.</p></div>'
            '<div class="kcard is-rust"><b>Why Giants Wait</b><p>Public shareholders punish 8-year clinical-trial cash burn. Giants buy winners once safety, surgeon adoption, and Medicare codes are locked.</p></div>'
            '</div>',
            "Explain the exact M&A handoff: venture capital funds Class III clinical risk; Fortune-500 giants buy de-risked billing-code winners.",
        ),
        (
            "std",
            "PURE-PLAY COMMERCIAL LESSONS · INSPIRE, NEUROPACE, CERIBELL, LIVANOVA",
            "One insurance billing-code change can swing a billion-dollar implant business overnight",
            '<div class="kgrid">'
            '<div class="kcard is-rust"><b>Inspire Medical (INSP)</b><p>$911.98M FY2025 (+13.6%), 83–85%+ GM. Q3 2026 dipped to $206.7M (-7.9% YoY) during a CPT coding transition ahead of Jan 2028 permanent codes.</p></div>'
            '<div class="kcard"><b>Ceribell (CBLL)</b><p>~30%+ YoY growth ($115–$117M FY26E) and 87–92% GM. Single-use ICU headbands + recurring AI software subscriptions scale fast.</p></div>'
            '<div class="kcard"><b>NeuroPace (NPCE)</b><p>Crossed $100M in FY2025 ($101M+, +25% YoY) at 84.8% Q3 26 GM; exited third-party DIXI distribution to focus on RNS + Seizure ID AI.</p></div>'
            '<div class="kcard"><b>LivaNova (LIVN)</b><p>~$390.6M Q2 2026 (~10% YoY), 67–71% GM. Steady vagus-nerve epilepsy/depression implants plus new FDA premarket filings for sleep apnea.</p></div>'
            '</div>',
            "Highlight the Inspire Q3 2026 CPT lesson and Ceribell's 87-92% software-plus-disposable gross margin.",
        ),
        (
            "std",
            "ACADEMIC SCIENCE VS COMMERCIAL REALITY · NATURE, SCIENCE, NEJM",
            "A single-patient lab paper can reach 78 words per minute while still being ten years away from a safe home implant",
            '<div class="kgrid">'
            '<div class="kcard"><b>Ten-Year Saltwater Survival</b><p>Warm salty tissue cracks insulation, corrodes tiny metal joints, and grows scar cells over years—not 90-day lab studies.</p></div>'
            '<div class="kcard"><b>Unattended Home Operation</b><p>Lab papers rely on PhD engineers recalibrating every morning; home systems must wake up in under two minutes.</p></div>'
            '<div class="kcard"><b>Routine Hospital MRI Safety</b><p>Patients still get strokes, cancer, and knee injuries. Any lead that heats up in an MRI bans the patient from standard imaging.</p></div>'
            '<div class="kcard"><b>Repeatable Community Surgery</b><p>A procedure perfected by one star university surgeon must stay safe across hundreds of everyday hospital operating rooms.</p></div>'
            '</div>',
            "Separate journal cover headlines from the four durability walls required for real hospital adoption.",
        ),
        (
            "std",
            "INTELLECTUAL PROPERTY LANDSCAPE · PATENT WALLS VS OPEN SPACE",
            "Patent thickets already lock down basic wires and stimulation pulses, while clinical durability and equity sit wide open",
            '<div class="kgrid">'
            '<div class="kcard"><b>Dense Patent Walls (Crowded)</b><p>Rigid/flexible penetrating electrode shanks, basic closed-loop seizure triggers, standard focused-ultrasound arrays, and classic spinal-cord pulse patterns.</p></div>'
            '<div class="kcard is-rust"><b>Wide-Open Patent Space</b><p>Multi-year tissue-drift compensation, tonal-language pitch decoders, dark/curly hair optical calibration, pediatric motion-free OPM-MEG, orphan-implant escrow protocols, and automated FDA PCCP checks.</p></div>'
            '</div>',
            "Advise founders and investors to stop filing me-too electrode patents and own the uncrowded operational IP.",
        ),
        (
            "std",
            "THE OPPORTUNITY MAP · NINE PROBLEMS NOBODY SOLVES",
            "Nine daily problems that stop patients and hospitals from adopting brain devices remain almost completely ignored",
            fig3,
            "Show FIG. 3: all nine high-urgency clinical, caregiver, equity, MRI, and billing hurdles sit in the upper-left white space.",
        ),
        (
            "std",
            "UNSOLVED PROBLEMS 1 TO 4 · PATIENTS, CAREGIVERS & EQUITY",
            "Orphaned implants, morning caregiver burnout, tonal-language errors, and dark-hair helmet bias hurt real patients today",
            '<div class="kgrid">'
            '<div class="kcard is-rust"><b>1. Orphaned Implants</b><p>Bankrupt startups leave dead hardware inside skulls. Fix: day-one escrow trusts holding open firmware, schematics, and spare chargers.</p></div>'
            '<div class="kcard is-rust"><b>2. Caregiver Exhaustion</b><p>Spouses lose 30–45 minutes every morning to connector alignment and reboots. Fix: self-checking connectors and overnight auto-calibration.</p></div>'
            '<div class="kcard is-rust"><b>3. Tonal-Language Speech Drift</b><p>English-only decoders misread Mandarin, Cantonese, Vietnamese, and Thai pitch contours. Fix: joint pitch-and-mouth speech models.</p></div>'
            '<div class="kcard is-rust"><b>4. Dark, Thick, Curly Hair Bias</b><p>Optical helmets lose 10x–100x light on dark/curly hair, excluding entire populations. Fix: comb tips + per-sensor power calibration.</p></div>'
            '</div>',
            "Explain why these four problems are invisible on pitch decks yet decisive in real homes and diverse trials.",
        ),
        (
            "std",
            "UNSOLVED PROBLEMS 5 TO 9 · HOSPITAL SAFETY, AI & BILLING",
            "Pediatric scans, removed-implant labs, FDA AI pre-checks, aged-lead MRI proof, and billing math decide hospital scale",
            '<div class="kgrid">'
            '<div class="kcard is-rust"><b>5. Pediatric Motion OPM-MEG</b><p>Children with epilepsy cannot sit still in helium scanners. Fix: wearable room-temp magnetic caps with live head-tracking coils.</p></div>'
            '<div class="kcard is-rust"><b>6. Explant Failure Labs</b><p>Removed implants get trashed or sealed in legal vaults. Fix: neutral anonymized failure labs publishing coating and lead durability data.</p></div>'
            '<div class="kcard is-rust"><b>7. Automated FDA PCCP Checks</b><p>Waiting 9 months for AI drift updates stalls care. Fix: automated safety test harnesses proving updates stay inside pre-approved limits.</p></div>'
            '<div class="kcard is-rust"><b>8 &amp; 9. Aged-Lead MRI &amp; CPT Math</b><p>Verify 5-year bent leads stay cool in MRIs, and model hospital margin + CPT bridge coverage two years before launch.</p></div>'
            '</div>',
            "Walk through the five hospital-grade infrastructure gaps that open the door to multi-center clinical scale.",
        ),
        (
            "std",
            "FIVE-YEAR ROADMAP · 2026 TO 2031",
            "Between 2026 and 2031, adoption will move in three waves led by billing codes rather than raw electrode counts",
            '<div class="kgrid">'
            '<div class="kcard"><b>Wave 1 (2026–2027)</b><p>Fast bedside AI diagnostics (Ceribell model) expand in ICUs; peripheral-nerve implants drive surgical revenue; thin surface sheets enter multi-center trials.</p></div>'
            '<div class="kcard"><b>Wave 2 (2028–2029)</b><p>Permanent Jan 2028 single-lead sleep-apnea CPT codes clear the path to scale; first commercial speech/motor implants win initial Medicare coverage; home stimulation adds closed-loop dosing.</p></div>'
            '<div class="kcard is-rust"><b>Wave 3 (2030–2031)</b><p>Zero-recalibration multi-year decoders, routine MRI clearance for aged leads, universal orphan-implant registries, and Fortune-500 buyouts of trial winners.</p></div>'
            '</div>',
            "Summarize the three commercial waves and emphasize that permanent billing codes beat press-release channel counts.",
        ),
        (
            "std",
            "KEYNOTE TAKEAWAY · WHAT BUILDERS AND INVESTORS SHOULD DO NEXT",
            "Stop funding the tenth electrode probe—own the durability, equity, safety, and billing layer every implant needs",
            '<div class="kgrid">'
            '<div class="kcard is-rust"><b>For Founders</b><p>Build in Cluster 8 or solve one of the 9 neglected problems. Sell into all 85+ hardware teams instead of betting 10 years on one chip.</p></div>'
            '<div class="kcard"><b>For Investors</b><p>Underwrite permanent CPT/DRG codes, nurse setup under 5 minutes, and recurring software margins (70–90%) rather than lab WPM records.</p></div>'
            '<div class="kcard"><b>For Hospitals &amp; Clinicians</b><p>Require orphan-implant escrow, multi-hair-type trial accuracy, aged-lead MRI proof, and caregiver setup times before signing any purchase order.</p></div>'
            '</div>',
            "Close with concrete action steps for founders, investors, and hospital buying committees.",
        ),
    ]

    total_slides = len(slides)
    slide_htmls = []
    for idx, (kind, kicker, head, body, note) in enumerate(slides, 1):
        cls = "hk-slide hk-slide--title" if kind == "title" else "hk-slide"
        inner = (
            f'<h1 class="hk-slide__head">{_e(head)}</h1><p class="hk-slide__lede">{_e(body)}</p>'
            f'<p class="hk-slide__foot">Press P for presenter notes, timers, and PDF print.</p>'
            if kind == "title"
            else f'<h2 class="hk-slide__head">{_e(head)}</h2><div class="hk-slide__body">{body}</div>'
            f'<p class="hk-slide__foot">Source: <code>content/research/affinity-diagram-and-fortune500-earnings-2026.md</code></p>'
        )
        slide_htmls.append(
            f'  <section class="{cls}" data-hk-scope data-speaker-note="{_e(note)}">\n'
            f'    <p class="hk-kicker">{_e(kicker)}</p>\n'
            f'    {inner}\n'
            f'    <p class="hk-slide__plate">{idx:02d} <span>/ {total_slides:02d}</span></p>\n'
            f'  </section>'
        )

    deck_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>158-Company Affinity &amp; Fortune-500 Earnings Keynote (16 Slides)</title>
<meta name="description" content="Sixteen-slide SME expert keynote covering 158 BCI companies across 8 affinity clusters, 7 plain-word market truths, FY2025-FY2026 public medtech 10-K earnings, and 9 unsolved white-space problems.">
<link rel="stylesheet" href="../sd-kit/house-kit/fonts.css">
<link rel="stylesheet" href="../sd-kit/house-kit/tokens.css">
<link rel="stylesheet" href="../sd-kit/house-kit/components.css">
<link rel="stylesheet" href="../sd-kit/house-kit/drawkit/drawkit.css">
<link rel="stylesheet" href="../sd-kit/house-kit/premium.css">
<link rel="stylesheet" href="../sd-kit/house-kit/deck.css">
<style>
  .kgrid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(235px,1fr)); gap:10px; font-size:13.5px; line-height:1.45; }}
  .kcard {{ background:var(--card); border:1px solid var(--line); border-radius:8px; padding:12px 14px; }}
  .kcard.is-rust {{ border-left:4px solid var(--rust); }}
  .kcard b {{ display:block; font-family:var(--font-display); font-size:15.5px; color:var(--espresso); margin-bottom:4px; }}
  .kcard p {{ margin:0; color:var(--ink); }}
  .nf-chart-card {{ background:var(--card); border:1px solid var(--line); border-radius:var(--r); padding:14px 16px; margin:4px 0; }}
  .nf-chart-card svg {{ width:100%; height:auto; display:block; max-height:360px; }}
  .hk-slide .hk-stage, .hk-slide svg.dk {{ overflow:visible; }}
</style>
</head>
<body>
<header class="hk-appbar" style="position:sticky;top:0;z-index:40;background:#2a1f19;color:#fbf8f2;padding:10px 18px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between">
  <div style="font:700 14px/1.2 system-ui,sans-serif">NeuroForge &middot; 158-Company Affinity &amp; Fortune-500 Keynote (16 Slides)</div>
  <nav style="display:flex;gap:8px;font:600 13px/1 system-ui,sans-serif">
    <a href="../research/affinity-diagram-and-fortune500-earnings-2026.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">Full Report</a>
    <a href="../ecosystem/index.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">85 Companies</a>
    <a href="../BCI_HEAD_TO_HEAD_V2.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">Compare 158</a>
    <a href="../index.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">Home</a>
  </nav>
</header>
<main class="hk-deck" data-ssot="content/research/affinity-diagram-and-fortune500-earnings-2026.md">
{chr(10).join(slide_htmls)}
</main>
<script src="../sd-kit/house-kit/deck.js" defer></script>
</body>
</html>
"""
    (DOCS / "decks" / "affinity-diagram-and-fortune500-earnings-2026.html").write_text(deck_html, encoding="utf-8")
    print(json.dumps({
        "status": "OK",
        "report": "docs/research/affinity-diagram-and-fortune500-earnings-2026.html",
        "keynote": "docs/decks/affinity-diagram-and-fortune500-earnings-2026.html",
        "slides": total_slides,
    }, indent=2))


if __name__ == "__main__":
    main()
