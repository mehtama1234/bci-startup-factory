"""NeuroVAC Diligence Desk signature drawing: one startup's file going through the first-pass check,
from a cap table or data-room summary to a downloadable memo. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the file check, the step that reads the startup's own file in full.
Comparison with other startups is not built yet, so it is drawn as a ghost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def check_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the uploaded file, a standing page: a cap table (who owns what) or a short data-room summary
    S.sub("startup file")
    S.box(0, 1.0, z0, 1.8, 2.2, .12, key=0)
    S.box(.2, 1.2, z0 + .12, .2, 1.8, 2.2, key=1)
    for k in range(5):
        zz = z0 + 2.0 - k * .38
        S.line((.199, 1.45, zz), (.199, 1.45 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=2)

    # B: the file check (the one part in focus): founder share or months of cash
    S.sub("file check")
    S.line((1.8, 2.1, z0 + .3), (3.6, 2.1, z0 + .3), "dash", key=3)
    S.box(3.6, 1.4, z0, 1.4, 1.4, .5, key=4)
    S.box(3.75, 1.55, z0 + .5, 1.1, 1.1, .5, cls="focus", key=5)
    S.halo((4.3, 2.1, z0 + .02), 1.5)

    # C, D, E: one simulation and two money checks side by side, fed from the file check
    S.sub("money models")
    S.line((5.0, 2.1, z0 + .3), (7.0, 2.1, z0 + .3), "dash", key=6)
    S.shadow(7.0, .0, 3.2, 4.4, .7, .7)
    # C: 500 simulated runs to a first test in people: a stack of thin layers
    for i in range(5):
        S.box(7.0, .0, z0 + i * .2, 1.2, 1.2, .16, key=7 + i * .01)
    # D: hospital payment check
    S.box(7.0, 1.6, z0, 1.2, 1.2, .9, key=8)
    # E: cash runway and grants check
    S.box(7.0, 3.2, z0, 1.2, 1.2, .7, key=9)

    # F: the verdict, worth a closer look or hold, and the report: a PDF memo and a ZIP bundle with a fingerprint
    S.sub("report")
    S.line((8.4, 2.1, z0 + .3), (11.4, 2.1, z0 + .3), "dash", key=10)
    S.shadow(11.4, .8, 3.0, 2.6, .7, .7)
    S.box(11.4, .8, z0, 1.2, 1.6, .12, key=11)
    S.box(11.6, 1.0, z0 + .12, .18, 1.2, 1.6, key=12)
    S.box(13.0, 1.6, z0, 1.6, 1.6, .9, key=13)
    S.line((13.0, 2.4, z0 + .9), (14.6, 2.4, z0 + .9), "ln", key=14)

    # G: comparison with other startups is not built: a ghost box, never a solid part
    S.line((14.6, 2.1, z0 + .3), (16.6, 2.1, z0 + .3), "dash", key=15)
    S.ghost(16.6, 1.0, z0, 2.4, 2.2, 1.2, key=16)

    S.callout((.0, 2.1, z0 + 1.0), -60, 10, "A", "Startup file", "cap table or cash summary", side="left")
    S.callout((4.3, 2.1, z0 + 1.0), -80, 70, "B", "File check", "founder share or months of cash", state="focus", side="below")
    S.callout((7.6, .6, z0 + 1.0), -60, -90, "C", "500 simulated runs", "shown, not counted", side="above", phone=False)
    S.callout((7.6, 2.2, z0 + .9), 60, -120, "D", "Hospital payment check", "your device price, fixed costs", side="above", phone=False)
    S.callout((7.6, 3.8, z0 + .7), 90, 70, "E", "Runway check", "your cash and grants, some fixed", side="below", phone=False)
    S.callout((13.8, 2.4, z0 + .9), 60, -60, "F", "Verdict and memo", "PDF memo; ZIP with a fingerprint", side="right")
    S.callout((17.8, 2.1, z0 + 1.2), 40, 70, "G", "Compare with other startups", "not built yet; a gap", state="notrun", side="below")
    return S


TITLE = ("One startup file through NeuroVAC Diligence Desk: a file check, two money checks, "
         "one simulation that is shown but not counted, a verdict and a memo. "
         "Comparison with other startups is a gap")
CAPTION = ("A to G follow one file. B is in colour: it is the only check that uses only your numbers. D and E mix your numbers with fixed example numbers. "
           "B, D and E must all pass. C is shown only. G is a gap.")

if __name__ == "__main__":
    print(check_path().figure(TITLE, "Teaching picture", 1, CAPTION))
