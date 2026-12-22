"""NeuroWear Lab Check signature drawing: how bench numbers for three early lab designs become one result.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the fixed limit checks on the server.
Editing the eight rules that use fixed example values is not built yet, so it is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def check_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: a muscle-signal wristband (sEMG), a short ring lying flat
    S.sub("wristband")
    S.shadow(.2, -.2, 2.0, 2.0, .6, .6)
    S.cyl("z", (1.2, .8), .95, z0, z0 + .5, key=0, rings=((.65, "ln-fill"),))

    # B: an implanted light probe (optrode), a small base with thin shanks
    S.sub("light probe")
    S.shadow(.3, 2.4, 1.8, 1.2, .6, .6)
    S.box(.3, 2.4, z0, 1.8, 1.2, .4, key=1)
    for k in range(4):
        x = .55 + k * .42
        S.line((x, 3.0, z0 + .4), (x, 3.0, z0 + 1.6), "ln", key=1.5)

    # C: an organoid chip (MEA), a flat chip with a small lab-grown cell cluster on top
    S.sub("organoid chip")
    S.shadow(.2, 4.8, 2.0, 1.4, .6, .6)
    S.box(.2, 4.8, z0, 2.0, 1.4, .25, key=2)
    S.ball((1.2, 5.5, z0 + .55), .32, key=2.5)

    # six typed numbers travel to the server
    for y in (.8, 3.0, 5.4):
        S.line((2.6, y, z0 + .3), (6.4, 2.6, z0 + .3), "dash", key=3)

    # D: the server's fixed limit checks, 14 rules in three groups (6 use typed numbers, 8 use fixed example values): the one part in focus
    S.sub("limit checks")
    S.shadow(6.4, 1.2, 3.0, 2.8, .8, .8)
    S.box(6.4, 1.2, z0, 3.0, 2.8, .5, key=4)
    S.box(6.7, 1.5, z0 + .5, 2.4, 2.2, 1.1, cls="focus", key=5)
    S.halo((7.9, 2.6, z0 + .02), 2.0)

    # E: editing the eight fixed-value rules (inside the 14) is not built yet: a ghost box, never a solid part
    S.ghost(6.6, 5.0, z0, 2.6, 1.2, .9, key=6)

    # F: the result page, one verdict per design: meets all its limits, or misses one
    S.sub("result")
    S.line((9.4, 2.6, z0 + .3), (12.0, 2.6, z0 + .3), "dash", key=7)
    S.box(12.0, 1.6, z0, 1.8, 2.2, .12, key=8)
    S.box(12.2, 1.8, z0 + .12, .2, 1.8, 2.0, key=9)
    for k in range(3):
        zz = z0 + 1.7 - k * .5
        S.line((12.199, 2.05, zz), (12.199, 2.05 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=10)

    # G: the saved run with its fingerprint code (SHA-256)
    S.sub("saved run")
    S.line((13.8, 2.6, z0 + .3), (15.8, 2.6, z0 + .3), "dash", key=11)
    S.shadow(15.8, 1.8, 1.8, 1.6, .6, .6)
    S.cyl("z", (16.7, 2.6), .8, z0, z0 + 1.0, key=12, rings=((.5, "ln-fill"),))

    S.callout((.25, .8, z0 + .3), -60, -10, "A", "Wristband", "accuracy and delay", side="left")
    S.callout((.3, 3.0, z0 + .3), -60, 20, "B", "Light probe", "light loss and warming", side="left")
    S.callout((.2, 5.5, z0 + .2), -30, 70, "C", "Organoid chip", "oxygen and days alive", side="left")
    S.callout((7.9, 2.6, z0 + 1.6), -10, -80, "D", "Fixed limit checks", "14 rules; 6 use your numbers", state="focus", side="above")
    S.callout((7.9, 5.6, z0 + .9), 10, 70, "E", "Edit fixed rules", "8 of the 14; not built yet", state="notrun", side="below")
    S.callout((12.9, 2.6, z0 + 1.8), 40, -60, "F", "Result per design", "meets all limits or misses one", side="above", phone=False)
    S.callout((16.7, 2.6, z0 + 1.0), 40, 50, "G", "Saved run", "with a fingerprint code", side="right")
    return S


TITLE = ("How NeuroWear Lab Check works: numbers from a wristband, a light probe and an organoid chip "
         "go through fixed limit checks to a result and a saved run")
CAPTION = "A to C are the three designs. D is in colour because the limit checks are the core step. E is a gap: changing the 8 fixed rules is not built yet."

if __name__ == "__main__":
    print(check_path().figure(TITLE, "Teaching picture", 1, CAPTION))
