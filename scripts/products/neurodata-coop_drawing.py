"""NeuroData Co-Op signature drawing: how a consent log for brain recordings becomes a share-or-hold result.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the status check that puts the list on hold.
Reading brain recordings (EEG files) and checking consent scope and expiry are not built yet, so both are ghosts."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def consent_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the consent log, a sheet of rows with one status column
    S.sub("consent log")
    S.shadow(0, .6, 3.4, 3.2, .7, .7)
    S.box(0, .6, z0, 3.4, 3.2, .15, key=0)
    top = z0 + .151
    for k in range(5):
        y = 1.0 + k * .55
        S.line((.3, y, top), (2.2, y, top), "ln", key=1)
        S.line((2.5, y, top), (3.1, y, top), "ln-fill", key=1.5)

    # the rows travel to the check
    S.line((3.4, 2.2, z0 + .3), (6.4, 2.2, z0 + .3), "dash", key=2)

    # B: the status check, the one part in focus: one blocking row puts the whole list on hold
    S.sub("status check")
    S.shadow(6.4, .9, 2.8, 2.6, .8, .8)
    S.box(6.4, .9, z0, 2.8, 2.6, .5, key=3)
    S.box(6.7, 1.2, z0 + .5, 2.2, 2.0, 1.0, cls="focus", key=4)
    S.halo((7.8, 2.2, z0 + .02), 1.9)

    # F: consent scope and expiry checks are not built yet: a ghost beside the check
    S.ghost(6.6, 4.6, z0, 2.4, 1.4, .8, key=5)

    # G: reading brain recordings (EEG files) and removing names is not built yet: a ghost before the log
    S.ghost(.2, 4.6, z0, 3.0, 1.4, .8, key=6)

    # C: the result screen, Clear or On hold
    S.sub("result")
    S.line((9.2, 2.2, z0 + .3), (11.8, 2.2, z0 + .3), "dash", key=7)
    S.box(11.8, 1.2, z0, 1.8, 2.2, .12, key=8)
    S.box(12.0, 1.4, z0 + .12, .2, 1.8, 2.0, key=9)
    for k in range(3):
        zz = z0 + 1.7 - k * .5
        S.line((11.999, 1.65, zz), (11.999, 1.65 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=10)

    # D: the saved run with its fingerprint (SHA-256 hash)
    S.sub("saved run")
    S.line((13.6, 2.2, z0 + .3), (15.6, 2.2, z0 + .3), "dash", key=11)
    S.shadow(15.6, 1.4, 1.8, 1.6, .6, .6)
    S.cyl("z", (16.5, 2.2), .8, z0, z0 + 1.0, key=12, rings=((.5, "ln-fill"),))

    # E: the PDF report and ZIP bundle you can download
    S.sub("report")
    S.line((17.3, 2.2, z0 + .3), (19.2, 2.2, z0 + .3), "dash", key=13)
    S.shadow(19.2, 1.3, 1.6, 2.0, .6, .6)
    S.box(19.2, 1.3, z0, 1.6, 2.0, .12, key=14)
    S.box(19.35, 1.45, z0 + .12, 1.3, 1.7, .12, key=15)

    S.callout((.0, 2.2, z0 + .2), -60, 10, "A", "Consent log", "one row per recording", side="left")
    S.callout((7.8, 2.2, z0 + 1.5), -10, -60, "B", "Status check", "one bad row holds all", state="focus", side="above")
    S.callout((12.7, 2.2, z0 + 1.8), 30, -60, "C", "Result", "Clear or On hold", side="above", phone=False)
    S.callout((16.5, 2.2, z0 + 1.0), 20, 70, "D", "Saved run", "with a fingerprint", side="below", phone=False)
    S.callout((20.0, 2.3, z0 + .3), 50, -60, "E", "Report", "PDF or ZIP download", side="above")
    S.callout((7.8, 5.3, z0 + .8), 10, 70, "F", "Scope and expiry", "not built yet; a gap", state="notrun", side="below")
    S.callout((.2, 5.3, z0 + .8), -40, 60, "G", "Brain recordings", "not read yet; a gap", state="notrun", side="left")
    return S


TITLE = ("How the NeuroData Co-Op check works: a consent log goes through a status check "
         "to a result, a saved run with a fingerprint, and a report")
CAPTION = "A to E follow one consent log. B is in colour because the status check is the core step. F and G are gaps."

if __name__ == "__main__":
    print(consent_path().figure(TITLE, "Teaching picture", 1, CAPTION))
