"""NeuroECAP Spine signature drawing: the listening gap.
A closed-loop spinal cord stimulator sends a pulse, then listens for the nerve's reply (the ECAP). Right after the pulse
the sensor cannot hear. The check asks whether it is ready again within 150 microseconds, a limit we set.
Two upright trace cards stand on a drafting slab. The front card shows one pulse, the listening gap, the dashed limit
and the nerve's reply. The back card shows the reply's size over time inside a dashed target band.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the listening gap.
Reading a real device is not built, so it is drawn as a ghost (a gap, not a part). Example numbers only."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

Z0 = .5           # top of the slab
BASE = Z0 + 2.8   # the baseline of each trace
US = 1 / 30       # drawing units per microsecond on the front card


def card(S, x, y, w, h, name):
    S.sub(name)
    S.shadow(x, y, w, .15, .6, .6)
    S.box(x, y, Z0, w, .15, h, key=2)


def listening_gap():
    S = Scene(12, gp=False)
    S.slab(-5.4, -.6, 29.0, 6.0, .5, grid=1.6)

    # the back card: the reply's size over time, held inside a dashed target band
    yb = .8
    fb = yb + .16
    card(S, 12.5, yb, 10.0, 6.0, "time in range card")
    lo, hi = BASE + .4, BASE + 2.2
    S.line((12.9, fb, lo), (22.1, fb, lo), "dash", key=5.0)
    S.line((12.9, fb, hi), (22.1, fb, hi), "dash", key=5.1)
    pts = []
    for i in range(49):
        t = i / 48
        z = BASE + 1.3 + .5 * math.sin(t * 13.0) + .25 * math.sin(t * 31.0)
        if .62 < t < .70:
            z += 1.4 * math.sin((t - .62) / .08 * math.pi)  # one moment out of range, for example a cough
        pts.append((13.0 + 9.0 * t, fb, z))
    S.path(pts, "ln", key=5.2)

    # the front card: one pulse, the listening gap, the limit, the nerve's reply
    yf = 3.4
    ff = yf + .16
    card(S, 0, yf, 11.6, 6.0, "pulse card")
    x0 = 1.4                       # the pulse
    gap = 110 * US                 # sensor ready again after 110 microseconds (the example)
    lim = 150 * US                 # the limit we set
    S.path([(.4, ff, BASE), (x0, ff, BASE), (x0, ff, BASE + 2.9), (x0 + .22, ff, BASE + 2.9),
            (x0 + .22, ff, BASE)], "ln", key=3.0)
    # the one part in focus: the stretch after the pulse where the sensor cannot hear
    S.sub("listening gap")
    S.box(x0 + .22, ff, BASE - .45, gap, .08, .9, cls="focus", key=4.0)
    S.sub("pulse card")
    S.line((x0 + .22 + lim, ff, BASE - 1.8), (x0 + .22 + lim, ff, BASE + 2.0), "dash", key=3.2)
    # the nerve's reply: a dip (N1) then a rise (P2), after the sensor is ready again
    r0 = x0 + .22 + lim + .25
    reply = [(x0 + .22 + gap, ff, BASE), (r0, ff, BASE)]
    for i in range(1, 33):
        t = i / 32
        z = BASE - 1.4 * math.sin(t * 2 * math.pi) if t < .5 else BASE + .9 * math.sin((t - .5) * 2 * math.pi)
        reply.append((r0 + 3.4 * t, ff, z))
    reply.append((11.2, ff, BASE))
    S.path(reply, "ln", key=3.3)

    # a real device that could feed the cards: never read, so a ghost joined by a dashed line
    S.sub("real device")
    S.ghost(-4.6, 1.2, Z0, 3.0, 1.8, 1.4, key=-1)
    S.line((-1.6, 2.1, Z0 + .7), (0, ff - .6, Z0 + .7), "dash", key=-.5)

    S.callout((x0 + .1, ff, BASE + 2.9), -50, -40, "A", "Pulse", "the stimulator fires", side="left")
    S.callout((x0 + .22 + gap / 2, ff, BASE + .45), 40, -125, "B", "Listening gap", "110 microseconds here", state="focus", side="above")
    S.callout((x0 + .22 + lim, ff, BASE - 1.8), -120, 70, "C", "Limit we set", "150 microseconds", side="left")
    S.callout((r0 + .85, ff, BASE - 1.4), 60, 110, "D", "Nerve's reply", "the ECAP the sensor must catch", side="below")
    S.callout((17.0, fb, hi), 60, -95, "E", "Target band", "in range 90% of the time or more", side="above", phone=False)
    S.callout((-3.1, 2.1, Z0 + 1.4), -50, -70, "F", "Real device", "not read; a gap", state="notrun", side="above")
    return S


TITLE = ("The listening gap: after each pulse the sensor cannot hear for a moment; it must be ready again before a "
         "limit we set, 150 microseconds, to catch the nerve's reply. A real device is not read.")
CAPTION = ("A simplified drawing, not a screenshot. B is in colour: the listening gap is what the check reads first. "
           "F is a gap. The bladder check is not drawn.")

if __name__ == "__main__":
    print(listening_gap().figure(TITLE, "Teaching picture", 1, CAPTION))
