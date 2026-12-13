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

# Page-only layout: large Fraunces headlines, generous whitespace, the product drawing beside the headline on wide
# screens and stacked on phones. House tokens only; no gradients.
_STYLE = (
    "<style>"
    ".ld-page{overflow-wrap:anywhere;max-width:1312px;margin:0 auto;padding:clamp(24px,4vw,56px) var(--gutter,16px) 0}"
    ".ld-hero{display:grid;grid-template-columns:minmax(0,1fr);gap:clamp(24px,4vw,64px);align-items:center;padding-bottom:clamp(32px,5vw,72px)}"
    "@media (min-width:1100px){.ld-hero{grid-template-columns:minmax(0,5fr) minmax(0,7fr)}}"
    ".ld-hero .hk-board__top{grid-template-columns:minmax(0,1fr)}"
    ".ld-hero .hk-board__head{font-size:clamp(2.5rem,1.6rem + 3.4vw,4.5rem);line-height:1.02;max-width:14ch}"
    ".ld-cta{display:flex;flex-wrap:wrap;gap:.75rem;margin:2rem 0 0}"
    ".ld-cta .hk-btn{text-decoration:none}"
    ".ld-sec{padding:clamp(48px,7vw,112px) 0;border-top:1.25px solid var(--ink)}"
    ".ld-k{font:500 var(--t-label)/1.4 var(--font-mono);letter-spacing:var(--track-kicker);text-transform:uppercase;color:var(--mute);margin:0 0 1rem}"
    ".ld-h2{font:400 clamp(2rem,1.3rem + 2.4vw,3.5rem)/1.06 var(--font-display);letter-spacing:-.015em;margin:0 0 2rem;max-width:20ch}"
    ".ld-h2 em{font-style:italic}"
    ".ld-two{display:grid;grid-template-columns:minmax(0,1fr);gap:clamp(24px,4vw,72px)}"
    "@media (min-width:960px){.ld-two{grid-template-columns:minmax(0,5fr) minmax(0,7fr)}}"
    ".ld-big{font:400 clamp(1.5rem,1.1rem + 1.2vw,2.25rem)/1.3 var(--font-display);margin:0 0 1rem;max-width:30ch}"
    ".ld-quote{margin:0;padding:0 0 0 1.25rem;border-left:2px solid var(--rust);font:italic 400 clamp(1.375rem,1rem + 1vw,2rem)/1.35 var(--font-display);max-width:32ch}"
    ".ld-quote+p{margin-top:1rem}"
    ".ld-qs{list-style:none;counter-reset:q;margin:0;padding:0;display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,18rem),1fr))}"
    ".ld-qs li{counter-increment:q;background:var(--card);border:1px solid var(--line);border-top:2px solid var(--ink);padding:1.25rem 1.25rem 1.5rem;font:400 var(--t-read)/1.5 var(--font-ui)}"
    ".ld-qs li::before{content:'Q' counter(q);display:block;font:500 var(--t-label)/1 var(--font-mono);letter-spacing:.12em;color:var(--mute);margin-bottom:.75rem}"
    ".ld-close{background:var(--espresso);color:var(--on-dark,#f4ede1);margin:clamp(48px,7vw,112px) 0 0;padding:clamp(56px,8vw,128px) var(--gutter,16px)}"
    ".ld-close>div{max-width:1312px;margin:0 auto}"
    ".ld-close .ld-k{color:var(--peach)}"
    ".ld-close .ld-h2{color:var(--on-dark,#f4ede1);max-width:18ch}"
    ".ld-close p{max-width:60ch;font:400 var(--t-read)/1.6 var(--font-ui);color:var(--on-dark,#f4ede1)}"
    ".ld-close .hk-btn{background:var(--peach);color:var(--espresso);box-shadow:none}"
    ".ld-close .hk-btn--ghost{background:transparent;color:var(--peach);border:1.25px solid var(--peach)}"
    ".ld-close :focus-visible{outline:2px solid var(--peach);outline-offset:3px}"
    ".ld-close .s2s-pages a{color:var(--peach)}"
    ".ld-page .s2s-sec{margin:0}.ld-fig{margin-top:clamp(32px,4vw,56px)}.ld-sec .s2x-steps+.s2s-note{margin-top:2rem}"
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


def _margins(s: dict[str, Any], x: dict[str, Any], n: int) -> str:
    rows = [(nm, use) for nm, _v, _l, _k, use, _u in x["checks"]]
    if not rows:
        rows = [("Safety limits", None)]
    idx = [i for i, (_n, u) in enumerate(rows) if u is not None]
    focus = max(idx, key=lambda i: rows[i][1]) if idx else None
    return ch.hbar(rows, focus=focus, n=n, unit="%", title="Share of each safety limit used", label="Planning estimate",
                   note_missing="limit not returned",
                   caption=(f"How close {s['name']} runs to each limit its own safety check returns, at its default "
                            "settings; under 100 passes. Worked out on a computer, not a lab or clinical result."))


def _page(f: dict[str, Any], s: dict[str, Any], startups: list[dict[str, Any]]) -> str:
    from . import s2s_hero as hero

    site = _site()
    v = _vision(s["slug"])
    rep = site._dhf(v) if v else {"completed_artifacts_count": 0, "required_artifacts_count": 0, "known": [],
                                  "standards_breakdown": []}
    x = hero.facts(s)
    idx = next(i for i, x_ in enumerate(startups) if x_["slug"] == s["slug"])
    prev = (startups[idx - 1]["name"], f"../{startups[idx - 1]['slug']}/") if idx > 0 else ("Factory", "../../index.html")
    nxt = (startups[idx + 1]["name"], f"../{startups[idx + 1]['slug']}/") if idx + 1 < len(startups) else None
    where = core._where(f"Startup {idx + 1} of {len(startups)}", s["name"], prev, nxt)
    slug, name = esc(s["slug"]), s["name"]
    tagline, indication, moat = _c(v.get("tagline")), _c(v.get("indication")), _c(v.get("moat"))
    top = core._top([f["name"], s["group_name"]], f"{esc(name)}, <em>worked out before it is built.</em>", [s["stage"]])
    promise = (_sentence(tagline) + " Every result so far is worked out on a computer; nothing has been measured on a bench yet.")
    cta = ('<div class="ld-cta"><a class="hk-btn" href="paper.html">Read the white paper</a>'
           '<a class="hk-btn hk-btn--ghost" href="deck.html">See the slides</a></div>')
    art = hero.hero(f, s, v, n=1, idx=idx + 1, extra={"done": x["done"], "req": x["req"]}, status="PUBLIC · ILLUSTRATIVE")
    head = (f'<section class="ld-hero" aria-labelledby="board-h"><div>{top}<p class="s2s-lead">{esc(promise.strip())}</p>{cta}</div>'
            f"<div>{art}</div></section>")
    vis = f"visions/{s['slug']}.json"
    device = [("Device class", _c(v.get("device_class")), "sourced", vis),
              ("Standards", ", ".join(_std(x_) for x_ in v.get("standards", [])), "sourced", vis),
              ("Standards the table can score", f"{len(rep['known'])} of {len(v.get('standards', []))}", "worked out",
               "packages/bci_regulatory/dhf.py"),
              ("Bench measurements", None, "unknown", "Not run: none in the repository")]
    qs = "".join(f"<li>{esc(_c(q))}</li>" for q in s["questions"]) or "<li>None raised by the files.</li>"
    links = [("Its startup sheet", f"../../startups/{slug}.html"), ("Its workbench", f"../../bench/startups/{slug}.html"),
             ("Factory index", "../../index.html"), ("Evidence", "../../evidence.html")]
    if idx > 0:
        links.append((f"Before: {startups[idx - 1]['name']}", f"../{esc(startups[idx - 1]['slug'])}/"))
    if nxt:
        links.append((f"Next: {nxt[0]}", nxt[1]))

    def sec(key: str, kicker: str, head_: str, inner: str, cls: str = "") -> str:
        return (f'<section class="ld-sec {cls}" aria-labelledby="{key}-h"><p class="ld-k">{esc(kicker)}</p>'
                f'<h2 id="{key}-h" class="ld-h2">{head_}</h2>{inner}</section>')

    who = (f'<p class="ld-big">{esc(_sentence(indication))}</p>' if indication else "") + core._rows(device, "Device class and standards", show_src=False)
    body = (
        f'<div class="ld-stats">{hero.stats(x)}</div>'
        + sec("w", f"What {name} builds", f"{esc(hero.TEMPLATES[hero.pick(v)])}<em>, explained.</em>",
              f'<div class="ld-two"><div><p class="ld-big">{esc(_sentence(tagline))}</p></div><div>{who}</div></div>')
        + sec("m", "What makes it different", "Its claim, <em>and the limits it designs against.</em>",
              f'<blockquote class="ld-quote">{esc(_sentence(moat))}</blockquote>'
              '<p class="s2s-note">A claim from its vision file. Nothing here has been compared against a real device.</p>'
              f'<div class="ld-fig">{_margins(s, x, 2)}</div>')
        + sec("c", "How it is checked", "From a computer model <em>to a patient, step by step.</em>",
              hero.steps(x) + '<p class="s2s-note">Steps 1 to 3 are worked out on a computer. Bench test: Not run. '
              "Clinical study: Not run.</p>")
        + sec("b", "Design history", "How ready <em>its paperwork is.</em>", _readiness(s, rep, v, 3))
        + sec("q", f"Open questions · {len(s['questions'])} the files do not answer", "What is <em>still open.</em>",
              f'<ol class="ld-qs">{qs}</ol>')
    )
    close = ('<section class="ld-close" aria-labelledby="x-h"><div><p class="ld-k">The whole case</p>'
             f'<h2 id="x-h" class="ld-h2">Read the long form, <em>or flip through it.</em></h2>'
             f"<p>The white paper sets out every model {esc(name)} runs and the files each figure comes from. The slides "
             "say it in one idea per page. Both are worked out on a computer, not a lab or clinical result.</p>"
             f"{cta}"
             '<ul class="s2s-pages" aria-label="More pages">'
             + "".join(f'<li><a href="{h}">{esc(lbl)}</a></li>' for lbl, h in links) + "</ul></div></section>")
    page = f'{_STYLE}<main id="main" class="ld"><div class="ld-page">{head}{body}</div>{close}</main>'
    return core._shell(f, title=f"{name} · {f['name']}", depth=2, active="index", body=page, internal=False, where=where)


def render(rel: str, factory: dict[str, Any], startups: list[dict[str, Any]]) -> str | None:
    m = _ROUTE.match(rel.lstrip("/"))
    if not m:
        return None
    s = next((x for x in startups if x["slug"] == m.group(1)), None)
    return _page(factory, s, startups) if s else None
