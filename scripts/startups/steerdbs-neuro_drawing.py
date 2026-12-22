"""SteerDBS Neuro signature drawing: the planned deep brain lead with split contacts, steering its pulses toward a target
area and away from a nearby nerve pathway. Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the
one contact segment that is switched on. The gap (no test in people yet) is a ghost box with a not-run callout. H, the dashed safety line between the lead and
the nerve pathway, is the one idea this startup adds: settings that cross it cannot be sent.
Run:  python3 scripts/startups/steerdbs-neuro_drawing.py  (prints the shared hatch patterns, then the figure)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene, defs  # noqa: E402

W, D = 7.0, 6.0
LX, LY = 2.8, 3.8          # where the lead goes in, seen from above
TX, TY = 5.4, 1.9          # centre of the target area (behind and right of the lead)
R = .4                     # lead radius


def scene():
    S = Scene(12, gp=False)
    S.slab(-1.5, -1.5, 16.0, D + 3, .5, grid=1.5)
    z0 = .5
    S.shadow(0, 0, W, D, 1.0, 1.0)

    # a slice of deep brain, drawn as a plain block
    S.sub("deep brain slice")
    S.box(0, 0, z0, W, D, 1.0, key=0)
    top = z0 + 1.001

    # E: the nerve pathway to keep clear, a wall of fibres on the left
    S.sub("nerve pathway")
    S.box(.4, .4, top, .6, 5.2, 3.0, key=5)
    for zz in (.6, 1.2, 1.8, 2.4):
        S.line((1.001, .6, top + zz), (1.001, 5.4, top + zz), "ln-fill", key=5.5)

    # D: the target area, a low column on the right
    S.sub("target area")
    S.cyl("z", (TX, TY), 1.2, top, top + 2.2, key=8, rings=((.8, "ln-fill"), (.4, "ln-fill")))

    # B: the lead, with a ring contact at each end and two levels of three split contacts between
    S.sub("lead")
    S.cyl("z", (LX, LY), R, top + .05, top + 6.6, key=10)
    levels = (.3, .95, 1.6, 2.25)
    for i, zz in enumerate(levels):
        S.cyl("z", (LX, LY), R + .04, top + zz, top + zz + .42, key=11 + i)
    for zz in levels[1:3]:
        for dy in (-.2, .2):
            S.line((LX + R + .04, LY + dy, top + zz), (LX + R + .04, LY + dy, top + zz + .42), "ln", key=14.5)

    # H: the safety line, drawn as a dashed fence between the lead and the pathway. Settings past it cannot be sent.
    S.sub("safety line")
    sx = 1.7
    S.path([(sx, .3, top), (sx, 5.7, top), (sx, 5.7, top + 3.4), (sx, .3, top + 3.4), (sx, .3, top)], "ghost", key=6)
    for yy in (1.4, 2.5, 3.6, 4.7):
        S.line((sx, yy, top), (sx, yy, top + 3.4), "dash", key=6.1)

    # C: the one switched-on segment (the part in focus), facing the target
    zc = top + levels[1]
    S.box(LX + R - .02, LY - .3, zc, .14, .36, .42, cls="focus", key=15)
    S.halo((LX + R + .1, LY - .12, zc + .21), .9)

    # the steered pulses: dashed lines fanning from the segment to the target, none toward the pathway
    for ex, ey, ez in ((4.3, 2.9, .1), (4.4, 2.3, .8), (4.9, 2.9, 1.6), (4.2, 1.9, 1.3)):
        S.path([(LX + R + .14, LY - .12, zc + .21), (ex, ey, top + ez)], "dash", key=500)

    # A: the wire up and over to the chest unit (pulse maker and battery)
    S.sub("chest unit")
    S.tube([(LX, LY, top + 6.6), (LX + .6, LY, top + 7.3), (7.4, 1.6, top + 6.0), (9.2, 1.4, z0 + 2.4)], .16, key=20)
    S.box(8.6, .6, z0, 2.4, 1.8, 2.0, key=21)
    S.flat([(8.6, .599, z0 + .5), (11.0, .599, z0 + .5), (11.0, .599, z0 + 1.5), (8.6, .599, z0 + 1.5)], "tex", key=21.5)

    # F: the clinic tablet that plans the steering, with its screen
    S.sub("clinic tablet")
    S.box(8.4, 3.6, z0, 2.8, 2.0, .22, key=30)
    S.flat([(8.6, 3.8, z0 + .221), (11.0, 3.8, z0 + .221), (11.0, 5.4, z0 + .221), (8.6, 5.4, z0 + .221)], "fd", key=30.5)

    # G: the gap. No test in people has been run. Drawn as a dashed, hatched box: it is not a part.
    S.ghost(12.0, 1.0, z0, 1.8, 2.2, 1.4)

    S.callout((11.0, 1.5, z0 + 1.2), 70, 20, "A", "Chest unit", "pulse maker and battery", side="right", phone=False)
    S.callout((LX, LY, top + 5.0), -60, -10, "B", "Lead", "eight contacts", side="left", phone=False)
    S.callout((LX + R + .1, LY - .12, zc + .3), 110, -100, "C", "Switched-on segment", "faces the target", state="focus", side="right")
    S.callout((TX + 1.2, TY, top + 1.6), 70, -30, "D", "Target area", "where pulses should go", side="right")
    S.callout((.4, 3.0, top + 2.0), -60, 0, "E", "Nerve pathway", "keep pulses away: speech, muscles", side="left")
    S.callout((sx, 5.4, top + .4), -70, 50, "H", "Safety line", "settings past it cannot be sent", side="left")
    S.callout((8.4, 4.6, z0 + .1), -40, 60, "F", "Clinic tablet", "shows the safety line", side="left", phone=False)
    S.callout((13.8, 2.6, z0 + .6), 40, 60, "G", "Tests in people", "not done yet; a gap, not a part", state="notrun", side="right")
    return S


TITLE = ("The planned SteerDBS lead in a slice of deep brain, one contact segment switched on and steering pulses "
         "toward a target area, with a safety line fenced off in front of a nerve pathway")
CAPTION = ("A to F are planned parts and places. H is the safety line the tablet would draw. C is in colour: the one "
           "segment switched on. G is a gap. Each contact's current would be set on its own, so the pulses lean one way.")

if __name__ == "__main__":
    print(defs())
    print(scene().figure(TITLE, "Teaching picture", 1, CAPTION))
