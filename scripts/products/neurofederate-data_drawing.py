"""NeuroFederate signature drawing: one practice study across sample hospital sites, where raw brain data stays put
and only noisy model updates travel to one shared model. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the noise step that keeps each site's updates private.
Real hospitals have not joined, so they are drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def study_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: three sample hospital sites, each a small block of stored records that never moves
    S.sub("sample sites")
    S.shadow(0, -.2, 3.0, 4.6, .7, .7)
    for i in range(3):
        y = -.2 + i * 1.6
        S.box(0, y, z0, 2.6, 1.3, 1.0 + .25 * i, key=i * .1)
        S.line((.3, y + 1.3, z0 + .45 + .25 * i), (2.3, y + 1.3, z0 + .45 + .25 * i), "ln", key=.5)

    # B: each site adds random noise to its model update before it leaves (the one part in focus)
    S.sub("noise step")
    for i in range(3):
        S.line((2.8, -.2 + i * 1.6 + .65, z0 + .3), (5.6, 2.0, z0 + .3), "dash", key=1 + i * .1)
    S.box(5.6, 1.3, z0, 1.4, 1.4, .5, key=2)
    S.box(5.75, 1.45, z0 + .5, 1.1, 1.1, .5, cls="focus", key=3)
    S.halo((6.3, 2.0, z0 + .02), 1.5)

    # C: the shared model, which averages the noisy updates over 8 rounds
    S.sub("shared model")
    S.line((7.0, 2.0, z0 + .3), (8.6, 2.0, z0 + .3), "dash", key=4)
    S.shadow(8.6, .6, 2.8, 2.8, .8, .8)
    S.box(8.6, .6, z0, 2.8, 2.8, 1.6, key=5)
    for k in range(3):
        S.line((9.0, 3.4, z0 + .35 + k * .4), (11.0, 3.4, z0 + .35 + k * .4), "ln", key=5.5)

    # D: a check of a fixed example plan for who joins a trial
    S.sub("diversity check")
    S.line((11.4, 2.0, z0 + .3), (12.6, 2.0, z0 + .3), "dash", key=6)
    S.shadow(12.6, .9, 2.2, 2.2, .7, .7)
    for i in range(2):
        for j in range(2):
            S.box(12.6 + i * 1.15, .9 + j * 1.15, z0, 1.0, 1.0, .8 - .2 * (i + j), key=7 + i + j * .1)

    # E: the run record, a page with a tamper-check code
    S.sub("run record")
    S.line((14.8, 2.0, z0 + .3), (16.4, 2.0, z0 + .3), "dash", key=8)
    S.box(16.4, 1.0, z0, 1.8, 2.2, .12, key=9)
    S.box(16.6, 1.2, z0 + .12, .2, 1.8, 2.0, key=10)
    for k in range(4):
        zz = z0 + 1.8 - k * .4
        S.line((16.599, 1.45, zz), (16.599, 1.45 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=11)

    # F: real hospitals with signed agreements have not joined: a ghost box, never a solid part
    S.line((18.2, 2.0, z0 + .3), (19.4, 2.0, z0 + .3), "dash", key=12)
    S.ghost(19.4, .9, z0, 2.4, 2.2, 1.4, key=13)

    S.callout((.0, 2.0, z0 + .6), -60, 10, "A", "Sample sites", "raw data stays here", side="left")
    S.callout((6.3, 2.0, z0 + 1.0), -20, -80, "B", "Noise added", "updates leave, sample data does not (by design)", state="focus", side="above")
    S.callout((10.0, 3.4, z0 + 1.0), -80, 70, "C", "Shared model", "8 rounds of averaging", side="below")
    S.callout((13.7, 2.0, z0 + .8), 20, -70, "D", "Diversity check", "a fixed example plan", side="above", phone=False)
    S.callout((17.3, 2.0, z0 + .6), -50, 90, "E", "Run record", "a tamper-check code", side="below", phone=False)
    S.callout((20.6, 2.0, z0 + 1.4), 40, 30, "F", "Real hospitals", "not joined; a gap", state="notrun", side="right")
    return S


TITLE = ("One practice study in NeuroFederate: sample sites keep raw data, noise is added to updates, "
         "a shared model averages them, an example plan is checked, a record is kept, and real hospitals are a gap")
CAPTION = "A to F follow one practice study. B is in colour because adding noise before anything leaves a site is the core idea. F is a gap."

if __name__ == "__main__":
    print(study_path().figure(TITLE, "Teaching picture", 1, CAPTION))
