"""NeuroSterile Bench signature drawing: the two clocks one implant must outlast.
The shelf clock: a sealed pouch waits on a shelf for months, and must stay sterile for 12 months or more. Five more
sterilization values are fixed examples, drawn as a check block. The body clock: a rechargeable cell spends years in
the body, drawn as year bars that step down towards a dashed 78% line. Both clocks feed one verdict, which is the one
rust part. The verdict is saved with a fingerprint code. Real lab tests are never run by the prototype, so they are a
ghost (a gap, not a part). Built with the house drawkit (scripts/house_drawkit, MIT)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def two_clocks():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 22.4, 7.6, .5, grid=1.5)
    z0 = .5

    # A: the shelf clock: a shelf on two legs, a sealed peel pouch lying on it, month ticks along its front edge
    S.sub("shelf and sealed pouch")
    S.shadow(0, .4, 4.2, 1.8, .7, .7)
    S.box(.2, .6, z0, .25, .25, 1.3, key=0)
    S.box(3.75, .6, z0, .25, .25, 1.3, key=0.1)
    S.box(.2, 1.75, z0, .25, .25, 1.3, key=0.05)
    S.box(3.75, 1.75, z0, .25, .25, 1.3, key=0.15)
    S.box(0, .4, z0 + 1.3, 4.2, 1.8, .2, key=1)
    top = z0 + 1.5
    S.box(.6, .75, top, 2.9, 1.1, .1, key=1.5)
    pz = top + .1
    S.path([(3.0, .75, pz), (3.3, 1.3, pz), (3.0, 1.85, pz)], "ln", key=1.6)
    S.line((.9, 1.05, pz), (2.6, 1.05, pz), "ln", key=1.61)
    S.line((.9, 1.3, pz), (2.2, 1.3, pz), "ln", key=1.62)
    for k in range(12):
        x = .3 + k * .33
        S.line((x, .4, z0 + 1.5), (x, .4, z0 + 1.38 if k % 3 else z0 + 1.32), "ln", key=1.7)

    S.line((4.2, 1.3, z0 + .5), (5.6, 1.0, z0 + .5), "ln", key=2.5)

    # B: the sterilization limits: one block, six slots; five run today (four read our fixed example values),
    # and the radiation limit is not run yet
    S.sub("sterilization limits")
    S.shadow(5.6, 0, 2.8, 1.7, .7, .7)
    S.box(5.6, 0, z0, 2.8, 1.7, .9, key=3)
    for k in range(6):
        S.line((5.85 + k * .45, 1.7, z0 + .25), (5.85 + k * .45, 1.7, z0 + .65), "ln", key=3.5)

    # C: the body clock: a rechargeable cell, then one bar per stretch of years, stepping down towards a dashed 78% line
    S.sub("cell and year bars")
    S.shadow(.4, 3.4, 3.2, 1.2, .7, .7)
    S.cyl("x", (4.0, z0 + .55), .55, .4, 3.4, key=4)
    S.cyl("x", (4.0, z0 + .55), .22, 3.4, 3.7, key=4.1)
    S.line((3.7, 4.0, z0 + .55), (4.6, 4.0, z0 + .4), "ln", key=4.2)
    hs = [1.8, 1.66, 1.54, 1.44, 1.36, 1.3]
    for k, h in enumerate(hs):
        S.box(4.7 + k * .6, 3.65, z0, .3, .4, h, key=4.3 + k * .01)
    lz = z0 + 1.15
    S.line((4.5, 3.65, lz), (8.3, 3.65, lz), "dash", key=4.9)

    S.line((8.4, .9, z0 + .4), (10.2, 2.3, z0 + .4), "ln", key=4.8)
    S.line((8.0, 3.85, z0 + .4), (10.2, 2.3, z0 + .4), "ln", key=4.85)

    # D: the verdict (the one part in focus): both clocks must pass, or the plan needs work
    S.sub("verdict")
    S.box(10.2, 1.6, z0, 1.4, 1.4, .5, key=5)
    S.box(10.35, 1.75, z0 + .5, 1.1, 1.1, .5, cls="focus", key=6)
    S.halo((10.9, 2.3, z0 + .02), 1.5)

    # E: the saved record with its fingerprint code: a short stack of sheets
    S.sub("saved record")
    S.line((11.6, 2.3, z0 + .4), (13.6, 2.3, z0 + .4), "ln", key=6.5)
    for k in range(3):
        S.box(13.6, 1.4, z0 + k * .25, 2.2, 1.8, .2, key=7 + k * .1)

    # F: real lab sterility and battery aging tests: still required, never run by the prototype, so a ghost
    S.ghost(17.4, 1.4, z0, 2.4, 1.8, 1.0, key=8)
    S.line((15.8, 2.3, z0 + .4), (17.4, 2.3, z0 + .4), "dash", key=7.9)

    S.callout((1.8, 1.3, pz), -40, -14, "A", "Shelf clock", "sealed pouch; your months", side="left")
    S.callout((7.0, 0, z0 + .9), 30, -78, "B", "Sterilization limits", "up to five run; radiation not run yet", side="above")
    S.callout((6.0, 3.85, z0 + 1.3), 40, 70, "C", "Body clock", "capacity, year by year, to 78%", side="below")
    S.callout((10.9, 2.3, z0 + 1.0), 90, -40, "D", "One verdict", "both clocks must pass", state="focus", side="above")
    S.callout((14.7, 2.3, z0 + .7), 30, 78, "E", "Saved record", "with a fingerprint code", side="below")
    S.callout((18.6, 2.3, z0 + 1.0), 40, -40, "F", "Real lab tests", "not run here; a gap", state="notrun", side="right")
    return S


class Plan(Scene):
    """A flat, straight-on view (no isometric tilt), for a still of the screen's timeline."""

    def Q(self, x, y, z):
        return (x * self.k, (y - z) * self.k)


# The screen's starting plan (gas, 24 months on the shelf, 10 years in the body, 5 recharges a week), as the demo
# server's /api/sterile/verify reply gives it. Copied from one run of the server, not recomputed here.
SHELF_MONTHS = 24
YEARLY = [98.37, 96.74, 95.11, 93.48, 91.85, 90.22, 88.59, 86.96, 85.33, 83.7]


def screen_timeline():
    """The two-clock timeline as the product screen draws it: shelf months as one pouch bar, then one bar per body year."""
    S = Plan(22, gp=False)
    W, base, tall = 14.0, 5.0, 4.0
    months = list(range(0, SHELF_MONTHS, 3)) + [SHELF_MONTHS]
    n = len(months) + len(YEARLY) - 1
    xs = lambda i: W * i / n
    y_of = lambda p: base - tall * max(0.0, p - 40) / 60
    x_imp = xs(len(months) - 1)

    S.sub("shelf stretch")
    S.flat([(0, base - 1.0, 0), (x_imp, base - 1.0, 0), (x_imp, base, 0), (0, base, 0)], "ft e")
    x12 = xs(months.index(12))
    S.line((x12, base - 1.6, 0), (x12, base, 0), "dash")
    for i in range(len(months)):
        S.line((xs(i), base, 0), (xs(i), base + .25, 0), "ln")

    S.sub("body stretch")
    bw = .36
    for k, p in enumerate(YEARLY):
        x = xs(len(months) + k)
        S.flat([(x - bw / 2, y_of(p), 0), (x + bw / 2, y_of(p), 0), (x + bw / 2, base, 0), (x - bw / 2, base, 0)], "ft e")
    S.line((x_imp, y_of(78), 0), (W, y_of(78), 0), "dash")
    S.line((x_imp, base - 2.2, 0), (x_imp, base + .3, 0), "ln")
    S.line((0, base, 0), (W, base, 0), "ln")

    S.sub("marker")
    m = xs(len(months) + 5)
    S.line((m, base - 4.3, 0), (m, base, 0), "ln")
    S.flat([(m - .32, base + .55, 0), (m + .32, base + .55, 0), (m, base, 0)], "dot")

    S.callout((xs(2), base - 1.0, 0), 0, -40, "1", "Shelf stretch, in months", "24 typed; dashed line at 12", side="above")
    S.callout((m, base - 4.3, 0), 0, -14, "2", "Marker at year 6", "holds 90.22%, 12.2 points above 78%", side="above")
    S.callout((W, y_of(78), 0), 0, 82, "3", "Dashed 78% line", "year 10 ends at 83.7%", side="below")
    return S


TL_TITLE = ("A still of the check screen's two-clock timeline for its starting plan: a 24-month shelf stretch with a "
            "dashed 12-month line, then ten year bars stepping down above a dashed 78% line, with the marker at year 6")
TL_CAPTION = ("A still of the check screen's timeline for its starting plan: gas, 24 shelf months, 10 body years. "
              "The numbers come from the model, not tests.")

TITLE = ("The two clocks NeuroSterile Bench checks: a sealed pouch's months on a shelf and a battery's years in the "
         "body, feeding one verdict, a saved record, and real lab tests that the prototype does not run")
CAPTION = "A and C are the two clocks. D is in colour because both must pass. F is a gap."

if __name__ == "__main__":
    if sys.argv[1:] == ["timeline"]:
        print(screen_timeline().figure(TL_TITLE, "Teaching picture", 2, TL_CAPTION, loupe=False, first=False))
    else:
        print(two_clocks().figure(TITLE, "Teaching picture", 1, CAPTION))
