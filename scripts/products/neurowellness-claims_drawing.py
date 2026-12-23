"""NeuroWellness Claims signature drawing: one word lifted out of a sheet of ad copy.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the flagged word, lifted out of its line.
The idea only this product has: an ad is a sheet of ordinary words, and one listed word is lifted out, held against a
fixed list of 19, and given a gentler wording. Phrases not on the list, and a lawyer's review, are drawn as ghosts
(gaps, not parts)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def lifted_word():
    S = Scene(13, gp=False)
    S.slab(-1.2, -1.2, 20.6, 8.2, .5, grid=1.5)
    z0 = .5

    # A: the ad copy, one sheet with four lines of word blocks. Line 3 has an empty slot where the word was.
    S.sub("ad copy")
    S.shadow(0, .2, 6.4, 4.4, .7, .7)
    S.box(0, .2, z0, 6.4, 4.4, .1, key=0)
    top = z0 + .1
    rows = [(.6, [1.4, .9, 1.6, 1.1]), (1.5, [.8, 1.7, 1.2, 1.0]), (2.4, [1.2, None, 1.5]), (3.3, [1.6, 1.0, 1.4])]
    for y, words in rows:
        x = .5
        for w in words:
            if w is None:
                # the empty slot the flagged word came from: a dashed outline on the sheet
                S.path([(x, y, top + .001), (x + 1.3, y, top + .001), (x + 1.3, y + .5, top + .001),
                        (x, y + .5, top + .001), (x, y, top + .001)], "dash", key=.4)
                x += 1.3 + .25
                continue
            S.box(x, y, top, w, .5, .06, key=.5)
            x += w + .25

    # B: the flagged word, lifted out of line 3 and held above it: the one part in rust
    S.sub("flagged word")
    S.line((3.05, 2.65, top), (3.05, 2.65, top + 2.6), "dash", key=1)
    S.box(2.2, 2.3, top + 2.6, 1.7, .7, .5, cls="focus", key=2)
    S.halo((3.05, 2.65, top + 2.6), 1.25)

    # C: the fixed list of 19 words, a stack of 19 thin tiles
    S.sub("word list")
    S.line((3.9, 2.65, top + 2.8), (8.2, 2.65, top + 2.8), "dash", key=3)
    S.shadow(8.2, 1.9, 1.8, 1.5, .6, .6)
    S.box(8.2, 1.9, z0, 1.8, 1.5, 2.28, key=4)
    for i in range(1, 19):
        zz = z0 + i * .12
        S.line((8.2, 3.4, zz), (10.0, 3.4, zz), "ln", key=4.5)

    # D: the suggested gentler wording, a small card with two lines
    S.sub("suggested wording")
    S.line((10.0, 2.65, z0 + 1.2), (12.2, 2.65, z0 + 1.2), "dash", key=5)
    S.shadow(12.2, 1.8, 2.6, 1.8, .6, .6)
    S.box(12.2, 1.8, z0, 2.6, 1.8, .1, key=6)
    for k, w in enumerate((1.9, 1.3)):
        yy = 2.3 + k * .6
        S.line((12.5, yy, z0 + .101), (12.5 + w, yy, z0 + .101), "ln", key=6.5)

    # E: phrases that are not on the list, like "reduces anxiety": the check does not see them. A ghost.
    S.ghost(1.0, 5.2, z0, 4.4, 1.2, .5, key=7)

    # F: a regulatory lawyer's review is still needed and is not part of the tool. A ghost.
    S.line((14.8, 2.7, z0 + .3), (15.8, 2.7, z0 + .3), "dash", key=8)
    S.ghost(15.8, 1.6, z0, 2.6, 2.2, 1.6, key=9)

    S.callout((.4, 1.0, top), -60, 20, "A", "Your ad copy", "ordinary words, pasted in", side="left")
    S.callout((3.05, 2.65, top + 3.1), -10, -50, "B", "One listed word", "lifted out, like \u201ctreats\u201d", state="focus", side="above")
    S.callout((9.1, 2.6, z0 + 2.28), 50, -30, "C", "The list of 19", "words and phrases, fixed in the code; no lawyer has read it", side="right", phone=False)
    S.callout((13.5, 3.6, z0 + .1), 0, 70, "D", "Gentler wording", "from a fixed table; use only if true", side="below", phone=False)
    S.callout((3.2, 6.4, z0 + .25), -40, 50, "E", "Phrases not on the list", "like \u201creduces anxiety\u201d; missed; a gap", state="notrun", side="below")
    S.callout((17.1, 2.7, z0 + 1.6), 40, -50, "F", "Lawyer review", "still needed; a gap", state="notrun", side="right")
    return S


TITLE = ("One word lifted out of a sheet of ad copy in NeuroWellness Claims: a listed word held against a fixed list of 19 "
         "words and phrases, a gentler wording, and two gaps: phrases not on the list, and a lawyer review not yet done")
CAPTION = ("B is in colour: the check lifts out single listed words, nothing more. C is a fixed list. "
           "E and F are gaps the check does not cover.")

if __name__ == "__main__":
    print(lifted_word().figure(TITLE, "Teaching picture", 1, CAPTION))
