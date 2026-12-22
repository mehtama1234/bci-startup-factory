"""NeuroWellness Claims signature drawing: the path one piece of ad copy takes, from pasted text to a saved result.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the medical-word check, the core step.
A review by a regulatory lawyer is outside the prototype and not done, so it is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def copy_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the pasted ad copy, a single sheet with ruled lines of text
    S.sub("ad copy")
    S.shadow(0, .4, 3.0, 3.2, .7, .7)
    S.box(0, .4, z0, 3.0, 3.2, .12, key=0)
    top = z0 + .12 + .001
    for i in range(5):
        y = .9 + i * .5
        S.line((.5, y, top), (2.5 if i % 2 else 2.0, y, top), "ln", key=.5)

    # B: the medical-word check, a plain word match against a fixed list: the one part in focus
    S.sub("word check")
    S.line((3.2, 2.0, z0 + .3), (5.0, 2.0, z0 + .3), "dash", key=1)
    S.box(5.0, .9, z0, 2.4, 2.4, .4, key=2)
    S.box(5.2, 1.1, z0 + .4, 2.0, 2.0, 1.0, cls="focus", key=3)
    S.halo((6.2, 2.1, z0 + .02), 1.9)

    # C: the rough money check, which uses the shop price plus fixed example numbers
    S.sub("money check")
    S.line((7.4, 2.0, z0 + .3), (9.2, 2.0, z0 + .3), "dash", key=4)
    S.shadow(9.2, .8, 2.4, 2.4, .8, .8)
    S.box(9.2, .8, z0, 2.4, 2.4, 1.4, key=5)
    for k in range(3):
        S.line((9.6, 3.2, z0 + .35 + k * .35), (11.2, 3.2, z0 + .35 + k * .35), "ln", key=5.5)

    # D: the result page and its saved record with a code that shows later changes
    S.sub("result")
    S.line((11.6, 2.0, z0 + .3), (13.4, 2.0, z0 + .3), "dash", key=6)
    S.box(13.4, 1.0, z0, 1.8, 2.2, .12, key=7)
    S.box(13.6, 1.2, z0 + .12, .2, 1.8, 2.0, key=8)
    for k in range(4):
        zz = z0 + 1.8 - k * .4
        S.line((13.599, 1.45, zz), (13.599, 1.45 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=9)

    # E: a regulatory lawyer's review is still needed and is not part of the tool: a ghost box
    S.line((15.2, 2.0, z0 + .3), (17.0, 2.0, z0 + .3), "dash", key=10)
    S.ghost(17.0, .7, z0, 2.8, 2.6, 1.6, key=11)

    S.callout((.0, 2.0, z0 + .2), -60, 10, "A", "Ad copy", "pasted text", side="left")
    S.callout((6.2, 2.1, z0 + 1.4), -20, -80, "B", "Medical-word check", "a plain word match", state="focus", side="above")
    S.callout((10.4, 3.2, z0 + .8), -90, 70, "C", "Money check", "not about your ad; fixed example numbers", side="below")
    S.callout((14.3, 2.0, z0 + 1.8), 40, -60, "D", "Saved result", "with a change-check code", side="above", phone=False)
    S.callout((18.4, 2.0, z0 + 1.6), 40, 70, "E", "Lawyer review", "still needed; a gap", state="notrun", side="right")
    return S


TITLE = ("The path one piece of ad copy takes in NeuroWellness Claims: pasted text, a medical-word check, "
         "a money check that does not read the ad, a saved result and a lawyer review not yet done")
CAPTION = ("A to E follow one piece of ad copy. B is in colour because the word check is the core step. "
           "C checks your price, not your ad. E is a gap.")

if __name__ == "__main__":
    print(copy_path().figure(TITLE, "Teaching picture", 1, CAPTION))
