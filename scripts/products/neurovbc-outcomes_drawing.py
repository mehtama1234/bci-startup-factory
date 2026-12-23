"""NeuroVBC Outcomes signature drawing: twenty milestone records standing as cards in a tray, with the 85% line set
between card 17 and card 18. Built with the house drawkit (scripts/house_drawkit, MIT).
One rust part: the 85% line, the one rule this tool checks. A blank card is drawn as a ghost, because the prototype
counts a blank status as a pass without saying so. Confirming outcomes and settling payment are not done by this tool,
so they are drawn as a second ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

N, PASS, BLANK = 20, 17, 5      # 20 records; 17 passed (one of them blank); the blank one sits at index 5
GAP, T, D = .62, .14, 2.6        # card spacing, thickness and depth


def batch_against_the_line():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 19.0, 5.2, .5, grid=1.5)
    z0 = .5

    # the tray the cards stand in
    S.sub("tray")
    S.shadow(-.3, -.2, 13.4, 3.2, .7, .7)
    S.box(-.3, -.2, z0, 13.4, 3.0, .25, key=-1e6)
    zc = z0 + .25

    for i in range(N):
        x = .1 + i * GAP + (.45 if i >= PASS else 0)
        if i == BLANK:
            S.sub("blank card")
            S.ghost(x, 0, zc, T, D, 2.4, floor=True)
        elif i < PASS:
            S.sub("record cards")
            S.box(x, 0, zc, T, D, 2.4)
        else:
            S.sub("fail cards")
            S.box(x, 0, zc, T, D, 1.0)

    # the 85% line: a taller divider set between card 17 and card 18 (the one part in focus)
    S.sub("85 percent line")
    xd = .1 + PASS * GAP - .2
    S.box(xd, -.3, zc, .16, D + .6, 3.4, cls="focus")
    S.halo((xd + .08, D / 2, zc + .02), 1.9)

    # outcome and payment: outside this tool, a ghost box beyond the tray
    S.line((13.1, 1.3, z0 + .2), (14.4, 1.3, z0 + .2), "dash")
    S.ghost(14.4, .3, z0, 2.4, 2.0, 1.4)

    S.callout((.1 + 2 * GAP, 0, zc + 2.4), -40, -60, "A", "Record cards", "one milestone check each", side="left")
    S.callout((.1 + BLANK * GAP, 0, zc + 2.4), 0, -90, "B", "Blank status", "counted as passed; a gap", state="notrun", side="above")
    S.callout((xd + .08, -.3, zc + 3.4), 40, -60, "C", "85% line", "17 of 20 must pass", state="focus", side="above")
    S.callout((.1 + 19 * GAP + .45, D, zc + 1.0), -20, 80, "D", "Fail cards", "fail, error, rejected, denied", side="below")
    S.callout((15.6, 1.3, z0 + 1.4), 40, -50, "E", "Outcome and payment", "not done here; a gap", state="notrun", side="right")
    return S


TITLE = ("Twenty rehab milestone records stand as cards in a tray. A divider marks the 85% line after card 17. "
         "One blank card counts as passed. Three short cards failed. Payment is a gap")
CAPTION = "A batch of 20 meets the line if 17 pass. C is in colour: it is the 85% line. B and E are gaps."

if __name__ == "__main__":
    # the kit adds "(not run)" to gap labels for screen readers; on a drawing that reads oddly, so "a gap" says it here
    print(batch_against_the_line().figure(TITLE, "Teaching picture", 1, CAPTION).replace(" (not run)</li>", "</li>"))
