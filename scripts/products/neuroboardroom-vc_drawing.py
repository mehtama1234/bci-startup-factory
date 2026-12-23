"""NeuroBoardroom signature drawing: the cash staircase and the FDA flag.
Built with the house drawkit (scripts/house_drawkit, MIT). One idea only this tool has: lay the months of cash
against the month of the next FDA (Food and Drug Administration) step, and look at what is left after the flag.
Cash drains as a staircase, one step for every two months, on the made-up safe example ($29.5M, $0.95M a month).
The product screen's strip "Move the spend, watch the flag" draws the same blocks, post and pennant in the same
three-face style, so the staircase reads as one drawing across both pages.
The one rust part is the spare months after the flag. The picture is about cash only: the memo about your own
device is not built, and that gap is stated in the page's "not built yet" list, not drawn here."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

U = .55            # drawing units per month
CASH = 29.5        # $ million, safe example: 22.0 + 7.5
BURN = .95         # $ million a month
FDA = 20           # months to the next FDA step (typed)
RUNWAY = CASH / BURN   # 31.05 months, shown as 31.1
TALL = 3.2         # block height for full cash


def staircase():
    S = Scene(12, gp=False)
    S.slab(-1.4, -.6, 23.6, 5.4, .5, grid=1.1)
    z0 = .5
    y0, y1 = 1.6, 2.8

    # the month rail, with a tick every six months
    S.sub("month rail")
    S.box(0, y0 - .25, z0, 36 * U, (y1 - y0) + .5, .12, key=0)
    for m in range(0, 37, 6):
        S.line((m * U, y1 + .25, z0 + .121), (m * U, y1 + .7, z0 + .121), "ln", key=.5)

    # cash on hand: one block for every two months, each lower as the money drains
    def block(m, cls=""):
        start = CASH - BURN * m
        w = min(2, RUNWAY - m) * U - .1
        h = max(.06, start / CASH * TALL)
        S.box(m * U + .05, y0, z0 + .12, w, y1 - y0, h, cls=cls, key=1 + m * .01)

    S.sub("cash before the FDA step")
    for m in range(0, FDA, 2):
        block(m)

    # the spare months after the flag: the one part in focus
    S.sub("spare months after the FDA step")
    for m in range(FDA, int(RUNWAY) + 1, 2):
        block(m, "focus")
    S.halo(((FDA + RUNWAY) / 2 * U, (y0 + y1) / 2, z0 + .02), 3.4)

    # the 18-month line: one of the four warning rules
    S.sub("18 month line")
    S.line((18 * U, y0 - .6, z0 + .13), (18 * U, y1 + 1.2, z0 + .13), "dash", key=40)

    # the FDA flag: a post at the typed month and a small pennant
    S.sub("FDA flag")
    fx, fy = FDA * U, y1 + .7
    S.prism((fx, fy, z0 + .12), (fx, fy, z0 + 5.6), {"w": .12, "h": .12}, key=41)
    S.flat([(fx, fy, z0 + 5.6), (fx + 2.0, fy, z0 + 5.1), (fx, fy, z0 + 4.6)], "ft e", key=41.5)

    # the end of the money: a short stop mark where the staircase reaches zero
    S.sub("cash runs out")
    ex = RUNWAY * U
    S.line((ex, y0 - .4, z0 + .13), (ex, y1 + .4, z0 + .13), "ln", key=42)

    S.callout((.6 * U, y0 + .6, z0 + TALL + .1), -40, -40, "A", "$29.5M on hand", "investor money plus grants", side="left")
    S.callout((5 * U, y1, z0 + .3), -60, 70, "B", "$0.95M a month", "each step is two months", side="below", phone=False)
    S.callout((fx, fy, z0 + 5.6), 20, -40, "C", "Next FDA step", "month 20, the date you type", side="above")
    S.callout(((FDA + 4) * U, y0 + .6, z0 + .9), 70, -60, "D", "11.1 spare months", "cash left after the flag", state="focus", side="above")
    S.callout((18 * U, y1 + 1.2, z0 + .13), -20, 75, "E", "18-month line", "one of four warning rules", side="below", phone=False)
    return S


TITLE = ("The made-up safe example as a cash staircase: $29.5M drains at $0.95M a month, past a flag at month 20, "
         "leaving 11.1 spare months before the money runs out")
CAPTION = ("Made-up safe example. Cash drops one step every two months. The screen draws the same staircase from your "
           "numbers. D is in colour: the months left after the FDA flag.")

if __name__ == "__main__":
    print(staircase().figure(TITLE, "Teaching picture", 1, CAPTION))
