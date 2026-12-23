"""NeuroData Co-Op signature drawing: one row marked denied holds the whole consent log at a closed gate.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the blocking row, lifted out of line.
Reading brain recordings (EEG files) and checking consent scope and expiry are not built yet, so both are ghosts."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def hold_gate():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 19.4, 8.0, .5, grid=1.5)
    z0 = .5

    # A: the consent log, five rows side by side; each has an id line and a status mark at its far end
    S.sub("consent log")
    S.shadow(0, .2, 3.6, 4.6, .7, .7)
    for k in (0, 1, 3, 4):
        y = .2 + k * .95
        S.box(0, y, z0, 3.6, .7, .18, key=1 + k * .01)
        top = z0 + .181
        S.line((.3, y + .35, top), (2.2, y + .35, top), "ln", key=1.1 + k * .01)
        S.line((2.7, y + .35, top), (3.3, y + .35, top), "ln-fill", key=1.1 + k * .01)

    # B: the one row marked denied, lifted out of line: the one part in rust
    S.sub("blocking row")
    S.box(.5, .2 + 2 * .95, z0 + .7, 3.6, .7, .18, cls="focus", key=3)
    S.halo((2.3, .2 + 2 * .95 + .35, z0 + .02), 2.3)

    # the whole list travels together towards the gate
    S.sub("path")
    for k in range(5):
        y = .55 + k * .95
        S.line((3.7, y, z0 + .1), (6.4, y, z0 + .1), "dash", key=4 + k * .01)

    # C: the hold gate, closed across the whole path because of one row
    S.sub("hold gate")
    S.shadow(6.6, -.1, .4, 5.2, .5, .5)
    S.box(6.6, -.2, z0, .4, .4, 1.9, key=5)
    S.box(6.6, 4.7, z0, .4, .4, 1.9, key=5.2)
    S.box(6.6, -.2, z0 + 1.3, .4, 5.3, .35, key=5.4)
    S.box(6.6, -.2, z0 + .6, .4, 5.3, .2, key=5.3)

    # D: the saved run with its fingerprint (SHA-256 hash)
    S.sub("saved run")
    S.line((7.1, 2.5, z0 + .3), (9.6, 2.5, z0 + .3), "dash", key=6)
    S.shadow(9.6, 1.7, 1.8, 1.6, .6, .6)
    S.cyl("z", (10.5, 2.5), .8, z0, z0 + 1.0, key=7, rings=((.5, "ln-fill"),))

    # E: the PDF report you can download
    S.sub("report")
    S.line((11.3, 2.5, z0 + .3), (13.2, 2.5, z0 + .3), "dash", key=8)
    S.shadow(13.2, 1.5, 1.6, 2.0, .6, .6)
    S.box(13.2, 1.5, z0, 1.6, 2.0, .12, key=9)
    S.box(13.35, 1.65, z0 + .12, 1.3, 1.7, .12, key=10)

    # F: consent scope and expiry checks are not built yet: a ghost beside the gate
    S.ghost(9.2, 4.6, z0, 2.4, 1.4, .8, key=11)
    # G: reading brain recordings (EEG files) and removing names is not built yet: a ghost behind the log
    S.ghost(-.6, 5.3, z0, 3.0, 1.2, .8, key=12)

    S.callout((.2, .55, z0 + .2), -60, -10, "A", "Consent log", "one row per recording", side="left")
    S.callout((3.0, 2.25, z0 + .88), -30, -80, "B", "One row says denied", "it holds every row", state="focus", side="above")
    S.callout((6.8, -.1, z0 + 1.9), 60, -30, "C", "Hold gate", "closed for the whole list", side="right")
    S.callout((10.5, 2.5, z0 + 1.0), 70, 20, "D", "Saved run", "with a fingerprint", side="right", phone=False)
    S.callout((14.0, 2.5, z0 + .3), 40, -50, "E", "Report", "PDF download", side="above", phone=False)
    S.callout((10.4, 5.3, z0 + .8), -30, 70, "F", "Scope and expiry", "not built yet; a gap", state="notrun", side="below")
    S.callout((.9, 5.9, z0 + .8), -50, 40, "G", "Brain recordings", "not read yet; a gap", state="notrun", side="left")
    return S


TITLE = ("One blocking row holds the whole consent log: five rows travel together, one is marked denied, "
         "and a closed gate stops all of them before the saved run and the report")
CAPTION = "A to E follow one consent log. B is in colour: one row marked denied closes gate C for every row. F and G are gaps."

if __name__ == "__main__":
    print(hold_gate().figure(TITLE, "Teaching picture", 1, CAPTION))
