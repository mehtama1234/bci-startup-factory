"""NeuroScale Bench signature drawing: one box in the implant design feeds more than one check.
The compression box (how much the chip shrinks data) is the one rust part. Two tubes run from it to two of the five
design checks: heat and data rate. That coupling is the one idea this product has: fixing one number can move another.
Built with the house drawkit (scripts/house_drawkit, MIT). Real animal tissue reports and the permit to start a human
trial are outside the tool, so they are drawn as a ghost (a gap, not a part)."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def one_box_two_checks():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.0, 24.4, 6.6, .5, grid=1.5)
    z0 = .5

    # A: the animal study, a flat card. Only the study length in days changes the result today.
    S.sub("animal study")
    S.shadow(0, .8, 2.8, 2.6, .7, .7)
    S.box(0, .8, z0, 2.8, 2.6, .25, key=0)
    top = z0 + .251
    for k in range(3):
        y = 1.3 + k * .65
        S.line((.4, y, top), (2.4 if k % 2 == 0 else 1.6, y, top), "ln", key=.5)

    # B: the implant design, a sheet with four boxes you type: channels, chip power, compression, price
    S.sub("implant design")
    S.line((2.8, 2.1, z0 + .15), (4.0, 2.1, z0 + .15), "dash", key=1)
    S.shadow(4.0, .4, 4.6, 3.4, .7, .7)
    S.box(4.0, .4, z0, 4.6, 3.4, .2, key=2)
    zt = z0 + .2
    for (cx, cy) in ((5.1, 1.2), (7.4, 1.2), (5.1, 2.9)):
        S.cyl("z", (cx, cy), .5, zt, zt + .45, key=3 + cx * .01 + cy * .01)

    # C: the compression box, the one part in focus. It feeds two of the five checks.
    S.sub("compression box")
    S.cyl("z", (7.4, 2.9), .5, zt, zt + .45, cls="focus", key=4)
    S.halo((7.4, 2.9, zt + .01), 1.0)

    # D: five check posts, left to right: heat, chip yield, data rate, trial safety, margin
    S.sub("five checks")
    hs = (1.6, 1.1, 1.9, 1.3, 1.5)
    xs = [10.2 + i * 1.5 for i in range(5)]
    for i, (x, h) in enumerate(zip(xs, hs)):
        S.shadow(x, 1.4, .9, .9, .6, .6)
        S.box(x, 1.4, z0, .9, .9, h, key=10 + i * .1)

    # Two tubes from the compression box: one to heat, one to data rate
    S.sub("compression box")
    zr = zt + 1.3
    for x in (xs[0] + .45, xs[2] + .45):
        S.tube([(7.4, 2.9, zt + .45), (7.4, 2.9, zr), (x, 2.9, zr), (x, 2.3, zr)], .1, key=30 + x * .01)

    # E: the checklist, with a list of boxes to change
    S.sub("checklist")
    S.line((17.6, 1.85, z0 + .3), (18.4, 1.85, z0 + .3), "dash", key=40)
    S.box(18.4, .9, z0, 1.8, 2.2, .12, key=41)
    S.box(18.6, 1.1, z0 + .12, .2, 1.8, 2.0, key=42)
    for k in range(4):
        zz = z0 + 1.8 - k * .4
        S.line((18.599, 1.35, zz), (18.599, 1.35 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=43)

    # F: real animal tissue reports and the FDA permit stay outside the tool: a ghost box
    S.sub(None)
    S.line((20.2, 1.85, z0 + .3), (21.0, 1.85, z0 + .3), "dash", key=50)
    S.ghost(21.0, .9, z0, 2.0, 2.0, 1.4, key=51)

    S.callout((0.2, 2.0, z0 + .25), -50, 20, "A", "Animal study", "only the days count", side="left")
    S.callout((6.2, 0.4, z0 + .2), 20, -70, "B", "Implant design", "four boxes you type", side="above")
    S.callout((7.4, 2.9, zt + .45), -70, 80, "C", "Compression box", "one box, two checks", state="focus", side="below")
    S.callout((xs[2] + .45, 1.4, z0 + hs[2]), 10, -60, "D", "Five design checks", "heat, yield, data, safety, margin", side="above")
    S.callout((19.3, 2.0, z0 + 1.8), 40, -50, "E", "Checklist", "boxes to change", side="above", phone=False)
    S.callout((22.0, 1.9, z0 + 1.4), 30, -10, "F", "Real lab reports", "outside the tool; a gap", state="notrun", side="right")
    return S


class Plan(Scene):
    """A flat, straight-on view (no isometric tilt), for a still of the trade-off board on the product screen."""

    def Q(self, x, y, z):
        return (x * self.k, (y - z) * self.k)


def _wob(pts, amp=.05):
    """Hand-drawn wobble: nudge each corner a little, the same way every time."""
    return [(x + amp * math.sin(3.1 * i + x), y + amp * math.cos(2.3 * i + y), z) for i, (x, y, z) in enumerate(pts)]


def the_board():
    """The trade-off board as the product screen draws it after a run: five bars, each against its own dashed limit.
    Compression is pressed, so the two rows it feeds (heat and data rate) carry a dot. The data rate bar runs past
    its limit, and that part is hatched. Example numbers only."""
    S = Plan(22, gp=False)
    W = 12.0
    # (fill as a share of the scale, limit as a share of the scale, kind, fed by compression)
    rows = [(.05, .5, "max", True),     # heat: 0.2 of 4 °C, limit 2.0
            (.70, .55, "min", False),   # chip yield: 70 of 100%, limit 55
            (.75, .5, "max", True),     # data rate: 6.0 of 8 Mbps, limit 4.0
            (.90, .85, "min", False),   # trial safety: 90 of 100%, limit 85
            (.75, .65, "min", False)]   # margin: 75 of 100%, limit 65
    gap, th = 1.2, .5

    # the pressed box name above the bars
    S.sub("pressed box")
    S.flat(_wob([(-3.4, -1.9, 0), (-.4, -1.9, 0), (-.4, -1.0, 0), (-3.4, -1.0, 0)]), "fd e")
    S.path(_wob([(-1.9, -1.0, 0), (-1.9, 4.0 * gap - .15 + th / 2, 0)], .03), "ln")
    for i, (v, lim, kind, fed) in enumerate(rows):
        y = i * gap
        S.sub("bars")
        box = _wob([(0, y, 0), (W, y, 0), (W, y + th, 0), (0, y + th, 0)])
        S.flat(_wob([(0, y, 0), (W * v, y, 0), (W * v, y + th, 0), (0, y + th, 0)], .03), "fl e")
        S.path(box + [box[0]], "ln")
        if kind == "max" and v > lim:
            S.flat([(W * lim, y, 0), (W * v, y, 0), (W * v, y + th, 0), (W * lim, y + th, 0)], "side-h")
        S.line((W * lim, y - .3, 0), (W * lim, y + th + .3, 0), "ghost")
        if fed:
            S.sub("marked rows")
            S.line((-1.9, y + th / 2, 0), (-.5, y + th / 2, 0), "ln")
            S.disc("z", (-.5, y + th / 2), .2, 0, "dot")

    S.callout((-1.9, -1.9, 0), 0, -40, "1", "Compression", "pressed", side="above")
    S.callout((W * .75, 0, 0), 70, -75, "2", "Heat, marked", "1.8 °C of room", side="above")
    S.callout((W * .62, 2 * gap + th, 0), 10, 70, "3", "Data rate, marked", "past the limit, hatched", side="below")
    S.callout((W * .85, 3 * gap - .3, 0), 70, -15, "4", "Dashed limit", "one for each bar", side="right")
    return S


BOARD_TITLE = ("A still of the trade-off board: five bars, each against its own dashed limit. Compression is pressed, so "
               "the heat and data rate rows are marked. The data rate bar runs past its limit, hatched.")
BOARD_CAPTION = ("Five bars, one per design check. Pressing Compression marks heat and data rate. "
                 "Example numbers only, not a real run.")

TITLE = ("One box feeds two checks in NeuroScale Bench: the compression box in an implant design is linked by two tubes "
         "to the heat check and the data rate check, among five design checks")
CAPTION = ("C, the compression box, feeds two of the five checks in D: heat and data rate. "
           "Change it and both move. F is a gap.")

if __name__ == "__main__":
    if sys.argv[1:] == ["board"]:
        print(the_board().figure(BOARD_TITLE, "Teaching picture", 2, BOARD_CAPTION, loupe=False, first=False))
        sys.exit()
    print(one_box_two_checks().figure(TITLE, "Teaching picture", 1, CAPTION))
