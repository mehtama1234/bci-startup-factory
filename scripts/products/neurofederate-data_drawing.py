"""NeuroFederate signature drawing: the site wall. Three sample hospital sites keep their raw brain records behind a
low wall. The only way through is one gate, where noise is added to each model update before it leaves.
Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the noise gate in the wall, the one idea only this startup has.
Real hospitals have not joined, so they are drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def site_wall():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 21.6, 7.4, .5, grid=1.5)
    z0 = .5

    # A: three sample hospital sites, each a block of stored records that never moves
    S.sub("sample sites")
    S.shadow(0, -.2, 3.0, 4.6, .7, .7)
    for i in range(3):
        y = -.2 + i * 1.6
        S.box(0, y, z0, 2.6, 1.3, 1.0 + .25 * i, key=i * .1)
        S.line((.3, y + 1.3, z0 + .45 + .25 * i), (2.3, y + 1.3, z0 + .45 + .25 * i), "ln", key=.5)

    # B: the site wall, in two lengths, with one gap for the gate
    S.sub("site wall")
    S.box(4.2, -.8, z0, .35, 2.3, 1.3, key=1.0)
    S.box(4.2, 2.7, z0, .35, 2.6, 1.3, key=1.1)

    # C: the gate: each update gets noise added here before it leaves (the one part in focus)
    S.sub("noise gate")
    for i in range(3):
        S.line((2.8, -.2 + i * 1.6 + .65, z0 + .3), (4.2, 2.1, z0 + .3), "dash", key=1.5 + i * .1)
    S.box(4.05, 1.5, z0, .65, 1.2, .5, key=2)
    S.box(4.1, 1.55, z0 + .5, .55, 1.1, .6, cls="focus", key=3)
    S.halo((4.38, 2.1, z0 + .02), 1.4)

    # D: the shared model, which averages the noisy updates over 8 rounds
    S.sub("shared model")
    S.line((4.7, 2.1, z0 + .3), (6.6, 2.1, z0 + .3), "dash", key=4)
    S.shadow(6.6, .7, 2.8, 2.8, .8, .8)
    S.box(6.6, .7, z0, 2.8, 2.8, 1.6, key=5)
    for k in range(3):
        S.line((7.0, 3.5, z0 + .35 + k * .4), (9.0, 3.5, z0 + .35 + k * .4), "ln", key=5.5)

    # E: a check of a fixed example plan for who joins a trial
    S.sub("plan check")
    S.line((9.4, 2.1, z0 + .3), (10.6, 2.1, z0 + .3), "dash", key=6)
    S.shadow(10.6, 1.0, 2.2, 2.2, .7, .7)
    for i in range(2):
        for j in range(2):
            S.box(10.6 + i * 1.15, 1.0 + j * 1.15, z0, 1.0, 1.0, .8 - .2 * (i + j), key=7 + i + j * .1)

    # F: the run record, a page with a tamper-check code
    S.sub("run record")
    S.line((12.8, 2.1, z0 + .3), (14.4, 2.1, z0 + .3), "dash", key=8)
    S.box(14.4, 1.0, z0, 1.8, 2.2, .12, key=9)
    S.box(14.6, 1.2, z0 + .12, .2, 1.8, 2.0, key=10)
    for k in range(4):
        zz = z0 + 1.8 - k * .4
        S.line((14.599, 1.45, zz), (14.599, 1.45 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=11)

    # G: real hospitals with signed agreements have not joined: a ghost box, never a solid part
    S.line((16.2, 2.1, z0 + .3), (17.4, 2.1, z0 + .3), "dash", key=12)
    S.ghost(17.4, 1.0, z0, 2.4, 2.2, 1.4, key=13)

    S.callout((.0, 2.0, z0 + .6), -60, 10, "A", "Sample sites", "raw records stay here", side="left")
    S.callout((4.38, 4.6, z0 + 1.3), -80, -62, "B", "Site wall", "raw data stays in, by design (simulated)", side="above", phone=False)
    S.callout((4.38, 2.1, z0 + 1.1), 50, -90, "C", "Noise gate", "updates leave only after noise is added (by design)", state="focus", side="above")
    S.callout((8.0, 3.5, z0 + 1.0), -80, 70, "D", "Shared model", "8 rounds of averaging", side="below")
    S.callout((11.7, 2.1, z0 + .8), 40, -40, "E", "Plan check", "a fixed example plan", side="right", phone=False)
    S.callout((15.3, 2.1, z0 + .6), -50, 90, "F", "Run record", "a tamper-check code", side="below", phone=False)
    S.callout((18.6, 2.1, z0 + 1.4), 40, 30, "G", "Real hospitals", "not joined; a gap", state="notrun", side="right")
    return S


TITLE = ("The site wall in NeuroFederate: sample sites keep raw records behind a wall, updates pass one gate where noise "
         "is added, a shared model averages them, an example plan is checked, a record is kept, and real hospitals are a gap")
CAPTION = ("A to G follow one practice study. C is in colour: noise is added at the only gap in the wall. "
           "G is a gap.")

if __name__ == "__main__":
    print(site_wall().figure(TITLE, "Teaching picture", 1, CAPTION))
