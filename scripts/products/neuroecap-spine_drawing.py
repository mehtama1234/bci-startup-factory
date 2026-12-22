"""NeuroECAP Spine signature drawing: how one safety check runs, from typed test numbers to a saved, fingerprinted record.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the limit gate that compares the numbers with fixed limits.
Reading numbers straight from a real stimulator is not built, so it is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def check_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.6, 6.6, .5, grid=1.5)
    z0 = .5

    # A: reading a real stimulator is not built: a ghost box, never a solid part
    S.ghost(0, .9, z0, 2.4, 2.2, 1.2, key=0)
    S.line((2.4, 2.0, z0 + .5), (4.0, 2.0, z0 + .5), "dash", key=0.5)

    # B: the typed test numbers: a flat form with three filled lines
    S.sub("typed test numbers")
    S.shadow(4.0, .6, 2.8, 2.8, .6, .6)
    S.box(4.0, .6, z0, 2.8, 2.8, .25, key=1)
    top = z0 + .251
    for k in range(3):
        y = 1.1 + k * .8
        S.line((4.4, y, top), (6.4 - (k % 2) * .6, y, top), "ln", key=1.5)

    # C: the spinal cord check: a short stack of discs, like the bones of the spine
    S.sub("spinal cord check")
    S.line((6.8, 1.4, z0 + .2), (9.0, 1.0, z0 + .2), "ln", key=2)
    S.shadow(9.0, .1, 2.0, 1.8, .6, .6)
    for k in range(4):
        S.cyl("z", (10.0, 1.0), .8, z0 + k * .55, z0 + k * .55 + .42, key=3 + k * .1)

    # D: the bladder check: a rounded body on the third sacral nerve (S3)
    S.sub("bladder check")
    S.line((6.8, 2.8, z0 + .2), (9.2, 3.2, z0 + .2), "ln", key=2.2)
    S.shadow(9.2, 2.4, 1.8, 1.8, .6, .6)
    S.ball((10.1, 3.3, z0 + .85), .85, key=4)

    # E: the limit gate (the one part in focus): every number is held against a fixed limit
    S.sub("limit gate")
    S.line((10.9, 1.0, z0 + 1.0), (13.8, 1.9, z0 + .4), "ln", key=5)
    S.line((10.9, 3.3, z0 + .8), (13.8, 2.2, z0 + .4), "ln", key=5.1)
    S.box(13.8, 1.3, z0, 1.6, 1.6, .5, key=6)
    S.box(13.95, 1.45, z0 + .5, 1.3, 1.3, .6, cls="focus", key=7)
    S.halo((14.6, 2.1, z0 + .02), 1.6)

    # F: the saved record with its fingerprint code (a SHA-256 hash)
    S.sub("saved record")
    S.line((15.4, 2.1, z0 + .4), (17.6, 2.1, z0 + .4), "ln", key=8)
    S.shadow(17.6, 1.0, 2.2, 2.2, .6, .6)
    for k in range(3):
        S.box(17.6, 1.0, z0 + k * .3, 2.2, 2.2, .26, key=9 + k * .1)

    # G: payment and many-device packs are planned, not built: a second ghost
    S.ghost(20.8, 1.0, z0, 1.6, 2.2, 1.0, key=10)

    S.callout((1.2, 2.0, z0 + 1.2), -40, -60, "A", "Real device", "not read yet; a gap, not a part", state="notrun", side="above")
    S.callout((5.4, 2.0, z0 + .3), -80, 40, "B", "Typed numbers", "three test values", side="below")
    S.callout((10.0, 1.0, z0 + 2.1), -20, -70, "C", "Spinal cord check", "sensor recovery, time in range", side="above")
    S.callout((10.1, 3.3, z0 + 1.6), 30, 95, "D", "Bladder check", "calming delay", side="below", phone=False)
    S.callout((14.6, 2.1, z0 + 1.1), 30, -80, "E", "Limit gate", "pass or fail", state="focus", side="above")
    S.callout((18.7, 2.1, z0 + .9), -10, 85, "F", "Saved record", "with a fingerprint code", side="below")
    S.callout((21.6, 2.1, z0 + 1.0), 30, -60, "G", "Payment, many devices", "planned, not built", state="notrun", side="right")
    return S


TITLE = ("How one NeuroECAP Spine check runs: typed test numbers go to a spinal cord check and a bladder check, "
         "through a limit gate, into a saved record")
CAPTION = "B to F are built. E is in colour because the limit gate is the core of the tool. A and G are gaps."

if __name__ == "__main__":
    print(check_path().figure(TITLE, "Teaching picture", 1, CAPTION))
