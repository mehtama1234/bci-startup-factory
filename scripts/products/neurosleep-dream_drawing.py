"""NeuroSleep signature drawing: two bars that the treated number must pass under.
The published success rule for a tongue-nerve sleep apnea implant asks two things of the breathing number with the
stimulator on: it must be half the number before or less, and it must be under 20 an hour. So the number has two bars to
pass under, like a limbo bar, and the lower bar is the one that counts. The before column sets the height of the
halfway bar; the 20 bar never moves. Heights use the screen's example numbers (34 before, 9.5 with the stimulator on).
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the number with the stimulator on.
Real overnight sleep study recordings are never connected, so they are drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

H = .2               # drawing height per breathing event an hour
BEFORE, WITH = 34.0, 9.5
HALF, CEIL = BEFORE / 2, 20.0


def two_bars():
    S = Scene(12, gp=False)
    S.slab(-1.4, -.6, 14.4, 5.4, .5, grid=1.5)
    z0 = .5

    # A: the breathing number before treatment, a tall column
    S.sub("before")
    S.shadow(0, 1.0, 1.6, 1.6, .7, .7)
    S.box(0, 1.0, z0, 1.6, 1.6, BEFORE * H, key=3)
    # a tick at half its height: where the halfway bar comes from
    S.line((1.601, 1.0, z0 + HALF * H), (1.601, 2.6, z0 + HALF * H), "ln", key=3.1)

    # the dashed line that carries half of the before number across to the halfway bar
    S.sub("halfway bar")
    S.line((1.6, 2.6, z0 + HALF * H), (4.4, 3.2, z0 + HALF * H), "dash", key=9.5)

    # C: the 20 bar, behind: two posts and a crossbar at 20 an hour. It never moves.
    S.sub("20 bar")
    for x in (4.4, 7.6):
        S.box(x, .5, z0, .25, .25, CEIL * H + .2, key=2 + x * .01)
    S.box(4.4, .5, z0 + CEIL * H, 3.45, .25, .2, key=2.5)

    # D: the breathing number with the stimulator on, the one part in focus, passing under both bars
    S.sub("with the stimulator on")
    S.shadow(5.2, 1.0, 1.6, 1.6, .7, .7)
    S.box(5.2, 1.0, z0, 1.6, 1.6, WITH * H, cls="focus", key=6)
    S.halo((6.0, 1.8, z0 + .02), 1.6)

    # B: the halfway bar, in front: two posts and a crossbar at half the before number
    S.sub("halfway bar")
    for x in (4.4, 7.6):
        S.box(x, 3.2, z0, .25, .25, HALF * H + .2, key=10 + x * .01)
    S.box(4.4, 3.2, z0 + HALF * H, 3.45, .25, .2, key=10.5)

    # E: real overnight sleep study recordings: never connected, so a ghost box
    S.sub(None)
    S.ghost(9.8, 1.0, z0, 2.2, 1.8, 1.4, key=8)

    S.callout((0.0, 1.8, z0 + BEFORE * H - .4), -40, 10, "A", "Before", "34 an hour", side="left")
    S.callout((6.0, 3.3, z0 + HALF * H + .2), -80, 70, "B", "Halfway bar", "17, half of A", side="below")
    S.callout((7.0, .6, z0 + CEIL * H + .2), 70, -40, "C", "The 20 bar", "fixed, published rule", side="above")
    S.callout((6.8, 1.8, z0 + WITH * H), 60, 10, "D", "Stimulator on", "9.5, under both", state="focus", side="right")
    S.callout((11.0, 2.8, z0 + .7), 30, 50, "E", "Real sleep studies", "not connected", state="notrun", side="below")
    return S


TITLE = ("Two bars the breathing number must pass under: a tall before-treatment column, a bar at half its height, "
         "a fixed bar at 20 an hour, a short column with the stimulator on under both, and real sleep studies not connected")
CAPTION = ("D, the number with the stimulator on, must pass under both bars. B moves with A; C never moves. "
           "The lower bar is the one that counts. E is a gap.")

if __name__ == "__main__":
    print(two_bars().figure(TITLE, "Teaching picture", 1, CAPTION))
