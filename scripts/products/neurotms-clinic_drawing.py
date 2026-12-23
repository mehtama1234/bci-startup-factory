"""NeuroTMS Clinic signature drawing: one plan, two rooms. The clinic room (TMS coil over a head) and the home room
(a tDCS sponge pad) each send their check to one gate. The gate opens, ready, only when both rooms pass.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the gate, the overall verdict.
The prototype never sees a real patient, scan or device, so live device data is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def two_rooms():
    S = Scene(12, gp=False)
    S.slab(-.8, -.8, 20.4, 9.6, .5, grid=1.6)
    z0 = .5

    # A: the clinic room. A head block, with a figure-eight TMS coil (two loops and a handle) above it
    S.sub("clinic room")
    S.shadow(0, 0, 3.4, 3.0, .7, .7)
    S.box(0, 0, z0, 3.4, 3.0, .12, key=0)
    S.box(.6, .5, z0 + .12, 2.2, 2.0, 1.2, key=.5)
    S.ball((1.15, 1.5, z0 + 2.05), .52, key=1.2)
    S.ball((2.25, 1.5, z0 + 2.05), .52, key=1.25)
    S.line((1.7, 1.5, z0 + 2.05), (1.7, 1.5, z0 + 3.3), "ln", key=1.3)

    # B: the home room. A low box with a flat sponge pad on top and a short wire
    S.sub("home room")
    S.shadow(0, 5.0, 3.4, 3.0, .7, .7)
    S.box(0, 5.0, z0, 3.4, 3.0, .12, key=.1)
    S.box(.6, 5.6, z0 + .12, 2.2, 1.8, .6, key=.6)
    S.box(1.0, 6.0, z0 + .72, 1.4, 1.0, .14, key=.9)
    S.path([(2.4, 6.5, z0 + .8), (3.0, 6.6, z0 + 1.1), (3.3, 7.2, z0 + .4)], "ln", key=1.0)

    # C: the gate, the one part in focus. It opens, ready, only when both rooms pass
    S.sub("both rooms gate")
    S.line((3.5, 1.5, z0 + .12), (7.4, 2.9, z0 + .12), "dash", key=2)
    S.line((3.5, 6.5, z0 + .12), (7.4, 5.1, z0 + .12), "dash", key=2.1)
    S.box(7.4, 2.6, z0, .6, .6, 1.9, key=3)
    S.box(7.4, 4.8, z0, .6, .6, 1.9, key=3.1)
    S.box(7.4, 2.6, z0 + 1.9, .6, 2.8, .4, cls="focus", key=6)
    S.halo((7.7, 4.0, z0 + .02), 2.0)

    # D: the saved record in the demo workspace, with a fingerprint code
    S.sub("saved record")
    S.line((8.4, 4.0, z0 + .3), (11.0, 4.0, z0 + .3), "dash", key=7)
    S.shadow(11.0, 2.8, 2.4, 2.4, .7, .7)
    S.cyl("z", (12.2, 4.0), 1.1, z0, z0 + 1.2, key=8, rings=((.4, "ln-fill"), (.8, "ln-fill")))

    # E: readings from a real patient, scan or device are not connected: a ghost box, never a solid part
    S.sub("live device data")
    S.line((13.5, 4.0, z0 + .3), (15.4, 4.0, z0 + .3), "dash", key=9)
    S.ghost(15.4, 2.6, z0, 3.0, 2.8, 1.6, key=10)

    S.callout((1.7, 1.5, z0 + 3.2), -50, 12, "A", "Clinic room", "TMS strength and aim", side="left")
    S.callout((1.7, 6.5, z0 + .86), -60, 20, "B", "Home room", "tDCS current per sponge", side="left")
    S.callout((7.7, 3.6, z0 + 2.3), 60, -45, "C", "Ready only if both pass", "one stop anywhere stops it", state="focus", side="above")
    S.callout((12.2, 5.1, z0 + .6), -20, 70, "D", "Saved record", "with a fingerprint code", side="below")
    S.callout((16.9, 4.0, z0 + 1.6), 40, -60, "E", "Live device data", "not built yet", state="notrun", side="right")
    return S


TITLE = ("One plan, two rooms in NeuroTMS Clinic: the clinic TMS check and the home tDCS check both feed one gate, "
         "which says ready only when both pass, then a saved record, and live device data not built yet")
CAPTION = "A and B are the two rooms of one plan. C says ready only if both pass. E, live device data, is not built."

if __name__ == "__main__":
    print(two_rooms().figure(TITLE, "Teaching picture", 1, CAPTION))
