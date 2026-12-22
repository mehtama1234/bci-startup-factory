"""Neuroethics Shield signature drawing: the promise sheet.
A brain-implant company's patient policy lies on a drafting slab as a sheet of ruled promise rows. Five rows end in raised
tick blocks: the checks that read the answers you give. Four rows end in ghost blocks: checks the form does not ask,
which the code marks met without asking. Beside the sheet stand the removal fund (coin stacks) and one small peg per
patient with an implant: the fund must cover patients times $48,000. A verdict block and a report follow.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the removal fund.
Review by a lawyer and an ethics board is not part of the tool, so it is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

Z0 = .5   # top of the slab


def promise_sheet():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 24.0, 8.6, .5, grid=1.5)

    # A and B: the policy sheet, ruled with nine promise rows
    S.sub("policy sheet")
    S.shadow(0, 0, 7.6, 6.0, .6, .6)
    S.box(0, 0, Z0, 7.6, 6.0, .12, key=1)
    top = Z0 + .12
    for i in range(9):
        y = .45 + i * .6
        asked = i < 5
        S.line((.5, y, top + .001), (5.6 if asked else 4.6, y, top + .001), "ln", key=2 + i * .01)
        if asked:
            S.box(6.0, y - .2, top, .5, .4, .35, key=3 + i * .01)
        else:
            S.ghost(6.0, y - .2, top, .5, .4, .35, key=3 + i * .01)

    # C: the removal fund, three coin stacks (the one part in focus)
    S.sub("removal fund")
    S.line((7.6, 2.0, Z0 + .2), (9.0, 2.0, Z0 + .2), "dash", key=4)
    S.shadow(9.0, .8, 3.2, 2.4, .7, .7)
    for i in range(3):
        S.cyl("z", (9.6 + i * 1.0, 2.0), .45, Z0, Z0 + 1.0 + .3 * i, cls="focus", key=5 + i * .1)
    S.halo((10.6, 2.0, Z0 + .02), 1.9)

    # D: one small peg per patient with an implant; each needs $48,000 set aside
    S.sub("patients")
    for i in range(6):
        S.cyl("z", (9.0 + i * .6, 4.6), .18, Z0, Z0 + .6, key=6 + i * .01)

    # E: the verdict, pass or hold, and the PDF report beside it
    S.sub("verdict")
    S.line((12.4, 2.0, Z0 + .3), (13.6, 2.0, Z0 + .3), "dash", key=7)
    S.shadow(13.6, .8, 2.4, 2.4, .7, .7)
    S.box(13.6, .8, Z0, 2.4, 2.4, .6, key=8)
    S.box(13.9, 1.1, Z0 + .6, 1.8, 1.8, .5, key=9)
    S.sub("report")
    S.box(14.0, 3.8, Z0, 1.8, 2.2, .12, key=10)
    for k in range(4):
        S.line((14.3, 4.2 + k * .45, Z0 + .121), (15.4 if k % 2 == 0 else 15.0, 4.2 + k * .45, Z0 + .121), "ln", key=11)

    # F: review by a lawyer, a data protection officer and an ethics board: outside the tool, a ghost
    S.sub(None)
    S.line((16.0, 2.0, Z0 + .3), (17.6, 2.0, Z0 + .3), "dash", key=12)
    S.ghost(17.6, .9, Z0, 2.4, 2.2, 1.4, key=13)

    S.callout((.5, 2.85, top), -50, -10, "A", "Five promises you enter", "each held to our line", side="left")
    S.callout((6.25, 4.6, top + .3), -60, 60, "B", "Four checks not asked", "marked met without asking", state="notrun", side="below")
    S.callout((10.6, 2.0, Z0 + 1.6), 30, -80, "C", "Removal fund", "money set aside to take implants out", state="focus", side="above")
    S.callout((10.5, 4.6, Z0 + .6), 10, 70, "D", "Patients", "times $48,000 each", side="below")
    S.callout((14.8, 2.0, Z0 + 1.1), 150, -75, "E", "Pass or hold", "covers only what you enter", side="above", phone=False)
    S.callout((18.8, 2.0, Z0 + 1.4), 30, -30, "F", "Lawyer review", "outside the tool; a gap, not a part", state="notrun", side="right")
    return S


TITLE = ("The promise sheet in Neuroethics Shield: five promises held to our lines, four checks not asked, "
         "a removal fund set against patients, a pass or hold, and a lawyer review the tool does not do")
CAPTION = ("A to F follow one policy. C is in colour: the removal fund is the promise most policies skip. "
           "B and F are gaps. A pass covers only what you enter.")

if __name__ == "__main__":
    print(promise_sheet().figure(TITLE, "Teaching picture", 1, CAPTION))
