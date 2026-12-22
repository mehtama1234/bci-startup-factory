"""NeuroMicro signature drawing: the path one check takes through the software prototype.
An engineer types four numbers into a form: two for a brain micro-robot, two for a directional
DBS (deep brain stimulation) lead. Fixed rule checks compare them with limits, a plain result
comes back in two parts, and the run is saved with a receipt code.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the rule checks, the work
the product does. A live feed from a real scanner or stimulator is not built, so it is drawn as a
ghost (a gap, not a part) with a not-run callout.
Run:  python3 scripts/products/neuromicro-robot_drawing.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def check_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 21.4, 6.6, .5, grid=1.5)
    z0 = .5

    # A: a live feed from a scanner tracking the robot, or from a DBS stimulator. Not built: a ghost box
    S.ghost(0, .8, z0, 2.4, 2.4, 1.4, key=0)
    S.line((2.4, 2.0, z0 + .6), (3.6, 2.0, z0 + .6), "dash", key=0.5)

    # B: the form, a flat card with two pairs of typed numbers (robot pair, DBS lead pair)
    S.sub("form with four numbers")
    S.shadow(3.6, .4, 3.0, 3.2, .7, .7)
    S.box(3.6, .4, z0, 3.0, 3.2, .35, key=1)
    top = z0 + .351
    for i in range(2):
        for j in range(2):
            S.box(3.9 + j * 1.25, .8 + i * 1.3, top, 1.0, .9, .12, key=2 + i * .1 + j * .01)
    S.line((6.6, 2.0, z0 + .2), (8.0, 2.0, z0 + .2), "ln", key=2.9)

    # C: the rule checks (the one part in focus): fixed limits for robot movement and for the DBS lead
    S.sub("rule checks")
    S.shadow(8.0, .8, 2.4, 2.4, .7, .7)
    S.box(8.0, .8, z0, 2.4, 2.4, 1.0, key=3)
    S.box(8.3, 1.1, z0 + 1.0, 1.8, 1.8, .9, cls="focus", key=4)
    S.halo((9.2, 2.0, z0 + .02), 1.9)
    S.line((10.4, 2.0, z0 + .5), (11.8, 2.0, z0 + .5), "ln", key=4.5)

    # D: the result card, two parts: micro-robot movement, and the DBS lead setting
    S.sub("result card")
    S.shadow(11.8, .6, 2.8, 2.8, .7, .7)
    S.box(11.8, .6, z0, 2.8, 2.8, .35, key=5)
    rt = z0 + .351
    S.box(12.1, .9, rt, 2.2, 1.0, .12, key=6)
    S.box(12.1, 2.1, rt, 2.2, 1.0, .12, key=6.1)
    S.line((14.6, 2.0, z0 + .2), (16.2, 2.0, z0 + .2), "ln", key=6.5)

    # E: the saved record with its receipt code, kept apart for each team
    S.sub("saved record")
    S.shadow(16.2, .8, 2.4, 2.4, .7, .7)
    S.cyl("z", (17.4, 2.0), 1.1, z0, z0 + 1.6, key=7, rings=((.7, "ln-fill"),))

    S.callout((1.2, 2.0, z0 + 1.4), -40, -70, "A", "Live scanner or lead feed", "not built; you type the numbers", state="notrun", side="above")
    S.callout((4.4, .6, z0 + .4), -60, 60, "B", "Form", "four numbers you type", side="below")
    S.callout((9.2, 2.0, z0 + 1.9), 30, -80, "C", "Rule checks", "compare each number with a fixed limit", state="focus", side="above")
    S.callout((12.6, .8, z0 + .45), -10, 80, "D", "Result", "robot part and lead part, pass or fail", side="below")
    S.callout((17.4, 2.0, z0 + 1.6), 40, -60, "E", "Saved record", "with a receipt code", side="right")
    return S


TITLE = ("How one check moves through NeuroMicro: a live feed that is not built, a form with four typed numbers, "
         "fixed rule checks, a two-part result, and a saved record with a receipt code")
CAPTION = "A to E follow one check. C is in colour because the rule checks are the work the product does. A is a gap."

if __name__ == "__main__":
    print(check_path().figure(TITLE, "Teaching picture", 1, CAPTION))
