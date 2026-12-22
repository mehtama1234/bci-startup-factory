"""Premium visual pass for all 38 company memos (docs/memos/<id>.html) and 38 company decks (docs/decks/<id>.html).

Driven entirely by docs/atlas_data/startups.json + regulatory_reimbursement.json. Idempotent: every injected block
sits between <!-- pw:NAME:start --> / <!-- pw:NAME:end --> markers and is replaced on each run, so re-running after
a data change keeps all 76 pages in step without hand edits.

Adds to every memo and deck:
  1. Modality-matched framed 2.5D illustration (memo top / deck cover)
  2. Mini 2x2 position chart: this company against the other 37
  3. Five-part diligence scorecard with an evidence tier on every bar
  4. 2026-2031 outlook strip (illustrative, tailored to stage and FDA path)
  5. Action footer: Compare Head-to-Head / Test Chip Heat / Model Hospital Pay / Save & Share

Usage:  python scripts/enhance_startup_pages.py
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import premium_svg as P  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
CSS_LINK = '<link rel="stylesheet" href="../sd-kit/premium-wow.css" />'


def _block(name: str, body: str) -> str:
    return f"<!-- pw:{name}:start -->{body}<!-- pw:{name}:end -->"


def _strip(txt: str, name: str) -> str:
    return re.sub(rf"\s*<!-- pw:{name}:start -->.*?<!-- pw:{name}:end -->", "", txt, flags=re.S)


def _ensure_css(txt: str) -> str:
    if "premium-wow.css" in txt:
        return txt
    m = re.search(r'<link rel="stylesheet" href="\.\./sd-kit/bci-sense-board\.css"\s*/?>', txt)
    assert m, "bci-sense-board.css link not found"
    return txt[: m.end()] + "\n  " + CSS_LINK + txt[m.end():]


def insight_panel(s, startups, profiles, codes, heading_tag="h2", for_deck=False):
    rows, stage = P.scorecard(s, profiles, codes)
    kind = (profiles.get(s["id"]) or {}).get("fda_pathway_id") if s["cohort"] == "ours" else P.peer_path_kind(s.get("regulatory_pathway", ""))
    who = "NeuroForge studio concept (computer-modelled, not yet tested in people)" if s["cohort"] == "ours" else "real-world company (public records)"
    sc = P.scatter_2x2(startups, focus_id=s["id"], link_prefix="../", link_dir="memos/", width=520, height=380, svg_id=f"pw-sc-{s['id']}")
    legend = (
        '<ul class="pw-legend">'
        f'<li><span class="pw-key pw-key--focus"></span>{P.esc(s["name"])}</li>'
        '<li><span class="pw-key pw-key--ours"></span>15 studio concepts</li>'
        '<li><span class="pw-key pw-key--peer"></span>23 real-world companies</li>'
        "</ul>"
    )
    title = "Where It Sits, How It Scores, What Comes Next" if not for_deck else "Where It Sits in the Industry &amp; the Next Five Years"
    return (
        f'<{heading_tag} class="{"slide-h" if for_deck else ""}">{P.ico("scatter")} {title}</{heading_tag}>'
        f'<p class="pw-lede">{P.esc(s["name"])} is a {P.esc(who)}. The chart places it against all 37 other companies in this atlas; '
        "every dot opens that company's memo. Scores run 0 to 100, and each bar names where its number comes from.</p>"
        '<div class="pw-grid">'
        f'<div class="pw-card"><p class="pw-sub">Industry position · 38 companies</p>{sc}{legend}</div>'
        f'<div class="pw-card"><p class="pw-sub">Five-part diligence scorecard</p>{P.scorecard_svg(rows)}'
        '<p class="pw-note">Light latte bars come from computer models, not human data. Position scores are this atlas\'s analyst estimates '
        "from public device descriptions.</p></div>"
        "</div>"
        f'<p class="pw-sub" style="margin-top:16px;">2026–2031 outlook · what to watch, not a forecast</p>'
        f"{P.outlook_html(P.outlook(s, stage, kind or 'pma_class_iii'))}"
        f"{P.action_footer(s)}"
    )


def enhance_memo(path: Path, s, startups, profiles, codes) -> None:
    txt = path.read_text(encoding="utf-8")
    for n in ("hero", "insight"):
        txt = _strip(txt, n)
    txt = _ensure_css(txt)
    hero = _block("hero", "\n    " + P.hero_figure(s))
    # after the first (espresso) section
    i = txt.index("</section>", txt.index('<main class="memo-shell">')) + len("</section>")
    txt = txt[:i] + hero + txt[i:]
    panel = _block("insight", '\n    <section class="pw-panel" id="pw-insight">' + insight_panel(s, startups, profiles, codes) + "</section>")
    j = txt.index('<div class="memo-notice">')
    # step back over leading whitespace so the block sits on its own line
    txt = txt[:j].rstrip() + panel + "\n\n    " + txt[j:]
    path.write_text(txt, encoding="utf-8")


def enhance_deck(path: Path, s, startups, profiles, codes) -> None:
    txt = path.read_text(encoding="utf-8")
    for n in ("hero", "insight"):
        txt = _strip(txt, n)
    txt = _ensure_css(txt)
    m = re.search(r'<section class="slide slide--cover[^"]*"[^>]*>', txt)
    assert m, f"cover slide not found in {path.name}"
    foot = txt.index('<div class="slide-foot"', m.end())
    hero = _block("hero", P.hero_figure(s, extra_class="pw-cover-art"))
    txt = txt[:foot] + hero + txt[foot:]
    slide = _block(
        "insight",
        '\n    <section class="slide pw-slide" id="slide-pw-position"><div>'
        f'<p class="slide-kicker">APPENDIX · INDUSTRY POSITION · SCORECARD · 2026–2031 OUTLOOK</p>'
        f"{insight_panel(s, startups, profiles, codes, heading_tag='h2', for_deck=True)}"
        f'</div><div class="slide-foot"><span>{P.esc(s["name"])} · Appendix</span><span>Sense.Silicon · 38-Company BCI Deal Room</span></div></section>',
    )
    k = txt.index("</main>")
    txt = txt[:k].rstrip() + slide + "\n  " + txt[k:]
    # keep printed slide labels in step with the live counter (core slides + appendix)
    total = len(re.findall(r'<section class="slide[ "]', txt))
    txt = re.sub(r"Slide (\d+) / \d+", lambda m: f"Slide {m.group(1)} / {total}", txt)
    txt = re.sub(r"(SLIDE \d+ OF )\d+", lambda m: f"{m.group(1)}{total:02d}", txt)
    txt = re.sub(r"· (\d+)/\d+</span>", lambda m: f"· {m.group(1)}/{total}</span>", txt)
    txt = re.sub(r'(id="progFill" style="width:)[\d.]+%', lambda m: f"{m.group(1)}{100 / total:.1f}%", txt)
    txt = re.sub(r'(id="stageFill" style="width:)[\d.]+%', lambda m: f"{m.group(1)}{100 / total:.1f}%", txt)
    path.write_text(txt, encoding="utf-8")


def rehash_manifest() -> None:
    for d in (ROOT / "atlas_data", DOCS / "atlas_data"):
        mp = d / "atlas_manifest.json"
        if not mp.is_file():
            continue
        mf = json.loads(mp.read_text(encoding="utf-8"))
        for rel in list((mf.get("static_memos_sha256") or {}).keys()):
            p = DOCS / "memos" / rel
            if p.is_file():
                mf["static_memos_sha256"][rel] = hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        mp.write_text(json.dumps(mf, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    startups = json.loads((DOCS / "atlas_data" / "startups.json").read_text(encoding="utf-8"))["startups"]
    reg = json.loads((DOCS / "atlas_data" / "regulatory_reimbursement.json").read_text(encoding="utf-8"))
    profiles = {p["startup_id"]: p for p in reg["startup_regulatory_profiles"]}
    codes = reg["reimbursement_codes"]
    n_memo = n_deck = 0
    for s in startups:
        mp = DOCS / "memos" / f"{s['id']}.html"
        dp = DOCS / "decks" / f"{s['id']}.html"
        if mp.is_file():
            enhance_memo(mp, s, startups, profiles, codes)
            n_memo += 1
        if dp.is_file():
            enhance_deck(dp, s, startups, profiles, codes)
            n_deck += 1
    rehash_manifest()
    print(json.dumps({"status": "PASS", "memos_enhanced": n_memo, "decks_enhanced": n_deck}, indent=2))
    assert n_memo == len(startups) and n_deck == len(startups), "Every company needs both a memo and a deck"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
