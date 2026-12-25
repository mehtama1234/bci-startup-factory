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
        whys = _extract_bullets(txt, "Deep Five-Whys Analysis")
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
  <div><strong>NeuroForge First-Principles Course</strong> &middot; Lecture {idx} of {len(md_files)}</div>
  <nav style="display:flex;flex-wrap:wrap;gap:8px" aria-label="Course navigation">
    <a href="index.html">All 6 Lectures</a>
    <a href="../decks/state-of-bci-2026-keynote.html">12-Slide Keynote</a>
    <a href="../papers/state-of-bci-2026-whitepaper.html">Executive White Paper</a>
  </nav>
</header>
<main>
  <div class="kicker">FIRST-PRINCIPLES COURSE &middot; SOURCE: content/course/{_e(mdf.name)}</div>
  <h1>{_e(title)}</h1>
  <p class="lead">{_e(lead)}</p>
  {f'<figure><img src="{_e(img_rel)}" alt="{_e(title)}"></figure>' if img_rel else ''}

  <h2>1. Deep five-whys breakdown explains the exact physical cause from scratch</h2>
  <ul class="whys">{why_li}</ul>

  <h2>2. Hard engineering safety limit verified automatically before hardware freeze</h2>
  <div class="limit-box">{_md_inline(limit_txt)}</div>

  <h2>3. Plain definitions for every technical and regulatory term used in this lecture</h2>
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


def _sync_whitepaper_and_61_surveys_from_md() -> Tuple[bool, int]:
    # 1. Inject 5-Whys & Plain Definitions from content/field/state-of-bci-2026.md into Executive White Paper
    field_md = (CONTENT / "field" / "state-of-bci-2026.md").read_text(encoding="utf-8")
    field_whys = _extract_bullets(field_md, "1. Brain-computer interfaces")
    field_defs = _extract_bullets(field_md, "Plain Definitions")
    wp_block = (
        '<h2>7. Deep five-whys root-cause breakdown pulled directly from canonical Markdown source</h2>\n'
        '<ul style="list-style:none;padding:0;display:grid;gap:10px">'
        + "".join(f'<li style="background:#fbf8f2;border:1px solid #d8ccb9;border-left:4px solid #9b4019;border-radius:8px;padding:12px 14px">{w}</li>' for w in field_whys)
        + '</ul>\n'
        '<h2>8. Plain definitions for every technical and regulatory term used in this white paper</h2>\n'
        '<ul style="font-family:system-ui,sans-serif;font-size:14px;display:grid;gap:6px">'
        + "".join(f"<li>{d}</li>" for d in field_defs)
        + "</ul>"
    )
    wp_ok = _inject_ssot_block(DOCS / "papers" / "state-of-bci-2026-whitepaper.html", "NF_MD_SSOT", wp_block)

    # 2. Inject 5-Whys & Plain Definitions from content/startups/<slug>.md into all 61 docs/research/<slug>.html
    updated = 0
    for mdf in sorted((CONTENT / "startups").glob("*.md")):
        slug = mdf.stem
        txt = mdf.read_text(encoding="utf-8")
        whys = _extract_bullets(txt, "1. Deep five-whys")
        defs = _extract_bullets(txt, "Plain Definitions")
        s_block = (
            '<h2>5. Deep five-whys root-cause analysis pulled directly from canonical Markdown source</h2>\n'
            '<ul style="list-style:none;padding:0;display:grid;gap:10px">'
            + "".join(f'<li style="background:#fbf8f2;border:1px solid #d8ccb9;border-left:4px solid #9b4019;border-radius:8px;padding:12px 14px">{w}</li>' for w in whys)
            + '</ul>\n'
            '<h2>6. Plain definitions for every technical and regulatory term used in this survey</h2>\n'
            '<ul style="font-family:system-ui,sans-serif;font-size:14px;display:grid;gap:6px">'
            + "".join(f"<li>{d}</li>" for d in defs)
            + "</ul>"
        )
        if _inject_ssot_block(DOCS / "research" / f"{slug}.html", "NF_MD_SSOT", s_block):
            updated += 1
    return wp_ok, updated


def main() -> None:
    n_lectures = _render_course_from_md()
    wp_ok, n_surveys = _sync_whitepaper_and_61_surveys_from_md()
    print(
        json.dumps(
            {
                "status": "OK",
                "course_lectures_rendered_from_md": n_lectures,
                "executive_whitepaper_synced_from_md": wp_ok,
                "sota_surveys_synced_from_md": n_surveys,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
