"""NeuroXR Rehab signature drawing: the blink ruler.
An AR speech board lets a person spell by looking at blinking letters. A letter board stands at the left, one tile
raised: the letter being looked at. From it runs a ruler of blink rates, 0 to 60 a second. The warning band, 14 to 26
blinks a second, is a raised block on the ruler. A post marks the example rate, 34. A small dial marks the dimming on
each blink, fixed at 22% in this prototype, which is why the band rule cannot fail yet.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the warning band.
A real headset is never connected, so it is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

HZ = 0.25  # one model unit is 4 blinks a second along the ruler
X0 = 3.0   # where 0 blinks a second sits on the ruler


def hz(v):
    return X0 + v * HZ


def blink_ruler():
    S = Scene(14, gp=False)
    S.slab(-1.4, -1.4, 21.2, 7.2, .5, grid=2.5)   # one grid square is 10 blinks a second
    z0 = .5

    # A: the letter board: a standing screen with a grid of tiles, one raised
    S.sub("letter board")
    S.shadow(0, .4, .5, 3.2, .6, .6)
    S.box(0, .4, z0, .5, 3.2, 3.0, key=1)
    f = .501
    for r in range(3):
        for c in range(3):
            y, z = .75 + c * .95, z0 + .55 + r * .85
            if (r, c) == (1, 1):
                continue
            S.path([(f, y, z), (f, y + .6, z), (f, y + .6, z + .55), (f, y, z + .55), (f, y, z)], "ln", key=1.2)
    S.sub("looked-at letter")
    S.box(.5, 1.7, z0 + 1.4, .35, .6, .55, key=1.5)

    # B: the ruler of blink rates, 0 to 60 a second, a tick every 10
    S.sub("blink-rate ruler")
    S.shadow(X0, 1.6, 60 * HZ, 1.0, .5, .5)
    S.box(X0, 1.6, z0, 60 * HZ, 1.0, .25, key=2)
    for v in range(0, 61, 10):
        S.line((hz(v), 2.6, z0 + .25), (hz(v), 3.0, z0 + .25), "ln", key=2.2)
    for v in range(5, 60, 10):
        S.line((hz(v), 2.6, z0 + .25), (hz(v), 2.8, z0 + .25), "ln", key=2.2)
    # wire from the board to the ruler's zero
    S.line((.85, 2.0, z0 + 1.6), (X0, 2.0, z0 + .25), "ln", key=2.1)

    # C: the warning band, 14 to 26 blinks a second: the one rust part
    S.sub("warning band")
    S.box(hz(14), 1.6, z0 + .25, 12 * HZ, 1.0, .7, cls="focus", key=3)
    S.halo((hz(20), 2.1, z0 + .02), 2.2)

    # D: the example rate, 34 a second: a thin post with a flag
    S.sub("example rate")
    S.box(hz(34) - .08, 1.9, z0 + .25, .16, .16, 2.2, key=4)
    S.box(hz(34) + .08, 1.9, z0 + 1.8, .9, .1, .55, key=4.2)

    # E: the dimming dial, fixed at 22%: a short drum in front of the band
    S.sub("dimming dial")
    S.cyl("z", (hz(20), 4.3), .7, z0, z0 + .45, key=5, rings=((.35, "ln"),))
    S.line((hz(20), 4.3, z0 + .45), (hz(20) + .35, 3.75, z0 + .45), "ln", key=5.2)
    S.line((hz(20), 3.6, z0 + .2), (hz(20), 2.6, z0 + .2), "dash", key=5.1)
    S.sub(None)

    # F: a real headset, never connected: a ghost box joined to the board by a dashed line
    S.ghost(-.6, 4.4, z0, 1.6, 1.2, 1.0, key=-1)
    S.line((.2, 3.6, z0 + .3), (.2, 4.4, z0 + .3), "dash", key=-.5)

    S.callout((.5, 1.0, z0 + 3.0), -30, -45, "A", "Letter board", "letters blink; a cap reads which one", side="above")
    S.callout((hz(58), 2.6, z0 + .25), 20, 30, "B", "Blink-rate ruler", "0 to 60 blinks a second", side="below")
    S.callout((hz(20), 1.6, z0 + .95), 40, -70, "C", "Warning band", "14 to 26 blinks a second", state="focus", side="above")
    S.callout((hz(34) + .9, 1.9, z0 + 2.35), 50, -30, "D", "Example rate", "34 a second, outside the band", side="right")
    S.callout((hz(20) + .7, 4.3, z0 + .45), 10, 45, "E", "Dimming", "fixed at 22%, so C cannot fail yet", side="below")
    S.callout((.2, 5.6, z0 + .5), -30, 30, "F", "Real headset", "not connected; a gap", state="notrun", side="left")
    return S


TITLE = ("The blink ruler: a letter board feeds a ruler of blink rates from 0 to 60 a second, with a warning band "
         "from 14 to 26, an example rate of 34, dimming fixed at 22%, and no real headset connected")
CAPTION = ("C is the warning band, our own limit. At the fixed 22% dimming, E, the band rule cannot fail yet. "
           "F is a gap.")

if __name__ == "__main__":
    print(blink_ruler().figure(TITLE, "Teaching picture", 1, CAPTION))
