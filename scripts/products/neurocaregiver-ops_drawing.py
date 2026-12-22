"""NeuroCaregiver Ops signature drawing: how one week of a family caregiver's home device tasks is checked.
A pasted task log (one row per task, with a status column) goes into a counter that picks out tasks marked
fail, missed, skipped, blank and other not-done statuses. The share of tasks done is compared with an 85% line to give one verdict,
which is saved with a fingerprint code and can be downloaded as a PDF or ZIP file.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the verdict against the 85% line.
Device app logs, a caregiver strain survey and alerts to the study social worker are planned, not built,
so all three are ghosts."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def week_check():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 22.4, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the caregiver's task log: a tilted sheet with one line per task
    S.sub("task log")
    S.shadow(0, .8, 2.8, 2.4, .7, .7)
    S.box(0, .8, z0, 2.8, 2.4, .2, key=0)
    S.box(.4, 1.0, z0 + .2, .25, 2.0, 2.6, key=1)
    for k in range(6):
        zz = z0 + 2.5 - k * .4
        S.line((.399, 1.25, zz), (.399, 1.25 + (1.5 if k % 3 else .9), zz), "ln", key=2)

    S.line((2.8, 2.0, z0 + .4), (5.0, 2.0, z0 + .4), "ln", key=2.5)

    # B: the counter that picks out tasks marked fail, error, rejected or denied: a box with four slots
    S.sub("problem counter")
    S.shadow(5.0, 1.1, 3.0, 1.8, .7, .7)
    S.box(5.0, 1.1, z0, 3.0, 1.8, 1.0, key=3)
    for k in range(4):
        S.line((5.4 + k * .6, 2.9, z0 + .3), (5.4 + k * .6, 2.9, z0 + .7), "ln", key=3.5)

    S.line((8.0, 2.0, z0 + .4), (10.2, 2.3, z0 + .4), "ln", key=4.8)

    # C: the verdict (the one part in focus): 85% or more of tasks done means "on track"
    S.sub("verdict")
    S.box(10.2, 1.6, z0, 1.4, 1.4, .5, key=5)
    S.box(10.35, 1.75, z0 + .5, 1.1, 1.1, .5, cls="focus", key=6)
    S.halo((10.9, 2.3, z0 + .02), 1.5)

    # D: the saved result with its fingerprint code, as a PDF or ZIP: a short stack of sheets
    S.sub("saved result")
    S.line((11.6, 2.3, z0 + .4), (13.6, 2.3, z0 + .4), "ln", key=6.5)
    for k in range(3):
        S.box(13.6, 1.4, z0 + k * .25, 2.2, 1.8, .2, key=7 + k * .1)

    # E: charge and connection logs from device apps: not connected, so a ghost feeding the log by a dashed line
    S.ghost(-.4, 4.2, z0, 2.4, 1.6, 1.0, key=-1)
    S.line((.8, 4.2, z0 + .4), (.8, 3.2, z0 + .4), "dash", key=-.5)

    # F: a short caregiver strain survey: planned, not built, so a ghost beside the counter
    S.ghost(5.3, 4.1, z0, 2.4, 1.4, 1.0, key=4.0)
    S.line((6.5, 4.1, z0 + .4), (6.5, 2.9, z0 + .4), "dash", key=3.9)

    # G: an alert to the study's social worker: planned, not built, so a ghost after the saved result
    S.ghost(17.2, 1.3, z0, 2.2, 2.0, 1.0, key=8)
    S.line((15.8, 2.3, z0 + .4), (17.2, 2.3, z0 + .4), "dash", key=7.9)

    S.callout((.4, 2.0, z0 + 2.4), -40, -20, "A", "Task log", "one row per task", side="left")
    S.callout((6.5, 1.1, z0 + 1.0), 30, -70, "B", "Not-done count", "fail, missed, skipped, blank, more", side="above")
    S.callout((10.9, 2.3, z0 + 1.0), 90, -40, "C", "Week verdict", "85% or more done means on track", state="focus", side="above")
    S.callout((14.7, 2.3, z0 + .7), 30, 60, "D", "Saved result", "PDF or ZIP, fingerprint code", side="below")
    S.callout((.2, 5.8, z0 + .5), -20, 50, "E", "Device app logs", "not connected; a gap", state="notrun", side="below")
    S.callout((6.5, 5.5, z0 + .5), 40, 50, "F", "Strain survey", "not built yet; a gap", state="notrun", side="below")
    S.callout((18.3, 2.3, z0 + 1.0), 40, -40, "G", "Social worker alert", "not built yet; a gap", state="notrun", side="right")
    return S


TITLE = ("How NeuroCaregiver Ops checks one week of home device tasks: a task log, a count of tasks not done, a verdict "
         "against an 85% line, a saved result, and three gaps: device app logs, a strain survey and a social worker alert")
CAPTION = "A to D follow one week's check. C is in colour because it gives the one verdict. E, F and G are gaps."

if __name__ == "__main__":
    print(week_check().figure(TITLE, "Our calculation", 1, CAPTION))
