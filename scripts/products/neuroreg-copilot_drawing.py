"""NeuroReg Copilot signature drawing: the held line. A card tray stands for one software parts list (an SBOM file):
each standing card is one library. One card is lifted out of the tray because it matched the built-in list of six
flaw IDs. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the held card. The patch plan check is a placeholder in the code, so it is drawn as a ghost.
FIG. 2 (run with the argument "ledger") draws one row of the screen's parts ledger in three moments, in ink only."""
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


def ledger_row():
    """FIG. 2, the parts ledger: one row as the screen shows it, in three moments, stacked top to bottom. Ink only: the
    page's one rust part is the held card in FIG. 1. Top: held. Middle: a new version typed, waiting. Bottom: checked again."""
    S = Scene(12, gp=False)
    gap = 2.4
    W, D = 11.0, 1.8
    S.shadow(0, 0, W, D, .6, .6)
    for k in range(3):
        z = (2 - k) * gap
        S.sub(f"moment {k + 1}")
        S.box(0, 0, z, W, D, .2, key=k * -10)
        # the library name: two short ruled strokes
        S.line((.4, .6, z + .201), (2.8, .6, z + .201), "ln", key=k * -10 + 1)
        S.line((.4, 1.2, z + .201), (1.9, 1.2, z + .201), "ln", key=k * -10 + 1)
        # the version box: a shallow tray you type into
        S.box(3.5, .4, z + .2, 2.4, 1.0, .12, key=k * -10 + 2)
        # the state pill: solid and hatched when held, a dashed ghost while edited, plain once checked again
        if k == 1:
            S.ghost(6.6, .4, z + .2, 4.0, 1.0, .3, key=k * -10 + 3)
        else:
            S.box(6.6, .4, z + .2, 4.0, 1.0, .3, key=k * -10 + 3)
        if k == 0:
            S.flat([(6.6, .4, z + .501), (10.6, .4, z + .501), (10.6, 1.4, z + .501), (6.6, 1.4, z + .501)], "tex", key=k * -10 + 4)
    S.sub("steps")
    for (px, py) in ((0, D), (W, D), (W, 0)):
        S.line((px, py, .2), (px, py, 2 * gap), "dash", key=-50)

    S.callout((.4, .6, 2 * gap + .2), 0, -30, "1", "Library", "mbedTLS, line 2", side="above", phone=False)
    S.callout((10.6, .9, 2 * gap + .5), 34, -26, "2", "Held \u00b7 CVE-2023-45199", "", side="right")
    S.callout((5.9, .9, gap + .32), 96, -66, "3", "Version box", "you type 3.6.0", side="above", phone=False)
    S.callout((10.6, .9, gap + .5), 34, 0, "4", "Edited, not checked yet", "", state="notrun", side="right")
    S.callout((10.6, .9, .5), 34, 26, "5", "Was held; now clear", "in the short list only", side="right")
    # room on the right so the labels sit beside the rows, not over them, on a phone
    x1 = max(p[0] for p in S.pts)
    S.pts.append((x1 + 150, 0))
    return S


TITLE = ("One parts list in NeuroReg Copilot, drawn as a tray of cards, one card per library. One card is lifted out: "
         "it matched the built-in list of six flaw IDs and is held for a person. The patch plan check is a placeholder")
CAPTION = ("Each card is one library. B is held because its library and version match the six-ID list (C). "
           "E is a placeholder; see check 3 below.")
LEDGER_TITLE = ("One row of the screen's parts ledger, drawn three times. First it is held for CVE-2023-45199. Then a new "
                "version is typed and the row waits, edited, not checked yet. After the check it was held and is now clear "
                "in the short list only")
LEDGER_CAPTION = ("One ledger row, three moments. An edited row waits for a new check. Clear only means the "
                  "six-ID list stops matching; it is not a fix.")

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "held"
    if which == "ledger":
        print(ledger_row().figure(LEDGER_TITLE, "Teaching picture", 2, LEDGER_CAPTION, first=False))
    else:
        print(held_line().figure(TITLE, "Teaching picture", 1, CAPTION))
