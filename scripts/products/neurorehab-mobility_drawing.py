"""NeuroRehab & Mobility OS signature drawing: three deadlines after one wish to move.
Three lanes start at one "wish to move" post (time zero). Each lane has a gate at its deadline in this prototype:
80 ms for spinal stimulation in a step, 200 ms for the arm muscle pulse, 250 ms for the wheelchair brake. A block on each
lane marks the example planned delay. At the far end sit a spine, an arm with a cuff and a wheel.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the 80 ms walking gate, the tightest deadline.
Real patient or device data is never connected, so it is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

MS = 1 / 20  # one model unit is 20 ms along the lanes


def three_deadlines():
    S = Scene(12, gp=False)
    S.slab(-2.4, -1.4, 20.6, 9.6, .5, grid=2.5)   # one grid square is 50 ms
    z0 = .5
    lanes = (("walking", 0.0, 80, 48), ("arm", 2.6, 200, 125), ("chair", 5.2, 250, 140))
    W = 1.0  # lane width

    # A: the wish to move, time zero: one long post across all three lanes
    S.sub("wish to move")
    S.shadow(-.6, -.4, .5, 7.4, .6, .6)
    S.box(-.6, -.4, z0, .5, 7.4, 1.6, key=1)
    # on its face, a calm line that jumps into one spike: the brain's wish to move
    f = -.099
    S.path([(f, .4, z0 + .7), (f, 2.6, z0 + .7), (f, 2.9, z0 + 1.4), (f, 3.2, z0 + .3), (f, 3.5, z0 + .7),
            (f, 6.2, z0 + .7)], "ln", key=1.2)

    for name, y, dl, ex in lanes:
        S.sub(name + " lane")
        # the lane: a low strip from time zero to the far end, with a tick every 50 ms
        S.box(0, y, z0, 13.8, W, .08, key=2 + y)
        for k in range(0, 6):
            t = k * 2.5
            S.line((t, y + W, z0 + .08), (t, y + W + .25, z0 + .08), "ln", key=2.1 + y)
        # the planned delay: a small block at its example value
        S.sub(name + " planned delay")
        px = ex * MS
        S.box(px - .3, y + .15, z0 + .08, .6, .7, .45, key=3 + y)
        # the deadline gate: two posts and a bar
        gx = dl * MS
        focus = "focus" if name == "walking" else ""
        S.sub(name + " deadline")
        S.box(gx - .1, y - .2, z0, .2, .2, 1.5, cls=focus, key=4 + y)
        S.box(gx - .1, y + W, z0, .2, .2, 1.5, cls=focus, key=4.2 + y)
        S.box(gx - .1, y - .2, z0 + 1.5, .2, W + .4, .18, cls=focus, key=4.4 + y)

    S.halo((80 * MS, .5, z0 + .02), 1.3)

    # the far end of each lane: what the device moves
    S.sub("spine")
    for k in range(4):
        S.box(14.6, .1, z0 + k * .5, .8, .8, .38, key=8 + k * .1)
    S.sub("arm")
    S.cyl("x", (3.1, z0 + .7), .45, 14.2, 16.6, key=9)
    S.cyl("x", (3.1, z0 + .7), .55, 14.8, 15.4, key=9.2)
    S.sub("wheel")
    S.cyl("y", (15.2, z0 + 1.1), 1.1, 5.4, 5.65, key=10, rings=((.25, "ln"),))
    S.sub(None)

    # G: real patient or device data, never connected: a ghost box joined to the start post by a dashed line
    S.ghost(-2.0, 6.0, z0, 1.2, 1.2, 1.0, key=-1)
    S.line((-.8, 6.6, z0 + .3), (-.6, 6.6, z0 + .3), "dash", key=-.5)

    S.callout((f, 2.9, z0 + 1.4), -60, -60, "A", "Wish to move", "time zero for all three", side="left")
    S.callout((80 * MS, -.1, z0 + 1.7), 40, -60, "B", "Step deadline", "spinal pulse within 80 ms", state="focus", side="above")
    S.callout((200 * MS, 2.5, z0 + 1.7), 70, -50, "C", "Arm deadline", "muscle pulse within 200 ms", side="right")
    S.callout((250 * MS, 6.3, z0 + 1.6), 60, 40, "D", "Brake deadline", "chair stops within 250 ms", side="right")
    S.callout((125 * MS, 3.2, z0 + .55), -60, 60, "E", "Planned delay", "example: 48, 125, 140 ms", side="below")
    S.callout((-1.4, 6.6, z0 + 1.0), -50, 20, "F", "Real patient data", "not connected; a gap", state="notrun", side="left")
    return S


TITLE = ("Three deadlines after one wish to move: three lanes start at time zero, with gates at 80 ms for a step, "
         "200 ms for an arm pulse and 250 ms for a wheelchair brake, and real patient data not connected")
CAPTION = ("Each lane is one device. Its gate is our own deadline, not a published one. B, the 80 ms step gate, is the "
           "tightest. F is a gap.")

if __name__ == "__main__":
    print(three_deadlines().figure(TITLE, "Teaching picture", 1, CAPTION))
