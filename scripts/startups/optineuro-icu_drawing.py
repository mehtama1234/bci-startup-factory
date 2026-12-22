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

    # the two light paths: early light (dashed) turns back in the scalp; late light (solid) dips to the brain surface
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
    S.callout((0, D * .6, za + .15), -70, 0, "B", "Scalp", "early light turns back", side="left")
    S.callout((0, D * .6, zk + .35), -70, 0, "C", "Skull", "bone scatters light", side="left")
    S.callout((2.3, 4.4, top + .1), -95, 0, "D", "Brain surface", "late light may reach here", state="focus", side="left")
    S.callout((mx + 1.3, my + .2, z0 + 3.4), 20, -40, "E", "Bedside monitor", "times each pulse", side="above")
    S.callout((mx + 1.2, 6.0, z0), 0, 40, "F", "Test in people", "not run; not a part", state="notrun", side="below")
    # room round the labels, so no label is cut at the drawing's edge
    x0 = min(p[0] for p in S.pts)
    x1 = max(p[0] for p in S.pts)
    S.pts += [(x0 - 70, 0), (x1 + 70, 0)]
    return S


TITLE = "A light cap over the scalp, skull and brain, drawn as separate layers, with a bedside monitor and a test not yet run"
CAPTION = "A to E show how timed light could tell brain from scalp. D is in colour: the part the cap aims to read."

if __name__ == "__main__":
    print(cap_scene().figure(TITLE, "Teaching picture", 1, CAPTION))
