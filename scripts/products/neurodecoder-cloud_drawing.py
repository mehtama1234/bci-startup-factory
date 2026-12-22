"""NeuroDecoder Cloud signature drawing: the slow end of the log.
Twenty thin bars stand in a row on a drafting slab, one per trial of the example log, sorted by delay. A dashed line
stands at the 40 ms draft limit. The check reads one trial for delay: the 19th of 20, the trial that 95 in 100 stay
under. The 20th bar, the slowest trial, is clearly taller and does not decide. Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: that 19th bar.
A study in people has not been done, so it is drawn as a ghost (a gap, not a part). Example numbers only."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

Z0 = .5            # top of the slab
UNIT = .17         # drawing units per millisecond of delay
LIMIT_MS = 40.0    # the draft limit for the slow-end delay
STEP, BAR = .62, .38


def example_delays():
    """The delays of the 20-trial example log on the product screen, sorted (14.5 to 26.1 ms).
    TR-20 is the one clearly slow trial (26.1 ms); the 19th of 20, the trial the check reads, stays at 21.1 ms."""
    return sorted(26.1 if i == 20 else round(14.5 + (i % 7) * 1.1, 1) for i in range(1, 21))


def slow_end():
    S = Scene(12, gp=False)
    S.slab(-1.4, -1.0, 24.6, 5.2, .5, grid=1.6)
    y = 1.2
    x0 = 4.4
    lat = example_delays()
    cut = min(len(lat) - 1, int(.95 * (len(lat) - 1)))   # the same rule the server uses: the 19th of 20

    # A: the trial log, a short stack of ruled sheets
    S.sub("trial log")
    S.shadow(0, .6, 3.0, 3.0, .7, .7)
    for k in range(3):
        S.box(0 + k * .12, .6 + k * .12, Z0 + k * .14, 2.8, 2.8, .12, key=k * .1)
    top = Z0 + .42 + .001
    for i in range(5):
        yy = 1.1 + i * .45
        S.line((.6, yy, top), (2.7, yy, top), "ln", key=.5)
    S.line((3.2, y + .2, Z0 + .3), (x0 - .2, y + .2, Z0 + .3), "dash", key=.8)

    # B: twenty bars, one per trial, sorted by delay; the 19th is the one the check reads
    for i, ms in enumerate(lat):
        x = x0 + i * STEP
        if i == cut:
            S.sub("slow-end trial")
            S.box(x, y, Z0, BAR, BAR, ms * UNIT, cls="focus", key=10 + i)
            S.halo((x + BAR / 2, y + BAR / 2, Z0 + .02), .8)
        else:
            S.sub("sorted trials")
            S.box(x, y, Z0, BAR, BAR, ms * UNIT, key=10 + i)

    # C: the draft limit, a dashed line held up by two thin posts at the ends of the row
    S.sub("draft limit")
    xe = x0 + (len(lat) - 1) * STEP + BAR
    hz = Z0 + LIMIT_MS * UNIT
    S.box(x0 - .35, y + .1, Z0, .08, .08, LIMIT_MS * UNIT, key=9)
    S.box(xe + .27, y + .1, Z0, .08, .08, LIMIT_MS * UNIT, key=40)
    S.line((x0 - .31, y + .14, hz), (xe + .31, y + .14, hz), "dash", key=41)

    # D: four simulated checks, small blocks after the row; two use only fixed numbers
    S.sub("simulated checks")
    S.line((xe + .6, y + .2, Z0 + .3), (17.6, y + .2, Z0 + .3), "dash", key=42)
    S.shadow(17.6, .4, 2.4, 2.4, .6, .6)
    for i in range(2):
        for j in range(2):
            S.box(17.6 + i * 1.25, .4 + j * 1.25, Z0, 1.05, 1.05, .8 - .2 * (i + j), key=43 + i + j * .1)

    # F: a study in people has not been done: a ghost box, never a solid part
    S.sub("study in people")
    S.line((20.2, y + .2, Z0 + .3), (20.8, y + .2, Z0 + .3), "dash", key=46)
    S.ghost(20.8, .5, Z0, 2.0, 2.0, 1.4, key=47)

    xc = x0 + cut * STEP + BAR / 2
    S.callout((1.4, 1.6, Z0 + .45), -45, 45, "A", "Trial log", "one trial per row", side="left")
    S.callout((x0 + 4 * STEP, y, Z0 + lat[4] * UNIT), -60, 80, "B", "Trials, sorted by delay", "fastest 14.5 ms", side="below")
    S.callout((xc, y, Z0 + lat[cut] * UNIT), 40, -40, "C", "Slow-end trial", "19th of 20: 21.1 ms", state="focus", side="above")
    S.callout((x0 + 2 * STEP, y + .14, hz), -70, 0, "D", "Draft limit", "40 ms; the team's choice", side="left")
    S.callout((18.6, 1.4, Z0 + .8), 30, 85, "E", "Simulated checks", "two use only fixed numbers", side="below")
    S.callout((21.8, 1.5, Z0 + 1.4), 35, -70, "F", "Study in people", "not done; a gap", state="notrun", side="right")
    return S


TITLE = ("The slow end of a decoder trial log: twenty trials sorted by delay, the 19th trial that the check reads, "
         "a dashed 40 ms draft limit, simulated checks and a study in people not yet done")
CAPTION = ("Bar heights follow the example log's delays. C is in colour: the check reads that one trial, not the average. "
           "The last bar, the slowest trial at 26.1 ms, does not decide. F is a gap.")

if __name__ == "__main__":
    print(slow_end().figure(TITLE, "Teaching picture", 1, CAPTION))
