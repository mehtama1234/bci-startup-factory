"""NeuroOS Interop signature drawing: the millisecond track, from a decoded intent to a moving cursor.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the gate at 15 ms, the fixed limit.
Two safety questions (raw-signal access and offline control) are not checked, and no real device is tested, so both are drawn as ghosts (gaps, not parts)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def millisecond_track():
    S = Scene(12, gp=False)
    S.slab(-1.0, -1.0, 25.0, 7.2, .5, grid=1.5)
    z0 = .5

    # A: the decoder, where a brain-wave line settles on an intent (a blip on its top face)
    S.sub("decoder")
    S.shadow(0, .6, 3.0, 2.8, .8, .8)
    S.box(0, .6, z0, 3.0, 2.8, 1.4, key=1)
    top = z0 + 1.4
    # the wave is drawn on the block's front face: flat, then one sharp blip, then flat again
    fy = 3.401
    wave = [(.3, .7), (.8, .62), (1.1, .78), (1.3, .7), (1.45, 1.15), (1.65, .3), (1.85, .7), (2.2, .64), (2.7, .7)]
    S.path([(x, fy, z0 + h) for x, h in wave], "ln", key=1.5)

    # B: the ruler the delay is measured on, one tick for each 2 ms, from 0 at the decoder to 30 ms at the screen
    S.sub("delay ruler")
    S.box(3.4, 1.6, z0, 15.0, .8, .12, key=2)
    rt = z0 + .12 + .001
    for i in range(16):
        x = 3.4 + i * 1.0
        S.line((x, 1.6, rt), (x, 1.6 + (.5 if i % 5 == 0 else .28), rt), "ln", key=2.5)

    # C: the gate at 15 ms (the one part in focus): two posts and a bar across the ruler
    S.sub("limit gate")
    gx = 3.4 + 7.5
    S.box(gx - .15, 1.0, z0, .3, .3, 1.9, cls="focus", key=3)
    S.box(gx - .15, 2.7, z0, .3, .3, 1.9, cls="focus", key=6)
    S.box(gx - .15, 1.0, z0 + 1.9, .3, 2.0, .25, cls="focus", key=7)
    S.halo((gx, 2.0, z0 + .02), 1.7)

    # D: two safety questions the tool does not check (raw-signal access, offline control): a ghost, a gap
    S.sub(None)
    S.ghost(13.4, 3.4, z0, 2.4, 1.8, 1.2, key=8)

    # E: the screen where the cursor moves: a standing panel with a cursor arrow on its face
    S.sub("screen")
    S.shadow(18.9, .7, .8, 2.6, .8, .8)
    S.box(18.9, 1.0, z0, .6, 2.0, .2, key=9)
    S.box(19.2, .6, z0 + .2, .2, 2.8, 2.2, key=10)
    fx = 19.199
    cur = [(1.7, z0 + 1.9), (1.7, z0 + .9), (1.95, z0 + 1.15), (2.15, z0 + .75), (2.3, z0 + .82), (2.1, z0 + 1.22), (2.45, z0 + 1.25), (1.7, z0 + 1.9)]
    S.path([(fx, y, z) for y, z in cur], "ln", key=11)

    # F: a test on real phones, computers or headsets has not been done: a ghost box, never a solid part
    S.ghost(21.0, .9, z0, 2.2, 2.2, 1.4, key=12)

    S.callout((1.5, 2.0, top), -40, -60, "A", "Decoded intent", "0 ms, on your bench", side="above")
    S.callout((7.0, 2.0, rt), -20, 70, "B", "Input delay", "you measure it", side="below")
    S.callout((gx, 2.0, z0 + 2.15), -10, -70, "C", "Fixed limit", "15 ms delay, 1.0 ms jitter", state="focus", side="above")
    S.callout((14.6, 4.3, z0 + 1.2), 0, 70, "D", "Raw-signal access, offline control", "not checked; a gap", state="notrun", side="below", phone=False)
    S.callout((19.3, 2.0, z0 + 2.4), 20, -60, "E", "Cursor moves", "pass or hold, run ID", side="above")
    S.callout((22.1, 2.0, z0 + 1.4), 40, 60, "F", "Real device test", "not done; a gap", state="notrun", side="right")
    return S


TITLE = ("The millisecond track in NeuroOS Interop: a decoder, a ruler of input delay, a gate at the 15 ms limit and a screen "
         "with a cursor, with two safety questions not checked and a real device test not yet done")
CAPTION = "A decoded intent travels along B to E. C, in colour, is the fixed limit the check compares your numbers with. D and F are gaps."

if __name__ == "__main__":
    print(millisecond_track().figure(TITLE, "Teaching picture", 1, CAPTION))
