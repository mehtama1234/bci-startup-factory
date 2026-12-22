"""NeuroSafety Bench signature drawing: four peak readings from one bench log, each standing under its own fixed limit line.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the one peak that pokes through its line (a hold).
The other three stand under their lines. Testing at an accredited lab is still required and has not been done,
so it is drawn as a ghost (a gap, not a part). The heights are example numbers, not a real log."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

H = 3.4      # the height of every limit line: each column is drawn as a share of its own limit
W = 1.6      # column width and depth


def four_peaks():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.4, 6.6, .5, grid=1.5)
    z0 = .5

    # A: the bench log, a short stack of sheets with ruled rows (one test per row)
    S.sub("bench log")
    S.shadow(0, .6, 3.0, 3.0, .7, .7)
    for k in range(3):
        S.box(0 + k * .12, .6 + k * .12, z0 + k * .14, 2.8, 2.8, .12, key=k * .1)
    top = z0 + .42 + .001
    for i in range(5):
        y = 1.1 + i * .44
        S.line((.6, y, top), (2.7, y, top), "ln", key=.5)
    S.line((3.2, 2.0, z0 + .3), (4.4, 2.0, z0 + .3), "dash", key=1)

    # The limit plane: every peak is drawn as a share of its own limit, so all four limit lines meet at one height
    S.sub("limit line")
    x0, x1, y0, y1, zl = 4.6, 15.4, .6, 3.4, z0 + H
    S.path([(x0, y1, zl), (x0, y0, zl), (x1, y0, zl)], "dash", key=2)
    S.path([(x0, y1, zl), (x1, y1, zl), (x1, y0, zl)], "dash", key=90)
    for (px, py) in ((x0, y1), (x1, y1), (x1, y0)):
        S.line((px, py, z0), (px, py, zl), "dash", key=89)

    # B to D: four peaks (example numbers only)
    cols = [
        ("scanner heat", 1.32, "focus"),   # wire tip warming in MRI: through the line, the one rust part
        ("charger skin", .92, ""),
        ("coil warming", .62, ""),
        ("wire flex", .76, ""),
    ]
    y = 1.2
    for i, (name, share, cls) in enumerate(cols):
        x = 5.2 + i * 2.6
        S.sub(name)
        S.shadow(x, y, W, W, .6, .6)
        S.box(x, y, z0, W, W, share * H, cls=cls, key=10 + i)
        if cls == "focus":
            S.halo((x + W / 2, y + W / 2, z0 + .02), 1.6)

    # E: testing at an accredited lab is still required and not done: a ghost box, never a solid part
    S.sub("lab test")
    S.line((15.6, 2.0, z0 + .3), (17.4, 2.0, z0 + .3), "dash", key=60)
    S.ghost(17.4, .8, z0, 2.8, 2.6, 1.6, key=61)

    S.callout((.0, 2.0, z0 + .3), -60, 10, "A", "Bench log", "up to four readings a row", side="left")
    S.callout((5.6, 1.2, z0 + H * 1.32), -50, -40, "B", "Scanner heat peak", "through its line: hold", state="focus", side="above")
    S.callout((x1, y0, zl), 50, -40, "C", "Limit line", "fixed in the code", side="above")
    S.callout((13.6, 2.0, z0 + H * .76), 70, 30, "D", "Three peaks", "under their lines: pass", side="right", phone=False)
    S.callout((18.8, 2.0, z0 + 1.6), 40, 70, "E", "Accredited lab test", "still needed; a gap", state="notrun", side="right")
    return S


TITLE = ("Four peak readings from one implant bench log, each drawn under its own fixed limit line. "
         "The scanner heat peak pokes through its line. A lab test is still to be done.")
CAPTION = "Each column is a peak drawn as a share of its own limit. B goes through its line, so the run is a hold. E is a gap."

if __name__ == "__main__":
    print(four_peaks().figure(TITLE, "Teaching picture", 1, CAPTION))
