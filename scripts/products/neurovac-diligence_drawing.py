"""NeuroVAC Diligence Desk signature drawing: the runway ruler. One startup's cash and grants laid out along a ruler
of months, drawing down block by block, against the 18-month floor and the assumed FDA go-ahead at month 20.
Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the three months to spare after the go-ahead. That is the gap the runway check asks the cash to cover.
Comparison with other startups is not built yet, so it is drawn as a ghost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

M = .6      # drawing units per month on the ruler
X0 = 2.4    # where month 0 sits


def mx(month):
    return X0 + month * M


def runway_ruler():
    S = Scene(12, gp=False)
    S.slab(-1.2, -2.2, 24.4, 6.8, .5, grid=1.5)
    z0 = .5

    # A: the startup's cash and grants: a tall stack, with grants as a lighter layer on top
    S.sub("cash and grants")
    S.shadow(0, 1.0, 1.6, 1.6, .7, .7)
    S.box(0, 1.0, z0, 1.6, 1.6, 2.6, key=1)
    S.box(.15, 1.15, z0 + 2.6, 1.3, 1.3, .7, key=1.1)

    # B: the runway: the same cash, drawn down block by block until it runs out (one block is 2.5 months)
    S.sub("runway")
    n = 10
    for i in range(n):
        x = X0 + i * 1.5
        h = 2.6 * (1 - i / n) + .14
        S.box(x, 1.2, z0, 1.1, 1.2, h, key=2 + i * .01)

    # the ruler of months along the front edge: a tick every 3 months, a long tick every 12
    S.sub("ruler")
    S.line((mx(0), 3.2, z0), (mx(28), 3.2, z0), "ln", key=3)
    for mth in range(0, 29, 3):
        ln = .6 if mth % 12 == 0 else .3
        S.line((mx(mth), 3.2, z0), (mx(mth), 3.2 + ln, z0), "ln", key=3.1)

    # C: the 18-month floor: a gate across the runway
    S.sub("18-month floor")
    gx = mx(18)
    S.box(gx, .8, z0, .16, .16, 3.0, key=4)
    S.box(gx, 2.7, z0, .16, .16, 3.0, key=4.1)
    S.box(gx, .8, z0 + 3.0, .16, 2.06, .16, key=4.2)

    # D: the assumed FDA go-ahead at month 20: a flag on a pole, standing on the ruler
    S.sub("assumed go-ahead")
    fx = mx(20)
    S.box(fx, 3.14, z0, .12, .12, 3.0, key=5)
    S.flat([(fx + .12, 3.26, z0 + 3.0), (fx + 2.1, 3.26, z0 + 2.45), (fx + .12, 3.26, z0 + 1.9)], "fd e", key=5.1)

    # E: three months to spare after the go-ahead (the one part in focus)
    S.sub("three months to spare")
    S.box(fx + .14, 2.85, z0, 3 * M * 1.0 - .14, .7, .14, cls="focus", key=6)
    S.halo((fx + 3 * M / 2, 3.2, z0 + .02), 1.4)

    # F: the hospital payment check, behind the runway: your device price against fixed costs
    S.sub("hospital check")
    S.shadow(17.6, -1.6, 1.4, 1.4, .6, .6)
    S.box(17.6, -1.6, z0, 1.4, 1.4, 1.1, key=7)
    S.box(17.9, -1.3, z0 + 1.1, .8, .8, .3, key=7.1)

    # G: 500 simulated runs, shown but not counted: a stack of thin layers
    S.sub("simulation")
    for i in range(5):
        S.box(20.4, -1.6, z0 + i * .2, 1.2, 1.2, .16, key=8 + i * .01)

    # H: comparison with other startups is not built: a ghost box, never a solid part
    S.sub(None)
    S.ghost(20.0, 1.2, z0, 2.0, 2.0, 1.4, key=9)

    S.callout((.8, 1.8, z0 + 3.3), -50, -10, "A", "Cash and grants", "your numbers", side="left")
    S.callout((X0 + 3.55, 1.8, z0 + 2.2), 10, -90, "B", "Runway", "cash spent month by month", side="above", phone=False)
    S.callout((gx, 1.8, z0 + 3.16), 70, -100, "C", "18-month floor", "the cash summary gate", side="above")
    S.callout((fx + .8, 3.26, z0 + 2.6), -110, 20, "D", "FDA go-ahead", "assumed at month 20", side="left")
    S.callout((fx + 1.0, 3.2, z0 + .14), -50, 60, "E", "Three months to spare", "the cash must cover these", state="focus", side="below")
    S.callout((18.3, -.9, z0 + 1.4), 40, -30, "F", "Hospital payment check", "your price, fixed costs", side="above", phone=False)
    S.callout((21.0, -1.0, z0 + 1.0), 40, -20, "G", "500 simulated runs", "shown, not counted", side="right", phone=False)
    S.callout((21.0, 2.2, z0 + 1.4), 40, 40, "H", "Compare with other startups", "not built yet; a gap", state="notrun", side="right")
    return S


TITLE = ("The runway ruler: a startup's cash and grants drawn down along a ruler of months, past an 18-month floor, "
         "to an assumed FDA go-ahead and three months to spare. Comparison with other startups is a gap")
CAPTION = ("A runs out along B. The cash summary must pass C. The runway check needs the cash to last past D and through E, "
           "which is in colour. It also needs grants to be at least 20% of cash plus grants. D is a fixed guess. F mixes your price with fixed costs and insurer figures. G is shown only. H is a gap.")

if __name__ == "__main__":
    print(runway_ruler().figure(TITLE, "Teaching picture", 1, CAPTION))
