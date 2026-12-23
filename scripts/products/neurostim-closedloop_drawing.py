"""NeuroStim Closed-Loop signature drawing: one design, three therapy checks, one gate.
Each check callout names the lines the typed numbers are held against (see house/products/neurostim-closedloop/IDENTITY.md).
A design team picks one therapy and types a name and that therapy's one or two numbers.
Fixed example values fill the rest, so the two checks not picked never see the team's numbers.
Three checks run: mood therapy (DBS), long-term pain therapy, and a child epilepsy implant (RNS).
All three must pass. The result comes back as a pass or a list of problems, saved with a fingerprint receipt.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the "all three must pass" gate.
Not built yet, so drawn as ghosts: editing the fixed values, and real device or recorded brain data."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def check_flow():
    S = Scene(12, gp=False)
    S.slab(-1.2, -2.8, 23.4, 10.4, .5, grid=1.5)
    z0 = .5

    # A: the form where a design team picks one therapy and types its numbers
    S.sub("design numbers form")
    S.shadow(0, .8, 3.2, 2.8, .7, .7)
    S.box(0, .8, z0, 3.2, 2.8, .25, key=0)
    top = z0 + .251
    for i in range(3):
        S.box(.4, 1.2 + i * .8, top, 2.4, .45, .12, key=1 + i * .1)

    # B: fixed example values the checks also use (false alarms, missed pain, lead slack and more)
    S.sub("fixed example values")
    S.shadow(4.2, 4.6, 2.4, 1.8, .6, .6)
    for k in range(3):
        S.box(4.4, 4.8, z0 + k * .45, 2.0, 1.4, .4, key=2 + k * .1)

    # C: editing those fixed values is not built: a ghost box
    S.ghost(.6, 5.2, z0, 2.0, 1.4, 1.0, key=2.6)
    S.line((2.6, 5.9, z0 + .3), (4.4, 5.5, z0 + .3), "dash", key=2.7)

    # the numbers travel to the three checks
    S.tube([(3.2, 2.2, z0 + .2), (5.4, 2.2, z0 + .2), (7.2, 2.2, z0 + .2)], .1, key=3)
    S.line((5.4, 4.8, z0 + .3), (5.4, 2.4, z0 + .3), "dash", key=3.1)

    # D, E, F: the three checks, one per therapy
    S.sub("mood therapy check")
    S.shadow(7.2, -1.6, 2.4, 1.6, .6, .6)
    S.box(7.2, -1.6, z0, 2.4, 1.6, 1.0, key=4)
    S.sub("pain therapy check")
    S.shadow(7.2, 1.4, 2.4, 1.6, .6, .6)
    S.box(7.2, 1.4, z0, 2.4, 1.6, 1.0, key=4.3)
    S.sub("child epilepsy implant check")
    S.shadow(7.2, 4.4, 2.4, 1.6, .6, .6)
    S.box(7.2, 4.4, z0, 2.4, 1.6, 1.0, key=4.6)
    S.line((7.2, 2.2, z0 + .2), (7.2, -.8, z0 + .2), "ln", key=4.7)
    S.line((7.2, 2.2, z0 + .2), (7.2, 5.2, z0 + .2), "ln", key=4.8)

    # G: the gate, the one part in focus: the design passes only if all three checks pass
    S.sub("all three must pass gate")
    S.tube([(9.6, -.8, z0 + .3), (11.0, 1.6, z0 + .3)], .08, key=5)
    S.tube([(9.6, 2.2, z0 + .3), (11.0, 2.2, z0 + .3)], .08, key=5.05)
    S.tube([(9.6, 5.2, z0 + .3), (11.0, 2.8, z0 + .3)], .08, key=5.1)
    S.shadow(11.0, 1.2, 1.8, 2.0, .6, .6)
    S.box(11.0, 1.2, z0, 1.8, 2.0, .5, key=5.5)
    S.box(11.2, 1.4, z0 + .5, 1.4, 1.6, .7, cls="focus", key=5.6)
    S.halo((11.9, 2.2, z0 + .02), 1.8)

    # H: the result sheet: pass, or problems in plain words with a next step
    S.sub("result sheet")
    S.tube([(12.8, 2.2, z0 + .2), (14.4, 2.2, z0 + .2)], .1, key=6)
    S.shadow(14.4, .9, 2.6, 2.6, .7, .7)
    S.box(14.4, .9, z0, 2.6, 2.6, .2, key=7)
    for k in range(4):
        y = 1.3 + k * .5
        S.line((14.8, y, z0 + .21), (14.8 + (1.8 if k % 2 == 0 else 1.2), y, z0 + .21), "ln", key=7.5)

    # I: the saved record with its fingerprint receipt
    S.sub("saved record")
    S.tube([(17.0, 2.2, z0 + .2), (18.4, 2.2, z0 + .2)], .1, key=8)
    S.cyl("z", (19.4, 2.2), .9, z0, z0 + 1.6, key=9, rings=((.5, "ln-fill"),))

    # J: real device or recorded brain data is not connected: a ghost box feeding the checks
    S.ghost(4.0, -2.5, z0, 1.8, 1.2, 1.0, key=3.5)
    S.line((5.8, -1.9, z0 + .3), (7.2, -1.2, z0 + .3), "dash", key=3.6)

    S.callout((0, 2.2, z0 + .2), -70, -15, "A", "Your design", "one therapy's numbers", side="left", phone=False)
    S.callout((5.4, 6.2, z0 + 1.2), -90, 70, "B", "Fixed example values", "not measured data; they run the other two checks", side="below", phone=False)
    S.callout((.6, 5.9, z0 + .6), -50, 40, "C", "Edit fixed values", "not built yet", state="notrun", side="left")
    S.callout((8.4, -1.6, z0 + 1.0), 0, -70, "D", "Mood check", "0.80 floor, 15 mC cap", side="above", phone=False)
    S.callout((9.6, 2.2, z0 + 1.0), 150, 50, "E", "Pain check", "0.82 floor, 30% pain drop", side="right", phone=False)
    S.callout((8.4, 6.0, z0 + .6), -70, 110, "F", "Child implant check", "4.0 mm skull floor", side="below", phone=False)
    S.callout((11.9, 1.4, z0 + 1.2), 30, -90, "G", "The gate", "all three must pass", state="focus", side="right")
    S.callout((15.7, 3.5, z0 + .2), 10, 60, "H", "Result", "pass, or problems against our draft limits, in plain words", side="below", phone=False)
    S.callout((19.4, 1.3, z0 + 1.6), 40, -50, "I", "Saved record", "with a fingerprint receipt", side="right", phone=False)
    S.callout((4.9, -2.5, z0 + 1.0), -40, -85, "J", "Real device data", "not connected; a gap", state="notrun", side="above")
    return S


TITLE = ("How one design check flows through NeuroStim Closed-Loop: the typed numbers for one therapy and fixed example "
         "values go into a mood therapy check, a pain therapy check and a child epilepsy implant check, and all three must pass")
CAPTION = ("A, B, D to I follow one check. Only the therapy you pick sees your numbers; the other two run on B. "
           "G is in colour: one crossed line blocks the design. C and J are not built yet. Every line is our own draft.")

if __name__ == "__main__":
    print(check_flow().figure(TITLE, "Teaching picture", 1, CAPTION))
