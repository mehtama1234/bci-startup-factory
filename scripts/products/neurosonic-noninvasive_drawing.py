"""NeuroSonic signature drawing: three devices that work from outside the head, and one gate they must all pass.
Built with the house drawkit (scripts/house_drawkit, MIT).
A head stands on a drafting slab. Around it sit the three parts the prototype checks: a sound emitter aimed through the
skull at one spot, a helmet of small magnetic sensors, and a bedside speaker for deep-sleep sound cues.
All three feed one gate. The gate is the one rust part: the design is "ready" only if every part passes.
Lab tests (a water tank for sound, a shielded room for sensors) are not done, so they are drawn as a ghost box."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def one_gate():
    S = Scene(13, gp=False)
    S.slab(-1.4, -.6, 20.2, 6.4, .5, grid=1.6)
    z0 = .5
    hx, hy, hz, hr = 4.9, 3.2, z0 + 2.9, 1.9   # the head: a plain dome on a short neck

    # the head on its stand
    S.sub("head")
    S.shadow(hx - 1.5, hy - 1.5, 3.0, 3.0, 1.0, 1.0)
    S.cyl("z", (hx, hy), .7, z0, z0 + 1.2, key=3.0)
    S.ball((hx, hy, hz), hr, key=3.2)

    # A: sound aimed through the skull: an emitter on an arm, its beam narrowing to one spot inside the head
    S.sub("skull sound")
    S.shadow(-.1, 2.6, 1.2, 1.2, .7, .7)
    S.cyl("z", (.5, 3.2), .16, z0, z0 + hz - z0 - .2, key=1.0)
    S.cyl("x", (3.2, hz), .85, -.2, 1.5, r1=.55, key=1.4)
    fx, fy, fz = hx - .3, hy, hz
    for dz in (-.36, 0, .36):
        S.line((1.55, 3.2 + dz * .5, hz + dz), (fx, fy, fz), "ln", key=4.5)
    S.ball((fx, fy, fz), .16, key=4.6)

    # B: the sensor helmet: small magnetic sensors (OPMs) round the top of the head
    S.sub("sensor helmet")
    for i in range(7):
        t = math.radians(200 + i * 26)
        S.ball((hx + 1.45 * math.cos(t), hy + 1.45 * math.sin(t), hz + 1.2), .24, key=5.0 + i * .01)
    S.ball((hx, hy, hz + 1.9), .24, key=5.2)

    # C: deep-sleep sound cues: a small bedside speaker behind the head, with three short sound lines
    S.sub("sleep cues")
    S.shadow(6.9, .3, 1.4, 1.0, .6, .6)
    S.box(6.9, .3, z0, 1.4, 1.0, 1.0, key=2.0)
    S.cyl("y", (7.6, z0 + .5), .3, 1.3, 1.36, key=2.1)
    for k in range(3):
        S.line((7.0 + k * .45, 1.6, z0 + 1.25), (7.2 + k * .45, 2.1, z0 + 1.45), "ln", key=2.2)

    # D: the one gate (the part in focus): three slots, one per part; ready only if all three pass
    S.sub("one gate")
    S.line((6.3, hy, z0 + .3), (9.6, hy, z0 + .3), "dash", key=6.0)
    S.shadow(9.6, 2.0, 1.8, 2.4, .7, .7)
    S.box(9.6, 2.0, z0, 1.8, 2.4, .4, key=6.4)
    for k in range(3):
        S.box(9.85 + k * .5, 2.3, z0 + .4, .3, 1.8, 1.2, cls="focus", key=6.6 + k * .01)
    S.halo((10.5, 3.2, z0 + .02), 1.9)

    # E: lab tests on real hardware are not done: a ghost box, never a solid part
    S.line((11.6, 3.2, z0 + .3), (14.0, 3.2, z0 + .3), "dash", key=7.0)
    S.ghost(14.0, 1.6, z0, 3.4, 3.2, 1.8, key=9)

    S.callout((.6, 3.2, hz + .8), -60, -20, "A", "Sound through the skull", "sound push and strength at the spot", side="left")
    S.callout((hx, hy, hz + 2.1), 30, -50, "B", "Sensor helmet", "sensor noise and head turn", side="above", phone=False)
    S.callout((7.6, .8, z0 + 1.0), 60, -40, "C", "Sleep sound cues", "sound timing and dream sleep kept", side="right", phone=False)
    S.callout((10.5, 3.2, z0 + 1.6), 30, 80, "D", "One gate", "ready only if all three pass", state="focus", side="below")
    S.callout((15.7, 3.2, z0 + 1.8), 40, -60, "E", "Lab tests", "not done, and not part of the software", state="notrun", side="right")
    return S


TITLE = ("NeuroSonic in one picture: three devices that work from outside the head, sound through the skull, "
         "a sensor helmet and sleep sound cues, feed one gate; lab tests are not done")
CAPTION = ("Three parts (A, B, C), two numbers each, one gate (D). Lab tests (E) are not done.")

if __name__ == "__main__":
    print(one_gate().figure(TITLE, "Teaching picture", 1, CAPTION))
