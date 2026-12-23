"""RapidEEG ICU's signature drawing: an intensive care bed, a dry headband lifted above the patient's head, a bedside
hub that asks and a remote brain doctor's screen that answers. Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the
headband's dry sensor pods. The gap (no test in people yet) is a ghost box with a not-run callout.
This is a teaching picture, not a design."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

HX, HY, HR = 1.25, 1.6, 1.0     # the patient's head: centre and radius
LIFT = 2.6                      # how far the headband is lifted above the head, exploded-view style


def bed_scene():
    S = Scene(14, gp=False)
    S.slab(-1.5, -1.5, 19.5, 8.5, .5, grid=1.5)
    z0 = .5

    # B: the bed, a pillow, a blanket and the patient's head
    S.shadow(0, 0, 6.2, 3.2, 1.0, 1.0)
    S.sub("bed")
    S.box(0, 0, z0, 6.2, 3.2, 1.3, key=0)
    bt = z0 + 1.3
    S.box(.25, .4, bt, 1.9, 2.4, .35, key=1)
    S.box(2.3, .2, bt, 3.7, 2.8, .5, key=1.5)
    S.path([(2.3, 1.6, bt + .501), (6.0, 1.6, bt + .501)], "ln-fill", key=1.6)
    hz = bt + .35 + HR
    S.sub("patient's head")
    S.ball((HX, HY, hz), HR, key=2)

    # A: the dry headband, lifted above the head; its sensor pods are the one part in rust
    zb = hz + LIFT
    ring = [(HX + 1.35 * math.cos(math.radians(t)), HY + 1.35 * math.sin(math.radians(t)), zb) for t in range(-60, 161, 15)]
    for (px, py) in ((HX - 1.1, HY + 1.0), (HX + 1.25, HY - .5)):
        S.line((px, py, hz + .3), (px, py, zb - .1), "dash", key=3)
    S.sub("band strap")
    S.tube(ring, .12, key=4)
    S.sub("dry sensor pods")
    for t in range(-45, 160, 34):
        a = math.radians(t)
        S.cyl("z", (HX + 1.35 * math.cos(a), HY + 1.35 * math.sin(a)), .28, zb - .1, zb + .18, cls="focus", key=5 + t / 1000)
    S.halo((HX, HY, zb - .1), 2.1)

    # C: the bedside hub, joined to the band by a cable, with a trace on its screen
    mx, my = 8.0, -.2
    S.shadow(mx, my, 2.4, 1.8, .8, .8)
    S.sub("bedside hub")
    S.box(mx, my, z0, 2.4, 1.8, 3.2, key=10)
    S.flat([(mx + .25, my + 1.801, z0 + 1.2), (mx + 2.15, my + 1.801, z0 + 1.2), (mx + 2.15, my + 1.801, z0 + 2.9), (mx + .25, my + 1.801, z0 + 2.9)], "fd", key=10.5)
    S.path([(mx + .4, my + 1.81, z0 + 2.1), (mx + .8, my + 1.81, z0 + 2.4), (mx + 1.1, my + 1.81, z0 + 1.8), (mx + 1.5, my + 1.81, z0 + 2.5), (mx + 2.0, my + 1.81, z0 + 2.1)], "ln-fill", key=10.6)
    S.tube([(HX + .7, HY - 1.15, zb), (3.6, -.9, zb - .4), (6.4, -.9, z0 + 4.4), (mx + .9, my + .6, z0 + 3.2)], .1, key=11)

    # D: the remote brain doctor's screen, reached over a dashed link (not a cable)
    lx, ly = 15.0, 3.6
    S.sub("remote doctor's screen")
    S.box(lx, ly, z0, 2.4, 1.6, .15, key=20)
    S.box(lx, ly, z0 + .15, 2.4, .15, 1.6, key=21)
    S.flat([(lx + .2, ly + .151, z0 + .45), (lx + 2.2, ly + .151, z0 + .45), (lx + 2.2, ly + .151, z0 + 1.55), (lx + .2, ly + .151, z0 + 1.55)], "fd", key=21.5)
    S.path([(lx + .4, ly + .16, z0 + 1.0), (lx + .8, ly + .16, z0 + 1.2), (lx + 1.1, ly + .16, z0 + .7), (lx + 1.5, ly + .16, z0 + 1.3), (lx + 2.0, ly + .16, z0 + 1.0)], "ln-fill", key=21.6)
    S.path([(mx + 2.4, my + 1.0, z0 + 3.0), (13.0, 1.6, z0 + 2.8), (lx + 1.2, ly, z0 + 1.7)], "dash", key=22)

    # E: what has not been done: a test in people (a gap, not a part)
    S.sub("test in people")
    S.ghost(7.0, 3.6, z0, 3.0, 2.2, 1.1, key=30)

    S.callout((HX - 1.3, HY + .5, zb), -70, 0, "A", "Dry headband", "a nurse fits it, no gel", state="focus", side="left")
    S.callout((HX - .7, HY + .7, hz), -85, 0, "B", "Patient in a coma", "cannot show a seizure", side="left", phone=False)
    S.callout((mx + 2.4, my + .6, z0 + 2.6), 40, 0, "C", "Bedside hub", "asks, never says no seizure", side="right")
    S.callout((lx + 2.4, ly + .1, z0 + 1.4), 40, 0, "D", "Remote brain doctor", "signs the only answer", side="right")
    S.callout((8.5, 5.8, z0), 0, 40, "E", "Test in people", "not done yet", state="notrun", side="below")
    x0 = min(p[0] for p in S.pts)
    x1 = max(p[0] for p in S.pts)
    S.pts += [(x0 - 40, 0), (x1 + 40, 0)]
    return S


TITLE = "An intensive care bed with a dry headband lifted above the patient's head, a bedside hub, a remote doctor's screen and a test not yet run"
CAPTION = "The nurse fits A, the hub C asks, the doctor D answers. A is in colour: the part the idea is built round."

if __name__ == "__main__":
    print(bed_scene().figure(TITLE, "Teaching picture", 1, CAPTION))
