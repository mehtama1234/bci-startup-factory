"""NeuroChem Safety Check signature drawing: one probe, two jobs. A dopamine sensor and a light fibre share one tip in tissue.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the shared tip, where both jobs meet tissue.
The six fixed example values and lab or animal data are gaps, so they are drawn as ghosts (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def one_probe():
    S = Scene(12, gp=False)
    S.slab(-1.0, -1.0, 17.0, 9.0, .5, grid=1.5)
    z0 = .5
    cx, cy = 6.6, 3.4

    # C: the gene's target zone on the tissue, with a few specks that landed outside it
    S.sub("gene target zone")
    S.disc("z", (cx, cy), 2.6, z0 + .01, "ln", key=0.5)
    S.disc("z", (cx, cy), 1.5, z0 + .01, "dash", key=0.6)
    for (x, y) in ((9.9, 2.0), (10.5, 2.9), (3.2, 6.6)):
        S.ball((x, y, z0 + .15), .14, key=x + y)

    # B: light from the fibre, fanning out over the tissue
    S.sub("light on tissue")
    for (x, y) in ((cx + 2.0, cy + .2), (cx + 1.2, cy + 1.8), (cx - .4, cy + 2.0)):
        S.line((cx + .3, cy + .3, z0 + .05), (x, y, z0 + .05), "dash", key=1.0)

    # D: the shared tip (the one part in focus)
    S.sub("shared tip")
    S.box(cx - .6, cy - .6, z0, 1.2, 1.2, .9, cls="focus", key=20)
    S.halo((cx, cy, z0 + .02), 1.3)

    # A and B: the two shafts above the tip: a thin carbon sensor and a thicker light fibre
    S.sub("carbon sensor")
    S.cyl("z", (cx - .25, cy - .1), .11, z0 + .9, z0 + 6.2, key=21)
    S.sub("light fibre")
    S.cyl("z", (cx + .2, cy + .2), .24, z0 + .9, z0 + 6.2, key=22)

    # the headstage that holds both
    S.sub("probe head")
    S.box(cx - .8, cy - .8, z0 + 6.2, 1.6, 1.6, 1.0, key=23)

    # A: the sensor's triangle scan, on a small upright card, wired to the head
    S.sub("carbon sensor")
    S.shadow(0, 0, 3.6, .3, .6, .6)
    S.box(0, 0, z0, 3.6, .3, 3.4, key=10)
    yf = .3
    S.path([(.3, yf, z0 + .8), (1.05, yf, z0 + 2.8), (1.8, yf, z0 + .8), (2.55, yf, z0 + 2.8), (3.3, yf, z0 + .8)], "ln", key=10.5)
    S.path([(1.8, .15, z0 + 3.4), (1.8, .15, z0 + 4.4), (cx - .8, cy - .8, z0 + 6.6)], "dash", key=9)

    # E: the six fixed example values (not yours): a gap
    S.sub("six fixed values")
    S.ghost(12.0, -.4, z0, 2.6, 2.2, 1.4, key=30)
    # F: lab or animal data: not connected, a gap
    S.sub("lab data")
    S.ghost(12.0, 4.4, z0, 2.6, 2.2, 1.4, key=31)

    S.callout((1.8, .3, z0 + 3.0), -40, -40, "A", "Dopamine sensor", "signal kept, smallest level", side="left")
    S.callout((cx + .2, cy + .2, z0 + 4.5), 60, -40, "B", "Light fibre", "light strength on tissue", side="right")
    S.callout((3.2, 6.6, z0 + .2), -30, 60, "C", "Stray gene", "found outside the target ring", side="below")
    S.callout((cx - .6, cy + .6, z0 + .5), -70, -12, "D", "One shared tip", "four numbers, one pass or hold", state="focus", side="left")
    S.callout((14.0, .7, z0 + 1.4), 40, 0, "E", "Six fixed values", "examples, not your design", state="notrun", side="right")
    S.callout((13.3, 5.5, z0 + 1.4), 40, 40, "F", "Lab or animal data", "not connected", state="notrun", side="right")
    return S


TITLE = ("One probe, two jobs: a dopamine sensor and a light fibre share one tip in tissue. Four typed numbers "
         "lead to one pass or hold; six fixed values and lab data are gaps")
CAPTION = ("A simplified drawing, not a screenshot. D is in colour: the one tip where listening and light meet tissue. "
           "E and F are gaps.")

if __name__ == "__main__":
    # The values already say "not connected"; the kit's "(not run)" would repeat it.
    print(one_probe().figure(TITLE, "Teaching picture", 1, CAPTION).replace(" (not run)", ""))
