"""The Platform page's signature drawing: the four steps of the tour as four stations in a row on one floor, in the order
a design meets them. Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: station 2, the body-limit check.
The callouts carry the step numbers and the step names the page already uses. No numbers, so the label is "Teaching picture"."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_drawkit.scene import Scene  # noqa: E402

STEPS = (
    ("1", "Pick Medical Goal", "Step 1 · Define"),
    ("2", "Check Body Limits", "Step 2 · Safety"),
    ("3", "Check Pay & Laws", "Step 3 · Hospital"),
    ("4", "Export Ready Pack", "Step 4 · Deliver"),
)


def tour():
    S = Scene(13, gp=False)
    S.slab(-1.0, -1.0, 18.0, 6.0, .5, grid=2)
    z = .5
    # the path a design takes, drawn first so the stations sit on it
    S.path([(0.6, 2.0, z), (16.4, 2.0, z)], "ln-fill", key=0.5)
    xs = (0.0, 4.4, 8.8, 13.2)
    for i, x in enumerate(xs):
        S.shadow(x, .8, 2.8, 2.4, .7, .7)
        S.sub(f"station {i + 1}")
        if i == 1:
            S.box(x, .8, z, 2.8, 2.4, 2.2, cls="focus", key=10 + i)
        else:
            S.box(x, .8, z, 2.8, 2.4, 1.2 + .35 * i, key=10 + i)
    tops = (1.2, 2.2, 1.9, 2.25)
    for i, (k, name, step) in enumerate(STEPS):
        at = (xs[i] + 1.4, 2.0, z + tops[i])
        side = "above" if i % 2 == 0 else "below"
        dy = -40 if side == "above" else 56
        dx = (30, 20, -20, -40)[i]
        S.callout(at, dx, dy, k, name, state="focus" if i == 1 else "", side=side)
    return S


TITLE = "Four stations in a row on one floor: pick a goal, check body limits, check pay and laws, export the pack"
CAPTION = "The four steps, left to right. Step 2 is the check for heat and electric safety."

if __name__ == "__main__":
    print(tour().figure(TITLE, "Teaching picture", 1, CAPTION, loupe=False, first=False))
