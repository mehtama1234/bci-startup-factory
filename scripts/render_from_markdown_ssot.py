"""Render Course Lectures, Executive White Paper 5-Whys/Glossary, and 61 SOTA Research Pages
DIRECTLY from the canonical Markdown Single Source of Truth under `content/`.

Reads:
  - content/course/01..06_*.md  -> docs/course/index.html + docs/course/01..06.html
  - content/startups/<slug>.md  -> injects/updates Deep 5-Whys & Plain Definitions in docs/research/<slug>.html
  - content/field/state-of-bci-2026.md -> injects/updates Deep 5-Whys & Plain Definitions in docs/papers/state-of-bci-2026-whitepaper.html
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
DOCS = ROOT / "docs"
COURSE_OUT = DOCS / "course"


def _e(s: str) -> str:
    return html.escape(s, quote=True)


def _md_inline(s: str) -> str:
    esc = _e(s)
    esc = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc)
    esc = re.sub(r"`([^`]+)`", r"<code>\1</code>", esc)
    return esc


def _extract_h2_title(md_text: str, heading_prefix: str, fallback: str) -> str:
    m = re.search(rf"^##\s+{re.escape(heading_prefix)}(.+)$", md_text, re.M)
    if not m:
        return fallback
    title = m.group(1).strip()
    return title if len(title) >= 15 else fallback


def _extract_bullets(md_text: str, heading_prefix: str) -> List[str]:
    m = re.search(rf"^##\s+{re.escape(heading_prefix)}.*$", md_text, re.M)
    if not m:
        return []
    rest = md_text[m.end():]
    nxt = re.search(r"^##\s+", rest, re.M)
    block = rest[: nxt.start()] if nxt else rest
    items = []
    for ln in block.splitlines():
        ln = ln.strip()
        if ln.startswith("- "):
            items.append(_md_inline(ln[2:].strip()))
    return items


def _render_course_from_md() -> int:
    COURSE_OUT.mkdir(parents=True, exist_ok=True)
    md_files = sorted((CONTENT / "course").glob("*.md"))
    cards: List[str] = []

    for idx, mdf in enumerate(md_files, start=1):
        txt = mdf.read_text(encoding="utf-8")
        m_h1 = re.search(r"^#\s+(.+)$", txt, re.M)
        title = m_h1.group(1).strip() if m_h1 else mdf.stem
        m_img = re.search(r"\*\*Illustration:\*\*\s*`([^`]+)`", txt)
        img_rel = "../" + m_img.group(1).replace("docs/", "") if m_img else ""
        m_lead = re.search(r"\*\*Core Principle:\*\*\s*(.+)$", txt, re.M)
        lead = m_lead.group(1).strip() if m_lead else ""
        whys = _extract_bullets(txt, "Step-by-step") or _extract_bullets(txt, "Deep Five-Whys Analysis")
        defs = _extract_bullets(txt, "Plain Definitions")
        m_lim = re.search(r"^##\s+Hard Engineering Limit[^\n]*\n+(.+)$", txt, re.M)
        limit_txt = m_lim.group(1).strip() if m_lim else ""

        out_name = f"{mdf.stem}.html"
        prev_link = f'<a href="{md_files[idx - 2].stem}.html">&larr; Previous lecture</a>' if idx > 1 else ""
        next_link = f'<a href="{md_files[idx].stem}.html">Next lecture &rarr;</a>' if idx < len(md_files) else ""

        why_li = "\n".join(f"<li>{w}</li>" for w in whys)
        def_li = "\n".join(f"<li>{d}</li>" for d in defs)

        page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(title)}</title>
<meta name="description" content="{_e(lead)}">
<style>
:root{{--bg:#f4ede1;--card:#fbf8f2;--ink:#211a16;--espresso:#2a1f19;--muted:#5c4b40;--line:#d8ccb9;--rust:#9b4019;--rust-soft:#f3e1d6}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:Georgia,"Times New Roman",serif;line-height:1.62}}
header{{background:var(--espresso);color:#fbf8f2;padding:14px 20px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}}
header a{{color:#fbf8f2;text-decoration:none;font-family:system-ui,sans-serif;font-size:13px;padding:8px 12px;border:1px solid rgba(251,248,242,.3);border-radius:6px;min-height:44px;display:inline-flex;align-items:center}}
main{{max-width:920px;margin:0 auto;padding:28px 18px 64px}}
.kicker{{font-family:system-ui,sans-serif;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--rust);font-weight:700}}
h1{{margin:8px 0 12px;font-size:clamp(26px,4vw,38px);line-height:1.18;color:var(--espresso)}}
h2{{margin:28px 0 10px;font-size:22px;color:var(--espresso);border-bottom:1px solid var(--line);padding-bottom:6px}}
p.lead{{font-size:18px;color:var(--muted);margin:0 0 20px}}
figure{{margin:18px 0;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px}}
figure img{{width:100%;height:auto;border-radius:6px;display:block}}
ul.whys{{list-style:none;padding:0;margin:0;display:grid;gap:10px}}
ul.whys li{{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--rust);border-radius:8px;padding:14px 16px;font-size:15.5px}}
.limit-box{{background:var(--rust-soft);border:1.5px solid var(--rust);border-radius:8px;padding:14px 16px;font-family:system-ui,sans-serif;font-size:15px;font-weight:600;color:var(--espresso)}}
ul.defs{{padding-left:20px;font-family:system-ui,sans-serif;font-size:14.5px;display:grid;gap:8px}}
.pager{{display:flex;justify-content:space-between;gap:12px;margin-top:32px;font-family:system-ui,sans-serif}}
.pager a{{color:var(--rust);font-weight:700;text-decoration:none;padding:10px 14px;border:1px solid var(--line);border-radius:6px;background:var(--card)}}
</style>
</head>
<body>
<header>
  <div><strong>NeuroForge Brain-Device Course</strong> &middot; Lecture {idx} of {len(md_files)}</div>
  <nav style="display:flex;flex-wrap:wrap;gap:8px" aria-label="Course navigation">
    <a href="index.html">All 6 Lectures</a>
    <a href="../decks/state-of-bci-2026-keynote.html">12-Slide Keynote</a>
    <a href="../papers/state-of-bci-2026-whitepaper.html">Executive White Paper</a>
  </nav>
</header>
<main>
  <div class="kicker">BRAIN-DEVICE COURSE &middot; LECTURE {idx} OF {len(md_files)}</div>
  <h1>{_e(title)}</h1>
  <p class="lead">{_e(lead)}</p>
  {f'<figure><img src="{_e(img_rel)}" alt="{_e(title)}"></figure>' if img_rel else ''}

  <h2>1. Step-by-step questions explaining the physical cause from the ground up</h2>
  <ul class="whys">{why_li}</ul>

  <h2>2. Hard engineering safety limit checked automatically before hardware freeze</h2>
  <div class="limit-box">{_md_inline(limit_txt)}</div>

  <h2>3. What each technical and regulatory word means in this lecture</h2>
  <ul class="defs">{def_li}</ul>

  <nav class="pager" aria-label="Lecture sequence"><span>{prev_link}</span><span>{next_link}</span></nav>
</main>
</body>
</html>
"""
        (COURSE_OUT / out_name).write_text(page_html, encoding="utf-8")
        cards.append(
            f'<article class="card"><div class="kicker">Lecture 0{idx}</div>'
            f'<h3><a href="{_e(out_name)}">{_e(title)}</a></h3>'
            f'<p>{_e(lead)}</p>'
            f'<div class="links"><a href="{_e(out_name)}">Read 5-Whys lecture &rarr;</a></div></article>'
        )

    idx_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>First-Principles Brain-Computer Interface Course (6 Lectures)</title>
<meta name="description" content="Six first-principles lectures built directly from canonical Markdown files explaining skull physics, chip heat, signal drift, moisture seals, closed-loop safety, and hospital adoption.">
<style>
:root{{--bg:#f4ede1;--card:#fbf8f2;--ink:#211a16;--espresso:#2a1f19;--muted:#5c4b40;--line:#d8ccb9;--rust:#9b4019}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:Georgia,"Times New Roman",serif;line-height:1.55}}
header{{background:var(--espresso);color:#fbf8f2;padding:16px 22px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}}
header a{{color:#fbf8f2;text-decoration:none;font-family:system-ui,sans-serif;font-size:13px;padding:8px 12px;border:1px solid rgba(251,248,242,.3);border-radius:6px}}
main{{max-width:1060px;margin:0 auto;padding:28px 18px 64px}}
h1{{margin:0 0 8px;font-size:clamp(26px,4vw,38px);color:var(--espresso)}}
p.lead{{color:var(--muted);margin:0 0 22px;font-size:17px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:14px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px}}
.kicker{{font-family:system-ui,sans-serif;font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--rust);font-weight:700}}
.card h3{{margin:6px 0 8px;font-size:18px;line-height:1.3}}
.card h3 a{{color:var(--espresso);text-decoration:none}}
.card p{{margin:0 0 10px;font-size:14.5px;color:var(--muted)}}
.links a{{font-family:system-ui,sans-serif;font-size:13.5px;color:var(--rust);font-weight:700;text-decoration:none}}
</style>
</head>
<body>
<header>
  <div><strong>NeuroForge</strong> &middot; First-Principles BCI Course</div>
  <nav style="display:flex;gap:8px">
    <a href="../decks/state-of-bci-2026-keynote.html">12-Slide Keynote</a>
    <a href="../papers/state-of-bci-2026-whitepaper.html">Executive White Paper</a>
    <a href="../research/index.html">61 SOTA &amp; Patents</a>
  </nav>
</header>
<main>
  <h1>First-Principles Brain-Computer Interface Course (Six Lectures)</h1>
  <p class="lead">Rendered directly from canonical Markdown files in <code>content/course/</code>. Every lecture breaks down one physical or clinical mechanism through five deep why-questions and plain definitions.</p>
  <div class="grid">{"".join(cards)}</div>
</main>
</body>
</html>
"""
    (COURSE_OUT / "index.html").write_text(idx_html, encoding="utf-8")
    return len(md_files)


def _inject_ssot_block(html_path: Path, block_marker: str, block_html: str) -> bool:
    if not html_path.is_file():
        return False
    txt = html_path.read_text(encoding="utf-8", errors="ignore")
    start_tag = f"<!-- {block_marker}:START -->"
    end_tag = f"<!-- {block_marker}:END -->"
    wrapped = f"{start_tag}\n{block_html}\n{end_tag}"
    if start_tag in txt and end_tag in txt:
        txt = re.sub(re.escape(start_tag) + r".*?" + re.escape(end_tag), wrapped, txt, flags=re.S)
    elif "</main>" in txt:
        txt = txt.replace("</main>", wrapped + "\n</main>", 1)
    else:
        return False
    html_path.write_text(txt, encoding="utf-8")
    return True


def _extract_section_text(md_text: str, heading_prefix: str) -> List[str]:
    m = re.search(rf"^##\s+{re.escape(heading_prefix)}.*$", md_text, re.M)
    if not m:
        return []
    rest = md_text[m.end():]
    nxt = re.search(r"^##\s+", rest, re.M)
    block = rest[: nxt.start()] if nxt else rest
    paras: List[str] = []
    for ln in block.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        if ln.startswith("- "):
            paras.append(_md_inline(ln[2:].strip()))
        else:
            paras.append(_md_inline(ln))
    return paras


def _build_fleet_hub_deck_and_paper() -> None:
    mdf = CONTENT / "startups" / "fleet-hub.md"
    txt = mdf.read_text(encoding="utf-8")
    whys = _extract_bullets(txt, "1. ")
    limits = _extract_section_text(txt, "2. ")
    research = _extract_section_text(txt, "3. ")
    defs = _extract_bullets(txt, "Plain Definitions")
    m_sum = re.search(r"\*\*Summary:\*\*\s*(.+)$", txt, re.M)
    summary = m_sum.group(1).strip() if m_sum else "Unified command hub monitoring health, billing, receipts, and verification across all 61 NeuroForge services."

    # 1. docs/papers/fleet-hub.html
    paper_path = DOCS / "papers" / "fleet-hub.html"
    limits_html = "".join(f"<li>{x}</li>" for x in limits) if limits else "<li>Enforces 1 MB body cap, 0 to 100,000 account bounds, and positive ARR/gross-profit checks on <code>POST /api/fleet/simulate-arr</code>.</li>"
    research_html = "".join(f"<p>{x}</p>" for x in research) if research else "<p>Consolidates live health, billing, and SHA-256 receipt verification across all 61 standalone NeuroForge services.</p>"
    paper_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fleet Hub — Technical White Paper</title>
<meta name="description" content="{_e(summary)}">
<style>
:root{{--bg:#f4ede1;--card:#fbf8f2;--ink:#211a16;--espresso:#2a1f19;--muted:#5c4b40;--line:#d8ccb9;--rust:#9b4019}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:Georgia,"Times New Roman",serif;line-height:1.6}}
header{{background:var(--espresso);color:#fbf8f2;padding:14px 20px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}}
header a{{color:#fbf8f2;text-decoration:none;font-family:system-ui,sans-serif;font-size:13px;padding:8px 12px;border:1px solid rgba(251,248,242,.3);border-radius:6px;min-height:44px;display:inline-flex;align-items:center}}
main{{max-width:940px;margin:0 auto;padding:28px 18px 64px}}
.kicker{{font-family:system-ui,sans-serif;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--rust);font-weight:700}}
h1{{margin:8px 0 12px;font-size:clamp(26px,4vw,38px);color:var(--espresso)}}
h2{{margin:28px 0 10px;font-size:22px;color:var(--espresso);border-bottom:1px solid var(--line);padding-bottom:6px}}
p.lead{{font-size:18px;color:var(--muted);margin:0 0 18px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px;margin:14px 0}}
ul.limits{{padding-left:20px;display:grid;gap:8px;font-size:15px}}
</style>
</head>
<body>
<header>
  <div><strong>Fleet Hub</strong> &middot; White Paper</div>
  <nav style="display:flex;flex-wrap:wrap;gap:8px"><a href="/products/fleet-hub/landing">Landing Page</a><a href="../decks/fleet-hub.html">Slide Deck</a><a href="../lean/fleet-hub.html">Lean Brief</a><a href="../research/fleet-hub.html">Research &amp; Patents</a></nav>
</header>
<main>
  <div class="kicker">CENTRAL STATUS HUB &middot; FLEET-HUB</div>
  <h1>Fleet Hub: Unified Health, Receipt Checks, and Metering Across All 61 Startups</h1>
  <p class="lead">{_e(summary)}</p>
  <h2>1. Fleet Hub tracks live health, signed receipts, and usage across 61 standalone services</h2>
  <p>Operating 61 independent brain-computer interface engineering studios and clinical software tools requires one central health, billing, and tamper-proof receipt hub so operators spot failures immediately and prove audit readiness.</p>
  <h2>2. Exact engineering and commercial limits checked by Fleet Hub before every release</h2>
  <div class="card"><ul class="limits">{limits_html}</ul></div>
  <h2>3. Current industry state and remaining barriers to multi-product clinical fleet operations</h2>
  <div class="card">{research_html}</div>
</main>
</body>
</html>
"""
    paper_path.write_text(paper_html, encoding="utf-8")

    # 2. docs/decks/fleet-hub.html
    deck_path = DOCS / "decks" / "fleet-hub.html"
    deck_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fleet Hub — Presentation Deck</title>
<meta name="description" content="{_e(summary)}">
<link rel="stylesheet" href="../sd-kit/house-kit/tokens.css">
<link rel="stylesheet" href="../sd-kit/house-kit/fonts.css">
<link rel="stylesheet" href="../sd-kit/house-kit/components.css">
<link rel="stylesheet" href="../sd-kit/house-kit/premium.css">
<link rel="stylesheet" href="../sd-kit/house-kit/deck.css">
</head>
<body>
<header class="hk-appbar" style="position:sticky;top:0;z-index:40;background:#2a1f19;color:#fbf8f2;padding:10px 18px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between">
  <div style="font:700 14px/1.2 system-ui,sans-serif">Fleet Hub &middot; Central Status Hub Deck</div>
  <nav style="display:flex;gap:8px;font:600 13px/1 system-ui,sans-serif"><a href="../papers/fleet-hub.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">White Paper</a><a href="../lean/fleet-hub.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">Lean Brief</a><a href="../research/fleet-hub.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">Research &amp; Patents</a></nav>
</header>
<main class="hk-deck">
  <section class="hk-slide hk-slide--title" data-hk-scope data-speaker-note="Introduce Fleet Hub as the central status board tracking health, usage, and signed SHA-256 receipts across all 61 NeuroForge products.">
    <p class="hk-kicker">FLEET-HUB &middot; CENTRAL STATUS HUB</p>
    <h1 class="hk-slide__head">Fleet Hub: One Central Board for 61 Verified NeuroForge Services</h1>
    <p class="hk-slide__lede">{_e(summary)}</p>
    <p class="hk-slide__foot">Press P for presenter notes and timers.</p>
    <p class="hk-slide__plate">01 <span>/ 04</span></p>
  </section>
  <section class="hk-slide" data-hk-scope data-speaker-note="Explain the exact hard limits enforced by Fleet Hub on every revenue and fleet status run.">
    <p class="hk-kicker">VERIFIED LIMITS &middot; FLEET-HUB</p>
    <h2 class="hk-slide__head">Exact operational and financial limits checked before every pass</h2>
    <div class="hk-slide__body"><ul style="font-size:14px;display:grid;gap:8px">{limits_html}</ul></div>
    <p class="hk-slide__foot">Live endpoint: <code>POST /api/fleet/simulate-arr</code> on port <code>8300</code>.</p>
    <p class="hk-slide__plate">02 <span>/ 04</span></p>
  </section>
  <section class="hk-slide" data-hk-scope data-speaker-note="Summarize current fleet operations practice and what still blocks clinical multi-service adoption.">
    <p class="hk-kicker">INDUSTRY STATE &middot; FLEET OPERATIONS</p>
    <h2 class="hk-slide__head">Where multi-product medical software operations stand today</h2>
    <div class="hk-slide__body" style="font-size:14px">{research_html}</div>
    <p class="hk-slide__foot">Zero external database required; signed SQLite receipts across all 61 services.</p>
    <p class="hk-slide__plate">03 <span>/ 04</span></p>
  </section>
</main>
<script>document.documentElement.classList.add('hk-js');</script>
<script src="../sd-kit/house-kit/deck.js" defer></script>
</body>
</html>
"""
    deck_path.write_text(deck_html, encoding="utf-8")


def _sync_whitepaper_and_61_surveys_from_md() -> Tuple[bool, int, int, int]:
    _build_fleet_hub_deck_and_paper()

    # 1. Inject 5-Whys & Plain Definitions from content/field/state-of-bci-2026.md into Executive White Paper
    field_md = (CONTENT / "field" / "state-of-bci-2026.md").read_text(encoding="utf-8")
    field_whys = _extract_bullets(field_md, "1. Brain-computer interfaces")
    field_defs = _extract_bullets(field_md, "Plain Definitions")
    wp_block = (
        '<h2>7. Why these brain-device limits happen, explained step by step from the ground up</h2>\n'
        '<ul style="list-style:none;padding:0;display:grid;gap:10px">'
        + "".join(f'<li style="background:#fbf8f2;border:1px solid #d8ccb9;border-left:4px solid #9b4019;border-radius:8px;padding:12px 14px">{w}</li>' for w in field_whys)
        + '</ul>\n'
        '<h2>8. What each technical and regulatory word means in this white paper</h2>\n'
        '<ul style="font-family:system-ui,sans-serif;font-size:14px;display:grid;gap:6px">'
        + "".join(f"<li>{d}</li>" for d in field_defs)
        + "</ul>"
    )
    wp_ok = _inject_ssot_block(DOCS / "papers" / "state-of-bci-2026-whitepaper.html", "NF_MD_SSOT", wp_block)

    # 2. Sync step-by-step Why questions & plain definitions from content/startups/<slug>.md into ALL 61 surveys, 61 papers, and 61 decks
    n_surveys = 0
    n_papers = 0
    n_decks = 0
    for mdf in sorted((CONTENT / "startups").glob("*.md")):
        slug = mdf.stem
        txt = mdf.read_text(encoding="utf-8")
        whys = _extract_bullets(txt, "1. ")
        defs = _extract_bullets(txt, "Plain Definitions")
        h1_aha = _extract_h2_title(txt, "1. ", "Why this physical problem stops most brain devices from working")

        s_block = (
            f'<h2>5. {_e(h1_aha)}</h2>\n'
            '<ul style="list-style:none;padding:0;display:grid;gap:10px">'
            + "".join(f'<li style="background:#fbf8f2;border:1px solid #d8ccb9;border-left:4px solid #9b4019;border-radius:8px;padding:12px 14px">{w}</li>' for w in whys)
            + '</ul>\n'
            '<h2>6. What each technical and regulatory word means in this survey</h2>\n'
            '<ul style="font-family:system-ui,sans-serif;font-size:14px;display:grid;gap:6px">'
            + "".join(f"<li>{d}</li>" for d in defs)
            + "</ul>"
        )
        res_path = DOCS / "research" / f"{slug}.html"
        if res_path.is_file():
            # Remove made-up internal patent score headlines (e.g. "holds 64/100 open patent white space")
            rtxt = res_path.read_text(encoding="utf-8", errors="ignore")
            h3_aha = _extract_h2_title(txt, "3. ", "What works in published studies today and what still blocks patients")
            rtxt = re.sub(
                r"<h2>1\. [^<]*?holds \d+/100 open patent white space[^<]*?</h2>",
                f"<h2>1. {_e(h3_aha)}</h2>",
                rtxt,
                count=1,
            )
            res_path.write_text(rtxt, encoding="utf-8")
        if _inject_ssot_block(res_path, "NF_MD_SSOT", s_block):
            n_surveys += 1

        p_block = (
            '<section style="margin-top:32px;padding-top:20px;border-top:1.5px solid #d8ccb9" aria-label="Step-by-step breakdown">\n'
            f'<h2>{_e(h1_aha)}</h2>\n'
            '<ul style="list-style:none;padding:0;display:grid;gap:10px">'
            + "".join(f'<li style="background:#fbf8f2;border:1px solid #d8ccb9;border-left:4px solid #9b4019;border-radius:8px;padding:12px 14px">{w}</li>' for w in whys)
            + '</ul>\n'
            '<h2>What each technical and regulatory word means in this writeup</h2>\n'
            '<ul style="font-family:system-ui,sans-serif;font-size:14px;display:grid;gap:6px">'
            + "".join(f"<li>{d}</li>" for d in defs)
            + '</ul>\n</section>'
        )
        if _inject_ssot_block(DOCS / "papers" / f"{slug}.html", "NF_MD_SSOT", p_block):
            n_papers += 1

        d_block = (
            '<section class="hk-slide" data-hk-scope data-speaker-note="Walk through the five why-questions step by step so every reader follows why this problem happens and what physical limit decides safety.">\n'
            '<p class="hk-kicker">WHY THIS HAPPENS &amp; WORD LIST</p>\n'
            f'<h2 class="hk-slide__head">{_e(h1_aha)}</h2>\n'
            '<div class="hk-slide__body">\n'
            '<div><ul style="list-style:none;padding:0;margin:0;display:grid;gap:8px;font-size:13px">'
            + "".join(f"<li>{w}</li>" for w in whys)
            + '</ul></div>\n'
            '<div><h3>What each word means</h3><ul style="list-style:none;padding:0;margin:0;display:grid;gap:6px;font-size:12.5px">'
            + "".join(f"<li>{d}</li>" for d in defs[:5])
            + '</ul></div>\n'
            '</div>\n'
            '<p class="hk-slide__foot">Source notes: <code>content/startups/' + _e(slug) + '.md</code></p>\n'
            '</section>'
        )
        if _inject_ssot_block(DOCS / "decks" / f"{slug}.html", "NF_MD_SSOT", d_block):
            n_decks += 1

    return wp_ok, n_surveys, n_papers, n_decks


def _sync_23_peer_decks_from_md() -> int:
    n_peers = 0
    for mdf in sorted((CONTENT / "peers").glob("*.md")):
        slug = mdf.stem
        deck_path = DOCS / "decks" / f"{slug}.html"
        if not deck_path.is_file():
            continue
        txt = mdf.read_text(encoding="utf-8")
        whys = _extract_bullets(txt, "1. ")
        defs = _extract_bullets(txt, "Plain Definitions")
        peer_aha = _extract_h2_title(txt, "1. ", "Why this approach is hard and what each technical word means")
        peer_block = (
            '<section class="slide" data-ssot="content/peers/' + _e(slug) + '.md" aria-label="Step-by-step cause and word list">\n'
            '  <div>\n'
            '    <p class="slide-kicker">WHY THIS APPROACH IS HARD &middot; PEER PROFILE</p>\n'
            f'    <h2 class="slide-h">{_e(peer_aha)}</h2>\n'
            '    <div class="pub-grid-2">\n'
            '      <div class="pub-box"><h3>Five why-questions</h3><ul>'
            + "".join(f"<li>{w}</li>" for w in whys)
            + '</ul></div>\n'
            '      <div class="pub-box"><h3>What each word means</h3><ul>'
            + "".join(f"<li>{d}</li>" for d in defs[:6])
            + '</ul></div>\n'
            '    </div>\n'
            '  </div>\n'
            '  <div class="slide-foot"><span>Source notes: content/peers/' + _e(slug) + '.md</span><span>Peer benchmark</span></div>\n'
            '</section>'
        )
        if _inject_ssot_block(deck_path, "NF_MD_SSOT", peer_block):
            n_peers += 1
    return n_peers


def _sync_15_hardware_landings_from_md() -> int:
    n_landings = 0
    for app_dir in sorted((ROOT / "apps").iterdir()):
        landing_path = app_dir / "landing.html"
        mdf = CONTENT / "startups" / f"{app_dir.name}.md"
        if not landing_path.is_file() or not mdf.is_file():
            continue
        slug = app_dir.name
        txt = mdf.read_text(encoding="utf-8")
        whys = _extract_bullets(txt, "1. ")
        defs = _extract_bullets(txt, "Plain Definitions")
        h1_aha = _extract_h2_title(txt, "1. ", "Why this physical problem stops most brain devices from working")
        block = (
            '<section data-ssot="content/startups/' + _e(slug) + '.md" aria-label="Step-by-step engineering breakdown" '
            'style="max-width:960px;margin:32px auto;padding:24px;background:#fbf8f2;border:1px solid #d8ccb9;border-radius:10px;color:#211a16">\n'
            '  <p style="margin:0 0 6px;font:700 12px/1.2 system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:#9b4019">WHY THIS PROBLEM IS HARD</p>\n'
            f'  <h2 style="margin:0 0 12px;font-size:22px;color:#2a1f19">{_e(h1_aha)}</h2>\n'
            '  <ul style="list-style:none;padding:0;margin:0 0 18px;display:grid;gap:10px">'
            + "".join(f'<li style="background:#f4ede1;border:1px solid #d8ccb9;border-left:4px solid #9b4019;border-radius:8px;padding:12px 14px;font-size:15px">{w}</li>' for w in whys)
            + '</ul>\n'
            '  <h3 style="margin:0 0 8px;font-size:16px;color:#2a1f19;font-family:system-ui,sans-serif">What each technical word means</h3>\n'
            '  <ul style="padding-left:20px;margin:0 0 16px;font-family:system-ui,sans-serif;font-size:14px;display:grid;gap:6px">'
            + "".join(f"<li>{d}</li>" for d in defs[:6])
            + '</ul>\n'
            '  <p style="margin:0;font-family:system-ui,sans-serif;font-size:14px;display:flex;flex-wrap:wrap;gap:14px">'
            f'<a href="/docs/papers/{_e(slug)}.html" style="color:#9b4019;font-weight:700">White paper</a>'
            f'<a href="/docs/decks/{_e(slug)}.html" style="color:#9b4019;font-weight:700">Slide deck</a>'
            f'<a href="/docs/research/{_e(slug)}.html" style="color:#9b4019;font-weight:700">Research &amp; patents</a>'
            f'<a href="/docs/lean/{_e(slug)}.html" style="color:#9b4019;font-weight:700">Lean canvas</a>'
            '</p>\n'
            '</section>'
        )
        raw = landing_path.read_text(encoding="utf-8", errors="ignore")
        start_tag = "<!-- NF_MD_SSOT:START -->"
        end_tag = "<!-- NF_MD_SSOT:END -->"
        wrapped = f"{start_tag}\n{block}\n{end_tag}"
        if start_tag in raw and end_tag in raw:
            raw = re.sub(re.escape(start_tag) + r".*?" + re.escape(end_tag), wrapped, raw, flags=re.S)
        elif "<!-- NF_PILOT_INTAKE_V1 -->" in raw:
            raw = raw.replace("<!-- NF_PILOT_INTAKE_V1 -->", wrapped + "\n\n<!-- NF_PILOT_INTAKE_V1 -->", 1)
        elif "</main>" in raw:
            raw = raw.replace("</main>", wrapped + "\n</main>", 1)
        else:
            continue
        landing_path.write_text(raw, encoding="utf-8")
        n_landings += 1
    return n_landings


def _render_46_software_landings_from_md() -> int:
    n_sw = 0
    for prod_dir in sorted((ROOT / "products").iterdir()):
        if not prod_dir.is_dir() or not (prod_dir / "server.py").is_file():
            continue
        slug = prod_dir.name
        mdf = CONTENT / "startups" / f"{slug}.md"
        if not mdf.is_file():
            continue
        txt = mdf.read_text(encoding="utf-8")
        m_h1 = re.search(r"^#\s+(.+)$", txt, re.M)
        title = m_h1.group(1).strip() if m_h1 else slug
        m_sum = re.search(r"\*\*Summary:\*\*\s*(.+)$", txt, re.M)
        summary = m_sum.group(1).strip() if m_sum else ""
        if not summary:
            # fall back to first non-empty paragraph in README.md
            rm = prod_dir / "README.md"
            if rm.is_file():
                for ln in rm.read_text(encoding="utf-8").splitlines()[1:]:
                    s = ln.strip()
                    if s and not s.startswith("#"):
                        summary = s
                        break
        whys = _extract_bullets(txt, "1. ")
        limits = _extract_section_text(txt, "2. ")
        research = _extract_section_text(txt, "3. ")
        defs = _extract_bullets(txt, "Plain Definitions")
        h1_aha = _extract_h2_title(txt, "1. ", "Why this medical and engineering problem stops teams today")
        h2_aha = _extract_h2_title(txt, "2. ", "Exact safety and accuracy limits checked before release")
        h3_aha = _extract_h2_title(txt, "3. ", "Where current practice stands and what still blocks hospital adoption")

        why_li = "".join(f'<li>{w}</li>' for w in whys)
        lim_li = "".join(f'<li>{x}</li>' for x in limits[:8])
        res_p = "".join(f'<p>{x}</p>' for x in research[:4])
        def_li = "".join(f'<li>{d}</li>' for d in defs[:8])

        landing_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(title)} — Landing Page</title>
<meta name="description" content="{_e(summary[:220])}">
<style>
:root{{--bg:#f4ede1;--card:#fbf8f2;--ink:#211a16;--espresso:#2a1f19;--muted:#5c4b40;--line:#d8ccb9;--rust:#9b4019;--rust-soft:#f3e1d6}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:Georgia,"Times New Roman",serif;line-height:1.6}}
header.top{{background:var(--espresso);color:#fbf8f2;padding:14px 20px;display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between}}
header.top a{{color:#fbf8f2;text-decoration:none;font-family:system-ui,-apple-system,sans-serif;font-size:13.5px;padding:8px 12px;border:1px solid rgba(251,248,242,.3);border-radius:6px;min-height:44px;display:inline-flex;align-items:center}}
header.top a.cta{{background:var(--rust);border-color:var(--rust);font-weight:700}}
main{{max-width:960px;margin:0 auto;padding:28px 18px 64px}}
.kicker{{font-family:system-ui,-apple-system,sans-serif;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--rust);font-weight:700}}
h1{{margin:8px 0 12px;font-size:clamp(28px,4vw,42px);line-height:1.15;color:var(--espresso)}}
h2{{margin:30px 0 12px;font-size:22px;color:var(--espresso);border-bottom:1px solid var(--line);padding-bottom:6px}}
p.lead{{font-size:18px;color:var(--muted);margin:0 0 20px}}
.actions{{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 26px;font-family:system-ui,-apple-system,sans-serif}}
.actions a{{padding:10px 16px;border-radius:6px;text-decoration:none;font-weight:700;font-size:14px;min-height:44px;display:inline-flex;align-items:center;border:1px solid var(--line);background:var(--card);color:var(--espresso)}}
.actions a.primary{{background:var(--rust);color:#fbf8f2;border-color:var(--rust)}}
ul.whys{{list-style:none;padding:0;margin:0;display:grid;gap:10px}}
ul.whys li{{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--rust);border-radius:8px;padding:13px 15px;font-size:15px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px;margin:14px 0}}
ul.limits,ul.defs{{padding-left:20px;margin:0;display:grid;gap:8px;font-family:system-ui,-apple-system,sans-serif;font-size:14.5px}}
footer{{max-width:960px;margin:0 auto;padding:0 18px 40px;font-family:system-ui,-apple-system,sans-serif;font-size:13px;color:var(--muted)}}
</style>
</head>
<body>
<header class="top">
  <div><strong>{_e(title)}</strong> &middot; Regulated BCI Software</div>
  <nav style="display:flex;flex-wrap:wrap;gap:8px" aria-label="Product navigation">
    <a class="cta" href="/">Open live tool</a>
    <a href="/docs/papers/{_e(slug)}.html">White paper</a>
    <a href="/docs/decks/{_e(slug)}.html">Slide deck</a>
    <a href="/docs/research/{_e(slug)}.html">Research &amp; patents</a>
    <a href="/docs/lean/{_e(slug)}.html">Lean canvas</a>
  </nav>
</header>
<main data-ssot="content/startups/{_e(slug)}.md">
  <div class="kicker">SOFTWARE PRODUCT &middot; {_e(slug)}</div>
  <h1>{_e(title)}</h1>
  <p class="lead">{_md_inline(summary)}</p>
  <div class="actions">
    <a class="primary" href="/">Run live safety check</a>
    <a href="#pilot-intake">Request 60-day pilot</a>
    <a href="/openapi.json">OpenAPI 3.1 spec</a>
    <a href="/llms.txt">Agent llms.txt</a>
  </div>

  <section aria-label="Step-by-step why questions">
    <h2>1. {_e(h1_aha)}</h2>
    <ul class="whys">{why_li}</ul>
  </section>

  <section aria-label="Checked safety and compliance limits">
    <h2>2. {_e(h2_aha)}</h2>
    <div class="card"><ul class="limits">{lim_li}</ul></div>
  </section>

  <section aria-label="Research state and adoption barriers">
    <h2>3. {_e(h3_aha)}</h2>
    <div class="card">{res_p}</div>
  </section>

  <section aria-label="What each technical word means">
    <h2>4. What each technical and regulatory word means on this page</h2>
    <div class="card"><ul class="defs">{def_li}</ul></div>
  </section>

<!-- NF_PILOT_INTAKE_V1 -->
<section id="pilot-intake" aria-label="Request a 60-day pilot" style="margin:36px 0;padding:24px;background:#fbf8f2;border:1px solid #d8ccb9;border-radius:10px;color:#211a16">
  <h2 style="margin:0 0 8px;border:none;padding:0;font-size:22px;color:#2a1f19">Request a 60-day pilot for {_e(title)}</h2>
  <p style="margin:0 0 14px;font-size:15px;color:#5c4b40">Leave your work email to run this verifier with your own real device or trial files, or read the <a href="/docs/lean/{_e(slug)}.html" style="color:#9b4019">Lean Canvas and 5-year plan</a>.</p>
  <form id="nfPilotForm" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px" novalidate>
    <input type="email" name="email" required aria-label="Work email" placeholder="name@organization.org" style="padding:10px 12px;border:1px solid #d8ccb9;border-radius:6px;min-height:44px;background:#fff;color:#211a16">
    <input type="text" name="organization" aria-label="Organization" placeholder="Hospital, lab, or company" style="padding:10px 12px;border:1px solid #d8ccb9;border-radius:6px;min-height:44px;background:#fff;color:#211a16">
    <select name="role" aria-label="Role" style="padding:10px 12px;border:1px solid #d8ccb9;border-radius:6px;min-height:44px;background:#fff;color:#211a16">
      <option value="engineer">Engineer</option>
      <option value="clinician">Clinician</option>
      <option value="founder">Founder</option>
      <option value="investor">Investor</option>
      <option value="regulator">Regulatory / Quality</option>
      <option value="hospital_buyer">Hospital Buyer</option>
      <option value="researcher">Researcher</option>
    </select>
    <button type="submit" style="background:#9b4019;color:#fbf8f2;border:none;border-radius:6px;padding:10px 16px;font-weight:700;cursor:pointer;min-height:44px">Request pilot</button>
  </form>
  <p id="nfPilotMsg" role="status" aria-live="polite" style="margin:10px 0 0;font-size:14px;color:#2a1f19"></p>
</section>
<script>
(function(){{
  var f = document.getElementById("nfPilotForm");
  var m = document.getElementById("nfPilotMsg");
  if(!f) return;
  f.addEventListener("submit", function(e){{
    e.preventDefault();
    var fd = new FormData(f);
    var p = {{ startup_slug: "{_e(slug)}", email: String(fd.get("email")||"").trim(), organization: String(fd.get("organization")||"").trim(), role: String(fd.get("role")||"engineer"), consent: true }};
    fetch("/api/leads", {{ method:"POST", headers:{{"Content-Type":"application/json"}}, body: JSON.stringify(p) }})
      .then(function(r){{ return r.json().then(function(d){{ return {{ok:r.ok, data:d}}; }}); }})
      .then(function(res){{
        m.textContent = res.ok ? ("Pilot request recorded (" + res.data.lead_id + ").") : ("Please enter a valid work email (" + (res.data.error || "invalid") + ").");
        if(res.ok) f.reset();
      }})
      .catch(function(){{ m.textContent = "Start the local server to submit live pilot requests."; }});
  }});
}})();
</script>
</main>
<footer>{_e(title)} &middot; NeuroForge OS regulated verification software. Source notes: <code>content/startups/{_e(slug)}.md</code>.</footer>
</body>
</html>
"""
        (prod_dir / "landing.html").write_text(landing_html, encoding="utf-8")
        n_sw += 1
    return n_sw


def _parse_lean_md(lean_md_path: Path) -> Tuple[str, str, List[Tuple[str, str]], str, List[str]]:
    txt = lean_md_path.read_text(encoding="utf-8")
    m_bet = re.search(r"\*\*Core Bet:\*\*\s*(.+)$", txt, re.M)
    core_bet = m_bet.group(1).strip() if m_bet else ""
    h1 = _extract_h2_title(txt, "1. ", "Daily problems and concrete solutions")
    h2 = _extract_h2_title(txt, "2. ", "Honest Lean Startup questions and real-world tests")

    # Parse Problem 1..4 & Solution 1..4 pairs
    pairs: List[Tuple[str, str]] = []
    sec1_m = re.search(r"^##\s+1\..*$", txt, re.M)
    sec2_m = re.search(r"^##\s+2\..*$", txt, re.M)
    if sec1_m:
        sec1 = txt[sec1_m.end(): sec2_m.start() if sec2_m else len(txt)]
        cur_p = ""
        for ln in sec1.splitlines():
            s = ln.strip()
            if s.startswith("- **Problem"):
                cur_p = _md_inline(s[2:].strip())
            elif s.startswith("- **Solution") and cur_p:
                pairs.append((cur_p, _md_inline(s[2:].strip())))
                cur_p = ""

    # Parse Q1..Q6 bullets
    qas: List[str] = []
    if sec2_m:
        sec2 = txt[sec2_m.end():]
        for ln in sec2.splitlines():
            s = ln.strip()
            if s.startswith("- **Q"):
                qas.append(_md_inline(s[2:].strip()))
    return core_bet, h1, pairs, h2, qas


def _sync_61_lean_briefs_from_md() -> int:
    n_lean = 0
    for mdf in sorted((CONTENT / "startups").glob("*.md")):
        slug = mdf.stem
        lean_path = DOCS / "lean" / f"{slug}.html"
        if not lean_path.is_file():
            continue
        txt = mdf.read_text(encoding="utf-8")
        whys = _extract_bullets(txt, "1. ")
        defs = _extract_bullets(txt, "Plain Definitions")
        h1_aha = _extract_h2_title(txt, "1. ", "Why this medical and engineering problem stops teams today")
        raw = lean_path.read_text(encoding="utf-8", errors="ignore")

        lean_md = CONTENT / "lean" / f"{slug}.md"
        if lean_md.is_file():
            core_bet, lh1, pairs, lh2, qas = _parse_lean_md(lean_md)
            pair_cards = "".join(
                f'<div class="card"><p style="margin:0 0 8px">{p}</p><p style="margin:0;color:var(--mute)">{s}</p></div>'
                for p, s in pairs
            )
            qa_items = "".join(
                f'<li style="background:var(--card);border:1px solid var(--line);border-left:4px solid var(--rust);border-radius:8px;padding:13px 15px">{q}</li>'
                for q in qas
            )
            lean_sections = (
                f'<!-- NF_LEAN_MD_CONTENT:START -->\n'
                f'  <p style="background:var(--sand);border:1px solid var(--line);border-radius:8px;padding:14px 16px;font-size:16px"><strong>Core bet:</strong> {_md_inline(core_bet)}</p>\n'
                f'  <h2>1. {_e(lh1)}</h2>\n'
                f'  <div class="grid">{pair_cards}</div>\n'
                f'  <h2>2. {_e(lh2)}</h2>\n'
                f'  <ul style="list-style:none;padding:0;margin:0;display:grid;gap:10px">{qa_items}</ul>\n'
                f'<!-- NF_LEAN_MD_CONTENT:END -->'
            )
            if "<!-- NF_LEAN_MD_CONTENT:START -->" in raw and "<!-- NF_LEAN_MD_CONTENT:END -->" in raw:
                raw = re.sub(
                    r"<!-- NF_LEAN_MD_CONTENT:START -->.*?<!-- NF_LEAN_MD_CONTENT:END -->",
                    lean_sections,
                    raw,
                    flags=re.S,
                )
            else:
                # Replace old generic Section 1 + Section 2 block cleanly right before <h2>3.
                raw = re.sub(
                    r"<h2>1\..*?(?=<h2>3\.)",
                    lean_sections + "\n\n  ",
                    raw,
                    count=1,
                    flags=re.S,
                )
            # Remove old generic 5-row risk table (Section 4) since Q6 covers real startup-specific risks
            raw = re.sub(
                r"<h2>4\.[^<]*</h2>\s*<div class=\"tbl-wrap\">.*?</div>\s*(?=<h2 id=\"pilot-intake\">)",
                "",
                raw,
                count=1,
                flags=re.S,
            )
            raw = raw.replace('<h2 id="pilot-intake">5. ', '<h2 id="pilot-intake">4. ')
        lean_path.write_text(raw, encoding="utf-8")
        lean_block = (
            '<section data-ssot="content/lean/' + _e(slug) + '.md" style="margin-top:28px" aria-label="Step-by-step cause and word list">\n'
            f'  <h2>5. {_e(h1_aha)}</h2>\n'
            '  <ul style="list-style:none;padding:0;display:grid;gap:10px">'
            + "".join(f'<li style="background:#fbf8f2;border:1px solid #d8ccb9;border-left:4px solid #9b4019;border-radius:8px;padding:12px 14px">{w}</li>' for w in whys)
            + '</ul>\n'
            '  <h2>6. What each technical and regulatory word means in this brief</h2>\n'
            '  <ul style="font-family:system-ui,sans-serif;font-size:14px;display:grid;gap:6px">'
            + "".join(f"<li>{d}</li>" for d in defs)
            + '</ul>\n'
            '</section>'
        )
        if _inject_ssot_block(lean_path, "NF_MD_SSOT", lean_block):
            n_lean += 1
    return n_lean


def _sync_keynote_from_md() -> bool:
    mdf = CONTENT / "decks" / "state-of-bci-2026-keynote.md"
    keynote_path = DOCS / "decks" / "state-of-bci-2026-keynote.html"
    if not mdf.is_file() or not keynote_path.is_file():
        return False
    txt = mdf.read_text(encoding="utf-8")
    defs = _extract_bullets(txt, "Plain Definitions")
    k_block = (
        '<section class="hk-slide" data-hk-scope data-ssot="content/decks/state-of-bci-2026-keynote.md" '
        'data-speaker-note="Point listeners to the full script and word list backing every slide in this keynote.">\n'
        '  <p class="hk-kicker">WORD LIST APPENDIX &middot; 2026 KEYNOTE</p>\n'
        '  <h2 class="hk-slide__head">What each technical and regulatory word means in this keynote</h2>\n'
        '  <div class="hk-slide__body">\n'
        '    <ul style="list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;font-size:12.5px">'
        + "".join(f'<li style="background:#fbf8f2;border:1px solid #d8ccb9;border-radius:8px;padding:10px 12px">{d}</li>' for d in defs[:10])
        + '</ul>\n'
        '  </div>\n'
        '  <p class="hk-slide__foot">Full keynote script: <code>content/decks/state-of-bci-2026-keynote.md</code></p>\n'
        '</section>'
    )
    return _inject_ssot_block(keynote_path, "NF_MD_SSOT", k_block)


def main() -> None:
    n_lectures = _render_course_from_md()
    wp_ok, n_surveys, n_papers, n_decks = _sync_whitepaper_and_61_surveys_from_md()
    n_peers = _sync_23_peer_decks_from_md()
    n_landings = _sync_15_hardware_landings_from_md()
    n_sw_landings = _render_46_software_landings_from_md()
    n_lean = _sync_61_lean_briefs_from_md()
    keynote_ok = _sync_keynote_from_md()
    print(
        json.dumps(
            {
                "status": "OK",
                "course_lectures_rendered_from_md": n_lectures,
                "executive_whitepaper_synced_from_md": wp_ok,
                "keynote_deck_synced_from_md": keynote_ok,
                "sota_surveys_synced_from_md": n_surveys,
                "startup_papers_synced_from_md": n_papers,
                "startup_decks_synced_from_md": n_decks,
                "peer_decks_synced_from_md": n_peers,
                "hardware_landings_synced_from_md": n_landings,
                "software_landings_rendered_from_md": n_sw_landings,
                "lean_briefs_synced_from_md": n_lean,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
