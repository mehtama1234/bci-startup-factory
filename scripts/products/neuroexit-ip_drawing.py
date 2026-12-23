"""NeuroExit signature drawing: the year ruler. A founder's own first public showing plants a flag at day 0.
From that day the US gives about 365 days to file; Europe and many other countries give no general grace period.
The one rust part is the stretch of the US window still left on an example date (240 days in, about 125 left):
the only number that changes with the founder's own date. Other people's earlier papers are not searched, so they
are a ghost. Built with the house drawkit (scripts/house_drawkit, MIT)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

DAY = 18.0 / 365   # drawing units per day: the US ruler is 18 units long
USED = 240         # example: days since the first public showing


def year_ruler():
    S = Scene(12, gp=False)
    S.slab(-3.0, -3.2, 24.0, 8.6, .5, grid=1.5)
    z0 = .5
    xt = USED * DAY   # today, on the ruler

    # The US ruler: a long, low bar from the showing (day 0) to day 365, with a tick for each month
    S.sub("US ruler")
    S.shadow(0, 0, 18.0, 1.8, .6, .6)
    S.box(0, 0, z0, 18.0, 1.8, .3, key=1)
    top = z0 + .301
    for m in range(1, 12):
        x = m * 18.0 / 12
        S.line((x, 0, top), (x, .3 if m % 3 else .5, top), "ln", key=1.5)

    # A: the flag: the founder's own first public showing (a talk, paper, poster, demo or web page) starts the clock
    S.sub("first public showing")
    S.box(-.2, .75, z0, .4, .4, 3.4, key=2)
    S.box(.2, .82, z0 + 2.3, 2.2, .26, 1.0, key=2.1)

    # B: days already used, as a plain raised strip
    S.sub("days used")
    S.box(0, .6, top, xt, 1.0, .3, key=3)

    # C: the days still left in the US window (the one part in focus)
    S.sub("days left")
    S.box(xt, .6, top, 18.0 - xt, 1.0, .3, cls="focus", key=4)
    S.halo((xt + (18.0 - xt) / 2, 1.1, top), 3.8)

    # D: today's pin, on the example date
    S.sub("today")
    S.box(xt - .1, 1.0, top + .3, .2, .2, 1.8, key=5)

    # E: day 365, where the US window likely closes: an upright end stop
    S.sub("day 365")
    S.box(18.0, -.1, z0, .5, 2.0, 1.6, key=6)

    # F: Europe and many other countries: a second, short bar that stops at the flag (no general grace period)
    S.sub("Europe")
    S.box(-2.2, 2.4, z0, 2.2, .8, .2, key=0.5)
    S.box(-.15, 2.2, z0, .3, 1.2, 1.2, key=0.6)
    S.line((0.3, 2.8, z0 + .05), (4.0, 2.8, z0 + .05), "dash", key=0.7)

    # G: other people's earlier papers and patents: not searched, so a ghost behind the ruler
    S.ghost(4.0, -2.6, z0, 2.4, 1.4, 1.0, key=0.2)

    S.callout((1.3, .95, z0 + 3.0), -40, -40, "A", "Your first public showing", "day 0: the clock starts", side="above")
    S.callout((xt * .5, 1.1, top + .3), -90, 60, "B", "Days used", "240 in this example", side="below", phone=False)
    S.callout((xt + (18.0 - xt) / 2, 1.1, top + .3), 40, -70, "C", "Days left in the US window", "about 125 in this example", state="focus", side="above")
    S.callout((xt, 1.6, top + .6), 10, 95, "D", "Today", "on the example date", side="below", phone=False)
    S.callout((18.25, .9, z0 + 1.6), 40, -30, "E", "Day 365", "US window likely closes", side="right")
    S.callout((-.9, 2.8, z0 + .2), -40, 50, "F", "Europe and many others", "no general grace period", side="left")
    S.callout((5.2, -1.9, z0 + 1.0), 30, -50, "G", "Other people's earlier papers", "not searched", state="notrun", side="right", phone=False)
    return S


def screen_ruler():
    """FIG. 2: a crop of the product screen's ruler. One scale for the drawing and the slider: day 0 to day 450.
    The slider runs right under the ruler, so its knob sits straight below the pin. All ink: the page's one rust
    part stays in FIG. 1."""
    S = Scene(12, gp=False)
    S.slab(-1.6, -1.4, 23.2, 6.2, .4, grid=2.0)
    z0 = .4
    L = 20.0                 # the drawn scale: day 0 to day 450
    x365 = L * 365 / 450
    xt = L * USED / 450      # today, on the example date

    S.sub("screen ruler")
    S.shadow(0, 0, x365, 1.2, .5, .5)
    S.box(0, 0, z0, x365, 1.2, .25, key=1)
    top = z0 + .251
    S.box(0, .3, top, xt, .6, .2, key=2)
    S.sub("flag")
    S.box(-.15, .45, z0, .3, .3, 2.6, key=3)
    S.box(.15, .5, z0 + 1.8, 1.6, .2, .8, key=3.1)
    S.sub("day 365")
    S.box(x365, -.1, z0, .4, 1.4, 1.3, key=4)
    S.sub("past the end stop")
    S.ghost(x365 + .4, .1, z0, L - x365 - .4, 1.0, .2, key=0.5, floor=False)
    S.sub("pin")
    S.box(xt - .08, .55, top + .2, .16, .16, 1.5, key=5)

    # the slider: a thin track on the same scale, with its knob straight below the pin
    S.sub("slider")
    S.box(0, 3.0, z0, L, .3, .1, key=6)
    S.box(xt - .3, 2.85, z0, .6, .6, .5, key=7)
    S.line((xt, 2.6, z0 + .05), (xt, 1.4, z0 + .05), "dash", key=6.5)

    S.callout((.9, .6, z0 + 2.6), -40, -40, "1", "The flag", "your first public showing", side="above")
    S.callout((xt, .65, top + 1.7), 30, -60, "2", "Today's pin", "moves as you drag", side="above")
    S.callout((x365 + .2, .6, z0 + 1.3), 40, -30, "3", "Day 365", "the end stop", side="right")
    S.callout((xt, 3.15, z0 + .5), -60, 60, "4", "The slider", "same scale: day 0 to 450", side="below")
    S.callout((x365 + 1.6, .6, z0 + .2), 50, 40, "5", "Past day 365", "drawn hatched", side="right", phone=False)
    return S


SCREEN_TITLE = ("The product screen's year ruler: a flag at day 0, an end stop at day 365, and today's pin. The slider "
                "under it uses the same scale, day 0 to day 450, so its knob sits below the pin.")
SCREEN_CAPTION = ("A crop of the product screen, on the example date. The slider and the ruler share one scale. The "
                  "screen draws the days left in colour; here they stay ink, so FIG. 1 keeps the page's one colour mark.")

TITLE = ("The year ruler: your own first public showing starts a 365-day US clock. In this example 240 days are used "
         "and about 125 are left. Europe gives no general grace period. Other people's papers are not searched.")
CAPTION = ("One example date, not a real case. C is in colour because the days left are the only number that changes "
           "with your own date. Other people's papers (G) are not searched.")

if __name__ == "__main__":
    which = sys.argv[1:] or ["1", "2"]
    if "1" in which:
        print(year_ruler().figure(TITLE, "Teaching picture", 1, CAPTION))
    if "2" in which:
        print(screen_ruler().figure(SCREEN_TITLE, "Teaching picture", 2, SCREEN_CAPTION, first=False))
