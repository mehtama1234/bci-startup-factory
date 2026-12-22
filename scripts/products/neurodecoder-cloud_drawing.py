"""NeuroDecoder Cloud signature drawing: the path a decoder trial log takes, from a pasted table to a downloadable report.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the check against draft limits.
A real study in people has not been done, so it is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def log_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the trial log, a short stack of paper sheets with ruled rows (one trial per row)
    S.sub("trial log")
    S.shadow(0, .4, 3.2, 3.2, .7, .7)
    for k in range(3):
        S.box(0 + k * .12, .4 + k * .12, z0 + k * .14, 3.0, 3.0, .12, key=k * .1)
    top = z0 + .42 + .001
    for i in range(5):
        y = .9 + i * .48
        S.line((.6, y, top), (2.9, y, top), "ln", key=.5)

    # B: the server reads the table and works out three numbers
    S.sub("server")
    S.line((3.4, 2.0, z0 + .3), (5.2, 2.0, z0 + .3), "dash", key=1)
    S.shadow(5.2, .6, 2.8, 2.8, .8, .8)
    S.box(5.2, .6, z0, 2.8, 2.8, 1.6, key=2)
    for k in range(3):
        S.line((5.6, 3.4, z0 + .35 + k * .4), (7.6, 3.4, z0 + .35 + k * .4), "ln", key=2.5)

    # C: the check against draft limits (the one part in focus)
    S.sub("draft limits check")
    S.line((8.0, 2.0, z0 + .3), (9.4, 2.0, z0 + .3), "dash", key=3)
    S.box(9.4, 1.3, z0, 1.4, 1.4, .5, key=4)
    S.box(9.55, 1.45, z0 + .5, 1.1, 1.1, .5, cls="focus", key=5)
    S.halo((10.1, 2.0, z0 + .02), 1.5)

    # D: four simulated checks, drawn as four small blocks; some use fixed stand-in numbers
    S.sub("simulated checks")
    S.line((10.8, 2.0, z0 + .3), (12.2, 2.0, z0 + .3), "dash", key=6)
    S.shadow(12.2, .6, 2.8, 2.8, .7, .7)
    for i in range(2):
        for j in range(2):
            S.box(12.2 + i * 1.5, .6 + j * 1.5, z0, 1.3, 1.3, .9 - .2 * (i + j), key=7 + i + j * .1)

    # E: the report, a PDF page and a ZIP bundle with a fingerprint file
    S.sub("report")
    S.line((15.0, 2.0, z0 + .3), (16.4, 2.0, z0 + .3), "dash", key=8)
    S.box(16.4, 1.0, z0, 1.8, 2.2, .12, key=9)
    S.box(16.6, 1.2, z0 + .12, .2, 1.8, 2.0, key=10)
    for k in range(4):
        zz = z0 + 1.8 - k * .4
        S.line((16.599, 1.45, zz), (16.599, 1.45 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=11)

    # F: a study in real people has not been done: a ghost box, never a solid part
    S.line((18.2, 2.0, z0 + .3), (19.4, 2.0, z0 + .3), "dash", key=12)
    S.ghost(19.4, .9, z0, 2.4, 2.2, 1.4, key=13)

    S.callout((.0, 2.0, z0 + .3), -60, 10, "A", "Trial log", "one trial per row", side="left")
    S.callout((6.6, 3.4, z0 + 1.0), -30, 70, "B", "Server reads it", "delay, hits, word errors", side="below")
    S.callout((10.1, 2.0, z0 + 1.0), -20, -80, "C", "Draft limits", "pass or hold", state="focus", side="above")
    S.callout((13.6, 2.0, z0 + .9), -10, 80, "D", "Simulated checks", "two use only fixed numbers", side="below")
    S.callout((17.3, 2.0, z0 + 1.8), 40, -60, "E", "Report", "PDF and ZIP", side="above")
    S.callout((20.6, 2.0, z0 + 1.4), 40, 70, "F", "Study in people", "not done; a gap", state="notrun", side="right")
    return S


TITLE = ("The path a decoder trial log takes in NeuroDecoder Cloud: a table, a server, a check against draft limits, "
         "simulated checks, a report and a study not yet done")
CAPTION = "A to F follow one trial log. C is in colour because the limits check is the core step. F is a gap."

if __name__ == "__main__":
    print(log_path().figure(TITLE, "Teaching picture", 1, CAPTION))
