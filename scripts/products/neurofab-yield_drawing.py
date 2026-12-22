"""NeuroFab Yield signature drawing: one wafer, counted die by die, against the yield floor.
The example wafer has 20 dies (chips). 18 pass and stand up; 2 fail and lie flat. Beside the wafer, the passing dies
are lined up in a tally of 20 slots. The one rust part is the yield floor at slot 14 (70% of 20): below it, hold.
The gap between 14 and 18 is the margin, the number of extra failures the wafer could take before it is held.
The QA (quality assurance) sign-off is not part of the tool, so it is a ghost (a gap, not a part).
Built with the house drawkit (scripts/house_drawkit, MIT)."""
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

if __name__ == "__main__":
    print(wafer_tally().figure(TITLE, "Teaching picture", 1, CAPTION))
