"""NeuroHD-tDCS FEM signature drawing: the window under the centre electrode.
A simplified ring of scalp electrodes sits over a block of brain. The field at the target spot under the centre electrode
must land in a window: at least 0.28 V/m (twice a fixed nearby field of 0.14 V/m) and no more than 2.0 V/m. Beside it,
a 45-minute operating-room clock. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the target spot, where the window applies. The MRI-based head model is not built, so it is a ghost."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def field_window():
    S = Scene(15, gp=False)
    S.slab(-4.4, -.8, 16.4, 7.2, .5, grid=1.5)
    z0 = .5
    cx, cy = 3.2, 2.8

    # E: an MRI-based head model that would compute the real field: not built, so a ghost joined by a dashed line
    S.sub("head model")
    S.ghost(-3.9, 1.0, z0, 2.5, 2.8, 1.4, key=-1)
    S.line((-1.4, 2.4, z0 + .5), (0, 2.4, z0 + .5), "dash", key=-.5)

    # a block of brain under the scalp, simplified
    S.sub("brain")
    S.shadow(0, 0, 6.4, 5.6, .7, .7)
    S.box(0, 0, z0, 6.4, 5.6, 1.1, key=2)
    top = z0 + 1.1

    # C: the field nearby, a fixed value in code: a dashed ring round the target on the brain's top face
    S.sub("field nearby")
    pts = [(cx + 2.2 * math.cos(t / 40 * 2 * math.pi), cy + 2.2 * math.sin(t / 40 * 2 * math.pi), top) for t in range(41)]
    S.path(pts, "dash", key=2.5)

    # B: the target spot (the one part in focus): the typed field must land in the window here
    S.sub("target spot")
    S.box(cx - .4, cy - .4, top, .8, .8, .22, cls="focus", key=3)
    S.halo((cx, cy, top), 1.0, key=2.6)

    # A: a simplified ring of electrodes on the scalp: one centre electrode and four around it
    S.sub("electrodes")
    ez = top + 2.5
    ring = [(cx + 1.9, cy), (cx, cy + 1.9), (cx - 1.9, cy), (cx, cy - 1.9)]
    S.path([(x, y, ez) for x, y in ring + ring[:1]], "ln", key=4)
    for x, y in ring:
        S.line((x, y, ez), (cx, cy, top + .22), "dash", key=3.5)
    S.line((cx, cy, ez), (cx, cy, top + .22), "ln", key=3.6)
    for i, (x, y) in enumerate(ring):
        S.cyl("z", (x, y), .3, ez, ez + .42, key=5 + i * .01)
    S.cyl("z", (cx, cy), .38, ez, ez + .6, key=5.2)

    # D: the operating-room clock: a dial with the 45-minute share of an hour filled in
    S.sub("operating room clock")
    S.shadow(8.3, 1.7, 2.6, 2.6, .6, .6)
    S.cyl("z", (9.6, 3.0), 1.3, z0, z0 + .35, key=6)
    wedge = [(9.6, 3.0, z0 + .36)] + [(9.6 + 1.05 * math.sin(a / 30 * 1.5 * math.pi), 3.0 - 1.05 * math.cos(a / 30 * 1.5 * math.pi), z0 + .36)
                                      for a in range(31)]
    S.flat(wedge, "fd", key=6.5)
    for m in range(12):
        a = m / 12 * 2 * math.pi
        S.line((9.6 + 1.1 * math.sin(a), 3.0 - 1.1 * math.cos(a), z0 + .36), (9.6 + 1.25 * math.sin(a), 3.0 - 1.25 * math.cos(a), z0 + .36), "ln", key=6.6)

    S.callout((cx - 1.9, cy, ez + .42), -40, -30, "A", "Electrodes on the scalp", "a simplified ring; the code fixes eight", side="left")
    S.callout((cx, cy, top + .22), 130, -80, "B", "Target spot", "your field must land at 0.28 to 2.0 V/m", state="focus", side="right")
    S.callout((cx + 1.55, cy + 1.55, top), -40, 80, "C", "Field nearby", "fixed in code at 0.14 V/m", side="below", phone=False)
    S.callout((10.5, 3.9, z0 + .35), 90, 30, "D", "Operating-room clock", "45 added minutes at most", side="below")
    S.callout((-2.6, 3.8, z0 + .2), -40, 40, "E", "MRI head model", "not built; the field is typed, not computed", state="notrun", side="below")
    return S


TITLE = ("The window under the centre electrode: a simplified ring of scalp electrodes over a target spot in the brain, "
         "where the typed field must land between 0.28 and 2.0 V/m, beside a 45-minute operating-room clock "
         "and an MRI head model that is not built")
CAPTION = ("Diagram, not a screenshot. B is the one idea: the field you type must land in a window. "
           "D is the time limit. E, the head model, is not built.")

if __name__ == "__main__":
    print(field_window().figure(TITLE, "Teaching picture", 1, CAPTION))
