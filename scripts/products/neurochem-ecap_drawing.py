"""NeuroChem Safety Check signature drawing: how one check runs, from four typed numbers to a plain pass or hold.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the pass-or-hold result.
Exports for review packs are planned but not built, so they are drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def check_flow():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 24.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the form with four numbers (four bars on a flat card)
    S.sub("your four numbers")
    S.shadow(0, .6, 3.2, 2.8, .7, .7)
    S.box(0, .6, z0, 3.2, 2.8, .25, key=0)
    for k in range(4):
        y = 1.0 + k * .6
        S.box(.4, y, z0 + .25, 2.4 - (k % 2) * .8, .3, .12, key=1 + k * .01)

    S.line((3.2, 2.0, z0 + .3), (4.6, 1.2, z0 + .3), "ln", key=1.5)
    S.line((3.2, 2.0, z0 + .3), (4.6, 2.8, z0 + .3), "ln", key=1.6)

    # B: sensor checks, four limits (two from your numbers, two fixed)
    S.sub("dopamine sensor checks")
    S.shadow(4.6, -.4, 3.0, 1.6, .7, .7)
    S.box(4.6, -.4, z0, 3.0, 1.6, .9, key=2)
    for k in range(4):
        S.line((4.9 + k * .6, 1.2, z0 + .25), (4.9 + k * .6, 1.2, z0 + .65), "ln", key=2.5)

    # C: gene and light checks, six limits (two from your numbers, four fixed)
    S.sub("gene and light checks")
    S.shadow(4.6, 2.4, 3.0, 1.8, .7, .7)
    S.box(4.6, 2.4, z0, 3.0, 1.8, .9, key=3)
    for k in range(6):
        S.line((4.8 + k * .45, 4.2, z0 + .25), (4.8 + k * .45, 4.2, z0 + .65), "ln", key=3.5)

    S.line((7.6, .4, z0 + .45), (9.6, 1.6, z0 + .45), "ln", key=3.8)
    S.line((7.6, 3.3, z0 + .45), (9.6, 2.4, z0 + .45), "ln", key=3.9)

    # D: the plain pass-or-hold result (the one part in focus)
    S.sub("pass or hold")
    S.box(9.6, 1.0, z0, 2.0, 2.0, .5, key=4)
    S.box(9.8, 1.2, z0 + .5, 1.6, 1.6, .6, cls="focus", key=5)
    S.halo((10.6, 2.0, z0 + .02), 1.9)

    # E: the saved record with a fingerprint code
    S.line((11.6, 2.0, z0 + .4), (13.6, 2.0, z0 + .4), "ln", key=5.5)
    S.sub("saved record")
    S.shadow(13.6, 1.0, 2.2, 2.0, .7, .7)
    S.cyl("z", (14.7, 2.0), 1.0, z0, z0 + .5, key=6)
    S.cyl("z", (14.7, 2.0), 1.0, z0 + .6, z0 + 1.1, key=6.1)
    S.cyl("z", (14.7, 2.0), 1.0, z0 + 1.2, z0 + 1.7, key=6.2)

    # F: exports for review packs are planned, not built: a ghost box
    S.line((15.7, 2.0, z0 + .6), (17.4, 2.0, z0 + .6), "dash", key=6.5)
    S.ghost(17.4, .8, z0, 2.6, 2.4, 1.6, key=7)

    S.callout((0, 2.0, z0 + .2), -60, 10, "A", "Your four numbers", "typed into a short form", side="left")
    S.callout((6.1, .4, z0 + .9), -40, -70, "B", "Sensor checks", "4 limits, 2 use fixed example values", side="above")
    S.callout((6.1, 4.2, z0 + .5), -30, 70, "C", "Gene and light checks", "6 limits, 4 use fixed example values", side="below")
    S.callout((10.6, 2.0, z0 + 1.1), 40, -80, "D", "Pass or hold", "one plain answer", state="focus", side="above")
    S.callout((14.7, 3.0, z0 + .4), 30, 60, "E", "Saved record", "with a fingerprint code", side="below", phone=False)
    S.callout((18.7, 2.0, z0 + 1.6), 50, -40, "F", "Review pack export", "not built yet", state="notrun", side="right")
    return S


TITLE = ("How one NeuroChem Safety Check runs: four typed numbers, sensor checks, gene and light checks, "
         "a pass or hold, a saved record, and an unbuilt export")
CAPTION = "Steps A to E are built, checked only by NeuroForge OS with no outside review. F, a review pack export, is not built yet."

if __name__ == "__main__":
    # The value already says "not built yet"; the kit's "(not run)" would repeat it.
    print(check_flow().figure(TITLE, "Teaching picture", 1, CAPTION).replace(" (not run)", ""))
