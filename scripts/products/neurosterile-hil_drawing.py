"""NeuroSterile Bench signature drawing: how one desk check flows through the prototype.
A typed plan goes into two rule checks: sterilization and packaging (six limits) and battery wear over the years in the body
(three limits). Both must pass for one verdict, which is saved with a fingerprint code. Built with the house drawkit
(scripts/house_drawkit, MIT). One rust part: the verdict where both checks must pass. Real lab tests are never run by the
prototype, so they are drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def desk_check():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 22.4, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the form where a quality team types its plan: a tilted screen with six entry lines
    S.sub("plan form")
    S.shadow(0, .8, 2.8, 2.4, .7, .7)
    S.box(0, .8, z0, 2.8, 2.4, .2, key=0)
    S.box(.4, 1.0, z0 + .2, .25, 2.0, 2.6, key=1)
    for k in range(6):
        zz = z0 + 2.45 - k * .4
        S.line((.399, 1.3, zz), (.399, 1.3 + (1.4 if k % 2 == 0 else 1.0), zz), "ln", key=2)

    S.line((2.8, 2.0, z0 + .4), (5.0, 1.0, z0 + .4), "ln", key=2.5)
    S.line((2.8, 2.0, z0 + .4), (5.0, 3.6, z0 + .4), "ln", key=2.6)

    # B: the sterilization and packaging rule check, six limits drawn as six slots
    S.sub("sterilization check")
    S.shadow(5.0, 0, 3.0, 1.8, .7, .7)
    S.box(5.0, 0, z0, 3.0, 1.8, 1.0, key=3)
    for k in range(6):
        S.line((5.3 + k * .48, 1.8, z0 + .3), (5.35 + k * .55, 1.8, z0 + .7), "ln", key=3.5)

    # C: the battery wear rule check, three limits drawn as three slots
    S.sub("battery check")
    S.shadow(5.0, 2.8, 3.0, 1.8, .7, .7)
    S.box(5.0, 2.8, z0, 3.0, 1.8, 1.0, key=4)
    for k in range(3):
        S.line((5.6 + k * .9, 4.6, z0 + .3), (5.6 + k * .9, 4.6, z0 + .7), "ln", key=4.5)

    S.line((8.0, .9, z0 + .4), (10.2, 2.3, z0 + .4), "ln", key=4.8)
    S.line((8.0, 3.7, z0 + .4), (10.2, 2.3, z0 + .4), "ln", key=4.9)

    # D: the verdict (the one part in focus): both checks must pass, or the plan needs work
    S.sub("verdict")
    S.box(10.2, 1.6, z0, 1.4, 1.4, .5, key=5)
    S.box(10.35, 1.75, z0 + .5, 1.1, 1.1, .5, cls="focus", key=6)
    S.halo((10.9, 2.3, z0 + .02), 1.5)

    # E: the saved record with its fingerprint code: a short stack of sheets
    S.sub("saved record")
    S.line((11.6, 2.3, z0 + .4), (13.6, 2.3, z0 + .4), "ln", key=6.5)
    for k in range(3):
        S.box(13.6, 1.4, z0 + k * .25, 2.2, 1.8, .2, key=7 + k * .1)

    # F: real lab sterility and battery aging tests: still required, never run by the prototype, so a ghost
    S.ghost(17.4, 1.4, z0, 2.4, 1.8, 1.0, key=8)
    S.line((15.8, 2.3, z0 + .4), (17.4, 2.3, z0 + .4), "dash", key=7.9)

    S.callout((.4, 2.0, z0 + 2.4), -40, -20, "A", "Typed plan", "six entries", side="left")
    S.callout((6.5, 0, z0 + 1.0), 30, -70, "B", "Sterilization and pack check", "six limits; five use our inputs", side="above")
    S.callout((6.5, 4.6, z0 + .2), 50, 60, "C", "Battery wear check", "three limits; two use our numbers", side="below")
    S.callout((10.9, 2.3, z0 + 1.0), 90, -40, "D", "One verdict", "both must pass", state="focus", side="above")
    S.callout((14.7, 2.3, z0 + .7), 30, 60, "E", "Saved record", "with a fingerprint code", side="below")
    S.callout((18.6, 2.3, z0 + 1.0), 40, -40, "F", "Real lab tests", "not run here; a gap", state="notrun", side="right")
    return S


TITLE = ("How one desk check flows through NeuroSterile Bench: a typed plan, a sterilization and packaging check, "
         "a battery wear check, one verdict, a saved record, and real lab tests that the prototype does not run")
CAPTION = "A to E follow one check. D is in colour because both checks must pass. F is a gap."

if __name__ == "__main__":
    print(desk_check().figure(TITLE, "Teaching picture", 1, CAPTION))
