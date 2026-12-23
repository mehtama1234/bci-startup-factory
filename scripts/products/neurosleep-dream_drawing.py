"""NeuroSleep signature drawing: two bars that the treated number must pass under.
The published success rule for a tongue-nerve sleep apnea implant asks two things of the breathing number with the
stimulator on: it must be half the number before or less, and it must be under 20 an hour. So the number has two bars to
pass under, like a limbo bar, and the lower bar is the one that counts. The before column sets the height of the
halfway bar; the 20 bar never moves. Heights use the screen's example numbers (34 before, 9.5 with the stimulator on).
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the number with the stimulator on.
Real overnight sleep study recordings are never connected, so they are drawn as a ghost (a gap, not a part).
FIG. 3 is a flat still of the check screen's two-bar board at the same example numbers, drawn in ink only (no rust,
because the page's one rust part is in FIG. 1). It uses the screen's own scale: the top of the chart is the larger
number times 1.08.
FIG. 2 sets the page's three worked cases (34, 40 and 60 before) side by side on one scale, in ink only, so the reader
sees the 20 bar stay put while the halfway bar rises."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

H = .2               # drawing height per breathing event an hour
BEFORE, WITH = 34.0, 9.5
HALF, CEIL = BEFORE / 2, 20.0


def two_bars():
    S = Scene(12, gp=False)
    S.slab(-1.4, -.6, 14.4, 5.4, .5, grid=1.5)
    z0 = .5

    # A: the breathing number before treatment, a tall column
    S.sub("before")
    S.shadow(0, 1.0, 1.6, 1.6, .7, .7)
    S.box(0, 1.0, z0, 1.6, 1.6, BEFORE * H, key=3)
    # a tick at half its height: where the halfway bar comes from
    S.line((1.601, 1.0, z0 + HALF * H), (1.601, 2.6, z0 + HALF * H), "ln", key=3.1)

    # the dashed line that carries half of the before number across to the halfway bar
    S.sub("halfway bar")
    S.line((1.6, 2.6, z0 + HALF * H), (4.4, 3.2, z0 + HALF * H), "dash", key=9.5)

    # C: the 20 bar, behind: two posts and a crossbar at 20 an hour. It never moves.
    S.sub("20 bar")
    for x in (4.4, 7.6):
        S.box(x, .5, z0, .25, .25, CEIL * H + .2, key=2 + x * .01)
    S.box(4.4, .5, z0 + CEIL * H, 3.45, .25, .2, key=2.5)

    # D: the breathing number with the stimulator on, the one part in focus, passing under both bars
    S.sub("with the stimulator on")
    S.shadow(5.2, 1.0, 1.6, 1.6, .7, .7)
    S.box(5.2, 1.0, z0, 1.6, 1.6, WITH * H, cls="focus", key=6)
    S.halo((6.0, 1.8, z0 + .02), 1.6)

    # B: the halfway bar, in front: two posts and a crossbar at half the before number
    S.sub("halfway bar")
    for x in (4.4, 7.6):
        S.box(x, 3.2, z0, .25, .25, HALF * H + .2, key=10 + x * .01)
    S.box(4.4, 3.2, z0 + HALF * H, 3.45, .25, .2, key=10.5)

    # E: real overnight sleep study recordings: never connected, so a ghost box
    S.sub(None)
    S.ghost(9.8, 1.0, z0, 2.2, 1.8, 1.4, key=8)

    S.callout((0.0, 1.8, z0 + BEFORE * H - .4), -40, 10, "A", "Before", "34 an hour", side="left")
    S.callout((6.0, 3.3, z0 + HALF * H + .2), -80, 70, "B", "Halfway bar", "17, half of A", side="below")
    S.callout((7.0, .6, z0 + CEIL * H + .2), 70, -40, "C", "The 20 bar", "fixed, published rule", side="above")
    S.callout((6.8, 1.8, z0 + WITH * H), 60, 10, "D", "Stimulator on", "9.5, under both", state="focus", side="right")
    S.callout((11.0, 2.8, z0 + .7), 30, 50, "E", "Real sleep studies", "not connected", state="notrun", side="below")
    return S


class Flat(Scene):
    """A flat drawing: x to the right, y down, in drawing units. Callouts and the viewBox work as in a Scene."""

    def P(self, x, y, z=0):
        return super().P(x, y, z)

    def Q(self, x, y, z=0):
        return (x, y)


def board_still():
    """The check screen's chart at 34 before and 9.5 with the stimulator on, as the screen draws it."""
    S = Flat(1, gp=False)
    top, base = 20, 190
    ymax = max(BEFORE, WITH, 25) * 1.08
    s = (base - top) / ymax

    def Y(v):
        return base - v * s

    for v in (10, 20, 30):
        S.raw(0, f'<path class="gl" d="M50 {Y(v):.1f}L256 {Y(v):.1f}"/>')
    # the space above the lower bar, over the after column: hatched, not coloured
    S.raw(1, f'<rect class="tex" x="156" y="{top}" width="96" height="{Y(HALF) - top:.1f}"/>')
    S.raw(2, f'<rect class="fl e" x="62" y="{Y(BEFORE):.1f}" width="72" height="{base - Y(BEFORE):.1f}"/>')
    S.raw(3, f'<rect class="ft e" x="168" y="{Y(WITH):.1f}" width="72" height="{base - Y(WITH):.1f}"/>')
    # the 20 bar: solid. The halfway bar: dashed, and drawn heavier because it is the lower one
    S.raw(4, f'<path class="tb tb-o" stroke-width="2" d="M50 {Y(CEIL):.1f}L256 {Y(CEIL):.1f}"/>')
    S.raw(5, f'<path class="tb tb-o" stroke-width="3.4" stroke-dasharray="7 4" d="M98 {Y(HALF):.1f}L256 {Y(HALF):.1f}"/>')
    S.raw(6, f'<path class="ln" d="M50 {base}L256 {base}"/>')
    for x, y in ((40, top - 6), (262, base + 6)):
        S.P(x, y)

    S.callout((98, Y(BEFORE)), 0, -6, "A", "Before", "34 an hour", side="above")
    S.callout((204, top + 12), 74, -8, "E", "Over the lower bar", "hatched", side="right", phone=False)
    S.callout((256, Y(CEIL)), 22, -20, "C", "The 20 bar", "stays put", side="right")
    S.callout((256, Y(HALF)), 22, 18, "B", "Halfway bar", "17, the lower bar", side="right")
    S.callout((224, Y(WITH) + 14), 54, 24, "D", "Stimulator on", "9.5", side="right")
    return S


def three_cases():
    """The three worked cases side by side on one scale: 34, 40 and 60 before. The 20 bar is one line across all
    three, because it never moves. Each dashed halfway bar sits at half its own before column. The lower bar in each
    case is drawn heavier, and a band above it over the after column is hatched. After columns: the screen's
    example 9.5, then 20 (sits on both bars, does not pass), then 22 (halves the number but misses the 20 bar)."""
    S = Flat(1, gp=False)
    base, s, gap = 190, 2.3, 170

    def Y(v):
        return base - v * s

    cases = ((0, 34.0, 9.5), (gap, 40.0, 20.0), (2 * gap, 60.0, 22.0))
    right = 2 * gap + 112
    S.raw(0, f'<path class="ln" d="M-8 {base}L{right} {base}"/>')
    for x, b, t in cases:
        half = b / 2
        low = min(half, CEIL)
        S.raw(1, f'<rect class="tex" x="{x + 54}" y="{Y(low) - 36:.1f}" width="48" height="36"/>')
        S.raw(2, f'<rect class="fl e" x="{x + 8}" y="{Y(b):.1f}" width="36" height="{b * s:.1f}"/>')
        S.raw(3, f'<rect class="ft e" x="{x + 60}" y="{Y(t):.1f}" width="36" height="{t * s:.1f}"/>')
        w = 3.4 if half <= CEIL else 1.4
        S.raw(5, f'<path class="tb tb-o" stroke-width="{w}" stroke-dasharray="7 4" d="M{x + 26} {Y(half):.1f}L{x + 108} {Y(half):.1f}"/>')
        if CEIL <= half:
            S.raw(6, f'<path class="tb tb-o" stroke-width="3.4" d="M{x - 4} {Y(CEIL):.1f}L{x + 108} {Y(CEIL):.1f}"/>')
    # the 20 bar: one solid line through all three cases, because it never moves
    S.raw(4, f'<path class="tb tb-o" stroke-width="1.4" d="M-8 {Y(CEIL):.1f}L{right} {Y(CEIL):.1f}"/>')
    for p in ((-14, Y(60) - 6), (right + 6, base + 6)):
        S.P(*p)

    # labels below each case, the middle one lower, so they never sit side by side on a phone
    S.callout((52, base), 0, 12, "A", "34 before", "aim under 17", side="below")
    S.callout((gap + 52, base), 0, 50, "B", "40 before", "both bars at 20", side="below")
    S.callout((2 * gap + 52, base), 0, 12, "C", "60 before", "aim under 20", side="below")
    return S


TITLE3 = ("Three before numbers on one scale, 34, 40 and 60, each with its dashed halfway bar and an after column, and one "
          "solid 20 bar running through all three")
CAPTION3 = ("One solid 20 bar runs through all three and never moves. Each dashed halfway bar rises with its before "
            "column. The heavier bar is the lower one. At 60, an after number of 22 pokes over it.")

TITLE2 = ("The check screen's two-bar board at the example numbers: a before column at 34, a short column at 9.5 with the "
          "stimulator on, a solid 20 bar, a heavier dashed halfway bar at 17, and hatching above it")
CAPTION2 = ("A still of the check screen at its example numbers. Move the stimulator-on slider or type a number, and "
            "the after column, hatch, heavier bar and words redraw.")

TITLE = ("Two bars the breathing number must pass under: a tall before-treatment column, a bar at half its height, "
         "a fixed bar at 20 an hour, a short column with the stimulator on under both, and real sleep studies not connected")
CAPTION = ("D, the number with the stimulator on, must pass under both bars. B moves with A; C never moves. "
           "The lower bar is the one that counts. E is a gap.")

if __name__ == "__main__":
    print(two_bars().figure(TITLE, "Teaching picture", 1, CAPTION))
    print()
    print(three_cases().figure(TITLE3, "Teaching picture", 2, CAPTION3, first=False))
    print()
    print(board_still().figure(TITLE2, "Teaching picture", 3, CAPTION2, first=False))
