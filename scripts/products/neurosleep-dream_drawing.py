"""NeuroSleep signature drawing: how one test-number check flows through the prototype.
Typed numbers go into two rule checks (sleep apnea stimulator and dream-sleep detector). Both must pass for one verdict,
which is saved with a code that changes if the saved result is edited. Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the verdict.
Real sleep study recordings are never connected, so they are drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def check_flow():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 22.4, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the form where an engineer types test numbers: a tilted screen with four entry lines
    S.sub("test number form")
    S.shadow(0, .8, 2.8, 2.4, .7, .7)
    S.box(0, .8, z0, 2.8, 2.4, .2, key=0)
    S.box(.4, 1.0, z0 + .2, .25, 2.0, 2.6, key=1)
    for k in range(4):
        zz = z0 + 2.4 - k * .55
        S.line((.399, 1.3, zz), (.399, 2.7, zz), "ln", key=2)

    # wires from the form into the two checks
    S.line((2.8, 2.0, z0 + .4), (5.0, 1.0, z0 + .4), "ln", key=2.5)
    S.line((2.8, 2.0, z0 + .4), (5.0, 3.6, z0 + .4), "ln", key=2.6)

    # B: the sleep apnea stimulator rule check, four limits drawn as four slots
    S.sub("apnea stimulator check")
    S.shadow(5.0, 0, 3.0, 1.8, .7, .7)
    S.box(5.0, 0, z0, 3.0, 1.8, 1.0, key=3)
    for k in range(4):
        S.line((5.4 + k * .6, 1.8, z0 + .3), (5.4 + k * .6, 1.8, z0 + .7), "ln", key=3.5)

    # C: the dream-sleep (REM) detector rule check, four limits drawn as four slots
    S.sub("dream sleep check")
    S.shadow(5.0, 2.8, 3.0, 1.8, .7, .7)
    S.box(5.0, 2.8, z0, 3.0, 1.8, 1.0, key=4)
    for k in range(4):
        S.line((5.4 + k * .6, 4.6, z0 + .3), (5.4 + k * .6, 4.6, z0 + .7), "ln", key=4.5)

    S.line((8.0, .9, z0 + .4), (10.2, 2.3, z0 + .4), "ln", key=4.8)
    S.line((8.0, 3.7, z0 + .4), (10.2, 2.3, z0 + .4), "ln", key=4.9)

    # D: the verdict (the one part in focus): both checks must pass, or the result is not ready
    S.sub("verdict")
    S.box(10.2, 1.6, z0, 1.4, 1.4, .5, key=5)
    S.box(10.35, 1.75, z0 + .5, 1.1, 1.1, .5, cls="focus", key=6)
    S.halo((10.9, 2.3, z0 + .02), 1.5)

    # E: the saved record with its fingerprint code: a short stack of sheets
    S.sub("saved record")
    S.line((11.6, 2.3, z0 + .4), (13.6, 2.3, z0 + .4), "ln", key=6.5)
    for k in range(3):
        S.box(13.6, 1.4, z0 + k * .25, 2.2, 1.8, .2, key=7 + k * .1)

    # F: real overnight sleep study recordings that could feed the form: never connected, so a ghost box and a dashed line
    S.ghost(-.4, 4.2, z0, 2.4, 1.6, 1.0, key=-1)
    S.line((.8, 4.2, z0 + .4), (.8, 3.2, z0 + .4), "dash", key=-.5)

    S.callout((.4, 2.0, z0 + 2.4), -40, -20, "A", "Typed test numbers", "a name and three numbers", side="left")
    S.callout((6.5, 0, z0 + 1.0), 30, -70, "B", "Breathing check", "four fixed limits", side="above")
    S.callout((6.5, 4.6, z0 + .2), 50, 60, "C", "Dream sleep check", "four fixed limits", side="below")
    S.callout((10.9, 2.3, z0 + 1.0), 90, -40, "D", "One verdict", "passes only if both pass", state="focus", side="above")
    S.callout((15.8, 2.3, z0 + .7), 40, -30, "E", "Saved record", "with a code that shows edits", side="right")
    S.callout((.2, 5.8, z0 + .5), -20, 50, "F", "Real sleep studies", "not connected", state="notrun", side="below")
    return S


TITLE = ("How one test-number check flows through NeuroSleep: typed numbers, a breathing check, a dream sleep check, "
         "one verdict, a saved record, and real sleep study data that is not connected")
CAPTION = ("A to E follow one check. D, the verdict, is highlighted: it passes only if both checks pass. "
           "F, real sleep study data, is not connected.")

if __name__ == "__main__":
    print(check_flow().figure(TITLE, "Teaching picture", 1, CAPTION))
