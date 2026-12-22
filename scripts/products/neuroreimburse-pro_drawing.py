"""NeuroReimburse signature drawing: the path a batch of insurance claims takes, from a pasted table to a downloadable report.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the claims check (denials and money paid).
A review by a certified medical coder and real insurer contracts is not built, so it is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def claims_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the claims list, a short stack of sheets with ruled rows (one claim per row)
    S.sub("claims list")
    S.shadow(0, .4, 3.2, 3.2, .7, .7)
    for k in range(3):
        S.box(0 + k * .12, .4 + k * .12, z0 + k * .14, 3.0, 3.0, .12, key=k * .1)
    top = z0 + .42 + .001
    for i in range(5):
        y = .9 + i * .48
        S.line((.6, y, top), (2.9, y, top), "ln", key=.5)

    # B: the claims check (the one part in focus): counts denials and money paid against money billed
    S.sub("claims check")
    S.line((3.4, 2.0, z0 + .3), (5.4, 2.0, z0 + .3), "dash", key=1)
    S.box(5.4, 1.3, z0, 1.4, 1.4, .5, key=2)
    S.box(5.55, 1.45, z0 + .5, 1.1, 1.1, .5, cls="focus", key=3)
    S.halo((6.1, 2.0, z0 + .02), 1.5)

    # C: the hospital money check: device price against the hospital payment plus an add-on
    S.sub("hospital money check")
    S.line((6.8, 2.0, z0 + .3), (8.6, 2.0, z0 + .3), "dash", key=4)
    S.shadow(8.6, .6, 2.8, 2.8, .8, .8)
    S.box(8.6, .6, z0, 2.8, 2.8, 1.0, key=5)
    S.box(9.0, 1.0, z0 + 1.0, .8, .8, .9, key=5.5)
    S.box(10.2, 1.0, z0 + 1.0, .8, .8, .5, key=5.6)

    # D: the four-market check (US, EU, UK, Japan trial rules), drawn as four small blocks; it uses fixed made-up numbers
    S.sub("four-market check")
    S.line((11.4, 2.0, z0 + .3), (12.6, 2.0, z0 + .3), "dash", key=6)
    S.shadow(12.6, .6, 2.8, 2.8, .7, .7)
    for i in range(2):
        for j in range(2):
            S.box(12.6 + i * 1.5, .6 + j * 1.5, z0, 1.3, 1.3, .5, key=7 + i + j * .1)

    # E: the report, a PDF page and a ZIP bundle with a fingerprint file
    S.sub("report")
    S.line((15.4, 2.0, z0 + .3), (16.4, 2.0, z0 + .3), "dash", key=8)
    S.box(16.4, 1.0, z0, 1.8, 2.2, .12, key=9)
    S.box(16.6, 1.2, z0 + .12, .2, 1.8, 2.0, key=10)
    for k in range(4):
        zz = z0 + 1.8 - k * .4
        S.line((16.599, 1.45, zz), (16.599, 1.45 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=11)

    # F: review by a certified coder against real insurer contracts is not built: a ghost box, never a solid part
    S.line((18.2, 2.0, z0 + .3), (19.4, 2.0, z0 + .3), "dash", key=12)
    S.ghost(19.4, .9, z0, 2.4, 2.2, 1.4, key=13)

    S.callout((.0, 2.0, z0 + .3), -60, 10, "A", "Claims list", "one claim per row", side="left")
    S.callout((6.1, 2.0, z0 + 1.0), -20, -80, "B", "Claims check", "denials and money paid, ready or hold", state="focus", side="above")
    S.callout((10.0, 3.4, z0 + .8), -30, 70, "C", "Hospital money check", "device price against payment", side="below")
    S.callout((14.0, 2.0, z0 + .5), -10, 80, "D", "Four-market check", "US, EU, UK, Japan; made-up numbers", side="below", phone=False)
    S.callout((17.3, 2.0, z0 + 1.8), 40, -60, "E", "Report", "PDF and ZIP", side="above")
    S.callout((20.6, 2.0, z0 + 1.4), 50, -20, "F", "Coder and insurer review", "not built; a gap", state="notrun", side="right")
    return S


TITLE = ("The path a batch of insurance claims takes in NeuroReimburse: a table, a claims check, a hospital money check, "
         "a four-market check (US, EU, UK, Japan), a report and a review not yet built")
CAPTION = "A to F follow one claims batch. B is in colour because the claims check is the core step. F is a gap."

if __name__ == "__main__":
    print(claims_path().figure(TITLE, "Teaching picture", 1, CAPTION))
