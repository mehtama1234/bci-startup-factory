"""SpikeLink OS signature drawing: one signal, from hair-thin wires in brain tissue to a typed word, with one place to stop it.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the safety checks, the gate every command passes before it reaches the screen.
The link out of the head is not chosen yet, so it is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def signal_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: a block of brain tissue with a small square array of hair-thin wires pushed into its top
    S.sub("brain tissue and wire array")
    S.shadow(0, 0, 4.4, 4.0, .9, .9)
    S.box(0, 0, z0, 4.4, 4.0, 2.0, key=0)
    top = z0 + 2.001
    for i in range(1, 4):
        y = i * 1.0
        S.path([(.4, y, top), (1.4, y + .25, top), (2.6, y - .2, top), (4.0, y + .2, top)], "ln-fill", key=1)
    S.box(1.4, 1.2, top, 1.6, 1.6, .22, key=2)
    for k in range(4):
        x = 1.6 + k * .4
        S.line((x, 4.0, top - .05), (x, 4.0, top - 1.1), "ln", key=3)

    # B: the sealed housing that would hold the chips, joined to the array by a bundle of fine wires
    S.sub("sealed housing")
    S.tube([(2.2, 2.0, top + .3), (3.6, 2.0, top + .9), (5.4, 2.0, top + .9), (6.4, 2.0, z0 + 1.2)], .12, key=4)
    S.shadow(6.0, .8, 2.4, 2.4, .7, .7)
    S.cyl("z", (7.2, 2.0), 1.2, z0, z0 + 1.1, key=5, rings=((.8, "ln-fill"),))

    # C: how the signal leaves the head is not chosen yet: a ghost box, never a solid part
    S.ghost(9.6, .9, z0, 2.4, 2.2, 1.4, key=6)
    S.line((8.4, 2.0, z0 + .6), (9.6, 2.0, z0 + .6), "dash", key=6.5)
    S.line((12.0, 2.0, z0 + .6), (13.0, 2.0, z0 + .6), "dash", key=6.6)

    # D: the decoder, a computer that turns the signals into commands
    S.sub("decoder")
    S.shadow(13.0, .6, 3.0, 2.8, .8, .8)
    S.box(13.0, .6, z0, 3.0, 2.8, 1.3, key=7)
    for k in range(3):
        S.line((13.4 + k * .5, 3.4, z0 + .35), (13.4 + k * .5, 3.4, z0 + .95), "ln", key=7.5)

    # E: the safety checks (the one part in focus) that can stop the device when a limit is crossed
    S.sub("safety checks")
    S.box(16.6, 1.3, z0, 1.4, 1.4, .5, key=8)
    S.box(16.75, 1.45, z0 + .5, 1.1, 1.1, .5, cls="focus", key=9)
    S.halo((17.3, 2.0, z0 + .02), 1.5)

    # F: a screen where the words or cursor would appear
    S.sub("screen")
    S.box(19.6, 1.0, z0, 1.2, 2.0, .2, key=10)
    S.box(20.0, 1.2, z0 + .2, .25, 1.6, 2.4, key=11)
    for k in range(4):
        zz = z0 + 2.2 - k * .45
        S.line((19.999, 1.45, zz), (19.999, 1.45 + (1.1 if k % 2 == 0 else .7), zz), "ln", key=12)

    S.callout((.0, 2.0, z0 + 1.0), -60, 10, "A", "Brain tissue", "hair-thin wires", side="left")
    S.callout((7.2, 3.2, z0 + .5), -30, 70, "B", "Sealed housing", "holds the chips", side="below")
    S.callout((10.8, 2.0, z0 + 1.4), -30, -70, "C", "Link out of the head", "not chosen yet; a gap, not a part", state="notrun", side="above")
    S.callout((14.5, 2.0, z0 + 1.3), 60, -110, "D", "Decoder", "signals into commands", side="above", phone=False)
    S.callout((17.3, 2.0, z0 + 1.0), 60, -40, "E", "Safety checks", "every command would pass here", state="focus", side="right")
    S.callout((20.1, 3.0, z0 + .4), 40, 40, "F", "Screen", "words or a cursor", side="right")
    return S


TITLE = ("The path a brain signal would take in SpikeLink OS: wires in brain tissue, a sealed housing, "
         "an unchosen link, a decoder, safety checks and a screen")
CAPTION = ("A to F follow one signal. E is in colour: in our design, every command would pass the safety checks, which would stop the device for some faults. "
           "Others may already have similar checks (see risk 6). C is a gap.")

if __name__ == "__main__":
    print(signal_path().figure(TITLE, "Teaching picture", 1, CAPTION))
