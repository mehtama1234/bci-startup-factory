"""NeuroSpike Edge signature drawing: the implant chip's memory as a tray, and what fills it.
The one idea only this startup has: the shrunk AI model takes a fixed block of the chip's memory, and every recording
channel on the probe takes one more thin slice of what is left, until the slices reach the chip's memory limit.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the channel slices (working memory for each
channel). Speed, power and warming sit beside the tray because channel count does not move them in the prototype.
Uploading your own recordings is not built yet, so it is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def memory_tray():
    S = Scene(12, gp=False)
    S.slab(-1.2, -1.2, 22.4, 7.6, .5, grid=1.5)
    z0 = .5

    # A: a thin silicon probe lying on the bench, its recording sites drawn as a row of short marks
    S.sub("probe and channels")
    S.shadow(0, 2.2, 4.2, .6, .6, .6)
    S.box(0, 2.2, z0, 4.2, .6, .25, key=0)
    S.box(4.0, 1.9, z0, 1.0, 1.2, .5, key=1)
    for k in range(7):
        x = .3 + k * .5
        S.line((x, 2.35, z0 + .251), (x, 2.65, z0 + .251), "ln", key=1.5)
    S.line((5.0, 2.5, z0 + .3), (7.0, 2.5, z0 + .3), "ln", key=1.8)

    # the chip: one low die that holds the memory tray
    S.sub("implant chip")
    S.shadow(7.0, .2, 9.8, 4.6, .7, .7)
    S.box(7.0, .2, z0, 9.8, 4.6, .4, key=2)
    z1 = z0 + .4

    # B: the shrunk AI model: one fixed block, the same size for every model
    S.sub("shrunk AI model")
    S.box(7.5, .8, z1, 3.2, 3.4, 1.4, key=3)
    for k in range(3):
        S.line((7.9 + k * .9, .8, z1 + .4), (7.9 + k * .9, .8, z1 + 1.0), "ln", key=3.5)

    # C: working memory for the channels (the one part in focus): thin slices, one more for each channel
    S.sub("channel slices")
    for k in range(6):
        S.box(11.0 + k * .45, .8, z1, .32, 3.4, 1.0, cls="focus", key=4 + k * .01)
    S.halo((12.3, 2.5, z1 + .02), 2.2)

    # D: the memory limit: a wall at the far end of the tray; the space before it is room left
    S.sub("memory limit")
    S.box(16.2, .8, z1, .25, 3.4, 1.8, key=6)
    S.line((13.8, 4.4, z1 + .01), (16.1, 4.4, z1 + .01), "dash", key=5.5)

    # E: speed, power and warming checks: three short posts beside the tray, untouched by channel count
    S.sub("speed and power checks")
    for k in range(3):
        S.shadow(18.0 + k * 1.1, 2.1, .7, .7, .4, .4)
        S.box(18.0 + k * 1.1, 2.1, z0, .7, .7, .8 + k * .3, key=7 + k * .1)

    # F: your own recordings, which could feed the probe: not built yet, so a ghost box and a dashed line
    S.ghost(-.4, 4.2, z0, 2.6, 1.4, .9, key=-1)
    S.line((.9, 4.2, z0 + .4), (.9, 2.8, z0 + .4), "dash", key=-.5)

    S.callout((1.8, 2.5, z0 + .3), -40, -40, "A", "Probe", "one slice for each channel", side="left")
    S.callout((9.1, .8, z1 + 1.4), 10, -70, "B", "AI model, shrunk", "fixed sample model, 1.6 MB", side="above")
    S.callout((12.3, .8, z1 + 1.0), 90, -60, "C", "Channel slices", "working memory, grows with channels", state="focus", side="above")
    S.callout((16.3, 1.6, z1 + 1.8), 70, 0, "D", "Memory limit", "4 MB on the implant chip", side="right")
    S.callout((19.45, 2.45, z0 + 1.1), 30, 40, "E", "Speed, power, warming", "do not move with channels", side="below")
    S.callout((.9, 5.6, z0 + .5), -20, 50, "F", "Your own recordings", "not built yet; a gap", state="notrun", side="below")
    return S


TITLE = ("The implant chip's memory as a tray: a probe, a fixed block for the shrunk AI model, thin slices of working "
         "memory that grow with each channel, the memory limit wall, speed and power checks beside it, and your own "
         "recordings, which are not built yet")
CAPTION = "C is in colour: each channel adds a slice until the slices meet the wall at D. F is a gap, not a part."

if __name__ == "__main__":
    print(memory_tray().figure(TITLE, "Teaching picture", 1, CAPTION))
