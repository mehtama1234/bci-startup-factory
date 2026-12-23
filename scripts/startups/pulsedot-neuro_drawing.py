"""PulseDot Neuro's signature drawing: a wearable cap would send power through the skull to a planned node, which we aim to make pea-sized, sitting just under
the skull bone, above the dura (the brain's tough outer cover), drawn as layers lifted apart. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the node, which has no battery and works only while the cap powers it. The clinic software is not built, so it is a dashed ghost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

W, D = 8.0, 6.0
GAP = 5.2


def stack():
    S = Scene(12, gp=False)
    S.slab(-1.5, -1.5, W + 8.0, D + 3, .5, grid=1.5)
    z0 = .5
    S.shadow(0, 0, W, D, 1.2, 1.2)
    # guides: dashed corner posts the layers slide along
    for (px, py) in ((0, D), (W, D), (W, 0)):
        S.line((px, py, z0 + .2), (px, py, z0 + 3 * GAP + .6), "dash", key=-50)

    # E (bottom): the brain surface, a thick block with folds drawn across its top
    zb = z0
    S.sub("brain surface")
    S.box(0, 0, zb, W, D, 1.2, key=0)
    bt = zb + 1.201
    for i in range(1, 5):
        y = i * 1.2
        S.path([(.5, y, bt), (2.0, y - .35, bt), (3.6, y + .3, bt), (5.4, y - .3, bt), (7.5, y + .1, bt)], "ln-fill", key=1)

    # D: the dura, a thin sheet; C: the node resting on it (the one part in focus)
    zd = z0 + GAP
    S.sub("dura")
    S.box(0, 0, zd, W, D, .25, key=10)
    nx, ny, nr = 4.0, 3.0, .75
    S.sub("node")
    S.cyl("z", (nx, ny), nr, zd + .25, zd + .75, cls="focus", key=11, rings=((.4, "ln"),))
    S.halo((nx, ny, zd + .25), 1.7)

    # B: the skull, a thick block with bone texture on its front face
    zs = z0 + 2 * GAP
    S.sub("skull")
    S.box(0, 0, zs, W, D, 1.0, key=20)
    S.flat([(.001, D + .001, zs + .15), (W, D + .001, zs + .15), (W, D + .001, zs + .85), (.001, D + .001, zs + .85)], "tex", key=20.5)
    st = zs + 1.0

    # the power field: dashed lines from the cap's coil down to the node, broken where they pass the skull
    zc = z0 + 3 * GAP
    for (sx, sy), (ex, ey) in (((2.6, 3.0), (nx - nr, ny)), ((5.4, 3.0), (nx + nr, ny)),
                               ((4.0, 1.6), (nx, ny - nr)), ((4.0, 4.4), (nx, ny + nr))):
        src, end = (sx, sy, zc), (ex, ey, zd + .75)
        t = (src[2] - st) / (src[2] - end[2])
        mid = tuple(a + (b - a) * t for a, b in zip(src, end))
        S.line(src, mid, "dash", key=39)
        S.line((mid[0], mid[1], zs), end, "dash", key=15)

    # A (top): the wearable cap, a soft pad with a flat coil ring in it
    S.sub("wearable cap")
    S.box(.6, .6, zc, W - 1.2, D - 1.2, .3, key=40)
    S.cyl("z", (nx, ny), 1.6, zc + .3, zc + .55, key=41, rings=((1.15, "ln-fill"), (.7, "ln-fill")))
    S.box(6.2, 4.2, zc + .3, .9, .9, .5, key=42)

    # F: clinic software, not built yet: a dashed ghost beside the stack
    S.sub(None)
    S.ghost(W + 2.2, 2.6, z0, 3.0, 2.4, 2.0)
    gx, gy = S.Q(0, D * .5, zc + .4)
    S.pts.append((gx, gy - 26))

    S.callout((.6, D * .5, zc + .2), -70, 0, "A", "Wearable cap", "sends power by a magnetic field", side="left")
    S.callout((0, D * .5, zs + .5), -70, 0, "B", "Skull", "bone the power passes through", side="left", phone=False)
    S.callout((nx - nr, ny + .4, zd + .6), -150, 4, "C", "PulseDot node", "pea-sized is our aim; would give small pulses", state="focus", side="left")
    S.callout((0, D * .5, zd + .12), -70, -14, "D", "Dura", "the brain's tough outer cover", side="left", phone=False)
    S.callout((0, D * .5, zb + .6), -70, 0, "E", "Brain surface", "the area the pulses reach", side="left", phone=False)
    S.callout((W + 5.2, 3.8, z0 + 1.0), 30, 30, "F", "Clinic software", "not built yet; a gap, not a part", state="notrun", side="right")
    return S


TITLE = ("A wearable cap would send power through the skull to a planned node we aim to make pea-sized, "
         "sitting just above the brain's outer cover, "
         "drawn as layers lifted apart, with the clinic software dashed because it is not built")
CAPTION = ("A to E show how our planned parts would stack, not to scale. C is in colour: the node, with no battery, "
           "fed only through the bone. F is not built.")

if __name__ == "__main__":
    # The value already says "not built yet"; the kit's "(not run)" would repeat it.
    print(stack().figure(TITLE, "Teaching picture", 1, CAPTION).replace(" (not run)", ""))
