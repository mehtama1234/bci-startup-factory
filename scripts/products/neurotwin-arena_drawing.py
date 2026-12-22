"""NeuroTwin Arena signature drawing: one made-up patient group, run through seven device types side by side.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the one made-up patient group that every
device type is run with. A check against real patient data has not been done, so it is drawn as a ghost (a gap, not a
part). The staircase heights are a teaching picture, not computed numbers."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

# teaching-picture fall rates for the seven lanes (not the model's numbers)
FALLS = (.10, .22, .14, .05, .03, .18, .12)


def the_arena():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.0, 22.4, 9.2, .5, grid=1.5)
    z0 = .5

    # A: one made-up patient group, the one part in focus: nine identical short cylinders
    S.sub("one made-up patient group")
    S.shadow(.2, 2.2, 3.2, 3.2, .6, .6)
    for i in range(3):
        for j in range(3):
            S.cyl("z", (.8 + i * 1.0, 2.8 + j * 1.0), .32, z0, z0 + .9, cls="focus", key=2 + i * .1 + j * .01)
    S.halo((1.8, 3.8, z0 + .02), 2.1)

    # B: seven lanes, one per device type; dashed paths carry the same group into every lane
    S.sub("seven device types")
    for n in range(7):
        y = .4 + n * 1.0
        S.line((3.6, 3.8, z0 + .01), (6.0, y + .25, z0 + .01), "dash", key=3)
        S.line((6.0, y + .25, z0 + .01), (15.8, y + .25, z0 + .01), "ln", key=3.5 + n * .01)
        # C: a falling staircase in each lane: the share still problem-free, month after month
        for k in range(4):
            h = 1.2 * (1.0 - FALLS[n] * k * 1.1)
            S.box(6.4 + k * 2.3, y, z0, 1.3, .5, h, key=4 + n * .1 + k * .01)

    # D: the cut-off we chose, a dashed line across every lane at one height, read at one month
    S.sub("cut-off we chose")
    zc = z0 + .95
    S.path([(15.95, .1, zc), (15.95, 7.3, zc)], "dash", key=20)
    S.path([(15.95, .1, z0), (15.95, .1, zc)], "ln", key=20.1)
    S.path([(15.95, 7.3, z0), (15.95, 7.3, zc)], "ln", key=20.2)

    # E: a check against real patient data has not been done: a ghost box, never a solid part
    S.sub(None)
    S.ghost(17.8, 2.6, z0, 2.0, 2.0, 1.4, key=30)

    S.callout((1.3, 2.8, z0 + .9), -30, -60, "A", "One made-up group", "the same for every type", state="focus", side="above")
    S.callout((6.0, 6.65, z0 + .01), -40, 50, "B", "Seven device types", "one lane each", side="below")
    S.callout((9.35, .4, z0 + 1.1), 110, -50, "C", "Problem-free share", "falls month by month", side="above")
    S.callout((15.95, 7.3, zc), 30, 60, "D", "Cut-off we chose", "85 in 100 problem-free", side="below")
    S.callout((18.8, 3.6, z0 + 1.4), 40, -40, "E", "Real patient data", "not compared; a gap", state="notrun", side="right")
    return S


TITLE = ("One made-up patient group run through seven brain-device types side by side: seven lanes of falling "
         "steps, a cut-off we chose, and a missing check against real patients")
CAPTION = ("A is one made-up group, run through all seven types in B. C falls at a different speed in each lane. "
           "Heights are a teaching picture. E is a gap.")

if __name__ == "__main__":
    print(the_arena().figure(TITLE, "Teaching picture", 1, CAPTION))
