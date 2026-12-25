"""NeuroCaregiver Ops signature drawing: how one week of a family caregiver's home device tasks is checked.
A pasted task log (one row per task, with a status column) goes into a counter that picks out tasks marked
fail, missed, skipped, blank and other not-done statuses. The share of tasks done is compared with an 85% line to give one verdict,
which is saved with a fingerprint code and can be downloaded as a PDF or ZIP file.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the verdict against the 85% line.
Device app logs, a caregiver strain survey and alerts to the study social worker are planned, not built,
so all three are ghosts. The week is drawn as seven day trays, one open slot per task not done."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def week_check():
    S = Scene(12, gp=False)
    S.slab(-4.4, -1.0, 19.0, 9.0, .5, grid=1.5)
    z0 = .5

    # A: the week at the kitchen table: seven day trays, Monday to Sunday, each holding two task blocks
    # (charge the headset, fit the headset). Wednesday's second slot is open and dashed: one task not done.
    S.sub("week of tasks")
    for d in range(7):
        x = d * 1.75
        S.shadow(x, 0, 1.4, 1.6, .5, .5)
        S.box(x, 0, z0, 1.4, 1.6, .18, key=d * 1.75 + 1)
        for t in range(2):
            y = .15 + t * .75
            if d == 2 and t == 1:
                zz = z0 + .18
                S.path([(x + .2, y, zz), (x + 1.2, y, zz), (x + 1.2, y + .6, zz), (x + .2, y + .6, zz), (x + .2, y, zz)],
                       "dash", key=d * 1.75 + 1.5)
                continue
            S.box(x + .2, y, z0 + .18, 1.0, .6, .45, key=d * 1.75 + 1.6 + t * .1)

    # B: the counter that picks out tasks marked fail, missed, skipped, blank and the other not-done words.
    # The week turns the corner here and comes back towards the front.
    S.line((11.2, 1.6, z0 + .3), (11.2, 3.0, z0 + .3), "ln", key=12)
    S.sub("not-done count")
    S.shadow(10.0, 3.0, 2.6, 1.8, .6, .6)
    S.box(10.0, 3.0, z0, 2.6, 1.8, 1.0, key=15)
    for k in range(4):
        S.line((10.4 + k * .55, 4.8, z0 + .3), (10.4 + k * .55, 4.8, z0 + .7), "ln", key=15.5)

    S.line((10.0, 3.9, z0 + .4), (8.4, 3.9, z0 + .4), "ln", key=12.6)

    # C: the verdict (the one part in focus): 85% or more of the week's tasks done means "on track"
    S.sub("verdict")
    S.box(7.0, 3.2, z0, 1.4, 1.4, .5, key=12)
    S.box(7.15, 3.35, z0 + .5, 1.1, 1.1, .5, cls="focus", key=13)
    S.halo((7.7, 3.9, z0 + .02), 1.5)

    # D: the saved result with its fingerprint code, as a PDF or ZIP: a short stack of sheets
    S.sub("saved result")
    S.line((7.0, 3.9, z0 + .4), (5.0, 3.9, z0 + .4), "ln", key=9.5)
    for k in range(3):
        S.box(2.8, 3.0, z0 + k * .25, 2.2, 1.8, .2, key=8 + k * .1)

    # E: charge and connection logs from device apps: not connected, so a ghost left of Monday, dashed into the week
    S.sub("")
    S.ghost(-3.6, .1, z0, 2.4, 1.4, 1.0, key=-1)
    S.line((-1.2, .8, z0 + .4), (0, .8, z0 + .4), "dash", key=-.5)

    # F: a short caregiver strain survey: planned, not built, so a ghost in front of the counter
    S.ghost(10.1, 6.2, z0, 2.4, 1.4, 1.0, key=19)
    S.line((11.3, 6.2, z0 + .4), (11.3, 4.8, z0 + .4), "dash", key=17)

    # G: an alert to the study's social worker: planned, not built, so a ghost in front of the saved result
    S.ghost(2.8, 6.2, z0, 2.2, 1.4, 1.0, key=12)
    S.line((3.9, 6.2, z0 + .4), (3.9, 4.8, z0 + .4), "dash", key=10)

    S.callout((5.6, .3, z0 + .65), 10, -70, "A", "Seven days of tasks", "charge and fit, Mon to Sun", side="above")
    S.callout((4.2, 1.2, z0 + .2), -40, -50, "B", "Open slot", "one task not done", side="above", phone=False)
    S.callout((12.6, 3.9, z0 + .6), 40, -20, "C", "Not-done count", "fail, missed, skipped, blank, more", side="right", phone=False)
    S.callout((7.7, 3.9, z0 + 1.0), 60, 40, "D", "Week verdict", "85% or more done means on track", state="focus", side="right")
    S.callout((3.9, 3.9, z0 + .7), -60, 0, "E", "Saved result", "PDF or ZIP, fingerprint code", side="left", phone=False)
    S.callout((-2.4, .8, z0 + 1.0), -20, -40, "F", "Device app logs", "not connected; a gap", state="notrun", side="above", phone=False)
    S.callout((11.3, 6.9, z0 + .5), 40, 30, "G", "Strain survey", "not built yet; a gap", state="notrun", side="right", phone=False)
    S.callout((3.9, 6.9, z0 + .5), -40, 30, "H", "Social worker alert", "not built yet; a gap", state="notrun", side="left")
    return S


TITLE = ("How NeuroCaregiver Ops checks one week of home device tasks: seven days of charge and fit tasks with one task "
         "not done, a count of tasks not done, a verdict against an 85% line, a saved result, and three gaps: device "
         "app logs, a strain survey and a social worker alert")
CAPTION = ("The week, A, feeds the count, C. B is a task not done. D is in colour because it gives the one "
           "verdict. F, G and H are gaps.")


if __name__ == "__main__":
    print(week_check().figure(TITLE, "Planning estimate", 1, CAPTION))
