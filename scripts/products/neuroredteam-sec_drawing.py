"""NeuroRedTeam Security Desk signature drawing: the path of one red-team run, from a picked device type to a result.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the safety checks that each attack tries to get past.
The prototype never touches a real device, so the user's own device is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def redteam_path():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 23.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the device-type menu, a sheet with seven ruled rows (one per device type the form offers)
    S.sub("device type")
    S.shadow(0, .4, 3.2, 3.2, .7, .7)
    S.box(0, .4, z0, 3.0, 3.0, .14, key=0)
    top = z0 + .14 + .001
    for i in range(7):
        y = .75 + i * .38
        S.line((.4, y, top), (2.6 if i else 1.6, y, top), "ln", key=.5)

    # B: eight fixed attacks, a block of eight small cubes in two rows of four
    S.sub("eight attacks")
    S.line((3.2, 2.0, z0 + .3), (4.8, 2.0, z0 + .3), "dash", key=1)
    S.shadow(4.8, .6, 3.2, 2.8, .7, .7)
    for r in range(2):
        for c in range(4):
            S.box(4.8 + c * .8, .6 + r * 1.5, z0, .6, 1.2, .6 + .15 * ((r + c) % 2), key=2 + (r * 4 + c) * .01)

    # C: the safety checks the attacks try to pass: a wall (the one part in focus)
    S.sub("safety checks")
    S.line((8.2, 2.0, z0 + .3), (9.8, 2.0, z0 + .3), "dash", key=3)
    S.box(9.8, .2, z0, .5, 3.6, .3, key=4)
    S.box(9.85, .25, z0 + .3, .4, 3.5, 1.8, cls="focus", key=5)
    S.halo((10.05, 2.0, z0 + .9), 1.8)

    # D: the result sheet: stopped or got through, a security checklist and a receipt code
    S.sub("result")
    S.line((10.4, 2.0, z0 + .3), (12.4, 2.0, z0 + .3), "dash", key=6)
    S.box(12.4, 1.0, z0, 1.8, 2.2, .12, key=7)
    S.box(12.6, 1.2, z0 + .12, .2, 1.8, 2.0, key=8)
    for k in range(4):
        zz = z0 + 1.8 - k * .4
        S.line((12.599, 1.45, zz), (12.599, 1.45 + (1.2 if k % 2 == 0 else .8), zz), "ln", key=9)

    # E: the user's own real device is never connected: a ghost box, never a solid part
    S.line((14.6, 2.0, z0 + .3), (16.4, 2.0, z0 + .3), "dash", key=10)
    S.ghost(16.4, .9, z0, 2.6, 2.2, 1.4, key=11)

    S.callout((.0, 2.0, z0 + .2), -60, 10, "A", "Device type", "sets the link and threats shown", side="left")
    S.callout((6.0, 3.4, z0 + .7), -30, 70, "B", "Eight attacks", "the same fixed set", side="below")
    S.callout((10.05, 2.0, z0 + 2.1), -20, -80, "C", "Safety checks", "should stop each unsafe input", state="focus", side="above")
    S.callout((13.3, 2.0, z0 + 1.8), 40, -60, "D", "Result", "with a receipt code", side="above", phone=False)
    S.callout((17.7, 2.0, z0 + 1.4), 40, 70, "E", "Your real device", "not connected; a gap", state="notrun", side="right")
    return S


TITLE = ("The path of one NeuroRedTeam run: a device type, eight fixed attacks, the safety checks, "
         "a result with a receipt, and a real device that is never connected")
CAPTION = ("A to E follow one run. C is in colour because the safety checks are what the attacks test. "
           "E is a gap. A teaching picture is a drawing, not a measurement.")

if __name__ == "__main__":
    print(redteam_path().figure(TITLE, "Teaching picture", 1, CAPTION))
