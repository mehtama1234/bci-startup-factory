"""NeuroTrial Ops signature drawing: the path a trial screening list takes, from a CSV file to a report.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the three rule checks.
The real approvals a trial needs (ethics board, safety board, FDA permission) are outside the
prototype and not done, so they are drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def trial_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the screening list, a stack of sheets with ruled rows (one row per person screened)
    S.sub("screening list")
    S.shadow(0, .4, 3.2, 3.2, .7, .7)
    for k in range(3):
        S.box(0 + k * .12, .4 + k * .12, z0 + k * .14, 3.0, 3.0, .12, key=k * .1)
    top = z0 + .42 + .001
    for i in range(5):
        y = .9 + i * .48
        S.line((.6, y, top), (2.9, y, top), "ln", key=.5)

    # B: the server counts who qualified, by hospital (site) and by treatment group
    S.sub("server")
    S.line((3.4, 2.0, z0 + .3), (5.2, 2.0, z0 + .3), "dash", key=1)
    S.shadow(5.2, .6, 2.8, 2.8, .8, .8)
    S.box(5.2, .6, z0, 2.8, 2.8, 1.6, key=2)
    for k in range(3):
        S.line((5.6, 3.4, z0 + .35 + k * .4), (7.6, 3.4, z0 + .35 + k * .4), "ln", key=2.5)

    # C: three rule checks with fixed limits (enrollment forecast, public listing, follow-up registry): the one part in focus
    S.sub("model checks")
    S.line((8.0, 2.0, z0 + .3), (9.4, 2.0, z0 + .3), "dash", key=3)
    S.box(9.4, .9, z0, 2.2, 2.2, .4, key=4)
    S.box(9.6, 1.1, z0 + .4, 1.8, 1.8, .9, cls="focus", key=5)
    S.halo((10.5, 2.0, z0 + .02), 1.8)

    # D: the report, a PDF page and a ZIP bundle with a fingerprint file
    S.sub("report")
    S.line((11.6, 2.0, z0 + .3), (13.4, 2.0, z0 + .3), "dash", key=6)
    S.box(13.4, 1.0, z0, 1.8, 2.2, .12, key=7)
    S.box(13.6, 1.2, z0 + .12, .2, 1.8, 2.0, key=8)
    for k in range(4):
        zz = z0 + 1.8 - k * .4
        S.line((13.599, 1.45, zz), (13.599, 1.45 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=9)

    # E: ethics board, safety board and FDA permission are still needed and not done: a ghost box
    S.line((15.2, 2.0, z0 + .3), (17.0, 2.0, z0 + .3), "dash", key=10)
    S.ghost(17.0, .7, z0, 2.8, 2.6, 1.6, key=11)

    S.callout((.0, 2.0, z0 + .3), -60, 10, "A", "Screening list", "one row per person", side="left")
    S.callout((6.6, 3.4, z0 + 1.0), -30, 70, "B", "Server counts", "who qualified, by site", side="below")
    S.callout((10.5, 2.0, z0 + 1.3), -20, -80, "C", "Three rule checks", "pass or hold", state="focus", side="above")
    S.callout((14.3, 2.0, z0 + 1.8), 40, -60, "D", "Report", "PDF and ZIP", side="above", phone=False)
    S.callout((18.4, 2.0, z0 + 1.6), 40, 70, "E", "Real approvals", "still needed; a gap", state="notrun", side="right")
    return S


TITLE = ("The path a trial screening list takes in NeuroTrial Ops: a list, a server, three rule checks, "
         "a report and approvals not yet done")
CAPTION = ("A to E follow one screening list. C is in colour because the rule checks are the core step. "
           "E (ethics board, safety board and FDA device permission) is a gap.")

if __name__ == "__main__":
    print(trial_path().figure(TITLE, "Teaching picture", 1, CAPTION))
