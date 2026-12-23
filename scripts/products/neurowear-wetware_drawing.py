"""NeuroWear Lab Check signature drawing: six bench numbers held up against lines we drew ourselves.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the line bar, the fixed lines in the code.
Three very different designs (skin, light, living cells) each send up two numbers as rods. Each rod is held against one line.
The eight rules that use fixed example values are set to pass, so they are drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def limit_bar():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 14.6, 8.4, .5, grid=1.5)
    z0 = .5

    # A: a muscle-signal wristband (sEMG), a short ring lying flat
    S.sub("wristband")
    S.shadow(.2, .0, 2.0, 2.0, .6, .6)
    S.cyl("z", (1.2, 1.0), .95, z0, z0 + .5, key=0, rings=((.65, "ln-fill"),))

    # B: an implanted light probe (optrode), a small base with thin shanks
    S.sub("light probe")
    S.shadow(.3, 2.6, 1.8, 1.2, .6, .6)
    S.box(.3, 2.6, z0, 1.8, 1.2, .4, key=1)
    for k in range(4):
        x = .55 + k * .42
        S.line((x, 3.2, z0 + .4), (x, 3.2, z0 + 1.6), "ln", key=1.5)

    # C: an organoid chip (MEA), a flat chip with a small lab-grown cell cluster on top
    S.sub("organoid chip")
    S.shadow(.2, 5.0, 2.0, 1.4, .6, .6)
    S.box(.2, 5.0, z0, 2.0, 1.4, .25, key=2)
    S.ball((1.2, 5.7, z0 + .55), .32, key=2.5)

    # six rods: two numbers from each design, standing up to meet the bar
    S.sub("six numbers")
    tops = (3.5, 3.1, 3.3, 3.0, 3.4, 3.2)
    ys = (.7, 1.3, 2.9, 3.5, 5.3, 5.9)
    for i, (y, t) in enumerate(zip(ys, tops)):
        S.box(4.8, y - .12, z0, .24, .24, t, key=3 + i * .01)
    for y0, y1 in ((.7, 1.3), (2.9, 3.5), (5.3, 5.9)):
        S.line((2.4, (y0 + y1) / 2, z0 + .2), (4.8, (y0 + y1) / 2, z0 + .2), "dash", key=2.9)

    # D: the line bar, one fixed line in the code for each number: the one part in focus
    S.sub("line bar")
    S.box(4.67, .2, z0 + 2.6, .5, 6.2, .26, cls="focus", key=4)
    S.halo((4.92, 3.3, z0 + .02), 1.5)

    # E: eight more rules use fixed example values that are set to pass: a ghost, never a solid part
    S.ghost(7.0, 1.4, z0, 2.2, 3.8, 1.2, key=6)

    # F: the result card, one verdict per design
    S.sub("result")
    S.line((5.3, 3.3, z0 + .3), (10.0, 3.3, z0 + .3), "dash", key=7)
    S.box(10.0, 2.2, z0, 1.8, 2.2, .12, key=8)
    S.box(10.2, 2.4, z0 + .12, .2, 1.8, 2.0, key=9)
    for k in range(3):
        zz = z0 + 1.7 - k * .5
        S.line((10.199, 2.65, zz), (10.199, 2.65 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=10)

    S.callout((.25, 1.0, z0 + .3), -60, -20, "A", "Wristband", "accuracy, delay", side="left")
    S.callout((.3, 3.2, z0 + .3), -60, 10, "B", "Light probe", "light loss, warming", side="left")
    S.callout((.2, 5.7, z0 + .2), -30, 60, "C", "Organoid chip", "oxygen, days of healthy firing", side="left")
    S.callout((4.92, 1.0, z0 + 2.86), 10, -60, "D", "Line bar", "lines we drew, not reviewed", state="focus", side="above")
    S.callout((8.1, 5.0, z0 + 1.2), 20, 60, "E", "8 more rules", "set to pass, not your design", state="notrun", side="below")
    S.callout((10.3, 3.3, z0 + 1.8), 60, -10, "F", "Result", "meets the lines or misses one", side="right", phone=False)
    return S


TITLE = ("Six bench numbers from a wristband, a light probe and an organoid chip stand as rods against one line bar, "
         "beside eight more rules that are set to pass")
CAPTION = ("Each design sends up two numbers. Each number is held against one line we drew ourselves (D). "
           "E is a gap: 8 more rules use fixed values set to pass.")

if __name__ == "__main__":
    print(limit_bar().figure(TITLE, "Teaching picture", 1, CAPTION))
