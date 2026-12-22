"""NeuroReg Copilot signature drawing: one software parts list (an SBOM file) going through the check,
from upload to a downloadable report. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the scan that matches each software library against a built-in list of known flaws.
The patch plan check is not really done yet (the code always marks it as passed), so it is drawn as a ghost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def check_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the uploaded parts list, a standing page listing every software library in the firmware
    S.sub("parts list file")
    S.box(0, 1.0, z0, 1.8, 2.2, .12, key=0)
    S.box(.2, 1.2, z0 + .12, .2, 1.8, 2.2, key=1)
    for k in range(5):
        zz = z0 + 2.0 - k * .38
        S.line((.199, 1.45, zz), (.199, 1.45 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=2)

    # B: the reader, which opens the file and counts the libraries and any flaws already listed
    S.sub("reader")
    S.line((1.8, 2.1, z0 + .3), (3.4, 2.1, z0 + .3), "dash", key=3)
    S.shadow(3.4, .8, 2.4, 2.6, .7, .7)
    S.box(3.4, .8, z0, 2.4, 2.6, 1.2, key=4)
    for k in range(3):
        S.line((3.8 + k * .6, 3.4, z0 + .3), (3.8 + k * .6, 3.4, z0 + .9), "ln", key=4.5)

    # C: the flaw scan (the one part in focus), beside a short stack standing for the built-in list of six known flaws
    S.sub("flaw scan")
    S.line((5.8, 2.1, z0 + .3), (7.4, 2.1, z0 + .3), "dash", key=5)
    S.box(7.4, 1.4, z0, 1.4, 1.4, .5, key=6)
    S.box(7.55, 1.55, z0 + .5, 1.1, 1.1, .5, cls="focus", key=7)
    S.halo((8.1, 2.1, z0 + .02), 1.5)
    for i in range(6):
        S.box(9.3, 1.6, z0 + i * .22, .9, .9, .18, key=7.5 + i * .01)

    # D: four section checks; three are worked out from the file
    S.sub("section checks")
    S.line((10.4, 2.1, z0 + .3), (12.0, 2.1, z0 + .3), "dash", key=8)
    S.shadow(12.0, .9, 2.4, 2.4, .7, .7)
    S.box(12.0, .9, z0, 1.1, 1.1, .8, key=9)
    S.box(13.25, .9, z0, 1.1, 1.1, .6, key=9.1)
    S.box(13.25, 2.15, z0, 1.1, 1.1, .5, key=9.2)

    # E: the patch plan check is not really done: a ghost box, never a solid part
    S.ghost(12.0, 2.15, z0, 1.1, 1.1, .8, key=9.3)

    # F: the report, a short PDF summary and a ZIP bundle sealed with a fingerprint code
    S.sub("report")
    S.line((14.6, 2.1, z0 + .3), (16.6, 2.1, z0 + .3), "dash", key=10)
    S.shadow(16.6, .8, 2.6, 2.6, .7, .7)
    S.box(16.6, .8, z0, 1.2, 1.6, .12, key=11)
    S.box(16.8, 1.0, z0 + .12, .18, 1.2, 1.6, key=12)
    S.box(18.2, 1.6, z0, 1.6, 1.6, .9, key=13)
    S.line((18.2, 2.4, z0 + .9), (19.8, 2.4, z0 + .9), "ln", key=14)

    S.callout((.0, 2.1, z0 + 1.0), -60, 10, "A", "Parts list file", "CycloneDX or SPDX", side="left")
    S.callout((4.6, 2.1, z0 + 1.2), -20, -70, "B", "Reader", "counts the libraries", side="above", phone=False)
    S.callout((8.1, 2.1, z0 + 1.0), -10, 70, "C", "Flaw scan", "six known flaws", state="focus", side="below")
    S.callout((13.8, 1.5, z0 + .8), 70, 60, "D", "Four checks", "pass, or hold for a person", side="below", phone=False)
    S.callout((12.5, 2.7, z0 + .8), 50, -55, "E", "Patch plan check", "placeholder; always shows pass", state="notrun", side="above")
    S.callout((19.0, 2.4, z0 + .9), 40, -30, "F", "Report", "PDF and fingerprinted ZIP", side="right")
    return S


TITLE = ("One parts list through NeuroReg Copilot: the file is read, each library is matched against known flaws, "
         "four checks give pass or hold, and a report is made. The patch plan check is a placeholder that always shows pass")
CAPTION = "A to F follow one parts list. C, the flaw scan, is the main step. E, the patch plan check, is a placeholder: it always shows pass and reads nothing."

if __name__ == "__main__":
    print(check_path().figure(TITLE, "Teaching picture", 1, CAPTION))
