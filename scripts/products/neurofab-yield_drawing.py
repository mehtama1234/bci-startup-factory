"""NeuroFab Yield signature drawing: the path a wafer's chip test results take, from a table to a hold or ready-for-QA-review answer.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the check against the 70% yield floor.
Real cleanroom measurements and a QA sign-off are not part of the tool, so they are drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def wafer_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the wafer, a thin silicon disc ruled into a grid of dies (the chips)
    S.sub("wafer")
    S.shadow(0, .4, 3.2, 3.2, .7, .7)
    S.cyl("z", (1.6, 2.0), 1.6, z0, z0 + .18, key=0)
    top = z0 + .18 + .001
    for i in range(-2, 3):
        d = i * .55
        h = (1.6 ** 2 - d ** 2) ** .5 - .1
        S.line((1.6 + d, 2.0 - h, top), (1.6 + d, 2.0 + h, top), "ln", key=.5)
        S.line((1.6 - h, 2.0 + d, top), (1.6 + h, 2.0 + d, top), "ln", key=.5)

    # B: the server reads one table row per die: contact resistance, leakage (stray) current, tester result
    S.sub("server")
    S.line((3.4, 2.0, z0 + .3), (5.2, 2.0, z0 + .3), "dash", key=1)
    S.shadow(5.2, .6, 2.8, 2.8, .8, .8)
    S.box(5.2, .6, z0, 2.8, 2.8, 1.6, key=2)
    for k in range(3):
        S.line((5.6, 3.4, z0 + .35 + k * .4), (7.6, 3.4, z0 + .35 + k * .4), "ln", key=2.5)

    # C: the check against the yield floor (the one part in focus)
    S.sub("yield floor check")
    S.line((8.0, 2.0, z0 + .3), (9.4, 2.0, z0 + .3), "dash", key=3)
    S.box(9.4, 1.3, z0, 1.4, 1.4, .5, key=4)
    S.box(9.55, 1.45, z0 + .5, 1.1, 1.1, .5, cls="focus", key=5)
    S.halo((10.1, 2.0, z0 + .02), 1.5)

    # D: three simulated checks (cleanroom dust, chip power, parts supply), drawn as three small blocks
    S.sub("simulated checks")
    S.line((10.8, 2.0, z0 + .3), (12.2, 2.0, z0 + .3), "dash", key=6)
    S.shadow(12.2, .6, 2.8, 2.8, .7, .7)
    for i in range(3):
        S.box(12.2 + i * .95, 1.2, z0, .8, 1.6, 1.1 - .25 * i, key=7 + i * .1)

    # E: the report, a PDF page and a ZIP pack with a fingerprint file
    S.sub("report")
    S.line((15.0, 2.0, z0 + .3), (16.4, 2.0, z0 + .3), "dash", key=8)
    S.box(16.4, 1.0, z0, 1.8, 2.2, .12, key=9)
    S.box(16.6, 1.2, z0 + .12, .2, 1.8, 2.0, key=10)
    for k in range(4):
        zz = z0 + 1.8 - k * .4
        S.line((16.599, 1.45, zz), (16.599, 1.45 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=11)

    # F: real cleanroom measurements and the QA team's sign-off stay outside the tool: a ghost box
    S.line((18.2, 2.0, z0 + .3), (19.4, 2.0, z0 + .3), "dash", key=12)
    S.ghost(19.4, .9, z0, 2.4, 2.2, 1.4, key=13)

    S.callout((.0, 2.0, z0 + .2), -60, 10, "A", "Wafer test results", "one row per chip", side="left")
    S.callout((6.6, 3.4, z0 + 1.0), -30, 70, "B", "Server reads it", "resistance, leakage, pass", side="below")
    S.callout((10.1, 2.0, z0 + 1.0), -20, -80, "C", "Yield floor", "hold, or ready for QA review", state="focus", side="above")
    S.callout((13.2, 2.0, z0 + 1.0), -10, 80, "D", "Simulated checks", "always example numbers", side="below", phone=False)
    S.callout((17.3, 2.0, z0 + 1.8), 40, -60, "E", "Report", "PDF and ZIP", side="above")
    S.callout((20.6, 2.0, z0 + 1.4), 40, 70, "F", "QA sign-off", "outside the tool; a gap", state="notrun", side="right")
    return S


TITLE = ("The path a wafer's test results take in NeuroFab Yield: a wafer, a server, a check against the yield floor, "
         "simulated checks, a report and a quality sign-off the tool does not do")
CAPTION = "A to F follow one wafer. C is in colour because the yield floor is the core step. D does not change the result. F is a gap."

if __name__ == "__main__":
    print(wafer_path().figure(TITLE, "Teaching picture", 1, CAPTION))
