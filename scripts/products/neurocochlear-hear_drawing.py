"""NeuroCochlear Hear signature drawing: how one design check flows through the prototype.
Three typed numbers (device name, implant push force, stimulator current) meet fixed example values,
go through the limit check, and come back as a pass or a list of problems, saved as a record.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the limit check.
Not built yet, so drawn as ghosts: making the fixed values editable, and real bench or lab test data."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def check_flow():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 22.4, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the form where an engineer types three design numbers
    S.sub("design numbers form")
    S.shadow(0, .6, 3.4, 3.0, .7, .7)
    S.box(0, .6, z0, 3.4, 3.0, .25, key=0)
    top = z0 + .251
    for i in range(3):
        y = 1.1 + i * .9
        S.box(.4, y, top, 2.6, .5, .12, key=1 + i * .1)

    # B: fixed example values that the check also uses (sound delay, signal overlap, microphone noise, pad size)
    S.sub("fixed example values")
    S.shadow(4.4, 3.6, 2.4, 1.8, .6, .6)
    for k in range(3):
        S.box(4.6, 3.8, z0 + k * .45, 2.0, 1.4, .4, key=2 + k * .1)

    # C: making those fixed values editable is not built: a ghost box
    S.ghost(.6, 4.2, z0, 2.0, 1.4, 1.0, key=2.6)
    S.line((2.6, 4.9, z0 + .3), (4.6, 4.5, z0 + .3), "dash", key=2.7)

    # the numbers travel to the check
    S.tube([(3.4, 2.1, z0 + .2), (5.6, 2.1, z0 + .2), (8.2, 2.1, z0 + .2)], .1, key=3)
    S.line((5.6, 3.8, z0 + .3), (5.6, 2.3, z0 + .3), "dash", key=3.1)

    # D: the limit check, the one part in focus: implant push force, sound delay, overlap, noise, skin current
    S.sub("limit check")
    S.shadow(8.2, .7, 3.0, 2.8, .8, .8)
    S.box(8.2, .7, z0, 3.0, 2.8, .7, key=4)
    S.box(8.5, 1.0, z0 + .7, 2.4, 2.2, 1.0, cls="focus", key=5)
    S.halo((9.7, 2.1, z0 + .02), 2.3)

    # E: the result sheet: pass, or problems in plain words
    S.sub("result sheet")
    S.tube([(11.2, 2.1, z0 + .2), (13.6, 2.1, z0 + .2)], .1, key=6)
    S.shadow(13.6, .8, 2.6, 2.6, .7, .7)
    S.box(13.6, .8, z0, 2.6, 2.6, .2, key=7)
    for k in range(4):
        y = 1.2 + k * .5
        S.line((14.0, y, z0 + .21), (14.0 + (1.8 if k % 2 == 0 else 1.2), y, z0 + .21), "ln", key=7.5)

    # G: the saved record, with a code that changes if anyone alters it later
    S.sub("saved record")
    S.tube([(16.2, 2.1, z0 + .2), (17.6, 2.1, z0 + .2)], .1, key=8)
    S.cyl("z", (18.6, 2.1), .9, z0, z0 + 1.6, key=9, rings=((.5, "ln-fill"),))

    # F: real bench and lab test data is not connected: a ghost box beside the check
    S.ghost(12.4, -1.0, z0, 1.8, 1.2, 1.0, key=3.5)
    S.line((12.4, -.4, z0 + .3), (11.2, 1.0, z0 + .3), "dash", key=3.6)

    S.callout((0, 2.1, z0 + .2), -40, -60, "A", "Your design numbers", "name, push force, current", side="left", phone=False)
    S.callout((5.6, 5.2, z0 + 1.2), -20, 60, "B", "Fixed example values", "made up, not measured", side="below", phone=False)
    S.callout((.6, 4.9, z0 + .6), -50, 40, "C", "Edit fixed values", "not built yet", state="notrun", side="left")
    S.callout((9.7, 1.0, z0 + 1.7), 20, -90, "D", "Limit check", "seven limits we set", state="focus", side="right")
    S.callout((14.9, 3.4, z0 + .2), 10, 60, "E", "Result", "pass, or problems in plain words", side="below", phone=False)
    S.callout((13.3, -.4, z0 + 1.0), 40, -50, "F", "Real test data", "not connected; a gap", state="notrun", side="right")
    S.callout((18.6, 1.2, z0 + 1.6), 40, -50, "G", "Saved record", "with a code that shows changes", side="right", phone=False)
    return S


TITLE = ("How one design check flows through NeuroCochlear Hear: typed numbers and fixed example values go into a "
         "check against seven limits we set, which returns a pass or a list of problems, saved as a record")
CAPTION = "A, B, D, E and G follow one check. D is in colour because the limit check is the core. C and F are not built yet."

if __name__ == "__main__":
    print(check_flow().figure(TITLE, "Teaching picture", 1, CAPTION))
