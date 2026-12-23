"""OptiNeuro ICU's signature drawing: a soft light cap over the layers of the head, lifted apart, with a bedside monitor.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the patch of brain surface that late light
reaches. The gap (no test in people yet) is a ghost box with a not-run callout. This is a teaching picture, not a design."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

W, D = 7.0, 5.0
GAP = 3.6
SX, DX, Y = 1.4, 5.6, D - .6   # light source and light detector, near the front edge of the cap


def cap_scene():
    S = Scene(14, gp=False)
    S.slab(-1.5, -1.5, W + 9.5, D + 3.5, .5, grid=1.5)
    z0 = .5
    S.shadow(0, 0, W, D, 1.0, 1.0)
    for (px, py) in ((0, D), (W, D), (W, 0)):
        S.line((px, py, z0 + .2), (px, py, z0 + 3 * GAP + .6), "dash", key=-50)

    # D: brain, with folds on top and the one patch in focus
    S.sub("brain")
    S.box(0, 0, z0, W, D, 1.4, key=0)
    top = z0 + 1.401
    for i in range(1, 4):
        y = i * 1.25
        S.path([(.5, y, top), (2.0, y + .3, top), (3.6, y - .25, top), (5.2, y + .3, top), (6.6, y, top)], "ln-fill", key=1)
    S.sub("brain patch the light reaches")
    S.box(2.3, 2.6, top, 2.4, 2.4, .12, cls="focus", key=2)
    S.halo((3.5, 3.8, top + .12), 2.0)

    # C: skull, a thick bone plate with its texture on the front
    zk = z0 + GAP
    S.sub("skull")
    S.box(0, 0, zk, W, D, .7, key=10)
    S.flat([(.001, D + .001, zk + .12), (W, D + .001, zk + .12), (W, D + .001, zk + .58), (.001, D + .001, zk + .58)], "tex", key=10.5)

    # B: scalp, a thin layer
    za = z0 + 2 * GAP
    S.sub("scalp")
    S.box(0, 0, za, W, D, .3, key=20)

    # A: the light cap: a soft band with a light source and a light detector on it
    zc = z0 + 3 * GAP
    S.sub("light cap")
    S.tube([(.3, 1.2, zc + .2), (2.5, .6, zc + .2), (4.5, .6, zc + .2), (6.7, 1.2, zc + .2)], .2, key=30)
    S.box(.3, 1.6, zc, W - .6, D - 1.6, .25, key=31)
    S.cyl("z", (SX, Y), .45, zc + .25, zc + .75, key=32, rings=((.22, "ln-fill"),))
    S.cyl("z", (DX, Y), .45, zc + .25, zc + .75, key=33, rings=((.22, "ln-fill"),))

    # the two light paths: early light (dashed) mostly turns back in the scalp; late light (solid) dips to the brain surface
    S.path([(SX, Y, zc), (SX + .5, Y, za + .5), (3.5, Y, za + .3), (DX - .5, Y, za + .5), (DX, Y, zc)], "dash", key=40)
    S.path([(SX, Y, zc), (SX + .3, Y, zk + .9), (2.4, Y, top + .5), (3.5, Y, top + .14), (4.6, Y, top + .5),
            (DX - .3, Y, zk + .9), (DX, Y, zc)], "ln", key=41)

    # E: the bedside monitor, joined to the cap by a cable
    mx, my = W + 3.0, .2
    S.sub("bedside monitor")
    S.box(mx, my, z0, 2.6, 1.8, 3.4, key=50)
    S.flat([(mx + .25, my + 1.801, z0 + 1.2), (mx + 2.35, my + 1.801, z0 + 1.2), (mx + 2.35, my + 1.801, z0 + 3.1), (mx + .25, my + 1.801, z0 + 3.1)], "fd", key=50.5)
    S.path([(mx + .4, my + 1.81, z0 + 2.4), (mx + 1.0, my + 1.81, z0 + 2.6), (mx + 1.5, my + 1.81, z0 + 2.3), (mx + 2.1, my + 1.81, z0 + 2.5)], "ln-fill", key=50.6)
    S.tube([(W - .3, 1.2, zc + .2), (W + 1.6, 1.0, zc - 1.0), (mx + 1.3, my + .9, z0 + 3.4)], .12, key=51)

    # F: what has not been done: a test in people (a gap, not a part)
    S.sub("test in people")
    S.ghost(mx - .4, 3.6, z0, 3.4, 2.4, 1.2, key=60)

    S.callout((.3, 1.8, zc + .2), -70, 0, "A", "Light cap", "light in, light out", side="left")
    S.callout((0, D * .6, za + .15), -70, 0, "B", "Scalp", "early light mostly turns back", side="left")
    S.callout((0, D * .6, zk + .35), -70, 0, "C", "Skull", "bone scatters light", side="left")
    S.callout((2.3, 4.4, top + .1), -95, 0, "D", "Brain surface", "late light may reach here", state="focus", side="left")
    S.callout((mx + 1.3, my + .2, z0 + 3.4), 20, -40, "E", "Bedside monitor", "times each pulse", side="above")
    S.callout((mx + 1.2, 6.0, z0), 0, 40, "F", "Test in people", "not run; not a part", state="notrun", side="below")
    # room round the labels, so no label is cut at the drawing's edge
    x0 = min(p[0] for p in S.pts)
    x1 = max(p[0] for p in S.pts)
    S.pts += [(x0 - 70, 0), (x1 + 70, 0)]
    return S


# ---- FIG. 2: a flat, front-on sketch of the nurse's Watching screen (draft, not built) ----
def _at(X, Y):
    """The 3D point that the house projection (k=1) draws at the flat point (X, Y)."""
    from house_drawkit.scene import K30
    x = X / K30
    return (x, 0, x * .5 - Y)


def _rect(S, x0, y0, x1, y1, cls, key):
    S.pts += [(x0, y0), (x1, y1)]
    S.raw(key, f'<polygon class="{cls}" points="{x0},{y0} {x1},{y0} {x1},{y1} {x0},{y1}"/>')


def _line(S, pts, cls, key):
    S.pts += list(pts)
    S.raw(key, f'<path class="{cls}" d="M' + " L".join(f"{a} {b}" for a, b in pts) + '"/>')


def watch_scene():
    S = Scene(1, gp=False)
    _rect(S, 0, 0, 520, 330, "ft e", 0)               # the monitor
    _rect(S, 200, 7, 320, 13, "fd", 1)                # the light bar on top
    _rect(S, 16, 22, 504, 314, "win", 2)              # the screen
    _rect(S, 28, 32, 492, 60, "gp", 3)                # the banner while the starting level is set
    _line(S, [(40, 46), (300, 46)], "lq", 4)          # banner words (placeholder strokes)
    _rect(S, 36, 70, 190, 226, "gp", 4)               # the first 30 minutes, shaded on both lines
    # left side, top chart: grey while the starting level is set, then ink; one striped gap with "No reading"
    _line(S, [(40, 78), (90, 78)], "lq", 5)
    _line(S, [(470, 78), (492, 78)], "lq", 5)
    _line(S, [(28, 140), (492, 140)], "gl", 5)
    _line(S, [(40, 112), (70, 108), (100, 113), (130, 107), (160, 111), (190, 109)], "lq", 6)
    _line(S, [(190, 109), (220, 104), (250, 110), (280, 106), (310, 112), (330, 110)], "ln", 6)
    _rect(S, 330, 86, 392, 138, "tex", 6)
    _line(S, [(330, 86), (392, 86), (392, 138), (330, 138), (330, 86)], "ghost", 7)
    _line(S, [(392, 112), (420, 115), (450, 110), (480, 113), (492, 112)], "ln", 6)
    # right side, lower chart
    _line(S, [(40, 158), (90, 158)], "lq", 8)
    _line(S, [(28, 220), (492, 220)], "gl", 8)
    _line(S, [(40, 192), (70, 188), (100, 193), (130, 189), (160, 192), (190, 190)], "lq", 9)
    _line(S, [(190, 190), (230, 186), (270, 191), (310, 187), (350, 192), (390, 188), (430, 191), (470, 187), (492, 189)], "ln", 9)
    # the key line under the charts
    _line(S, [(40, 234), (330, 234)], "lq", 10)
    # buttons: one main action, two smaller ones set apart
    _rect(S, 28, 252, 240, 302, "fd", 11)
    _line(S, [(70, 277), (198, 277)], "wax-r", 12)
    _rect(S, 288, 260, 384, 302, "ft e", 11)
    _line(S, [(306, 281), (366, 281)], "lq", 12)
    _rect(S, 396, 260, 492, 302, "ft e", 11)
    _line(S, [(414, 281), (474, 281)], "lq", 12)

    S.callout(_at(40, 46), -60, 0, "A", "Banner", "starting level being set; no alerts", side="left")
    S.callout(_at(60, 191), -80, 0, "B", "Grey line", "first 30 minutes", side="left")
    S.callout(_at(361, 86), 40, -100, "C", "Striped gap", "No reading", side="right")
    S.callout(_at(492, 112), 60, -30, "D", "Left side", "brain oxygen over time", side="right")
    S.callout(_at(492, 189), 60, 20, "E", "Right side", "same scale", side="right")
    S.callout(_at(134, 302), -60, 40, "F", "Main button", "Mark an event", side="below")
    S.callout(_at(440, 302), 20, 40, "G", "Smaller buttons", "Pause; End of stay", side="below")
    S.pts += [(0, -50), (0, 400)]   # room above and below for the labels on a phone
    return S


WATCH_TITLE = ("A sketch of the nurse's Watching screen: a banner, two side lines that start grey, "
               "one striped gap marked No reading, and three buttons")
WATCH_CAPTION = "The Watching screen, a draft, not built. Our proposal, not decided."


# ---- The problem: a flat sketch of a quiet bed. Outside, nothing shows; inside, brain oxygen may fall (teaching picture) ----
def _oval(cx, cy, rx, ry, n=40):
    import math
    return [(round(cx + rx * math.cos(2 * math.pi * i / n), 1), round(cy + ry * math.sin(2 * math.pi * i / n), 1)) for i in range(n)]


def _poly(S, pts, cls, key):
    S.pts += list(pts)
    S.raw(key, f'<polygon class="{cls}" points="' + " ".join(f"{a},{b}" for a, b in pts) + '"/>')


def quiet_scene():
    S = Scene(1, gp=False)
    _rect(S, 10, 168, 330, 196, "ft e", 0)                     # the bed
    _rect(S, 40, 140, 230, 170, "gp", 1)                       # the pillow
    _poly(S, _oval(140, 104, 82, 62), "ft e", 2)               # the head, seen from above the pillow
    _poly(S, _oval(140, 100, 56, 38), "tex", 3)                # inside: the brain, out of sight
    _line(S, [(p[0], p[1]) for p in _oval(140, 100, 56, 38)] + [_oval(140, 100, 56, 38)[0]], "ghost", 4)
    # inside the brain, a line that drifts down: what the eye cannot see
    _line(S, [(94, 90), (110, 89), (126, 91), (142, 93), (156, 101), (170, 110), (184, 114)], "ln", 5)
    # outside: the bedside screen keeps its steady pulse
    _rect(S, 380, 40, 560, 150, "ft e", 6)
    _rect(S, 392, 52, 548, 138, "win", 7)
    pulse = []
    for i in range(6):
        x = 400 + i * 24
        pulse += [(x, 96), (x + 8, 96), (x + 11, 76), (x + 14, 112), (x + 17, 96)]
    pulse.append((544, 96))
    _line(S, pulse, "ln", 8)
    _line(S, [(330, 182), (380, 150)], "lq", 9)                # the cable from bed to screen
    S.callout(_at(470, 40), 0, -30, "A", "What staff see", "no outward sign", side="above")
    S.callout(_at(184, 114), 56, 92, "B", "Inside, out of sight", "brain oxygen may fall", side="below")
    S.callout(_at(60, 104), -60, -50, "C", "Not checked yet", "we have not asked nurses", state="notrun", side="above")
    return S


QUIET_TITLE = ("A patient lies still in bed and the bedside screen shows a steady pulse, "
               "while inside the head a line of brain oxygen drifts down")
QUIET_CAPTION = "Outside, no sign; inside, oxygen may fall. Not checked yet."


TITLE = "A light cap over the scalp, skull and brain, drawn as separate layers, with a bedside monitor and a test not yet run"
CAPTION = "Early light mostly turns back in the scalp; late light may reach the brain. D is in colour: the part the cap aims to read."

if __name__ == "__main__":
    if "--quiet" in sys.argv:
        print(quiet_scene().figure(QUIET_TITLE, "Teaching picture", None, QUIET_CAPTION, loupe=False, first=False))
    elif "--watch" in sys.argv:
        print(watch_scene().figure(WATCH_TITLE, "Teaching picture", 3, WATCH_CAPTION, loupe=False, first=False))
    else:
        print(cap_scene().figure(TITLE, "Teaching picture", 1, CAPTION))
