"""NeuroBoardroom signature drawing: how one funding check is made today, from six typed numbers to a saved record.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the runway model with its four warning rules.
A memo about your own device is not built (the memo always describes one made-up stent), so it is drawn as a ghost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def summary_flow():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the six-number form (you type your own, or keep an example set)
    S.sub("six number form")
    S.shadow(0, .7, 3.0, 2.6, .6, .6)
    S.box(0, .7, z0, 3.0, 2.6, .3, key=0)
    for k in range(6):
        S.line((.4, 1.0 + k * .4, z0 + .301), (2.0, 1.0 + k * .4, z0 + .301), "ln", key=1)

    # B: two example sets, safe and risky, a small stack of sheets
    S.sub("example sets")
    S.shadow(4.4, .9, 2.4, 2.2, .6, .6)
    for k in range(2):
        S.box(4.4, .9, z0 + k * .25, 2.4, 2.2, .2, key=3 + k * .1)
    for k in range(3):
        S.line((4.7, 1.3 + k * .55, z0 + .451), (6.4, 1.3 + k * .55, z0 + .451), "ln", key=3.5)
    S.line((4.4, 2.0, z0 + .2), (3.0, 2.0, z0 + .2), "dash", key=2.5)

    # C: the runway model (the one part in focus) with four warning rules on top
    S.sub("runway model and four rules")
    S.line((3.0, 1.2, z0 + .2), (8.6, 1.2, z0 + .2), "dash", key=5.5)
    S.shadow(8.6, .6, 3.2, 2.8, .8, .8)
    S.box(8.6, .6, z0, 3.2, 2.8, .6, key=6)
    S.box(8.9, .9, z0 + .6, 2.6, 2.2, .9, cls="focus", key=7)
    for k in range(4):
        S.cyl("z", (9.4 + k * .55, 2.0), .18, z0 + 1.5, z0 + 1.75, key=7.5 + k * .01)
    S.halo((10.2, 2.0, z0 + .02), 2.2)

    # D: the investor memo summary, a standing document (always the same made-up stent)
    S.sub("memo summary")
    S.line((11.8, 2.0, z0 + .4), (13.6, 2.0, z0 + .4), "dash", key=8.5)
    S.shadow(13.6, 1.2, 1.6, 1.6, .7, .7)
    S.box(13.6, 1.2, z0, 1.6, 1.6, .2, key=9)
    S.box(14.0, 1.4, z0 + .2, .25, 1.2, 2.6, key=10)
    for k in range(5):
        zz = z0 + 2.5 - k * .42
        S.line((13.999, 1.6, zz), (13.999, 1.6 + (1.0 if k % 2 == 0 else .7), zz), "ln", key=11)

    # G: a memo about your own device, not built yet: a ghost beside the memo
    S.ghost(13.6, -1.0, z0, 1.6, 1.4, 1.2, key=8.8)

    # E: the saved record, a small stored drum (this browser only)
    S.sub("saved record")
    S.line((15.2, 2.0, z0 + .4), (17.4, 2.0, z0 + .4), "dash", key=11.5)
    S.shadow(17.4, .8, 2.4, 2.4, .7, .7)
    S.cyl("z", (18.6, 2.0), 1.1, z0, z0 + 1.6, key=12, rings=((.55, "ln-fill"), (1.1, "ln-fill")))

    S.callout((1.5, 2.0, z0 + .4), -50, 40, "A", "Six numbers", "yours, or an example set", side="left")
    S.callout((5.6, 2.0, z0 + .5), -30, -70, "B", "Example sets", "one safe, one risky", side="above", phone=False)
    S.callout((10.2, 2.0, z0 + 1.75), 40, -110, "C", "Runway check", "four rules, advice for each", state="focus", side="above")
    S.callout((14.1, 2.0, z0 + 2.6), 90, -40, "D", "Memo summary", "always one made-up stent", side="above", phone=False)
    S.callout((14.4, -.3, z0 + 1.2), -40, 45, "G", "Memo on your device", "not built yet; a gap", state="notrun", side="left")
    S.callout((18.6, 3.1, z0 + .8), 60, 15, "E", "Saved record", "this browser only", side="right", phone=False)
    return S


TITLE = ("How NeuroBoardroom makes one funding check today: six typed numbers, a runway check with four rules, "
         "a memo summary about one made-up device and a saved record")
CAPTION = "A to E follow one run. C is in colour because the runway check is the core. G is a gap: not built yet."

if __name__ == "__main__":
    print(summary_flow().figure(TITLE, "Teaching picture", 1, CAPTION))
