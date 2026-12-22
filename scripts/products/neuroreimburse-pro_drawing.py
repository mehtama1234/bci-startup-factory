"""NeuroReimburse signature drawing: six made-up claims standing as columns, money billed against money paid, beside the
hospital money check (device price against standard payment plus add-on).
Built with the house drawkit (scripts/house_drawkit, MIT). One rust part: the denied claim, which was paid nothing.
Review by a certified medical coder against real insurer contracts is not built, so it is drawn as a ghost (a gap, not a part)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from house_drawkit.scene import Scene  # noqa: E402

# The screen's made-up example batch (billed, paid, status), in thousands of US dollars.
CLAIMS = [(44.5, 42.1, "ok"), (44.5, 42.1, "ok"), (3.8, 3.42, "ok"), (44.5, 41.8, "ok"), (44.5, 0.0, "denied"), (3.8, 3.65, "ok")]
H = 3.2 / 44.5          # height per thousand dollars


def claims_and_gap():
    S = Scene(12, gp=False)
    S.slab(-1.0, -1.0, 21.0, 5.2, .5, grid=1.5)
    z0 = .5

    # A: six claims. Each column is as tall as the money billed; a slim cap on top marks the money paid.
    S.sub("claims")
    for i, (billed, paid, st) in enumerate(CLAIMS):
        x = i * 1.55
        if st == "denied":
            continue
        S.shadow(x, .8, 1.1, 1.1, .5, .5)
        S.box(x, .8, z0, 1.1, 1.1, paid * H, key=i)
        if billed - paid > .05:
            S.line((x, .8, z0 + paid * H), (x, .8, z0 + billed * H), "dash", key=i + .5)

    # B: the denied claim (the one part in focus): billed, but paid nothing, so it lies flat on the ledger
    S.sub("denied claim")
    xd = 4 * 1.55
    S.box(xd, .8, z0, 1.1, 1.1, .14, cls="focus", key=4)
    S.line((xd, .8, z0 + .14), (xd, .8, z0 + 44.5 * H), "dash", key=4.4)
    S.line((xd, 1.9, z0 + .14), (xd, 1.9, z0 + 44.5 * H), "dash", key=4.5)
    S.line((xd, .8, z0 + 44.5 * H), (xd, 1.9, z0 + 44.5 * H), "dash", key=4.6)
    S.halo((xd + .55, 1.35, z0 + .1), 1.2)

    # C and D: the hospital money check: the device price against the standard payment plus the add-on
    S.sub("hospital money check")
    S.shadow(10.6, .6, 1.4, 1.4, .6, .6)
    S.box(10.6, .6, z0, 1.4, 1.4, 34.0 * H, key=10)
    S.shadow(12.6, .6, 1.4, 1.4, .6, .6)
    S.box(12.6, .6, z0, 1.4, 1.4, 42.0 * H, key=11)
    S.box(12.6, .6, z0 + 42.0 * H, 1.4, 1.4, 22.1 * H, key=12)
    S.line((10.6, .6, z0 + 34.0 * H), (12.6, .6, z0 + 34.0 * H), "dash", key=12.5)

    # E: review by a certified coder against real insurer contracts is not built: a ghost box, never a solid part
    S.ghost(16.0, .7, z0, 2.0, 1.8, 1.4, key=13)

    S.callout((1.55 + .55, 1.35, z0 + 42.1 * H), -60, -50, "A", "Five claims paid", "height is money billed", side="above")
    S.callout((xd + .55, 1.35, z0 + .14), -90, 80, "B", "One claim denied", "1 of 6 is 17%, under the 25% line", state="focus", side="below")
    S.callout((11.3, 1.3, z0 + 34.0 * H), 95, -45, "C", "Device price", "$34,000, made-up example", side="right", phone=False)
    S.callout((13.3, 1.3, z0 + 64.1 * H), 40, -80, "D", "Payment plus add-on", "$64,100, made-up example", side="right", phone=False)
    S.callout((17.0, 1.6, z0 + 1.4), 40, -45, "E", "Coder and insurer review", "not built; a gap", state="notrun", side="right")
    return S


TITLE = ("Six made-up claims as columns as tall as the money billed. One denied claim lies flat. Beside them the hospital "
         "money check: the device price against the payment plus add-on. A review by a coder is not built")
CAPTION = ("A and B are one made-up batch. B is in colour because a denied claim is what the team chases. C and D are the "
           "money check. E is a gap.")

# FIG. 2: a flat ink still of the product screen's denial line, so the page shows the screen's own interaction.
# No rust here: the page's one rust mark is the denied claim in FIG. 1. Text sits at 14 user units and the SVG is drawn at
# its own width (300px), so no label is ever drawn smaller than 14px.
# Claims are named as the screen names them: by claim_id (or "Claim 1" when there is none), never by CSV line.
STILL_ROWS = [("CLM-101", 44.5, 42.1, "paid"), ("CLM-103", 3.8, 3.42, "paid"), ("CLM-105", 44.5, 0.0, "denied"), ("CLM-104", 44.5, 41.8, "paid")]
STILL_TITLE = ("The denial line on the product screen: a ruler from 0 to 100% with a solid mark at 25% and a dashed mark at 35%. "
               "A pointer sits at 25%. Below, four claims as bars; one denied claim is hatched")
STILL_CAPTION = ("A still of the product screen. 1 of 4 made-up claims is denied, so the pointer sits on the 25% line. "
                 "Tap a hatched row there to preview a won appeal.")


def denial_line_still():
    W, L, R, y = 300, 12, 288, 46
    x = lambda v: L + (R - L) * v / 100
    f = lambda v: f"{v:.1f}"
    out = [f'<svg class="nr-still" width="{W}" height="214" viewBox="0 0 {W} 214" role="img" aria-label="{STILL_TITLE}">',
           f"<title>{STILL_TITLE}</title>",
           f'<rect class="nr-still__past" x="{f(x(25))}" y="{y - 10}" width="{f(R - x(25))}" height="10"/>',
           f'<path class="nr-still__ink" d="M{L} {y}H{R}"/>']
    for v in (0, 50, 75, 100):
        out.append(f'<path class="nr-still__thin" d="M{f(x(v))} {y}v7"/>')
    out.append(f'<path class="nr-still__lim" d="M{f(x(25))} {y - 16}V{y + 11}"/>')
    out.append(f'<path class="nr-still__flag" d="M{f(x(35))} {y - 14}V{y + 11}"/>')
    p = x(25)
    out.append(f'<path class="nr-still__ptr" d="M{f(p)} {y - 18}l-7 -13h14z"/>')
    out.append(f'<text class="nr-still__n nr-still__n--lim" x="{f(x(25))}" y="{y + 29}" text-anchor="middle">25%</text>')
    out.append(f'<text class="nr-still__n" x="{f(x(35) + 8)}" y="{y + 29}">35%</text>')
    out.append(f'<text class="nr-still__n" x="{R}" y="{y + 29}" text-anchor="end">100%</text>')
    top, step, bw = 104, 27, 176
    for i, (_row, billed, paid, st) in enumerate(STILL_ROWS):
        yy = top + i * step
        w = bw * billed / 44.5
        out.append(f'<path class="nr-still__rule" d="M{L} {yy + 20}H{R}"/>')
        if st == "denied":
            out.append(f'<rect class="nr-still__denied" x="{L}" y="{yy}" width="{f(w)}" height="14"/>')
        else:
            out.append(f'<rect class="nr-still__billed" x="{L}" y="{yy}" width="{f(w)}" height="14"/>')
            out.append(f'<rect class="nr-still__paid" x="{L}" y="{yy}" width="{f(bw * paid / 44.5)}" height="14"/>')
        out.append(f'<text class="nr-still__n{" nr-still__n--lim" if st == "denied" else ""}" x="{L + bw + 14}" y="{yy + 12}">{st}</text>')
    out.append("</svg>")
    return "".join(out)


if __name__ == "__main__":
    if sys.argv[1:] == ["still"]:
        print(denial_line_still())
    else:
        print(claims_and_gap().figure(TITLE, "Teaching picture", 1, CAPTION))
