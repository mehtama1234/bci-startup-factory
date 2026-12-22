"""NeuroSeizure Guard signature drawing: how one design check flows through the prototype.
Two typed timings (how fast the device spots a seizure, and how closely a nerve pulse follows an arm movement)
meet fixed example values, go through a seizure check and a stroke-rehab check, and both must pass.
The result comes back as a pass or a list of problems, saved with a fingerprint receipt.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the "both must pass" gate.
Not built yet, so drawn as ghosts: editing the fixed values, and real device or recorded brain data."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def check_flow():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.6, 23.4, 8.2, .5, grid=1.5)
    z0 = .5

    # A: the form where a design team types a name and two timings
    S.sub("design timings form")
    S.shadow(0, .8, 3.2, 2.8, .7, .7)
    S.box(0, .8, z0, 3.2, 2.8, .25, key=0)
    top = z0 + .251
    for i in range(3):
        S.box(.4, 1.2 + i * .8, top, 2.4, .45, .12, key=1 + i * .1)

    # B: fixed example values the checks also use (seizures caught, unneeded shocks, battery, brace force, and more)
    S.sub("fixed example values")
    S.shadow(4.2, 4.0, 2.4, 1.8, .6, .6)
    for k in range(3):
        S.box(4.4, 4.2, z0 + k * .45, 2.0, 1.4, .4, key=2 + k * .1)

    # C: editing those fixed values is not built: a ghost box
    S.ghost(.6, 4.6, z0, 2.0, 1.4, 1.0, key=2.6)
    S.line((2.6, 5.3, z0 + .3), (4.4, 4.9, z0 + .3), "dash", key=2.7)

    # the numbers travel to the two checks
    S.tube([(3.2, 2.2, z0 + .2), (5.4, 2.2, z0 + .2), (7.2, 2.2, z0 + .2)], .1, key=3)
    S.line((5.4, 4.2, z0 + .3), (5.4, 2.4, z0 + .3), "dash", key=3.1)

    # D: the seizure check (detection time, seizures caught, unneeded shocks, battery life)
    S.sub("seizure check")
    S.shadow(7.2, -.2, 2.4, 1.8, .6, .6)
    S.box(7.2, -.2, z0, 2.4, 1.8, 1.1, key=4)
    # E: the stroke-rehab check (pulse-to-movement timing, brace force, movements, arm gain, release time)
    S.sub("stroke-rehab check")
    S.shadow(7.2, 2.8, 2.4, 1.8, .6, .6)
    S.box(7.2, 2.8, z0, 2.4, 1.8, 1.1, key=4.5)
    S.line((7.2, 2.2, z0 + .2), (7.2, .7, z0 + .2), "ln", key=4.6)
    S.line((7.2, 2.2, z0 + .2), (7.2, 3.7, z0 + .2), "ln", key=4.7)

    # F: the gate, the one part in focus: the design is ready only if both checks pass
    S.sub("both must pass gate")
    S.tube([(9.6, .7, z0 + .3), (11.0, 1.8, z0 + .3)], .08, key=5)
    S.tube([(9.6, 3.7, z0 + .3), (11.0, 2.6, z0 + .3)], .08, key=5.1)
    S.shadow(11.0, 1.2, 1.8, 2.0, .6, .6)
    S.box(11.0, 1.2, z0, 1.8, 2.0, .5, key=5.5)
    S.box(11.2, 1.4, z0 + .5, 1.4, 1.6, .7, cls="focus", key=5.6)
    S.halo((11.9, 2.2, z0 + .02), 1.8)

    # G: the result sheet: pass, or a list of the limits broken
    S.sub("result sheet")
    S.tube([(12.8, 2.2, z0 + .2), (14.4, 2.2, z0 + .2)], .1, key=6)
    S.shadow(14.4, .9, 2.6, 2.6, .7, .7)
    S.box(14.4, .9, z0, 2.6, 2.6, .2, key=7)
    for k in range(4):
        y = 1.3 + k * .5
        S.line((14.8, y, z0 + .21), (14.8 + (1.8 if k % 2 == 0 else 1.2), y, z0 + .21), "ln", key=7.5)

    # H: the saved record with its fingerprint receipt
    S.sub("saved record")
    S.tube([(17.0, 2.2, z0 + .2), (18.4, 2.2, z0 + .2)], .1, key=8)
    S.cyl("z", (19.4, 2.2), .9, z0, z0 + 1.6, key=9, rings=((.5, "ln-fill"),))

    # I: real device or recorded brain data is not connected: a ghost box feeding the checks
    S.ghost(4.0, -1.3, z0, 1.8, 1.2, 1.0, key=3.5)
    S.line((5.8, -.7, z0 + .3), (7.2, .2, z0 + .3), "dash", key=3.6)

    S.callout((0, 2.2, z0 + .2), -70, -15, "A", "Your design", "name and two timings", side="left", phone=False)
    S.callout((5.4, 5.6, z0 + 1.2), -20, 60, "B", "Fixed example values", "not measured data", side="below", phone=False)
    S.callout((.6, 5.3, z0 + .6), -50, 40, "C", "Edit fixed values", "not built yet", state="notrun", side="left")
    S.callout((8.4, -.2, z0 + 1.1), 0, -70, "D", "Seizure check", "four limits", side="above", phone=False)
    S.callout((8.4, 4.6, z0 + .6), 0, 60, "E", "Stroke-rehab check", "five limits", side="below", phone=False)
    S.callout((11.9, 1.4, z0 + 1.2), 30, -90, "F", "Both must pass", "one fail blocks the design", state="focus", side="right")
    S.callout((15.7, 3.5, z0 + .2), 10, 60, "G", "Result", "pass, or a list of problems", side="below", phone=False)
    S.callout((19.4, 1.3, z0 + 1.6), 40, -50, "H", "Saved record", "with a fingerprint receipt", side="right", phone=False)
    S.callout((4.9, -1.3, z0 + 1.0), -40, -85, "I", "Real device data", "not connected; a gap", state="notrun", side="above", phone=False)
    return S


TITLE = ("How one design check flows through NeuroSeizure Guard: two typed timings and fixed example values go into "
         "a seizure check and a stroke-rehab check, and both must pass before a result is saved with a receipt")
CAPTION = "A, B, D to H follow one check. F is in colour because one failed limit blocks the whole design. C and I are not built yet."

if __name__ == "__main__":
    print(check_flow().figure(TITLE, "Teaching picture", 1, CAPTION))
