"""CortexFilm Studio's signature drawing: the first product in use during brain surgery.
A thin film rests on the exposed brain surface, a flat cable carries its signals to a mapping cart, and the screen shows a map.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the thin film. The later long-term implant is not
designed yet, so it is a dashed ghost with a "not run" callout, never a drawn part."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

BW, BD, BH = 7.0, 6.0, 2.2      # the block of brain tissue, seen as an opening in surgery


def surgery():
    S = Scene(13, gp=False)
    S.slab(-1.5, -1.5, 19.5, BD + 4.5, .5, grid=1.5)
    z0 = .5

    # A: the brain surface, a block with folds drawn on top
    S.sub("brain surface")
    S.shadow(0, 0, BW, BD, 1.0, 1.0)
    S.box(0, 0, z0, BW, BD, BH, key=0)
    top = z0 + BH + .001
    for i in range(1, 5):
        y = i * 1.2
        S.path([(.4, y, top), (1.6, y + .35, top), (3.2, y - .3, top), (4.9, y + .3, top), (6.6, y, top)], "ln-fill", key=1)

    # B: the thin film (the one part in focus), with its grid of contact points
    S.sub("thin film")
    fx, fy, fw, fd = 1.4, 1.2, 4.0, 3.4
    S.box(fx, fy, top, fw, fd, .08, cls="focus", key=10)
    S.halo((fx + fw / 2, fy + fd / 2, top + .08), 3.0)
    for i in range(1, 6):
        for j in range(1, 5):
            S.path([(fx + i * fw / 6 - .07, fy + j * fd / 5, top + .09), (fx + i * fw / 6 + .07, fy + j * fd / 5, top + .09)], "ln", key=11)

    # C: the flat cable from the film's edge down to the cart
    S.sub("cable")
    S.tube([(fx + fw, fy + 1.4, top + .1), (BW + .4, fy + 1.4, top - .2), (BW + 1.4, 2.8, z0 + .4), (10.6, 3.2, z0 + .3)], .12, key=20)

    # D: the mapping cart: a base, a post and a screen with a simple map
    S.sub("mapping cart")
    cx, cy = 11.0, 2.0
    S.shadow(cx, cy, 3.0, 2.6, .8, .8)
    S.box(cx, cy, z0, 3.0, 2.6, .7, key=30)
    S.cyl("z", (cx + 1.5, cy + 1.3), .25, z0 + .7, z0 + 4.2, key=31)
    S.box(cx + .2, cy + 1.1, z0 + 4.2, 2.6, .4, 2.2, key=32)
    sy = cy + 1.5 + .001
    for k in range(3):
        zz = z0 + 4.7 + k * .55
        S.path([(cx + .5, sy, zz), (cx + 1.1, sy, zz + .2), (cx + 1.7, sy, zz - .15), (cx + 2.5, sy, zz + .1)], "ln", key=33)

    # E: the later long-term implant: not designed, so a dashed ghost
    S.sub("later implant")
    S.ghost(15.5, 5.6, z0, 2.0, 1.6, .9, key=40)

    S.callout((1.2, BD, z0 + .9), -70, 0, "A", "Brain surface", "open during surgery", side="left")
    S.callout((fx, fy + fd - .4, top + .1), -95, -40, "B", "Thin film", "rests on the surface", state="focus", side="left")
    S.callout((BW + 1.4, 2.8, z0 + .4), 0, -95, "C", "Flat cable", "carries the signals", side="above")
    S.callout((cx + 2.8, cy + 1.1, z0 + 5.5), 50, 0, "D", "Mapping cart", "screen shows the map", side="right")
    S.callout((17.5, 6.4, z0 + .9), 40, 20, "E", "Long-term implant", "a later plan, not designed", state="notrun", side="right")
    return S


TITLE = ("A sketch of how the planned first version would sit during surgery: a thin film on the brain surface, "
         "a flat cable, and a cart whose screen shows the map")
CAPTION = ("A to D show surgery with the first version. B is in colour: the film is what this idea is about. "
           "E is dashed: a later plan, not a part.")

if __name__ == "__main__":
    print(surgery().figure(TITLE, "Teaching picture", 1, CAPTION))
