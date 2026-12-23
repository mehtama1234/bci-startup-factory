"""VenoLink Clinical Suite signature drawing: one vein laid out as four measured segments, with the planned Stent-16
held against each one, then two fixed example results (wear, MRI heating) to a report.
The study planning checklist is planned but not built, so it is drawn as a ghost.
Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the planned stent inside the vein, the fit that is checked segment by segment.
The multi-site portal and the patient model are not built yet, so they are drawn as a ghost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def fit_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 25.0, 7.4, .5, grid=1.5)
    z0 = .5
    cz = z0 + 1.0  # the vein's centre height

    # A: the measurements, a standing page: one row per vein segment (width, narrowing, bend)
    S.sub("vein measurements")
    S.box(0, 1.0, z0, 1.8, 2.2, .12, key=0)
    S.box(.2, 1.2, z0 + .12, .2, 1.8, 2.2, key=1)
    for k in range(4):
        zz = z0 + 1.9 - k * .45
        S.line((.199, 1.45, zz), (.199, 2.85, zz), "ln", key=2)

    # B: the vein, laid out as four measured segments of different inside widths, with the planned stent through them
    S.sub("vein segments")
    S.line((1.8, 2.1, z0 + .3), (2.6, 2.1, z0 + .3), "dash", key=3)
    S.shadow(2.6, 1.0, 8.4, 2.2, .6, .6)
    widths = (.62, .78, .86, .98)  # drawn in step with the example case: 3.4, 4.1, 4.6 and 5.2 mm
    x = 2.6
    for i, r in enumerate(widths):
        S.cyl("x", (2.1, cz), r, x, x + 2.0, key=4 + i * .01)
        # a tick on the ground under each joint: each segment is measured on its own
        S.line((x, 3.3, z0), (x, 3.7, z0), "ln", key=3.9)
        x += 2.1
    S.line((x - .1, 3.3, z0), (x - .1, 3.7, z0), "ln", key=3.9)
    S.line((2.6, 3.5, z0), (x - .1, 3.5, z0), "ln", key=3.9)
    # the planned stent: the one part in focus, running the length of the vein
    S.sub("planned stent")
    S.cyl("x", (2.1, cz), .34, 3.0, 10.6, cls="focus", key=5)
    S.halo((6.8, 2.1, z0 + .02), 2.2)

    # D: two fixed example results; they do not read the user's numbers. E: the study checklist, not built: a ghost
    S.sub("fixed models")
    S.line((11.0, 2.1, z0 + .3), (12.4, 2.1, z0 + .3), "dash", key=6)
    S.shadow(12.4, .0, 3.4, 4.4, .7, .7)
    S.box(12.4, .0, z0, 1.2, 1.2, .9, key=7)
    S.box(12.4, 1.6, z0, 1.2, 1.2, .7, key=8)
    S.ghost(12.4, 3.2, z0, 1.2, 1.2, .9, key=9)

    # F: the result and the report: a PDF report, and a ZIP pack with a check code
    S.sub("report")
    S.line((13.8, 2.1, z0 + .3), (15.6, 2.1, z0 + .3), "dash", key=10)
    S.shadow(15.6, .8, 3.0, 2.6, .7, .7)
    S.box(15.6, .8, z0, 1.2, 1.6, .12, key=11)
    S.box(15.8, 1.0, z0 + .12, .18, 1.2, 1.6, key=12)
    S.box(17.2, 1.6, z0, 1.6, 1.6, .9, key=13)
    S.line((17.2, 2.4, z0 + .9), (18.8, 2.4, z0 + .9), "ln", key=14)

    # G: several hospital sites and a patient model are not built: a ghost box, never a solid part
    S.line((18.8, 2.1, z0 + .3), (19.8, 2.1, z0 + .3), "dash", key=15)
    S.ghost(19.8, 1.0, z0, 2.4, 2.2, 1.2, key=16)

    S.callout((.0, 2.1, z0 + 1.0), -60, 10, "A", "Vein measurements", "one row per segment", side="left")
    S.callout((4.6, 2.1, cz + .7), -90, -75, "B", "Four vein segments", "each one measured on its own", side="above", phone=False)
    S.callout((9.6, 2.1, cz + .34), 130, -70, "C", "Planned stent", "held against every segment", state="focus", side="above")
    S.callout((13.0, .6, z0 + .9), -120, 60, "D", "Wear and MRI heating", "fixed example numbers", side="below", phone=False)
    S.callout((13.0, 3.8, z0 + .9), -20, 95, "E", "Study checklist", "planned, not built yet; a gap", state="notrun", side="below")
    S.callout((18.0, 2.4, z0 + .9), 60, -70, "F", "Result and report", "PDF report; ZIP with a check code", side="above", phone=False)
    S.callout((21.0, 2.1, z0 + 1.2), 50, 40, "G", "Several sites, patient model", "not built yet; a gap", state="notrun", side="right")
    return S


TITLE = ("One vein laid out as four measured segments, with the planned stent held against each one. Then two fixed "
         "example results, a result and a report. A study checklist, several sites and a patient model are gaps")
CAPTION = ("The vein is drawn as four segments of different widths. The stent, C, is held against each one, so the weakest segment decides. "
           "Only B and C use your vein file. D uses fixed numbers in the main check; the separate try-out panel does not change B's result. E and G are gaps: not built yet.")

if __name__ == "__main__":
    print(fit_path().figure(TITLE, "Teaching picture", 1, CAPTION))
