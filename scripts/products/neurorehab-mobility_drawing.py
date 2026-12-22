"""NeuroRehab & Mobility OS signature drawing: how one design check flows through the prototype.
A team types a design name and six numbers. Three rule checks run: stroke arm therapy, assisted walking after spinal
injury, and a brain-steered wheelchair with automatic braking. All three must pass for one "ready" verdict, which is saved
with a code you can compare later to spot an edit; it does not stop edits. Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the verdict where all three must pass.
Real patient or device data is never connected, so it is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def check_flow():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 22.4, 9.2, .5, grid=1.5)
    z0 = .5

    # A: the form where a team types a design name and six numbers: a tilted screen with entry lines
    S.sub("design form")
    S.shadow(0, 2.0, 2.8, 2.6, .7, .7)
    S.box(0, 2.0, z0, 2.8, 2.6, .2, key=0)
    S.box(.4, 2.2, z0 + .2, .25, 2.2, 2.8, key=1)
    for k in range(4):
        zz = z0 + 2.6 - k * .6
        S.line((.399, 2.5, zz), (.399, 4.1, zz), "ln", key=2)

    # wires from the form into the three checks
    for y, kk in ((.9, 2.4), (3.3, 2.5), (5.7, 2.6)):
        S.line((2.8, 3.3, z0 + .4), (5.0, y, z0 + .4), "ln", key=kk)

    # B, C, D: three rule checks, each with five limits drawn as five slots
    for name, y, kk in (("stroke arm therapy check", 0, 3), ("walking check", 2.4, 4), ("wheelchair check", 4.8, 5)):
        S.sub(name)
        S.shadow(5.0, y, 3.2, 1.8, .7, .7)
        S.box(5.0, y, z0, 3.2, 1.8, 1.0, key=kk)
        for k in range(5):
            S.line((5.4 + k * .6, y + 1.8, z0 + .3), (5.4 + k * .6, y + 1.8, z0 + .7), "ln", key=kk + .5)
        S.line((8.2, y + .9, z0 + .4), (10.4, 3.3, z0 + .4), "ln", key=kk + .8)

    # E: the verdict (the one part in focus): all three checks must pass, or the result is a hold
    S.sub("verdict")
    S.box(10.4, 2.6, z0, 1.4, 1.4, .5, key=6)
    S.box(10.55, 2.75, z0 + .5, 1.1, 1.1, .5, cls="focus", key=7)
    S.halo((11.1, 3.3, z0 + .02), 1.5)

    # F: the saved record with a code you can compare to spot an edit: a short stack of sheets
    S.sub("saved record")
    S.line((11.8, 3.3, z0 + .4), (13.8, 3.3, z0 + .4), "ln", key=7.5)
    for k in range(3):
        S.box(13.8, 2.4, z0 + k * .25, 2.2, 1.8, .2, key=8 + k * .1)

    # G: real patient or device data that could feed the form: never connected, so a ghost box joined by a dashed line
    S.ghost(-.4, -.6, z0, 2.4, 1.6, 1.0, key=-1)
    S.line((.8, 1.0, z0 + .4), (.8, 2.0, z0 + .4), "dash", key=-.5)

    S.callout((.4, 3.3, z0 + 2.6), -40, -30, "A", "Typed design", "a name and six numbers", side="left")
    S.callout((6.6, 0, z0 + 1.0), 30, -70, "B", "Stroke arm therapy", "five fixed limits", side="above")
    S.callout((8.2, 3.3, z0 + .8), 40, -60, "C", "Assisted walking", "five fixed limits", side="above", phone=False)
    S.callout((6.6, 6.6, z0 + .2), 50, 60, "D", "Brain-steered wheelchair", "with automatic braking; five limits", side="below")
    S.callout((11.1, 3.3, z0 + 1.0), 90, -40, "E", "One verdict", "all three pass, or hold", state="focus", side="above")
    S.callout((16.0, 3.3, z0 + .7), 40, -30, "F", "Saved record", "compare codes to spot an edit", side="right")
    S.callout((.8, .2, z0 + 1.0), -140, 20, "G", "Real patient data", "not connected; a gap", state="notrun", side="left")
    return S


TITLE = ("How one design check flows through NeuroRehab & Mobility OS: a typed design, three rule checks, "
         "one verdict, a saved record, and real patient data that is not connected")
CAPTION = "A to F follow one check. E is the verdict: ready only if all three checks pass. G is a gap."

if __name__ == "__main__":
    print(check_flow().figure(TITLE, "Teaching picture", 1, CAPTION))
