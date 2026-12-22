"""NeuroTMS Clinic signature drawing: the path one treatment plan takes through the prototype,
from three typed numbers to a saved record.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the overall verdict, ready or stop.
The prototype never sees a real patient, scan or device, so live device data is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def plan_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 8.4, .5, grid=1.5)
    z0 = .5

    # A: the typed plan, a form sheet with three ruled rows (TMS strength, targeting error, home tDCS current)
    S.sub("typed plan")
    S.shadow(0, 1.0, 3.0, 3.6, .7, .7)
    S.box(0, 1.0, z0, 3.0, 3.6, .14, key=0)
    top = z0 + .141
    for i in range(3):
        y = 1.6 + i * 1.0
        S.line((.4, y, top), (2.4, y, top), "ln", key=.5)

    # B: two checks side by side: the clinic TMS check (coil above) and the home tDCS check (sponge pad)
    S.sub("two checks")
    S.line((3.2, 2.8, z0 + .1), (5.4, 2.8, z0 + .1), "dash", key=1)
    S.shadow(5.4, .4, 2.6, 4.8, .8, .8)
    S.box(5.4, .4, z0, 2.6, 2.0, .9, key=2)
    S.box(5.4, 3.2, z0, 2.6, 2.0, .9, key=2.1)
    S.ball((6.3, 1.4, z0 + 1.25), .38, key=2.5)
    S.ball((7.1, 1.4, z0 + 1.25), .38, key=2.55)
    S.box(5.9, 3.7, z0 + .9, 1.6, 1.0, .15, key=2.6)

    # C: the overall verdict (the one part in focus): ready only if both checks pass
    S.sub("overall verdict")
    S.line((8.2, 2.8, z0 + .4), (10.2, 2.8, z0 + .4), "dash", key=3)
    S.box(10.2, 2.0, z0, 1.6, 1.6, .5, key=4)
    S.box(10.4, 2.2, z0 + .5, 1.2, 1.2, .6, cls="focus", key=5)
    S.halo((11.0, 2.8, z0 + .02), 1.7)

    # D: the saved record in the demo workspace, with a fingerprint code
    S.sub("saved record")
    S.line((12.0, 2.8, z0 + .3), (13.8, 2.8, z0 + .3), "dash", key=6)
    S.shadow(13.8, 1.6, 2.4, 2.4, .7, .7)
    S.cyl("z", (15.0, 2.8), 1.1, z0, z0 + 1.2, key=7, rings=((.4, "ln-fill"), (.8, "ln-fill")))

    # E: readings from a real patient, scan or device are not connected: a ghost box, never a solid part
    S.line((16.3, 2.8, z0 + .3), (18.0, 2.8, z0 + .3), "dash", key=8)
    S.ghost(18.0, 1.4, z0, 3.0, 2.8, 1.6, key=9)

    S.callout((0.2, 2.8, z0 + .2), -60, 10, "A", "Three numbers", "strength, aim, current", side="left")
    S.callout((6.7, 1.4, z0 + 1.6), -30, -80, "B", "Two checks", "clinic TMS, home tDCS", side="above")
    S.callout((11.0, 2.8, z0 + 1.1), 40, -70, "C", "Ready or stop", "both checks must pass", state="focus", side="above")
    S.callout((15.0, 3.9, z0 + .6), -20, 70, "D", "Saved record", "with a fingerprint code", side="below")
    S.callout((19.5, 2.8, z0 + 1.6), 40, -60, "E", "Live device data", "not built yet", state="notrun", side="right")
    return S


TITLE = ("The path one treatment plan takes in NeuroTMS Clinic: three typed numbers, two safety checks, "
         "a ready-or-stop verdict, a saved record, and real device data not connected yet")
CAPTION = "A to E follow one plan from typed numbers to a saved record. E, live device data, is not built."

if __name__ == "__main__":
    print(plan_path().figure(TITLE, "Teaching picture", 1, CAPTION))
