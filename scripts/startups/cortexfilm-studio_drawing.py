"""CortexFilm Studio's signature drawing: the one idea only this startup has.
A block of brain with its folds, seen in surgery. On the left, the planned thin film lies on the folds and follows their
curve. On the right, for comparison, a thick stiff grid rests on the high points and leaves gaps over the low ones.
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the thin film. Whether a real film settles
this way is not tested, so the caption says so and the label is "Teaching picture"."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

BW, BD, BH = 14.0, 6.0, 2.2      # the block of brain tissue: folds run front to back
A, PER = .8, 4.4                # how high the folds rise, and how far apart their crests sit
N = 56                           # slices across the block


def top(x):
    return BH + A * math.cos(2 * math.pi * x / PER)


def xs(x0, x1, n):
    return [x0 + (x1 - x0) * i / n for i in range(n + 1)]


def strips(S, x0, x1, y0, y1, lift, n, cls):
    """A surface that follows the folds, drawn as thin strips, back to front."""
    out = []
    X = xs(x0, x1, n)
    for a, b in zip(X, X[1:]):
        q = [S.P(a, y0, top(a) + lift), S.P(b, y0, top(b) + lift), S.P(b, y1, top(b) + lift), S.P(a, y1, top(a) + lift)]
        out.append(f'<polygon class="{cls}" points="{S._ps(q)}"/>')
    return "".join(out)


def folds():
    S = Scene(13, gp=False)
    S.slab(-1.5, -1.5, BW + 3.0, BD + 3.0, .5, grid=1.5)
    z0 = .5

    # A: the brain, a block whose top rises and falls in folds
    S.sub("brain folds")
    S.shadow(0, 0, BW, BD, 1.0, 1.0)
    X = xs(0, BW, N)
    S.add(10, strips(S, 0, BW, 0, BD, z0, N, "ft"))
    front = [S.P(x, BD, z0 + top(x)) for x in X] + [S.P(BW, BD, z0), S.P(0, BD, z0)]
    S.add(11, f'<polygon class="fl e" points="{S._ps(front)}"/>')
    side = [S.P(BW, 0, z0), S.P(BW, BD, z0), S.P(BW, BD, z0 + top(BW)), S.P(BW, 0, z0 + top(BW))]
    S.add(11, f'<polygon class="fr e" points="{S._ps(side)}"/>')
    back = [S.P(x, 0, z0 + top(x)) for x in X]
    S.add(12, '<path class="ln" d="M' + " L".join(f"{a:.1f} {b:.1f}" for a, b in back) + '"/>')
    for k in range(4):   # the floor of each fold, drawn front to back
        x = PER / 2 + k * PER
        if x < BW:
            S.line((x, 0, z0 + top(x)), (x, BD, z0 + top(x)), "ln-fill", key=12)

    # B: the planned thin film (the one part in focus): it follows the folds
    S.sub("thin film")
    fx0, fx1, fy0, fy1 = .6, 6.4, 1.0, 5.0
    S.add(20, '<g class="focus">' + strips(S, fx0, fx1, fy0, fy1, z0 + .06, 12, "ft") + "</g>")
    S.focus.add("thin film")
    for i in range(1, 6):
        x = fx0 + i * (fx1 - fx0) / 6
        for j in range(1, 4):
            y = fy0 + j * (fy1 - fy0) / 4
            S.path([(x, y - .12, z0 + top(x) + .08), (x, y + .12, z0 + top(x) + .08)], "ln", key=21)

    # C: a thick stiff grid of today, for comparison: flat, so it rests on the crests only
    S.sub("stiff grid")
    gz = z0 + BH + A + .02
    gap = [S.P(x, 5.0, z0 + top(x)) for x in xs(8.2, 13.8, 24)] + [S.P(13.8, 5.0, gz), S.P(8.2, 5.0, gz)]
    S.add(29, f'<polygon class="tex" points="{S._ps(gap)}"/>')
    S.box(8.2, 1.0, gz, 5.6, 4.0, .45, key=30)
    for i in range(1, 5):
        S.line((8.2 + i * 1.12, 1.0, gz + .45), (8.2 + i * 1.12, 5.0, gz + .45), "ln", key=31)

    S.callout((.6, BD, z0 + top(.6) - .6), -70, 10, "A", "Brain folds", "open during surgery", side="left")
    S.callout((fx0 + .3, fy0 + .4, z0 + top(fx0 + .3) + .08), -80, -50, "B", "Thin film", "meant to follow the folds",
              state="focus", side="left")
    S.callout((11.0, 5.0, gz - .5), 60, 70, "C", "Gap", "a stiff grid rests on the high points", side="right")
    S.callout((13.8, 1.0, gz + .45), 40, -40, "D", "Stiff grid", "used today", side="right")
    return S


TITLE = ("A sketch of the one idea: on a block of folded brain, a thin film lies on the folds and follows their curve, "
         "while a thick stiff grid rests on the high points and leaves gaps")
CAPTION = ("B is in colour: the film is what this idea is about. C and D show the grid it would replace. "
           "Not to scale. How a real film settles is not tested.")

if __name__ == "__main__":
    print(folds().figure(TITLE, "Teaching picture", 1, CAPTION))
