"""VenoLink Clinical Suite signature drawing: one case of vein measurements going through the fit check for the
planned Stent-16, then two fixed example results (wear, MRI heating) and a fixed six-item checklist, to a downloadable report.
Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the vein fit check, the only step that reads the user's own numbers.
The multi-site portal and the patient model are not built yet, so they are drawn as a ghost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def fit_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the measurements, a standing page: one row per vein segment (width, narrowing, bend)
    S.sub("vein measurements")
    S.box(0, 1.0, z0, 1.8, 2.2, .12, key=0)
    S.box(.2, 1.2, z0 + .12, .2, 1.8, 2.2, key=1)
    for k in range(4):
        zz = z0 + 1.9 - k * .45
        S.line((.199, 1.45, zz), (.199, 2.85, zz), "ln", key=2)

    # B: the vein fit check (the one part in focus): a vein segment with the planned stent inside it
    S.sub("vein fit check")
    S.line((1.8, 2.1, z0 + .3), (3.0, 2.1, z0 + .3), "dash", key=3)
    S.shadow(3.0, 1.2, 2.8, 1.8, .6, .6)
    S.cyl("x", (2.1, z0 + .9), .9, 3.0, 5.8, key=4)
    S.cyl("x", (2.1, z0 + .9), .5, 3.4, 5.9, cls="focus", key=5)
    S.halo((4.4, 2.1, z0 + .02), 1.7)

    # C, D: two fixed example results; E: a fixed checklist. None of them read the user's numbers
    S.sub("fixed models")
    S.line((5.9, 2.1, z0 + .3), (7.4, 2.1, z0 + .3), "dash", key=6)
    S.shadow(7.4, .0, 3.4, 4.4, .7, .7)
    # C: wear of the stent wires (a fixed example number)
    S.box(7.4, .0, z0, 1.2, 1.2, .9, key=7)
    # D: heating in a 3 tesla MRI scanner
    S.box(7.4, 1.6, z0, 1.2, 1.2, .7, key=8)
    # E: six built-in checklist items, the same for every case, drawn as a stack of thin layers
    for i in range(6):
        S.box(7.4, 3.2, z0 + i * .16, 1.2, 1.2, .12, key=9 + i * .01)

    # F: the result and the report: a PDF report, and a ZIP pack with a check code
    S.sub("report")
    S.line((8.8, 2.1, z0 + .3), (11.6, 2.1, z0 + .3), "dash", key=10)
    S.shadow(11.6, .8, 3.0, 2.6, .7, .7)
    S.box(11.6, .8, z0, 1.2, 1.6, .12, key=11)
    S.box(11.8, 1.0, z0 + .12, .18, 1.2, 1.6, key=12)
    S.box(13.2, 1.6, z0, 1.6, 1.6, .9, key=13)
    S.line((13.2, 2.4, z0 + .9), (14.8, 2.4, z0 + .9), "ln", key=14)

    # G: several hospital sites and a patient model are not built: a ghost box, never a solid part
    S.line((14.8, 2.1, z0 + .3), (16.8, 2.1, z0 + .3), "dash", key=15)
    S.ghost(16.8, 1.0, z0, 2.4, 2.2, 1.2, key=16)

    S.callout((.0, 2.1, z0 + 1.0), -60, 10, "A", "Vein measurements", "one row per segment", side="left")
    S.callout((4.4, 2.1, z0 + 1.8), -10, -70, "B", "Vein fit check", "width, narrowing, bend", state="focus", side="above")
    S.callout((8.0, .6, z0 + .9), -120, 55, "C", "Wire wear", "fixed example number", side="below", phone=False)
    S.callout((8.0, 2.2, z0 + .7), 10, -80, "D", "MRI heating", "fixed example number", side="above", phone=False)
    S.callout((8.0, 3.8, z0 + .9), -20, 95, "E", "Six checklist items", "a fixed list, same every case", side="below")
    S.callout((14.0, 2.4, z0 + .9), 60, -70, "F", "Result and report", "PDF report; ZIP with a check code", side="above", phone=False)
    S.callout((18.0, 2.1, z0 + 1.2), 50, 40, "G", "Several sites, patient model", "not built yet; a gap", state="notrun", side="right")
    return S


TITLE = ("One case of vein measurements through VenoLink Clinical Suite: a vein fit check, two fixed example results, "
         "a fixed checklist, a result and a report. Several sites and a patient model are a gap")
CAPTION = "A to G follow one case. Only B reads your vein file. C and D use fixed numbers unless you change them in the separate try-out panel. E is the same every time. G is a gap."

if __name__ == "__main__":
    print(fit_path().figure(TITLE, "Teaching picture", 1, CAPTION))
