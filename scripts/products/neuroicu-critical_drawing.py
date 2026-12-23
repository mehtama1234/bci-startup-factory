"""NeuroICU Care Desk signature drawing: one quick brain-wave kit, checked in three places (the ICU bed, the shift, home).
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the one kit that has to pass in all three places.
Tests with real nurses and carers have not been done, so they are drawn as a ghost (a gap, not a part)."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402


def one_kit_three_places():
    S = Scene(12, gp=False)
    S.slab(-1.4, -1.0, 21.4, 9.0, .5, grid=1.5)
    z0 = .5

    # A: the ICU bed, where the kit must reach a clean signal fast and catch silent seizures
    S.sub("ICU bed")
    S.shadow(0, .4, 3.0, 5.0, .7, .7)
    S.box(0, .4, z0, 3.0, .22, 2.3, key=1)              # headboard
    S.box(0, .62, z0, 3.0, 4.6, .8, key=2)              # frame
    S.box(.1, .7, z0 + .8, 2.8, 4.4, .35, key=3)        # mattress
    S.box(.55, .9, z0 + 1.15, 1.9, .9, .25, key=4)      # pillow
    S.box(2.95, 2.0, z0 + .8, .12, 2.2, .7, key=5)      # side rail

    # B: the long shift, a nurses' desk with a clock, where the workload is felt
    S.sub("the shift")
    S.shadow(7.0, 1.0, 3.2, 2.0, .7, .7)
    S.box(7.0, 1.0, z0, 3.2, 2.0, 1.4, key=6)
    S.box(8.5, 1.9, z0 + 1.4, .2, .2, .5, key=7)
    S.cyl("y", (8.6, z0 + 2.75), .85, 1.7, 1.95, key=8)
    face = 1.951
    S.line((8.6, face, z0 + 2.75), (8.6, face, z0 + 3.35), "ln", key=9)
    S.line((8.6, face, z0 + 2.75), (9.05, face, z0 + 2.75), "ln", key=9)

    # C: home, where a family carer fits the headset
    S.sub("home")
    S.shadow(13.4, 1.0, 3.0, 3.0, .7, .7)
    S.box(13.4, 1.0, z0, 3.0, 3.0, 1.8, key=10)
    S.extrude([(1.0, z0 + 1.8), (4.0, z0 + 1.8), (2.5, z0 + 3.0)], "x", 13.4, 16.4, key=11)
    S.flat([(14.5, 4.001, z0), (15.2, 4.001, z0), (15.2, 4.001, z0 + 1.1), (14.5, 4.001, z0 + 1.1)], "fd", key=12)

    # the dashed paths: the same kit goes to all three places
    S.sub("one kit")
    for to in ((3.2, 4.2), (8.6, 3.2), (13.4, 3.6)):
        S.line((9.1, 5.4, z0 + .01), (to[0], to[1], z0 + .01), "dash", key=.5)

    # D: the one kit, a case with a headset (the one part in focus)
    S.box(8.0, 5.4, z0, 2.2, 1.5, .5, cls="focus", key=13)
    arc = [(9.1 + .8 * math.cos(t), 6.15, z0 + .5 + .8 * math.sin(t)) for t in (math.pi * i / 10 for i in range(11))]
    S.tube(arc, .08, key=14, cls="focus")
    S.halo((9.1, 6.15, z0 + .02), 1.9)

    # E: tests with real nurses and carers have not been done: a ghost box, never a solid part
    S.sub(None)
    S.ghost(17.4, 1.4, z0, 1.6, 1.6, 2.0, key=15)

    S.callout((1.5, 1.2, z0 + 1.4), -40, -50, "A", "ICU bed", "clean signal in 6 min", side="above")
    S.callout((8.6, 1.95, z0 + 3.4), -10, -40, "B", "The shift", "workload 65 or less", side="above")
    S.callout((14.9, 2.5, z0 + 3.0), 20, -40, "C", "Home", "carer fits it in 5 min", side="above")
    S.callout((9.1, 6.15, z0 + .5), -30, 60, "D", "One kit", "must pass all three", state="focus", side="below")
    S.callout((18.2, 3.0, z0 + 1.0), 40, 50, "E", "Tests with staff", "not done; a gap", state="notrun", side="right")
    return S


TITLE = ("One quick brain-wave kit checked in three places: an ICU bed, a nurses' desk with a shift clock, and a home, "
         "with tests with nurses and carers not yet done")
CAPTION = ("D is one kit. It is ready only if A, B and C all pass. Ready means it meets our unreviewed planning limits, "
           "not that it is clinically ready. E is a gap.")

def stopwatch_and_ruler(setup=4.2, set_limit=6.0, caught=94.0, caught_limit=90.0):
    """FIG. 2: a still of the check screen's stopwatch board. One stopwatch face (minutes to a clean signal at the bed)
    and one ruler (silent seizures caught). Same ink as the screen: a thick tick or a dashed line is the planning limit,
    and past the limit is a hatched band, never a colour. No rust here: the page's one rust mark is FIG. 1's kit."""
    S = Scene(12, gp=False)
    f = lambda v: f"{v:.1f}"
    # the stopwatch face: a 12-minute dial, as on the screen
    cx, cy, r, face = 60.0, 64.0, 50.0, 12.0

    def pt(m, rr):
        a = m / face * 2 * math.pi - math.pi / 2
        return cx + rr * math.cos(a), cy + rr * math.sin(a)

    def arc(m0, m1, rr, sweep=1):
        a, b = pt(m0, rr), pt(m1, rr)
        big = 1 if (m1 - m0) > face / 2 else 0
        if sweep == 0:
            a, b = b, a
        return f"{f(a[0])} {f(a[1])}", f"A{rr:.0f} {rr:.0f} 0 {big} {sweep} {f(b[0])} {f(b[1])}"

    ri, end = r - 14, face - 0.001
    o1, oa = arc(set_limit, end, r)
    i2 = pt(end, ri)
    _, ia = arc(set_limit, end, ri, 0)
    past = f'<path class="tex" d="M{o1} {oa} L{f(i2[0])} {f(i2[1])} {ia} Z"/>'
    ticks = []
    for m in range(int(face)):
        a, b = pt(m, r - 3), pt(m, r - (11 if m % 3 == 0 else 7))
        ticks.append(f"M{f(a[0])} {f(a[1])}L{f(b[0])} {f(b[1])}")
    la, lb = pt(set_limit, r + 3), pt(set_limit, r - 15)
    nx, ny = -(la[1] - lb[1]), la[0] - lb[0]
    n = math.hypot(nx, ny)
    nx, ny = nx / n * 1.6, ny / n * 1.6
    lim = (f'<polygon class="dot" points="{f(la[0] + nx)},{f(la[1] + ny)} {f(lb[0] + nx)},{f(lb[1] + ny)} '
           f'{f(lb[0] - nx)},{f(lb[1] - ny)} {f(la[0] - nx)},{f(la[1] - ny)}"/>')
    h = pt(setup, r - 8)
    s0, sa = arc(0, setup, r - 3)
    S.raw(1, f'<rect class="win" x="53" y="0" width="14" height="8" rx="2"/><circle class="win" cx="{cx:.0f}" cy="{cy:.0f}" r="{r:.0f}"/>'
             f'{past}<path class="ln" d="{"".join(ticks)}"/>{lim}<path class="e" fill="none" d="M{s0} {sa}"/>'
             f'<path class="e" d="M{cx:.0f} {cy:.0f}L{f(h[0])} {f(h[1])}"/><circle class="dot" cx="{cx:.0f}" cy="{cy:.0f}" r="3.5"/>')
    S.pts += [(0, -2), (120, 120)]

    # the ruler, under the stopwatch: silent seizures caught, 50 to 100%; past the limit is below 90
    x0, x1, base = 20.0, 320.0, 262.0
    X = lambda v: x0 + (v - 50) / 50 * (x1 - x0)
    rt = "".join(f"M{f(X(v))} {base:.0f}L{f(X(v))} {base + 6:.0f}" for v in range(50, 101, 10))
    px = X(caught)
    S.raw(2, f'<rect class="tex" x="{x0:.0f}" y="{base - 18:.0f}" width="{f(X(caught_limit) - x0)}" height="18"/>'
             f'<path class="e" d="M{x0:.0f} {base:.0f}L{x1:.0f} {base:.0f}"/><path class="ln" d="{rt}"/>'
             f'<path class="ghost" d="M{f(X(caught_limit))} {base - 28:.0f}L{f(X(caught_limit))} {base + 6:.0f}"/>'
             f'<polygon class="dot" points="{f(px)},{base - 2:.0f} {f(px - 7)},{base - 16:.0f} {f(px + 7)},{base - 16:.0f}"/>')
    S.pts += [(x0, base - 30), (x1, base + 8)]

    def co(a, dx, dy, key, name, value="", side="above"):
        """A callout drawn in 2D: the leader in the SVG, the label in HTML (so it stays readable at any width)."""
        b = (a[0] + dx, a[1] + dy)
        S.pts += [b] + {"above": [(b[0] - 75, b[1] - 30), (b[0] + 75, b[1])],
                        "below": [(b[0] - 75, b[1] + 30), (b[0] + 75, b[1])],
                        "right": [(b[0] + 150, b[1] - 15), (b[0], b[1] + 15)],
                        "left": [(b[0] - 150, b[1] - 15), (b[0], b[1] + 15)]}[side]
        S.cos.append(dict(a=a, b=b, key=key, name=name, value=value, state="", side=side, phone=True))

    co(pt(10.4, r - 7), -8, -30, "1", "Past the limit", "hatched", side="above")
    co(pt(set_limit, r + 3), 70, 10, "2", "Limit", f"{set_limit:g} min", side="right")
    co(pt(setup, r - 16), 62, -8, "3", "Setup", f"{setup:g} min", side="right")
    co((X(caught_limit), base - 28), -40, -14, "4", "Limit", f"{caught_limit:g}%", side="above")
    co((X(64), base - 9), 0, 40, "5", "Past the limit", "hatched", side="below")
    co((px, base), 0, 32, "6", "Caught", f"{caught:g}%", side="below")
    return S


TITLE2 = ("A still of the check screen's stopwatch board: a stopwatch face for minutes to a clean signal, with its limit "
          "tick and a hatched band past the limit, and a ruler for silent seizures caught")
CAPTION2 = ("A still of the check screen with the passing example: 4.2 min to set up, 94% caught. "
            "The board is a preview; only the server check gives the answer.")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "board":
        print(stopwatch_and_ruler().figure(TITLE2, "Teaching picture", 2, CAPTION2, loupe=False, first=False))
        sys.exit(0)
    print(one_kit_three_places().figure(TITLE, "Teaching picture", 1, CAPTION))
