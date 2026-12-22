"""Neurosurgical Sim signature drawing: how one surgery rehearsal check flows through the prototype.
Typed plan numbers go into two rule checks (robot accuracy and cadaver practice). Both must pass for one verdict, which is saved
with a check code. Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the verdict where both must pass.
Real lab reports and surgeon sign-off are never connected, so they are drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def rehearsal_flow():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 22.4, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the form where a research team types its plan numbers: a tilted screen with three entry lines
    S.sub("plan form")
    S.shadow(0, .8, 2.8, 2.4, .7, .7)
    S.box(0, .8, z0, 2.8, 2.4, .2, key=0)
    S.box(.4, 1.0, z0 + .2, .25, 2.0, 2.6, key=1)
    for k in range(3):
        zz = z0 + 2.3 - k * .7
        S.line((.399, 1.3, zz), (.399, 2.7, zz), "ln", key=2)

    S.line((2.8, 2.0, z0 + .4), (5.0, 1.0, z0 + .4), "ln", key=2.5)
    S.line((2.8, 2.0, z0 + .4), (5.0, 3.6, z0 + .4), "ln", key=2.6)

    # B: the robot accuracy check, five limits drawn as five slots, with a thin needle arm on top
    S.sub("robot accuracy check")
    S.shadow(5.0, 0, 3.0, 1.8, .7, .7)
    S.box(5.0, 0, z0, 3.0, 1.8, 1.0, key=3)
    for k in range(5):
        S.line((5.35 + k * .55, 1.8, z0 + .3), (5.35 + k * .55, 1.8, z0 + .7), "ln", key=3.5)
    S.line((6.5, .9, z0 + 1.0), (6.5, .9, z0 + 1.9), "ln", key=3.6)
    S.line((6.5, .9, z0 + 1.9), (7.4, .9, z0 + 1.6), "ln", key=3.7)

    # C: the cadaver practice check, five limits drawn as five slots
    S.sub("cadaver practice check")
    S.shadow(5.0, 2.8, 3.0, 1.8, .7, .7)
    S.box(5.0, 2.8, z0, 3.0, 1.8, 1.0, key=4)
    for k in range(5):
        S.line((5.35 + k * .55, 4.6, z0 + .3), (5.35 + k * .55, 4.6, z0 + .7), "ln", key=4.5)

    S.line((8.0, .9, z0 + .4), (10.2, 2.3, z0 + .4), "ln", key=4.8)
    S.line((8.0, 3.7, z0 + .4), (10.2, 2.3, z0 + .4), "ln", key=4.9)

    # D: the verdict (the one part in focus): both checks must pass, or the result is on hold
    S.sub("verdict")
    S.box(10.2, 1.6, z0, 1.4, 1.4, .5, key=5)
    S.box(10.35, 1.75, z0 + .5, 1.1, 1.1, .5, cls="focus", key=6)
    S.halo((10.9, 2.3, z0 + .02), 1.5)

    # E: the saved record with its check code (made from the saved numbers); it can be printed: a short stack of sheets
    S.sub("saved record")
    S.line((11.6, 2.3, z0 + .4), (13.6, 2.3, z0 + .4), "ln", key=6.5)
    for k in range(3):
        S.box(13.6, 1.4, z0 + k * .25, 2.2, 1.8, .2, key=7 + k * .1)

    # F: real cadaver lab reports and surgeon sign-off: never connected, so a ghost box joined by a dashed line
    S.ghost(17.4, 1.5, z0, 2.4, 1.6, 1.0, key=8)
    S.line((15.8, 2.3, z0 + .4), (17.4, 2.3, z0 + .4), "dash", key=7.9)

    S.callout((.4, 2.0, z0 + 2.4), -40, -20, "A", "Typed plan", "five numbers and two names", side="left")
    S.callout((6.5, .9, z0 + 1.9), 30, -60, "B", "Robot accuracy check", "five limits set in code", side="above")
    S.callout((6.5, 4.6, z0 + .2), 50, 60, "C", "Cadaver practice check", "five limits set in code", side="below")
    S.callout((10.9, 2.3, z0 + 1.0), 90, -40, "D", "One verdict", "both must pass, or on hold", state="focus", side="above")
    S.callout((14.7, 2.3, z0 + .7), 30, 60, "E", "Saved record", "printable, with a check code", side="below")
    S.callout((18.6, 2.3, z0 + 1.0), 40, -40, "F", "Real lab reports", "not connected; a gap", state="notrun", side="right")
    return S


TITLE = ("How one rehearsal check flows through Neurosurgical Sim: a typed plan, a robot accuracy check, a cadaver practice "
         "check, one verdict, a saved record, and real lab reports that are not connected")
CAPTION = ("A drawing to explain, not a screenshot. A to E are built and follow one check. D is in colour because both "
           "checks must pass. F is not built.")

if __name__ == "__main__":
    print(rehearsal_flow().figure(TITLE, "Teaching picture", 1, CAPTION))
