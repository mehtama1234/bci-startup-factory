"""NeuroOS Interop signature drawing: the path a team's timing numbers take, from a typed form to a pass-or-hold result.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the check against fixed limits.
Two safety questions (raw-signal access and offline control) are not checked, and no real device is tested, so both are drawn as ghosts (gaps, not parts)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def timing_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the form a team fills in: a bridge name and two timing numbers, drawn as a sheet with three ruled fields
    S.sub("timing form")
    S.shadow(0, .4, 3.2, 3.2, .7, .7)
    for k in range(2):
        S.box(0 + k * .12, .4 + k * .12, z0 + k * .14, 3.0, 3.0, .12, key=k * .1)
    top = z0 + .28 + .001
    for i in range(3):
        y = 1.0 + i * .7
        S.line((.5, y, top), (2.8, y, top), "ln", key=.5)

    # B: the server takes the numbers and saves a run
    S.sub("server")
    S.line((3.4, 2.0, z0 + .3), (5.2, 2.0, z0 + .3), "dash", key=1)
    S.shadow(5.2, .6, 2.8, 2.8, .8, .8)
    S.box(5.2, .6, z0, 2.8, 2.8, 1.6, key=2)
    for k in range(3):
        S.line((5.6, 3.4, z0 + .35 + k * .4), (7.6, 3.4, z0 + .35 + k * .4), "ln", key=2.5)

    # C: the check against two fixed limits (the one part in focus)
    S.sub("fixed limits check")
    S.line((8.0, 2.0, z0 + .3), (9.4, 2.0, z0 + .3), "dash", key=3)
    S.box(9.4, 1.3, z0, 1.4, 1.4, .5, key=4)
    S.box(9.55, 1.45, z0 + .5, 1.1, 1.1, .5, cls="focus", key=5)
    S.halo((10.1, 2.0, z0 + .02), 1.5)

    # D: two safety questions the tool does not check (raw-signal access, offline control): a ghost, a gap
    S.line((10.8, 2.0, z0 + .3), (12.2, 2.0, z0 + .3), "dash", key=6)
    S.ghost(12.2, .9, z0, 2.4, 2.2, 1.2, key=7)

    # E: the result: pass or hold, a run ID and a fingerprint, drawn as a standing page
    S.sub("result")
    S.line((14.6, 2.0, z0 + .3), (16.4, 2.0, z0 + .3), "dash", key=8)
    S.box(16.4, 1.0, z0, 1.8, 2.2, .12, key=9)
    S.box(16.6, 1.2, z0 + .12, .2, 1.8, 2.0, key=10)
    for k in range(4):
        zz = z0 + 1.8 - k * .4
        S.line((16.599, 1.45, zz), (16.599, 1.45 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=11)

    # F: a test on real phones, computers or headsets has not been done: a ghost box, never a solid part
    S.line((18.2, 2.0, z0 + .3), (19.4, 2.0, z0 + .3), "dash", key=12)
    S.ghost(19.4, .9, z0, 2.4, 2.2, 1.4, key=13)

    S.callout((.0, 2.0, z0 + .3), -60, 10, "A", "Your numbers", "name, jitter, delay", side="left")
    S.callout((6.6, 3.4, z0 + 1.0), -30, 70, "B", "Server", "saves each run", side="below")
    S.callout((10.1, 2.0, z0 + 1.0), -20, -80, "C", "Fixed limits", "pass or hold", state="focus", side="above")
    S.callout((13.4, 2.0, z0 + 1.2), -10, 80, "D", "Raw-signal access, offline control", "not checked; a gap", state="notrun", side="below", phone=False)
    S.callout((17.3, 2.0, z0 + 1.8), 40, -60, "E", "Result", "run ID and fingerprint", side="above")
    S.callout((20.6, 2.0, z0 + 1.4), 40, 70, "F", "Real device test", "not done; a gap", state="notrun", side="right")
    return S


TITLE = ("The path a team's timing numbers take in NeuroOS Interop: a form, a server, a check against fixed limits, "
         "two safety questions it does not check (raw-signal access and offline control), a result and a device test not yet done")
CAPTION = "A to F follow one check. C is in colour because the limits check is the core step. D and F are gaps."

if __name__ == "__main__":
    print(timing_path().figure(TITLE, "Teaching picture", 1, CAPTION))
