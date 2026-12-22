"""NeuroCochlear Hear signature drawing: the coil and the stop.
An insertion tool pushes a thin implant wire into a coiled duct (the inner ear, simplified). Where the wire's tip meets
the coil wall is where the push limit we set (30 mN) applies: the one rust part. Beside it, a 16 cm2 skin pad spreads
a skin-pad stimulator's current, where the second typed number meets its limit (0.50 mA per square centimetre).
Built with the house drawkit (scripts/house_drawkit, MIT). Not built yet, so drawn as ghosts: other pad sizes
(the pad is fixed today) and real bench or lab test data (not connected)."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def spiral(cx, cy, z, r0, r1, turns, t0=math.pi, n=90):
    """Points on a flat spiral, winding inward from radius r0 to r1."""
    out = []
    for i in range(n + 1):
        f = i / n
        t = t0 + f * turns * 2 * math.pi
        r = r0 + (r1 - r0) * f
        out.append((cx + r * math.cos(t), cy + r * math.sin(t), z))
    return out


def coil_and_stop():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.4, 21.4, 7.6, .5, grid=1.5)
    z0 = .5

    # A: the insertion tool, where the engineer's push force number comes from
    S.sub("insertion tool")
    S.shadow(0, 1.6, 3.0, 1.8, .7, .7)
    S.box(0, 1.6, z0, 3.0, 1.8, 1.0, key=1)
    S.cyl("z", (1.2, 2.5), .45, z0 + 1.0, z0 + 1.35, key=1.2, rings=((.25, "ln-fill"),))

    # the implant wire runs from the tool to the mouth of the coil
    S.sub("implant wire")
    S.tube([(3.0, 2.5, z0 + .5), (6.4, 2.5, z0 + .5)], .07, key=2)
    # the stop: a short bar across the wire, the push limit we set
    S.box(4.4, 2.15, z0 + .3, .18, .7, .45, key=2.1)

    # the coiled duct, standing on a low block of bone (simplified)
    S.sub("coiled duct")
    S.shadow(6.2, .0, 5.6, 5.0, .7, .7)
    S.box(6.2, .0, z0, 5.6, 5.0, .4, key=3)
    duct = spiral(9.0, 2.5, z0 + .5, 2.4, .95, 1.9)
    S.tube(duct, .26, key=3.1)

    # the wire inside the duct, about one turn in
    S.sub("implant wire")
    wire = spiral(9.0, 2.5, z0 + .5, 2.4, 1.6, 1.05, n=40)
    S.tube(wire, .07, key=3.2)
    tip = wire[-1]

    # B: the wire's tip against the coil wall: the one part in focus
    S.sub("wire tip")
    S.ball(tip, .3, cls="focus", key=3.3)
    S.halo((tip[0], tip[1], z0 + .42), .9)

    # C: the skin pad, 4 by 4, so 16 square centimetres, with current spreading from its lead
    S.sub("skin pad")
    S.shadow(14.0, .6, 4.0, 4.0, .6, .6)
    S.box(14.0, .6, z0, 4.0, 4.0, .15, key=4)
    top = z0 + .151
    c = (16.0, 2.6)
    for a in range(8):
        t = a / 8 * 2 * math.pi
        S.line((c[0] + .45 * math.cos(t), c[1] + .45 * math.sin(t), top),
               (c[0] + 1.6 * math.cos(t), c[1] + 1.6 * math.sin(t), top), "ln", key=4.1)
    S.cyl("z", c, .35, top, top + .35, key=4.2)
    S.tube([(16.0, 2.6, top + .35), (16.0, 2.6, top + 1.4), (16.0, -.9, top + 1.4)], .05, key=4.3)

    # D: other pad sizes are not built: the pad is fixed at 16 cm2
    S.ghost(18.8, .6, z0, 1.4, 1.4, .5, key=4.5)
    S.line((18.0, 1.3, z0 + .1), (18.8, 1.3, z0 + .1), "dash", key=4.6)

    # E: real bench and lab test data is not connected: a ghost beside the coil
    S.ghost(12.4, 4.4, z0, 1.6, 1.4, 1.0, key=3.6)
    S.line((11.8, 4.6, z0 + .3), (12.4, 4.9, z0 + .3), "dash", key=3.7)

    S.callout((1.2, 2.5, z0 + 1.35), -30, -60, "A", "Insertion tool", "you type its peak push", side="left")
    S.callout((tip[0], tip[1], tip[2] + .2), 30, -80, "B", "Wire tip at the wall", "limit 1: 30 mN or less", state="focus", side="right")
    S.callout((16.0, 2.6, top + 1.4), 20, -70, "C", "Skin pad, 16 cm²", "limit 2: 0.50 mA per cm²", side="right")
    S.callout((19.5, 1.3, z0 + .5), 30, 40, "D", "Other pad sizes", "not built yet", state="notrun", side="right")
    S.callout((13.2, 5.1, z0 + .5), -10, 60, "E", "Real test data", "not connected; a gap", state="notrun", side="below")
    return S


TITLE = ("The coil and the stop: an insertion tool pushes a thin implant wire into a coiled duct, the inner ear simplified. "
         "Beside it, a 16 square centimetre skin pad spreads a skin-pad stimulator's current")
CAPTION = ("A simplified drawing, not a device. The bar across the wire is the stop. B is in colour: the wire's tip against the coil wall, where the push limit we set "
           "applies. D and E are gaps.")

if __name__ == "__main__":
    print(coil_and_stop().figure(TITLE, "Teaching picture", 1, CAPTION))
