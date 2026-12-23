"""NeuroTrial Ops signature drawing: a screening list becomes a month-by-month climb of people enrolled,
judged against one target month. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the target-month post, because every forecast is judged against that month.
The real approvals a trial needs (ethics board, safety board, FDA permission) are outside the
prototype and not done, so they are drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def trial_climb():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 22.6, 6.2, .5, grid=1.5)
    z0 = .5

    # A: the screening list, a stack of sheets with ruled rows (one row per person screened)
    S.sub("screening list")
    S.shadow(0, .4, 3.2, 3.2, .7, .7)
    for k in range(3):
        S.box(0 + k * .12, .4 + k * .12, z0 + k * .14, 3.0, 3.0, .12, key=k * .1)
    top = z0 + .42 + .001
    for i in range(5):
        y = .9 + i * .48
        S.line((.6, y, top), (2.9, y, top), "ln", key=.5)

    # B: the server counts who qualified, by hospital: a low counting box
    S.sub("server")
    S.line((3.4, 2.0, z0 + .3), (4.6, 2.0, z0 + .3), "dash", key=1)
    S.shadow(4.6, .8, 2.4, 2.4, .7, .7)
    S.box(4.6, .8, z0, 2.4, 2.4, 1.2, key=2)
    for k in range(3):
        S.line((4.95, 3.2, z0 + .3 + k * .3), (6.65, 3.2, z0 + .3 + k * .3), "ln", key=2.5)

    # C: the forecast, month blocks that climb step by step, then level off at the full number
    S.sub("climb")
    S.line((7.0, 2.0, z0 + .3), (7.8, 2.0, z0 + .3), "dash", key=3)
    heights = [.2, .45, .8, 1.2, 1.65, 2.1, 2.5, 2.7]
    for i, h in enumerate(heights):
        x = 7.8 + i * .78
        S.box(x, 1.75, z0, .42, .5, h, key=4 + i * .01)

    # D: the target month, a tall post with a small flag: the one part in focus
    S.sub("target month")
    S.box(14.4, 1.85, z0, .3, .3, 3.6, cls="focus", key=5)
    S.halo((14.55, 2.0, z0 + .02), 1.1)

    # E: ethics board, safety board and FDA permission are still needed and not done: a ghost box
    S.sub(None)
    S.line((15.6, 2.0, z0 + .3), (16.8, 2.0, z0 + .3), "dash", key=10)
    S.ghost(16.8, .9, z0, 2.6, 2.4, 1.6, key=11)

    S.callout((.0, 2.0, z0 + .3), -60, 10, "A", "Screening list", "one row per person", side="left")
    S.callout((5.8, 3.2, z0 + .9), -30, 70, "B", "Who qualified", "counted by hospital", side="below")
    S.callout((11.0, 2.0, z0 + 2.1), -40, -80, "C", "The climb", "people enrolled, month by month", side="above")
    S.callout((14.55, 2.0, z0 + 3.6), 30, -40, "D", "Target month", "month 18 for an upload", state="focus", side="above")
    S.callout((18.1, 2.1, z0 + 1.6), 40, 70, "E", "Real approvals", "still needed; a gap", state="notrun", side="right")
    return S


TITLE = ("A screening list in NeuroTrial Ops becomes a month-by-month climb of people enrolled, judged against "
         "a target month, with real approvals not yet done")
CAPTION = ("A to E follow one screening list. D is in colour because every forecast is judged against that month. "
           "The climb uses fixed guesses. E (ethics board, safety board and FDA device permission) is a gap.")

if __name__ == "__main__":
    print(trial_climb().figure(TITLE, "Teaching picture", 1, CAPTION))
