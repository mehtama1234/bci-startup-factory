"""NeuroBio Autonomic signature drawing: how one desk check runs, from four typed design numbers to a pass-or-hold
answer and a saved record. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the gate that gives pass only when both the nerve checks and the interference checks pass.
Inputs that are fixed in the prototype (checked, but not editable), and the unbuilt export, are drawn as ghosts."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def desk_check():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 25.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the engineer's form: four numbers typed from a nerve-stimulator design
    S.sub("design numbers")
    S.shadow(0, .8, 3.0, 2.6, .7, .7)
    S.box(0, .8, z0, 3.0, 2.6, .25, key=0)
    top = z0 + .251
    for i in range(4):
        y = 1.2 + i * .55
        S.line((.4, y, top), (2.0 + (.5 if i % 2 == 0 else 0), y, top), "ln", key=0.5)

    # B: nerve checks: a nerve with a cuff round it (share of time stimulated, cuff squeeze)
    S.sub("nerve checks")
    S.tube([(3.6, 2.1, z0 + .2), (4.6, 2.1, z0 + .9), (8.6, 2.1, z0 + .9)], .22, key=1)
    S.cyl("x", (2.1, z0 + .9), .7, 5.6, 7.0, key=2, rings=((.32, "ln-fill"),))

    # C: interference checks: a test box with a static spark and radio waves
    S.sub("interference checks")
    S.shadow(5.2, 4.6, 2.4, 1.8, .6, .6)
    S.box(5.2, 4.6, z0, 2.4, 1.8, 1.2, key=3)
    for k in range(3):
        S.line((5.6 + k * .6, 6.4, z0 + .3), (5.6 + k * .6, 6.4, z0 + .9), "ln", key=3.5)
    S.line((3.0, 3.0, z0 + .2), (5.2, 5.4, z0 + .2), "dash", key=3.6)

    # D: inputs fixed in the prototype (heart-rate drop, cough side effects, and more): still checked, but drawn faint
    # because they cannot be edited yet
    S.ghost(5.4, -1.0, z0, 2.0, 1.4, 1.0, key=4)

    # E: the gate (the one part in focus): pass only if both groups of checks pass, else hold
    S.sub("pass or hold gate")
    S.line((8.6, 2.1, z0 + .9), (10.6, 2.1, z0 + .6), "ln", key=4.5)
    S.line((7.6, 5.4, z0 + .6), (10.6, 2.8, z0 + .6), "ln", key=4.6)
    S.box(10.6, 1.4, z0, 1.6, 1.6, .5, key=5)
    S.box(10.85, 1.65, z0 + .5, 1.1, 1.1, .7, cls="focus", key=6)
    S.halo((11.4, 2.2, z0 + .02), 1.6)

    # F: the saved record, with a fingerprint code of inputs and result
    S.sub("saved record")
    S.line((12.2, 2.2, z0 + .3), (14.2, 2.2, z0 + .3), "ln", key=6.5)
    S.shadow(14.2, 1.2, 2.2, 2.0, .6, .6)
    for k in range(3):
        S.box(14.2, 1.2, z0 + k * .22, 2.2, 2.0, .18, key=7 + k * .1)
    S.line((14.6, 1.6, z0 + .661), (15.9, 1.6, z0 + .661), "ln", key=7.5)

    # G: the export for regulator meetings: not built yet, so a ghost
    S.line((16.4, 2.2, z0 + .3), (18.4, 2.2, z0 + .3), "dash", key=7.8)
    S.ghost(18.4, 1.2, z0, 2.4, 2.0, 1.2, key=8)

    S.callout((1.5, 2.1, top), -60, -20, "A", "Your design numbers", "four values you type", side="left")
    S.callout((6.3, 2.1, z0 + 1.6), -20, -90, "B", "Nerve checks", "stimulation time, cuff squeeze", side="above")
    S.callout((6.4, 6.4, z0 + .6), -50, 30, "C", "Interference checks", "static shock, radio signals", side="left")
    S.callout((6.4, -1.0, z0 + 1.0), 70, -40, "D", "Six fixed inputs", "checked too; always within limits", side="right", phone=False)
    S.callout((11.4, 2.2, z0 + 1.2), -110, 115, "E", "Pass or hold", "both groups must pass", state="focus", side="below")
    S.callout((15.3, 2.2, z0 + .7), 60, -30, "F", "Saved record", "with a fingerprint code", side="right")
    S.callout((19.6, 2.2, z0 + 1.2), 40, 50, "G", "Regulator export", "not built yet", state="notrun", side="right")
    return S


TITLE = ("How one NeuroBio Autonomic desk check runs: typed design numbers, nerve checks, interference checks, "
         "fixed inputs, a pass-or-hold gate, a saved record and an export for regulator meetings that is not built")
CAPTION = "A diagram, not a screenshot. A to G follow one check. E is in colour because the pass-or-hold gate is the answer. D is faint because those inputs cannot be edited yet. G is a gap."

if __name__ == "__main__":
    print(desk_check().figure(TITLE, "Teaching picture", 1, CAPTION))
