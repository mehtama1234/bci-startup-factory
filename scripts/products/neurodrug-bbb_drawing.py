"""NeuroDrug BBB signature drawing: the window, the ceiling and the floor.
Each typed number has its own kind of limit. Ultrasound strength (MI) must sit inside a window, bubble noise must stay
under a ceiling, and the brain-signal repeat-test score must stay above a floor. Three rulers on a drafting slab show
this, each with a pin for the typed number. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the strength window, the limit only this product checks before a session.
A live feed from a real device or scan is not built, so it is drawn as a ghost (a gap, not a part) with a not-run callout.
FIG. 2 is a flat ink still of the product screen's limit rulers (the signature interaction), with the inside-limits
example's ultrasound numbers typed in and the brain-signal step skipped. It has no rust: the page's one rust mark is already in
FIG. 1. The skipped third ruler is drawn hatched, never as zero.
Run:  python3 scripts/products/neurodrug-bbb_drawing.py           (FIG. 1)
      python3 scripts/products/neurodrug-bbb_drawing.py rulers    (FIG. 2)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def pin(S, x, y, z, h, key):
    """An upright pin: the typed number, standing on its ruler."""
    S.box(x - .1, y + .35, z, .2, .2, h, key=key)
    S.ball((x, y + .45, z + h + .15), .2, key=key + .01)


def limits():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 21.6, 7.6, .5, grid=1.5)
    z0 = .5

    # A: a live feed from a real ultrasound device or scan. Not built: a ghost box, never a solid part
    S.ghost(-.2, 1.6, z0, 2.4, 2.4, 1.4, key=0)
    S.line((2.2, 2.8, z0 + .4), (3.4, 2.8, z0 + .4), "dash", key=0.5)

    # D: the repeat-test score ruler (back): a floor wall near the start; the pin stands above it, to the right
    S.sub("repeat-test floor")
    S.shadow(3.6, .2, 11.4, .9, .6, .6)
    S.box(3.6, .2, z0, 11.4, .9, .25, key=1)
    S.box(8.6, .2, z0 + .25, .35, .9, 1.2, key=1.2)
    pin(S, 11.6, .2, z0 + .25, 1.0, 1.4)

    # C: the bubble noise ruler (middle): a ceiling wall at the far end; the pin stays under it, to the left
    S.sub("bubble noise ceiling")
    S.shadow(3.6, 2.2, 11.4, .9, .6, .6)
    S.box(3.6, 2.2, z0, 11.4, .9, .25, key=2)
    S.box(12.4, 2.2, z0 + .25, .35, .9, 1.6, key=2.2)
    pin(S, 7.2, 2.2, z0 + .25, 1.0, 2.4)

    # B: the strength ruler (front), three blocks: too weak, the window (the one part in focus), too strong
    S.sub("strength scale")
    S.shadow(3.6, 4.2, 11.4, 1.0, .6, .6)
    S.box(3.6, 4.2, z0, 3.4, 1.0, .3, key=3)
    S.box(11.2, 4.2, z0, 3.8, 1.0, .3, key=3.4)
    S.sub("strength window")
    S.box(7.0, 4.2, z0, 4.2, 1.0, .45, cls="focus", key=3.2)
    S.halo((9.1, 4.7, z0 + .02), 2.6)
    S.sub("typed strength")
    pin(S, 9.4, 4.2, z0 + .45, 1.1, 3.6)

    # E: the saved record with its receipt code
    S.sub("saved record")
    S.line((15.0, 2.8, z0 + .2), (16.4, 2.8, z0 + .2), "ln", key=4.5)
    S.shadow(16.4, 1.6, 2.4, 2.4, .7, .7)
    S.cyl("z", (17.6, 2.8), 1.1, z0, z0 + 1.6, key=5, rings=((.7, "ln-fill"),))

    S.callout((1.0, 2.8, z0 + 1.4), -30, -70, "A", "Live device or scan feed", "not built; you type the numbers", state="notrun", side="above")
    S.callout((8.8, .65, z0 + 1.45), 10, -70, "D", "Repeat-test floor", "score 0.80 or more", side="above")
    S.callout((12.6, 2.65, z0 + 1.85), 70, -60, "C", "Bubble noise ceiling", "3.5 dB or less", side="right")
    S.callout((9.1, 5.2, z0 + .45), -90, 60, "B", "Strength window", "MI 0.30 to 0.80, between too weak and too strong", state="focus", side="below")
    S.callout((17.6, 2.8, z0 + 1.6), 50, -20, "E", "Saved record", "inside or outside the limits, with a receipt code", side="right")
    return S


class Plan(Scene):
    """A flat, straight-on view (no isometric tilt), for a still of the screen's rulers."""

    def Q(self, x, y, z):
        return (x * self.k, (y - z) * self.k)


def screen_rulers():
    """The three limit rulers as the product screen draws them, with the inside-limits example's ultrasound numbers typed in and the brain-signal step skipped."""
    S = Plan(22, gp=False)
    W = 14.0
    tick = lambda y, x: S.line((x, y + 1.0, 0), (x, y + 1.35, 0), "ln")

    # 1: strength (MI) on a 0 to 1.2 scale. The window 0.30 to 0.80 is a raised block; the marker stands at 0.55
    y = 0.0
    S.sub("strength ruler")
    S.line((0, y + 1.0, 0), (W, y + 1.0, 0), "ln")
    for v in (0, .30, .80, 1.2):
        tick(y, v / 1.2 * W)
    a, b = .30 / 1.2 * W, .80 / 1.2 * W
    S.flat([(a, y + .35, 0), (b, y + .35, 0), (b, y + 1.0, 0), (a, y + 1.0, 0)], "ft e")
    m = .55 / 1.2 * W
    S.line((m, y - .05, 0), (m, y + 1.0, 0), "ln")
    S.flat([(m - .32, y + 1.55, 0), (m + .32, y + 1.55, 0), (m, y + 1.0, 0)], "dot")

    # 2: bubble noise on a 0 to 7 dB scale. The ceiling at 3.5 dB is a wall; past it the ruler is shaded; marker at 1.8
    y = 4.6
    S.sub("bubble noise ruler")
    S.line((0, y + 1.0, 0), (W, y + 1.0, 0), "ln")
    for v in (0, 3.5, 7):
        tick(y, v / 7 * W)
    c = 3.5 / 7 * W
    S.flat([(c, y + .35, 0), (W, y + .35, 0), (W, y + 1.0, 0), (c, y + 1.0, 0)], "sh")
    S.flat([(c - .09, y - .1, 0), (c + .09, y - .1, 0), (c + .09, y + 1.0, 0), (c - .09, y + 1.0, 0)], "fd e")
    m = 1.8 / 7 * W
    S.line((m, y - .05, 0), (m, y + 1.0, 0), "ln")
    S.flat([(m - .32, y + 1.55, 0), (m + .32, y + 1.55, 0), (m, y + 1.0, 0)], "dot")

    # 3: the repeat-test score, skipped: the whole track is hatched with a dashed edge, never a marker at zero
    y = 9.2
    S.sub("repeat-test ruler, skipped")
    S.flat([(0, y + .35, 0), (W, y + .35, 0), (W, y + 1.35, 0), (0, y + 1.35, 0)], "tex")
    S.path([(0, y + .35, 0), (W, y + .35, 0), (W, y + 1.35, 0), (0, y + 1.35, 0), (0, y + .35, 0)], "ghost")

    S.callout((.55 / 1.2 * W, -.05, 0), 0, -14, "1", "Strength: inside the window",
              "Inside the window, 0.25 from the nearest edge.", side="above")
    S.callout((1.8 / 7 * W, 4.55, 0), 0, -14, "2", "Bubble noise: under the ceiling",
              "1.7 dB of room under the ceiling.", side="above")
    S.callout((W / 2, 9.55, 0), 0, -14, "3", "Repeat-test score: skipped",
              "not in the check, so nothing is shown", state="notrun", side="above")
    return S


RULERS_TITLE = ("The product screen's three limit rulers, with the inside-limits example's ultrasound numbers typed in and the "
                "brain-signal step skipped: the strength marker inside its window, the bubble noise marker under its "
                "ceiling, and the skipped repeat-test ruler drawn hatched")
RULERS_CAPTION = ("A still of the rulers on the check screen, with the brain-signal step skipped. They move as you type, but they are a preview: only "
                  "Run check gives the result.")

TITLE = ("Three rulers, one for each typed number: a strength window between too weak and too strong, a bubble noise "
         "ceiling, and a repeat-test floor, with a live feed that is not built and a saved record with a receipt code")
CAPTION = ("Each number has its own kind of limit. B is in colour because the strength window is the limit this "
           "product is built around. A is a gap.")

if __name__ == "__main__":
    if sys.argv[1:] == ["rulers"]:
        print(screen_rulers().figure(RULERS_TITLE, "Teaching picture", 2, RULERS_CAPTION, loupe=False, first=False))
    else:
        print(limits().figure(TITLE, "Teaching picture", 1, CAPTION))
