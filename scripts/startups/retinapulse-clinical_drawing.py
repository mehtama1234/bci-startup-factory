"""RetinaPulse Clinical's signature drawing: the one idea only this startup has. Invisible light from camera glasses is both
the picture and the power for a tiny solar-panel chip under the retina, so no wire or battery goes into the eye.
Drawn as layers lifted apart. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the chip under the retina. The clinic tuning software is not built, so it is a dashed ghost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

W, D = 8.0, 6.0
GAP = 4.6


def stack():
    S = Scene(12, gp=False)
    S.slab(-1.5, -1.5, W + 8.0, D + 3, .5, grid=1.5)
    z0 = .5
    S.shadow(0, 0, W, D, 1.2, 1.2)
    # guides: dashed corner posts the layers slide along
    for (px, py) in ((0, D), (W, D), (W, 0)):
        S.line((px, py, z0 + .2), (px, py, z0 + 3 * GAP + .6), "dash", key=-50)

    # D (bottom): the back wall of the eye, a thick block with its outer coat drawn as texture
    zb = z0
    S.sub("back of the eye")
    S.box(0, 0, zb, W, D, 1.3, key=0)
    S.flat([(.001, D + .001, zb + .2), (W, D + .001, zb + .2), (W, D + .001, zb + 1.1), (.001, D + .001, zb + 1.1)], "tex", key=0.5)

    # C: the chip, resting where dead light-sensing cells used to be (the one part in focus)
    zc = z0 + GAP
    S.sub("chip under the retina")
    S.box(0, 0, zc, W, D, .12, key=10)
    cx, cy, cw = 3.0, 2.0, 2.0
    S.box(cx, cy, zc + .12, cw, cw, .22, cls="focus", key=11)
    top = zc + .341
    for i in range(1, 4):
        t = i * cw / 4
        S.path([(cx + t, cy + .1, top), (cx + t, cy + cw - .1, top)], "ln", key=11.5)
        S.path([(cx + .1, cy + t, top), (cx + cw - .1, cy + t, top)], "ln", key=11.5)
    S.halo((cx + cw / 2, cy + cw / 2, zc + .12), 2.0)

    # B: the retina, a thin sheet with nerve fibres running across it
    zr = z0 + 2 * GAP
    S.sub("retina")
    S.box(0, 0, zr, W, D, .3, key=20)
    rt = zr + .301
    for i in range(1, 5):
        y = i * 1.2
        S.path([(.5, y, rt), (2.2, y + .3, rt), (4.0, y - .25, rt), (5.9, y + .25, rt), (7.5, y, rt)], "ln-fill", key=21)

    # the invisible light: dashed rays from the glasses down to the chip
    zg = z0 + 3 * GAP
    # each ray is drawn in two pieces: above the retina (in front of it) and below it (behind it)
    src = (4.0, 3.0, zg + .2)
    for (ex, ey) in ((cx, cy), (cx + cw, cy), (cx + cw, cy + cw), (cx, cy + cw)):
        end = (ex, ey, zc + .34)
        t = (src[2] - rt) / (src[2] - end[2])
        mid = tuple(a + (b - a) * t for a, b in zip(src, end))
        S.line(src, mid, "dash", key=39)
        S.line((mid[0], mid[1], zr), end, "dash", key=15)

    # A (top): camera glasses, two lenses on a bar with a small camera between them
    S.sub("camera glasses")
    S.tube([(.6, 3.0, zg + .4), (2.2, 3.0, zg + .4), (5.8, 3.0, zg + .4), (7.4, 3.0, zg + .4)], .16, key=40)
    S.cyl("z", (2.2, 3.0), 1.1, zg, zg + .35, key=41, rings=((.75, "ln-fill"),))
    S.cyl("z", (5.8, 3.0), 1.1, zg, zg + .35, key=41, rings=((.75, "ln-fill"),))
    S.box(3.5, 2.5, zg + .2, 1.0, 1.0, .6, key=42)

    # E: clinic tuning software, not built yet: a dashed ghost beside the stack
    S.sub(None)
    S.ghost(W + 2.2, 2.6, z0, 3.0, 2.4, 2.0)
    # keep room above the glasses for callout A's label
    gx, gy = S.Q(0, D * .5, zg + .4)
    S.pts.append((gx, gy - 26))

    S.callout((0, D * .5, zg + .4), -70, 0, "A", "Camera glasses", "the light is the power", side="left")
    S.callout((0, D * .5, zr + .15), -70, 0, "B", "Retina", "the eye's thin inner layer", side="left")
    S.callout((cx, cy + cw, zc + .3), -110, 0, "C", "Chip under the retina", "runs on that light alone", state="focus", side="left")
    S.callout((0, D * .5, zb + .7), -70, 0, "D", "Back of the eye", "the wall the chip rests on", side="left")
    S.callout((W + 5.2, 3.8, z0 + 1.0), 30, 30, "E", "Clinic tuning software", "planned, not built yet", state="notrun", side="right")
    return S


TITLE = ("Invisible light from camera glasses carries both the picture and the power down to a tiny chip under the retina, "
         "so no wire or battery goes into the eye; the clinic software is dashed because it is not built")
CAPTION = ("The light carries the picture and the power, so no wire enters the eye. "
           "A, C and E are our planned parts; none is built. B and D are parts of the eye. "
           "C, in colour, is the chip. E is dashed software.")

if __name__ == "__main__":
    print(stack().figure(TITLE, "Teaching picture", 1, CAPTION))
