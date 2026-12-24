"""House-style charts for Guide pages, drawn server-side as SVG (no scripts, no images).

The grammar follows the house-style atlas: ruled axes, direct labels on leaders (no legends), one rust mark for
the one thing in focus, missing values as a hatched dashed ghost marked "not wired" (never a zero), a FIG plate with
one evidence label, and a data table for screen readers. Every chart is drawn twice: a wide variant (960 units) and a
compact one (360 units); guide.css picks one by the figure's own width (a container query) and caps how far each may
grow, so the smallest type renders at 14 px or more on both.

Evidence labels are the house kit's five (`LABELS`), one per figure, marked data-hk-label. A chart of numbers the code
works out (a model run, a readiness score counted from files) is a "Planning estimate"; a made-up signal or a simulated
trial drawn to show a shape is "Illustrative". Each figure is its own data-hk-scope: one rust mark per drawing.

Public pages may only chart counts that are not chip figures (tests, evidence kinds, steps, questions). Chip figures
(power, area, speed, cost, yield ...) belong on internal pages only.

    from . import guide_charts as ch
    ch.hbar([("Tests", 12), ("Spec", None)], focus=0, title=..., caption=..., n=2, unit="tests")
    ch.iso_columns(...)  ch.line(...)  ch.gantt(...)  ch.grid(...)  ch.ladder(...)  ch.waterfall(...)
"""

from __future__ import annotations

import html
import importlib
import itertools
import math
from typing import Any, Sequence

from . import guide_core as core

_scene = importlib.import_module("drawkit.scene")  # vendored house-kit, already on sys.path via guide_core
WIDE, COMPACT = 960, 360
_uid = itertools.count(1)
LABELS = ("Planning estimate", "Planning example", "Borrowed reference", "Illustrative", "Teaching example")
# Older label words, still accepted from callers and shown as the kit label that keeps their meaning: both name values
# the code works out (counted from the repo's files, or returned by the running backend), never a measurement.
LEGACY_LABELS = {"Counted from files": "Planning estimate", "From the running backend": "Planning estimate"}


def esc(s: Any) -> str:
    return html.escape("" if s is None else str(s), quote=True)


def fmt(v: Any, unit: str = "") -> str:
    """Numbers for labels: no false precision, thousands separated, the unit after a thin space."""
    if v is None or v == "":
        return "—"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, (int, float)):
        a = abs(v)
        if a >= 1e9:
            s = f"{v / 1e9:.3g} bn"
        elif a >= 1e6:
            s = f"{v / 1e6:.3g} m"
        elif a >= 10000:
            s = f"{v:,.0f}"
        elif a >= 100 or float(v).is_integer():
            s = f"{v:,.0f}" if float(v).is_integer() else f"{v:,.1f}"
        else:
            s = f"{v:.3g}"
        return f"{s} {unit}" if unit else s
    return str(v)


# --------------------------------------------------------------------------------------------- svg primitives
def _open(uid: str, w: float, h: float, aria: str, variant: str) -> str:
    return (f'<svg class="s2c-svg s2c-{variant}" viewBox="0 0 {w:.0f} {h:.0f}" role="img" aria-label="{esc(aria)}" '
            f'focusable="false" preserveAspectRatio="xMidYMid meet"><defs>'
            f'<pattern id="{uid}-h" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            f'<rect class="s2c-hg" width="6" height="6"/><path class="s2c-hl" d="M0 0V6"/></pattern>'
            f'<pattern id="{uid}-r" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            f'<rect class="s2c-hg" width="6" height="6"/><path class="s2c-hr" d="M0 0V6"/></pattern></defs>')


def _t(x: float, y: float, s: Any, cls: str = "s2c-tx", anchor: str = "", extra: str = "") -> str:
    a = f' text-anchor="{anchor}"' if anchor else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}"{a}{extra}>{esc(s)}</text>'


def _l(x1: float, y1: float, x2: float, y2: float, cls: str = "s2c-rule") -> str:
    return f'<path class="{cls}" d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}"/>'


def _r(x: float, y: float, w: float, h: float, cls: str, extra: str = "") -> str:
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(0, w):.1f}" height="{max(0, h):.1f}" class="{cls}"{extra}/>'


def _ghost(uid: str, x: float, y: float, w: float, h: float) -> str:
    return _r(x, y, w, h, "s2c-ghost", f' fill="url(#{uid}-h)"')


def _ticks(lo: float, hi: float, n: int = 4) -> list[float]:
    if hi <= lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=raw)
    start = math.floor(lo / step) * step
    out, v = [], start
    while True:
        out.append(round(v, 10))
        if v >= hi - step * 1e-9:
            return out
        v += step


def _wrap(s: str, n: int) -> list[str]:
    words, lines, cur = str(s).split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > n:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + ([cur] if cur else [])


# --------------------------------------------------------------------------------------------- figure shell
def figure(*, n: int, title: str, caption: str, label: str, wide: str, compact: str, table: str, focus: str = "") -> str:
    """The FIG plate: both drawings, the caption ("FIG. n — … Rust: …"), one evidence label, a screen-reader table."""
    label = LEGACY_LABELS.get(label, label)
    if label not in LABELS:
        raise ValueError(f"evidence label must be one of {LABELS}")
    rust = f" Rust: {focus}." if focus else ""
    return (f'<figure class="s2c-fig" data-hk-scope><div class="s2c-frame" tabindex="0" role="group" aria-label="{esc(title)}">'
            f'{wide}{compact}</div>'
            f'<figcaption class="s2c-cap"><span class="s2c-plate">FIG. {n}</span><span class="s2c-captx">— {esc(caption)}{esc(rust)}</span>'
            f'<span class="hk-pill" data-hk-label>{esc(label)}</span></figcaption>'
            f'<details class="hk-fold s2c-data"><summary>The numbers behind this figure</summary>{table}</details></figure>')


def _table(head: Sequence[str], rows: Sequence[Sequence[Any]], caption: str) -> str:
    th = "".join(f'<th scope="col">{esc(h)}</th>' for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in rows)
    return (f'<div class="guide-tablewrap"><table class="guide-table"><caption>{esc(caption)}</caption>'
            f"<thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>")


# --------------------------------------------------------------------------------------------- charts
def hbar(rows: Sequence[tuple[str, float | None]], *, focus: int | None, title: str, caption: str, n: int,
         unit: str = "", label: str = "Planning estimate", note_missing: str = "not wired") -> str:
    """Horizontal bars, one per row, labelled directly. None is drawn as a hatched ghost, never as zero."""
    vals = [v for _, v in rows if isinstance(v, (int, float))]
    hi = max(vals) if vals else 1
    hi = hi if hi > 0 else 1

    def draw(W: int, variant: str) -> str:
        uid = f"c{next(_uid)}"
        small = W == COMPACT
        lab_w = 0 if small else 260
        bar_x, bar_w = lab_w + (0 if small else 16), W - lab_w - (110 if not small else 70) - (0 if small else 16)
        row_h = 52 if small else 40
        h = 16 + row_h * len(rows) + 30
        out = [_open(uid, W, h, title, variant)]
        for i, (name, v) in enumerate(rows):
            y = 14 + i * row_h
            by = y + (22 if small else 8)
            out.append(_t(0 if small else lab_w, y + (14 if small else 26), name, "s2c-tx" + (" s2c-b" if i == focus else ""),
                          "" if small else "end"))
            if v is None:
                out.append(_ghost(uid, bar_x, by, bar_w * .35, 20))
                out.append(_t(bar_x + bar_w * .35 + 8, by + 15, f"— · {note_missing}", "s2c-mute"))
                continue
            wv = bar_w * (v / hi) if hi else 0
            out.append(_r(bar_x, by, max(wv, 1.5), 20, "s2c-bar s2c-focus" if i == focus else "s2c-bar"))
            out.append(_t(bar_x + max(wv, 1.5) + 8, by + 15, fmt(v, unit), "s2c-num" + (" s2c-rust" if i == focus else "")))
        out.append(_l(bar_x, 8, bar_x, h - 24, "s2c-axis"))
        out.append("</svg>")
        return "".join(out)

    tab = _table(["Item", unit or "Value"], [(nm, fmt(v)) for nm, v in rows], title)
    return figure(n=n, title=title, caption=caption, label=label, wide=draw(WIDE, "w"), compact=draw(COMPACT, "c"),
                  table=tab, focus=rows[focus][0] if focus is not None and rows else "")


def iso_columns(rows: Sequence[tuple[str, float | None]], *, focus: int | None, title: str, caption: str, n: int,
                unit: str = "", label: str = "Planning estimate") -> str:
    """The signature 2.5D chart: one isometric column per row on a hatched slab, height to scale, the focus column in
    rust, a dashed ghost for a missing value. Labels sit in HTML under the drawing so they stay legible on phones."""
    S = _scene.Scene(14, gp=False)
    vals = [v for _, v in rows if isinstance(v, (int, float))]
    hi = max(vals) if vals else 1
    hi = hi if hi > 0 else 1
    k = len(rows)
    S.slab(-1, -1, k * 3 + 1.2, 4.6, .5, grid=1)
    for i, (name, v) in enumerate(rows):
        x = i * 3
        S.sub(f"col{i}")
        if v is None:
            S.ghost(x, .6, .5, 2, 2, 3)
            continue
        hgt = max(.25, 9.0 * v / hi)
        S.box(x, .6, .5, 2, 2, hgt, cls="focus" if i == focus else "", key=10 + i)
        if i == focus:
            S.halo((x + 1, 1.6, .5 + hgt), 1.8)
    svg = S.svg(title)
    keys = "".join(
        f'<li{" class=s2c-on" if i == focus else ""}><span class="s2c-k">{chr(65 + i)}</span><b>{esc(nm)}</b>'
        f'<span class="hk-mono">{esc(fmt(v, unit)) if v is not None else "— · not wired"}</span></li>'
        for i, (nm, v) in enumerate(rows))
    body = (f'<div class="s2c-iso">{svg}</div><ol class="s2c-keys" aria-label="Columns, left to right">{keys}</ol>')
    tab = _table(["Column", unit or "Value"], [(nm, fmt(v)) for nm, v in rows], title)
    return figure(n=n, title=title, caption=caption + " Columns left to right, A onward.", label=label, wide=body,
                  compact="", table=tab, focus=rows[focus][0] if focus is not None and rows else "")


def line(points: Sequence[tuple[float, float | None]], *, focus: int | None, title: str, caption: str, n: int,
         xlab: str, ylab: str, xunit: str = "", yunit: str = "", scatter: bool = False, label: str = "Planning estimate",
         names: Sequence[str] | None = None) -> str:
    """A line (or scatter) of x, y points. The focus point is rust with a leader to its label; gaps break the line."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points if p[1] is not None]
    x0, x1 = (min(xs), max(xs)) if xs else (0, 1)
    y0, y1 = (min(0, min(ys)), max(ys)) if ys else (0, 1)
    if x1 == x0:
        x1 = x0 + 1
    if y1 == y0:
        y1 = y0 + 1

    def draw(W: int, variant: str) -> str:
        uid = f"c{next(_uid)}"
        small = W == COMPACT
        H = 300 if small else 360
        L, R, T, B = (50 if small else 80), 20, 30, 58
        yt = _ticks(y0, y1, 3 if small else 4)
        ylo, yhi = yt[0], yt[-1]
        sx = lambda x: L + (W - L - R) * (x - x0) / (x1 - x0)  # noqa: E731
        sy = lambda y: H - B - (H - T - B) * (y - ylo) / (yhi - ylo or 1)  # noqa: E731
        out = [_open(uid, W, H, title, variant)]
        for t in yt:
            out.append(_l(L, sy(t), W - R, sy(t), "s2c-grid"))
            out.append(_t(L - 8, sy(t) + 5, fmt(t), "s2c-tick", "end"))
        for t in _ticks(x0, x1, 3 if small else 5):
            if x0 <= t <= x1:
                out.append(_t(sx(t), H - B + 22, fmt(t), "s2c-tick", "middle"))
        out.append(_l(L, H - B, W - R, H - B, "s2c-axis"))
        out.append(_t(W - R, H - 10, f"{xlab}{(' · ' + xunit) if xunit else ''}", "s2c-axl", "end"))
        out.append(_t(L, T - 12, f"{ylab}{(' · ' + yunit) if yunit else ''}", "s2c-axl"))
        if not scatter:
            seg: list[str] = []
            for x, y in points:
                if y is None:
                    if len(seg) > 1:
                        out.append(f'<path class="s2c-line" d="M{"L".join(seg)}"/>')
                    seg = []
                    continue
                seg.append(f"{sx(x):.1f} {sy(y):.1f}")
            if len(seg) > 1:
                out.append(f'<path class="s2c-line" d="M{"L".join(seg)}"/>')
        for i, (x, y) in enumerate(points):
            if y is None:
                out.append(_ghost(uid, sx(x) - 6, H - B - 24, 12, 24))
                continue
            cls = "s2c-dot s2c-focus" if i == focus else "s2c-dot"
            out.append(f'<circle class="{cls}" cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="{6 if i == focus else 4}"/>')
        if focus is not None and 0 <= focus < len(points) and points[focus][1] is not None:
            fx, fy = sx(points[focus][0]), sy(points[focus][1])
            lx = fx - 40 if fx > W * .6 else fx + 40
            ly = max(T + 14, fy - 40)
            out.append(_l(fx, fy, lx, ly, "s2c-lead"))
            name = (names[focus] + " · ") if names else ""
            out.append(_t(lx + (-6 if lx < fx else 6), ly - 6, f"{name}{fmt(points[focus][1], yunit)}",
                          "s2c-num s2c-halo", "end" if lx < fx else ""))
        out.append("</svg>")
        return "".join(out)

    head = [xlab, ylab] if not names else ["Point", xlab, ylab]
    rows = [((names[i],) if names else ()) + (fmt(x), fmt(y)) for i, (x, y) in enumerate(points)]
    tab = _table(head, rows, title)
    fname = (names[focus] if names else f"{xlab} {fmt(points[focus][0])}") if focus is not None and points else ""
    return figure(n=n, title=title, caption=caption, label=label, wide=draw(WIDE, "w"), compact=draw(COMPACT, "c"),
                  table=tab, focus=fname)


def gantt(tasks: Sequence[tuple[str, float, float | None]], *, focus: int | None, title: str, caption: str, n: int,
          unit: str = "weeks", label: str = "Planning estimate") -> str:
    """A schedule: one bar per task from start to end. A task with no end is a dashed ghost to the right edge."""
    ends = [e for _, s, e in tasks if e is not None] + [s for _, s, _ in tasks]
    hi = max(ends) if ends else 1

    def draw(W: int, variant: str) -> str:
        uid = f"c{next(_uid)}"
        small = W == COMPACT
        lab_w = 0 if small else 250
        x0, xw = lab_w + (14 if small else 16), W - lab_w - 20 - (14 if small else 16)
        row_h = 50 if small else 34
        H = 20 + row_h * len(tasks) + 36
        sx = lambda v: x0 + xw * v / (hi or 1)  # noqa: E731
        out = [_open(uid, W, H, title, variant)]
        for t in _ticks(0, hi, 3 if small else 6):
            if t <= hi:
                out.append(_l(sx(t), 10, sx(t), H - 30, "s2c-grid"))
                out.append(_t(sx(t), H - 10, fmt(t), "s2c-tick", "middle"))
        for i, (name, s, e) in enumerate(tasks):
            y = 14 + i * row_h
            by = y + (22 if small else 6)
            out.append(_t(0 if small else lab_w, y + (14 if small else 22), name, "s2c-tx" + (" s2c-b" if i == focus else ""),
                          "" if small else "end"))
            if e is None:
                gw = max(sx(hi) - sx(s), xw * .15)
                gx = min(sx(s), x0 + xw - gw)
                out.append(_ghost(uid, gx, by, gw, 18))
                out.append(_t(gx - 6, by + 14, "no end date", "s2c-mute", "end") if not small else "")
                continue
            out.append(_r(sx(s), by, max(sx(e) - sx(s), 3), 18, "s2c-bar s2c-focus" if i == focus else "s2c-bar"))
        out.append(_t(x0 - 14, H - 10, unit, "s2c-axl", "end") if not small else "")
        out.append("</svg>")
        return "".join(out)

    tab = _table(["Task", f"Start ({unit})", f"End ({unit})"], [(nm, fmt(s), fmt(e)) for nm, s, e in tasks], title)
    return figure(n=n, title=title, caption=caption, label=label, wide=draw(WIDE, "w"), compact=draw(COMPACT, "c"),
                  table=tab, focus=tasks[focus][0] if focus is not None and tasks else "")


def grid(rows: Sequence[str], cols: Sequence[str], cells: Sequence[Sequence[bool | None]], *, title: str, caption: str,
         n: int, row_lab: str, col_lab: str, yes: str = "passes", no: str = "fails", focus: tuple[int, int] | None = None,
         label: str = "Planning estimate") -> str:
    """A pass/fail grid (e.g. hot, cold and slow-chip tests): ink for yes, open paper for no, hatch for not run."""
    def draw(W: int, variant: str) -> str:
        uid = f"c{next(_uid)}"
        small = W == COMPACT
        L, T = (70 if small else 130), 40
        cw = (W - L - 10) / max(1, len(cols))
        ch_ = min(44.0, cw * .8)
        H = T + ch_ * len(rows) + 60
        out = [_open(uid, W, H, title, variant)]
        out.append(_t(L, 22, col_lab, "s2c-axl"))
        for j, c in enumerate(cols):
            out.append(_t(L + cw * j + cw / 2, T - 4 + ch_ * len(rows) + 22, c, "s2c-tick", "middle"))
        for i, r in enumerate(rows):
            out.append(_t(L - 8, T + ch_ * i + ch_ / 2 + 5, r, "s2c-tick", "end"))
            for j in range(len(cols)):
                v = cells[i][j] if j < len(cells[i]) else None
                x, y = L + cw * j + 2, T + ch_ * i + 2
                if v is None:
                    out.append(_ghost(uid, x, y, cw - 4, ch_ - 4))
                else:
                    cls = "s2c-cell-yes" if v else "s2c-cell-no"
                    if focus == (i, j):
                        cls += " s2c-focus"
                    out.append(_r(x, y, cw - 4, ch_ - 4, cls))
        out.append(_t(L, H - 12, f"Filled: {yes}. Open: {no}. Hatched: not run.", "s2c-mute"))
        out.append(_t(8, T - 14, row_lab, "s2c-axl") if not small else "")
        out.append("</svg>")
        return "".join(out)

    tab = _table([row_lab] + list(cols), [[r] + [("—" if v is None else (yes if v else no)) for v in cells[i]]
                                          for i, r in enumerate(rows)], title)
    fname = f"{rows[focus[0]]} × {cols[focus[1]]}" if focus else ""
    return figure(n=n, title=title, caption=caption, label=label, wide=draw(WIDE, "w"), compact=draw(COMPACT, "c"),
                  table=tab, focus=fname)


def ladder(steps: Sequence[tuple[str, str]], *, title: str, caption: str, n: int, label: str = "Planning estimate") -> str:
    """Stage ladder with no numbers (public-safe): each step is done (ink), now (rust) or open (hatched)."""
    def draw(W: int, variant: str) -> str:
        uid = f"c{next(_uid)}"
        small = W == COMPACT
        k = len(steps)
        if small:
            H = 30 + 54 * k
            out = [_open(uid, W, H, title, variant)]
            for i, (name, st) in enumerate(steps):
                y = 20 + 54 * i
                out.append(_l(20, y + 14, 20, y + 68, "s2c-rule") if i < k - 1 else "")
                out.append(_step(uid, 20, y + 14, st))
                out.append(_t(44, y + 19, name, "s2c-tx" + (" s2c-b" if st == "now" else "")))
                out.append(_t(44, y + 38, {"done": "done", "now": "here now", "open": "not yet"}[st], "s2c-mute"))
            out.append("</svg>")
            return "".join(out)
        H = 150
        out = [_open(uid, W, H, title, variant)]
        step_w = (W - 40) / max(1, k)
        for i, (name, st) in enumerate(steps):
            x = 20 + step_w * i + step_w / 2
            if i < k - 1:
                out.append(_l(x, 40, x + step_w, 40, "s2c-rule"))
            out.append(_step(uid, x, 40, st))
            for li, ln in enumerate(_wrap(name, max(8, int(step_w / 9)))[:2]):
                out.append(_t(x, 80 + li * 20, ln, "s2c-tx" + (" s2c-b" if st == "now" else ""), "middle"))
            out.append(_t(x, 128, {"done": "done", "now": "here now", "open": "not yet"}[st], "s2c-mute", "middle"))
        out.append("</svg>")
        return "".join(out)

    tab = _table(["Step", "State"], [(nm, st) for nm, st in steps], title)
    now = next((nm for nm, st in steps if st == "now"), "")
    return figure(n=n, title=title, caption=caption, label=label, wide=draw(WIDE, "w"), compact=draw(COMPACT, "c"),
                  table=tab, focus=now)


def _step(uid: str, x: float, y: float, st: str) -> str:
    if st == "open":
        return f'<circle class="s2c-ghost" cx="{x:.1f}" cy="{y:.1f}" r="11" fill="url(#{uid}-h)"/>'
    cls = "s2c-dot s2c-focus" if st == "now" else "s2c-dot s2c-done"
    return f'<circle class="{cls}" cx="{x:.1f}" cy="{y:.1f}" r="11"/>'


def waterfall(rows: Sequence[tuple[str, float | None]], *, focus: int | None, title: str, caption: str, n: int,
              unit: str = "", label: str = "Planning estimate", total: str | None = "Total") -> str:
    """Running total bars (funding rounds, cost build-up). Each step floats from the previous total."""
    run, spans = 0.0, []
    for name, v in rows:
        if v is None:
            spans.append((name, None, None))
            continue
        spans.append((name, run, run + v))
        run += v
    if total:
        spans.append((total, 0.0, run))
    hi = max([max(a, b) for _, a, b in spans if a is not None] + [1])

    def draw(W: int, variant: str) -> str:
        uid = f"c{next(_uid)}"
        small = W == COMPACT
        H = 320 if small else 340
        L, B, T = 10, 70, 40
        k = len(spans)
        cw = (W - L - 10) / max(1, k)
        sy = lambda v: H - B - (H - B - T) * v / hi  # noqa: E731
        out = [_open(uid, W, H, title, variant), _l(L, H - B, W - 10, H - B, "s2c-axis")]
        for i, (name, a, b) in enumerate(spans):
            x = L + cw * i + cw * .18
            w = cw * .64
            if a is None:
                out.append(_ghost(uid, x, H - B - 50, w, 50))
            else:
                is_f = i == focus or (focus is None and total and i == k - 1)
                out.append(_r(x, sy(max(a, b)), w, abs(sy(a) - sy(b)) or 1.5,
                              "s2c-bar s2c-focus" if is_f else ("s2c-bar s2c-total" if total and i == k - 1 else "s2c-bar")))
                out.append(_t(x + w / 2, sy(max(a, b)) - 8, fmt(b - a if i < k - 1 or not total else b, unit if not small else ""),
                              "s2c-num" + (" s2c-rust" if is_f else ""), "middle"))
            for li, ln in enumerate(_wrap(name, 8 if small else 14)[:2]):
                out.append(_t(x + w / 2, H - B + 22 + li * 18, ln, "s2c-tick", "middle"))
        out.append("</svg>")
        return "".join(out)

    tab = _table(["Step", unit or "Value"], [(nm, fmt(v)) for nm, v in rows] + ([(total, fmt(run))] if total else []), title)
    fname = rows[focus][0] if focus is not None and rows else (total or "")
    return figure(n=n, title=title, caption=caption, label=label, wide=draw(WIDE, "w"), compact=draw(COMPACT, "c"),
                  table=tab, focus=fname)


def css_href(depth: int) -> str:
    return "../" * depth + "assets/guide-charts.css"


__all__ = ["hbar", "iso_columns", "line", "gantt", "grid", "ladder", "waterfall", "figure", "fmt", "core"]
