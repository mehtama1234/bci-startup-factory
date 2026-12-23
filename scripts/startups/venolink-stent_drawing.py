"""VenoLink Stent-16 signature drawing: a mesh stent-electrode resting inside a large vein on top of the brain, reached
through a neck vein by catheter, with no opening in the skull.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the stent-electrode inside the vein.
Where the sealed electronics and power sit is not chosen yet, so that is drawn as a ghost (a gap, not a part).
Run with --defs to print the shared hatch patterns, which go once near the top of the page."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene, defs  # noqa: E402


def vein_route():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 22.4, 7.4, .5, grid=1.5)
    z0 = .5

    # A: a block of brain tissue, with soft folds drawn across its top
    S.sub("brain tissue")
    S.shadow(0, 0, 10.0, 5.0, .9, .9)
    S.box(0, 0, z0, 10.0, 5.0, 1.8, key=0)
    top = z0 + 1.801
    for y in (.8, 1.6, 3.4, 4.2):
        S.path([(.5, y, top), (2.6, y + .25, top), (5.0, y - .2, top), (7.4, y + .25, top), (9.5, y, top)], "ln-fill", key=1)

    # B: the large vein that runs along the top middle of the brain, drawn as a tube lying on the tissue
    S.sub("brain vein")
    vy, vz, vr = 2.5, top + .7, .7
    S.cyl("x", (vy, vz), vr, -.4, 10.4, key=2)

    # C: the stent-electrode (the one part in focus): a short mesh sleeve pressed against the vein wall
    S.sub("stent-electrode")
    S.cyl("x", (vy, vz), vr + .1, 3.6, 6.4, cls="focus", key=3, rings=((.75, "ln-fill"),))
    S.halo((5.0, vy, top), 2.0)

    # D: the catheter route: in through a neck vein and up into the brain vein. A dashed route, not a part
    S.path([(10.4, vy, vz), (11.6, vy, vz), (12.4, vy, z0 + 1.2), (12.4, vy, z0 + .3)], "dash", key=4)

    # E: where the sealed electronics and power sit is not chosen yet: a ghost box, never a solid part
    S.ghost(13.2, 1.3, z0, 2.4, 2.4, 1.4, key=5)
    S.line((12.4, vy, z0 + .3), (13.2, vy, z0 + .3), "dash", key=5.5)
    S.line((15.6, vy, z0 + .6), (17.0, vy, z0 + .6), "dash", key=5.6)

    # F: a home computer where the decoder turns brain signals into clicks
    S.sub("home computer")
    S.shadow(17.0, 1.2, 2.6, 2.6, .7, .7)
    S.box(17.0, 1.2, z0, 2.6, 2.6, .2, key=6)
    S.box(18.9, 1.5, z0 + .2, .25, 2.0, 2.4, key=7)
    for k in range(4):
        zz = z0 + 2.2 - k * .45
        S.line((18.899, 1.8, zz), (18.899, 1.8 + (1.2 if k % 2 == 0 else .7), zz), "ln", key=8)

    S.callout((0, 2.5, z0 + .9), -60, 30, "A", "Brain tissue", "the movement area", side="left")
    S.callout((.8, vy, vz + vr), -70, -40, "B", "Brain vein", "runs along the top", side="left")
    S.callout((5.0, vy, vz + vr + .1), 30, -100, "C", "Stent-electrode", "mesh with contacts", state="focus", side="above")
    S.callout((12.4, vy, z0 + 1.0), -40, 90, "D", "Catheter route", "in through a neck vein", side="below")
    S.callout((14.4, 2.5, z0 + 1.4), 70, -110, "E", "Electronics and power", "not chosen yet; a gap, not a part", state="notrun", side="above")
    S.callout((19.0, 2.5, z0 + 1.8), 50, 30, "F", "Home computer", "signals into clicks", side="right")
    return S


TITLE = ("VenoLink Stent-16 as planned: a mesh stent-electrode inside a brain vein, reached through a neck vein, "
         "an unchosen electronics unit, and a home computer")
CAPTION = "A to F follow the planned route up from the neck vein. No skull opening is planned for the stent. C, in colour, is the idea. E is a gap."

if __name__ == "__main__":
    if "--defs" in sys.argv:
        print(defs())
    else:
        print(vein_route().figure(TITLE, "Teaching picture", 1, CAPTION))
