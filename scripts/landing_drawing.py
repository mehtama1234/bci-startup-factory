"""The landing page's signature drawing: the five places a brain device can sit, lifted apart like the layers of a cake.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the brain-surface sheet. One gap: our 15 concepts
have no human data yet, drawn as a dashed, hatched ghost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_drawkit.scene import Scene  # noqa: E402

W, D = 9.0, 6.5
GAP = 5.2


def depths():
    S = Scene(12, gp=False)
    S.slab(-1.5, -1.5, W + 8.5, D + 3, .5, grid=1.5)
    z0 = .5
    S.shadow(0, 0, W, D, 1.2, 1.2)
    # guides: the dashed corner posts the layers slide along
    for (px, py) in ((0, D), (W, D), (W, 0)):
        S.line((px, py, z0 + .2), (px, py, z0 + 4 * GAP + 1.0), "dash", key=-50)

    # E: brain tissue (bottom), a thick block with folds drawn on top and hair-thin wires going in
    zt = z0
    S.sub("brain tissue")
    S.box(0, 0, zt, W, D, 1.6, key=0)
    top = zt + 1.601
    for i in range(1, 5):
        y = i * 1.3
        S.path([(.6, y, top), (2.4, y + .35, top), (4.5, y - .3, top), (6.6, y + .3, top), (8.4, y, top)], "ln-fill", key=1)
    S.box(5.4, 2.4, top, 2.0, 1.7, .45, key=2)
    S.path([(5.7, 4.1, top + .2), (5.7, 4.6, top), (5.9, 5.6, top)], "ln", key=2.5)
    S.path([(6.4, 4.1, top + .2), (6.5, 4.8, top), (6.9, 5.7, top)], "ln", key=2.5)
    S.path([(7.1, 4.1, top + .2), (7.4, 4.7, top), (8.0, 5.4, top)], "ln", key=2.5)

    # D: brain surface: a thin flexible sheet (the one in focus)
    zs = z0 + GAP
    S.sub("brain surface sheet")
    S.box(0, 0, zs, W, D, .18, key=10)
    S.box(1.6, 1.3, zs + .18, 5.8, 3.9, .12, cls="focus", key=11)
    S.halo((4.5, 3.25, zs + .18), 3.9)

    # C: a blood vein: a layer with a vessel running across and a mesh tube inside it
    zv = z0 + 2 * GAP
    S.sub("vein layer")
    S.box(0, 0, zv, W, D, .5, key=20)
    S.cyl("x", (3.4, zv + 1.1), .6, -.3, W + .3, key=21)
    S.cyl("x", (3.4, zv + 1.1), .68, 3.4, 6, key=22)

    # B: the skull: a thick bone plate with a sound emitter resting on it
    zk = z0 + 3 * GAP
    S.sub("skull")
    S.box(0, 0, zk, W, D, .9, key=30)
    S.flat([(.001, D + .001, zk + .15), (W, D + .001, zk + .15), (W, D + .001, zk + .75), (.001, D + .001, zk + .75)], "tex", key=30.5)
    S.cyl("z", (4.5, 3.25), 1.3, zk + .9, zk + 1.6, key=31, rings=((.9, "ln-fill"), (.5, "ln-fill")))

    # A: the scalp, with a soft headband lying on it
    za = z0 + 4 * GAP
    S.sub("scalp")
    S.box(0, 0, za, W, D, .35, key=40)
    S.tube([(.8, 1.8, za + .55), (3.2, 1.0, za + .55), (5.8, 1.0, za + .55), (8.2, 1.8, za + .55)], .22, key=41)
    S.box(3.7, .5, za + .35, 1.6, 1.0, .55, key=42)

    # the gap: our concepts in people, not run
    S.sub("our concepts in people")
    S.ghost(W + 2.2, .6, z0, 3.8, 3.8, 3.0)

    S.callout((0, D * .6, za + .2), -70, 0, "A", "Scalp", "no surgery", side="left")
    S.callout((0, D * .6, zk + .45), -70, 0, "B", "Skull", "sound through bone", side="left")
    S.callout((0, 3.4, zv + .5), -70, 0, "C", "Blood vein", "a sensor inside it", side="left")
    S.callout((1.6, 5.2, zs + .3), -90, 0, "D", "Brain surface", "a thin sheet", state="focus", side="left")
    S.callout((0, D * .6, zt + .8), -70, 0, "E", "Brain tissue", "hair-thin wires", side="left")
    S.callout((W + 6.0, 2.5, z0 + 1.5), 40, 30, "F", "Not tested: our 15 ideas", "not a place in the head", state="notrun", side="below")
    return S


TITLE = "Five places in the head a brain device can sit, from the scalp down to brain tissue, drawn as separate layers"
CAPTION = "A to E are places in the head. Some companies and ideas sit outside these places, such as the eye or spine. F shows none of our ideas has been tested in people."

if __name__ == "__main__":
    print(depths().figure(TITLE, "Teaching picture", 1, CAPTION))
