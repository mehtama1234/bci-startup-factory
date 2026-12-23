"""SignalQC Cloud signature drawings (a small fix list for the opening, FIG. 1 and FIG. 2): eight channels of one EEG recording stand as bars on a tray, against the 85% pass line.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the one flat channel, the dead sensor that a
researcher would otherwise find hours into analysis. One more bar is overloaded, so 6 of 8 channels are usable: 75%, under 85%.
The drift and biomarker checks are simulated with fixed numbers, not read from the file, so they are drawn as a ghost."""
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

    # B: the channel check, one bar per channel, eight channels. The front bar is flat: the one part in focus.
    # The second bar is overloaded: far taller than the rest. A thin dashed rail across the tray marks the 85% pass line.
    S.sub("channel check")
    S.line((3.4, 2.0, z0 + .3), (5.2, 2.0, z0 + .3), "dash", key=1)
    S.shadow(5.2, .5, 3.6, 3.0, .8, .8)
    S.box(5.2, .5, z0, 3.6, 3.0, .4, key=2)
    hs = [1.5, 2.9, 1.35, 1.6, 1.25, 1.45, 1.4, .06]
    for i, h in enumerate(hs):
        S.box(5.4 + i * .42, 1.3, z0 + .4, .3, 1.2, h, cls="focus" if i == 7 else "", key=2.5 + i * .01)
    S.line((5.3, 2.9, z0 + .41), (8.7, 2.9, z0 + .41), "dash", key=2.6)
    S.halo((8.49, 1.9, z0 + .42), .9)

    # C: the verdict, a single plate: pass, or needs review
    S.sub("verdict")
    S.line((8.8, 2.0, z0 + .3), (10.0, 2.0, z0 + .3), "dash", key=3)
    S.box(10.0, 1.2, z0, 1.6, 1.6, .5, key=4)
    S.box(10.2, 1.4, z0 + .5, 1.2, 1.2, .2, key=5)

    # D: drift and biomarker checks: simulated with fixed numbers, not from the file: a ghost, never solid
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
    S.callout((8.49, 1.9, z0 + .5), -60, -100, "B", "One flat channel", "sensor may be off", state="focus", side="above")
    S.callout((10.8, 2.0, z0 + .7), -10, 80, "C", "Verdict", "6 of 8 usable: 75%, under 85%", side="below")
    S.callout((14.1, 2.0, z0 + 1.2), 20, -80, "D", "Drift and biomarker checks", "simulated; not run on your file", state="notrun", side="above", phone=False)
    S.callout((17.7, 2.0, z0 + 1.8), 40, 70, "E", "Report", "PDF and ZIP", side="below")
    S.callout((20.6, 2.0, z0 + 2.3), 40, -60, "F", "Trained reviewer", "you still need one", side="right")
    return S


TITLE = ("One EEG recording in SignalQC Cloud: eight channels stand as bars, one flat and one overloaded, so 6 of 8 are "
         "usable and the recording falls under the 85% pass line; then simulated checks, a report and the reviewer you still need")
CAPTION = ("Eight channels. B, the flat one, is in colour. With one more overloaded, 6 of 8 are usable: 75% falls under "
           "the 85% line. D is simulated.")

class FlatScene(Scene):
    """The same kit, drawn face-on: x runs right, y runs down, z is ignored. Used for a still of the check screen."""

    def Q(self, x, y, z):
        return (x * self.k, y * self.k)


def fix_list():
    """FIG. 2: a still of the screen's fix list, using the sample with problems (C3 flat, O1 overloaded).
    The bar shows 6 of 8 usable (75%); C3 is marked to fix, so a hatched stretch runs on to 87.5%, past the 85% line.
    Ink only: the page's one rust mark stays on FIG. 1, so the pass line here is drawn as a heavy ink rule."""
    S = FlatScene(20, gp=False)
    W, H = 24.0, 1.4
    now, then, line = W * 6 / 8, W * 7 / 8, W * .85

    S.sub("bar")
    S.flat([(0, 0, 0), (W, 0, 0), (W, H, 0), (0, H, 0)], "ft e", key=1)
    S.flat([(0, 0, 0), (now, 0, 0), (now, H, 0), (0, H, 0)], "fd e", key=2)
    S.flat([(now, 0, 0), (then, 0, 0), (then, H, 0), (now, H, 0)], "tex e", key=3)
    S.line((then, -.2, 0), (then, H + .2, 0), "dash", key=4)
    S.sub("pass line")
    S.line((line, -1.0, 0), (line, H + .5, 0), "e", key=5)
    S.line((line - .08, -1.0, 0), (line - .08, H + .5, 0), "e", key=5.1)

    # the tiles, one per channel: Fp1, Fp2, C3, C4, P3, P4, O1, O2
    tw, gap, ty, th = 2.6, .4, 3.0, 1.8
    for i in range(8):
        x = i * (tw + gap)
        S.sub("channel tile")
        if i == 2:     # C3: flat, marked to fix: a plain tile with a dashed edge
            S.flat([(x, ty, 0), (x + tw, ty, 0), (x + tw, ty + th, 0), (x, ty + th, 0)], "ft", key=10 + i)
            S.raw(10.5 + i, '<path class="ghost" d="M{0:.1f} {1:.1f}h{2:.1f}v{3:.1f}h-{2:.1f}z"/>'.format(x * 20, ty * 20, tw * 20, th * 20))
            S.line((x + .3, ty + .9, 0), (x + tw - .3, ty + .9, 0), "ln", key=11 + i)
        elif i == 6:   # O1: overloaded, flagged but not marked: hatched, like a button waiting to be tapped
            S.flat([(x, ty, 0), (x + tw, ty, 0), (x + tw, ty + th, 0), (x, ty + th, 0)], "tex e", key=10 + i)
            S.path([(x + .3 + j * .4, ty + (.25 if j % 2 else 1.55), 0) for j in range(6)], "ln", key=11 + i)
        else:          # clean channel
            S.flat([(x, ty, 0), (x + tw, ty, 0), (x + tw, ty + th, 0), (x, ty + th, 0)], "ft e", key=10 + i)
            S.path([(x + .3 + j * .4, ty + (.7 if j % 2 else 1.1), 0) for j in range(6)], "lq", key=11 + i)

    S.callout((now / 2, 0, 0), 0, -34, "A", "Usable now", "6 of 8: 75%", side="above", phone=False)
    S.callout((line, -1.0, 0), 0, -14, "B", "85% pass line", "the bar must reach it", side="above")
    S.callout((then, H / 2, 0), 76, 0, "C", "C3 fixed", "87.5%, clears it", side="right", phone=False)
    S.pts.append((then * 20 + 76 + 190, 0))   # room for C's label, so it is not slid back over the bar
    S.callout((2 * (tw + gap) + tw / 2, ty + th, 0), 0, 30, "D", "C3, flat", "marked to fix", side="below")
    S.callout((6 * (tw + gap) + tw / 2, ty + th, 0), 0, 30, "E", "O1, overloaded", "not marked", side="below", phone=False)
    S.pts.append((0, (ty + th) * 20 + 96))   # room under the tiles for the labels, which do not shrink on a phone
    return S


TITLE2 = ("The fix list on the SignalQC Cloud check screen: a bar shows 6 of 8 channels usable, 75%, under the 85% pass line. "
          "Channel C3, flat, is marked to fix, so a hatched stretch carries the bar to 87.5%, past the line")
CAPTION2 = ("The fix list, drawn from the sample with problems. Marking C3 carries the bar from 75% to 87.5%, past the 85% "
            "line. A preview, not a result.")

def fix_list_small():
    """A small FIG. 2 for the landing page's opening, right under the lede: the same bar and tiles, two callouts only.
    Ink only, like FIG. 2. The sample with problems: 6 of 8 usable (75%); C3 marked, so the bar would reach 87.5%."""
    S = FlatScene(20, gp=False)
    W, H = 24.0, 1.4
    now, then, line = W * 6 / 8, W * 7 / 8, W * .85

    S.sub("bar")
    S.flat([(0, 0, 0), (W, 0, 0), (W, H, 0), (0, H, 0)], "ft e", key=1)
    S.flat([(0, 0, 0), (now, 0, 0), (now, H, 0), (0, H, 0)], "fd e", key=2)
    S.flat([(now, 0, 0), (then, 0, 0), (then, H, 0), (now, H, 0)], "tex e", key=3)
    S.line((then, -.2, 0), (then, H + .2, 0), "dash", key=4)
    S.sub("pass line")
    S.line((line, -1.0, 0), (line, H + .5, 0), "e", key=5)
    S.line((line - .08, -1.0, 0), (line - .08, H + .5, 0), "e", key=5.1)

    tw, gap, ty, th = 2.6, .4, 2.6, 1.6
    for i in range(8):
        x = i * (tw + gap)
        S.sub("channel tile")
        if i == 2:     # C3: flat, marked to fix
            S.flat([(x, ty, 0), (x + tw, ty, 0), (x + tw, ty + th, 0), (x, ty + th, 0)], "ft", key=10 + i)
            S.raw(10.5 + i, '<path class="ghost" d="M{0:.1f} {1:.1f}h{2:.1f}v{3:.1f}h-{2:.1f}z"/>'.format(x * 20, ty * 20, tw * 20, th * 20))
            S.line((x + .3, ty + .8, 0), (x + tw - .3, ty + .8, 0), "ln", key=11 + i)
        elif i == 6:   # O1: overloaded, not marked
            S.flat([(x, ty, 0), (x + tw, ty, 0), (x + tw, ty + th, 0), (x, ty + th, 0)], "tex e", key=10 + i)
            S.path([(x + .3 + j * .4, ty + (.25 if j % 2 else 1.35), 0) for j in range(6)], "ln", key=11 + i)
        else:
            S.flat([(x, ty, 0), (x + tw, ty, 0), (x + tw, ty + th, 0), (x, ty + th, 0)], "ft e", key=10 + i)
            S.path([(x + .3 + j * .4, ty + (.6 if j % 2 else 1.0), 0) for j in range(6)], "lq", key=11 + i)

    S.callout((now / 2, 0, 0), 0, -30, "A", "Usable now", "6 of 8: 75%", side="above", phone=False)
    S.callout((line, -1.0, 0), 0, -10, "B", "85% pass line", "C3 fixed: 87.5%", side="above")
    S.pts.append((W * 20 + 60, 0))
    return S


TITLE3 = ("A small fix list from the SignalQC Cloud check screen: 6 of 8 channels usable, 75%, under the 85% pass line. "
          "Flat channel C3 is marked to fix, so a hatched stretch carries the bar to 87.5%")
CAPTION3 = ("The fix list, small. 6 of 8 usable: 75%, under 85%. Mark C3 and the bar reaches 87.5%. A preview, not a "
            "result; FIG. 2 has the full drawing.")

if __name__ == "__main__":
    print(fix_list_small().figure(TITLE3, "Teaching picture", None, CAPTION3, loupe=False))
    print(recording_path().figure(TITLE, "Teaching picture", 1, CAPTION, first=False))
    print(fix_list().figure(TITLE2, "Teaching picture", 2, CAPTION2, first=False))
