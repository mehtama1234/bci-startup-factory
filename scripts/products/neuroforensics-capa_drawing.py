"""NeuroForensics CAPA signature drawing: two files, read as one case.
The lab file (a removed implant with its custody tag, one test number and one day count) and the field file (a problem seen in
patients' devices) usually sit apart. Here they run into two rule checks that meet at one gate. Either side alone can put the case
on hold; the answer is clear only when both pass. It is saved with a receipt code. Built with the house drawkit
(scripts/house_drawkit, MIT). One rust part: the gate where the two files meet. Lab images are never read, and any report to the
regulator is never sent by the tool, so both are drawn as ghosts."""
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
    # the custody tag, tied to the lead and lying on the bench: who handled the implant, and when
    S.path([(2.7, .6, z0 + .3), (3.0, .1, z0 + .05), (3.25, -.2, z0 + .01)], "ln", key=1.6)
    S.flat([(3.25, -.2, z0), (3.55, -.5, z0), (4.7, -.5, z0), (4.7, .4, z0), (3.55, .4, z0), (3.25, .1, z0)], "fd", key=1.7)
    S.line((3.8, -.25, z0 + .01), (4.5, -.25, z0 + .01), "ln", key=1.8)
    S.line((3.8, .1, z0 + .01), (4.3, .1, z0 + .01), "ln", key=1.8)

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

    # H: microscope images and lab reports are never read by the prototype: a ghost on the lab side
    S.sub("lab images")
    S.ghost(-.4, -1.1, z0, 2.8, .8, .7, key=.5)

    # E: the gate where the two files meet (the part in focus): both checks must pass, or the case is put on hold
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

    S.callout((1.0, .9, z0 + .6), -60, 80, "A", "Lab file: the removed implant", "tagged; one test number, one day count", side="left")
    S.callout((.4, 3.8, z0 + 2.2), -40, -40, "B", "Field file: the problem", "how bad, how likely, how many", side="left")
    S.callout((6.5, 0, z0 + 1.0), 30, -70, "C", "Implant check", "four limits; you type two", side="above")
    S.callout((7.5, 4.7, z0 + 1.1), 50, 60, "D", "Our guess at the recall class", "the FDA makes the real call", side="below")
    S.callout((11.1, 2.3, z0 + 1.0), 60, -60, "E", "Where the two files meet", "clear only if both pass", state="focus", side="above")
    S.callout((14.9, 3.2, z0 + .7), 30, 50, "F", "Saved record", "with a receipt code", side="below", phone=False)
    S.callout((1.0, -1.1, z0 + .7), -40, -95, "H", "Lab images and reports", "not read; a gap", state="notrun", side="above", phone=False)
    S.callout((18.8, 3.3, z0 + .2), 40, 40, "G", "Report to the regulator", "not sent by the tool; a gap", state="notrun", side="below")
    return S


TITLE = ("Two files read as one case in NeuroForensics CAPA: the lab file for a tagged removed implant and the field file for a "
         "problem in patients, an implant check, a guess at the recall class, the gate where both meet, a saved record, "
         "and two gaps: lab images it never reads and a regulator report it never sends")
CAPTION = ("The lab file (A, C) and the field file (B, D) meet at one gate, E, in colour. Either side alone can put the case on hold. "
           "G and H are gaps: the tool reads no images and files no report.")

if __name__ == "__main__":
    print(case_flow().figure(TITLE, "Teaching picture", 1, CAPTION))
