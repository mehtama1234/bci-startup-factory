"""NeuroInsure Risk Desk signature drawing: the stack and the line.
Ten bench-test rows from one implant test log. Each row the tool counts as a pass is a block in a stack. The stack has
to reach a ledge at nine blocks: the fixed 90% pass line. One row marked fail is pulled out and lies on the floor.
One row was written "failed", a word the tool does not know, so it was counted as a pass and props the stack up to
the line. That block is hatched: it is the known flaw an underwriter must look for.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the 90% ledge.
Pricing a policy is not built, and a licensed actuary must still review, so that step is drawn as a ghost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

BH = .5   # the height of one test-row block


def _hatched_faces(S, x, y, z, w, d, h, key):
    """Lay the dashed 'not known' hatch over the two front faces of a box: a row the count cannot be sure of."""
    S.flat([(x, y + d, z), (x + w, y + d, z), (x + w, y + d, z + h), (x, y + d, z + h)], "tex", key=key)
    S.flat([(x + w, y, z), (x + w, y + d, z), (x + w, y + d, z + h), (x + w, y, z + h)], "tex", key=key)


def stack_and_line():
    S = Scene(14, gp=False)
    S.slab(-1.0, -1.0, 16.6, 8.0, .5, grid=1.4)
    z0 = .5

    # A: the test log, a sheet of rows (one bench test per row, with a status column)
    S.sub("test log")
    S.shadow(0, .6, 3.4, 3.2, .7, .7)
    S.box(0, .6, z0, 3.4, 3.2, .22, key=0)
    top = z0 + .221
    for i in range(6):
        y = 1.0 + i * .45
        S.line((.35, y, top), (3.05, y, top), "ln", key=1)
    S.line((2.5, .8, top), (2.5, 3.6, top), "ln-fill", key=1.5)

    # B: the stack of rows counted as passed (nine of ten). Block 5 is the row written "failed".
    sx, sy, sw = 5.2, 1.0, 2.4
    S.sub("passed rows")
    S.line((3.4, 2.2, z0 + .2), (sx, 2.2, z0 + .2), "dash", key=2)
    S.shadow(sx, sy, sw, sw, .9, .9)
    for i in range(9):
        z = z0 + i * BH
        if i == 4:
            continue
        S.box(sx, sy, z, sw, sw, BH, key=10 + i)
    S.sub("row written failed")
    zf = z0 + 4 * BH
    S.box(sx, sy + .35, zf, sw, sw, BH, key=14)
    _hatched_faces(S, sx, sy + .35, zf, sw, sw, BH, key=14.5)

    # C: the 90% ledge (the one part in focus), at the height of nine blocks, held by a post with ten ticks
    S.sub("ninety per cent line")
    px, py = 8.3, 1.8
    S.box(px, py, z0, .45, .45, 10 * BH + .3, key=30)
    for i in range(11):
        z = z0 + i * BH
        S.line((px + .45, py + .45, z), (px + .45, py + .75, z), "ln", key=30.5)
    S.box(sx - .25, sy - .25, z0 + 9 * BH, px - sx + .7, sw + .5, .08, cls="focus", key=40)

    # D: the row marked fail, pulled out of the stack and lying on the floor
    S.sub("row marked fail")
    S.line((sx + 1.0, sy + sw, z0 + .1), (sx + .3, sy + sw + 1.5, z0 + .1), "dash", key=3)
    S.shadow(sx - .3, sy + sw + 1.6, sw, sw * .7, .5, .5)
    S.box(sx - .3, sy + sw + 1.6, z0, sw, sw * .7, BH, key=4)
    S.line((sx - .1, sy + sw + 1.8, z0 + BH + .01), (sx + 1.5, sy + sw + 3.0, z0 + BH + .01), "ln", key=4.5)
    S.line((sx + 1.5, sy + sw + 1.8, z0 + BH + .01), (sx - .1, sy + sw + 3.0, z0 + BH + .01), "ln", key=4.5)

    # E: the saved result, with a run number and a tamper check that cannot yet catch an edited report
    S.sub("saved result")
    S.line((px + .45, 2.0, z0 + .2), (10.0, 2.0, z0 + .2), "dash", key=50)
    S.shadow(10.0, 1.1, 1.8, 1.8, .6, .6)
    S.cyl("z", (10.9, 2.0), .9, z0, z0 + 1.1, key=51, rings=((.6, "ln-fill"),))

    # F: pricing a policy and the actuary's review: not built, so a ghost box, never a solid part
    S.line((11.8, 2.0, z0 + .2), (12.8, 2.0, z0 + .2), "dash", key=52)
    S.ghost(12.8, 1.0, z0, 2.0, 2.0, 1.2, key=53)

    S.callout((1.7, 2.2, z0 + .25), -50, 75, "A", "Test log", "ten bench tests, one per row", side="left")
    S.callout((sx + 1.2, sy + sw, z0 + 7.5 * BH), -90, -55, "B", "Counted as passed", "nine rows stacked", side="left")
    S.callout((px + .2, py, z0 + 9 * BH + .1), 40, -45, "C", "90% line", "the stack must reach it", state="focus", side="right")
    S.callout((sx + .4, sy + sw + .35, zf + BH / 2), -90, 0, "D", "Written \"failed\"", "an unknown word, counted as a pass", side="left")
    S.callout((sx + .7, sy + sw + 2.4, z0 + BH), 20, 60, "E", "Marked fail", "pulled out of the count", side="below")
    S.callout((10.9, 2.9, z0 + .55), 20, 70, "F", "Saved result", "run number, and a tamper check that cannot yet catch edits", side="below", phone=False)
    S.callout((13.8, 3.0, z0 + 1.2), 30, -45, "G", "Pricing", "not built; an actuary must still review", state="notrun", side="right")
    return S


TITLE = ("Ten rows from one implant test log in NeuroInsure Risk Desk: nine counted as passed reach the 90% line, "
         "one marked fail lies apart, and one written \"failed\" was counted as a pass")
CAPTION = ("Nine of ten rows reach the 90% line, so the log passes. One of the nine was written \"failed\" and counted "
           "as a pass. C, the line, is in colour.")

if __name__ == "__main__":
    print(stack_and_line().figure(TITLE, "Teaching picture", 1, CAPTION))
