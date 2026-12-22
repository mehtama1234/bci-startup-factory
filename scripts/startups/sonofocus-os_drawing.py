"""SonoFocus OS signature drawing: the one idea only this startup has. Every skull bends sound differently, so the aim would be
corrected for each head. The head is drawn as separate layers. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the skull, where the bending happens. Three solid paths are the corrected aim and meet at the deep spot;
one dashed path is the same sound with no correction, and it lands wide of the spot.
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

    # the brain (callout E), with the deep spot marked on top of it
    S.sub("brain")
    S.box(0, 0, z0, W, D, 1.2, key=0)
    top = z0 + 1.201
    for i in range(1, 5):
        y = i * 1.2
        S.path([(.5, y, top), (2.0, y + .3, top), (3.8, y - .25, top), (5.4, y + .3, top), (6.6, y, top)], "ln-fill", key=1)
    S.cyl("z", (TX, TY), .45, top, top + .25, key=2, rings=((.22, "ln-fill"),))

    # C: the skull, a thick plate of bone. The one part in focus: this is where each head bends the sound.
    zk = z0 + GAP
    S.sub("skull")
    S.box(0, 0, zk, W, D, .8, cls="focus", key=10)
    S.halo((CX + .3, CY + .5, zk + .8), 1.7, key=11)

    # A, B: the scalp with the gel pad and, on top, the sound emitter (the one part in focus)
    za = z0 + 2 * GAP
    S.sub("scalp and headset")
    S.box(0, 0, za, W, D, .3, key=20)
    S.cyl("z", (CX, CY), 1.35, za + .3, za + .5, key=21)
    S.cyl("z", (CX, CY), 1.1, za + .5, za + 1.4, key=22, rings=((.75, "ln-fill"), (.4, "ln-fill")))
    S.tube([(CX + .6, CY - .9, za + 1.2), (CX + 2.6, CY - 1.8, za + 1.6), (9.5, 1.4, z0 + 3.0), (10.4, 1.8, z0 + 2.2)], .16, key=23)

    # the corrected aim: from the emitter down through the skull, bending there, to meet at the deep spot
    for dx in (-.8, 0, .8):
        S.path([(CX + dx, CY, za - .02), (CX + dx * .7 + .3, CY + .5, zk + .8), (CX + dx * .45 + .6, CY + .9, zk),
                (TX, TY, top + .25)], "ln", key=500)
    # the same sound with no correction: it bends the wrong way in the bone and lands wide of the spot
    S.path([(CX, CY, za - .02), (CX + .3, CY + .5, zk + .8), (CX + 1.3, CY + 1.4, zk), (6.0, 5.6, top)], "ghost", key=501)

    # D: the clinic console that plans the dose and keeps heat under a cap
    S.sub("console")
    S.box(10.0, 1.0, z0, 3.2, 2.6, 2.4, key=30)
    S.box(10.4, 1.3, z0 + 2.4, 2.4, 2.0, .12, key=31)
    S.flat([(10.6, 1.5, z0 + 2.521), (12.6, 1.5, z0 + 2.521), (12.6, 3.1, z0 + 2.521), (10.6, 3.1, z0 + 2.521)], "fd", key=31.5)

    # G: the gap. No test in people has been run. Drawn as a dashed, hatched box: it is not a part.
    S.ghost(10.2, 4.6, z0, 2.8, 2.4, 1.6)

    S.callout((CX + .2, CY - 1.0, za + 1.4), 60, -40, "A", "Sound emitter", "would aim sound through bone", side="right")
    S.callout((0, D * .5, za + .15), -70, 0, "B", "Scalp and gel pad", "pad would be used once", side="left", phone=False)
    S.callout((0, D * .5, zk + .4), -70, 0, "C", "Skull", "bends sound its own way; the aim would be corrected for it", state="focus", side="left")
    S.callout((13.2, 2.3, z0 + 1.6), 70, -25, "D", "Clinic console", "would plan the dose and cap the heat", side="right")
    S.callout((TX, TY, top + .25), -150, 40, "E", "Deep brain spot", "where the corrected paths would meet", side="left")
    S.callout((6.0, 5.6, top), -165, 62, "F", "No correction", "the dashed path lands wide of the spot", side="left", phone=False)
    S.callout((13.0, 5.8, z0 + .8), 70, 30, "G", "Tests in people", "not done yet; a gap, not a part", state="notrun", side="right")
    return S


TITLE = ("The planned SonoFocus headset aiming sound through the scalp and skull to a deep brain spot. The skull bends the "
         "sound; three corrected paths would meet at the spot, and one uncorrected path lands wide of it")
CAPTION = ("C, the skull, is in colour: each one bends sound its own way, so the aim would be corrected per head. "
           "F, the dashed path, shows the miss with no correction. G is a gap.")

if __name__ == "__main__":
    print(defs())
    print(scene().figure(TITLE, "Teaching picture", 1, CAPTION))
