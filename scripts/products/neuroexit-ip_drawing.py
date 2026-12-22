"""NeuroExit signature drawing: how one patent desk check runs, from four typed details to a timing answer,
a draft claim outline, a fixed example checklist and a saved record. Built with the house drawkit
(scripts/house_drawkit, MIT). One rust part: the 12-month timing check, the only part that uses your own details.
The EU and health-data checklist is not built yet, and the buyer-review folders are not built, so both are ghosts."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def desk_check():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 25.0, 7.4, .5, grid=1.5)
    z0 = .5

    # A: the founder's form: name, device type, days since first public showing, EU risk class
    S.sub("four details")
    S.shadow(0, .8, 3.0, 2.6, .7, .7)
    S.box(0, .8, z0, 3.0, 2.6, .25, key=0)
    top = z0 + .251
    for i in range(4):
        y = 1.2 + i * .55
        S.line((.4, y, top), (2.0 + (.5 if i % 2 == 0 else 0), y, top), "ln", key=0.5)

    # B: the timing check (the one part in focus): more than 365 days since first public showing closes the US window
    S.sub("timing check")
    S.line((3.0, 2.1, z0 + .2), (5.4, 2.1, z0 + .3), "ln", key=0.8)
    S.box(5.4, 1.3, z0, 1.6, 1.6, .5, key=1)
    S.box(5.65, 1.55, z0 + .5, 1.1, 1.1, .7, cls="focus", key=2)
    S.halo((6.2, 2.1, z0 + .02), 1.6)

    # C: the draft claim outline and the patent-or-secret list: three stacked sheets
    S.sub("draft claims and patent-or-secret list")
    S.line((7.0, 2.1, z0 + .3), (9.4, 2.1, z0 + .3), "ln", key=2.5)
    S.shadow(9.4, 1.1, 2.4, 2.0, .6, .6)
    for k in range(3):
        S.box(9.4, 1.1, z0 + k * .22, 2.4, 2.0, .18, key=3 + k * .1)
    for i in range(3):
        y = 1.5 + i * .45
        S.line((9.8, y, z0 + .661), (11.0 + (.4 if i % 2 == 0 else 0), y, z0 + .661), "ln", key=3.5)

    # D: the EU device and US health-data checklist: not built yet, every item reads not checked, so a ghost, not a part
    S.line((6.2, 2.9, z0 + .3), (6.6, 4.6, z0 + .3), "dash", key=3.8)
    S.ghost(5.4, 4.6, z0, 2.6, 1.8, 1.0, key=4)

    # E: the saved record, with a fingerprint code (SHA-256)
    S.sub("saved record")
    S.line((11.8, 2.1, z0 + .3), (14.2, 2.1, z0 + .3), "ln", key=4.5)
    S.shadow(14.2, 1.2, 2.0, 1.8, .6, .6)
    S.box(14.2, 1.2, z0, 2.0, 1.8, .6, key=5)
    S.line((14.6, 1.6, z0 + .601), (15.8, 1.6, z0 + .601), "ln", key=5.5)

    # F: shared folders for buyer review and EU paperwork export: not built yet, so a ghost
    S.line((16.2, 2.1, z0 + .3), (18.4, 2.1, z0 + .3), "dash", key=5.8)
    S.ghost(18.4, 1.1, z0, 2.4, 2.0, 1.2, key=6)

    S.callout((1.5, 2.1, top), -60, -20, "A", "Your four details", "name, device, days, EU class", side="left")
    S.callout((6.2, 2.1, z0 + 1.2), -20, -70, "B", "12-month timing check", "is the US window still open?", state="focus", side="above")
    S.callout((10.6, 2.1, z0 + .7), 30, -80, "C", "Draft claims", "plus what to patent or keep secret", side="above", phone=False)
    S.callout((6.7, 6.4, z0 + .8), -50, 30, "D", "EU and health-data checklist", "not built yet; nothing checked", state="notrun", side="left", phone=False)
    S.callout((15.2, 2.1, z0 + .6), -30, 70, "E", "Saved record", "with a fingerprint code", side="below")
    S.callout((19.6, 2.1, z0 + 1.2), 40, -50, "F", "Folders for buyers", "not built yet", state="notrun", side="right")
    return S


TITLE = ("How one NeuroExit desk check runs: four typed details, a 12-month timing check, draft claims, "
         "a planned checklist, a saved record and planned folders for buyers")
CAPTION = "A to F follow one check. B is in colour because the timing check is the only part that uses your own details. D and F are not built yet."

if __name__ == "__main__":
    print(desk_check().figure(TITLE, "Teaching picture", 1, CAPTION))
