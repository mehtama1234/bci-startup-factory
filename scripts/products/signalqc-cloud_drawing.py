"""SignalQC Cloud signature drawing: the path one EEG recording takes, from an uploaded file to a downloadable report.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the channel check (flat, overloaded, mains hum).
The drift and drug-trial checks are simulated with fixed numbers, not read from the file, so they are drawn as a ghost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def recording_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the recording file, a sheet with wavy lines (one per channel)
    S.sub("recording file")
    S.shadow(0, .4, 3.2, 3.2, .7, .7)
    for k in range(2):
        S.box(0 + k * .12, .4 + k * .12, z0 + k * .14, 3.0, 3.0, .12, key=k * .1)
    top = z0 + .28 + .001
    for i in range(5):
        y = .9 + i * .48
        pts = [(.5 + j * .3, y + (.12 if j % 2 else -.12), top) for j in range(9)]
        S.path(pts, "ln", key=.5)

    # B: the channel check, one bar per channel (the one part in focus)
    S.sub("channel check")
    S.line((3.4, 2.0, z0 + .3), (5.4, 2.0, z0 + .3), "dash", key=1)
    S.shadow(5.4, .6, 3.0, 2.8, .8, .8)
    S.box(5.4, .6, z0, 3.0, 2.8, .4, key=2)
    hs = [1.1, 1.0, .15, 1.2, 1.9, .9, 1.05]
    for i, h in enumerate(hs):
        S.box(5.6 + i * .38, 1.6, z0 + .4, .26, .8, h, cls="focus" if i == 3 else "", key=2.5 + i * .01)
    S.halo((6.9, 2.0, z0 + .42), 1.9)

    # C: the verdict, a single plate: pass, or needs review
    S.sub("verdict")
    S.line((8.4, 2.0, z0 + .3), (10.0, 2.0, z0 + .3), "dash", key=3)
    S.box(10.0, 1.2, z0, 1.6, 1.6, .5, key=4)
    S.box(10.2, 1.4, z0 + .5, 1.2, 1.2, .2, key=5)

    # D: drift and drug-trial checks: simulated with fixed numbers, not from the file: a ghost, never solid
    S.line((11.6, 2.0, z0 + .3), (12.8, 2.0, z0 + .3), "dash", key=6)
    S.ghost(12.8, .9, z0, 2.6, 2.2, 1.2, key=7)

    # E: the report, a PDF page and a ZIP bundle with a fingerprint file
    S.sub("report")
    S.line((15.4, 2.0, z0 + .3), (16.8, 2.0, z0 + .3), "dash", key=8)
    S.box(16.8, 1.0, z0, 1.8, 2.2, .12, key=9)
    S.box(17.0, 1.2, z0 + .12, .2, 1.8, 2.0, key=10)
    for k in range(4):
        zz = z0 + 1.8 - k * .4
        S.line((16.999, 1.45, zz), (16.999, 1.45 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=11)

    # F: the lab still needs its own trained reviewer for every recording (a person, outside the software, not part of the service)
    S.sub("reviewer")
    S.line((18.6, 2.0, z0 + .3), (19.8, 2.0, z0 + .3), "dash", key=12)
    S.cyl("z", (20.6, 2.0), .6, z0, z0 + 1.4, key=13)
    S.ball((20.6, 2.0, z0 + 1.9), .4, key=14)

    S.callout((.0, 2.0, z0 + .3), -60, 10, "A", "Recording file", "CSV, TSV or EDF", side="left")
    S.callout((6.9, 2.0, z0 + 1.8), -20, -80, "B", "Channel check", "flat, overloaded, hum (EDF only)", state="focus", side="above")
    S.callout((10.8, 2.0, z0 + .7), -10, 80, "C", "Verdict", "85% good, and D passes", side="below")
    S.callout((14.1, 2.0, z0 + 1.2), 20, -80, "D", "Drift and trial checks", "simulated; not run on your file", state="notrun", side="above", phone=False)
    S.callout((17.7, 2.0, z0 + 1.8), 40, 70, "E", "Report", "PDF and ZIP", side="below")
    S.callout((20.6, 2.0, z0 + 2.3), 40, -60, "F", "Trained reviewer", "you still need one", side="right")
    return S


TITLE = ("The path one EEG recording takes in SignalQC Cloud: a file, a channel check, a verdict, "
         "simulated extra checks, a report, and the trained reviewer you still need")
CAPTION = "A to F follow one recording. B is in colour because the channel check is the core step. D is simulated."

if __name__ == "__main__":
    print(recording_path().figure(TITLE, "Teaching picture", 1, CAPTION))
