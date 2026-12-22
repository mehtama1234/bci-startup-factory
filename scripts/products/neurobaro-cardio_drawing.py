"""NeuroBaro Cardio signature drawing: how one settings check flows through the prototype.
Typed numbers go into two rule checks (blood pressure and vagus nerve). Both must pass for one verdict, which is saved with a
code that would stop matching if the result were edited. Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the verdict where both checks must pass.
Real device or patient data is never connected, so it is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def check_flow():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 22.4, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the form where an engineer types planned settings: a tilted screen with three entry lines
    S.sub("settings form")
    S.shadow(0, .8, 2.8, 2.4, .7, .7)
    S.box(0, .8, z0, 2.8, 2.4, .2, key=0)
    S.box(.4, 1.0, z0 + .2, .25, 2.0, 2.6, key=1)
    for k in range(3):
        zz = z0 + 2.3 - k * .7
        S.line((.399, 1.3, zz), (.399, 2.7, zz), "ln", key=2)

    # wires from the form into the two checks
    S.line((2.8, 2.0, z0 + .4), (5.0, 1.0, z0 + .4), "ln", key=2.5)
    S.line((2.8, 2.0, z0 + .4), (5.0, 3.6, z0 + .4), "ln", key=2.6)

    # B: the blood-pressure (baroreflex) rule check, four limits drawn as four slots
    S.sub("blood pressure check")
    S.shadow(5.0, 0, 3.0, 1.8, .7, .7)
    S.box(5.0, 0, z0, 3.0, 1.8, 1.0, key=3)
    for k in range(4):
        S.line((5.4 + k * .6, 1.8, z0 + .3), (5.4 + k * .6, 1.8, z0 + .7), "ln", key=3.5)

    # C: the vagus-nerve rule check, four limits drawn as four slots
    S.sub("vagus nerve check")
    S.shadow(5.0, 2.8, 3.0, 1.8, .7, .7)
    S.box(5.0, 2.8, z0, 3.0, 1.8, 1.0, key=4)
    for k in range(4):
        S.line((5.4 + k * .6, 4.6, z0 + .3), (5.4 + k * .6, 4.6, z0 + .7), "ln", key=4.5)

    S.line((8.0, .9, z0 + .4), (10.2, 2.3, z0 + .4), "ln", key=4.8)
    S.line((8.0, 3.7, z0 + .4), (10.2, 2.3, z0 + .4), "ln", key=4.9)

    # D: the verdict (the one part in focus): both checks must pass, or the result is a hold
    S.sub("verdict")
    S.box(10.2, 1.6, z0, 1.4, 1.4, .5, key=5)
    S.box(10.35, 1.75, z0 + .5, 1.1, 1.1, .5, cls="focus", key=6)
    S.halo((10.9, 2.3, z0 + .02), 1.5)

    # E: the saved record with its fingerprint code: a short stack of sheets
    S.sub("saved record")
    S.line((11.6, 2.3, z0 + .4), (13.6, 2.3, z0 + .4), "ln", key=6.5)
    for k in range(3):
        S.box(13.6, 1.4, z0 + k * .25, 2.2, 1.8, .2, key=7 + k * .1)

    # F: real device or patient data that could feed the form: never connected, so a ghost box joined by a dashed line
    S.ghost(-.4, 4.2, z0, 2.4, 1.6, 1.0, key=-1)
    S.line((.8, 4.2, z0 + .4), (.8, 3.2, z0 + .4), "dash", key=-.5)

    S.callout((.4, 2.0, z0 + 2.4), -40, -20, "A", "Typed settings", "a name and two numbers", side="left")
    S.callout((6.5, 0, z0 + 1.0), 30, -70, "B", "Blood pressure check", "four fixed limits", side="above")
    S.callout((6.5, 4.6, z0 + .2), 50, 60, "C", "Vagus nerve check", "four fixed limits", side="below")
    S.callout((10.9, 2.3, z0 + 1.0), 90, -40, "D", "One verdict", "both must pass, or hold", state="focus", side="above")
    S.callout((15.8, 2.3, z0 + .7), 40, -30, "E", "Saved record", "a code that would stop matching if edited; not checked yet", side="right")
    S.callout((.2, 5.8, z0 + .5), -20, 50, "F", "Real device data", "not connected; a gap", state="notrun", side="below")
    return S


TITLE = ("How one settings check flows through NeuroBaro Cardio: typed settings, a blood pressure check, a vagus nerve check, "
         "one verdict, a saved record, and real device data that is not connected")
CAPTION = "A simplified drawing, not a screenshot. A to E follow one check. D is in colour because it is the single verdict, which needs both checks to pass. F is a gap."

if __name__ == "__main__":
    print(check_flow().figure(TITLE, "Teaching picture", 1, CAPTION))
