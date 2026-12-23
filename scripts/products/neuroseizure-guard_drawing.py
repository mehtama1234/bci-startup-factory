"""NeuroSeizure Guard signature drawing: two clocks, two windows.
An epilepsy implant races a clock that starts when a seizure starts: it must notice within 100 ms.
A stroke-rehab stimulator races a clock that starts when the arm moves: its nerve pulse must land within 500 ms.
Each typed timing is a post on its own ruler. It lands inside its window, or it misses. Both rulers feed one
gate: both must pass. The result is saved with a fingerprint receipt.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: your detection time, the post on the
seizure ruler. Not connected, so drawn as a ghost: real device or recorded brain data."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def two_clocks():
    S = Scene(15, gp=False)
    S.slab(-1.8, -1.2, 18.6, 6.6, .5, grid=1.5)
    z0 = .5
    top = z0 + .201

    # --- ruler 1: the seizure clock. It starts when a seizure starts; 100 ms sits at x = 5.
    S.sub("seizure ruler")
    S.shadow(0, 0, 10, 1.0, .5, .5)
    S.box(0, 0, z0, 10, 1.0, .2, key=1)
    for i in range(11):
        S.line((i, 0, top), (i, .3 if i % 5 else .55, top), "ln", key=1.2)
    # the seizure starting: a burst of spikes at the left end
    S.sub("seizure starts")
    S.path([(-1.4, .5, top), (-1.1, .5, top + .6), (-.9, .5, top - .1), (-.65, .5, top + 1.1),
            (-.45, .5, top - .2), (-.2, .5, top + 1.5), (0, .5, top - .1), (.2, .5, top)], "ln", key=1.5)
    # the window: 100 ms or less
    S.sub("seizure window")
    S.box(0, .12, top, 5, .76, .3, key=1.6)
    # your detection time: the post, the one part in focus (62 ms lands at 3.1)
    S.sub("your detection time")
    S.box(2.95, .25, top + .3, .3, .5, 1.8, cls="focus", key=1.9)
    S.halo((3.1, .5, top + .02), 1.0)

    # --- ruler 2: the pairing clock. It starts when the arm moves; 500 ms sits at x = 8.
    S.sub("pairing ruler")
    S.shadow(0, 2.8, 10, 1.0, .5, .5)
    S.box(0, 2.8, z0, 10, 1.0, .2, key=3)
    for i in range(11):
        S.line((i, 2.8, top), (i, 3.1 if i % 5 else 3.35, top), "ln", key=3.2)
    # the arm movement starting: a small block standing at the left end
    S.sub("arm movement starts")
    S.box(-1.3, 2.9, z0, .8, .8, .9, key=3.4)
    # the window: 500 ms or less
    S.sub("pairing window")
    S.box(0, 2.92, top, 8, .76, .3, key=3.6)
    # your pulse timing: the post (240 ms lands at 3.84)
    S.sub("your pulse timing")
    S.box(3.7, 3.05, top + .3, .3, .5, 1.8, key=3.9)

    # --- both rulers feed one gate: both must pass
    S.sub("both must pass gate")
    S.tube([(10, .5, z0 + .1), (11.6, .5, z0 + .1), (11.6, 1.4, z0 + .1)], .09, key=5)
    S.tube([(10, 3.3, z0 + .1), (11.6, 3.3, z0 + .1), (11.6, 2.4, z0 + .1)], .09, key=5.1)
    S.shadow(10.9, 1.4, 1.6, 1.0, .5, .5)
    S.box(10.9, 1.4, z0, 1.6, 1.0, 1.1, key=5.5)

    # --- the saved record with its fingerprint receipt
    S.sub("saved record")
    S.tube([(12.5, 1.9, z0 + .2), (14.0, 1.9, z0 + .2)], .1, key=6)
    S.cyl("z", (14.9, 1.9), .8, z0, z0 + 1.4, key=7, rings=((.45, "ln-fill"),))

    # --- real device or recorded brain data is not connected: a ghost box that would feed the rulers
    S.ghost(-1.5, 4.3, z0, 1.6, .9, .9, key=4.5)
    S.line((-.7, 4.3, z0 + .3), (-.7, 3.8, z0 + .3), "dash", key=4.6)

    S.callout((3.1, .25, top + 2.1), -30, -70, "A", "Your detection time", "inside, or it misses", state="focus", side="above")
    S.callout((5.0, .12, top + .3), 60, -60, "B", "Seizure window", "100 ms from onset", side="above")
    S.callout((3.85, 3.3, top + 2.1), -60, 60, "C", "Your pulse timing", "inside, or it misses", side="left")
    S.callout((8.0, 3.68, top + .3), -110, 55, "D", "Pairing window", "500 ms from the movement", side="below", phone=False)
    S.callout((11.7, 2.4, z0 + .6), -20, 60, "E", "Both must pass", "plus seven fixed values", side="below")
    S.callout((14.9, 1.9, z0 + 1.4), -20, -60, "F", "Saved record", "with a receipt", side="above", phone=False)
    S.callout((-1.5, 4.75, z0 + .5), -15, -25, "G", "Device data", "not connected; a gap", state="notrun", side="left")
    return S


TITLE = ("Two clocks in NeuroSeizure Guard: a seizure ruler with a 100 ms window and a pairing ruler with a 500 ms window. "
         "Each typed timing is a post that lands inside its window or misses, and both must pass before a result is saved")
CAPTION = ("A is in colour: a typed timing lands inside its window, or misses it. One clock starts at a seizure, "
           "one at an arm movement. G is a gap.")

if __name__ == "__main__":
    print(two_clocks().figure(TITLE, "Teaching picture", 1, CAPTION))
