"""NeuroVision Sensory signature drawing: three senses, one verdict.
Typed settings go to three rule checks, each drawn with its own sense on top: a grid of light dots for sight,
a ridged fingertip pad for touch, a small coil for hearing. All three must pass for one combined verdict,
which comes back as a result and is saved with a check code.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the combined "all three must pass" verdict.
Not built yet, so drawn as a ghost: real bench, animal or patient test data."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def check_flow():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.6, 23.0, 8.6, .5, grid=1.5)
    z0 = .5

    # A: the form where a team types the device name and six settings
    S.sub("settings form")
    S.shadow(0, .4, 3.4, 3.4, .7, .7)
    S.box(0, .4, z0, 3.4, 3.4, .25, key=0)
    top = z0 + .251
    for i in range(4):
        y = .8 + i * .7
        S.box(.4, y, top, 2.6, .4, .12, key=1 + i * .1)

    # the settings travel to a split point, then to the three checks
    S.tube([(3.4, 2.1, z0 + .2), (5.0, 2.1, z0 + .2)], .1, key=2)
    for y in (-.4, 2.1, 4.6):
        S.tube([(5.0, 2.1, z0 + .2), (5.0, y, z0 + .2), (6.2, y, z0 + .2)], .08, key=2.2 + y * .01)

    # B, C, D: the three rule checks, one per sense: sight (V1), touch (S1), hearing
    S.sub("three rule checks")
    for k, y in enumerate((-.4, 2.1, 4.6)):
        S.shadow(6.2, y - .8, 2.6, 1.6, .6, .6)
        S.box(6.2, y - .8, z0, 2.6, 1.6, .9, key=3 + k * .1)
        S.tube([(8.8, y, z0 + .2), (10.0, y, z0 + .2), (10.0, 2.1, z0 + .2), (11.0, 2.1, z0 + .2)], .08, key=3.5 + k * .1)
    tz = z0 + .91
    # sight: a grid of dots of light (phosphenes) on the first check
    for i in range(4):
        for j in range(2):
            S.disc("z", (6.7 + i * .55, -.75 + j * .7), .13, tz, "fd", key=3.06)
    # touch: the ridges of a fingertip pad on the second check
    for j in range(4):
        S.line((6.6, 1.55 + j * .37, tz), (8.4, 1.55 + j * .37, tz), "ln", key=3.16)
    # hearing: a small coil standing on the third check
    S.cyl("z", (7.5, 4.6), .45, tz, tz + .5, key=3.26, rings=((.3, "ln-fill"), (.15, "ln")))

    # E: the combined verdict, the one part in focus: within our example limits only if all three checks pass
    S.sub("combined verdict")
    S.shadow(11.0, .9, 2.4, 2.4, .7, .7)
    S.box(11.0, .9, z0, 2.4, 2.4, .6, key=5)
    S.box(11.3, 1.2, z0 + .6, 1.8, 1.8, .9, cls="focus", key=6)
    S.halo((12.2, 2.1, z0 + .02), 2.0)

    # F: the result sheet: within limits, or each problem in plain words
    S.sub("result sheet")
    S.tube([(13.4, 2.1, z0 + .2), (14.8, 2.1, z0 + .2)], .1, key=7)
    S.shadow(14.8, .8, 2.6, 2.6, .7, .7)
    S.box(14.8, .8, z0, 2.6, 2.6, .2, key=8)
    for k in range(4):
        y = 1.2 + k * .5
        S.line((15.2, y, z0 + .21), (15.2 + (1.8 if k % 2 == 0 else 1.2), y, z0 + .21), "ln", key=8.5)

    # G: the saved record with its check code
    S.sub("saved record")
    S.tube([(17.4, 2.1, z0 + .2), (18.8, 2.1, z0 + .2)], .1, key=9)
    S.cyl("z", (19.8, 2.1), .9, z0, z0 + 1.6, key=10, rings=((.5, "ln-fill"),))

    # H: real bench, animal or patient data is not connected: a ghost box beside the checks
    S.ghost(11.2, 4.6, z0, 2.0, 1.4, 1.0, key=4.5)
    S.line((11.2, 5.3, z0 + .3), (8.8, 4.8, z0 + .3), "dash", key=4.6)

    S.callout((0, 2.1, z0 + .2), -40, -60, "A", "Your settings", "name and five numbers", side="left", phone=False)
    S.callout((7.5, -1.2, z0 + .9), -20, -70, "B", "Sight check", "a grid of light dots", side="above", phone=False)
    S.callout((7.5, 2.1, z0 + .9), -60, 20, "C", "Touch check", "fingertip pad: charge, delay", side="left", phone=False)
    S.callout((7.5, 5.4, z0 + .5), -20, 60, "D", "Hearing check", "coil: delay, speech in noise", side="below", phone=False)
    S.callout((12.2, 1.2, z0 + 1.5), 20, -90, "E", "One verdict", "within limits only if all three pass (one hearing rule cannot fail yet)", state="focus", side="right")
    S.callout((16.1, 3.4, z0 + .2), 10, 60, "F", "Result", "problems in plain words", side="below", phone=False)
    S.callout((19.8, 1.2, z0 + 1.6), 40, -50, "G", "Saved record", "with a check code", side="right", phone=False)
    S.callout((12.2, 6.0, z0 + .6), 40, 50, "H", "Gap", "no real test data connected yet", state="notrun", side="right")
    return S


TITLE = ("Three senses, one verdict: typed settings go to a sight check (light dots), a touch check (fingertip pad) "
         "and a hearing check (coil), which must all pass for one verdict, a result and a saved record")
CAPTION = "A to G follow one run. E is the idea: one verdict, only if sight, touch and hearing all pass. H is a gap."

if __name__ == "__main__":
    print(check_flow().figure(TITLE, "Teaching picture", 1, CAPTION))
