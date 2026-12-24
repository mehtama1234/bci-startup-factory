"""Per-startup hero drawings: 2.5D isometric engineering illustrations, one template per kind of product.

The template is picked from the startup's own vision file (its modality, name and tagline), never from a hard-coded
slug list, so a new startup gets a drawing by what it says it builds. Drawings are light-parameterized only from
values the repository holds (the vision file's default settings, and design-history counts for the software tool);
a value that is missing is left off its callout, never drawn as zero. Every drawing has one rust focus part,
lettered callouts, a FIG plate captioned "— ... Rust: ...", the "Illustrative" pill and a DWG | REV | SCALE | STATUS
title block. They are engineering illustrations of the kind of device, not measured layouts and not anatomy art.

    from . import guide_hero as hero
    hero.pick(vision) -> template key
    hero.hero(factory, sheet, vision, n=1, idx=1) -> <figure> + title block
    hero.mini(sheet, vision) -> a small drawing with no callouts (index cards)
"""

from __future__ import annotations

import math
import re
from typing import Any, Callable

from . import guide_core as core

Scene = core.Scene
esc = core.esc
LABEL = "Illustrative"

# template key -> (what it is, in plain words)
TEMPLATES: dict[str, str] = {
    "thin_film": "Thin-film electrode array on the brain surface",
    "intracortical": "Intracortical needle array with its headstage",
    "stent": "Stent electrode inside a vein",
    "fus_ring": "Focused-ultrasound transducer ring",
    "retina_pv": "Photovoltaic pixel array for the retina",
    "optical_head": "Near-infrared optical head sensor",
    "asic_die": "Neural front-end chip on its package",
    "biohybrid": "Biohybrid cell interface with an ultrasound drive",
    "qms": "Design-history workflow, from model runs to a signed bundle",
}
BY_MODALITY = {"ecog": "thin_film", "intracortical": "intracortical", "endovascular": "stent", "tfus": "fus_ring",
               "retinal": "retina_pv", "td-fnirs": "optical_head", "cmos_afe": "asic_die", "biohybrid": "biohybrid"}
# A product that is a software / quality-system tool, whatever modality it serves: two or more of these in its name or
# tagline. A device startup that merely mentions traceability once stays a device.
_SOFTWARE = re.compile(r"\b(QMS|quality management|design history file|DHF|audit trails?|traceability|dossiers?|"
                       r"evidence bundles?|e-?QMS|workflow software)\b", re.I)
# Fallback for a modality this module does not know: words in its own description.
_WORDS = [("stent", r"\b(stent|endovascular|vein|vessel|sinus)\b"), ("fus_ring", r"\b(ultrasound|tFUS|sonic)\b"),
          ("retina_pv", r"\b(retina\w*|photovoltaic|subretinal)\b"), ("optical_head", r"\b(fNIRS|optical|photon|near-infrared|NIR)\b"),
          ("thin_film", r"\b(ECoG|thin-film|subdural|surface)\b"), ("intracortical", r"\b(intracortical|penetrating|spike)\b"),
          ("biohybrid", r"\b(biohybrid|cells?|sonogenetic|DNA)\b"), ("asic_die", r"\b(ASIC|CMOS|silicon|chip|AFE)\b")]


def pick(v: dict[str, Any]) -> str:
    """The template for one startup, from its own vision file: software tool first, then modality, then its words."""
    head = f"{v.get('name', '')} {v.get('tagline', '')}"
    if len({m.group(0).lower() for m in _SOFTWARE.finditer(head)}) >= 2:
        return "qms"
    if v.get("modality") in BY_MODALITY:
        return BY_MODALITY[v["modality"]]
    text = " ".join(str(v.get(k, "")) for k in ("tagline", "moat", "indication", "device_class"))
    for key, rx in _WORDS:
        if re.search(rx, text, re.I):
            return key
    return "asic_die"


# --------------------------------------------------------------------------------------------- values
def _n(p: dict[str, Any], k: str) -> float | None:
    v = p.get(k)
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _f(v: float | None, unit: str) -> str:
    if v is None:
        return ""
    s = f"{v:,.0f}" if float(v).is_integer() else (f"{v:,.1f}" if abs(v) >= 10 else f"{v:.2g}")
    return f"{s} {unit}".strip()


# Each template draws into S and returns (callouts, focus name). A callout: (3D point, key, name, value, focus?).
Callout = tuple[tuple[float, float, float], str, str, bool]


def _thin_film(S: Scene, p: dict[str, Any], x: dict[str, Any]) -> tuple[list[Callout], str]:
    S.sub("film")
    S.shadow(0, 0, 13, 8, .7, .7)
    S.box(0, 0, 0, 13, 8, .3, key=0)
    S.sub("ribbon")
    S.box(13, 3.1, 0, 6.5, 1.8, .2, key=.5)
    S.sub("connector")
    S.shadow(19.5, 2.4, 2.6, 3.2)
    S.box(19.5, 2.4, 0, 2.6, 3.2, 1.6, key=30)
    for i in range(5):
        S.box(19.9 + i * .38, 3.6, 1.6, .2, .8, .25, key=31 + i)
    S.sub("sites")
    for i in range(8):
        for j in range(5):
            cx, cy = 1.2 + i * 1.5, 1.1 + j * 1.45
            S.cyl("z", (cx, cy), .42, .3, .48, cls="focus", key=1 + cx + cy)
    S.sub("traces")
    for j in range(5):
        S.path([(12.3, 1.1 + j * 1.45, .31), (13.0, 3.5 + j * .25, .31)], cls="lq", key=20)
    pitch, th = _n(p, "site_pitch_um"), _n(p, "film_thickness_um")
    return [((6.2, 4, .5), "Electrode sites", _f(pitch, "µm pitch"), True),
            ((1, 8, .15), "Polymer film", _f(th, "µm thick"), False),
            ((16, 4, .2), "Ribbon cable", "", False),
            ((20.8, 4, 1.6), "Connector", "", False)], "Electrode sites"


def _intracortical(S: Scene, p: dict[str, Any], x: dict[str, Any]) -> tuple[list[Callout], str]:
    S.sub("base")
    S.shadow(0, 0, 6, 6)
    S.box(0, 0, 0, 6, 6, .8, key=-1)
    S.sub("needles")
    for i in range(7):
        for j in range(7):
            cx, cy = .55 + i * .82, .55 + j * .82
            S.prism((cx, cy, .8), (cx, cy, 4.4), {"n": 6, "r": .13}, cls="focus", key=cx + cy)
    S.sub("wires")
    S.tube([(6, 3, .4), (8.5, 3.6, .4), (10.5, 5.5, .6), (12.5, 7.2, 1.0)], .28, key=5)
    S.sub("headstage")
    S.shadow(12, 6, 5, 3.6)
    S.box(12, 6, 0, 5, 3.6, 2.4, key=40)
    for i in range(6):
        S.box(12.6 + i * .7, 7.2, 2.4, .35, 1.2, .5, key=41 + i)
    area, pw = _n(p, "electrode_area_um2"), _n(p, "asic_power_mw")
    return [((3.3, 3.3, 4.4), "Needle array", _f(area, "µm² tips"), True),
            ((0, 6, .4), "Array base", "", False),
            ((9.5, 4.5, .5), "Wire bundle", "", False),
            ((14.5, 7.8, 2.4), "Headstage", _f(pw, "mW electronics"), False)], "Needle array"


def _stent(S: Scene, p: dict[str, Any], x: dict[str, Any]) -> tuple[list[Callout], str]:
    R, zc, L = 3.0, 3.6, 18.0
    S.sub("vessel")
    S.cyl("x", (0, zc), R, 0, L, cls="vessel", key=-5)
    S.sub("stent")
    r = R * .9
    for j in range(7):
        pts = []
        for i in range(19):
            t = i / 18 * 2 * math.pi
            pts.append((4 + j * 1.5 + (.75 if i % 2 else 0), r * math.cos(t), zc + r * math.sin(t)))
        S.tube(pts, .07, cls="focus", key=2)
    for t in (math.pi * .25, math.pi * .75, math.pi * 1.25, math.pi * 1.75):
        S.tube([(4, r * math.cos(t), zc + r * math.sin(t)), (13.75, r * math.cos(t), zc + r * math.sin(t))], .07,
               cls="focus", key=2)
    S.sub("lead")
    S.tube([(4, 0, zc - r), (1.5, 0, zc - r), (-1.5, 1.5, 1.2), (-3, 4, .6)], .22, key=6)
    S.sub("unit")
    S.shadow(-5.5, 4, 4.4, 3)
    S.box(-5.5, 4, 0, 4.4, 3, 1.3, key=8)
    d, obs = _n(p, "vessel_diameter_mm"), _n(p, "stent_strut_obstruction_pct")
    return [((9, -r * .7, zc + r * .7), "Stent electrode", _f(obs, "% of lumen"), True),
            ((16.5, R * .7, zc + R * .7), "Vein wall", _f(d, "mm across"), False),
            ((1.5, 0, zc - r), "Lead", "", False),
            ((-3.3, 7, .65), "Implanted unit", "", False)], "Stent electrode"


def _fus_ring(S: Scene, p: dict[str, Any], x: dict[str, Any]) -> tuple[list[Callout], str]:
    c, Rr, zr = (8.0, 8.0), 7.0, 7.0
    S.sub("focus")
    S.ball((c[0], c[1], 1.2), 1.25, cls="focus", key=6)
    S.sub("skull")
    S.box(0, 0, 3.2, 16, 16, .7, cls="see", key=4)
    S.sub("beams")
    n = 14
    for i in range(n):
        t = i / n * 2 * math.pi
        S.line((c[0] + Rr * math.cos(t), c[1] + Rr * math.sin(t), zr), (c[0], c[1], 1.2), cls="dash", key=5 + i * .01)
    S.sub("ring")
    S.tube([(c[0] + Rr * math.cos(i / 48 * 2 * math.pi), c[1] + Rr * math.sin(i / 48 * 2 * math.pi), zr + .5)
            for i in range(49)], .22, key=8)
    for i in range(n):
        t = i / n * 2 * math.pi
        ex, ey = c[0] + Rr * math.cos(t), c[1] + Rr * math.sin(t)
        S.cyl("z", (ex, ey), .75, zr, zr + 1.2, key=9 + ex + ey)
    f, th = _n(p, "frequency_mhz"), _n(p, "skull_thickness_mm")
    return [((c[0], c[1], 1.2), "Acoustic focus", "", True),
            ((c[0] + Rr * math.cos(1.2), c[1] + Rr * math.sin(1.2), zr + 1.2), "Transducer ring", _f(f, "MHz"), False),
            ((16, 0, 3.55), "Skull layer", _f(th, "mm thick"), False),
            ((c[0] + 3.5, c[1] + 3.5, 4.0), "Beam paths", "", False)], "Acoustic focus"


def _retina_pv(S: Scene, p: dict[str, Any], x: dict[str, Any]) -> tuple[list[Callout], str]:
    S.slab(0, 0, 14, 14, .7, grid=None)
    S.sub("chip")
    S.box(2.5, 2.5, .7, 9, 9, .35, key=1)
    S.sub("pixels")
    for i in range(7):
        for j in range(7):
            px, py = 2.9 + i * 1.22, 2.9 + j * 1.22
            S.box(px, py, 1.05, 1.0, 1.0, .14, cls="focus", key=2 + px + py)
    S.sub("light")
    for a, b in ((4, 4), (10, 4), (4, 10), (10, 10)):
        S.line((a, b, 11), (a + (a - 7) * .25, b + (b - 7) * .25, 1.2), cls="dash", key=60)
    S.sub("projector")
    S.box(3.5, 3.5, 11, 7, 7, 1.4, key=70)
    S.cyl("z", (7, 7), 1.6, 12.4, 12.9, key=71)
    pitch, irr = _n(p, "pixel_pitch_um"), _n(p, "nir_irradiance_mw_mm2")
    return [((7, 7, 1.2), "Pixel array", _f(pitch, "µm pixels"), True),
            ((11.5, 7, .9), "Implant substrate", "", False),
            ((10.5, 7, 12.4), "Near-infrared projector", _f(irr, "mW/mm²"), False),
            ((0, 14, .35), "Retina layer", "", False)], "Pixel array"


def _optical_head(S: Scene, p: dict[str, Any], x: dict[str, Any]) -> tuple[list[Callout], str]:
    rho = _n(p, "rho_mm")
    sep = 10.0
    S.sub("tissue")
    S.box(0, 0, 0, 18, 8, 2.6, key=0)
    S.box(0, 0, 2.6, 18, 8, 1.0, key=1)
    S.box(0, 0, 3.6, 18, 8, .6, key=2)
    S.sub("pad")
    S.box(2, 2.6, 4.2, 14, 2.8, .4, key=5)
    S.sub("path")
    pts = [(4 + sep * t, 8, 4.2 - 3.4 * math.sin(math.pi * t)) for t in [i / 24 for i in range(25)]]
    S.tube(pts, .2, cls="focus", key=6)
    S.sub("source")
    S.cyl("z", (4, 4), .9, 4.6, 6.0, key=10, rings=((.45, "ln-fill"),))
    S.sub("detector")
    S.cyl("z", (4 + sep, 4), .9, 4.6, 6.0, key=11, rings=((.45, "ln-fill"),))
    waves = sorted(int(m) for k in p for m in re.findall(r"_(\d{3,4})$", k))
    nm = "/".join(str(w) for w in dict.fromkeys(waves)) + " nm" if waves else ""
    return [((4 + sep / 2, 8, 4.2 - 3.4), "Light path", _f(rho, "mm apart"), True),
            ((4, 4, 6.0), "Light source", nm, False),
            ((4 + sep, 4, 6.0), "Detector", "", False),
            ((18, 0, 2.0), "Scalp, skull, brain", "", False)], "Light path"


def _asic_die(S: Scene, p: dict[str, Any], x: dict[str, Any]) -> tuple[list[Callout], str]:
    S.sub("package")
    S.shadow(0, 0, 16, 16)
    S.box(0, 0, 0, 16, 16, .7, key=0)
    for i in range(10):
        S.box(.5 + i * 1.5, 15.1, .7, .8, .5, .06, key=.5)
        S.box(15.1, .5 + i * 1.5, .7, .5, .8, .06, key=.5)
    S.sub("die")
    S.box(3, 3, .7, 10, 10, .45, key=1)
    S.sub("wires")
    for i in range(8):
        a = 3.6 + i * 1.15
        S.path([(a, 12.7, 1.15), (a, 13.9, 1.6), (a, 15.3, .76)], cls="ln", key=3)
        S.path([(12.7, a, 1.15), (13.9, a, 1.6), (15.3, a, .76)], cls="ln", key=3)
    S.sub("afe")
    for i in range(6):
        for j in range(5):
            tx, ty = 3.5 + i * 1.5, 3.5 + j * 1.4
            S.box(tx, ty, 1.15, 1.2, 1.1, .16, cls="focus", key=4 + tx + ty)
    S.sub("adc")
    S.box(3.5, 10.6, 1.15, 9, 1.8, .3, key=30)
    ch_, v = _n(p, "channels"), _n(p, "supply_v")
    return [((7.5, 7, 1.3), "Front-end channels", _f(ch_, "channels"), True),
            ((8, 11.5, 1.45), "Converters", "", False),
            ((14, 7, 1.6), "Bond wires", "", False),
            ((0, 16, .35), "Package", _f(v, "V supply"), False)], "Front-end channels"


def _biohybrid(S: Scene, p: dict[str, Any], x: dict[str, Any]) -> tuple[list[Callout], str]:
    c = (7.0, 7.0)
    S.sub("well")
    S.shadow(1, 1, 12, 12, .5, .5)
    S.cyl("z", c, 6, 0, 1.4, key=0, rings=((5.4, "ln-fill"),))
    S.sub("cells")
    k = 0
    for i in range(-3, 4):
        for j in range(-3, 4):
            cx, cy = c[0] + i * 1.05 + (j % 2) * .5, c[1] + j * .95
            if math.hypot(cx - c[0], cy - c[1]) < 3.6:
                S.ball((cx, cy, 1.85), .42, cls="focus", key=2 + cx + cy)
                k += 1
    S.sub("waves")
    for r in (2.2, 3.2, 4.2):
        S.path([(16 + r * math.cos(t), 4 + r * math.sin(t), 2.0) for t in [math.pi * (.62 + .5 * u / 12) for u in range(13)]],
               cls="dash", key=40)
    S.sub("transducer")
    S.shadow(14.5, 2.5, 3, 3)
    S.cyl("z", (16, 4), 1.5, 0, 3.0, key=50, rings=((.9, "ln-fill"),))
    drive, lim = _n(p, "target_ultrasound_pressure_kpa"), _n(p, "gv_collapse_threshold_kpa")
    return [((c[0], c[1], 2.2), "Engineered cells", _f(drive, "kPa drive"), True),
            ((c[0] - 4.2, c[1] + 4.2, 1.4), "Culture well", "", False),
            ((16, 4, 3.0), "Ultrasound drive", f"limit {_f(lim, 'kPa')}" if lim is not None else "", False),
            ((13.2, 3.5, 2.0), "Sound waves", "", False)], "Engineered cells"


def _qms(S: Scene, p: dict[str, Any], x: dict[str, Any]) -> tuple[list[Callout], str]:
    def stack(x0: float, y0: float, n: int, key: float, cls: str = "") -> None:
        S.shadow(x0, y0, 4, 5.2)
        for i in range(n):
            S.box(x0 + i * .12, y0 - i * .12, i * .32, 4, 5.2, .22, cls=cls, key=key + i)

    names = ["model", "checks", "approvals"]
    for i, nm in enumerate(names):
        S.sub(nm)
        stack(i * 6.5, 0, 4 + i, key=10 * i)
    for i in range(3):
        a = i * 6.5 + 4.4
        S.path([(a, 2.6, .2), (a + 1.7, 2.6, .2)], cls="ln", key=60)
        S.path([(a + 1.3, 2.25, .2), (a + 1.75, 2.6, .2), (a + 1.3, 2.95, .2)], cls="ln", key=60)
    S.sub("bundle")
    S.shadow(19.5, 0, 4.6, 5.2)
    S.box(19.5, 0, 0, 4.6, 5.2, 2.2, cls="focus", key=40)
    S.sub("seal")
    S.disc("z", (21.8, 2.6), 1.0, 2.21, "wax", key=41)
    done, req = x.get("done"), x.get("req")
    items = f"{done} of {req} items" if isinstance(done, int) and req else ""
    return [((22, 2.6, 2.2), "Signed bundle", "", True),
            ((2, 2.6, 1.2), "Model runs", "", False),
            ((8.5, 2.6, 1.5), "Checks", "", False),
            ((15, 2.6, 1.9), "Approvals", items, False)], "Signed bundle"


DRAW: dict[str, Callable[[Scene, dict[str, Any], dict[str, Any]], tuple[list[Callout], str]]] = {
    "thin_film": _thin_film, "intracortical": _intracortical, "stent": _stent, "fus_ring": _fus_ring,
    "retina_pv": _retina_pv, "optical_head": _optical_head, "asic_die": _asic_die, "biohybrid": _biohybrid, "qms": _qms,
}


def _place(S: Scene, cos: list[Callout]) -> None:
    """Labels go out to the left and right of the drawing, staggered so no two meet; the focus label shows on phones."""
    xs = [q[0] for q in S.pts]
    x0, x1 = min(xs), max(xs)
    mid = (x0 + x1) / 2
    keyed = [(S.Q(*at), at, name, val, foc) for at, name, val, foc in cos]
    for side in ("left", "right"):
        mine = sorted([c for c in keyed if (c[0][0] < mid) == (side == "left")], key=lambda c: c[0][1])
        last = -1e9
        for (ax, ay), at, name, val, foc in mine:
            y = max(ay, last + 58)
            last = y
            ex = (x0 - 28) if side == "left" else (x1 + 28)
            S.callout(at, ex - ax, y - ay, "", name, val, state="focus" if foc else "", side=side, phone=foc)
            w = 64 + 9 * len(name) + (8 * len(val) + 10 if val else 0)  # room for the HTML label, in drawing units
            S.pts.append((ex - w if side == "left" else ex + w, y))
    for i, c in enumerate(sorted(S.cos, key=lambda c: (c["side"] != "left", c["b"][1]))):
        c["key"] = "ABCDEFGH"[i]


def _scene(tpl: str, v: dict[str, Any], extra: dict[str, Any], k: float = 20) -> tuple[Scene, list[Callout], str]:
    S = Scene(k, gp=True)
    cos, focus = DRAW[tpl](S, v.get("default_physics_params") or {}, extra)
    return S, cos, focus


def hero(f: dict[str, Any], s: dict[str, Any], v: dict[str, Any], *, n: int = 1, idx: int = 1,
         extra: dict[str, Any] | None = None, status: str = "ILLUSTRATIVE", block: bool = True) -> str:
    """The hero: drawing with lettered callouts, FIG plate, the one evidence pill, and its title block."""
    tpl = pick(v)
    S, cos, focus = _scene(tpl, v, extra or {})
    bx = [q[0] for q in S.pts]
    bx0, bx1 = min(bx) - 8, max(bx) + 8
    _place(S, cos)
    what = TEMPLATES[tpl]
    alt = (f"{what}, the kind of product {s['name']} builds: "
           + ", ".join(f"{c[1]}{(' (' + c[2] + ')') if c[2] else ''}" for c in cos) + ". An illustration, not a measured layout.")
    fig = core.scoped(S.figure(alt, LABEL, n=n, caption=f"— {what}, drawn for {s['name']} from its vision file. Rust: {focus}.",
                               loupe=False, first=True, labels_ok=(LABEL,), cls=f"s2h s2h--{tpl}"))
    cells = [("DWG", f"{f['dwg']}-{idx:02d}"), ("REV", f["rev"]), ("SCALE", "NTS"), ("STATUS", status)]
    tb = '<dl class="hk-title-block s2h-tb">' + "".join(f"<div><dt>{k}</dt><dd>{esc(val)}</dd></div>" for k, val in cells) + "</dl>"
    x0, _y0, w, _h = S._vb  # phones crop to the drawing itself (labels hidden there; the caption names the rust part)
    crop = f"--cx0:{(bx0 - x0) / w:.4f};--cw:{(bx1 - bx0) / w:.4f}"
    return f'<div class="s2h-wrap" data-template="{esc(tpl)}" style="{crop}">{fig}{tb if block else ""}</div>'


def mini(s: dict[str, Any], v: dict[str, Any]) -> str:
    """A small version with no callouts, for the startup cards on the index."""
    tpl = pick(v)
    S, _cos, _focus = _scene(tpl, v, {})
    return f'<div class="s2h-mini" data-template="{esc(tpl)}">{S.svg(f"{TEMPLATES[tpl]}: {s["name"]}")}</div>'


# --------------------------------------------------------------------------------------------- honest facts and page parts
def facts(s: dict[str, Any]) -> dict[str, Any]:
    """The few facts every startup page leads with, each from its own files or its own code run in-process. None = no source."""
    from . import deck, paper

    D = deck.data(s["slug"])
    v, dhf = D["vision"], D["dhf"] or {}
    checks = [c for c in D["checks"] if c[4] is not None]
    phys = D["physics"] or {}
    routes = paper._server_shape(s["slug"])[0] if (deck.REPO / "apps" / s["slug"] / "server.py").is_file() else []
    known, stds = dhf.get("known") or [], v.get("standards", [])
    req = dhf.get("required_artifacts_count") if known else None
    return {
        "gates": (sum(c[4] <= 100 for c in checks), len(checks)) if checks else None,
        "safe": phys.get("safe") if isinstance(phys.get("safe"), bool) else None,
        "routes": len(routes) or None,
        "scored": (len(known), len(stds)) if stds else None,
        "done": dhf.get("completed_artifacts_count"),
        "req": req or None,
        "pct": dhf.get("overall_readiness_pct") if known else None,
        "asserts": D["asserts"] or None,
        "efs": bool(D["efs"]),
        "checks": D["checks"],
    }


def _of(pair: tuple[int, int] | None) -> tuple[str, str] | None:
    return None if not pair else (str(pair[0]), f"of {pair[1]}")


def stats(x: dict[str, Any], cls: str = "") -> str:
    """The stat strip: big honest numbers; a missing one is a hatched ghost, never a zero."""
    items = [
        ("Safety gates passed", _of(x["gates"]), "its own safety check, worked out on a computer", "not wired"),
        ("Routes it serves", (str(x["routes"]), "") if x["routes"] else None, "counted in its server file", "not wired"),
        ("Standards scored", _of(x["scored"]), "by the design-history table", "not wired"),
        ("Design history", (str(x["done"]), f"of {x['req']} items") if x["req"] else None, "items marked done", "not wired"),
        ("Bench test", None, "no bench data in the repository", "not run"),
    ]
    out = []
    for k, val, sub, miss in items:
        if val is None:
            out.append(f'<div data-state="notrun"><dt>{esc(k)}</dt><dd><b class="s2x-n">{core.gap(miss)}</b>'
                       f'<span>{esc(sub)}</span></dd></div>')
        else:
            out.append(f'<div><dt>{esc(k)}</dt><dd><b class="s2x-n">{esc(val[0])}<small>{esc(val[1])}</small></b>'
                       f'<span>{esc(sub)}</span></dd></div>')
    return f'<dl class="s2x-stats {cls}" aria-label="Key facts">{"".join(out)}</dl>'


def steps(x: dict[str, Any], cls: str = "") -> str:
    """How it is checked, left to right: model, safety check, design history, then bench and clinical (Not run)."""
    safe = x["safe"]
    rows = [
        ("Computer model", "Worked out", "its own device and signal models", "done"),
        ("Safety check", "Passes" if safe is True else ("Fails" if safe is False else "No verdict"),
         "at its default settings, in simulation", "done" if safe is True else "open"),
        ("Design history", f"{x['done']} of {x['req']} items" if x["req"] else "Not scored",
         "an in-silico draft, not an FDA review", "now"),
        ("Bench test", "Not run", "no bench data in the repository", "notrun"),
        ("Clinical study", "Not run", "only a simulated trial" if x["efs"] else "no study", "notrun"),
    ]
    li = "".join(f'<li data-state="{st}"><span class="s2x-d" aria-hidden="true">{i}</span><b>{esc(n)}</b>'
                 f'<span class="s2x-v">{esc(val)}</span><span class="s2x-s">{esc(sub)}</span></li>'
                 for i, (n, val, sub, st) in enumerate(rows, 1))
    return f'<ol class="s2x-steps {cls}" aria-label="How it is checked">{li}</ol>'
