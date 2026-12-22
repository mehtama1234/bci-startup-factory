"""VagusPulse Bio's signature drawing: a cuff on the vagus nerve in the neck, wired to a small implant with a heart-rate
watchdog, and a clinician tablet. Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the nerve
cuff, which sends each pulse and reads the nerve's reply. The gap (no test in people yet) is a ghost box with a not-run
callout. This is a teaching picture, not a design."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

NY, NZ = 2.0, 1.9        # the nerve's centre line (y, z); it runs along x
NR = .7                 # nerve radius
CX0, CX1 = 4.6, 6.8      # the cuff's two ends along the nerve


def nerve_scene():
    S = Scene(17, gp=False)
    S.slab(-1.5, -1.5, 16.0, 11.0, .5, grid=1.5)
    z0 = .5

    # A: the vagus nerve, a long round bundle of fibres, raised on two soft supports
    S.sub("vagus nerve")
    for sx in (1.2, 9.4):
        S.box(sx, NY - .5, z0, .8, 1.0, NZ - NR - z0 + .05, key=sx + NY)
    S.cyl("x", (NY, NZ), NR, 0, 12, key=8, rings=((.18, "ln-fill"), (.36, "ln-fill")))

    # B: the nerve cuff, the one part in focus; it wraps the nerve and is drawn over it
    S.sub("nerve cuff")
    S.cyl("x", (NY, NZ), NR + .3, CX0, CX1, cls="focus", key=20, rings=((NR, "ln-fill"),))
    S.halo(((CX0 + CX1) / 2, NY, z0), 1.9)

    # C: the small implant, joined to the cuff by a lead
    ix, iy = 7.6, 5.6
    S.shadow(ix, iy, 3.4, 2.0, .6, .6)
    S.sub("small implant")
    S.box(ix, iy, z0, 3.4, 2.0, .9, key=30)
    S.tube([((CX0 + CX1) / 2, NY + NR + .3, NZ - .3), ((CX0 + CX1) / 2 + .6, 4.0, z0 + .3), (ix + .1, iy + .8, z0 + .4)], .14, key=25)

    # D: the heart-rate watchdog, a separate chip on top of the implant
    S.sub("heart-rate watchdog")
    S.box(ix + 2.0, iy + .4, z0 + .9, 1.0, 1.0, .35, key=32)
    S.path([(ix + .3, iy + 1.2, z0 + .901), (ix + .8, iy + 1.2, z0 + .901), (ix + 1.0, iy + .8, z0 + .901),
            (ix + 1.2, iy + 1.6, z0 + .901), (ix + 1.4, iy + 1.2, z0 + .901), (ix + 1.8, iy + 1.2, z0 + .901)], "ln-fill", key=31)

    # E: the clinician tablet, outside the body
    tx, ty = 1.0, 6.2
    S.shadow(tx, ty, 3.6, 2.4, .5, .5)
    S.sub("clinician tablet")
    S.box(tx, ty, z0, 3.6, 2.4, .3, key=40)
    S.flat([(tx + .3, ty + .3, z0 + .301), (tx + 3.3, ty + .3, z0 + .301), (tx + 3.3, ty + 2.1, z0 + .301), (tx + .3, ty + 2.1, z0 + .301)], "fd", key=40.5)
    S.path([(tx + .6, ty + 1.6, z0 + .302), (tx + 1.4, ty + 1.0, z0 + .302), (tx + 2.2, ty + 1.0, z0 + .302), (tx + 3.0, ty + 1.6, z0 + .302)], "ln-fill", key=40.6)

    # F: what has not been done: a test in people (a gap, not a part)
    S.sub("test in people")
    S.ghost(12.2, 6.6, z0, 2.0, 2.4, 1.4, key=60)

    S.callout((.8, NY + NR, NZ), -60, 30, "A", "Vagus nerve", "in the neck", side="left")
    S.callout((CX0 + .6, NY, NZ + NR + .3), -10, -80, "B", "Nerve cuff", "pulses in, nerve reply back", state="focus", side="above")
    S.callout((ix + 1.6, iy + 2.0, z0 + .2), -90, 50, "C", "Small implant", "makes and times pulses", side="below")
    S.callout((ix + 3.0, iy + 1.0, z0 + 1.1), 70, 20, "D", "Heart-rate watchdog", "stops pulses if the heart slows", side="right", phone=False)
    S.callout((tx, ty + 1.2, z0 + .3), -40, 30, "E", "Clinician tablet", "sets the dose window", side="left", phone=False)
    S.callout((14.2, 7.8, z0 + .7), 30, 50, "F", "Test in people", "not run; not a part", state="notrun", side="below")
    x0 = min(p[0] for p in S.pts)
    x1 = max(p[0] for p in S.pts)
    S.pts += [(x0 - 40, 0), (x1 + 40, 0)]
    return S


TITLE = "A cuff on the vagus nerve in the neck, wired to a small implant with a heart-rate watchdog, a clinician tablet and a test not yet run"
CAPTION = "A to E show how the parts could work together. B is in colour: the cuff that pulses and listens."

if __name__ == "__main__":
    print(nerve_scene().figure(TITLE, "Teaching picture", 1, CAPTION))
