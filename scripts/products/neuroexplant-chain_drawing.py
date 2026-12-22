"""NeuroSterile Explant Check signature drawing: how one handling log for a removed brain implant is checked.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the status check with its 95% pass line.
The date and deadline check is planned but not built, so it is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def log_check():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 21.4, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the handling log, a stack of sheets with one row per handling step
    S.sub("handling log")
    S.shadow(0, .6, 3.4, 2.8, .7, .7)
    for k in range(3):
        S.box(0, .6, z0 + k * .18, 3.4, 2.8, .14, key=k * .1)
    top = z0 + .54 + .001
    for i in range(5):
        y = .9 + i * .5
        S.line((.3, y, top), (3.1, y, top), "ln", key=.5)
    S.line((2.4, .8, top), (2.4, 3.2, top), "ln", key=.6)

    S.line((3.6, 2.0, z0 + .3), (5.6, 2.0, z0 + .3), "dash", key=.9)

    # B: the status check (the one part in focus): counts the steps not marked as failed
    S.sub("status check")
    S.shadow(5.6, .8, 2.6, 2.4, .7, .7)
    S.box(5.6, .8, z0, 2.6, 2.4, .7, key=1)
    S.box(6.1, 1.3, z0 + .7, 1.6, 1.4, .8, cls="focus", key=2)
    S.halo((6.9, 2.0, z0 + .02), 1.9)

    # C: the date and deadline check, planned but not built
    S.ghost(5.6, 4.0, z0, 2.6, 1.6, 1.0, key=3)

    S.line((8.4, 2.0, z0 + .3), (10.4, 2.0, z0 + .3), "dash", key=3.5)

    # D: the result, pass or on hold
    S.sub("result")
    S.shadow(10.4, 1.0, 2.2, 2.0, .6, .6)
    S.box(10.4, 1.0, z0, 2.2, 2.0, .3, key=4)
    S.box(10.8, 1.3, z0 + .3, 1.4, 1.4, .3, key=5)

    S.line((12.8, 2.0, z0 + .3), (14.6, 2.0, z0 + .3), "dash", key=5.5)

    # E: the record files, a PDF report and a ZIP bundle with a fingerprint code
    S.sub("record files")
    S.shadow(14.6, .6, 3.6, 2.8, .7, .7)
    S.box(14.6, .6, z0, 1.6, 2.8, .5, key=6)
    S.box(16.6, .6, z0, 1.6, 2.8, .9, key=7)
    S.line((16.6, 2.0, z0 + .901), (18.2, 2.0, z0 + .901), "ln", key=7.5)

    S.callout((1.7, 2.0, z0 + .6), -50, -60, "A", "Handling log", "one row per step", side="left")
    S.callout((6.9, 2.0, z0 + 1.5), -20, -90, "B", "Status check", "pass rule: 95% not failed", state="focus", side="above")
    S.callout((6.9, 4.8, z0 + 1.0), 40, 70, "C", "Date check", "planned, not built", state="notrun", side="below")
    S.callout((11.5, 2.0, z0 + .6), 30, -70, "D", "Result", "one verdict for the log", side="above")
    S.callout((16.4, 2.0, z0 + .9), 50, 40, "E", "Record files", "PDF and ZIP", side="right")
    return S


TITLE = ("How NeuroSterile Explant Check reads a handling log: the log, a status check with a 95% pass rule, "
         "an unbuilt date check, a result and record files")
CAPTION = "A to E follow one log. B is in colour because it is the check itself. C is planned and not built."

if __name__ == "__main__":
    print(log_check().figure(TITLE, "Teaching picture", 1, CAPTION))
