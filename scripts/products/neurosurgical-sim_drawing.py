"""Neurosurgical Sim signature drawing: the bar rests on ten posts.
A robot implant plan goes to the next cadaver session only if all ten limits hold: five for robot accuracy, five for
cadaver practice. Posts fed by typed numbers are solid. Posts that rest on fixed example values are drawn as ghosts
(stand-ins, not data). Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the bar, the verdict
that needs all ten. Real lab reports are never connected, so they are drawn as a ghost too."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

# Row of five posts per check: True = a number the team types, False = a fixed example value (a stand-in).
ROBOT = [True, True, False, False, False]      # R1 position error, R2 vessel gap typed; R3 to R5 fixed
CADAVER = [True, True, True, False, False]     # C1 surgeons, C2 time, C3 height typed; C4, C5 fixed


def ten_posts():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.4, 21.4, 7.6, .5, grid=1.5)
    z0 = .5
    H = 2.4          # post height
    P = .5           # post width
    X0, DX = 5.2, .95
    YR, YC = .5, 3.4  # the robot row and the cadaver row

    # A: the plan form where the team types its numbers: a tilted sheet with three entry lines
    S.sub("plan form")
    S.shadow(0, 1.0, 2.6, 2.4, .7, .7)
    S.box(0, 1.0, z0, 2.6, 2.4, .2, key=0)
    S.box(.4, 1.2, z0 + .2, .25, 2.0, 2.4, key=1)
    for k in range(3):
        zz = z0 + 2.1 - k * .65
        S.line((.399, 1.5, zz), (.399, 2.9, zz), "ln", key=2)

    # typed numbers run from the form to the solid posts only
    S.sub("typed posts")
    for row, y in ((ROBOT, YR), (CADAVER, YC)):
        for i, typed in enumerate(row):
            if typed:
                x = X0 + i * DX
                S.line((2.6, 2.2, z0 + .1), (x, y + P / 2, z0 + .1), "ln", key=2.5)

    # B: posts fed by typed numbers (solid). C: posts resting on fixed example values (ghosts)
    for row, y in ((ROBOT, YR), (CADAVER, YC)):
        for i, typed in enumerate(row):
            x = X0 + i * DX
            if typed:
                S.sub("typed posts")
                S.shadow(x, y, P, P, .5, .5)
                S.box(x, y, z0, P, P, H, key=3 + x + y)
            else:
                S.sub("stand-in posts")
                S.ghost(x, y, z0, P, P, H, key=3 + x + y)

    # D: the bar (the one part in focus): two beams joined at both ends, resting on all ten posts.
    # One crossed limit and the bar has nothing to rest on: the verdict is a hold.
    S.sub("verdict bar")
    bx0, bx1 = X0 - .2, X0 + 4 * DX + P + .2
    T = .28
    S.box(bx0, YR - .1, z0 + H, bx1 - bx0, P + .2, T, cls="focus", key=40)
    S.box(bx0, YC - .1, z0 + H, bx1 - bx0, P + .2, T, cls="focus", key=41)
    S.box(bx0, YR + P + .1, z0 + H, .5, YC - YR - P - .2, T, cls="focus", key=40.5)
    S.box(bx1 - .5, YR + P + .1, z0 + H, .5, YC - YR - P - .2, T, cls="focus", key=40.6)

    # E: the saved record with its check code: a short stack of sheets, fed from the bar
    S.sub("saved record")
    S.line((bx1, 2.2, z0 + .1), (12.6, 2.2, z0 + .1), "ln", key=6.5)
    for k in range(3):
        S.box(12.6, 1.3, z0 + k * .25, 2.2, 1.8, .2, key=20 + k * .1)

    # F: real cadaver lab reports and surgeon sign-off: never connected, so a ghost box joined by a dashed line
    S.line((14.8, 2.2, z0 + .3), (16.6, 2.2, z0 + .3), "dash", key=19.9)
    S.ghost(16.6, 1.4, z0, 2.4, 1.6, 1.0, key=21)

    S.callout((.4, 2.2, z0 + 2.3), -40, -24, "A", "Typed plan", "five numbers and two names", side="left")
    S.callout((X0 + P / 2, YC + P, z0 + H * .4), -70, 60, "B", "Typed posts", "five limits fed by your numbers", side="below")
    S.callout((X0 + 4 * DX + P / 2, YR, z0 + H * .5), 70, -40, "C", "Stand-in posts", "on six fixed example values", state="notrun", side="right")
    S.callout((X0 + 2 * DX + P / 2, YR + P / 2, z0 + H + .28), 20, -70, "D", "The bar", "go only if all ten hold", state="focus", side="above")
    S.callout((13.7, 2.2, z0 + .7), 30, 60, "E", "Saved record", "printable, with a check code", side="below")
    S.callout((17.8, 2.2, z0 + 1.0), 40, -40, "F", "Real lab reports", "not connected; a gap", state="notrun", side="right")
    return S


TITLE = ("The verdict in Neurosurgical Sim rests on ten limits: a typed plan feeds five solid posts, five more posts are "
         "stand-ins resting on six fixed example values, one bar rests on all ten, then a saved record, and real lab "
         "reports that are not connected")
CAPTION = ("A drawing to explain, not a screenshot. The bar is in colour because it needs all ten posts. Five posts are "
           "stand-ins today, resting on six fixed example values. F is not built.")

if __name__ == "__main__":
    print(ten_posts().figure(TITLE, "Teaching picture", 1, CAPTION))
