"""NeuroForensics CAPA signature drawing: how one case check flows through the prototype.
A removed implant's test number and date count and a problem seen in patients' devices go into two rule checks. Both must pass for one
answer, clear or hold, which is saved with a receipt code. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the single answer. Sending any report to the regulator is not done by the tool, so it is drawn as a ghost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def case_flow():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 24.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the removed implant, drawn as a small disc housing with a short lead, sitting on a lab tray
    S.sub("removed implant")
    S.shadow(0, 0, 3.0, 1.8, .7, .7)
    S.box(0, 0, z0, 3.0, 1.8, .2, key=0)
    S.cyl("z", (1.0, .9), .6, z0 + .2, z0 + .6, key=1, rings=((.35, "ln-fill"),))
    S.tube([(1.6, .9, z0 + .4), (2.2, .9, z0 + .4), (2.7, .6, z0 + .3)], .06, key=1.5)

    # B: the field problem, a short form on a tilted screen with three entry lines
    S.sub("field problem form")
    S.shadow(0, 2.8, 2.8, 2.0, .7, .7)
    S.box(0, 2.8, z0, 2.8, 2.0, .2, key=2)
    S.box(.4, 3.0, z0 + .2, .25, 1.6, 2.2, key=2.2)
    for k in range(3):
        zz = z0 + 1.9 - k * .6
        S.line((.399, 3.2, zz), (.399, 4.3, zz), "ln", key=2.4)

    S.line((3.0, .9, z0 + .4), (5.0, .9, z0 + .4), "ln", key=2.6)
    S.line((2.8, 3.8, z0 + .4), (5.0, 3.8, z0 + .4), "ln", key=2.7)

    # C: the implant check, four limits drawn as four slots (two typed in, two preset)
    S.sub("implant check")
    S.shadow(5.0, 0, 3.0, 1.8, .7, .7)
    S.box(5.0, 0, z0, 3.0, 1.8, 1.0, key=3)
    for k in range(4):
        S.line((5.4 + k * .6, 1.8, z0 + .3), (5.4 + k * .6, 1.8, z0 + .7), "ln", key=3.5)

    # D: our guess at the recall class (the FDA assigns the real class), three classes drawn as three steps
    S.sub("recall class guess")
    S.shadow(5.0, 2.9, 3.0, 1.8, .7, .7)
    for k in range(3):
        S.box(5.0 + k * 1.0, 2.9, z0, 1.0, 1.8, .4 + k * .35, key=4 + k * .1)

    S.line((8.0, .9, z0 + .4), (10.4, 2.3, z0 + .4), "ln", key=4.8)
    S.line((8.0, 3.8, z0 + .4), (10.4, 2.3, z0 + .4), "ln", key=4.9)

    # E: the one answer (the part in focus): both checks must pass, or the case is put on hold
    S.sub("one answer")
    S.box(10.4, 1.6, z0, 1.4, 1.4, .5, key=5)
    S.box(10.55, 1.75, z0 + .5, 1.1, 1.1, .5, cls="focus", key=6)
    S.halo((11.1, 2.3, z0 + .02), 1.5)

    # F: the saved record with its receipt code, a short stack of sheets
    S.sub("saved record")
    S.line((11.8, 2.3, z0 + .4), (13.8, 2.3, z0 + .4), "ln", key=6.5)
    for k in range(3):
        S.box(13.8, 1.4, z0 + k * .25, 2.2, 1.8, .2, key=7 + k * .1)

    # G: a report to the regulator is never sent by the tool: a ghost box joined by a dashed line
    S.line((16.0, 2.3, z0 + .4), (17.6, 2.3, z0 + .4), "dash", key=7.6)
    S.ghost(17.6, 1.3, z0, 2.4, 2.0, 1.2, key=8)

    S.callout((1.0, .9, z0 + .6), -50, 40, "A", "Removed implant", "one test number and one date count", side="left")
    S.callout((.4, 3.8, z0 + 2.2), -40, -40, "B", "Field problem", "how bad, how likely, how many", side="left")
    S.callout((6.5, 0, z0 + 1.0), 30, -70, "C", "Implant check", "four limits; you type two", side="above")
    S.callout((7.5, 4.7, z0 + 1.1), 50, 60, "D", "Our guess at the recall class", "the FDA makes the real call", side="below")
    S.callout((11.1, 2.3, z0 + 1.0), 60, -60, "E", "One answer", "clear, or hold", state="focus", side="above")
    S.callout((14.9, 3.2, z0 + .7), 30, 50, "F", "Saved record", "with a receipt code", side="below", phone=False)
    S.callout((18.8, 3.3, z0 + .2), 40, 40, "G", "Report to the regulator", "not sent by the tool; a gap", state="notrun", side="below")
    return S


TITLE = ("How one case flows through NeuroForensics CAPA: a removed implant and a field problem, an implant check, "
         "a guess at the recall class, one answer, a saved record, and a regulator report the tool does not send")
CAPTION = "A to F follow one case. E is in colour because it is the one answer; it says clear only if both checks pass. G is a gap: your team files any report."

if __name__ == "__main__":
    print(case_flow().figure(TITLE, "Teaching picture", 1, CAPTION))
