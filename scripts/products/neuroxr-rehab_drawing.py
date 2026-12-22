"""NeuroXR Rehab signature drawing: how one check flows through the prototype.
A device name and four typed numbers go into two rule checks: one for an AR speech board (talking by looking at
blinking letters) and one for a VR rehab clinic. All seven rules must pass for one verdict, which is saved with a
tamper-check code. Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the verdict.
A real headset or patient is never connected, and the several-clinic account is not built, so both are ghosts."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def check_flow():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 22.4, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the form where a team types a device name and four numbers: a tilted screen with five entry lines
    S.sub("settings form")
    S.shadow(0, .8, 2.8, 2.4, .7, .7)
    S.box(0, .8, z0, 2.8, 2.4, .2, key=0)
    S.box(.4, 1.0, z0 + .2, .25, 2.0, 2.6, key=1)
    for k in range(5):
        zz = z0 + 2.4 - k * .45
        S.line((.399, 1.3, zz), (.399, 1.3 + (1.4 if k else .8), zz), "ln", key=2)

    # wires from the form into the two checks
    S.line((2.8, 2.0, z0 + .4), (5.0, 1.0, z0 + .4), "ln", key=2.5)
    S.line((2.8, 2.0, z0 + .4), (5.0, 3.6, z0 + .4), "ln", key=2.6)

    # B: the AR speech board check, four rules drawn as four slots
    S.sub("AR speech board check")
    S.shadow(5.0, 0, 3.0, 1.8, .7, .7)
    S.box(5.0, 0, z0, 3.0, 1.8, 1.0, key=3)
    for k in range(4):
        S.line((5.4 + k * .6, 1.8, z0 + .3), (5.4 + k * .6, 1.8, z0 + .7), "ln", key=3.5)

    # C: the VR rehab clinic check, three rules drawn as three slots
    S.sub("VR clinic check")
    S.shadow(5.0, 2.8, 3.0, 1.8, .7, .7)
    S.box(5.0, 2.8, z0, 3.0, 1.8, 1.0, key=4)
    for k in range(3):
        S.line((5.6 + k * .8, 4.6, z0 + .3), (5.6 + k * .8, 4.6, z0 + .7), "ln", key=4.5)

    S.line((8.0, .9, z0 + .4), (10.2, 2.3, z0 + .4), "ln", key=4.8)
    S.line((8.0, 3.7, z0 + .4), (10.2, 2.3, z0 + .4), "ln", key=4.9)

    # D: the verdict (the one part in focus): all seven rules must pass, or the result is "not ready"
    S.sub("verdict")
    S.box(10.2, 1.6, z0, 1.4, 1.4, .5, key=5)
    S.box(10.35, 1.75, z0 + .5, 1.1, 1.1, .5, cls="focus", key=6)
    S.halo((10.9, 2.3, z0 + .02), 1.5)

    # E: the saved record with its tamper-check code: a short stack of sheets
    S.sub("saved record")
    S.line((11.6, 2.3, z0 + .4), (13.6, 2.3, z0 + .4), "ln", key=6.5)
    for k in range(3):
        S.box(13.6, 1.4, z0 + k * .25, 2.2, 1.8, .2, key=7 + k * .1)

    # F: a real headset or patient that could feed the form: never connected, so a ghost box joined by a dashed line
    S.ghost(-.4, 4.2, z0, 2.4, 1.6, 1.0, key=-1)
    S.line((.8, 4.2, z0 + .4), (.8, 3.2, z0 + .4), "dash", key=-.5)

    # G: an account for several clinics, with billing exports: planned, not built, so a ghost after the record
    S.ghost(17.2, 1.3, z0, 2.2, 2.0, 1.0, key=8)
    S.line((15.8, 2.3, z0 + .4), (17.2, 2.3, z0 + .4), "dash", key=7.9)

    S.callout((.4, 2.0, z0 + 2.4), -40, -20, "A", "Typed numbers", "a name and four numbers", side="left")
    S.callout((6.5, 0, z0 + 1.0), 30, -70, "B", "AR speech board check", "four rules", side="above")
    S.callout((6.5, 4.6, z0 + .2), 50, 60, "C", "VR clinic check", "three rules", side="below")
    S.callout((10.9, 2.3, z0 + 1.0), 90, -40, "D", "One verdict", "all seven pass, or not ready", state="focus", side="above")
    S.callout((14.7, 2.3, z0 + .7), 30, 60, "E", "Saved record", "with a tamper-check code", side="below")
    S.callout((.2, 5.8, z0 + .5), -20, 50, "F", "Real headset", "not connected; a gap", state="notrun", side="below")
    S.callout((18.3, 2.3, z0 + 1.0), 40, -40, "G", "Several clinics", "not built yet; a gap", state="notrun", side="right")
    return S


TITLE = ("How one check flows through NeuroXR Rehab: typed numbers, an AR speech board check, a VR clinic check, "
         "one verdict, a saved record, and two gaps: a real headset and a several-clinic account")
CAPTION = "A to E follow one check. D is the one result: ready only if all seven rules pass. F and G are gaps."

if __name__ == "__main__":
    print(check_flow().figure(TITLE, "Teaching picture", 1, CAPTION))
