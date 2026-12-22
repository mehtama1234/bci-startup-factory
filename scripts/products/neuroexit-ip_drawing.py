"""NeuroExit signature drawing: the year ruler. A founder's own first public showing plants a flag at day 0.
From that day the US gives about 365 days to file; Europe and most other countries give no general grace period.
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

    # F: Europe and most other countries: a second, short bar that stops at the flag (no general grace period)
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
    S.callout((-.9, 2.8, z0 + .2), -40, 50, "F", "Europe and most others", "no general grace period", side="left")
    S.callout((5.2, -1.9, z0 + 1.0), 30, -50, "G", "Other people's earlier papers", "not searched", state="notrun", side="right", phone=False)
    return S


TITLE = ("The year ruler: your own first public showing starts a 365-day US clock. In this example 240 days are used "
         "and about 125 are left. Europe gives no general grace period. Other people's papers are not searched.")
CAPTION = ("One example date, not a real case. C is in colour because the days left are the only number that changes "
           "with your own date. Other people's papers (G) are not searched.")

if __name__ == "__main__":
    print(year_ruler().figure(TITLE, "Teaching picture", 1, CAPTION))
