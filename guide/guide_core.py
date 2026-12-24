"""House-style pages, built on the house kit: factory index, one sheet per startup, evidence page.

Stdlib only. A repo adapter supplies two plain dicts (factory, startups); this module turns them into HTML. Nothing here
invents data: every value comes from the adapter, and a value with no source is passed as None and drawn as a hatched
gap marked "not wired". The scale model is drawn at request time with the kit's drawkit (Python), so pages ship SVG.
"""

from __future__ import annotations

import html
import json
import math
import mimetypes
import re
import sys
from pathlib import Path
from typing import Any, Callable

ASSETS = Path(__file__).resolve().parent / "guide_assets"
_KIT = ASSETS / "house-kit"
if str(_KIT) not in sys.path:
    sys.path.insert(0, str(_KIT))
import importlib  # noqa: E402

# drawkit is the vendored house-kit (stdlib only), shipped inside guide_assets/.
_scene = importlib.import_module("drawkit.scene")
Scene, defs = _scene.Scene, _scene.defs

FIG_LABEL = "Illustrative"  # the scale model is a diagram of how the repo is wired, not a measured layout
# How a value is known -> the words on its pill. "unknown" is drawn as a gap, never as zero.
EV_WORDS = {"sourced": "From file", "worked out": "Counted", "typed in": "Typed in", "unknown": "Not wired",
            "live": "Live"}


def esc(v: Any) -> str:
    return html.escape("" if v is None else str(v), quote=True)


def pill(kind: str) -> str:
    if kind == "unknown":
        return '<span class="hk-pill hk-pill--notrun">Not wired</span>'
    return f'<span class="hk-pill">{esc(EV_WORDS.get(kind, kind))}</span>'


def gap(words: str = "not wired") -> str:
    return f'<span class="guide-gap" role="img" aria-label="{esc(words)}">—</span> <span class="guide-gap__w">· {esc(words)}</span>'


def val(v: Any) -> str:
    return gap() if v is None or v == "" else esc(v)


def scoped(fig: str) -> str:
    """Mark a drawing's <figure> as its own data-hk-scope: its one rust part is checked on its own, not against the page.
    (A slide deck lifts these again and scopes each slide instead: scopes may not nest.)"""
    return fig.replace("<figure ", "<figure data-hk-scope ", 1) if "data-hk-scope" not in fig[:200] else fig


# --------------------------------------------------------------------------------------------- drawing
def _station(S: Scene, s: dict[str, Any], x: float, y: float, z: float, focus: bool, depth: float) -> tuple[float, float, float]:
    """Draw one station; return the 3D point at its top centre (where a leader starts)."""
    w = d = 4.4
    cls = "focus" if focus else ""
    v = s.get("variant", "box")
    k = depth * 10
    S.sub(s["id"])
    if v != "ghost":
        S.shadow(x, y, w, d, .6, .6)
    if v == "ghost":
        S.ghost(x, y, z, w, d, 3, key=k)
        return (x + w / 2, y + d / 2, z + 3)
    if v == "stack":
        for i in range(4):
            S.box(x, y, z + i * .8, w, d, .55, cls=cls, key=k + i)
        top = z + 3 * .8 + .55
    elif v == "tall":
        S.box(x + .8, y + .8, z, w - 1.6, d - 1.6, 6.4, cls=cls, key=k)
        S.box(x + .4, y + .4, z + 6.4, w - .8, d - .8, .5, cls=cls, key=k + 1)
        top = z + 6.9
    elif v == "cyl":
        S.cyl("z", (x + w / 2, y + d / 2), w / 2, z, z + 3.2, cls=cls, key=k, rings=((w / 2 - .7, "ln-fill"),))
        top = z + 3.2
    elif v == "gate":
        S.box(x, y + 1.6, z, .7, 1.2, 4.2, cls=cls, key=k)
        S.box(x + w - .7, y + 1.6, z, .7, 1.2, 4.2, cls=cls, key=k + 1)
        S.box(x, y + 1.6, z + 4.2, w, 1.2, .6, cls=cls, key=k + 2)
        top = z + 4.8
    elif v == "press":
        S.box(x, y, z, w, d, 2.4, cls=cls, key=k)
        S.box(x + 1, y + 1, z + 2.4, w - 2, d - 2, 1.8, cls=cls, key=k + 1)
        top = z + 4.2
    else:
        S.box(x, y, z, w, d, 3, cls=cls, key=k)
        top = z + 3
    if focus:
        S.halo((x + w / 2, y + d / 2, z), 3.6, key=k - 1)
    return (x + w / 2, y + d / 2, top)


def draw_floor(f: dict[str, Any], focus: str, caption: str) -> str:
    """The factory as a scale model: one station per part, two rows on a hatched slab, one rust part."""
    st = f["stations"]
    per = max(1, math.ceil(len(st) / 2)) if len(st) > 3 else len(st)
    rows = math.ceil(len(st) / per)
    sp, z = 8.0, .6
    S = Scene(12, gp=False)
    S.slab(0, 0, per * sp + 1.2, rows * (sp + 1) + 1.2, z, grid=2)
    keys = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    for i, s in enumerate(st):
        row, col = divmod(i, per)
        x, y = 1.6 + col * sp, 1.6 + row * (sp + 1)
        is_focus = s["id"] == focus
        top = _station(S, s, x, y, z, is_focus, x + y)
        state = "focus" if is_focus else ("notrun" if s.get("ghost") else "")
        # Staircase: stations step down-right, so short straight leaders with labels to one side never meet.
        # Back row: up from the top face, label to the right. Front row: down from the front corner, label to the left.
        if row == 0:
            # leader length makes up the difference in station height, so every label sits the same height off the ground
            S.callout(top, 0, -(34 + (7.0 - (top[2] - z)) * 12), keys[i % len(keys)], s["tag"], s.get("value", ""), state=state, side="right",
                      phone=bool(state))
        else:
            S.callout((x + 4.4, y + 4.4, z), 0, 34, keys[i % len(keys)], s["tag"], s.get("value", ""), state=state,
                      side="left", phone=bool(state))
    focus_name = next((s["name"] for s in st if s["id"] == focus), "")
    alt = f"Scale model of {f['name']}: " + ", ".join(f"{s['tag']} ({s['name']})" for s in st)
    return scoped(S.figure(alt, FIG_LABEL, n=1, caption=f"— {caption} Rust: {focus_name}.", loupe=False, first=True,
                           labels_ok=(FIG_LABEL,)))


# --------------------------------------------------------------------------------------------- shell
def _shell(f: dict[str, Any], *, title: str, depth: int, active: str, body: str, internal: bool,
           where: str = "") -> str:
    up = "../" * depth
    nav = [("index", "Factory", f"{up}index.html"), ("evidence", "Evidence", f"{up}evidence.html")]
    nav_html = "".join(
        f'<a href="{href}"{" aria-current=page" if key == active else ""}>{esc(lbl)}</a>' for key, lbl, href in nav
    )
    for lbl, href in f.get("home_links", []):
        nav_html += f'<a href="{esc(href)}">{esc(lbl)}</a>'
    band = ('<p class="guide-intband" role="note"><b>Internal.</b> Chip figures on this page are for the team only. '
            "Do not publish or forward.</p>") if internal else ""
    robots = '<meta name="robots" content="noindex, nofollow">' if internal else ""
    kit = f"{up}assets/house-kit"
    return (
        "<!DOCTYPE html>\n"
        f'<html lang="en" data-theme="light"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">{robots}'
        f"<title>{esc(title)}</title>"
        '<link rel="icon" href="data:,">'
        f'<link rel="stylesheet" href="{kit}/tokens.css">'
        f'<link rel="stylesheet" href="{kit}/components.css">'
        f'<link rel="stylesheet" href="{kit}/drawkit/drawkit.css">'
        f'<link rel="stylesheet" href="{kit}/premium.css">'
        f'<link rel="stylesheet" href="{up}assets/guide.css">'
        f'<script src="{kit}/premium.js"></script>'
        f'<script src="{kit}/components.js" defer></script>'
        f'<script src="{up}assets/guide-app.js" defer></script>'
        f"</head><body>{defs()}"
        '<a class="hk-skip" href="#main">Skip to the board</a>'
        f'<header class="hk-appbar"><a class="hk-appbar__brand" href="{up}index.html"><b>{esc(f["name"])}</b>'
        '<span>House style</span></a>'
        f'<nav class="hk-appbar__nav" aria-label="House pages">{nav_html}</nav></header>'
        f"{band}{where}{body}"
        f'<footer class="guide-ft"><p>Built from this repository\'s own files by <code>{esc(f["generator"])}</code>. '
        "A gap marked “not wired” has no source yet; it is never a zero.</p></footer>"
        "</body></html>\n"
    )


def _where(now: str, sub: str, prev: tuple[str, str] | None, nxt: tuple[str, str] | None) -> str:
    go = ""
    if prev:
        go += f'<a href="{esc(prev[1])}" rel="prev" aria-label="Back to {esc(prev[0])}">&larr; <span>{esc(prev[0])}</span></a>'
    if nxt:
        go += f'<a href="{esc(nxt[1])}" rel="next" aria-label="On to {esc(nxt[0])}">&rarr; <span>{esc(nxt[0])}</span></a>'
    go_html = f'<span class="hk-where__go">{go}</span>' if go else ""
    return (f'<nav class="hk-where" aria-label="You are here"><span class="hk-where__k">You are at</span>'
            f'<b class="hk-where__now">{esc(now)} <span>· {esc(sub)}</span></b>{go_html}</nav>')


def _titleblock(f: dict[str, Any], status: str) -> str:
    cells = [("DWG", f["dwg"]), ("REV", f["rev"]), ("SCALE", f.get("scale", "NTS")), ("STATUS", status)]
    return '<dl class="hk-title-block">' + "".join(f"<div><dt>{k}</dt><dd>{esc(v)}</dd></div>" for k, v in cells) + "</dl>"


def _top(kicker: list[str], h1: str, flags: list[str]) -> str:
    k = "".join(f"<span>{esc(x)}</span>" for x in kicker)
    fl = "".join(f'<span class="hk-flag">{esc(x)}</span>' for x in flags)
    return (f'<div class="hk-board__top"><div><p class="hk-kicker">{k}</p><h1 id="board-h" class="hk-board__head">{h1}</h1></div>'
            f'<div class="hk-board__meta">{fl}</div></div>')


def _counts(items: list[tuple[str, Any, str]]) -> str:
    out = []
    for lbl, v, sub in items:
        if v is None:
            out.append(f'<div data-state="notrun"><dt>{esc(lbl)}</dt><dd><b class="hk-fig">Not wired</b><span>{esc(sub)}</span></dd></div>')
        else:
            out.append(f'<div><dt>{esc(lbl)}</dt><dd><b class="hk-fig">{esc(v)}</b><span>{esc(sub)}</span></dd></div>')
    return f'<dl class="hk-counts" aria-label="Counts">{"".join(out)}</dl>'


def _rows(rows: list[tuple[str, Any, str, str]], label: str, show_src: bool = True) -> str:
    """Ruled rows: name, value, where it comes from, and a pill saying how it is known."""
    out = []
    for i, (lbl, v, kind, src) in enumerate(rows):
        unknown = kind == "unknown" or v is None or v == ""
        st = ' data-state="notrun"' if unknown else ""
        disc = f'<span class="hk-disc{" hk-disc--open" if unknown else ""}" aria-hidden="true">{i + 1}</span>'
        shown = esc(src) if unknown else (f"{esc(v)}{(' · ' + esc(src)) if src and show_src else ''}")
        # name and value are separate blocks (the value is a <p>), so a reader, and a sentence count, never runs them together
        out.append(f'<li{st}>{disc}<div><b>{esc(lbl)}</b><p class="hk-mono">{shown}</p></div>{pill("unknown" if unknown else kind)}</li>')
    return f'<ol class="hk-rows" aria-label="{esc(label)}">{"".join(out)}</ol>'


def _live(cfg: dict[str, Any] | None, depth: int) -> str:
    if not cfg:
        return ""
    data = dict(cfg)
    if data.get("src", "").startswith("guide:"):
        data["src"] = "../" * depth + data["src"][4:]
    raw = json.dumps(data, sort_keys=True).replace("</", "<\\/")
    shown_src = cfg.get("shown") or cfg["src"].replace("guide:", "/guide/")
    return (
        '<section class="hk-panel" aria-labelledby="live-h">'
        f'<div class="hk-panel__head"><p class="hk-kicker">Live · {esc(cfg.get("method", "GET"))} <code>{esc(shown_src)}</code></p></div>'
        f'<h2 id="live-h" class="hk-panel__sub">{esc(cfg["title"])}</h2>'
        f'<div class="guide-live" data-live aria-live="polite"><script type="application/json" class="live-cfg">{raw}</script>'
        '<div class="st st-loading hk-zone" role="status"><span><b>Loading.</b> Asking the backend now.</span></div>'
        '<div class="st st-error" hidden><p class="err-msg"></p><button type="button" class="hk-btn retry">Try again</button></div>'
        f'<div class="st st-empty hk-zone" hidden><span><b>Nothing to show.</b> {esc(cfg.get("empty", "The backend answered with nothing."))}</span></div>'
        '<dl class="st st-ok hk-kv" hidden></dl>'
        '<noscript><p>This panel asks the backend from your browser; it needs scripting.</p></noscript></div>'
        f'<p class="guide-note">{esc(cfg.get("note", ""))}</p></section>'
    )


# --------------------------------------------------------------------------------------------- workbenches
# Workbench pages are shells with no data in them: every figure comes from a gated backend call made by the browser
# with the staff key, so the HTML itself is safe to serve without a key. Pages are still marked internal and noindex.
def keybar(header: str = "X-SSF-API-Key") -> str:
    return (
        f'<section class="hk-panel guide-keybar" data-keybar data-header="{esc(header)}" aria-labelledby="kb-h">'
        '<h2 id="kb-h" class="hk-panel__sub">Staff key</h2>'
        '<form class="guide-form" autocomplete="off">'
        '<label>Kind <select name="kind"><option value="apikey">API key</option><option value="token">Token</option></select></label>'
        '<label>Key <input name="key" type="password" spellcheck="false" autocomplete="off"></label>'
        '<button type="submit" class="hk-btn">Use this key</button>'
        '<button type="button" class="hk-btn hk-btn--ghost kb-forget">Forget it</button></form>'
        '<p class="kb-say guide-note" aria-live="polite"></p>'
        '<p class="guide-note">Kept in this browser tab only and sent as a header. Chip figures load only after the server accepts it.</p>'
        "</section>"
    )


def _field(fd: dict[str, Any]) -> str:
    """One form input. Never put a chip figure in `value`: use the panel's prefill so defaults load behind the key."""
    name, label, kind = fd["name"], fd["label"], fd.get("type", "number")
    if kind == "select":
        opts = "".join(f'<option value="{esc(o)}">{esc(o)}</option>' for o in fd.get("options", []))
        ctl = f'<select name="{esc(name)}">{opts}</select>'
    else:
        attrs = "".join(f' {k}="{esc(fd[k])}"' for k in ("min", "max", "step", "placeholder") if k in fd)
        val = f' value="{esc(fd["value"])}"' if "value" in fd else ""
        ctl = f'<input name="{esc(name)}" type="{esc(kind)}"{attrs}{val}{" required" if fd.get("required") else ""}>'
    hint = f'<small>{esc(fd["hint"])}</small>' if fd.get("hint") else ""
    return f"<label>{esc(label)} {ctl}{hint}</label>"


def action_panel(a: dict[str, Any]) -> str:
    """A backend action as a panel: idle, loading, populated, empty, needs-a-key, or error with retry.

    a: id, title, src (absolute URL path), method, shown (path to print), button, fields (form inputs), prefill
    ({src, fields: {input: json path}}), show ([label, json path] rows), table ({path, cols, caption, max}),
    emptyIf (json path that must be truthy), empty, note, auto (run on page load), timeout (s), kicker.
    """
    cfg = {k: a[k] for k in ("src", "method", "shown", "prefill", "emptyIf", "timeout", "table") if k in a}
    cfg["fields"] = a.get("show", [])
    raw = json.dumps(cfg, sort_keys=True).replace("</", "<\\/")
    hid = f'act-{a["id"]}'
    form_fields = "".join(_field(fd) for fd in a.get("fields", []))
    form = (f'<form class="act-form guide-form">{form_fields}'
            f'<button type="submit" class="hk-btn">{esc(a.get("button", "Run"))}</button></form>')
    auto = " data-auto" if a.get("auto") else ""
    idle = "Loading." if a.get("auto") else "Not run yet. Press the button to ask the backend."
    return (
        f'<section class="hk-panel guide-act" id="{esc(hid)}" aria-labelledby="{esc(hid)}-h">'
        f'<div class="hk-panel__head"><p class="hk-kicker">{esc(a.get("kicker", a.get("method", "GET")))} '
        f'<code>{esc(a.get("shown", a["src"]))}</code></p></div>'
        f'<h2 id="{esc(hid)}-h" class="hk-panel__sub">{esc(a["title"])}</h2>'
        f'<div class="guide-live" data-action{auto} data-state="idle" aria-live="polite">'
        f'<script type="application/json" class="act-cfg">{raw}</script>{form}'
        f'<div class="st st-idle hk-zone"><span><b>{"Loading." if a.get("auto") else "Not run."}</b> {esc(idle if not a.get("auto") else "Asking the backend now.")}</span></div>'
        '<div class="st st-loading hk-zone" role="status" hidden><span><b>Working.</b> The backend is running this now.</span></div>'
        '<div class="st st-needkey hk-zone" hidden><span><b>Needs a staff key.</b> The server refused without one. '
        'Set it in the Staff key panel; this panel retries by itself.</span></div>'
        '<div class="st st-error" hidden><p class="err-msg"></p><button type="button" class="hk-btn retry">Try again</button></div>'
        f'<div class="st st-empty hk-zone" hidden><span><b>Nothing to show.</b> {esc(a.get("empty", "The backend answered with nothing."))}</span></div>'
        '<div class="st st-ok" hidden></div>'
        '<noscript><p>This panel asks the backend from your browser; it needs scripting.</p></noscript></div>'
        f'<p class="guide-note">{esc(a.get("note", ""))}</p></section>'
    )


def bench_page(f: dict[str, Any], *, title: str, depth: int, kicker: list[str], h1: str, flags: list[str],
               lead: str, panels: list[str], side: str, where: str = "", fig: str = "") -> str:
    """A workbench: heading, title block, optional drawing, key bar, then one panel per backend action."""
    top = _top(kicker, h1, flags)
    body = (f'<main id="main" class="hk-board"><div class="hk-board__body"><section aria-labelledby="board-h">{top}'
            f'{_titleblock(f, "WORKBENCH · LIVE")}{f"<div class=hk-board__lead>{fig}</div>" if fig else ""}'
            f'<p class="guide-lead">{lead}</p></section>{keybar(f.get("key_header", "X-SSF-API-Key")) if f.get("key_header", "X-SSF-API-Key") else ""}<div class="guide-acts">{"".join(panels)}</div></div>'
            f'<aside class="hk-board__side" aria-label="Side panel">{side}</aside></main>')
    return _shell(f, title=title, depth=depth, active="bench", body=body, internal=f.get("bench_internal", True), where=where)


def _board(top: str, tb: str, fig: str, counts: str, body: str, side: str) -> str:
    return (f'<main id="main" class="hk-board"><div class="hk-board__body"><section aria-labelledby="board-h">{top}{tb}'
            f'<div class="hk-board__lead">{fig}</div></section>{counts}{body}</div>'
            f'<aside class="hk-board__side" aria-label="Side panel">{side}</aside></main>')


# --------------------------------------------------------------------------------------------- pages
def _groups(startups: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    g: dict[str, list[dict[str, Any]]] = {}
    for s in startups:
        g.setdefault(s["group_name"], []).append(s)
    return g


def render_index(f: dict[str, Any], startups: list[dict[str, Any]]) -> str:
    n = len(startups)
    groups = _groups(startups)
    if n and all(s.get("art") for s in startups):
        cards = "".join(
            f'<li class="guide-card" data-hk-scope><div class="guide-card__art">{s["art"]}</div>'
            f'<p class="guide-card__k">{esc(s["group_name"])}</p>'
            f'<h3 class="guide-card__h"><a href="startups/{esc(s["slug"])}.html">{esc(s["name"])}</a></h3>'
            f'<p class="guide-card__st">{esc(s["stage"])}</p>'
            + ('<ul class="guide-card__go" aria-label="Its pages">' + "".join(
                f'<li><a href="{esc(href)}">{esc(lbl)}</a></li>' for lbl, href in s.get("pages", [])) + "</ul>" if s.get("pages") else "")
            + "</li>" for s in startups)
        lists = f'<ul class="guide-cards" aria-label="Startups">{cards}</ul>'
    elif n:
        lists = ""
        for gi, (g, items) in enumerate(groups.items()):
            rows = "".join(
                f'<li><span class="hk-disc" aria-hidden="true">{i + 1}</span><div><b><a href="startups/{esc(s["slug"])}.html">{esc(s["name"])}</a></b>'
                f'<span class="hk-mono">{esc(s["stage"])}</span></div><span class="hk-pill">Sheet</span></li>'
                for i, s in enumerate(items)
            )
            lists += (f'<details class="hk-fold"{" open" if gi == 0 else ""}><summary><span>{esc(g)} · {len(items)}</span></summary>'
                      f'<div class="hk-fold__body"><ol class="hk-rows" aria-label="{esc(g)}">{rows}</ol></div></details>')
    else:
        lists = (f'<div class="hk-zone"><span><b>No startups found.</b> The generator looked in {esc(f["source_desc"])} '
                 "and found none.</span></div>")
    top = _top([f["name"], "Factory index"], f["h1"], ["Read from repo files", "Chip figures: internal only" if f.get("chip") else "Public"])
    counts = _counts([("Startups", n, "counted from the repo")] +
                     [(g, len(v), "sheet" if len(v) == 1 else "sheets") for g, v in list(groups.items())[:3]] +
                     [("Measured", None, "no lab capture in the repo")])
    body = (f'<section class="guide-sec" aria-labelledby="st-h"><h2 id="st-h" class="hk-panel__sub">Every startup has its own sheet '
            f'<span>· {n} in all</span></h2>{lists}'
            f'<p class="guide-note">The same list as data: <a href="api/startups.json">api/startups.json</a></p></section>')
    side = (f'<section class="hk-panel" aria-labelledby="f-h"><p class="hk-kicker">The factory</p>'
            f'<h2 id="f-h" class="hk-panel__title">{esc(f["lead"])}</h2>'
            + _rows([(g, f"{len(v)} sheet{'' if len(v) == 1 else 's'}", "worked out", "") for g, v in groups.items()], "Groups")
            + (f'<div class="hk-panel__acts"><a class="hk-btn hk-btn--line" href="{esc(f["bench"])}">Open the factory console (staff)</a></div>'
               if f.get("bench") else "") + "</section>"
            + _live(f.get("live"), 0))
    page = _board(top, _titleblock(f, f["status"]), draw_floor(f, f["focus"], f["caption"]), counts, body, side)
    where = _where("Factory index", f"{n} startups", None, ("Evidence", "evidence.html"))
    return _shell(f, title=f"{f['name']} · Guide factory index", depth=0, active="index", body=page, internal=False, where=where)


def render_sheet(f: dict[str, Any], s: dict[str, Any], startups: list[dict[str, Any]] | None = None) -> str:
    startups = startups or [s]
    idx = next((i for i, x in enumerate(startups) if x["slug"] == s["slug"]), 0)
    prev = (startups[idx - 1]["name"], f"{startups[idx - 1]['slug']}.html") if idx > 0 else ("Factory", "../index.html")
    nxt = (startups[idx + 1]["name"], f"{startups[idx + 1]['slug']}.html") if idx + 1 < len(startups) else None
    where = _where(f"Startup {idx + 1} of {len(startups)}", s["name"], prev, nxt)
    top = _top([f["name"], s["group_name"], "Startup sheet"],
               f'{esc(s["name"])}, <em>{esc(s.get("h1_turn", "on one sheet"))}.</em>', [s["stage"]])
    ev = s["evidence"]
    counts = _counts([(lbl, v if kind != "unknown" else None, EV_WORDS.get(kind, kind).lower()) for lbl, v, kind, _src in ev][:5])
    qs = "".join(f"<li>{esc(q)}</li>" for q in s["questions"]) or "<li>None raised by the files.</li>"
    src = "".join(f"<li><code>{esc(p)}</code></li>" for p in s["sources"])
    internal_link = (f'<div class="hk-panel__acts"><a class="hk-btn hk-btn--line" href="../internal/{esc(s["slug"])}.html">'
                     "Open the internal sheet (chip figures)</a></div>") if s.get("internal") else ""
    if s.get("pages"):
        internal_link = ('<ul class="guide-pages" aria-label="Its pages">' + "".join(
            f'<li><a href="../{esc(href)}">{esc(lbl)}</a></li>' for lbl, href in s["pages"]) + "</ul>") + internal_link
    if s.get("bench"):
        internal_link += (f'<div class="hk-panel__acts"><a class="hk-btn hk-btn--line" href="../{esc(s["bench"])}">'
                          "Open its workbench (staff)</a></div>")
    body = (
        '<section class="guide-sec" aria-labelledby="w-h"><h2 id="w-h" class="hk-panel__sub">What it builds</h2>'
        f'<p class="guide-read">{esc(s["builds"])}</p></section>'
        '<section class="guide-sec" aria-labelledby="e-h"><h2 id="e-h" class="hk-panel__sub">Evidence <span>· how each value is known</span></h2>'
        f'{_rows([(lbl, v, kind, src2) for lbl, v, kind, src2 in ev], "Evidence")}</section>'
        '<section class="guide-sec" aria-labelledby="q-h"><h2 id="q-h" class="hk-panel__sub">Open questions '
        f'<span>· {len(s["questions"])} the files do not answer</span></h2><ol class="guide-qs">{qs}</ol></section>'
        '<section class="guide-sec" aria-labelledby="s-h"><h2 id="s-h" class="hk-panel__sub">Read from these files</h2>'
        f'<details class="hk-fold"><summary><span>{len(s["sources"])} files</span></summary><div class="hk-fold__body">'
        f'<ul class="guide-srcs">{src}</ul></div></details></section>'
    )
    side = (f'<section class="hk-panel" aria-labelledby="p-h"><div class="hk-panel__head"><p class="hk-kicker">Stage</p>'
            f'<span class="hk-stamp hk-stamp--rect">{esc(s.get("stamp", "From files"))}</span></div>'
            f'<h2 id="p-h" class="hk-panel__title">{esc(s["stage"])}</h2>'
            f'{_rows([(lbl, v, "sourced", src2) for lbl, v, src2 in s["facts"]], "Facts", show_src=False)}{internal_link}</section>'
            + _live(s.get("live"), 1))
    page = _board(top, _titleblock(f, f["status"]), draw_floor(f, s["group"], f"Where {s['name']} sits in {f['name']}."),
                  counts, body, side)
    return _shell(f, title=f"{s['name']} · startup sheet · {f['name']}", depth=1, active="", body=page, internal=False, where=where)


def render_internal(f: dict[str, Any], s: dict[str, Any]) -> str:
    it = s["internal"]
    rows = [(lbl, (f"{v} {u}".strip() if v not in (None, "") else None), "sourced", src) for lbl, v, u, src in it["figures"]]
    where = _where("Internal sheet", s["name"], (s["name"], f"../startups/{s['slug']}.html"), None)
    body = (
        '<main id="main" class="guide-plain"><section aria-labelledby="board-h">'
        f'{_top([f["name"], s["group_name"], "Internal"], f"{esc(s["full_name"])}, <em>internal.</em>", ["Internal only"])}'
        f'<p class="guide-read">{esc(it.get("lead", ""))}</p>'
        f'<section class="hk-panel" aria-labelledby="i-h"><h2 id="i-h" class="hk-panel__sub">Chip figures <span>· from the spec file</span></h2>'
        f'{_rows(rows, "Chip figures")}</section></section></main>'
    )
    return _shell(f, title=f"INTERNAL · {s['name']} · {f['name']}", depth=1, active="", body=body, internal=True, where=where)


def render_evidence(f: dict[str, Any], startups: list[dict[str, Any]]) -> str:
    # one catch = a claim, then term/value rows: where the README says it, where the code says otherwise, and its status
    catches = "".join(
        f'<li><b>{esc(c["claim"])}.</b><dl>'
        f'<dt>README, {esc(c["said_at"])}</dt><dd>{esc(c["said"])}</dd>'
        f'<dt>Code, {esc(c["code_at"])}</dt><dd>{esc(c["code"])}</dd>'
        f'<dt>Status</dt><dd><span class="guide-status">{esc(c["status"])}</span></dd></dl></li>'
        for c in f["catches"]
    )
    corrected = "".join(f"<li>{esc(x)}</li>" for x in f["corrected"]) or "<li>Nothing yet.</li>"
    kinds: dict[str, int] = {}
    for s in startups:
        for _l, _v, k, _src in s["evidence"]:
            kinds[k] = kinds.get(k, 0) + 1
    notw = "".join(f'<li data-state="notrun"><span class="hk-disc hk-disc--open" aria-hidden="true">?</span><div><b>{esc(x)}</b></div>'
                   f'{pill("unknown")}</li>' for x in f.get("not_wired", []))
    top = _top([f["name"], "Evidence"], "What the README says, <em>and what the code does.</em>", ["README against code"])
    counts = _counts([("Catches", len(f["catches"]), "README against code"), ("Corrected", len(f["corrected"]), "README lines fixed")]
                     + [(EV_WORDS.get(k, k), kinds.get(k, 0), "values on sheets") for k in ("sourced", "worked out")]
                     + [("Not wired", kinds.get("unknown", 0), "gaps on sheets, never zeros")])
    body = (f'<section class="guide-sec" aria-labelledby="c-h"><h2 id="c-h" class="hk-panel__sub">Honesty catches '
            f'<span>· {len(f["catches"])}</span></h2><ol class="guide-catches">{catches}</ol></section>'
            f'<section class="guide-sec" aria-labelledby="r-h"><h2 id="r-h" class="hk-panel__sub">Corrected</h2>'
            f'<ul class="guide-qs">{corrected}</ul></section>')
    side = (f'<section class="hk-panel" aria-labelledby="n-h"><p class="hk-kicker">No source yet</p>'
            f'<h2 id="n-h" class="hk-panel__title">Not wired</h2><ol class="hk-rows">{notw or "<li>Nothing.</li>"}</ol></section>')
    page = _board(top, _titleblock(f, f["status"]), draw_floor(f, f["focus"], f["caption"]), counts, body, side)
    where = _where("Evidence", "README against code", ("Factory", "index.html"), None)
    return _shell(f, title=f"{f['name']} · Guide evidence", depth=0, active="evidence", body=page, internal=False, where=where)


def listing(f: dict[str, Any], startups: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "schema": "guide.startup-sheets/v1",
        "factory": f["name"],
        "source": f["source_desc"],
        "total": len(startups),
        "startups": [{"slug": s["slug"], "name": s["name"], "group": s["group_name"], "stage": s["stage"],
                      "sheet": f"startups/{s['slug']}.html", **({"bench": s["bench"]} if s.get("bench") else {}),
                      **({"pages": [href for _lbl, href in s["pages"]]} if s.get("pages") else {})}
                     for s in startups],
        **({"bench": f["bench"]} if f.get("bench") else {}),
    }


# --------------------------------------------------------------------------------------------- routing
def resolve(rel: str, load: Callable[[], tuple[dict[str, Any], list[dict[str, Any]]]]) -> tuple[int, bytes, str]:
    """Map a path under /guide/ to (status, body, content type). `load` re-reads the repo files on each call."""
    rel = rel.lstrip("/")
    page = "text/html; charset=utf-8"
    if rel.startswith("assets/"):
        root = ASSETS.resolve()
        target = (root / rel[len("assets/"):]).resolve()
        if root in target.parents and target.is_file() and target.suffix in (".css", ".js", ".woff2", ".txt"):
            ctype = {".woff2": "font/woff2", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
                     ".txt": "text/plain; charset=utf-8"}.get(target.suffix) or mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            return 200, target.read_bytes(), ctype
        f, _st = load()
        return 404, _not_found(f, rel).encode(), page
    f, st = load()
    if rel in ("", "index.html"):
        return 200, render_index(f, st).encode(), page
    if rel == "evidence.html":
        return 200, render_evidence(f, st).encode(), page
    if rel == "api/startups.json":
        return 200, json.dumps(listing(f, st), indent=2).encode(), "application/json; charset=utf-8"
    for prefix in ("startups/", "internal/"):
        if rel.startswith(prefix) and rel.endswith(".html"):
            slug = rel[len(prefix):-5]
            for s in st:
                if s["slug"] == slug:
                    if prefix == "startups/":
                        return 200, render_sheet(f, s, st).encode(), page
                    if s.get("internal"):
                        return 200, render_internal(f, s).encode(), page
    return 404, _not_found(f, rel).encode(), page


def is_internal(rel: str) -> bool:
    return rel.lstrip("/").startswith("internal/")


def _not_found(f: dict[str, Any], rel: str) -> str:
    depth = 1 if rel.startswith(("startups/", "internal/")) and rel.count("/") == 1 else 0
    up = "../" * depth
    body = (f'<main id="main" class="guide-plain"><p class="hk-kicker"><span>Not found</span></p><h1 class="hk-board__head">No sheet <em>here.</em></h1>'
            f'<p class="guide-read">Nothing in this repository makes <code>{esc(rel)}</code>.</p>'
            f'<p><a class="hk-btn" href="{up}index.html">Back to the factory index</a></p></main>')
    return _shell(f, title=f"Not found · {f['name']}", depth=depth, active="", body=body, internal=False)


def export(out_dir: Path, load: Callable[[], tuple[dict[str, Any], list[dict[str, Any]]]], *, include_internal: bool = False) -> int:
    """Write every page to out_dir (static hosting). Internal sheets only when asked."""
    import shutil

    f, st = load()
    (out_dir / "startups").mkdir(parents=True, exist_ok=True)
    (out_dir / "api").mkdir(exist_ok=True)
    (out_dir / "index.html").write_text(render_index(f, st), encoding="utf-8")
    (out_dir / "evidence.html").write_text(render_evidence(f, st), encoding="utf-8")
    (out_dir / "api" / "startups.json").write_text(json.dumps(listing(f, st), indent=2), encoding="utf-8")
    for s in st:
        (out_dir / "startups" / f"{s['slug']}.html").write_text(render_sheet(f, s, st), encoding="utf-8")
        if include_internal and s.get("internal"):
            (out_dir / "internal").mkdir(exist_ok=True)
            (out_dir / "internal" / f"{s['slug']}.html").write_text(render_internal(f, s), encoding="utf-8")
    shutil.copytree(ASSETS, out_dir / "assets", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("*.py", "__pycache__", "guards", "*.md"))
    return len(st)


# --------------------------------------------------------------------------------------------- scrubbing
_STD_PREFIX = re.compile(r"^(ISO|IEC|IEEE|AEC|UL|FIPS|JEDEC|MIL|SEMI|NIST|3GPP|FDA|CFR|RISC-V|UCIe|CXL|PCIe|SG13G2)", re.I)


def scrub_names(text: str, deny: set[str]) -> str:
    """Drop parentheticals (where the repos keep reference company names) and any word on the deny list."""
    t = re.sub(r"\s*\([^)]*\)", "", text or "")
    for w in sorted(deny, key=len, reverse=True):
        t = re.sub(r"(?<![\w-])" + re.escape(w) + r"(?![\w])", "", t)
    t = re.sub(r"\s*/\s*(?=[\s,.&]|$)", " ", t)
    return re.sub(r"\s{2,}", " ", t).strip(" ,;/-")


def public_text(text: str, deny: set[str]) -> str:
    """Public copy: names scrubbed and every figure-bearing word removed (no chip figures on public pages)."""
    t = scrub_names(text, deny)
    words: list[str] = []
    prev = ""
    for w in t.split():
        if re.search(r"\d", w) and not (_STD_PREFIX.match(w) or _STD_PREFIX.match(prev)):
            prev = w
            continue
        words.append(w)
        prev = w
    t = " ".join(words)
    t = re.sub(r"(?<![\w-])(Sub|sub)-(m?W|ns|us|µs|mV|uV|pJ|fJ)\b", "", t)
    t = re.sub(r"\b(Sub|sub|Ultra|ultra)-?\s+(?=[a-z])", "", t)
    t = re.sub(r"\s+([,.;])", r"\1", t)
    t = re.sub(r"(^|\s)[-/&,]+(?=\s|$)", " ", t)
    return re.sub(r"\s{2,}", " ", t).strip(" ,;/-&")
