"""NeuroTwin Arena signature drawing: the path one simulation takes, from three settings to a result card.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the month-by-month model.
A check against real patient data has not been done, so it is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def twin_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the settings form, a sheet with three ruled rows (implant type, patients, months)
    S.sub("settings form")
    S.shadow(0, .5, 3.0, 3.0, .7, .7)
    S.box(0, .5, z0, 3.0, 3.0, .14, key=0)
    top = z0 + .14 + .001
    for i in range(3):
        y = 1.1 + i * .8
        S.line((.5, y, top), (2.5, y, top), "ln", key=.5)

    # B: a made-up group of patients, drawn as a small grid of identical short cylinders
    S.sub("made-up patient group")
    S.line((3.2, 2.0, z0 + .3), (4.8, 2.0, z0 + .3), "dash", key=1)
    S.shadow(4.8, .4, 3.2, 3.2, .6, .6)
    for i in range(3):
        for j in range(3):
            S.cyl("z", (5.4 + i * 1.0, 1.0 + j * 1.0), .32, z0, z0 + .9, key=2 + i * .1 + j * .01)

    # C: the month-by-month model (the one part in focus): scarring, signal fade, serious problems
    S.sub("month-by-month model")
    S.line((8.2, 2.0, z0 + .3), (9.6, 2.0, z0 + .3), "dash", key=3)
    S.box(9.6, 1.2, z0, 1.6, 1.6, .5, key=4)
    S.box(9.8, 1.4, z0 + .5, 1.2, 1.2, .6, cls="focus", key=5)
    S.halo((10.4, 2.0, z0 + .02), 1.6)

    # D: the result, a falling staircase: the share of patients still free of serious problems, month by month
    S.sub("result card")
    S.line((11.4, 2.0, z0 + .3), (12.8, 2.0, z0 + .3), "dash", key=6)
    S.shadow(12.8, .8, 3.4, 2.4, .7, .7)
    for k in range(5):
        S.box(12.8 + k * .68, .8, z0, .6, 2.4, 2.0 - k * .3, key=7 + k * .1)

    # E: a sample list of eight companies, three podium blocks; fixed example data, not linked to the settings
    S.sub("sample company list")
    S.box(17.0, 3.6, z0, .9, 1.0, .7, key=8)
    S.box(17.9, 3.6, z0, .9, 1.0, 1.1, key=8.1)
    S.box(18.8, 3.6, z0, .9, 1.0, .5, key=8.2)

    # F: a check against real patient data has not been done: a ghost box, never a solid part
    S.line((16.3, 1.6, z0 + .3), (19.2, 1.6, z0 + .3), "dash", key=9)
    S.ghost(19.2, .4, z0, 2.4, 2.2, 1.4, key=10)

    S.callout((.0, 2.0, z0 + .2), -60, 10, "A", "Three settings", "implant, patients, months", side="left")
    S.callout((6.4, 3.0, z0 + .9), -30, 70, "B", "Made-up patients", "5 to 200 of them", side="below")
    S.callout((10.4, 2.0, z0 + 1.1), -20, -80, "C", "Month-by-month model", "scarring and signal fade", state="focus", side="above")
    S.callout((14.0, 2.0, z0 + 1.6), -70, 80, "D", "Result", "problem-free share, signal kept", side="below")
    S.callout((18.3, 4.1, z0 + 1.1), 150, -20, "E", "Sample company list", "fixed example data", side="right", phone=False)
    S.callout((20.4, 1.5, z0 + 1.4), 40, 70, "F", "Real patient data", "not compared; a gap", state="notrun", side="right")
    return S


TITLE = ("The path one simulation takes in NeuroTwin Arena: three settings, a made-up patient group, a month-by-month "
         "model, a result, a fixed sample list of companies and a missing check against real patients")
CAPTION = "A to F follow one run. C is in colour because the model is the core step. F is a gap."

if __name__ == "__main__":
    print(twin_path().figure(TITLE, "Teaching picture", 1, CAPTION))
