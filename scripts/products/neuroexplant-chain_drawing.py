"""NeuroSterile Explant Check signature drawing: one broken link holds the whole return chain.
A removed brain implant passes through a row of handling steps, from the operating room to the failure lab.
Each step is a link in one chain. One step marked fail breaks its link, and the whole log goes on hold.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the failed step and its broken link.
The date check is planned but not built, so it is drawn as a ghost (a gap, not a part)."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

Z0 = .5          # top of the slab
ROW_Y = 4.0      # the row of handling steps runs along x at this depth
STEPS = 5        # removal, sealed bag, courier, seal check on arrival, failure lab
FAILED = 3       # the seal check on arrival is the step marked fail
W, D, H = 1.3, 1.3, .7   # one step block


def link(S, x0, x1, y, z, key, gap=False, cls=""):
    """A flat chain link between two steps: an oval loop lying on the step tops.
    gap=True leaves it open on the side that faces the viewer (a broken link)."""
    cx, rx, ry = (x0 + x1) / 2, (x1 - x0) / 2, .38
    a0, a1 = (math.radians(150), math.radians(390)) if gap else (0, 2 * math.pi)
    n = 32
    pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), y + ry * math.sin(a0 + (a1 - a0) * i / n), z) for i in range(n + 1)]
    S.tube(pts, .08, key=key, cls=cls)


def chain():
    S = Scene(12, gp=False)
    S.slab(-1.0, -1.0, 16.4, 9.4, .5, grid=1.5)

    # A: the handling log, a stack of sheets with one row per step (back left)
    S.sub("handling log")
    S.shadow(0, 0, 2.6, 2.4, .6, .6)
    for k in range(3):
        S.box(0, 0, Z0 + k * .16, 2.6, 2.4, .12, key=k * .1)
    top = Z0 + .48 + .001
    for i in range(5):
        y = .3 + i * .42
        S.line((.3, y, top), (2.3, y, top), "ln", key=.5)
    S.line((1.3, 2.6, Z0 + .3), (1.3, ROW_Y - .2, Z0 + .3), "dash", key=.9)

    # The steps of the return trip, unrolled from the log: one block per step, joined by chain links
    xs = [.65 + i * 2.9 for i in range(STEPS)]
    lz = Z0 + H + .02
    cy = ROW_Y + D / 2
    for i, x in enumerate(xs):
        if i == FAILED:
            continue
        S.sub("handling steps")
        S.shadow(x, ROW_Y, W, D, .45, .45)
        S.box(x, ROW_Y, Z0, W, D, H, key=3 + i)
    for i in range(STEPS - 1):
        if i in (FAILED - 1, FAILED):
            continue
        S.sub("handling steps")
        link(S, xs[i] + W - .3, xs[i + 1] + .3, cy, lz, key=3.5 + i)

    # B: the one failed step (the one part in focus): its block, and the two links beside it broken open
    S.sub("failed step")
    x = xs[FAILED]
    S.shadow(x, ROW_Y, W, D, .45, .45)
    S.box(x, ROW_Y, Z0, W, D, H, cls="focus", key=3 + FAILED)
    link(S, xs[FAILED - 1] + W - .3, x + .3, cy, lz, key=3.5 + FAILED - 1, gap=True, cls="focus")
    link(S, x + W - .3, xs[FAILED + 1] + .3, cy, lz, key=3.5 + FAILED, gap=True, cls="focus")
    S.halo((x + W / 2, cy, Z0 + .02), 1.5)

    # C: the date check, planned but not built: a ghost in front of the row of steps
    S.ghost(xs[1], 6.4, Z0, xs[3] - xs[1] + W, 1.0, .5, key=2)

    # D: the result for the whole log, one block, held (back right); E: the record files beside it
    S.line((xs[-1] + W / 2, ROW_Y - .2, Z0 + .3), (xs[-1] + W / 2, 2.4, Z0 + .3), "dash", key=10)
    S.sub("result")
    rx = xs[-1] - .4
    S.shadow(rx, .2, 2.0, 2.0, .6, .6)
    S.box(rx, .2, Z0, 2.0, 2.0, .35, key=11)
    S.box(rx + .35, .55, Z0 + .35, 1.3, 1.3, .35, key=12)
    S.line((rx - .2, 1.2, Z0 + .3), (rx - 1.2, 1.2, Z0 + .3), "dash", key=12.5)

    S.sub("record files")
    fx = rx - 3.4
    S.shadow(fx, .1, 1.4, 2.2, .6, .6)
    S.box(fx, .1, Z0, 1.4, 2.2, .45, key=13)
    S.box(fx + .35, .4, Z0 + .45, 1.4, 2.2, .35, key=14)

    S.callout((1.3, 1.2, Z0 + .5), -40, -50, "A", "Handling log", "one row per step", side="left")
    S.callout((xs[FAILED] + W / 2, cy, Z0 + H), 20, 80, "B", "One failed step", "its links are broken", state="focus", side="below")
    S.callout((xs[1] + 2.0, 6.9, Z0 + .5), -40, 60, "C", "Date check", "planned, not built", state="notrun", side="below")
    S.callout((rx + 1.0, 1.2, Z0 + .7), 40, -60, "D", "Result", "the whole log on hold", side="right")
    S.callout((fx + 1.0, 1.2, Z0 + .8), -20, -70, "E", "Record files", "PDF and ZIP", side="above")
    S.callout((xs[0] + W / 2, cy, Z0 + H), -60, 50, "S", "Handling steps", "one link per row", side="left")
    return S


TITLE = ("One broken link holds the whole return chain: a handling log, five handling steps joined like a chain, "
         "one failed step with its links open, an unbuilt date check, a held result and record files")
CAPTION = ("The steps run from the operating room to the failure lab. One step marked fail breaks the chain at B, "
           "so D holds the whole log. C is planned and not built.")

if __name__ == "__main__":
    print(chain().figure(TITLE, "Teaching picture", 1, CAPTION))
