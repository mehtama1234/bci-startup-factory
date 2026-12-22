"""NeuroMicro signature drawing: two very different brain devices meet one gate of four guessed limits.
On the left lane a tiny magnetic micro-robot travels along a dashed path (two numbers: speed and tracking error).
On the right lane a directional DBS (deep brain stimulation) lead, with split contacts, aims current at a target
(two numbers: target coverage and spill). Both lanes run into the same gate. The run passes only when both parts
pass. Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the limit gate, the work the
product does. A live feed from a real scanner or stimulator is not built, so it is drawn as a ghost (a gap, not a
part) with a not-run callout.
FIG. 2 is a flat still of one track from the check screen's headroom bench, with no rust part.
Run:  python3 scripts/products/neuromicro-robot_drawing.py          (FIG. 1)
      python3 scripts/products/neuromicro-robot_drawing.py track    (FIG. 2)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def two_lanes_one_gate():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.4, 20.6, 7.4, .5, grid=1.5)
    z0 = .5

    # E: a live feed from a scanner or a stimulator. Not built: a ghost box upstream of both lanes
    S.ghost(-.6, 1.6, z0, 1.8, 1.8, 1.2, key=0)

    # A: the micro-robot lane. A small capsule with a corkscrew tail on a dashed path, heading for the gate
    S.sub("micro-robot")
    S.line((1.6, .8, z0 + .02), (9.2, .8, z0 + .02), "dash", key=.5)
    S.cyl("x", (.8, z0 + .45), .42, 3.4, 5.0, key=2, rings=((.22, "ln-fill"),))
    S.path([(2.0 + i * .23, .8 + (.28 if i % 2 else -.28), z0 + .45) for i in range(7)], "ln", key=1.9)

    # B: the directional lead lane. A thin upright lead with three split contact bands, over a target ring
    S.sub("directional lead")
    S.disc("z", (4.2, 3.9), 1.1, z0 + .01, "ln", key=1)
    S.line((5.4, 3.9, z0 + .02), (9.2, 3.9, z0 + .02), "dash", key=1.2)
    S.cyl("z", (4.2, 3.9), .2, z0 + .3, z0 + 4.2, key=3)
    for i, zz in enumerate((.6, 1.15, 1.7)):
        S.cyl("z", (4.2, 3.9), .27, z0 + zz, z0 + zz + .35, key=3.1 + i * .01)

    # C: the limit gate (the one part in focus): two posts and a beam that both lanes pass through
    S.sub("limit gate")
    S.box(8.0, -1.0, z0, 1.2, .8, 2.8, cls="focus", key=6)
    S.box(8.0, 4.9, z0, 1.2, .8, 2.8, cls="focus", key=6.1)
    S.box(8.0, -1.0, z0 + 2.8, 1.2, 6.7, .5, cls="focus", key=6.2)
    S.halo((8.6, 2.35, z0 + .02), 3.2)

    # D: the result card, two halves: the robot part and the lead part. Both must pass
    S.sub("result card")
    S.line((9.2, 2.4, z0 + .02), (12.4, 2.4, z0 + .02), "ln", key=7)
    S.shadow(12.4, .6, 3.0, 3.6, .7, .7)
    S.box(12.4, .6, z0, 3.0, 3.6, .35, key=8)
    S.box(12.7, .9, z0 + .351, 2.4, 1.35, .12, key=8.1)
    S.box(12.7, 2.55, z0 + .351, 2.4, 1.35, .12, key=8.2)

    S.callout((.3, 2.5, z0 + 1.2), 40, -80, "E", "Live scanner or lead feed", "not built; you type the numbers", state="notrun", side="above")
    S.callout((4.2, .8, z0 + .85), 30, -45, "A", "Micro-robot", "speed and tracking error", side="above")
    S.callout((4.2, 3.9, z0 + 1.0), 10, 75, "B", "Directional lead", "target coverage and spill", side="below")
    S.callout((8.6, 2.4, z0 + 3.3), 50, -20, "C", "Limit gate", "four fixed limits, all guessed", state="focus", side="right")
    S.callout((13.9, 2.4, z0 + .47), 30, 50, "D", "Result", "passes only if both parts pass", side="below")
    return S


class Plan(Scene):
    """A flat, straight-on view (no isometric tilt), for a still of one track on the check screen."""

    def Q(self, x, y, z):
        return (x * self.k, (y - z) * self.k)


def one_track():
    """One track of the headroom bench, as the check screen draws it: robot speed on a 0 to 5 mm/s scale, the limit
    at 2.0 mm/s as a dark tick, the side past it hatched, the marker at 1.2 mm/s, and the two edge buttons below."""
    S = Plan(22, gp=False)
    W = 14.0
    X = lambda v: v / 5.0 * W
    lx, mx = X(2.0), X(1.2)

    S.sub("track")
    S.line((0, 0, 0), (lx, 0, 0), "ln")
    for v in range(6):
        S.line((X(v), -.18, 0), (X(v), .18, 0), "ln")
    # past the limit: a hatched band with an ink outline
    S.flat([(lx, -.42, 0), (W, -.42, 0), (W, .42, 0), (lx, .42, 0)], "side-h")
    S.path([(lx, -.42, 0), (W, -.42, 0), (W, .42, 0), (lx, .42, 0)], "ln")
    # the limit: a tall dark tick
    S.flat([(lx - .09, -.7, 0), (lx + .09, -.7, 0), (lx + .09, .55, 0), (lx - .09, .55, 0)], "fd e")
    # the room left, from the marker to the limit, and the marker itself
    S.line((mx, -.08, 0), (lx, -.08, 0), "ln")
    S.line((mx, .08, 0), (lx, .08, 0), "ln")
    S.disc("z", (mx, 0), .32, 0, "dot")

    # the two edge buttons under the track
    S.sub("edge buttons")
    for x0 in (7.6, 11.2):
        S.flat([(x0, 1.6, 0), (x0 + 3.0, 1.6, 0), (x0 + 3.0, 2.7, 0), (x0, 2.7, 0)], "ft e")

    S.callout((mx, -.3, 0), -30, -25, "1", "0.8 mm/s of room", "your number is 1.2 mm/s", side="above")
    S.callout((lx, -.7, 0), 0, -55, "2", "Limit, 2.0 mm/s", "a number on the line passes", side="above")
    S.callout((11.5, -.42, 0), 40, -16, "3", "Past the limit", "hatched band", side="above")
    S.callout((9.1, 2.7, 0), -50, 25, "4", "On the line", "sets 2.0 mm/s, passes", side="below")
    S.callout((12.7, 2.7, 0), 40, 65, "5", "One step past", "sets 2.1 mm/s", side="below")
    return S


TRACK_TITLE = ("One track from the check screen: robot speed on a 0 to 5 mm/s scale, a dark tick at the 2.0 mm/s "
               "limit, a hatched band past it, a marker at 1.2 mm/s with 0.8 mm/s of room, and two edge buttons")
TRACK_CAPTION = ("A still of one track, the travel speed. On the screen you drag the marker, but the track is only a "
                 "preview: the answer comes from the server check.")

TITLE = ("Two brain devices meet one gate: a micro-robot lane and a directional DBS lead lane both pass through "
         "four fixed limits, then a two-part result; a live feed from a scanner or stimulator is not built")
CAPTION = ("Two lanes, one gate. C is in colour because checking the four limits is the work the product does. "
           "E is a gap.")

if __name__ == "__main__":
    if sys.argv[1:] == ["track"]:
        print(one_track().figure(TRACK_TITLE, "Teaching picture", 2, TRACK_CAPTION, loupe=False, first=False))
    else:
        print(two_lanes_one_gate().figure(TITLE, "Teaching picture", 1, CAPTION))
