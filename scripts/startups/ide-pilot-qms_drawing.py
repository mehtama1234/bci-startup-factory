"""IDE-Pilot QMS signature drawing: one safety record moving down a bench, from a written requirement, to a lab test,
to a reviewer's sign-off, into one sealed bundle (document list not yet known). Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the sealed bundle. The review by the US regulator (FDA) has not happened, so it is drawn as a ghost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def bench():
    S = Scene(13, gp=False)
    S.slab(-1, -.5, 21, 6.5, .5, grid=1.5)
    z = .5

    # A: requirements, a tray of written cards
    S.sub("requirements")
    S.shadow(.5, 1.5, 3, 2.6, .7, .7)
    S.box(.5, 1.5, z, 3, 2.6, .35, key=10)
    for i in range(3):
        S.box(.9 + i * .15, 1.8 + i * .12, z + .35 + i * .16, 2.2, 1.9, .14, key=11 + i)
    top = z + .35 + 3 * .16
    for j in range(3):
        y = 2.3 + j * .45
        S.path([(1.5, y, top + .001), (2.9, y, top + .001)], "ln", key=14)

    # B: the bench test, a lab instrument with a probe and a small screen
    S.sub("bench test")
    S.shadow(5, 1.5, 3, 2.6, .9, .9)
    S.box(5, 1.5, z, 3, 2.6, 1.3, key=20)
    S.flat([(8.001, 1.9, z + .35), (8.001, 3.7, z + .35), (8.001, 3.7, z + 1.05), (8.001, 1.9, z + 1.05)], "tex", key=20.5)
    S.cyl("z", (6.5, 2.8), .45, z + 1.3, z + 2.2, key=21, rings=((.22, "ln-fill"),))
    S.box(6.2, 2.5, z + 2.2, .6, .6, .25, key=22)

    # C: the sign-off, a small desk with a stamp
    S.sub("sign-off")
    S.shadow(9.6, 1.8, 2.4, 2.1, .6, .6)
    S.box(9.6, 1.8, z, 2.4, 2.1, .5, key=30)
    S.box(10.0, 2.1, z + .5, 1.5, 1.2, .06, key=31)
    S.cyl("z", (10.8, 2.7), .35, z + .56, z + .9, key=32)
    S.cyl("z", (10.8, 2.7), .12, z + .9, z + 1.6, key=33, rings=())
    S.ball((10.8, 2.7, z + 1.75), .22, key=34)

    # D: the links, one tube tying each step to the next
    S.sub("links")
    S.tube([(2.0, 4.6, z + .25), (2.0, 4.9, z + .25), (6.5, 4.9, z + .25), (6.5, 4.6, z + .25)], .13, key=40)
    S.tube([(6.5, 4.6, z + .25), (6.5, 4.9, z + .25), (10.8, 4.9, z + .25), (10.8, 4.4, z + .25)], .13, key=41)
    S.tube([(10.8, 4.4, z + .25), (10.8, 4.9, z + .25), (14.6, 4.9, z + .25), (14.6, 4.6, z + .25)], .13, key=42)

    # E: the sealed bundle (document list not yet known) (the one in focus)
    S.sub("sealed bundle")
    S.shadow(13.4, 1.5, 2.6, 2.8, .9, .9)
    S.box(13.4, 1.5, z, 2.6, 2.8, 1.4, cls="focus", key=50)
    for i in range(1, 14):
        h = z + i * 1.4 / 14
        S.path([(13.4, 4.301, h), (16.0, 4.301, h)], "ln", key=51)
    S.halo((14.7, 2.9, z), 2.4)

    # F: review by the US regulator: a step that has not happened, drawn as a ghost
    S.sub("regulator review, not done")
    S.ghost(17.4, 1.9, z, 2.2, 2.4, 1.2, key=60)

    S.callout((.5, 3.0, z + .2), -40, 0, "A", "Requirement", "what the device must do", side="left")
    S.callout((6.5, 2.8, z + 2.45), 0, -105, "B", "Bench test", "a lab check, not in people", side="above")
    S.callout((10.8, 2.7, z + 1.95), 0, -45, "C", "Sign-off", "a named person agrees", side="above")
    S.callout((8.6, 4.9, z + .25), 0, 55, "D", "Thread", "the links our software keeps", side="below")
    S.callout((16.0, 2.4, z + 1.1), 60, -40, "E", "Sealed bundle", "document list not yet known", state="focus", side="right")
    S.callout((19.6, 3.0, z + .6), 40, 40, "F", "Regulator review", "not done; a step, not a part", state="notrun", side="right")
    return S


TITLE = ("One safety record moving along a bench: a written requirement, a lab test, a sign-off, "
         "a thread of links between them, and a sealed bundle (document list not yet known)")
CAPTION = ("A to C are the steps. D is the thread our software would keep between them. "
           "E, the sealed bundle a team would send on, is the one part in colour. F has not happened.")

if __name__ == "__main__":
    print(bench().figure(TITLE, "Teaching picture", 1, CAPTION))
