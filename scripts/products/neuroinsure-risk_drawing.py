"""NeuroInsure Risk Desk signature drawing: the path one implant test log takes, from a pasted table of bench-test
results to a saved, fingerprinted result and a report an insurer could keep.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the 90% pass-floor check.
Pricing a policy is not built, and a licensed actuary must still review, so that step is drawn as a ghost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def test_log_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the test log, a sheet of rows (one bench test per row, with a status column)
    S.sub("test log")
    S.shadow(0, .4, 3.6, 3.4, .8, .8)
    S.box(0, .4, z0, 3.6, 3.4, .25, key=0)
    top = z0 + .251
    for i in range(5):
        x = .5 + i * .6
        S.line((x, .8, top), (x, 3.4, top), "ln", key=1)
    S.line((.3, 2.7, top), (3.3, 2.7, top), "ln-fill", key=1.5)

    # B: the tool reads the rows and counts the failed ones
    S.sub("row counter")
    S.line((3.6, 2.1, z0 + .3), (5.2, 2.1, z0 + .3), "dash", key=2)
    S.shadow(5.2, .9, 2.6, 2.4, .7, .7)
    S.box(5.2, .9, z0, 2.6, 2.4, 1.2, key=3)
    for k in range(3):
        S.line((5.6 + k * .5, 3.3, z0 + .3), (5.6 + k * .5, 3.3, z0 + .9), "ln", key=3.5)

    # C: the pass-floor check (the one part in focus): at least 90% of rows must pass
    S.sub("pass floor check")
    S.line((7.8, 2.1, z0 + .3), (9.4, 2.1, z0 + .3), "dash", key=4)
    S.box(9.4, 1.3, z0, 1.6, 1.6, .5, key=5)
    S.box(9.6, 1.5, z0 + .5, 1.2, 1.2, .7, cls="focus", key=6)
    S.halo((10.2, 2.1, z0 + .02), 1.6)

    # D: the saved result, with a run number and a tamper check (SHA-256 code)
    S.sub("saved result")
    S.line((11.0, 2.1, z0 + .3), (12.6, 2.1, z0 + .3), "dash", key=7)
    S.shadow(12.6, 1.0, 2.2, 2.2, .7, .7)
    S.cyl("z", (13.7, 2.1), 1.1, z0, z0 + 1.4, key=8, rings=((.7, "ln-fill"),))

    # E: the PDF report and ZIP bundle to download
    S.sub("report")
    S.line((14.8, 2.1, z0 + .3), (16.2, 2.1, z0 + .3), "dash", key=9)
    S.box(16.2, 1.2, z0, 1.6, 1.8, .15, key=10)
    S.box(16.5, 1.5, z0 + .15, 1.6, 1.8, .15, key=11)

    # F: pricing a policy and the actuary's review: not built, so a ghost box, never a solid part
    S.line((18.1, 2.1, z0 + .3), (19.0, 2.1, z0 + .3), "dash", key=12)
    S.ghost(19.0, 1.0, z0, 2.4, 2.2, 1.4, key=13)

    S.callout((1.8, 2.1, z0 + .3), -60, 10, "A", "Test log", "one bench test per row", side="left")
    S.callout((6.5, 3.3, z0 + .6), -30, 70, "B", "Row count", "finds the failed rows", side="below")
    S.callout((10.2, 2.1, z0 + 1.2), 40, -65, "C", "90% line", "pass or flag", state="focus", side="above")
    S.callout((13.7, 3.2, z0 + .7), -20, 75, "D", "Saved result", "run number and tamper check", side="below", phone=False)
    S.callout((17.3, 2.4, z0 + .3), 20, -90, "E", "Report", "PDF and ZIP", side="above")
    S.callout((20.2, 3.2, z0 + .7), 40, 40, "F", "Pricing", "not built; an actuary must still review", state="notrun", side="right")
    return S


TITLE = ("The path one implant test log takes in NeuroInsure Risk Desk: a table of test results, a row count, "
         "a 90% pass line, a saved result, a report, and an unbuilt pricing step")
CAPTION = "A to F follow one test log. C is in colour because the 90% check is the core step. F, pricing, is not built."

if __name__ == "__main__":
    print(test_log_path().figure(TITLE, "Teaching picture", 1, CAPTION))
