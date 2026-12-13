"""S2S landing pages: the public front door of each BCI startup, at /s2s/startups/<slug>/ (and .../index.html).

One page per startup in the `startups` list from s2s.site.load(), plus its visions/<slug>.json. Every value is read
from those files or worked out by packages.bci_regulatory; nothing is typed in here. All text from files passes
through s2s.site._clean, so platform and neural-model names stay off the page. There is no bench data in this
repository, so the bench step is always open and no figure shows a measured value. The white paper and slide deck
live beside it (paper.html, deck.html) and are built by their own modules.
"""

from __future__ import annotations

import json
import re
from typing import Any

from . import s2s_charts as ch
from . import s2s_core as core
from .s2s_core import esc

_ROUTE = re.compile(r"^startups/([a-z0-9][a-z0-9-]*)/(?:index\.html)?$")

# Page-only layout: headline and drawing side by side on wide screens, stacked on phones.
_STYLE = (
    "<style>"
    ".ld-hero{display:grid;grid-template-columns:minmax(0,1fr);gap:var(--s3,24px);align-items:start}"
    "@media (min-width:1180px){.ld-hero{grid-template-columns:minmax(0,5fr) minmax(0,7fr)}}"
    ".ld-hero .hk-board__top{grid-template-columns:minmax(0,1fr)}"
    ".ld-cta{display:flex;flex-wrap:wrap;gap:.75rem;margin:1.5rem 0 0}"
    ".ld-cta .hk-btn{text-decoration:none}"
    ".ld-page .s2s-sec{margin:0 0 2.5rem}.ld-page .hk-title-block{margin-bottom:2.5rem}"
    ".ld-page{overflow-wrap:anywhere}"
    "</style>"
)


def _site() -> Any:
    from . import site

    return site


def _vision(slug: str) -> dict[str, Any]:
    p = _site().REPO / "visions" / f"{slug}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def _c(text: Any) -> str:
    return _site()._clean(str(text or ""))


def _std(code: str) -> str:
    return code.replace("_", " ")


def _sentence(t: str) -> str:
    t = t.strip().rstrip(".")
    return (t[:1].upper() + t[1:] + ".") if t else ""


def _ladder(s: dict[str, Any], rep: dict[str, Any], tests: int, n: int) -> str:
    done, req = rep["completed_artifacts_count"], rep["required_artifacts_count"]
    names = ["Vision written", "App built", "Its tests", "Design history", "Bench test"]
    got = [True, True, tests > 0, done > 0, False]
    last = max(i for i, g in enumerate(got) if g)
    steps = []
    for i, (nm, g) in enumerate(zip(names, got)):
        if i == 3 and g and req and done >= req:
            st = "done"
        elif i == last:
            st = "now"
        else:
            st = "done" if g and i < last else "open"
        steps.append((nm, st))
    return ch.ladder(steps, n=n, title=f"Where {s['name']} is", label="Counted from files",
                     caption=("Vision and app from their files, tests from its app folder, design history from its "
                              "readiness score. Bench test stays open: the repository holds no bench data."))


def _backing(s: dict[str, Any], rep: dict[str, Any], v: dict[str, Any], tests: int, n: int) -> str:
    req = rep["required_artifacts_count"] if rep["known"] else None
    rows = [("Items done", rep["completed_artifacts_count"]), ("Items needed", req),
            ("Standards it names", len(v.get("standards", []))), ("Test files", tests or None),
            ("Open questions", len(s["questions"]))]
    return ch.iso_columns(rows, focus=0, n=n, title=f"What backs {s['name']}", label="Counted from files",
                          caption="Counts of design-history items done and needed, standards, test files and open questions, read from the repository.")


def _readiness(s: dict[str, Any], rep: dict[str, Any], v: dict[str, Any], n: int) -> str:
    by = {b["standard"]: b["readiness_pct"] for b in rep.get("standards_breakdown", [])}
    rows = [(_std(code), by.get(code)) for code in v.get("standards", [])]
    scored = [i for i, (_nm, val) in enumerate(rows) if val is not None]
    focus = min(scored, key=lambda i: rows[i][1]) if scored else None
    return ch.hbar(rows, focus=focus, n=n, unit="%", title="Design-history readiness by standard",
                   label="Planning estimate", note_missing="not scored",
                   caption=("Share of each standard's design-history items marked done, worked out on a computer, "
                            "not a lab or clinical result and not an FDA review. A hatched bar is a standard the "
                            "readiness table does not score."))


def _fleet(f: dict[str, Any], s: dict[str, Any], startups: list[dict[str, Any]], n: int) -> str:
    st = [x for x in f["stations"] if not x.get("ghost")]
    rows = [(x["name"], sum(y["group"] == x["id"] for y in startups)) for x in st]
    focus = next((i for i, x in enumerate(st) if x["id"] == s["group"]), None)
    return ch.hbar(rows, focus=focus, n=n, unit="", title="Startups per approach", label="Counted from files",
                   caption=f"How many of the {len(startups)} startups in this factory use each approach.")


def _page(f: dict[str, Any], s: dict[str, Any], startups: list[dict[str, Any]]) -> str:
    site = _site()
    v = _vision(s["slug"])
    rep = site._dhf(v) if v else {"completed_artifacts_count": 0, "required_artifacts_count": 0, "known": [],
                                  "standards_breakdown": []}
    app = site.REPO / "apps" / s["slug"]
    tests = len(list(app.glob("test*.py")))
    idx = next(i for i, x in enumerate(startups) if x["slug"] == s["slug"])
    prev = (startups[idx - 1]["name"], f"../{startups[idx - 1]['slug']}/") if idx > 0 else ("Factory", "../../index.html")
    nxt = (startups[idx + 1]["name"], f"../{startups[idx + 1]['slug']}/") if idx + 1 < len(startups) else None
    where = core._where(f"Startup {idx + 1} of {len(startups)}", s["name"], prev, nxt)
    slug, name = esc(s["slug"]), s["name"]
    tagline, indication, moat = _c(v.get("tagline")), _c(v.get("indication")), _c(v.get("moat"))
    top = core._top([f["name"], s["group_name"]], f"{esc(name)}, <em>worked out before it is built.</em>", [s["stage"]])
    promise = (_sentence(tagline) + " " + (f"Made for {indication[:1].lower() + indication[1:]}." if indication else "")
               + " Every result so far is worked out on a computer; nothing has been measured on a bench yet.")
    cta = ('<div class="ld-cta"><a class="hk-btn" href="paper.html">Read the white paper</a>'
           '<a class="hk-btn hk-btn--ghost" href="deck.html">See the slides</a></div>')
    floor = core.draw_floor(f, s["group"], f"Where {name} sits in {f['name']}.")
    hero = (f'<section class="ld-hero" aria-labelledby="board-h"><div>{top}<p class="s2s-lead">{esc(promise.strip())}</p>{cta}</div>'
            f'<div class="hk-board__lead">{floor}</div></section>{core._titleblock(f, "PUBLIC · FILES")}')
    vis = f"visions/{s['slug']}.json"
    device = [("Device class", _c(v.get("device_class")), "sourced", vis),
              ("Standards", ", ".join(_std(x) for x in v.get("standards", [])), "sourced", vis),
              ("Standards the table can score", f"{len(rep['known'])} of {len(v.get('standards', []))}", "worked out",
               "packages/bci_regulatory/dhf.py"),
              ("Bench measurements", None, "unknown", "Not run: none in the repository")]
    qs = "".join(f"<li>{esc(_c(q))}</li>" for q in s["questions"]) or "<li>None raised by the files.</li>"
    links = [("Its startup sheet", f"../../startups/{slug}.html"), ("The white paper", "paper.html"),
             ("The slides", "deck.html"), ("Factory index", "../../index.html"), ("Evidence", "../../evidence.html")]
    if idx > 0:
        links.append((f"Before: {startups[idx - 1]['name']}", f"../{esc(startups[idx - 1]['slug'])}/"))
    if nxt:
        links.append((f"Next: {nxt[0]}", nxt[1]))

    def sec(key: str, head: str, inner: str) -> str:
        return (f'<section class="s2s-sec" aria-labelledby="{key}-h"><h2 id="{key}-h" class="hk-panel__sub">{head}</h2>'
                f"{inner}</section>")

    body = (
        sec("w", "What it builds", f'<p class="s2s-read">{esc(_sentence(tagline))}</p>')
        + sec("who", "Who it is for", f'<p class="s2s-read">{esc(_sentence(indication))}</p>')
        + sec("m", "What sets it apart", f'<p class="s2s-read">{esc(_sentence(moat))}</p>')
        + sec("d", "Device class and standards", core._rows(device, "Device class and standards", show_src=False))
        + sec("l", "Where it is", _ladder(s, rep, tests, 2))
        + sec("b", "What backs it", _backing(s, rep, v, tests, 3) + _readiness(s, rep, v, 4))
        + sec("f", "Its place in the fleet", _fleet(f, s, startups, 5))
        + sec("q", f'Open questions <span>· {len(s["questions"])} the files do not answer</span>', f'<ol class="s2s-qs">{qs}</ol>')
        + sec("r", "Read more", '<ul class="s2s-pages" aria-label="Its pages">'
              + "".join(f'<li><a href="{h}">{esc(lbl)}</a></li>' for lbl, h in links) + "</ul>")
    )
    page = f'{_STYLE}<main id="main" class="hk-board" style="display:block"><div class="hk-board__body ld-page">{hero}{body}</div></main>'
    return core._shell(f, title=f"{name} · {f['name']}", depth=2, active="index", body=page, internal=False, where=where)


def render(rel: str, factory: dict[str, Any], startups: list[dict[str, Any]]) -> str | None:
    m = _ROUTE.match(rel.lstrip("/"))
    if not m:
        return None
    s = next((x for x in startups if x["slug"] == m.group(1)), None)
    return _page(factory, s, startups) if s else None
