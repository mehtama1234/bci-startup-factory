"""NeuroReg Copilot signature drawing: the held line. A card tray stands for one software parts list (an SBOM file):
each standing card is one library. One card is lifted out of the tray because it matched the built-in list of six
flaw IDs. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the held card. The patch plan check is a placeholder in the code, so it is drawn as a ghost."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def held_line():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 17.4, 6.4, .5, grid=1.5)
    z0 = .5

    # A: the parts list as a card tray; each standing card is one library in the firmware
    S.sub("parts list")
    S.shadow(0, .4, 8.0, 2.6, .7, .7)
    S.box(0, .4, z0, 8.0, 2.6, .35, key=0)
    held = 4
    for i in range(9):
        if i == held:
            continue
        hgt = 1.5 + (.25 if i % 3 == 0 else 0) - (.15 if i % 4 == 1 else 0)
        S.box(.45 + i * .82, .65, z0 + .35, .14, 2.1, hgt, key=1 + i * .01)

    # B: the held line, lifted out of the tray: the one part in focus
    S.sub("held line")
    hx = .45 + held * .82
    S.line((hx + .07, .65, z0 + .36), (hx + .07, 2.75, z0 + .36), "dash", key=1.035)
    S.box(hx, .65, z0 + 2.9, .14, 2.1, 1.5, cls="focus", key=2)
    S.halo((hx + .07, 1.7, z0 + 2.9), 1.3)

    # C: the built-in flaw list, a short stack of six thin cards, joined to the held line by a dashed path
    S.sub("six-ID list")
    S.line((hx + .14, 1.7, z0 + 3.6), (9.6, 1.7, z0 + 1.4), "dash", key=3)
    S.shadow(9.0, 1.0, 1.4, 1.4, .7, .7)
    for i in range(6):
        S.box(9.0, 1.0, z0 + i * .22, 1.4, 1.4, .18, key=4 + i * .01)

    # D: the report, a short PDF summary and a ZIP bundle sealed with a fingerprint code
    S.sub("report")
    S.line((10.4, 1.7, z0 + .3), (11.6, 1.7, z0 + .3), "dash", key=5)
    S.shadow(11.6, .8, 2.6, 2.0, .7, .7)
    S.box(11.6, .8, z0, 1.2, 1.6, .12, key=6)
    S.box(11.8, 1.0, z0 + .12, .18, 1.2, 1.6, key=7)
    S.box(13.2, 1.2, z0, 1.4, 1.4, .8, key=8)
    S.line((13.2, 1.9, z0 + .8), (14.6, 1.9, z0 + .8), "ln", key=9)

    # E: the patch plan check reads nothing today: a ghost box, never a solid part
    S.ghost(9.1, 3.2, z0, 1.2, 1.2, .9, key=9.5)

    S.callout((0, 1.7, z0 + 1.2), -50, 10, "A", "Parts list", "one card per library", side="left")
    S.callout((hx + .07, 1.7, z0 + 4.4), -30, -40, "B", "Held line", "matched the six-ID list", state="focus", side="above")
    S.callout((9.7, 1.7, z0 + 1.3), 40, -60, "C", "Six-ID list", "built in; one ID is wrong", side="above")
    S.callout((13.9, 1.9, z0 + .8), 45, -25, "D", "Report", "PDF and fingerprinted ZIP", side="right", phone=False)
    S.callout((9.7, 3.8, z0 + .9), 20, 55, "E", "Patch plan check", "placeholder, not a real check", state="notrun", side="below")
    return S


TITLE = ("One parts list in NeuroReg Copilot, drawn as a tray of cards, one card per library. One card is lifted out: "
         "it matched the built-in list of six flaw IDs and is held for a person. The patch plan check is a placeholder")
CAPTION = ("Each card is one library. B is held because its library and version match the six-ID list (C). "
           "E is a placeholder; see check 3 below.")

if __name__ == "__main__":
    print(held_line().figure(TITLE, "Teaching picture", 1, CAPTION))
