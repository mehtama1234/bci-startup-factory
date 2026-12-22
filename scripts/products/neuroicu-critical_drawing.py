"""NeuroICU Care Desk signature drawing: one quick brain-wave kit, checked in three places (the ICU bed, the shift, home).
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the one kit that has to pass in all three places.
Tests with real nurses and carers have not been done, so they are drawn as a ghost (a gap, not a part)."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def one_kit_three_places():
    S = Scene(12, gp=False)
    S.slab(-1.4, -1.0, 21.4, 9.0, .5, grid=1.5)
    z0 = .5

    # A: the ICU bed, where the kit must reach a clean signal fast and catch silent seizures
    S.sub("ICU bed")
    S.shadow(0, .4, 3.0, 5.0, .7, .7)
    S.box(0, .4, z0, 3.0, .22, 2.3, key=1)              # headboard
    S.box(0, .62, z0, 3.0, 4.6, .8, key=2)              # frame
    S.box(.1, .7, z0 + .8, 2.8, 4.4, .35, key=3)        # mattress
    S.box(.55, .9, z0 + 1.15, 1.9, .9, .25, key=4)      # pillow
    S.box(2.95, 2.0, z0 + .8, .12, 2.2, .7, key=5)      # side rail

    # B: the long shift, a nurses' desk with a clock, where the workload is felt
    S.sub("the shift")
    S.shadow(7.0, 1.0, 3.2, 2.0, .7, .7)
    S.box(7.0, 1.0, z0, 3.2, 2.0, 1.4, key=6)
    S.box(8.5, 1.9, z0 + 1.4, .2, .2, .5, key=7)
    S.cyl("y", (8.6, z0 + 2.75), .85, 1.7, 1.95, key=8)
    face = 1.951
    S.line((8.6, face, z0 + 2.75), (8.6, face, z0 + 3.35), "ln", key=9)
    S.line((8.6, face, z0 + 2.75), (9.05, face, z0 + 2.75), "ln", key=9)

    # C: home, where a family carer fits the headset
    S.sub("home")
    S.shadow(13.4, 1.0, 3.0, 3.0, .7, .7)
    S.box(13.4, 1.0, z0, 3.0, 3.0, 1.8, key=10)
    S.extrude([(1.0, z0 + 1.8), (4.0, z0 + 1.8), (2.5, z0 + 3.0)], "x", 13.4, 16.4, key=11)
    S.flat([(14.5, 4.001, z0), (15.2, 4.001, z0), (15.2, 4.001, z0 + 1.1), (14.5, 4.001, z0 + 1.1)], "fd", key=12)

    # the dashed paths: the same kit goes to all three places
    S.sub("one kit")
    for to in ((3.2, 4.2), (8.6, 3.2), (13.4, 3.6)):
        S.line((9.1, 5.4, z0 + .01), (to[0], to[1], z0 + .01), "dash", key=.5)

    # D: the one kit, a case with a headset (the one part in focus)
    S.box(8.0, 5.4, z0, 2.2, 1.5, .5, cls="focus", key=13)
    arc = [(9.1 + .8 * math.cos(t), 6.15, z0 + .5 + .8 * math.sin(t)) for t in (math.pi * i / 10 for i in range(11))]
    S.tube(arc, .08, key=14, cls="focus")
    S.halo((9.1, 6.15, z0 + .02), 1.9)

    # E: tests with real nurses and carers have not been done: a ghost box, never a solid part
    S.sub(None)
    S.ghost(17.4, 1.4, z0, 1.6, 1.6, 2.0, key=15)

    S.callout((1.5, 1.2, z0 + 1.4), -40, -50, "A", "ICU bed", "clean signal in 6 min", side="above")
    S.callout((8.6, 1.95, z0 + 3.4), -10, -40, "B", "The shift", "workload 65 or less", side="above")
    S.callout((14.9, 2.5, z0 + 3.0), 20, -40, "C", "Home", "carer fits it in 5 min", side="above")
    S.callout((9.1, 6.15, z0 + .5), -30, 60, "D", "One kit", "must pass all three", state="focus", side="below")
    S.callout((18.2, 3.0, z0 + 1.0), 40, 50, "E", "Tests with staff", "not done; a gap", state="notrun", side="right")
    return S


TITLE = ("One quick brain-wave kit checked in three places: an ICU bed, a nurses' desk with a shift clock, and a home, "
         "with tests with nurses and carers not yet done")
CAPTION = ("D is one kit. It is ready only if A, B and C all pass. Ready means it meets our unreviewed planning limits, "
           "not that it is clinically ready. E is a gap.")

if __name__ == "__main__":
    print(one_kit_three_places().figure(TITLE, "Teaching picture", 1, CAPTION))
