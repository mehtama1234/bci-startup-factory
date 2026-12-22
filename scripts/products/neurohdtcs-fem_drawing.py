"""NeuroHD-tDCS FEM signature drawing: how one montage check flows through the prototype.
A typed electrode plan goes into two rule checks (field and current, and operating-room time). Both must pass for one
verdict, which is saved with a fingerprint code. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the verdict where both checks must pass. The MRI-based head model is not built, so it is a ghost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def montage_flow():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 22.4, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the electrode plan a research team types in: a flat pad with eight small electrode studs in a ring
    S.sub("electrode plan")
    S.shadow(0, .6, 3.0, 2.8, .7, .7)
    S.box(0, .6, z0, 3.0, 2.8, .25, key=0)
    ring = [(1.5, 1.0), (2.2, 1.3), (2.5, 2.0), (2.2, 2.7), (1.5, 3.0), (.8, 2.7), (.5, 2.0), (.8, 1.3)]
    for i, (x, y) in enumerate(ring):
        S.cyl("z", (x, y), .16, z0 + .25, z0 + .55, key=1 + i * .01)
    S.cyl("z", (1.5, 2.0), .22, z0 + .25, z0 + .7, key=1.2)

    # wires from the plan into the two checks
    S.line((3.0, 2.0, z0 + .4), (5.0, 1.0, z0 + .4), "ln", key=2.5)
    S.line((3.0, 2.0, z0 + .4), (5.0, 3.6, z0 + .4), "ln", key=2.6)

    # B: the field and current rule check, five limits drawn as five slots
    S.sub("field and current check")
    S.shadow(5.0, 0, 3.2, 1.8, .7, .7)
    S.box(5.0, 0, z0, 3.2, 1.8, 1.0, key=3)
    for k in range(5):
        S.line((5.4 + k * .6, 1.8, z0 + .3), (5.4 + k * .6, 1.8, z0 + .7), "ln", key=3.5)

    # C: the operating-room time rule check, four limits drawn as four slots
    S.sub("operating room check")
    S.shadow(5.0, 2.8, 3.2, 1.8, .7, .7)
    S.box(5.0, 2.8, z0, 3.2, 1.8, 1.0, key=4)
    for k in range(4):
        S.line((5.5 + k * .7, 4.6, z0 + .3), (5.5 + k * .7, 4.6, z0 + .7), "ln", key=4.5)

    S.line((8.2, .9, z0 + .4), (10.2, 2.3, z0 + .4), "ln", key=4.8)
    S.line((8.2, 3.7, z0 + .4), (10.2, 2.3, z0 + .4), "ln", key=4.9)

    # D: the verdict (the one part in focus): both checks must pass, or the plan is blocked
    S.sub("verdict")
    S.box(10.2, 1.6, z0, 1.4, 1.4, .5, key=5)
    S.box(10.35, 1.75, z0 + .5, 1.1, 1.1, .5, cls="focus", key=6)
    S.halo((10.9, 2.3, z0 + .02), 1.5)

    # E: the saved record with its fingerprint code: a short stack of sheets
    S.sub("saved record")
    S.line((11.6, 2.3, z0 + .4), (13.6, 2.3, z0 + .4), "ln", key=6.5)
    for k in range(3):
        S.box(13.6, 1.4, z0 + k * .25, 2.2, 1.8, .2, key=7 + k * .1)

    # F: an MRI-based head model that would work out the real field: not built, so a ghost joined by a dashed line
    S.ghost(-.4, 4.2, z0, 2.4, 1.6, 1.0, key=-1)
    S.line((.8, 4.2, z0 + .4), (.8, 3.4, z0 + .4), "dash", key=-.5)

    S.callout((.5, 2.0, z0 + .6), -40, -40, "A", "Electrode plan", "a name and two numbers", side="left")
    S.callout((6.6, 0, z0 + 1.0), 30, -70, "B", "Field and current check", "five fixed limits", side="above")
    S.callout((6.6, 4.6, z0 + .2), 50, 60, "C", "Operating-room check", "four fixed limits", side="below")
    S.callout((10.9, 2.3, z0 + 1.0), 90, -40, "D", "One verdict", "both must pass, or blocked", state="focus", side="above")
    S.callout((15.8, 2.3, z0 + .7), 40, -30, "E", "Saved record", "with a fingerprint code", side="right")
    S.callout((.2, 5.8, z0 + .5), -20, 50, "F", "MRI head model", "not built yet; a gap", state="notrun", side="below")
    return S


TITLE = ("How one electrode plan flows through NeuroHD-tDCS FEM: a typed plan, a field and current check, an operating-room "
         "check, one verdict, a saved record, and an MRI head model that is not built")
CAPTION = ("Diagram, not a screenshot. A to E follow one check. D is the result: the plan passes only if both checks pass. "
           "F, the MRI head model, is not built.")

if __name__ == "__main__":
    print(montage_flow().figure(TITLE, "Teaching picture", 1, CAPTION))
