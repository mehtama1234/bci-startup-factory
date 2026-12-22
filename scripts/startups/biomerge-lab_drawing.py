"""BioMerge Lab's signature drawing: a living patch on the brain surface, read by sound from outside the head.
Built with the house drawkit (scripts/house_drawkit, MIT). The layers are lifted apart like a cake.
One rust part: the living patch (the idea's core). A stiff metal wire with scar round it sits beside it for comparison.
The gap (no test in people yet) is a dashed ghost box, which is a gap, not a part."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from house_drawkit.scene import Scene, defs  # noqa: E402

W, D = 9.0, 6.5
GAP = 4.6


def biomerge():
    S = Scene(12, gp=False)
    S.slab(-1.5, -1.5, W + 7.5, D + 3, .5, grid=1.5)
    z0 = .5
    S.shadow(0, 0, W, D, 1.2, 1.2)
    # dashed corner posts the lifted layers slide along
    for (px, py) in ((0, D), (W, D), (W, 0)):
        S.line((px, py, z0 + .2), (px, py, z0 + 2 * GAP + 1.0), "dash", key=-50)

    # D: brain tissue, with folds on top
    S.sub("brain tissue")
    S.box(0, 0, z0, W, D, 1.8, key=0)
    top = z0 + 1.801
    for i in range(1, 5):
        y = i * 1.3
        S.path([(.6, y, top), (2.4, y + .35, top), (4.5, y - .3, top), (6.6, y + .3, top), (8.4, y, top)], "ln-fill", key=1)

    # E: a stiff metal wire for comparison, with a ring of scar round it where it enters
    S.sub("stiff wire")
    S.cyl("z", (7.4, 1.4), .55, top, top + .18, key=2, rings=((.3, "ln-fill"),))
    S.box(7.3, 1.3, top + .18, .2, .2, 1.6, key=3)

    # C: the living patch: engineered cells on a soft carrier, lying on the surface (the one part in focus)
    S.sub("living patch")
    S.box(2.2, 1.8, top, 3.6, 2.8, .14, key=4)
    S.box(2.5, 2.1, top + .14, 3.0, 2.2, .12, cls="focus", key=5)
    S.halo((4.0, 3.2, top + .14), 2.6)

    # B: the skull, a bone plate lifted above
    zk = z0 + GAP
    S.sub("skull")
    S.box(0, 0, zk, W, D, .8, key=10)
    S.flat([(.001, D + .001, zk + .15), (W, D + .001, zk + .15), (W, D + .001, zk + .65), (.001, D + .001, zk + .65)], "tex", key=10.5)

    # A: the scalp with a small sound reader resting on it; dashed lines show sound going down to the patch
    za = z0 + 2 * GAP
    S.sub("scalp and sound reader")
    S.box(0, 0, za, W, D, .35, key=20)
    S.cyl("z", (4.0, 3.2), 1.2, za + .35, za + 1.05, key=21, rings=((.8, "ln-fill"), (.4, "ln-fill")))
    for (dx, dy) in ((-.7, 0), (0, 0), (.7, 0)):
        S.line((4.0 + dx, 3.2 + dy, za - .05), (4.0 + dx * .6, 3.2 + dy, zk + .85), "dash", key=15)
        S.line((4.0 + dx * .6, 3.2 + dy, zk - .05), (4.0 + dx * .4, 3.2 + dy, top + .3), "dash", key=8)

    # F: the step not done yet: tests in people. A ghost box: a gap, not a part.
    S.ghost(W + 2.0, 1.0, z0, 3.0, 3.0, 2.4)

    S.callout((0, D * .6, za + .2), -70, 0, "A", "Sound reader", "sits on the scalp", side="left")
    S.callout((0, D * .6, zk + .4), -70, 0, "B", "Skull", "sound passes through", side="left")
    S.callout((2.5, 4.3, top + .2), -110, -16, "C", "Living patch", "engineered cells, soft", state="focus", side="left")
    S.callout((0, D * .6, z0 + .9), -70, 18, "D", "Brain tissue", "", side="left")
    S.callout((7.5, 1.4, top + 1.6), 40, -10, "E", "Stiff metal wire", "scar may form round it (not sourced)", side="right")
    S.callout((W + 3.5, 2.5, z0 + 2.4), 40, -20, "F", "Tests in people", "not done; a gap, not a part", state="notrun", side="right")
    return S


TITLE = ("A living patch on the brain surface, read by a sound reader on the scalp, with a stiff metal wire beside it "
         "for comparison, layers drawn apart")
CAPTION = ("A to E are layers and parts. C is in colour: it is the idea. F is a gap, because no test in people has been done. "
           "The sound path is planned; it has not been shown to work.")

if __name__ == "__main__":
    if "--defs" in sys.argv:
        print(defs())
    print(biomerge().figure(TITLE, "Teaching picture", 1, CAPTION))
