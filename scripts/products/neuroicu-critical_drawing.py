"""NeuroICU Care Desk signature drawing: the path four typed numbers take, from a form to one ready-or-not verdict.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the single verdict that joins the three checks.
Tests with real nurses, carers and patients have not been done, so they are drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def care_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the form, a sheet with four ruled rows (setup time, seizure catch rate, workload score, carer fitting time)
    S.sub("four numbers")
    S.shadow(0, .4, 3.2, 3.2, .7, .7)
    for k in range(2):
        S.box(0 + k * .12, .4 + k * .12, z0 + k * .14, 3.0, 3.0, .12, key=k * .1)
    top = z0 + .28 + .001
    for i in range(4):
        y = 1.0 + i * .55
        S.line((.6, y, top), (2.8, y, top), "ln", key=.5)

    # B: three checks side by side: ICU brain-wave setup, staff workload, home carer fitting
    S.sub("three checks")
    S.line((3.4, 2.0, z0 + .3), (5.0, 2.0, z0 + .3), "dash", key=1)
    S.shadow(5.0, .2, 3.4, 3.6, .8, .8)
    for j in range(3):
        S.box(5.0, .2 + j * 1.25, z0, 3.2, 1.05, 1.4 - .3 * j, key=2 + j * .1)

    # C: one verdict, ready or not ready (the one part in focus)
    S.sub("one verdict")
    S.line((8.4, 2.0, z0 + .3), (10.0, 2.0, z0 + .3), "dash", key=3)
    S.box(10.0, 1.3, z0, 1.4, 1.4, .5, key=4)
    S.box(10.15, 1.45, z0 + .5, 1.1, 1.1, .5, cls="focus", key=5)
    S.halo((10.7, 2.0, z0 + .02), 1.5)

    # D: the saved record with a receipt code (a fingerprint of the result)
    S.sub("saved record")
    S.line((11.4, 2.0, z0 + .3), (13.2, 2.0, z0 + .3), "dash", key=6)
    S.box(13.2, 1.0, z0, 1.8, 2.2, .12, key=7)
    S.box(13.4, 1.2, z0 + .12, .2, 1.8, 2.0, key=8)
    for k in range(4):
        zz = z0 + 1.8 - k * .4
        S.line((13.399, 1.45, zz), (13.399, 1.45 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=9)

    # E: tests with real nurses, carers and patients have not been done: a ghost box, never a solid part
    S.line((15.4, 2.0, z0 + .3), (17.0, 2.0, z0 + .3), "dash", key=10)
    S.ghost(17.0, .9, z0, 2.6, 2.2, 1.4, key=11)

    S.callout((.0, 2.0, z0 + .3), -60, 10, "A", "Four numbers", "typed in by the team", side="left")
    S.callout((6.6, 3.8, z0 + .8), -30, 70, "B", "Three checks", "ICU, workload, home", side="below")
    S.callout((10.7, 2.0, z0 + 1.0), -20, -80, "C", "One verdict", "ready or not ready", state="focus", side="above")
    S.callout((14.1, 2.0, z0 + 1.8), 40, -60, "D", "Saved record", "with a receipt code", side="above", phone=False)
    S.callout((18.3, 2.0, z0 + 1.4), 40, 70, "E", "Tests with staff", "not done; a gap", state="notrun", side="right")
    return S


TITLE = ("The path four typed numbers take in NeuroICU Care Desk: a form, three checks, one verdict, "
         "a saved record, and tests with staff not yet done")
CAPTION = "A to E follow one check. C is the single ready-or-not answer. E is a gap."

if __name__ == "__main__":
    print(care_path().figure(TITLE, "Teaching picture", 1, CAPTION))
