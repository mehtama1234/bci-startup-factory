"""NeuroSpike Edge signature drawing: how one fit check flows through the prototype.
A probe's channel count goes into a spike sorting quality check and a chip budget check; both must pass for one verdict,
which is saved with a fingerprint code. Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the chip
budget check (memory, speed, power and warming, accuracy loss). Uploading your own recordings is not built yet, so it is
drawn as a ghost (a gap, not a part). The chip check ignores the typed channel count, so callout A is marked not run."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def fit_check():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 22.4, 7.4, .5, grid=1.5)
    z0 = .5

    # A: a thin silicon probe lying on the bench, its recording sites drawn as a row of short marks
    S.sub("probe and channels")
    S.shadow(0, 1.6, 4.0, .8, .6, .6)
    S.box(0, 1.6, z0, 4.0, .8, .25, key=0)
    S.box(3.6, 1.3, z0, 1.0, 1.4, .5, key=1)
    for k in range(7):
        x = .3 + k * .45
        S.line((x, 1.8, z0 + .251), (x, 2.2, z0 + .251), "ln", key=1.5)

    # wires from the probe into the two checks
    S.line((4.6, 2.0, z0 + .3), (6.4, 1.0, z0 + .3), "ln", key=1.8)
    S.line((4.6, 2.0, z0 + .3), (6.4, 3.6, z0 + .3), "ln", key=1.9)

    # B: the spike sorting quality check: three slots for mix-ups, steadiness and drift
    S.sub("spike sorting check")
    S.shadow(6.4, 0, 3.0, 1.8, .7, .7)
    S.box(6.4, 0, z0, 3.0, 1.8, 1.0, key=2)
    for k in range(3):
        S.line((6.9 + k * .8, 1.8, z0 + .3), (6.9 + k * .8, 1.8, z0 + .7), "ln", key=2.5)

    # C: the AI model, shrunk to fit: a small stack of layers
    S.sub("shrunk AI model")
    S.shadow(6.6, 2.9, 2.6, 1.6, .6, .6)
    for k in range(3):
        S.box(6.6 + k * .15, 2.9 + k * .15, z0 + k * .3, 2.6 - k * .3, 1.6 - k * .3, .3, key=3 + k * .1)

    S.line((9.4, 3.7, z0 + .4), (11.0, 2.4, z0 + .4), "ln", key=3.8)

    # D: the chip budget check (the one part in focus): memory, speed, power and warming, accuracy loss
    S.sub("chip budget check")
    S.box(11.0, 1.4, z0, 2.0, 2.0, .5, key=4)
    S.box(11.2, 1.6, z0 + .5, 1.6, 1.6, .5, cls="focus", key=5)
    for k in range(4):
        S.line((11.4 + k * .4, 1.4, z0 + .1), (11.4 + k * .4, 1.0, z0 + .1), "ln", key=5.5)
    S.halo((12.0, 2.4, z0 + .02), 1.8)

    S.line((9.4, .9, z0 + .4), (15.0, 2.4, z0 + .4), "ln", key=5.8)
    S.line((13.0, 2.4, z0 + .4), (15.0, 2.4, z0 + .4), "ln", key=5.9)

    # E: one verdict, saved with a fingerprint code: a short stack of sheets
    S.sub("verdict and record")
    for k in range(3):
        S.box(15.0, 1.5, z0 + k * .25, 2.2, 1.8, .2, key=6 + k * .1)

    # F: your own recordings, which could feed the check through the probe: not built yet, so a ghost box and a dashed line
    S.ghost(-.4, 4.0, z0, 2.6, 1.4, .9, key=-1)
    S.line((.9, 4.0, z0 + .4), (.9, 2.4, z0 + .4), "dash", key=-.5)

    S.callout((1.6, 2.0, z0 + .3), -40, -40, "A", "Probe channels", "you type how many; the chip check ignores it for now",
              state="notrun", side="left")
    S.callout((7.9, 0, z0 + 1.0), 30, -70, "B", "Spike sorting check", "fixed sample values", side="above")
    S.callout((7.9, 4.5, z0 + .6), 30, 60, "C", "AI model, shrunk", "same size for all models", side="below")
    S.callout((12.0, 2.4, z0 + 1.0), 80, -50, "D", "Chip budget check", "memory, speed, power, accuracy", state="focus", side="above")
    S.callout((17.2, 2.4, z0 + .7), 40, -30, "E", "One verdict", "saved with a fingerprint code", side="right")
    S.callout((.9, 5.4, z0 + .5), -20, 50, "F", "Your own recordings", "not built yet; a gap", state="notrun", side="below")
    return S


TITLE = ("How one fit check flows through NeuroSpike Edge: probe channels, which the chip check ignores for now, "
         "a spike sorting check, a shrunk AI model, a chip budget check, one saved verdict, and your own recordings, "
         "which are not built yet")
CAPTION = "A to E follow one check. D is in colour because the chip budget decides the fit. A and F are gaps."

if __name__ == "__main__":
    print(fit_check().figure(TITLE, "Teaching picture", 1, CAPTION))
