"""NeuroBaro Cardio signature drawing: the dip and the line.
When a stimulator switches on, blood pressure and heart rate dip. The check asks how much room is left before each dip
reaches a fixed example limit. Two upright trace cards stand on a drafting slab: the blood pressure dip with its limit line,
and the heart rate dip with its floor. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the room left between the bottom of the pressure dip and its line.
A real device trace is never connected, so it is drawn as a ghost (a gap, not a part). Example numbers only."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

Z0 = .5           # top of the slab
TOP = Z0 + 4.8    # the starting level of each trace
UNIT = .1        # drawing units per mmHg on the pressure card


def dip(x0, x1, y, depth, n=24):
    """A soft dip from the starting level and back, drawn on the card face at depth y."""
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((x0 + (x1 - x0) * t, y, TOP - depth * (1 - math.cos(2 * math.pi * t)) / 2))
    return pts


def card(S, x, y, w, name):
    S.sub(name)
    S.shadow(x, y, w, .15, .6, .6)
    S.box(x, y, Z0, w, .15, 5.4, key=2)


def dip_and_line():
    S = Scene(12, gp=False)
    S.slab(-5.4, -1.0, 26.0, 5.6, .5, grid=1.6)
    y = 1.0
    face = y + .16

    # the blood pressure card: a level trace, a tick where stimulation starts, a dip of 18 mmHg, a limit line at 35
    card(S, 0, y, 9.0, "blood pressure card")
    bp_drop, bp_limit = 18 * UNIT, 35 * UNIT
    S.path([(.5, face, TOP), (2.2, face, TOP)], "ln", key=3)
    S.line((2.2, face, TOP + .5), (2.2, face, TOP - .2), "ln", key=3.1)
    S.path(dip(2.2, 7.0, face, bp_drop), "ln", key=3.2)
    S.path([(7.0, face, TOP), (8.5, face, TOP)], "ln", key=3.3)
    S.line((.5, face, TOP - bp_limit), (8.5, face, TOP - bp_limit), "dash", key=3.4)

    # the one part in focus: the room left between the bottom of the dip and the line
    S.sub("room left")
    S.box(4.3, face, TOP - bp_limit, .6, .08, bp_limit - bp_drop, cls="focus", key=4)

    # the heart rate card: the same shape, with a floor at 45 beats a minute
    card(S, 11.5, y, 9.0, "heart rate card")
    S.path([(12.0, face, TOP), (13.7, face, TOP)], "ln", key=5)
    S.line((13.7, face, TOP + .5), (13.7, face, TOP - .2), "ln", key=5.1)
    S.path(dip(13.7, 18.5, face, 2.3), "ln", key=5.2)
    S.path([(18.5, face, TOP), (20.0, face, TOP)], "ln", key=5.3)
    S.line((12.0, face, TOP - 3.5), (20.0, face, TOP - 3.5), "dash", key=5.4)

    # a real device trace that could feed the cards: never connected, so a ghost joined by a dashed line
    S.sub("real device trace")
    S.ghost(-4.6, 2.4, Z0, 3.0, 1.8, 1.4, key=-1)
    S.line((-1.6, 3.3, Z0 + .7), (0, face + .6, Z0 + .7), "dash", key=-.5)

    S.callout((2.2, face, TOP + .5), -30, -40, "A", "Stimulation starts", "the tick on each trace", side="left")
    S.callout((4.0, face, TOP - bp_drop + .1), -90, 30, "B", "Pressure dip", "18 mmHg drop, an example", side="left")
    S.callout((8.0, face, TOP - bp_limit), 30, 95, "C", "Example limit", "35 mmHg; no heart doctor has reviewed it", side="below")
    S.callout((4.6, face, TOP - bp_limit + .6), 35, -95, "D", "Room left", "17 mmHg in this example", state="focus", side="above")
    S.callout((16.1, face, TOP - 2.3), 75, -100, "E", "Heart rate dip", "lowest 56 a minute; floor 45", side="above")
    S.callout((-3.1, 3.3, Z0 + 1.4), -40, 105, "F", "Real device trace", "not connected; a gap", state="notrun", side="below")
    return S


TITLE = ("The dip and the line: a blood pressure dip and a heart rate dip after stimulation starts, each with a dashed example "
         "limit, the room left above the pressure limit, and a real device trace that is not connected")
CAPTION = ("A simplified drawing, not a screenshot. Each dip must stay above its dashed line. D is in colour: the room left is "
           "what the check reads. F is a gap.")

if __name__ == "__main__":
    print(dip_and_line().figure(TITLE, "Teaching picture", 1, CAPTION))
