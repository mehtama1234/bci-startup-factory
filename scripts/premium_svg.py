"""Shared inline-SVG builders for the Sense.Silicon premium visual layer.

Pure functions that return self-contained SVG/HTML strings styled by docs/sd-kit/premium-wow.css.
No external chart libraries, no network: every chart works offline and follows the light/dark theme.
"""
from __future__ import annotations

import html
import re
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

try:
    import honest_labels as H
except ImportError:  # imported as scripts.premium_svg
    from scripts import honest_labels as H

STARTUPS_REL = "atlas_data/startups.json"


def esc(val: object) -> str:
    return html.escape(str(val if val is not None else ""), quote=True)


# --------------------------------------------------------------------------------------
# Modality -> bespoke 2.5D illustration + plain-English caption
# --------------------------------------------------------------------------------------
ART = {
    "platform_01_shared_core.jpg": "One shared engineering core feeds four workstations: chip design, surgery planning, hospital billing and the written evidence file.",
    "course_01_skull_barrier.jpg": "Cutaway of the layers between the outside world and the brain: scalp, skull, the veins on the brain surface, the surface sheet and the deep cortex.",
    "course_02_chip_heat_wall.jpg": "Exploded view of a coin-sized sealed implant and the heat it gives off. Brain tissue must stay under 2.0 °C of warming.",
    "course_03_hospital_to_home.jpg": "Five rooms from lab to home: bench, operating room, intensive care, outpatient clinic and the patient's living room.",
    "course_04_soft_threads_scar.jpg": "A stiff needle builds scar tissue around itself; thin flexible threads move with the brain and keep a clearer signal for longer.",
    "course_05_closed_loop_stim.jpg": "A lead with separate electrode segments sends small, balanced electrical pulses in one chosen direction.",
    "course_06_titanium_mri_seal.jpg": "Cutaway of a watertight titanium and ceramic capsule that keeps body fluid away from the electronics for years.",
}

MODALITY_ART = {
    "intracortical": "course_04_soft_threads_scar.jpg",
    "biohybrid": "course_04_soft_threads_scar.jpg",
    "ecog": "course_01_skull_barrier.jpg",
    "tfus": "course_01_skull_barrier.jpg",
    "bbb_fus": "course_01_skull_barrier.jpg",
    "endovascular": "course_06_titanium_mri_seal.jpg",
    "retinal": "course_06_titanium_mri_seal.jpg",
    "directional_dbs": "course_05_closed_loop_stim.jpg",
    "closed_loop_rns": "course_05_closed_loop_stim.jpg",
    "bioelectronic_vns": "course_05_closed_loop_stim.jpg",
    "spinal_bci": "course_05_closed_loop_stim.jpg",
    "noninvasive_eeg": "course_03_hospital_to_home.jpg",
    "td-fnirs": "course_03_hospital_to_home.jpg",
    "rapid_icu_eeg": "course_03_hospital_to_home.jpg",
    "cmos_afe": "course_02_chip_heat_wall.jpg",
    "wireless_me": "course_02_chip_heat_wall.jpg",
}

MODALITY_WHY = {
    "intracortical": "Why this picture: the electrodes sit inside brain tissue, so scar build-up decides how long the signal stays clear.",
    "biohybrid": "Why this picture: living cells meet electronics here, so how tissue reacts to the device sets the limit.",
    "ecog": "Why this picture: the sensor sheet rests on the brain surface, under the skull but above the tissue.",
    "tfus": "Why this picture: focused ultrasound has to pass through scalp and skull before it reaches its target deep in the brain.",
    "bbb_fus": "Why this picture: ultrasound passes through the skull to briefly open the brain's blood barrier so medicine can get in.",
    "endovascular": "Why this picture: the device travels through a vein, so the sealed electronics must survive inside the bloodstream.",
    "retinal": "Why this picture: an eye implant lives in fluid for years, so the seal around the electronics is the product.",
    "directional_dbs": "Why this picture: the lead steers its pulses toward the target and away from areas that cause side effects.",
    "closed_loop_rns": "Why this picture: the device listens first, then sends a short balanced pulse only when it detects a seizure starting.",
    "bioelectronic_vns": "Why this picture: small balanced pulses on a nerve change how the body's immune and organ signals behave.",
    "spinal_bci": "Why this picture: timed pulses to the spinal cord help the brain's movement commands reach the legs again.",
    "noninvasive_eeg": "Why this picture: nothing is implanted, so the product has to work in clinics and homes, not just in the lab.",
    "td-fnirs": "Why this picture: light-based sensing from outside the head moves from research labs into clinics and homes.",
    "rapid_icu_eeg": "Why this picture: the headband is used in intensive care and emergency rooms, where minutes matter.",
    "cmos_afe": "Why this picture: the chip sets how much heat an implant makes, and heat is the hard limit inside the head.",
    "wireless_me": "Why this picture: a tiny wireless implant has very little power to spend before it warms tissue.",
}


def art_for(s: dict) -> str:
    if s.get("id") == "ide-pilot-qms":
        return "platform_01_shared_core.jpg"
    return MODALITY_ART.get(s.get("modality", ""), "platform_01_shared_core.jpg")


def hero_figure(s: dict, prefix: str = "../", extra_class: str = "") -> str:
    art = art_for(s)
    why = MODALITY_WHY.get(s.get("modality", ""), "Why this picture: this company sells into the shared engineering core every brain device depends on.")
    if s.get("id") == "ide-pilot-qms":
        why = "Why this picture: this company sells the shared paperwork and test core that every brain-device team needs before a human study."
    alt = f"2.5D illustration for {s['name']}: {ART[art]}"
    return (
        f'<figure class="pw-hero {extra_class}">'
        f'<img src="{prefix}sd-kit/illustrations/{art}" alt="{esc(alt)}" width="1344" height="756" loading="lazy" decoding="async" />'
        f'<figcaption><b>FIG.</b><span>{esc(ART[art])} {esc(why)}</span></figcaption>'
        f"</figure>"
    )


# --------------------------------------------------------------------------------------
# 2x2 landscape scatter
# --------------------------------------------------------------------------------------
def scatter_2x2(
    startups: Sequence[dict],
    focus_id: Optional[str] = None,
    link_prefix: str = "",
    link_dir: str = "memos/",
    width: int = 560,
    height: int = 400,
    svg_id: str = "",
) -> str:
    """X = surgical depth (invasiveness), Y = signal clarity (bandwidth). Dots link to each memo."""
    L, R, T, B = 52, 18, 16, 46
    pw, ph = width - L - R, height - T - B

    def X(v: float) -> float:
        return L + pw * (v / 100.0)

    def Y(v: float) -> float:
        return T + ph * (1 - v / 100.0)

    parts: List[str] = []
    sid = f' id="{svg_id}"' if svg_id else ""
    title = "Where every company sits: surgical depth versus signal clarity"
    parts.append(
        f'<svg class="pw-svg pw-scatter"{sid} viewBox="0 0 {width} {height}" role="img" aria-labelledby="{svg_id or "sc"}-t" preserveAspectRatio="xMidYMid meet">'
        f'<title id="{svg_id or "sc"}-t">{esc(title)}</title>'
    )
    for v in (0, 25, 50, 75, 100):
        cls = "mid" if v == 50 else "grid"
        parts.append(f'<line class="{cls}" x1="{X(v):.1f}" y1="{T}" x2="{X(v):.1f}" y2="{T + ph}"/>')
        parts.append(f'<line class="{cls}" x1="{L}" y1="{Y(v):.1f}" x2="{L + pw}" y2="{Y(v):.1f}"/>')
        parts.append(f'<text class="tick" x="{X(v):.1f}" y="{T + ph + 15}" text-anchor="middle">{v}</text>')
        parts.append(f'<text class="tick" x="{L - 8}" y="{Y(v) + 4:.1f}" text-anchor="end">{v}</text>')
    parts.append(f'<rect class="ax" x="{L}" y="{T}" width="{pw}" height="{ph}"/>')
    parts.append(f'<text class="axt" x="{L + pw / 2:.1f}" y="{height - 6}" text-anchor="middle">Surgical depth → (0 = nothing implanted, 100 = inside brain tissue)</text>')
    parts.append(f'<text class="axt" transform="translate(13 {T + ph / 2:.1f}) rotate(-90)" text-anchor="middle">Signal clarity →</text>')
    q = [
        (X(3), Y(97), "start", "CLEAR SIGNAL · NO SURGERY"),
        (X(53), Y(97), "start", "CLEAR SIGNAL · DEEP SURGERY"),
        (X(3), Y(3) - 4, "start", "WEAK SIGNAL · NO SURGERY"),
        (X(97), Y(3) - 4, "end", "WEAK SIGNAL · DEEP SURGERY"),
    ]
    fc = next((s["coordinates_2x2"] for s in startups if s["id"] == focus_id), None)
    corners = [(0, 100), (68, 100), (0, 0), (100, 0)]
    for (x, y, anchor, label), (cx0, cy0) in zip(q, corners):
        if fc and abs(fc["invasiveness_0_to_100"] - cx0) < 30 and abs(fc["signal_bandwidth_0_to_100"] - cy0) < 14:
            continue  # keep the highlighted company's label readable
        parts.append(f'<text class="quad" x="{x:.1f}" y="{y + 9:.1f}" text-anchor="{anchor}">{label}</text>')

    focus = None
    for s in startups:
        if s["id"] == focus_id:
            focus = s
            continue
        c = s["coordinates_2x2"]
        cx, cy = X(c["invasiveness_0_to_100"]), Y(c["signal_bandwidth_0_to_100"])
        cls = "dot-ours" if s["cohort"] == "ours" else "dot-peer"
        r = 5.5 if focus_id else 7
        who = "NeuroForge studio concept" if s["cohort"] == "ours" else "Real-world company"
        tip = f"{s['name']} · {who} · {s.get('modality_label', '')} · depth {c['invasiveness_0_to_100']}, clarity {c['signal_bandwidth_0_to_100']} · {H.route_label(s)}"
        parts.append(
            f'<a href="{link_prefix}{link_dir}{s["id"]}.html" data-id="{esc(s["id"])}" data-cohort="{s["cohort"]}" aria-label="{esc(s["name"])}">'
            f'<circle class="{cls}" cx="{cx:.1f}" cy="{cy:.1f}" r="{r}"><title>{esc(tip)}</title></circle></a>'
        )
    if focus is not None:
        c = focus["coordinates_2x2"]
        cx, cy = X(c["invasiveness_0_to_100"]), Y(c["signal_bandwidth_0_to_100"])
        anchor = "end" if cx > L + pw * 0.62 else "start"
        dx = -16 if anchor == "end" else 16
        ly = cy - 12 if cy > T + 26 else cy + 22
        parts.append(f'<circle class="halo" cx="{cx:.1f}" cy="{cy:.1f}" r="17"/>')
        parts.append(f'<circle class="dot-focus" cx="{cx:.1f}" cy="{cy:.1f}" r="8"><title>{esc(focus["name"])} · depth {c["invasiveness_0_to_100"]}, clarity {c["signal_bandwidth_0_to_100"]}</title></circle>')
        parts.append(f'<text class="focus-lab" x="{cx + dx:.1f}" y="{ly:.1f}" text-anchor="{anchor}">{esc(focus["name"])}</text>')
    parts.append("</svg>")
    return "".join(parts)


# --------------------------------------------------------------------------------------
# 5-dimension diligence scorecard
# --------------------------------------------------------------------------------------
TIER_LABEL = {
    "atlas": "atlas estimate",
    "verified_primary_public": "verified_primary_public",
    "in_silico_engineering_model": "in_silico_engineering_model",
    "illustrative_commercial_model": "illustrative_commercial_model",
}

_NONMED = re.compile(r"Non-Medical|Consumer|Commercial Research|Non-Clinical|Non-diagnost|Subsystem Vendor|Semiconductor Subsystem", re.I)
_APPROVED = re.compile(r"PMA P\d+ Approved|510\(k\)[^;]*Cleared|Clearances|De Novo Authorized|CE Mark", re.I)
_IN_HUMANS = re.compile(r"IDE|Clinical|Trial|EFS|First-in-Human|Feasibility|Exploratory", re.I)

PATH_SPEED = {"nonmed": 90, "510k": 75, "de_novo": 60, "hde_pma": 45, "pma_class_iii": 30, "combo_cdrh_cber": 15}
PATH_PLAIN = {
    "nonmed": "no medical claim, so no FDA device review",
    "510k": "FDA 510(k): show it matches a device already on the market",
    "de_novo": "FDA De Novo: new low-to-moderate risk device",
    "hde_pma": "Humanitarian path for rare conditions",
    "pma_class_iii": "FDA PMA: the full high-risk implant review",
    "combo_cdrh_cber": "Drug-plus-device review by two FDA centers",
}


def peer_path_kind(pathway_text: str) -> str:
    t = pathway_text or ""
    if re.search(r"510\(k\)", t):
        return "510k"
    if re.search(r"De Novo", t, re.I):
        return "de_novo"
    if re.search(r"\bHDE\b|\bHUD\b", t):
        return "hde_pma"
    if _NONMED.search(t):
        return "nonmed"
    return "pma_class_iii"


def stage_kind(s: dict) -> str:
    """'concept' (our in-silico studio), 'approved', 'in_humans', or 'nonmed'."""
    if s["cohort"] == "ours":
        return "concept"
    t = s.get("regulatory_pathway", "")
    if _APPROVED.search(t):
        return "approved"
    if _NONMED.search(t) and not _IN_HUMANS.search(t.replace("Non-Clinical", "")):
        return "nonmed"
    if _IN_HUMANS.search(t) or re.search(r"Breakthrough", t):
        return "in_humans"
    return "nonmed"


def scorecard(s: dict, reg_profiles: Dict[str, dict], codes: Sequence[dict]) -> Tuple[List[dict], str]:
    c = s["coordinates_2x2"]
    ours = s["cohort"] == "ours"
    if ours:
        kind = (reg_profiles.get(s["id"]) or {}).get("fda_pathway_id", "pma_class_iii")
    else:
        kind = peer_path_kind(s.get("regulatory_pathway", ""))
    stage = stage_kind(s)

    # Hospital pay readiness: does a US billing code already pay for this kind of procedure?
    name_l = s["name"].lower()
    pay_note = ""
    if ours:
        tc = " ".join((reg_profiles.get(s["id"]) or {}).get("target_billing_codes", []))
        if re.search(r"No CMS|OEM|Licensing|Assay", tc):
            pay, pay_note = 55, "sells to companies, not hospitals"
        elif re.search(r"CPT|DRG", tc):
            pay, pay_note = 62, "existing code it plans to use"
        else:
            pay, pay_note = 40, "relies on add-on payments"
        pay_tier = "illustrative_commercial_model"
    else:
        active = any(name_l in " ".join(code.get("active_users", [])).lower() for code in codes)
        if active:
            pay, pay_note = 88, "already bills under a US code"
        elif stage == "approved":
            pay, pay_note = 70, "cleared product, coverage still building"
        elif stage == "nonmed":
            pay, pay_note = 55, "sells direct, no hospital billing"
        else:
            pay, pay_note = 28, "no hospital payment yet"
        pay_tier = "verified_primary_public"

    evid_map = {"concept": 18, "nonmed": 50, "in_humans": 62, "approved": 88}
    evid_note = {
        "concept": "computer models only; no human data",
        "nonmed": "sold product, no medical claim",
        "in_humans": "human studies under way",
        "approved": "regulator has cleared a product",
    }[stage]
    evid_tier = "in_silico_engineering_model" if ours else "verified_primary_public"

    rows = [
        {"name": "Signal Clarity", "val": c["signal_bandwidth_0_to_100"], "note": "how much brain detail it reads", "tier": "atlas"},
        {"name": "Surgical Simplicity", "val": 100 - c["invasiveness_0_to_100"], "note": "100 = nothing implanted", "tier": "atlas"},
        {"name": "Regulatory Speed", "val": PATH_SPEED.get(kind, 30), "note": PATH_PLAIN.get(kind, ""), "tier": "verified_primary_public" if not ours else "illustrative_commercial_model"},
        {"name": "Hospital Pay Readiness", "val": pay, "note": pay_note, "tier": pay_tier},
        {"name": "Evidence Maturity", "val": evid_map[stage], "note": evid_note, "tier": evid_tier},
    ]
    return rows, stage


def scorecard_svg(rows: Sequence[dict], width: int = 380) -> str:
    rh, top = 50, 6
    height = top + rh * len(rows) + 4
    lx, bw = 0, width - 46
    out = [f'<svg class="pw-svg pw-scorecard" viewBox="0 0 {width} {height}" role="img" aria-label="Five-part diligence scorecard">']
    for i, r in enumerate(rows):
        y = top + i * rh
        v = max(0, min(100, int(r["val"])))
        sim = r["tier"] == "in_silico_engineering_model"
        out.append(f'<text class="bar-name" x="{lx}" y="{y + 12}">{esc(r["name"])}</text>')
        out.append(f'<text class="bar-src" x="{lx + bw}" y="{y + 12}" text-anchor="end">{esc(TIER_LABEL.get(r["tier"], r["tier"]))}</text>')
        out.append(f'<rect class="bar-bg" x="{lx}" y="{y + 18}" width="{bw}" height="12" rx="2"/>')
        cls = "bar-sim" if sim else ("bar" if r["tier"] != "atlas" else "bar-alt")
        dash = ""
        out.append(f'<rect class="{cls}" x="{lx}" y="{y + 18}" width="{bw * v / 100:.1f}" height="12" rx="2"{dash}><title>{esc(r["name"])}: {v}/100 · {esc(r["note"])}</title></rect>')
        out.append(f'<text class="bar-val" x="{width}" y="{y + 29}" text-anchor="end">{v}</text>')
        out.append(f'<text class="bar-src" x="{lx}" y="{y + 43}">{esc(r["note"])}</text>')
    out.append("</svg>")
    return "".join(out)


# --------------------------------------------------------------------------------------
# 2026-2031 outlook
# --------------------------------------------------------------------------------------
def outlook(s: dict, stage: str, kind: str) -> List[Tuple[str, str, str]]:
    if stage == "concept":
        plans = {
            "510k": [
                ("Bench and usability tests", "Finish lab and human-factors testing, then hold an FDA pre-submission meeting."),
                ("Planned 510(k) filing", "If the tests hold, file against a device already on the market that does the same job; FDA review typically takes months, not years."),
                ("First hospital sales", "Sell into hospitals under billing codes that already exist."),
            ],
            "de_novo": [
                ("Small feasibility study", "Run a short study in a few dozen people to show the device is safe and does what it claims."),
                ("Planned De Novo request", "If the study holds, ask FDA to create a new device category, since no device on the market does the same job."),
                ("First payer decisions", "Start with cash-pay and research sites while insurers decide on coverage."),
            ],
            "hde_pma": [
                ("Animal and bench safety", "Show the sealed implant survives years in fluid and stays inside heating limits."),
                ("Humanitarian filing", "Use the rare-condition path, which needs proof of safety and likely benefit."),
                ("Limited first sales", "Sell to a small number of specialist centers under a capped yearly number of patients."),
            ],
            "combo_cdrh_cber": [
                ("Lab assays with partners", "Sell lab testing to drug companies while the long medical path is planned."),
                ("Enabling studies", "Complete the animal and manufacturing work both FDA centers ask for."),
                ("First-in-human plan", "Open a small first study only if the earlier steps hold up."),
            ],
        }
        default = [
            ("Bench and animal safety", "Prove heating, charge and seal limits on the bench and in animals; file for an FDA study exemption (IDE)."),
            ("First people implanted", "Run an early feasibility study in roughly 5 to 10 people at academic hospitals."),
            ("Larger pivotal study", "Enroll the bigger study FDA needs for full approval; approval itself would likely come after 2031."),
        ]
        rows = plans.get(kind, default)
    elif stage == "approved":
        rows = [
            ("Grow hospital base", "Add hospitals and train more surgeons or technicians on the cleared product."),
            ("New uses for the device", "Run studies to add new conditions or patient groups to the approved label."),
            ("Next device and wider coverage", "Ship an improved version and push for broader insurer coverage."),
        ]
    elif stage == "in_humans":
        rows = [
            ("Early study results", "Keep enrolling people and publish safety and performance data."),
            ("Pivotal study design", "Agree the larger study with regulators and start enrolling if early results hold."),
            ("First regulatory decision", "A first approval decision becomes possible near the end of this window."),
        ]
    else:
        rows = [
            ("Grow research and direct sales", "Sell to researchers, developers and companies that need brain data."),
            ("Choose a medical claim", "Decide whether to pursue a regulated medical use or stay outside FDA review."),
            ("Regulated product line, if pursued", "Any medical version would start its own FDA path in this window."),
        ]
    years = ["2026–2027", "2027–2029", "2029–2031"]
    return [(years[i], rows[i][0], rows[i][1]) for i in range(3)]


def outlook_html(items: Iterable[Tuple[str, str, str]]) -> str:
    lis = "".join(f'<li><span class="yr">{esc(y)}</span><strong>{esc(h)}</strong>{esc(b)}</li>' for y, h, b in items)
    return f'<ol class="pw-outlook">{lis}</ol>'


def ico(name: str, prefix: str = "../") -> str:
    return (
        f'<span class="sd-ico sm" style="-webkit-mask-image:url(\'{prefix}sd-kit/icons/{name}.svg\');'
        f'mask-image:url(\'{prefix}sd-kit/icons/{name}.svg\');" aria-hidden="true"></span>'
    )


def action_footer(s: dict, prefix: str = "../") -> str:
    peer = (s.get("peer_links") or [None])[0]
    if not peer:
        peer = "neuralink" if s["id"] != "neuralink" else "synchron"
    a = s["id"] if s["cohort"] == "ours" else "spikelink-os"
    b = peer if s["cohort"] == "ours" else s["id"]
    return (
        '<nav class="pw-actions no-print" aria-label="Next steps">'
        f'<a class="pw-act pw-act--primary" href="{prefix}BCI_HEAD_TO_HEAD.html?a={esc(a)}&amp;b={esc(b)}">{ico("columns", prefix)} Compare Head-to-Head →</a>'
        f'<a class="pw-act" href="{prefix}BCI_PHYSICS_SAFETY_BENCH.html">{ico("thermometer", prefix)} Test Chip Heat →</a>'
        f'<a class="pw-act" href="{prefix}BCI_REIMBURSEMENT_PAYER.html">{ico("scale", prefix)} Model Hospital Pay →</a>'
        f'<a class="pw-act" href="{prefix}BCI_COMMUNITY_HUB.html">{ico("team", prefix)} Save &amp; Share in Team Workspace →</a>'
        "</nav>"
    )


# --------------------------------------------------------------------------------------
# Generic building blocks for slide visuals
# --------------------------------------------------------------------------------------
def hbar(rows: Sequence[Tuple[str, float, str]], title: str, fmt=lambda v: f"{v:g}", accent: int = -1, width: int = 620, label_w: int = 230) -> str:
    """rows: (label, value, note). Coffee bars; the row at index `accent` is the single rust highlight."""
    rh = 30 if any(r[2] for r in rows) else 24
    H = rh * len(rows) + 8
    mx = max((r[1] for r in rows), default=1) or 1
    sc = (width - label_w - 70) / mx
    out = [f'<svg class="pw-svg" viewBox="0 0 {width} {H}" role="img" aria-label="{esc(title)}">']
    for i, (lab, v, note) in enumerate(rows):
        y = 4 + i * rh
        cls = "accent" if i == accent else ("bar" if i % 2 == 0 else "bar-alt")
        out.append(f'<text class="bar-name" x="0" y="{y + 13}">{esc(lab)}</text>')
        if note:
            out.append(f'<text class="bar-src" x="0" y="{y + 25}">{esc(note)}</text>')
        out.append(f'<rect class="{cls}" x="{label_w}" y="{y + 2}" width="{max(2, v * sc):.1f}" height="15" rx="2"><title>{esc(lab)}: {esc(fmt(v))}</title></rect>')
        out.append(f'<text class="bar-val" x="{label_w + max(2, v * sc) + 6:.1f}" y="{y + 14}">{esc(fmt(v))}</text>')
    out.append("</svg>")
    return "".join(out)


def flow(steps: Sequence[Tuple[str, str]], title: str, width: int = 720, accent: int = -1) -> str:
    """Left-to-right boxes joined by arrows. steps: (heading, small text)."""
    n = len(steps)
    gap = 26
    bw = (width - gap * (n - 1)) / n
    H = 92
    out = [f'<svg class="pw-svg" viewBox="0 0 {width} {H}" role="img" aria-label="{esc(title)}">']
    for i, (h, sub) in enumerate(steps):
        x = i * (bw + gap)
        fill = "var(--rust)" if i == accent else "var(--pw-c700)" if i == n - 1 else "var(--paper)"
        tc = "var(--pw-cream)" if (i == accent or i == n - 1) else "var(--ink)"
        sc = "var(--pw-c100)" if (i == accent or i == n - 1) else "var(--muted)"
        out.append(f'<rect x="{x:.1f}" y="6" width="{bw:.1f}" height="80" rx="6" style="fill:{fill};stroke:var(--pw-c700);stroke-width:1.2"/>')
        out.append(f'<text x="{x + 12:.1f}" y="32" style="fill:{tc};font-family:var(--font-display);font-size:14px;font-weight:700;">{esc(h)}</text>')
        words, line, lines = sub.split(), "", []
        maxc = max(10, int((bw - 20) / 6.6))
        for w in words:
            if len(line) + len(w) + 1 > maxc:
                lines.append(line); line = w
            else:
                line = (line + " " + w).strip()
        lines.append(line)
        for j, ln in enumerate(lines[:3]):
            out.append(f'<text x="{x + 12:.1f}" y="{52 + j * 13}" style="fill:{sc};font-size:10.5px;">{esc(ln)}</text>')
        if i < n - 1:
            ax = x + bw + 4
            out.append(f'<path d="M{ax:.1f},46 L{ax + gap - 8:.1f},46" style="stroke:var(--pw-c500);stroke-width:1.5;fill:none"/><path d="M{ax + gap - 10:.1f},41 L{ax + gap - 4:.1f},46 L{ax + gap - 10:.1f},51 Z" style="fill:var(--pw-c500)"/>')
    out.append("</svg>")
    return "".join(out)


def money_amount(txt: str) -> Optional[float]:
    """First $ amount in a string, in $M (e.g. '$3.7B' -> 3700, '$207.3M' -> 207.3)."""
    m = re.search(r"\$\s?([\d.,]+)\s?([MB])", txt or "")
    if not m:
        return None
    v = float(m.group(1).replace(",", ""))
    return v * 1000 if m.group(2) == "B" else v
