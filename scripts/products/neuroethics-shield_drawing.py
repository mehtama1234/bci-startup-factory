"""Neuroethics Shield signature drawing: the path a company's patient policy takes, from a form or file to a downloadable report.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the fixed checklist of privacy and safety rules.
Review by a lawyer and an ethics board is not part of the tool, so it is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def policy_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the policy, a short stack of sheets with ruled rows (one promise per row)
    S.sub("policy")
    S.shadow(0, .4, 3.2, 3.2, .7, .7)
    for k in range(3):
        S.box(0 + k * .12, .4 + k * .12, z0 + k * .14, 3.0, 3.0, .12, key=k * .1)
    top = z0 + .42 + .001
    for i in range(5):
        y = .9 + i * .48
        S.line((.6, y, top), (2.9, y, top), "ln", key=.5)

    # B: the fixed checklist (the one part in focus): sale ban, consent, stop time, deletion time
    S.sub("checklist")
    S.line((3.4, 2.0, z0 + .3), (5.6, 2.0, z0 + .3), "dash", key=1)
    S.box(5.6, 1.3, z0, 1.4, 1.4, .5, key=2)
    S.box(5.75, 1.45, z0 + .5, 1.1, 1.1, .5, cls="focus", key=3)
    S.halo((6.3, 2.0, z0 + .02), 1.5)

    # C: the removal money sum: patients times a fixed surgery cost, drawn as coin stacks
    S.sub("removal money")
    S.line((7.0, 2.0, z0 + .3), (9.0, 2.0, z0 + .3), "dash", key=4)
    S.shadow(9.0, .6, 3.0, 2.8, .7, .7)
    for i in range(3):
        S.cyl("z", (9.6 + i * .9, 2.0), .4, z0, z0 + .5 + .35 * i, key=5 + i * .1)

    # D: the verdict, pass or hold, as a two-step block
    S.sub("verdict")
    S.line((12.2, 2.0, z0 + .3), (13.2, 2.0, z0 + .3), "dash", key=6)
    S.shadow(13.2, .8, 2.4, 2.4, .7, .7)
    S.box(13.2, .8, z0, 2.4, 2.4, .6, key=7)
    S.box(13.5, 1.1, z0 + .6, 1.8, 1.8, .5, key=8)

    # E: the report, a PDF page and a ZIP pack with a fingerprint file
    S.sub("report")
    S.line((15.6, 2.0, z0 + .3), (16.6, 2.0, z0 + .3), "dash", key=9)
    S.box(16.6, 1.0, z0, 1.8, 2.2, .12, key=10)
    S.box(16.8, 1.2, z0 + .12, .2, 1.8, 2.0, key=11)
    for k in range(4):
        zz = z0 + 1.8 - k * .4
        S.line((16.799, 1.45, zz), (16.799, 1.45 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=12)

    # F: review by a lawyer, a data protection officer and an ethics board: outside the tool, a ghost
    S.line((18.4, 2.0, z0 + .3), (19.4, 2.0, z0 + .3), "dash", key=13)
    S.ghost(19.4, .9, z0, 2.4, 2.2, 1.4, key=14)

    S.callout((.0, 2.0, z0 + .3), -60, 10, "A", "Policy", "form or file", side="left")
    S.callout((6.3, 2.0, z0 + 1.0), -20, -80, "B", "Fixed checklist", "privacy and safety rules", state="focus", side="above")
    S.callout((10.5, 2.0, z0 + .9), -30, 80, "C", "Removal money", "patients times a set cost", side="below")
    S.callout((14.4, 2.0, z0 + 1.1), 20, -80, "D", "Verdict", "pass or hold; a pass covers only what you enter", side="above", phone=False)
    S.callout((17.5, 2.0, z0 + 1.0), 40, 70, "E", "Report", "PDF report and ZIP file", side="below")
    S.callout((20.6, 2.0, z0 + 1.4), 30, -30, "F", "Lawyer review", "outside the tool; a gap, not a part", state="notrun", side="right")
    return S


TITLE = ("The path a patient policy takes in Neuroethics Shield: a form or file, a fixed checklist, "
         "a removal money sum, a verdict, a report and a lawyer review the tool does not do")
CAPTION = ("A to F follow one policy. B is in colour because the checklist is the core step. F is a gap. "
           "A pass at D covers only what you enter; four other checks are marked met without asking.")

if __name__ == "__main__":
    print(policy_path().figure(TITLE, "Teaching picture", 1, CAPTION))
