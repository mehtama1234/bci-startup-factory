"""NeuroRedTeam Security Desk signature drawing: eight knocks on one wall.
Built with the house drawkit (scripts/house_drawkit, MIT). Eight lanes run into one tall wall: the safety checks inside
NeuroForge OS. Each lane's block stops against the wall's face. The wall is the one rust part.
The prototype never touches a real device, so the user's own device is drawn as a ghost behind the wall (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def eight_knocks():
    S = Scene(12, gp=False)
    S.slab(-.6, -.6, 17.0, 11.2, .5, grid=1.6)
    z0 = .5
    wx = 4.5  # the wall's face, turned toward the knocks

    # E: the user's own real device sits behind the wall and is never connected: a ghost box, never a solid part
    S.ghost(.4, 2.2, z0, 2.8, 3.4, 2.6, key=0)

    # C: the wall, the safety checks (the one part in focus)
    S.sub("safety checks")
    S.box(wx - .5, -.2, z0, .5, 8.4, .25, key=1)
    S.box(wx - .45, -.15, z0 + .25, .4, 8.3, 1.5, cls="focus", key=2)

    # B: eight lanes, each a dashed track and a small block that stops against the wall
    S.sub("eight attacks")
    for i in range(8):
        y = .3 + i * 1.0
        S.line((12.4, y + .35, z0 + .01), (wx + .7, y + .35, z0 + .01), "dash", key=3 + i * .01)
        S.box(wx + .05, y, z0, .7, .7, .55 + .15 * (i % 2), key=4 + i * .01)

    # A: the fixed attack list, a sheet with eight ruled rows (one per attack), the same every run
    S.sub("attack list")
    S.shadow(12.8, 2.2, 2.6, 3.8, .6, .6)
    S.box(12.8, 2.2, z0, 2.4, 3.6, .14, key=5)
    top = z0 + .14 + .001
    for i in range(8):
        y = 2.5 + i * .4
        S.line((13.15, y, top), (14.8 if i % 3 else 14.2, y, top), "ln", key=5.5)

    # D: the receipt sheet at the end of the run
    S.sub("receipt")
    S.box(7.0, 8.7, z0, 2.6, 1.8, .1, key=6)
    for k in range(3):
        S.line((7.4, 9.05 + k * .5, z0 + .11), (9.2 if k % 2 == 0 else 8.4, 9.05 + k * .5, z0 + .11), "ln", key=6.5)

    S.callout((14.0, 3.0, z0 + .14), 40, -50, "A", "Attack list", "eight, fixed, written by us", side="right")
    S.callout((5.0, 7.6, z0 + .7), -50, 50, "B", "Eight knocks", "each stops at the wall", side="below")
    S.callout((wx - .25, 1.0, z0 + 1.75), 10, -60, "C", "NeuroForge OS safety checks", "every knock tests this wall", state="focus", side="above")
    S.callout((8.3, 9.6, z0 + .1), 60, 40, "D", "Receipt code", "a fingerprint of the result", side="right", phone=False)
    S.callout((1.8, 3.9, z0 + 2.6), -40, -40, "E", "Your real device", "behind the wall; not connected", state="notrun", side="left")
    return S


TITLE = ("Eight knocks on one wall: a fixed attack list, eight attacks that each stop against the NeuroForge OS safety checks, "
         "a receipt code, and a real device behind the wall that is never connected")
CAPTION = ("A to E follow one run. C is in colour because the NeuroForge OS safety checks are what every knock tests. "
           "E is a gap. A teaching picture is a drawing, not a measurement.")

if __name__ == "__main__":
    print(eight_knocks().figure(TITLE, "Teaching picture", 1, CAPTION))
