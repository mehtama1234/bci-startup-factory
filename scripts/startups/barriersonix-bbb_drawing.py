"""BarrierSonix BBB signature drawing: the planned ultrasound cap opening the brain's blood barrier for a short time,
with the head drawn as separate layers. Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the
echo listener, the part that hears the tiny bubbles and turns the sound down. The gap (no test in people yet) is a
ghost box with a not-run callout, never an empty space.
Run:  python3 scripts/startups/barriersonix-bbb_drawing.py  (prints the shared hatch patterns, then the figure)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene, defs  # noqa: E402

W, D = 7.0, 6.0
GAP = 4.4
CX, CY = 3.3, 3.0          # centre of the sound ring, seen from above
TX, TY = 4.3, 4.1          # the tumor spot the sound is aimed at


def scene():
    S = Scene(12, gp=False)
    S.slab(-1.5, -1.5, 16.5, D + 3, .5, grid=1.5)
    z0 = .5
    S.shadow(0, 0, W, D, 1.0, 1.0)
    for (px, py) in ((0, D), (W, D), (W, 0)):
        S.line((px, py, z0 + .2), (px, py, z0 + 2 * GAP + 1.0), "dash", key=-50)

    # E: the brain, with a blood vessel carrying bubbles past the tumor spot
    S.sub("brain")
    S.box(0, 0, z0, W, D, 1.2, key=0)
    top = z0 + 1.201
    S.path([(.3, 1.2, top), (1.8, 2.0, top), (3.0, 3.4, top), (TX, TY, top), (5.6, 4.6, top), (6.8, 5.2, top)], "ln-fill", key=1)
    S.path([(.3, 1.6, top), (1.6, 2.4, top), (2.8, 3.8, top), (TX - .2, TY + .4, top), (5.4, 5.0, top), (6.6, 5.6, top)], "ln-fill", key=1)
    for (bx, by) in ((1.2, 1.95), (2.3, 2.95), (5.0, 4.6), (6.0, 5.1)):
        S.ball((bx, by, top + .12), .12, key=1.5)
    S.cyl("z", (TX, TY), .5, top, top + .22, key=2, rings=((.25, "ln-fill"),))

    # D: the skull, a thick plate of bone with a textured edge
    zk = z0 + GAP
    S.sub("skull")
    S.box(0, 0, zk, W, D, .8, key=10)
    S.flat([(.001, D + .001, zk + .12), (W, D + .001, zk + .12), (W, D + .001, zk + .68), (.001, D + .001, zk + .68)], "tex", key=10.5)

    # C, B: the scalp with a ring that sends sound and, at its centre, the echo listener (the one part in focus)
    za = z0 + 2 * GAP
    S.sub("scalp and cap")
    S.box(0, 0, za, W, D, .3, key=20)
    S.cyl("z", (CX, CY), 1.6, za + .3, za + 1.0, key=21, rings=((1.2, "ln-fill"),))
    S.cyl("z", (CX, CY), .55, za + 1.0, za + 1.8, cls="focus", key=22, rings=((.3, "ln-fill"),))
    S.halo((CX, CY, za + 1.0), 1.0)
    S.tube([(CX + 1.2, CY - 1.0, za + .8), (CX + 3.0, CY - 1.9, za + 1.2), (9.5, 1.4, z0 + 3.0), (10.4, 1.8, z0 + 2.2)], .16, key=23)

    # the sound path: from the ring, through the skull, to the tumor spot; the echo comes back up the middle
    for dx in (-1.2, 1.2):
        S.path([(CX + dx, CY, za - .02), (CX + dx * .7 + .3, CY + .4, zk + .8), (CX + dx * .4 + .6, CY + .7, zk),
                (TX, TY, top + .22)], "dash", key=500)
    S.path([(TX, TY, top + .3), (CX + .4, CY + .4, zk), (CX, CY, za - .02)], "dash", key=501)

    # A: the clinic console that sets the sound level and shows the echo trace
    S.sub("console")
    S.box(10.0, 1.0, z0, 3.2, 2.6, 2.4, key=30)
    S.box(10.4, 1.3, z0 + 2.4, 2.4, 2.0, .12, key=31)
    S.flat([(10.6, 1.5, z0 + 2.521), (12.6, 1.5, z0 + 2.521), (12.6, 3.1, z0 + 2.521), (10.6, 3.1, z0 + 2.521)], "fd", key=31.5)

    # F: the bubble kit, a drip bag on a short stand feeding the vein
    S.sub("bubble kit")
    S.cyl("z", (14.2, 1.6), .08, z0, z0 + 3.4, key=40)
    S.box(13.7, 1.3, z0 + 2.6, 1.0, .6, 1.2, key=41)

    # G: the gap. No test in people has been run. Drawn as a dashed, hatched box: it is not a part.
    S.ghost(10.2, 4.6, z0, 2.8, 2.4, 1.6)

    S.callout((13.2, 2.3, z0 + 1.2), 50, 25, "A", "Clinic console", "sets the sound, shows the echo", side="right")
    S.callout((0, D * .5, za + .15), -70, 0, "B", "Sound ring on the scalp", "sends short pulses", side="left", phone=False)
    S.callout((CX + .2, CY - .5, za + 1.8), 60, -40, "C", "Echo listener", "would hear the bubbles ring and turn the sound down (not built)", state="focus", side="right")
    S.callout((0, D * .5, zk + .4), -70, 0, "D", "Skull", "sound must pass through bone", side="left", phone=False)
    S.callout((TX, TY, top + .22), -150, 40, "E", "Tumor spot", "barrier might stay open about 12 hours (our calculation, never measured)", side="left")
    S.callout((14.2, 1.6, z0 + 3.8), 40, -70, "F", "Bubble kit", "tiny gas bubbles sent into a vein", side="right")
    S.callout((13.0, 5.8, z0 + .8), 70, 30, "G", "Tests in people", "not done yet; a gap, not a part", state="notrun", side="right")
    return S


TITLE = ("The planned BarrierSonix cap sending pulsed sound through the scalp and skull to a brain tumor, "
         "with the bubbles' echo coming back to a listener at its centre, the head drawn as separate layers, and a console and bubble kit beside it")
CAPTION = ("Sound goes down to the tumor; the bubbles' echo comes back up the middle. C is in colour: "
           "the listener, the part we would design first. G is a gap.")

if __name__ == "__main__":
    print(defs())
    print(scene().figure(TITLE, "Teaching picture", 1, CAPTION))
