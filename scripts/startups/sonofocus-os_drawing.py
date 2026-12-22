"""SonoFocus OS signature drawing: the planned headset aiming sound through the skull to a deep spot, with the head drawn
as separate layers. Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the sound emitter.
The gap (no test in people yet) is a ghost box with a not-run callout, never an empty space.
Run:  python3 scripts/startups/sonofocus-os_drawing.py  (prints the shared hatch patterns, then the figure)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene, defs  # noqa: E402

W, D = 7.0, 6.0
GAP = 4.4
CX, CY = 3.5, 3.0          # centre of the emitter, seen from above
TX, TY = 4.4, 4.3          # the deep spot the sound is aimed at


def scene():
    S = Scene(12, gp=False)
    S.slab(-1.5, -1.5, 16.5, D + 3, .5, grid=1.5)
    z0 = .5
    S.shadow(0, 0, W, D, 1.0, 1.0)
    # dashed corner posts the layers are lifted along
    for (px, py) in ((0, D), (W, D), (W, 0)):
        S.line((px, py, z0 + .2), (px, py, z0 + 2 * GAP + 1.0), "dash", key=-50)

    # E: the brain, with the deep spot marked on top of it
    S.sub("brain")
    S.box(0, 0, z0, W, D, 1.2, key=0)
    top = z0 + 1.201
    for i in range(1, 5):
        y = i * 1.2
        S.path([(.5, y, top), (2.0, y + .3, top), (3.8, y - .25, top), (5.4, y + .3, top), (6.6, y, top)], "ln-fill", key=1)
    S.cyl("z", (TX, TY), .45, top, top + .25, key=2, rings=((.22, "ln-fill"),))

    # D: the skull, a thick plate of bone with a textured edge
    zk = z0 + GAP
    S.sub("skull")
    S.box(0, 0, zk, W, D, .8, key=10)
    S.flat([(.001, D + .001, zk + .12), (W, D + .001, zk + .12), (W, D + .001, zk + .68), (.001, D + .001, zk + .68)], "tex", key=10.5)

    # C, B: the scalp with the gel pad and, on top, the sound emitter (the one part in focus)
    za = z0 + 2 * GAP
    S.sub("scalp and headset")
    S.box(0, 0, za, W, D, .3, key=20)
    S.cyl("z", (CX, CY), 1.35, za + .3, za + .5, key=21)
    S.cyl("z", (CX, CY), 1.1, za + .5, za + 1.4, cls="focus", key=22, rings=((.75, "ln-fill"), (.4, "ln-fill")))
    S.halo((CX, CY, za + .5), 1.9)
    S.tube([(CX + .6, CY - .9, za + 1.2), (CX + 2.6, CY - 1.8, za + 1.6), (9.5, 1.4, z0 + 3.0), (10.4, 1.8, z0 + 2.2)], .16, key=23)

    # the sound path: from the emitter down through the skull, bending there, to the deep spot
    for dx in (-.8, 0, .8):
        S.path([(CX + dx, CY, za - .02), (CX + dx * .7 + .3, CY + .5, zk + .8), (CX + dx * .45 + .6, CY + .9, zk),
                (TX, TY, top + .25)], "dash", key=500)

    # A: the clinic console that plans the dose and keeps heat under a cap
    S.sub("console")
    S.box(10.0, 1.0, z0, 3.2, 2.6, 2.4, key=30)
    S.box(10.4, 1.3, z0 + 2.4, 2.4, 2.0, .12, key=31)
    S.flat([(10.6, 1.5, z0 + 2.521), (12.6, 1.5, z0 + 2.521), (12.6, 3.1, z0 + 2.521), (10.6, 3.1, z0 + 2.521)], "fd", key=31.5)

    # F: the gap. No test in people has been run. Drawn as a dashed, hatched box: it is not a part.
    S.ghost(10.2, 4.6, z0, 2.8, 2.4, 1.6)

    S.callout((13.2, 2.3, z0 + 1.6), 70, -25, "A", "Clinic console", "would plan the dose and cap the heat", side="right")
    S.callout((0, D * .5, za + .15), -70, 0, "B", "Scalp and gel pad", "pad is used once", side="left", phone=False)
    S.callout((CX + .2, CY - 1.0, za + 1.4), 60, -40, "C", "Sound emitter", "would aim sound through bone", state="focus", side="right")
    S.callout((0, D * .5, zk + .4), -70, 0, "D", "Skull", "bends sound differently in each person", side="left", phone=False)
    S.callout((TX, TY, top + .25), -150, 40, "E", "Deep brain spot", "where the sound is aimed", side="left")
    S.callout((13.0, 5.8, z0 + .8), 70, 30, "F", "Tests in people", "not done yet; a gap, not a part", state="notrun", side="right")
    return S


TITLE = ("The planned SonoFocus headset aiming sound through the scalp and skull to a deep brain spot, "
         "with the head drawn as separate layers and a clinic console beside it")
CAPTION = "A to E are the planned parts and the layers of the head. C is in colour: the part we would design first. F is a gap."

if __name__ == "__main__":
    print(defs())
    print(scene().figure(TITLE, "Teaching picture", 1, CAPTION))
