"""Build the 10-Slide House-Kit Cluster-8 Commercial Opportunity Pitch Deck directly from
`content/research/cluster8-commercial-opportunity-2026.md` with bespoke inline SVG visuals.

Output:
  - docs/decks/cluster8-commercial-opportunity-2026.html
"""
from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def _e(s: str) -> str:
    return html.escape(s, quote=True)


def _fig_margin_comparison_svg() -> str:
    rows = [
        ("Cluster-8 B2B Software (Illustrative)", 88, "85–90%+ GM · Sells to all 85+ makers", True),
        ("Ceribell Bedside AI (Public record)", 89.5, "87–92% GM · $115–117M FY26E", False),
        ("Inspire Medical Nerve (Public record)", 84.5, "83–85%+ GM · $912M FY25", False),
        ("NeuroPace Brain Implant (Public record)", 84.8, "84.8% GM · 10+ yrs to $100M", False),
        ("Open-Skull Pre-Approval Startup", 0, "7–10 yrs & $50M–$150M before $1", False),
    ]
    W, H = 760, 236
    pad_l, pad_r, pad_t = 248, 225, 36
    plot_w = W - pad_l - pad_r
    bars = []
    for i, (lbl, pct, note, is_focus) in enumerate(rows):
        y = pad_t + i * 36
        bw = max(6.0, (pct / 100.0) * plot_w) if pct > 0 else 6.0
        fill = "var(--rust)" if is_focus else ("var(--mute)" if pct == 0 else "var(--ink)")
        bars.append(
            f'<text x="{pad_l - 10}" y="{y + 15}" text-anchor="end" font-family="var(--font-ui)" font-size="11.5" font-weight="600" fill="var(--ink)">{_e(lbl)}</text>'
            f'<rect x="{pad_l}" y="{y}" width="{bw:.1f}" height="21" rx="3" fill="{fill}" />'
            f'<text x="{pad_l + bw + 8:.1f}" y="{y + 15}" font-family="var(--font-mono)" font-size="11" font-weight="700" fill="{fill}">{_e(note)}</text>'
        )
    return (
        f'<figure class="nf-chart-card" aria-label="Gross margin and time to revenue comparison">\n'
        f'  <svg viewBox="0 0 {W} {H}" role="img" aria-label="Comparison of software gross margins versus open-skull implant timelines">\n'
        f'    <text x="16" y="20" font-family="var(--font-mono)" font-size="11" letter-spacing="1.1" fill="var(--mute)">WHY CLUSTER-8 SOFTWARE BEATS BETTING 10 YEARS ON ONE IMPLANT</text>\n'
        f'    {"".join(bars)}\n'
        f'  </svg>\n'
        f'  <figcaption class="hk-figplate"><b class="hk-figplate__n">FIG. 1</b>'
        f'<span class="hk-figplate__t">Selling shared safety, MRI, FDA-update, and billing software earns recurring revenue today without waiting a decade for one chip to clear trials.</span>'
        f'<span class="hk-pill hk-label">Public record + planning model</span></figcaption>\n'
        f'</figure>'
    )


def _fig_arr_ladder_svg() -> str:
    # Illustrative planning tiers (clearly labeled as illustrative, NOT booked sales)
    tiers = [
        ("VC & Medtech Analysts (40 seats)", 720, "$720K / yr (40 x $18K)"),
        ("Hospital Systems (25 sites)", 900, "$900K / yr (25 x $36K)"),
        ("Device Makers (20 of 85+ cos)", 2000, "$2.00M / yr (20 x $100K)"),
        ("Combined Early Footprint", 3620, "$3.62M / yr illustrative ARR"),
    ]
    W, H = 760, 210
    pad_l, pad_r, pad_t = 232, 200, 36
    plot_w = W - pad_l - pad_r
    bars = []
    for i, (lbl, val, note) in enumerate(tiers):
        y = pad_t + i * 38
        bw = (val / 3800.0) * plot_w
        fill = "var(--rust)" if i == 3 else "var(--ink)"
        bars.append(
            f'<text x="{pad_l - 10}" y="{y + 15}" text-anchor="end" font-family="var(--font-ui)" font-size="12" font-weight="600" fill="var(--ink)">{_e(lbl)}</text>'
            f'<rect x="{pad_l}" y="{y}" width="{bw:.1f}" height="22" rx="3" fill="{fill}" />'
            f'<text x="{pad_l + bw + 8:.1f}" y="{y + 15}" font-family="var(--font-mono)" font-size="11.5" font-weight="700" fill="{fill}">{_e(note)}</text>'
        )
    return (
        f'<figure class="nf-chart-card" aria-label="Illustrative annual recurring revenue planning ladder">\n'
        f'  <svg viewBox="0 0 {W} {H}" role="img" aria-label="Illustrative planning model showing $3.62M annual recurring revenue across 20 device makers, 25 hospitals, and 40 investor seats">\n'
        f'    <text x="16" y="20" font-family="var(--font-mono)" font-size="11" letter-spacing="1.1" fill="var(--mute)">ILLUSTRATIVE B2B PLANNING MODEL (NOT BOOKED SALES)</text>\n'
        f'    {"".join(bars)}\n'
        f'  </svg>\n'
        f'  <figcaption class="hk-figplate"><b class="hk-figplate__n">FIG. 2</b>'
        f'<span class="hk-figplate__t">A modest early footprint of 20 device makers, 25 hospitals, and 40 investor seats models to ~$3.6M/yr ARR with zero hardware manufacturing risk.</span>'
        f'<span class="hk-pill hk-label">Teaching picture</span></figcaption>\n'
        f'</figure>'
    )


def main() -> None:
    fig1 = _fig_margin_comparison_svg()
    fig2 = _fig_arr_ladder_svg()

    slides = [
        (
            "title",
            "COMMERCIAL OPPORTUNITY DECK · CLUSTER-8 B2B SOFTWARE SUITE",
            "Why Selling Safety, MRI, and Billing Software to 85 Brain-Device Makers Beats Betting Ten Years on One Chip",
            "A plain-word commercial plan built on our 158-company analysis and Fortune-500 10-K filings: 9 out of 9 neglected problems solved, multi-tenant team workspaces, and a 60-second developer CLI.",
            "Open with the simple business reality: hardware makers spend 10 years fighting physics while software serving all 85+ makers earns recurring revenue today.",
        ),
        (
            "std",
            "THE COMMERCIAL MATH · SOFTWARE VS IMPLANT TIMELINES",
            "Selling shared safety and billing software keeps nearly 90 cents on the dollar without a ten-year trial wait",
            fig1,
            "Contrast Ceribell (87-92% GM, $115-117M FY26E) and NeuroPace (10+ years to $100M) with Cluster-8 B2B software serving all 85+ device makers.",
        ),
        (
            "std",
            "GOAL 1 · FOUR URGENT CLUSTER-8 PRODUCTS LIVE TODAY",
            "All 85 device makers hit the exact same four hospital, MRI, FDA-update, and continuity walls",
            '<div class="kgrid">'
            '<div class="kcard is-rust"><b>AgedLead MRI Guard</b><p>Checks 5-year bent or worn leads (<= 2.0 C rise, <= 20% drift, >= 4 mm bend) so hospitals stop cancelling routine MRI scans.</p></div>'
            '<div class="kcard is-rust"><b>PCCP Drift Verifier</b><p>Tests self-updating brain AI against locked FDA PCCP limits (<= 0.5% false triggers, 0% stim jump) to avoid 9-month review delays.</p></div>'
            '<div class="kcard is-rust"><b>CPT Bridge Simulator</b><p>Models hospital margin (>= 15%), OR time (<= 90 min), and CPT bridge coverage (>= 85%) to prevent Inspire-style billing freezes.</p></div>'
            '<div class="kcard is-rust"><b>OrphanEscrow Vault</b><p>Verifies >= 36-month patient support reserves, >= 1.5x spare chargers, and <= 30-day open firmware escrow for IRB approval.</p></div>'
            '</div>',
            "Walk through the four Wave 3 products built and verified end-to-end on our reusable platform.",
        ),
        (
            "std",
            "WAVE 4 · COMPLETING ALL NINE UNSOLVED WHITE-SPACE PROBLEMS",
            "Adding CaregiverSetup Check and ExplantFailure Lab completes nine out of nine neglected field problems",
            '<div class="kgrid">'
            '<div class="kcard is-rust"><b>CaregiverSetup Check (#78)</b><p>Verifies untrained family setup under 120 seconds, >= 95% first-try contact, and <= 45-second auto-calibration so devices stay out of drawers.</p></div>'
            '<div class="kcard is-rust"><b>ExplantFailure Lab (#79)</b><p>Tracks sterile 24-hour intake, <= 5% coating peel, <= 5000 ppm seal moisture, and 14-day anonymized failure reports across the field.</p></div>'
            '<div class="kcard"><b>Already Built in Waves 1 &amp; 2</b><p>TonalSpeech BCI (Problem #3), OpticalHelmet SNR for dark/curly hair (Problem #4), and OPM-MEG Shield for pediatric motion (Problem #5).</p></div>'
            '</div>',
            "Highlight that Wave 4 closes the final two gaps so all 9 unsolved problems from our Affinity Report are live, verified software products.",
        ),
        (
            "std",
            "GOAL 2 · MULTI-TENANT B2B CLOUD WORKSPACE",
            "Private organization workspaces, SHA-256 API keys, and CSV diligence exports turn point tools into a sticky platform",
            '<div class="kgrid">'
            '<div class="kcard"><b>Private Team Workspaces</b><p>Strict organization isolation keeps VC buyout reviews, hospital MRI checks, and FDA runs locked inside each team.</p></div>'
            '<div class="kcard"><b>SHA-256 Hashed API Keys</b><p>Device makers issue nf_live_ keys for CI pipelines; keys are stored as one-way hashes with instant revocation and 30-day metering.</p></div>'
            '<div class="kcard is-rust"><b>One-Click Diligence Exports</b><p>Export every organization-scoped safety verdict and hospital margin model directly to CSV or printable PDF memos.</p></div>'
            '</div>',
            "Explain why enterprise buyers need multi-tenant isolation, API keys, usage meters, and exportable spreadsheets.",
        ),
        (
            "std",
            "GOAL 3 · 60-SECOND DEVELOPER CLI & 14-DAY PILOT KIT",
            "Letting engineers run a free 60-second local check cuts months out of hospital and medtech sales cycles",
            '<div class="kgrid">'
            '<div class="kcard is-rust"><b>Zero-Dependency Python CLI</b><p>Engineers run <code>python -m neuroforge_sdk.cli check aged-lead-mri-guard</code> offline on their laptop with zero signup or cloud lock-in.</p></div>'
            '<div class="kcard"><b>Hospital &amp; VC 14-Day Pilot Kit</b><p>Includes sample reports, plain-word IT security answers (zero patient health data required), and clear pass/fail pilot criteria.</p></div>'
            '</div>',
            "Show how bottom-up developer trust plus a ready-to-use hospital IT security sheet removes 9-month sales friction.",
        ),
        (
            "std",
            "ILLUSTRATIVE REVENUE MODEL · MODEST EARLY FOOTPRINT",
            "Twenty device makers, twenty-five hospitals, and forty investor seats model to $3.6M in annual recurring revenue",
            fig2,
            "State clearly that these are illustrative planning tiers, not booked sales—showing how high-margin B2B software scales without hardware capex.",
        ),
        (
            "std",
            "STRATEGIC BUYER VALUE · MEDTRONIC, ABBOTT, BOSTON SCIENTIFIC",
            "Fortune-500 acquirers check the exact same four MRI, FDA, billing, and continuity records before buying any startup",
            '<div class="kgrid">'
            '<div class="kcard"><b>Medtronic ($36.4B) &amp; Abbott ($44.3B)</b><p>Must verify 5-year MRI lead safety and clean firmware records before putting a startup implant into global hospital contracts.</p></div>'
            '<div class="kcard"><b>Boston Scientific ($20.1B)</b><p>Buys de-risked winners like Axonics once operating-room steps, hospital margin, and Medicare CPT codes are proven.</p></div>'
            '<div class="kcard is-rust"><b>Shared Diligence Standard</b><p>Holding standardized MRI, PCCP, CPT, and escrow proof across 164 companies makes NeuroForge the neutral verification layer.</p></div>'
            '</div>',
            "Connect our 158-company Fortune-500 10-K analysis directly to why big medtech cares about Cluster-8 verification.",
        ),
        (
            "std",
            "ENGINEERING PROOF · BUILT & VERIFIED END TO END",
            "Seventy-nine live startups, 164-company comparator, and six-dimension automated QA already running today",
            '<div class="kgrid">'
            '<div class="kcard"><b>Reusable Modular Platform</b><p>Shared validation, audit ledger, tenant auth, metering, and House-Kit UI let each new product launch in hours with identical rigor.</p></div>'
            '<div class="kcard"><b>Six-Dimension QA Gate</b><p>Every Wave 1–4 product passes 25 backend tests, 72 fuzz tests, 100% mutant kill rate, 60-req load test, and Desktop/Mobile Playwright HCI.</p></div>'
            '<div class="kcard is-rust"><b>Zero-Jargon Plain Language</b><p>All 700+ guides, decks, white papers, and Lean briefs pass automated everyday-word checks with zero banned buzzwords.</p></div>'
            '</div>',
            "Emphasize that this is working, tested software—not just slides.",
        ),
        (
            "std",
            "NEXT STEPS · START A 14-DAY PILOT TODAY",
            "Run a 60-second local check or launch a private team workspace in two clicks",
            '<div class="kgrid">'
            '<div class="kcard is-rust"><b>1. Run Locally</b><p><code>python -m neuroforge_sdk.cli check aged-lead-mri-guard</code> — test MRI, PCCP, CPT, escrow, caregiver, or explant limits offline.</p></div>'
            '<div class="kcard"><b>2. Open Team Workspace</b><p>Visit <code>BCI_WORKSPACE_PORTAL.html</code> to bootstrap a demo org, issue a hashed API key, and export your first CSV diligence sheet.</p></div>'
            '<div class="kcard"><b>3. Compare All 164 Companies</b><p>Use <code>BCI_HEAD_TO_HEAD_V2.html</code> alongside the 16-slide Affinity &amp; Fortune-500 Keynote for board or committee review.</p></div>'
            '</div>',
            "Close with clear, immediate next actions for hospital committees, device makers, and investors.",
        ),
    ]

    total = len(slides)
    blocks = []
    for idx, (kind, kicker, head, body, note) in enumerate(slides, 1):
        cls = "hk-slide hk-slide--title" if kind == "title" else "hk-slide"
        inner = (
            f'<h1 class="hk-slide__head">{_e(head)}</h1><p class="hk-slide__lede">{_e(body)}</p>'
            f'<p class="hk-slide__foot">Press P for presenter notes, timers, and PDF print.</p>'
            if kind == "title"
            else f'<h2 class="hk-slide__head">{_e(head)}</h2><div class="hk-slide__body">{body}</div>'
            f'<p class="hk-slide__foot">Source: <code>content/research/cluster8-commercial-opportunity-2026.md</code></p>'
        )
        blocks.append(
            f'  <section class="{cls}" data-hk-scope data-speaker-note="{_e(note)}">\n'
            f'    <p class="hk-kicker">{_e(kicker)}</p>\n'
            f'    {inner}\n'
            f'    <p class="hk-slide__plate">{idx:02d} <span>/ {total:02d}</span></p>\n'
            f'  </section>'
        )

    deck_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cluster-8 Commercial Opportunity Pitch Deck (10 Slides)</title>
<meta name="description" content="Ten-slide plain-word commercial deck explaining why safety, MRI, FDA-update, and hospital billing software for 85+ brain-device makers beats betting ten years on one chip.">
<link rel="stylesheet" href="../sd-kit/house-kit/fonts.css">
<link rel="stylesheet" href="../sd-kit/house-kit/tokens.css">
<link rel="stylesheet" href="../sd-kit/house-kit/components.css">
<link rel="stylesheet" href="../sd-kit/house-kit/premium.css">
<link rel="stylesheet" href="../sd-kit/house-kit/deck.css">
<style>
  .kgrid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:12px; font-size:14.5px; line-height:1.5; }}
  .kcard {{ background:var(--card); border:1px solid var(--line); border-radius:8px; padding:14px 16px; }}
  .kcard.is-rust {{ border-left:4px solid var(--rust); }}
  .kcard b {{ display:block; font-family:var(--font-display); font-size:16.5px; color:var(--espresso); margin-bottom:4px; }}
  .kcard p {{ margin:0; color:var(--ink); }}
  .nf-chart-card {{ background:var(--card); border:1px solid var(--line); border-radius:var(--r); padding:14px 16px; margin:4px 0; }}
  .nf-chart-card svg {{ width:100%; height:auto; display:block; max-height:340px; }}
</style>
</head>
<body>
<header class="hk-appbar" style="position:sticky;top:0;z-index:40;background:#2a1f19;color:#fbf8f2;padding:10px 18px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between">
  <div style="font:700 14px/1.2 system-ui,sans-serif">NeuroForge &middot; Cluster-8 Commercial Opportunity Deck (10 Slides)</div>
  <nav style="display:flex;gap:8px;font:600 13px/1 system-ui,sans-serif">
    <a href="../BCI_WORKSPACE_PORTAL.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">Workspace Portal</a>
    <a href="affinity-diagram-and-fortune500-earnings-2026.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">Affinity Keynote</a>
    <a href="index.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">All Decks</a>
    <a href="../index.html" style="color:#fbf8f2;text-decoration:none;padding:8px 10px;border:1px solid rgba(251,248,242,.3);border-radius:6px">Home</a>
  </nav>
</header>
<main class="hk-deck" data-ssot="content/research/cluster8-commercial-opportunity-2026.md">
{chr(10).join(blocks)}
</main>
<script src="../sd-kit/house-kit/deck.js" defer></script>
</body>
</html>
"""
    (DOCS / "decks" / "cluster8-commercial-opportunity-2026.html").write_text(deck_html, encoding="utf-8")
    print(json.dumps({"status": "OK", "deck": "docs/decks/cluster8-commercial-opportunity-2026.html", "slides": total}, indent=2))


if __name__ == "__main__":
    main()
