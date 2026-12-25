"""Build the Sense-to-Silicon House-Kit Academic, Nature & Conferences Landscape Report
and 8-Slide Conference Deck directly from the 3 hand-crafted Markdown guides under `content/research/`:

  - content/research/nature-science-nejm-breakthroughs-2026.md
  - content/research/ieee-neurips-bci-conferences-2026.md
  - content/research/frontier-gaps-2026-to-2031.md

Outputs:
  - docs/research/academic-conferences-and-nature-2026.html
  - docs/decks/academic-conferences-and-nature-2026.html
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parents[1]
CONTENT_RES = ROOT / "content" / "research"
DOCS = ROOT / "docs"
sys.path.insert(0, str(ROOT / "scripts"))
from house_drawkit.scene import Scene  # noqa: E402


def _e(s: str) -> str:
    return html.escape(s, quote=True)


def _md_inline(s: str) -> str:
    esc = _e(s)
    esc = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc)
    esc = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", esc)
    esc = re.sub(r"`([^`]+)`", r"<code>\1</code>", esc)
    return esc


def _parse_research_md(path: Path) -> Tuple[str, str, List[Tuple[str, List[str]]], List[str]]:
    txt = path.read_text(encoding="utf-8")
    m_h1 = re.search(r"^#\s+(.+)$", txt, re.M)
    h1 = m_h1.group(1).strip() if m_h1 else path.stem
    m_take = re.search(r"\*\*Core Takeaway:\*\*\s*(.+)$", txt, re.M)
    takeaway = m_take.group(1).strip() if m_take else ""

    sections: List[Tuple[str, List[str]]] = []
    defs: List[str] = []
    parts = re.split(r"^##\s+", txt, flags=re.M)[1:]
    for part in parts:
        lines = part.splitlines()
        head = lines[0].strip()
        body_lines = [ln.strip() for ln in lines[1:] if ln.strip()]
        if head.lower().startswith("plain definitions"):
            for ln in body_lines:
                if ln.startswith("- "):
                    defs.append(_md_inline(ln[2:].strip()))
        else:
            blocks: List[str] = []
            for ln in body_lines:
                if ln.startswith("- "):
                    blocks.append("<li>" + _md_inline(ln[2:].strip()) + "</li>")
                else:
                    blocks.append("<p>" + _md_inline(ln) + "</p>")
            sections.append((head, blocks))
    return h1, takeaway, sections, defs


def _build_research_stack_25d() -> str:
    S = Scene(13, gp=False)
    S.slab(-1.2, -1.2, 11.4, 7.6, 0.45, grid=1.5)
    z0 = 0.45
    S.shadow(0.4, 0.5, 9.2, 5.2, 1.0, 1.0)

    # A: Nature / Science / NEJM Human Trials
    S.sub("journal human trials")
    S.box(0.5, 1.0, z0, 2.0, 4.2, 1.2, key=10)

    # B: IEEE ISSCC / NeurIPS Chips & Decoders (ONE rust focus mark)
    S.sub("chips and decoders")
    S.box(3.1, 1.0, z0, 2.2, 4.2, 1.8, cls="focus", key=20)
    S.halo((4.2, 3.1, z0 + 1.8), 2.3)

    # C: CNS / SfN / BCI Society Surgical & Home Methods
    S.sub("surgical and home methods")
    S.box(5.9, 1.0, z0, 2.0, 4.2, 1.4, key=30)

    # D: Everyday Paid Home Care (ghost — still the open gap)
    S.sub("everyday paid home care")
    S.ghost(8.4, 1.0, z0, 1.6, 4.2, 1.2, key=40)

    S.line((2.5, 3.1, z0 + 0.7), (3.1, 3.1, z0 + 0.7), "ln", key=25)
    S.line((5.3, 3.1, z0 + 0.7), (5.9, 3.1, z0 + 0.7), "ln", key=25)
    S.line((7.9, 3.1, z0 + 0.7), (8.4, 3.1, z0 + 0.7), "dash", key=35)

    S.callout((0.5, 1.4, z0 + 1.2), -24, -22, "A", "Nature, Science, NEJM", "human proof in labs", side="left")
    S.callout((4.2, 3.1, z0 + 1.8), 0, -44, "B", "IEEE & NeurIPS", "2 °C chips & adaptive AI", state="focus", side="right")
    S.callout((6.9, 1.4, z0 + 1.4), 16, -24, "C", "CNS, SfN & BCI Society", "safer surgery & caps", side="right")
    S.callout((9.2, 4.8, z0 + 1.2), 16, 20, "D", "Paid 10-year home care", "still the open gap", state="notrun", side="right")

    title = "How brain-device science moves from Nature and NEJM human trials through IEEE and NeurIPS toward paid home care"
    caption = (
        "A shows human clinical proof in top journals; B (in rust) shows the chip-heat and adaptive-decoder frontier at IEEE and NeurIPS; "
        "C shows surgical and non-surgical methods; D is drawn hatched because routine 10-year home care is still unsolved."
    )
    return S.figure(title, "Teaching picture", 1, caption)


def _build_speech_progression_svg() -> str:
    # Real published human brain-to-speech decoding speeds (words per minute)
    pts = [
        ("2017 · Point-and-click", 8, "eLife / Nature"),
        ("2021 · Handwriting BCI", 18, "Nature (Willett)"),
        ("2023 · Speech (Stanford)", 62, "Nature (Willett)"),
        ("2023 · Speech (UCSF)", 78, "Nature (Metzger)"),
        ("Natural conversation", 150, "Human baseline"),
    ]
    W, H = 760, 260
    pad_l, pad_r, pad_t = 195, 76, 38
    plot_w = W - pad_l - pad_r
    row_h = 40
    bars = []
    for i, (label, wpm, src) in enumerate(pts):
        y = pad_t + i * row_h
        bw = (wpm / 160.0) * plot_w
        is_focus = i == 3
        is_base = i == 4
        if is_base:
            rect = f'<rect x="{pad_l}" y="{y}" width="{bw:.1f}" height="22" rx="3" fill="url(#nfResHatch)" stroke="var(--ink)" stroke-width="1.2" stroke-dasharray="4 2" />'
        else:
            fill = "var(--rust)" if is_focus else "var(--ink)"
            rect = f'<rect x="{pad_l}" y="{y}" width="{bw:.1f}" height="22" rx="3" fill="{fill}" />'
        bars.append(
            f'<text x="{pad_l - 10}" y="{y + 15}" text-anchor="end" font-family="var(--font-ui)" font-size="12.5" font-weight="600" fill="var(--ink)">{_e(label)}</text>'
            f'{rect}'
            f'<text x="{pad_l + bw + 8:.1f}" y="{y + 15}" font-family="var(--font-mono)" font-size="12" font-weight="700" fill="{"var(--rust)" if is_focus else "var(--ink)"}">{wpm} WPM</text>'
            f'<text x="{pad_l + bw + 72:.1f}" y="{y + 15}" font-family="var(--font-ui)" font-size="11" fill="var(--mute)">{_e(src)}</text>'
        )

    return (
        f'<figure class="nf-chart-card" aria-label="Published human brain-to-speech speed progression">\n'
        f'  <svg viewBox="0 0 {W} {H}" role="img" aria-label="Human brain-to-speech decoding speeds from 2017 to 2023 compared with natural conversation">\n'
        f'    <defs><pattern id="nfResHatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        f'<line x1="0" y1="0" x2="0" y2="6" stroke="var(--hatch-line)" stroke-width="1.4" /></pattern></defs>\n'
        f'    <text x="16" y="22" font-family="var(--font-mono)" font-size="11.5" letter-spacing="1.1" fill="var(--mute)">HUMAN SPEECH DECODING SPEED IN PUBLISHED TRIALS (WORDS PER MINUTE)</text>\n'
        f'    {"".join(bars)}\n'
        f'  </svg>\n'
        f'  <figcaption class="hk-figplate"><b class="hk-figplate__n">FIG. 2</b>'
        f'<span class="hk-figplate__t">Published human speech decoding jumped nearly 10x in six years (8 to 78 WPM), reaching half the speed of natural conversation (150 WPM).</span>'
        f'<span class="hk-pill hk-label">Public record</span></figcaption>\n'
        f'</figure>'
    )


def _render_sections_html(sections: List[Tuple[str, List[str]]]) -> str:
    out = []
    for head, blocks in sections:
        out.append(f"<h2>{_e(head)}</h2>")
        in_ul = False
        for b in blocks:
            if b.startswith("<li>"):
                if not in_ul:
                    out.append('<ul style="display:grid;gap:8px;padding-left:20px">')
                    in_ul = True
                out.append(b)
            else:
                if in_ul:
                    out.append("</ul>")
                    in_ul = False
                out.append(b)
        if in_ul:
            out.append("</ul>")
    return "\n".join(out)


def main() -> None:
    p1 = CONTENT_RES / "nature-science-nejm-breakthroughs-2026.md"
    p2 = CONTENT_RES / "ieee-neurips-bci-conferences-2026.md"
    p3 = CONTENT_RES / "frontier-gaps-2026-to-2031.md"

    h1_1, tk_1, sec_1, def_1 = _parse_research_md(p1)
    h1_2, tk_2, sec_2, def_2 = _parse_research_md(p2)
    h1_3, tk_3, sec_3, def_3 = _parse_research_md(p3)

    fig1 = _build_research_stack_25d()
    fig2 = _build_speech_progression_svg()

    all_defs = list(dict.fromkeys(def_1 + def_2 + def_3))
    defs_html = "".join(f"<li>{d}</li>" for d in all_defs)

    # 1. Full Sense-to-Silicon House-Kit HTML Landscape Report
    report_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Academic Research, Nature, Science, NEJM &amp; Major Conferences (2026)</title>
<meta name="description" content="Plain-word guide to what Nature, Science, NEJM, The Lancet, IEEE, NeurIPS, CNS, SfN, and BCI Society proved in brain-device research and what seven gaps remain.">
<link rel="stylesheet" href="../sd-kit/house-kit/fonts.css">
<link rel="stylesheet" href="../sd-kit/house-kit/tokens.css">
<link rel="stylesheet" href="../sd-kit/house-kit/components.css">
<link rel="stylesheet" href="../sd-kit/house-kit/drawkit/drawkit.css">
<link rel="stylesheet" href="../sd-kit/house-kit/premium.css">
<style>
  body {{ background: var(--paper); color: var(--ink); font-family: var(--font-read); margin: 0; line-height: 1.62; }}
  header.bar {{ background: var(--bar); color: var(--on-bar); padding: 14px 20px; display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between; }}
  header.bar a {{ color: var(--on-bar); text-decoration: none; font-family: var(--font-ui); font-size: 13.5px; padding: 8px 12px; border: 1px solid var(--bar-line); border-radius: var(--r); min-height: 44px; display: inline-flex; align-items: center; }}
  main {{ max-width: 960px; margin: 0 auto; padding: 28px 18px 72px; }}
  .kicker {{ font-family: var(--font-mono); font-size: 12px; letter-spacing: .08em; text-transform: uppercase; color: var(--rust); font-weight: 700; }}
  h1 {{ font-family: var(--font-display); color: var(--espresso); font-size: clamp(28px, 4vw, 42px); line-height: 1.15; margin: 8px 0 12px; }}
  h2 {{ font-family: var(--font-display); color: var(--espresso); font-size: 22px; margin: 30px 0 10px; border-bottom: 1px solid var(--line); padding-bottom: 6px; }}
  p.lead {{ font-size: 18px; color: var(--mute); margin: 0 0 20px; }}
  .part-banner {{ background: var(--sand); border: 1px solid var(--line); border-left: 4px solid var(--rust); border-radius: var(--r); padding: 16px 18px; margin: 34px 0 14px; }}
  .part-banner h3 {{ margin: 0 0 6px; font-family: var(--font-display); font-size: 21px; color: var(--espresso); }}
  .part-banner p {{ margin: 0; font-size: 15.5px; color: var(--ink); }}
  .nf-hk-figwrap {{ margin: 22px 0 28px; }}
  .nf-hk-figwrap .hk-stage, .nf-hk-figwrap svg.dk {{ overflow: visible; }}
  .nf-chart-card {{ background: var(--card); border: 1px solid var(--line); border-radius: var(--r); padding: 18px 20px; margin: 22px 0 28px; box-shadow: var(--shadow-sheet); }}
  .nf-chart-card svg {{ width: 100%; height: auto; display: block; }}
  @media print {{ header.bar {{ display: none !important; }} body {{ background: #fff; }} }}
</style>
</head>
<body>
<header class="bar">
  <div><strong>NeuroForge</strong> &middot; Academic Journals &amp; Conferences (2026)</div>
  <nav style="display:flex;flex-wrap:wrap;gap:8px" aria-label="Research navigation">
    <a href="../decks/academic-conferences-and-nature-2026.html">8-Slide Conference Deck</a>
    <a href="index.html">All 61 Startup Surveys</a>
    <a href="../course/index.html">6-Lecture Course</a>
    <a href="../index.html">Home</a>
  </nav>
</header>
<main data-ssot="content/research/nature-science-nejm-breakthroughs-2026.md">
  <div class="kicker">PUBLISHED SCIENCE &amp; CONFERENCES · 2021–2026</div>
  <h1>Where Brain-Device Science Actually Stands Across Nature, Science, NEJM, IEEE, and NeurIPS</h1>
  <p class="lead">Human trials now decode 62 to 78 words per minute and restore walking and reading, yet seven stubborn physical, caregiver, and payment walls still separate lab demos from everyday home care.</p>

  <div class="nf-hk-figwrap">{fig1}</div>
  {fig2}

  <div class="part-banner"><h3>Part 1 — {_e(h1_1)}</h3><p>{_md_inline(tk_1)}</p></div>
  {_render_sections_html(sec_1)}

  <div class="part-banner"><h3>Part 2 — {_e(h1_2)}</h3><p>{_md_inline(tk_2)}</p></div>
  {_render_sections_html(sec_2)}

  <div class="part-banner"><h3>Part 3 — {_e(h1_3)}</h3><p>{_md_inline(tk_3)}</p></div>
  {_render_sections_html(sec_3)}

  <h2>What each technical, medical, and regulatory word means in this report</h2>
  <ul style="font-family:var(--font-ui);font-size:14.5px;display:grid;gap:8px;padding-left:20px">{defs_html}</ul>
</main>
</body>
</html>
"""
    (DOCS / "research" / "academic-conferences-and-nature-2026.html").write_text(report_html, encoding="utf-8")

    # 2. Companion 8-Slide House-Kit Conference Deck
    s1_heads = [h for h, _ in sec_1]
    s2_heads = [h for h, _ in sec_2]
    s3_heads = [h for h, _ in sec_3]

    deck_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Academic Research, Nature &amp; Conferences (2026) — 8-Slide Deck</title>
<meta name="description" content="Eight-slide conference deck summarizing Nature, Science, NEJM, IEEE, NeurIPS, CNS, SfN, and BCI Society brain-device breakthroughs and the seven remaining home-care gaps.">
<link rel="stylesheet" href="../sd-kit/house-kit/fonts.css">
<link rel="stylesheet" href="../sd-kit/house-kit/tokens.css">
<link rel="stylesheet" href="../sd-kit/house-kit/components.css">
<link rel="stylesheet" href="../sd-kit/house-kit/drawkit/drawkit.css">
<link rel="stylesheet" href="../sd-kit/house-kit/premium.css">
<link rel="stylesheet" href="../sd-kit/house-kit/deck.css">
<style>.hk-slide .hk-stage, .hk-slide svg.dk {{ overflow: visible; }}</style>
</head>
<body>
<header class="hk-appbar" style="position:sticky;top:0;z-index:40;background:#2a1f19;color:#fbf8f2;padding:10px 18px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between">
  <div style="font:700 14px/1.2 system-ui,sans-serif">NeuroForge &middot; Academic &amp; Nature Research Deck (2026)</div>
  <nav style="display:flex;gap:8px;font:600 13px/1 system-ui,sans-serif">
    <a href="../research/academic-conferences-and-nature-2026.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">Full Report</a>
    <a href="../research/index.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">61 Surveys</a>
    <a href="../index.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">Home</a>
  </nav>
</header>
<main class="hk-deck" data-ssot="content/research/nature-science-nejm-breakthroughs-2026.md">
  <section class="hk-slide hk-slide--title" data-hk-scope data-speaker-note="Open with the core reality: top medical journals proved brain devices work in people, while seven practical walls still keep them out of everyday homes.">
    <p class="hk-kicker">PUBLISHED RESEARCH &amp; CONFERENCES · 2021–2026</p>
    <h1 class="hk-slide__head">What Nature, Science, NEJM, IEEE, and NeurIPS Actually Proved in Brain Devices</h1>
    <p class="hk-slide__lede">A plain-word map of real human breakthroughs, what major engineering conferences are solving today, and the seven hard gaps left before 2031.</p>
    <p class="hk-slide__foot">Press P for presenter notes, timers, and PDF print.</p>
    <p class="hk-slide__plate">01 <span>/ 08</span></p>
  </section>

  <section class="hk-slide" data-hk-scope data-speaker-note="Walk left to right: top journals prove human feasibility, IEEE and NeurIPS fight chip heat and drift, surgical meetings make placement safer, and paid 10-year home care remains hatched and unsolved.">
    <p class="hk-kicker">FROM LAB PAPER TO HOME CARE · 2.5D ARCHITECTURE</p>
    <h2 class="hk-slide__head">Four layers separate a journal cover story from a brain device people use at home</h2>
    <div class="hk-slide__body">{fig1}</div>
    <p class="hk-slide__foot">Drawn with house_drawkit · Single rust focus mark on chip-heat and decoder frontier.</p>
    <p class="hk-slide__plate">02 <span>/ 08</span></p>
  </section>

  <section class="hk-slide" data-hk-scope data-speaker-note="Show the 10x jump in published human speech decoding speed from 8 words per minute in 2017 to 78 words per minute in 2023 Nature papers.">
    <p class="hk-kicker">NATURE &amp; NEJM HUMAN SPEECH TRIALS</p>
    <h2 class="hk-slide__head">{_e(s1_heads[0])}</h2>
    <div class="hk-slide__body">{fig2}</div>
    <p class="hk-slide__foot">Published human clinical trials (2017–2023) vs 150 WPM natural conversation.</p>
    <p class="hk-slide__plate">03 <span>/ 08</span></p>
  </section>

  <section class="hk-slide" data-hk-scope data-speaker-note="Highlight non-penetrating human proofs: vein stents, thin surface sheets, spinal walking bridges, and light-powered eye chips.">
    <p class="hk-kicker">NON-PENETRATING &amp; SENSORY HUMAN TRIALS</p>
    <h2 class="hk-slide__head">{_e(s1_heads[1])}</h2>
    <div class="hk-slide__body" style="display:grid;gap:12px;font-size:15px">
      <div style="background:var(--card);border:1px solid var(--line);border-left:4px solid var(--rust);border-radius:8px;padding:14px"><strong>Sight, walking &amp; drug access:</strong> {_e(s1_heads[2])}</div>
      <div style="background:var(--card);border:1px solid var(--line);border-radius:8px;padding:14px"><strong>What headlines leave out:</strong> {_e(s1_heads[3])}</div>
    </div>
    <p class="hk-slide__foot">Source notes: <code>content/research/nature-science-nejm-breakthroughs-2026.md</code></p>
    <p class="hk-slide__plate">04 <span>/ 08</span></p>
  </section>

  <section class="hk-slide" data-hk-scope data-speaker-note="Explain the IEEE ISSCC chip-heat wall (2 degrees Celsius) and the NeurIPS overnight drift and forgetting problem.">
    <p class="hk-kicker">IEEE ISSCC &amp; NEURIPS FRONTIERS</p>
    <h2 class="hk-slide__head">{_e(s2_heads[0])}</h2>
    <div class="hk-slide__body" style="display:grid;gap:12px;font-size:15px">
      <div style="background:var(--card);border:1px solid var(--line);border-left:4px solid var(--rust);border-radius:8px;padding:14px"><strong>AI decoder frontier (NeurIPS):</strong> {_e(s2_heads[1])}</div>
      <div style="background:var(--card);border:1px solid var(--line);border-radius:8px;padding:14px"><strong>Key takeaway:</strong> {_md_inline(tk_2)}</div>
    </div>
    <p class="hk-slide__foot">Source notes: <code>content/research/ieee-neurips-bci-conferences-2026.md</code></p>
    <p class="hk-slide__plate">05 <span>/ 08</span></p>
  </section>

  <section class="hk-slide" data-hk-scope data-speaker-note="Cover the surgical adoption bar at CNS and non-surgical skull-bone physics at SfN and BCI Society.">
    <p class="hk-kicker">CNS, SFN &amp; BCI SOCIETY REALITY</p>
    <h2 class="hk-slide__head">{_e(s2_heads[2])}</h2>
    <div class="hk-slide__body" style="display:grid;gap:12px;font-size:15px">
      <div style="background:var(--card);border:1px solid var(--line);border-left:4px solid var(--rust);border-radius:8px;padding:14px"><strong>Non-surgical &amp; home setup (SfN / BCI Society):</strong> {_e(s2_heads[3])}</div>
    </div>
    <p class="hk-slide__foot">Surgeons and family caregivers decide real adoption long after papers are published.</p>
    <p class="hk-slide__plate">06 <span>/ 08</span></p>
  </section>

  <section class="hk-slide" data-hk-scope data-speaker-note="Walk through the 7 gaps between a Nature cover story and a safe 10-year home medical device.">
    <p class="hk-kicker">SEVEN GAPS TO HOME CARE · 2026–2031</p>
    <h2 class="hk-slide__head">{_e(s3_heads[0])}</h2>
    <div class="hk-slide__body" style="display:grid;gap:10px;font-size:14.5px">
      <div style="background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px"><strong>Caregivers &amp; safe updates:</strong> {_e(s3_heads[1])}</div>
      <div style="background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px"><strong>Hospital payment &amp; maker survival:</strong> {_e(s3_heads[2])}</div>
    </div>
    <p class="hk-slide__foot">Source notes: <code>content/research/frontier-gaps-2026-to-2031.md</code></p>
    <p class="hk-slide__plate">07 <span>/ 08</span></p>
  </section>

  <section class="hk-slide" data-hk-scope data-speaker-note="Close with an honest 5-year forecast: reliable home typing, clicking, and seizure control by 2031, while memory upload stays fiction.">
    <p class="hk-kicker">HONEST FIVE-YEAR OUTLOOK · 2026–2031</p>
    <h2 class="hk-slide__head">{_e(s3_heads[3])}</h2>
    <div class="hk-slide__body" style="display:grid;gap:12px;font-size:15px">
      <div style="background:var(--card);border:1px solid var(--line);border-left:4px solid var(--rust);border-radius:8px;padding:14px">{_md_inline(tk_3)}</div>
    </div>
    <p class="hk-slide__foot">Read the full report at <code>docs/research/academic-conferences-and-nature-2026.html</code>.</p>
    <p class="hk-slide__plate">08 <span>/ 08</span></p>
  </section>
</main>
<script>document.documentElement.classList.add('hk-js');</script>
<script src="../sd-kit/house-kit/deck.js" defer></script>
</body>
</html>
"""
    (DOCS / "decks" / "academic-conferences-and-nature-2026.html").write_text(deck_html, encoding="utf-8")
    print(json.dumps({"status": "OK", "report": "docs/research/academic-conferences-and-nature-2026.html", "deck": "docs/decks/academic-conferences-and-nature-2026.html"}, indent=2))


if __name__ == "__main__":
    main()
