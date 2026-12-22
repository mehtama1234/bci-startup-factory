"""NeuroShield RNS's signature drawing: the layers of the head lifted apart, with an implant set into the skull, a thin
strip on the brain surface, a deeper lead, and a clinician's review screen. Built with the house drawkit
(scripts/house_drawkit, MIT). One rust part: the brain-surface strip, which listens for weeks before it may pulse at a seizure start. The gap
(no test in people yet) is a ghost box with a not-run callout. This is a teaching picture, not a design."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

W, D = 7.0, 5.0
GAP = 4.2


def implant_scene():
    S = Scene(14, gp=False)
    S.slab(-1.5, -1.5, W + 9.5, D + 3.5, .5, grid=1.5)
    z0 = .5
    S.shadow(0, 0, W, D, 1.0, 1.0)
    for (px, py) in ((0, D), (W, D), (W, 0)):
        S.line((px, py, z0 + .2), (px, py, z0 + 3 * GAP + .6), "dash", key=-50)

    # D: brain, with folds on top and a deeper lead going in
    S.sub("brain")
    S.box(0, 0, z0, W, D, 1.4, key=0)
    top = z0 + 1.401
    for i in range(1, 4):
        y = i * 1.25
        S.path([(.5, y, top), (2.0, y + .3, top), (3.6, y - .25, top), (5.2, y + .3, top), (6.6, y, top)], "ln-fill", key=1)
    S.sub("depth lead")
    S.tube([(5.4, 3.6, top + 1.6), (5.4, 3.6, top + .05)], .12, key=3)
    S.path([(5.4, 3.6, top), (5.4, 3.6, z0 + .35)], "dash", key=3.1)

    # C: the thin strip on the brain surface (the one in focus), with four contacts
    zs = top + .9
    S.sub("brain-surface strip")
    S.box(1.4, 2.6, zs, 3.2, .9, .12, cls="focus", key=10)
    S.halo((3.0, 3.05, zs + .12), 2.1)
    S.sub("strip contacts")
    for i in range(4):
        cx = 1.85 + i * .78
        S.disc("z", (cx, 3.05), .17, zs + .125, "ln-fill", key=11)

    # B: skull, a thick bone plate with the implant set into it
    zk = z0 + 2 * GAP
    S.sub("skull")
    S.box(0, 0, zk, W, D, .7, key=20)
    S.flat([(.001, D + .001, zk + .12), (W, D + .001, zk + .12), (W, D + .001, zk + .58), (.001, D + .001, zk + .58)], "tex", key=20.5)
    S.sub("implant in the skull")
    S.box(2.2, 1.2, zk + .55, 2.6, 1.6, .35, key=21)
    S.cyl("z", (3.5, 2.0), .35, zk + .9, zk + 1.0, key=22, rings=((.18, "ln-fill"),))
    # leads from the implant down to the strip and the deeper lead
    S.tube([(2.6, 2.8, zk + .7), (2.2, 3.3, zk - .8), (1.6, 3.05, zs + .15)], .1, key=23)
    S.tube([(4.4, 2.8, zk + .7), (5.2, 3.4, zk - .8), (5.4, 3.6, top + 1.6)], .1, key=23)

    # A: scalp, a thin layer closed over the implant
    za = z0 + 3 * GAP
    S.sub("scalp")
    S.box(0, 0, za, W, D, .3, key=30)

    # E: the clinician's review screen on a stand
    mx, my = W + 3.0, .2
    S.sub("clinician review screen")
    S.box(mx, my, z0, 2.6, 1.8, 3.4, key=50)
    S.flat([(mx + .25, my + 1.801, z0 + 1.2), (mx + 2.35, my + 1.801, z0 + 1.2), (mx + 2.35, my + 1.801, z0 + 3.1), (mx + .25, my + 1.801, z0 + 3.1)], "fd", key=50.5)
    S.path([(mx + .4, my + 1.81, z0 + 2.2), (mx + .9, my + 1.81, z0 + 2.3), (mx + 1.1, my + 1.81, z0 + 2.9), (mx + 1.3, my + 1.81, z0 + 1.6),
            (mx + 1.5, my + 1.81, z0 + 2.3), (mx + 2.1, my + 1.81, z0 + 2.2)], "ln-fill", key=50.6)
    # how data leaves the implant is not known yet: a dashed line only
    S.path([(W, 1.0, za + .15), (W + 1.6, .8, za - 1.2), (mx + 1.3, my + .9, z0 + 3.4)], "dash", key=51)

    # F: what has not been done: a test in people (a gap, not a part)
    S.sub("test in people")
    S.ghost(mx - .4, 3.6, z0, 3.4, 2.4, 1.2, key=60)

    S.callout((0, D * .6, za + .15), -70, 0, "A", "Scalp", "closed over the implant", side="left")
    S.callout((2.2, 2.0, zk + .75), -95, 0, "B", "Implant in the skull", "battery and detector", side="left")
    S.callout((1.4, 3.3, zs + .1), -95, -16, "C", "Brain-surface strip", "listens first, pulses later", state="focus", side="left")
    S.callout((0, D * .6, z0 + .6), -70, 14, "D", "Brain", "a deeper lead reaches in", side="left")
    S.callout((mx + 1.3, my + .2, z0 + 3.4), 20, -40, "E", "Clinician screen", "reviews logged events", side="above")
    S.callout((mx + 1.2, 6.0, z0), 0, 40, "F", "Test in people", "not run; not a part", state="notrun", side="below")
    x0 = min(p[0] for p in S.pts)
    x1 = max(p[0] for p in S.pts)
    S.pts += [(x0 - 70, 0), (x1 + 70, 0)]
    return S


TITLE = "Scalp, skull and brain drawn as separate layers, with an implant in the skull, two leads, a review screen and a test not yet run"
CAPTION = "A to E show where each part would sit. C, ringed and coloured, is the strip that would listen for weeks before any pulse."

if __name__ == "__main__":
    print(implant_scene().figure(TITLE, "Teaching picture", 1, CAPTION))
