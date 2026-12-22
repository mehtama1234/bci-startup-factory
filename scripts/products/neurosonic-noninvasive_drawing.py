"""NeuroSonic signature drawing: the path one device design takes through the prototype, from six typed numbers to a saved record.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the overall verdict, ready or hold.
Lab tests (a water tank for sound, a shielded room for sensors) are not done, so they are drawn as a ghost callout."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def design_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 8.4, .5, grid=1.5)
    z0 = .5

    # A: the typed design numbers, a form sheet with six ruled rows (two per part)
    S.sub("design numbers")
    S.shadow(0, 1.0, 3.0, 3.6, .7, .7)
    S.box(0, 1.0, z0, 3.0, 3.6, .14, key=0)
    top = z0 + .141
    for i in range(6):
        y = 1.4 + i * .52
        S.line((.4, y, top), (1.4 + (.9 if i % 2 == 0 else .5), y, top), "ln", key=.5)

    # B: three checks side by side, one per part: sound through the skull, magnetic helmet, sleep sounds
    S.sub("three checks")
    S.line((3.2, 2.8, z0 + .1), (5.4, 2.8, z0 + .1), "dash", key=1)
    S.shadow(5.4, .2, 2.6, 5.2, .8, .8)
    for k in range(3):
        y = .2 + k * 1.8
        S.box(5.4, y, z0, 2.6, 1.4, .9, key=2 + k * .1)
    S.cyl("z", (6.7, .9), .35, z0 + .9, z0 + 1.3, key=2.5)
    S.ball((6.7, 2.7, z0 + 1.25), .38, key=2.6)
    for k in range(3):
        x = 6.0 + k * .6
        S.line((x, 4.5, z0 + .91), (x + .3, 5.1, z0 + .91), "ln", key=2.7)

    # C: the overall verdict (the one part in focus): ready only if all three checks pass
    S.sub("overall verdict")
    S.line((8.2, 2.8, z0 + .4), (10.2, 2.8, z0 + .4), "dash", key=3)
    S.box(10.2, 2.0, z0, 1.6, 1.6, .5, key=4)
    S.box(10.4, 2.2, z0 + .5, 1.2, 1.2, .6, cls="focus", key=5)
    S.halo((11.0, 2.8, z0 + .02), 1.7)

    # D: the saved record in the demo workspace, with a fingerprint code
    S.sub("saved record")
    S.line((12.0, 2.8, z0 + .3), (13.8, 2.8, z0 + .3), "dash", key=6)
    S.shadow(13.8, 1.6, 2.4, 2.4, .7, .7)
    S.cyl("z", (15.0, 2.8), 1.1, z0, z0 + 1.2, key=7, rings=((.4, "ln-fill"), (.8, "ln-fill")))

    # E: lab tests on real hardware are not done: a ghost box, never a solid part
    S.line((16.3, 2.8, z0 + .3), (18.0, 2.8, z0 + .3), "dash", key=8)
    S.ghost(18.0, 1.4, z0, 3.0, 2.8, 1.6, key=9)

    S.callout((0.2, 2.8, z0 + .2), -60, 10, "A", "Six numbers", "two for each part", side="left")
    S.callout((6.7, .9, z0 + 1.3), -30, -80, "B", "Three checks", "skull sound, helmet, sleep", side="above")
    S.callout((11.0, 2.8, z0 + 1.1), 40, -70, "C", "Ready or hold", "all three must pass", state="focus", side="above")
    S.callout((15.0, 3.9, z0 + .6), -20, 70, "D", "Saved record", "with a fingerprint code", side="below")
    S.callout((19.5, 2.8, z0 + 1.6), 40, -60, "E", "Lab tests", "not done, and not part of the software", state="notrun", side="right")
    return S


TITLE = ("The path one design takes in NeuroSonic: six typed numbers, three checks, "
         "a ready-or-hold verdict, a saved record, and lab tests not done yet")
CAPTION = ("What happens to one design, from typed numbers (A) to a saved record (D). "
           "Lab tests (E) are not done.")

if __name__ == "__main__":
    print(design_path().figure(TITLE, "Teaching picture", 1, CAPTION))
