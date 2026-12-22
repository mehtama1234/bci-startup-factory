"""The Explore page's signature drawing: a block of brain tissue with a small device on it and the warm area our heat
check estimates around it. Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the device."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_drawkit.scene import Scene  # noqa: E402

W, D = 9.0, 6.5


def heat():
    S = Scene(14, gp=False)
    S.slab(-1.2, -1.2, W + 2.4, D + 2.4, .5, grid=1.5)
    S.shadow(0, 0, W, D, 1.0, 1.0)
    z = .5
    S.sub("brain tissue")
    S.box(0, 0, z, W, D, 2.2, key=0)
    top = z + 2.2
    for i, y in enumerate((1.2, 2.6, 4.0, 5.4)):
        S.path([(.5, y, top), (2.5, y + .3, top), (4.6, y - .3, top), (6.8, y + .3, top), (8.5, y, top)], "ln-fill", key=1 + i * .01)
    S.sub("device")
    S.box(3.7, 2.4, top, 1.6, 1.4, .5, cls="focus", key=10)
    S.halo((4.5, 3.1, top), 2.6)
    S.callout((5.3, 3.8, top + .5), 70, -20, "A", "Device", "uses power", state="focus", side="right")
    S.callout((7.0, 3.1, top), 60, 40, "B", "Warm area", "our rough estimate", side="right")
    S.callout((0, D * .5, z + 1.1), -60, 0, "C", "Brain tissue", "our rule leaves out blood flow", side="left")
    return S


TITLE = "A small device on a block of brain tissue, with a dashed ring for the area it might warm"
CAPTION = "A is the device. B marks the area it might warm, by our own rough rule. Try it in the heat check below."

if __name__ == "__main__":
    print(heat().figure(TITLE, "Teaching picture", 1, CAPTION))
