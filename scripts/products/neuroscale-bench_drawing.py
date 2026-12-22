"""NeuroScale Bench signature drawing: the path one readiness check takes, from an animal study and an implant design to a checklist.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the five design checks.
Real animal tissue reports and the permit to start a human trial are outside the tool, so they are drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def check_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the animal study, a flat card with the animal and the study length in days
    S.sub("animal study")
    S.shadow(0, .6, 3.0, 2.8, .7, .7)
    S.box(0, .6, z0, 3.0, 2.8, .25, key=0)
    top = z0 + .251
    for k in range(3):
        y = 1.1 + k * .7
        S.line((.4, y, top), (2.6 if k % 2 == 0 else 1.8, y, top), "ln", key=.5)

    # B: the implant design, a small chip on a thin sheet: channels, chip power, compression, price
    S.sub("implant design")
    S.line((3.0, 2.0, z0 + .2), (4.4, 2.0, z0 + .2), "dash", key=1)
    S.shadow(4.4, .8, 2.6, 2.4, .7, .7)
    S.box(4.4, .8, z0, 2.6, 2.4, .15, key=2)
    S.box(5.2, 1.5, z0 + .15, 1.0, 1.0, .35, key=3)
    for k in range(4):
        x = 5.3 + k * .27
        S.line((x, 1.5, z0 + .5), (x, 1.5, z0 + .2), "ln", key=3.5)

    # C: part 1, the animal-to-human match: study length, skull thickness and brain fluid gap
    S.sub("animal to human match")
    S.line((7.0, 2.0, z0 + .3), (8.4, 2.0, z0 + .3), "dash", key=4)
    S.shadow(8.4, .6, 2.8, 2.8, .8, .8)
    S.box(8.4, .6, z0, 2.8, 2.8, 1.3, key=5)
    for k in range(3):
        S.line((8.8, 3.4, z0 + .3 + k * .35), (10.8, 3.4, z0 + .3 + k * .35), "ln", key=5.5)

    # D: part 2, the five design checks (the one part in focus): heat, chip yield, data rate, trial safety, margin
    S.sub("five design checks")
    S.line((11.2, 2.0, z0 + .3), (12.4, 2.0, z0 + .3), "dash", key=6)
    for i in range(5):
        S.box(12.4 + i * .62, 1.3, z0, .5, 1.4, .5, key=7 + i * .1)
    S.box(12.55, 1.45, z0 + .5, 2.6, 1.1, .5, cls="focus", key=8)
    S.halo((13.9, 2.0, z0 + .02), 2.0)

    # E: the checklist, with a suggested fix and a saved run record
    S.sub("checklist")
    S.line((15.6, 2.0, z0 + .3), (16.6, 2.0, z0 + .3), "dash", key=9)
    S.box(16.6, 1.0, z0, 1.8, 2.2, .12, key=10)
    S.box(16.8, 1.2, z0 + .12, .2, 1.8, 2.0, key=11)
    for k in range(4):
        zz = z0 + 1.8 - k * .4
        S.line((16.799, 1.45, zz), (16.799, 1.45 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=12)

    # F: real animal tissue reports and the FDA permit stay outside the tool: a ghost box
    S.line((18.4, 2.0, z0 + .3), (19.4, 2.0, z0 + .3), "dash", key=13)
    S.ghost(19.4, .9, z0, 2.4, 2.2, 1.4, key=14)

    S.callout((.0, 2.0, z0 + .2), -60, 10, "A", "Animal study", "animal and days", side="left")
    S.callout((5.7, 2.0, z0 + .5), -30, 70, "B", "Implant design", "channels, power, price", side="below")
    S.callout((9.8, 2.0, z0 + 1.3), -20, -80, "C", "One match check", "animal to human", side="above")
    S.callout((13.9, 2.0, z0 + 1.0), -70, 80, "D", "Five design checks", "heat, yield, data, safety, margin", state="focus", side="below")
    S.callout((17.5, 2.0, z0 + 1.8), 40, -60, "E", "Checklist", "what passes, what to fix", side="above", phone=False)
    S.callout((20.6, 2.0, z0 + 1.4), 40, 70, "F", "Real lab reports", "outside the tool; a gap", state="notrun", side="right")
    return S


TITLE = ("The path one readiness check takes in NeuroScale Bench: an animal study, an implant design, one animal-to-human match check, "
         "five design checks, a checklist and real lab reports the tool does not make")
CAPTION = ("A to F follow one run: one match check (C), then five design checks (D). "
           "D is in colour as the core step. F is a gap.")

if __name__ == "__main__":
    print(check_path().figure(TITLE, "Teaching picture", 1, CAPTION))
