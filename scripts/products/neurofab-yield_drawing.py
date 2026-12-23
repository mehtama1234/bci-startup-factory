"""NeuroFab Yield signature drawing: one wafer, counted die by die, against the yield floor.
The example wafer has 20 dies (chips). 18 pass and stand up; 2 fail and lie flat. Beside the wafer, the passing dies
are lined up in a tally of 20 slots. The one rust part is the yield floor at slot 14 (70% of 20): below it, hold.
The gap between 14 and 18 is the margin, the number of extra failures the wafer could take before it is held.
The QA (quality assurance) sign-off is not part of the tool, so it is a ghost (a gap, not a part).
Figure 2 is the check screen's wafer map, drawn flat from above, as the screen draws it: the same 20 dies in the same
grid, solid for "Passes", open with a cross for "Fails", hatched for "Blank cell, counted as met", and the tally bar
with its floor line. The floor here is ink, not rust: the page keeps its one rust mark on the floor in Figure 1.
Built with the house drawkit (scripts/house_drawkit, MIT).
    python3 neurofab-yield_drawing.py        prints Figure 1, then Figure 2, one per line
    python3 neurofab-yield_drawing.py 1|2    prints one figure"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

ROWS = [2, 4, 4, 4, 4, 2]       # 20 dies laid out on a round wafer
FAILED = {(1, 0), (4, 3)}       # the two failing dies in the example (row, position)
SLOT = .52                      # tally slot width
TX = 8.6                        # tally start
FLOOR = 14                      # 70% of 20 dies


def wafer_tally():
    S = Scene(12, gp=False)
    S.slab(-1.4, -1.6, 23.4, 8.4, .5, grid=1.5)
    z0 = .5

    # A: the wafer, a thin silicon disc with a flat edge (the cut that shows its direction)
    S.sub("wafer")
    S.shadow(0, 0, 6.0, 6.0, .7, .7)
    S.cyl("z", (3.0, 3.0), 3.0, z0, z0 + .16, key=0)
    top = z0 + .161

    # B and D: 20 dies on the wafer. Passing dies stand up; failing dies lie flat
    pitch = .92
    for r, n in enumerate(ROWS):
        y = 3.0 + (r - 2.5) * pitch - .37
        for i in range(n):
            x = 3.0 + (i - (n - 1) / 2) * pitch - .37
            if (r, i) in FAILED:
                S.sub("failed die")
                S.box(x, y, top, .74, .74, .04, key=1 + r * .1 + i * .01)
            else:
                S.sub("passing die")
                S.box(x, y, top, .74, .74, .34, key=1 + r * .1 + i * .01)

    # The tally: 20 slots on a low rail. 18 hold a passing die; slots 19 and 20 are empty outlines
    S.sub("tally")
    S.line((6.4, 3.0, z0 + .2), (TX - .2, 3.0, z0 + .2), "dash", key=3)
    S.shadow(TX, 2.4, 20 * SLOT, 1.2, .6, .6)
    S.box(TX, 2.4, z0, 20 * SLOT, 1.2, .14, key=4)
    rail = z0 + .141
    for k in range(20):
        x = TX + k * SLOT + .05
        if k < 18:
            S.box(x, 2.6, rail, SLOT - .1, .8, .7, key=5 + k * .01)
        else:
            S.path([(x, 2.6, rail), (x + SLOT - .1, 2.6, rail), (x + SLOT - .1, 3.4, rail), (x, 3.4, rail), (x, 2.6, rail)], "dash", key=5 + k * .01)

    # C: the yield floor at slot 14 (the one part in focus): a thin upright plate across the rail
    S.sub("yield floor")
    xf = TX + FLOOR * SLOT
    S.box(xf - .07, 2.1, z0, .14, 1.8, 1.7, cls="focus", key=7)
    S.halo((xf, 3.0, z0 + .02), 1.4)

    # E: the QA sign-off stays outside the tool: a ghost box at the end of the rail
    S.line((TX + 20 * SLOT + .2, 3.0, z0 + .2), (20.0, 3.0, z0 + .2), "dash", key=8)
    S.ghost(20.0, 2.0, z0, 1.8, 2.0, 1.2, key=9)

    S.callout((3.0, 6.0, top), -60, 40, "A", "Example wafer", "20 dies (chips) on one silicon disc", side="left", phone=False)
    S.callout((3.0 - .5 * pitch, 3.0 - 1.5 * pitch, top + .04), -20, 80, "B", "A die that fails", "lies flat: 2 in this example", side="below")
    S.callout((xf, 3.0, z0 + 1.7), -10, -80, "C", "Yield floor: 14 of 20", "70%; below it, hold", state="focus", side="above")
    S.callout((TX + 16 * SLOT, 3.0, rail + .7), 20, 70, "D", "Passing dies, counted", "18 of 20: 4 to spare", side="below")
    S.callout((20.9, 3.0, z0 + 1.2), 30, -60, "E", "QA sign-off", "outside the tool; a gap", state="notrun", side="right")
    return S


TITLE = ("One example wafer of 20 dies, counted against the yield floor. 18 dies pass and 2 fail. The floor is 14 of 20, "
         "so the wafer has 4 dies to spare. The QA sign-off is outside the tool.")
CAPTION = ("One example wafer, not real data. C is in colour because the floor decides hold or ready for QA review. "
           "E is a gap.")

class Plan(Scene):
    """The same drawkit scene, seen flat from straight above (x right, y down), like the check screen's map."""

    def Q(self, x, y, z):
        return (x * self.k, y * self.k)


def _sq(S, x, y, w, cls, key):
    S.flat([(x, y, 0), (x + w, y, 0), (x + w, y + w, 0), (x, y + w, 0)], cls, key=key)


def screen_map():
    """The screen's layout for 20 dies: a 6 by 6 grid clipped by the round wafer, filled row by row.
    Dies 7 and 18 fail, as in the ready example. Die 10 is drawn with a blank cell to show how a gap looks."""
    S = Plan(26, gp=False)
    cells = []
    for y in range(6):
        for x in range(6):
            dx, dy = x - 2.5, y - 2.5
            if dx * dx + dy * dy <= 2.65 ** 2 and y <= 4.5:
                cells.append((x, y))
    cells = cells[:20]
    fail, blank = {7, 18}, {10}

    # the wafer: a round disc with a flat edge at the bottom (centre 3,3; radius 3.53; flat 3.39 below the centre)
    S.sub("wafer")
    R, fy = 3.53, 3.39
    ring = []
    # walk the circle from the left end of the flat, over the top, to the right end of the flat
    ang_r = math.atan2(fy, math.sqrt(R * R - fy * fy))      # right end of the flat (y down is positive)
    ang_l = math.pi - ang_r                                  # left end
    n = 72
    span = (ang_r + 2 * math.pi) - ang_l
    for i in range(n + 1):
        t = ang_l + span * i / n
        ring.append((3 + R * math.cos(t), 3 + R * math.sin(t), 0))
    S.flat(ring, "ft e", key=0)

    g, w = .12, .88
    for i, (x, y) in enumerate(cells, start=1):
        X, Y = x + g / 2, y + g / 2
        if i in fail:
            S.sub("failed die")
            _sq(S, X, Y, w, "ft e", 2)
            S.line((X + w * .25, Y + w * .25, 0), (X + w * .75, Y + w * .75, 0), "ln", key=3)
            S.line((X + w * .75, Y + w * .25, 0), (X + w * .25, Y + w * .75, 0), "ln", key=3)
        elif i in blank:
            S.sub("die with a blank cell")
            _sq(S, X, Y, w, "tex", 2)
            S.path([(X, Y, 0), (X + w, Y, 0), (X + w, Y + w, 0), (X, Y + w, 0), (X, Y, 0)], "ghost", key=3)
        else:
            S.sub("passing die")
            _sq(S, X, Y, w, "fd e", 2)

    # the tally bar: 20 slots; 18 count (17 plain and 1 with a blank cell, counted as met); 2 are empty
    S.sub("tally")
    TX0, TY, U, H = 7.7, 2.6, .33, .8
    S.flat([(TX0, TY, 0), (TX0 + 20 * U, TY, 0), (TX0 + 20 * U, TY + H, 0), (TX0, TY + H, 0)], "fl e", key=4)
    S.flat([(TX0, TY, 0), (TX0 + 18 * U, TY, 0), (TX0 + 18 * U, TY + H, 0), (TX0, TY + H, 0)], "co-d", key=5)
    S.flat([(TX0 + 18 * U + .06, TY + .14, 0), (TX0 + 20 * U - .06, TY + .14, 0), (TX0 + 20 * U - .06, TY + H - .14, 0),
            (TX0 + 18 * U + .06, TY + H - .14, 0)], "ghost", key=5)
    S.sub("yield floor")
    xf = TX0 + FLOOR * U
    S.flat([(xf - .06, TY - .45, 0), (xf + .06, TY - .45, 0), (xf + .06, TY + H + .45, 0), (xf - .06, TY + H + .45, 0)], "co-d", key=6)
    S.flat([(xf - .04, TY - .43, 0), (xf + .04, TY - .43, 0), (xf + .04, TY + H + .43, 0), (xf - .04, TY + H + .43, 0)], "ft", key=6.5)

    def mid(i):
        x, y = cells[i - 1]
        return (x + .5, y + .5, 0)

    S.callout(mid(10), 0, -78, "C", "Blank cell, counted as met", "hatched: a gap", state="notrun", side="above")
    S.callout(mid(18), 0, 34, "B", "Fails", "open, with a cross", side="below")
    S.callout(mid(19), 0, 92, "A", "Passes", "a solid square", side="below", phone=False)
    S.callout((xf, TY - .45, 0), 0, -50, "D", "Floor: 14 of 20", "below it, hold", side="above", phone=False)
    S.callout((TX0 + 16 * U, TY + H, 0), 0, 82, "E", "18 counted, floor 14", "4 to spare", side="below")
    return S


MAP_TITLE = ("The check screen's wafer map, drawn as a teaching picture. 20 squares on a round wafer: 17 solid squares pass, "
             "2 open squares with a cross fail, and 1 hatched square has a blank cell, counted as met. Beside it, a tally "
             "bar of 20 slots holds 18, with the floor line at 14.")
MAP_CAPTION = ("The check screen's map, not real data. One square is hatched to show how a gap is drawn. "
               "The screen's hold example has two such squares.")

if __name__ == "__main__":
    which = sys.argv[1:] or ["1", "2"]
    if "1" in which:
        print(wafer_tally().figure(TITLE, "Teaching picture", 1, CAPTION))
    if "2" in which:
        print(screen_map().figure(MAP_TITLE, "Teaching picture", 2, MAP_CAPTION, first=False))
