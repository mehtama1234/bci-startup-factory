"""NeuroASIC Forge's signature drawing: one planned brain-recording chip, lifted off its carrier so its parts show,
beside the outlines of two different implants made by other firms. The idea only this startup has: design the hard
listening part once, and let many implant makers fit the same part. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the amplifier rows, the part this idea is about.
The gaps (the chip has never been made; no customer implant exists) are drawn as dashed, hatched ghosts with not-run callouts."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from house_drawkit.scene import Scene  # noqa: E402

W, D = 9.0, 6.5     # the carrier the chip sits on
LIFT = 3.2          # how far the chip is lifted above the carrier


def chip():
    S = Scene(13, gp=False)
    S.slab(-1.5, -1.5, W + 9.5, D + 3, .5, grid=1.5)
    z0 = .5
    S.shadow(0, 0, W, D, 1.0, 1.0)

    # F: the carrier board, with wire pads along its back edge and a ribbon of wires that runs to the brain
    S.sub("carrier")
    S.box(0, 0, z0, W, D, .45, key=0)
    top = z0 + .451
    for i in range(8):
        S.box(.6 + i * 1.0, .3, top, .5, .5, .08, key=1)
    S.tube([(4.5, D, top + .1), (4.5, D + 1.2, top + .1), (3.2, D + 2.0, top + .1)], .22, key=2)

    # dashed posts the chip slides down on
    zc = z0 + LIFT
    for (px, py) in ((1.0, D - 1.0), (W - 1.0, D - 1.0), (W - 1.0, 1.0)):
        S.line((px, py, top), (px, py, zc), "dash", key=3)

    # the chip itself, a thin square of silicon
    S.sub("chip")
    S.box(1.0, 1.0, zc, W - 2.0, D - 2.0, .3, key=10)
    zt = zc + .301

    # B: the amplifier rows (the one part in focus): many small identical cells in a block
    S.sub("amplifier rows")
    S.box(1.4, 1.4, zt, 3.0, 3.7, .22, cls="focus", key=11)
    S.halo((2.9, 3.25, zt), 2.7)
    for i in range(1, 6):
        S.line((1.4 + i * .5, 1.4, zt + .222), (1.4 + i * .5, 5.1, zt + .222), "ln", key=12)

    # C: the digitizer, which turns each signal into numbers
    S.sub("digitizer")
    S.box(4.8, 1.4, zt, 1.4, 3.7, .32, key=13)

    # D: the decoder, which would look for patterns before anything leaves the head. Not in the first version,
    # so it is drawn as a dashed, hatched ghost, not a solid part.
    S.sub("decoder")
    S.ghost(6.6, 3.0, zt, 1.0, 2.1, .5, key=14)

    # F: the heat and leak watcher, a small round sensor
    S.sub("heat watcher")
    S.cyl("z", (7.1, 2.0), .45, zt, zt + .35, key=15, rings=((.25, "ln-fill"),))

    # G: not done yet: two different sealed implants other firms would build around the same chip.
    # A low, wide one (a case that sits on the skull) and a tall, narrow one (a slim deep implant).
    S.sub("customer implants")
    S.ghost(W + 1.2, 2.6, z0, 4.2, 3.6, 1.4, key=-5)
    S.ghost(W + 2.4, -1.6, z0, 1.6, 1.6, 3.4, key=-6)

    S.callout((2.0, D - 1.0, zc + .15), -110, 20, "A", "Chip", "lifted off its carrier", side="left")
    S.callout((1.4, 4.2, zt + .1), -90, -30, "B", "Amplifier rows", "make faint brain signals bigger", state="focus", side="left")
    S.callout((5.5, 1.4, zt + .3), 60, -40, "C", "Digitizer", "turns signals into numbers", side="above", phone=False)
    S.callout((7.1, 3.0, zt + .5), 80, -20, "D", "Decoder", "not in first version", state="notrun", side="right", phone=False)
    S.callout((W - 1.0, 2.0, zt + .2), 90, 10, "E", "Heat watcher", "checks warming and leaks", side="right")
    S.callout((2.0, D, z0 + .25), -60, 50, "F", "Carrier", "wires run to the brain", side="left")
    S.callout((W + 5.4, 4.4, z0 + 1.0), 60, 20, "G", "Two firms' implants", "same chip; neither built, not ours", state="notrun", side="right")
    return S


TITLE = ("One planned brain-recording chip, lifted off its carrier, beside the outlines of two different implants "
         "that other firms might fit it into")
CAPTION = ("A to F are parts of a chip we plan; none has been made. B is in colour: it is the part this idea sells. "
           "D is dashed: not in the first version. G is two dashed outlines, not parts.")

if __name__ == "__main__":
    # The shared kit marks dashed parts "(not run)"; for a chip, "(not made)" is the plain truth.
    print(chip().figure(TITLE, "Teaching picture", 1, CAPTION).replace(" (not run)", " (not made)"))
