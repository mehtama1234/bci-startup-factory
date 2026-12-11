"""R5-compliant archival HTML session reports, RO-Crate .zip export, and offline verification."""

from __future__ import annotations

import hashlib
import html
import io
import json
import math
import re
import tempfile
import uuid
import zipfile
import zlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .calculators import resolve_ai_for_sciences_root
from .signing import (
    ALGORITHM_ID,
    load_signing_key,
    sign_manifest_payload,
    verify_manifest_signature,
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_session_packet(
    store: Any,
    *,
    workspace: str,
    persona: str = "scientist",
    reviewer_name: str = "Workbench Practitioner",
    completed_steps: list[Any] | None = None,
    events: list[dict[str, Any]] | None = None,
    artifacts: dict[str, Any] | None = None,
    summary_title: str | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble and durably persist a SHA-256 fingerprinted Session Proof Packet."""
    packet_id = f"pkt-{uuid.uuid4().hex[:10]}"
    now_utc = _now_iso()
    steps_list = list(completed_steps or [])
    events_list = list(events or [])
    artifacts_dict = dict(artifacts or {})
    clean_persona = str(persona or "scientist").strip().lower()
    clean_ws = str(workspace or "tenant-demo").strip() or "tenant-demo"
    clean_reviewer = str(reviewer_name or "Workbench Practitioner").strip() or "Workbench Practitioner"

    core: dict[str, Any] = {
        "schema_version": "sdl.journey_session_packet.v95",
        "packet_id": packet_id,
        "workspace": clean_ws,
        "persona": clean_persona,
        "reviewer_name": clean_reviewer,
        "generated_at_utc": now_utc,
        "completed_count": len(steps_list),
        "completed_steps": steps_list,
        "events": events_list[:50],
        "artifacts": artifacts_dict,
    }
    if summary_title:
        core["summary_title"] = str(summary_title)
    if extra:
        core["extra"] = dict(extra)

    pkt_sha = hashlib.sha256(
        json.dumps(core, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    ).hexdigest()

    key_cfg = load_signing_key()
    if key_cfg.is_demo_key:
        disclosure_text = (
            "Checked in simulation on this server with a demo signing key (sdl-demo-key-v94). "
            "No physical lab robot or remote GPU ran unless explicitly configured."
        )
    else:
        disclosure_text = (
            f"Checked in simulation on this server and signed with configured Ed25519 key "
            f"({key_cfg.key_id}, mode={key_cfg.signing_mode}). "
            "No physical lab robot or remote GPU ran unless explicitly configured."
        )

    md_lines = [
        f"# Startup Factory Science Session Packet ({packet_id})",
        f"- **Role / App:** {clean_persona}",
        f"- **Reviewer:** {clean_reviewer}",
        f"- **Workspace:** {clean_ws}",
        f"- **Steps Completed:** {len(steps_list)}",
        f"- **Packet SHA-256:** `{pkt_sha}`",
        f"- **Signing Key:** `{key_cfg.key_id}` ({key_cfg.signing_mode})",
        "",
        "## Recorded Checks",
    ]
    for ev in events_list[:20]:
        md_lines.append(f"- **[{ev.get('verdict', 'DONE')}] {ev.get('title', 'Check')}:** {ev.get('detail', '')}")
    md_lines.append("")
    md_lines.append(f"_Disclosure: {disclosure_text}_")

    packet = {
        **core,
        "packet_sha256": pkt_sha,
        "signing_key_id": key_cfg.key_id,
        "signing_mode": key_cfg.signing_mode,
        "is_demo_key": key_cfg.is_demo_key,
        "report_url": f"/api/packets/{packet_id}/report.html",
        "archive_url": f"/api/packets/{packet_id}/bundle.zip",
        "verify_url": f"/api/packets/{packet_id}/verify-offline",
        "markdown_summary": "\n".join(md_lines),
        "honest_disclosure": disclosure_text,
        "cannot_establish": [
            "A session packet proves which software checks ran in this session and that the archived file is tamper-evident — it never replaces independent wet-lab replication or regulatory audit.",
        ],
    }
    store.save_packet(packet)
    return packet


def _sanitize_svg_markup(raw: str) -> str:
    """Allow only clean <svg>...</svg> markup with no scripts, foreignObject, or inline event handlers."""
    txt = str(raw or "").strip()
    if "<svg" not in txt or "</svg>" not in txt:
        return ""
    if re.search(r"<script|<foreignObject|javascript:|on[a-z]+\s*=", txt, flags=re.IGNORECASE):
        return ""
    start = txt.find("<svg")
    end = txt.rfind("</svg>") + len("</svg>")
    return txt[start:end]


def _render_ic50_svg_archival(ic50_art: dict[str, Any]) -> str:
    pts = list(ic50_art.get("points") or [])
    curve = list(ic50_art.get("curve_points") or [])
    if not curve:
        return ""
    W, H = 400, 185
    pl, pr, pt, pb = 46, 18, 18, 32
    xs = [float(p.get("x", 0)) for p in curve + pts if float(p.get("x", 0)) > 0]
    if not xs:
        return ""
    log_min = math.log10(min(xs))
    log_max = math.log10(max(xs))
    span_x = max(1e-6, log_max - log_min)
    ys = [float(p.get("y", 0)) for p in curve + pts] + [0.0, 100.0]
    min_y, max_y = min(ys), max(ys)
    span_y = max(1e-6, max_y - min_y)

    def sx(v: float) -> float:
        return pl + ((math.log10(max(1e-9, v)) - log_min) / span_x) * (W - pl - pr)

    def sy(v: float) -> float:
        return H - pb - ((v - min_y) / span_y) * (H - pt - pb)

    poly = " ".join(f"{sx(float(p['x'])):.1f},{sy(float(p['y'])):.1f}" for p in curve if float(p.get("x", 0)) > 0)
    dots = "".join(
        f"<circle cx='{sx(float(p['x'])):.1f}' cy='{sy(float(p['y'])):.1f}' r='3.4' fill='#fbf7f0' stroke='#2b2622' stroke-width='1.8'/>"
        for p in pts
        if float(p.get("x", 0)) > 0
    )
    ic50_val = float(ic50_art.get("ic50_nm") or 0)
    ic_line = ""
    if ic50_val > 0:
        xic = sx(ic50_val)
        if pl <= xic <= W - pr:
            ic_line = (
                f"<line x1='{xic:.1f}' y1='{pt}' x2='{xic:.1f}' y2='{H - pb}' stroke='#9a4a22' stroke-width='1.5' stroke-dasharray='4 3'/>"
                f"<text x='{min(W - 96, xic + 5):.1f}' y='{pt + 11}' fill='#9a4a22' font-size='9.5' font-family='monospace' font-weight='700'>IC50 {ic50_val:.2f} nM</text>"
            )
    y50 = sy(50.0)
    return (
        f"<svg viewBox='0 0 {W} {H}' role='img' aria-label='Fitted 4-parameter Hill dose-response IC50 curve' "
        f"style='width:100%;max-width:400px;height:auto;display:block;border:1px solid #d8cfc0;border-radius:6px;background:#fbf7f0'>"
        f"<line x1='{pl}' y1='{H - pb}' x2='{W - pr}' y2='{H - pb}' stroke='#5a4b41' stroke-width='1'/>"
        f"<line x1='{pl}' y1='{pt}' x2='{pl}' y2='{H - pb}' stroke='#5a4b41' stroke-width='1'/>"
        f"<line x1='{pl}' y1='{y50:.1f}' x2='{W - pr}' y2='{y50:.1f}' stroke='#d8cfc0' stroke-width='1' stroke-dasharray='3 3'/>"
        f"{ic_line}"
        f"<polyline points='{poly}' fill='none' stroke='#2b2622' stroke-width='2.2'/>"
        f"{dots}"
        f"<text x='{pl - 6}' y='{sy(100) + 3:.1f}' text-anchor='end' fill='#5a4b41' font-size='9' font-family='monospace'>100%</text>"
        f"<text x='{pl - 6}' y='{y50 + 3:.1f}' text-anchor='end' fill='#5a4b41' font-size='9' font-family='monospace'>50%</text>"
        f"<text x='{pl - 6}' y='{sy(0) + 3:.1f}' text-anchor='end' fill='#5a4b41' font-size='9' font-family='monospace'>0%</text>"
        f"<text x='{W / 2:.1f}' y='{H - 7}' text-anchor='middle' fill='#5a4b41' font-size='9.5' font-family='monospace'>Dose (nM, log scale) - SciPy 4PL Fit</text>"
        f"</svg>"
    )


def _render_spr_bli_svg_archival(spr: dict[str, Any]) -> str:
    raw_t = list(spr.get("times_s") or [])
    raw_r = list(spr.get("responses_ru") or [])
    rmax = float(spr.get("rmax_ru") or 0.0)
    kon = float(spr.get("kon_M_s") or 0.0)
    koff = float(spr.get("koff_s") or 0.0)
    conc_nm = float(spr.get("analyte_conc_nm") or 25.0)
    t_dis = float(spr.get("dissociation_start_s") or (max(raw_t) * 0.5 if raw_t else 80.0))

    curve_t: list[float] = []
    curve_r: list[float] = []
    if rmax > 0 and kon > 0 and koff >= 0:
        t_max = max(raw_t) if raw_t else max(t_dis * 2.0, 160.0)
        t_min = min(raw_t) if raw_t else 0.0
        c_m = conc_nm * 1e-9
        kobs = kon * c_m + koff
        req = rmax * (kon * c_m) / max(kobs, 1e-12)
        r_at_dis = req * (1.0 - math.exp(-kobs * max(t_dis, 0.0)))
        for idx in range(48):
            ti = t_min + (t_max - t_min) * (idx / 47.0)
            if ti <= t_dis:
                ri = req * (1.0 - math.exp(-kobs * max(ti, 0.0)))
            else:
                ri = r_at_dis * math.exp(-koff * max(ti - t_dis, 0.0))
            curve_t.append(ti)
            curve_r.append(ri)
    elif len(raw_t) >= 2 and len(raw_t) == len(raw_r):
        curve_t = [float(x) for x in raw_t]
        curve_r = [float(y) for y in raw_r]
    else:
        return ""

    W, H = 400, 185
    pl, pr, pt, pb = 46, 18, 18, 32
    all_t = curve_t + [float(x) for x in raw_t]
    all_r = curve_r + [float(y) for y in raw_r] + [0.0]
    min_t, max_t = min(all_t), max(all_t)
    min_r, max_r = min(all_r), max(all_r)
    span_t = max(1e-6, max_t - min_t)
    span_r = max(1e-6, max_r - min_r)

    def sx(v: float) -> float:
        return pl + ((v - min_t) / span_t) * (W - pl - pr)

    def sy(v: float) -> float:
        return H - pb - ((v - min_r) / span_r) * (H - pt - pb)

    poly = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in zip(curve_t, curve_r))
    dots = ""
    if len(raw_t) == len(raw_r) and raw_t:
        dots = "".join(
            f"<circle cx='{sx(float(x)):.1f}' cy='{sy(float(y)):.1f}' r='3.0' fill='#fbf7f0' stroke='#2b2622' stroke-width='1.6'/>"
            for x, y in zip(raw_t, raw_r)
        )
    dis_line = ""
    if min_t <= t_dis <= max_t:
        xd = sx(t_dis)
        dis_line = (
            f"<line x1='{xd:.1f}' y1='{pt}' x2='{xd:.1f}' y2='{H - pb}' stroke='#9a4a22' stroke-width='1.4' stroke-dasharray='4 3'/>"
            f"<text x='{min(W - 92, xd + 4):.1f}' y='{pt + 11}' fill='#9a4a22' font-size='9' font-family='monospace'>Dissoc {t_dis:.0f}s</text>"
        )
    return (
        f"<svg viewBox='0 0 {W} {H}' role='img' aria-label='SPR/BLI binding kinetics sensorgram' "
        f"style='width:100%;max-width:400px;height:auto;display:block;border:1px solid #d8cfc0;border-radius:6px;background:#fbf7f0'>"
        f"<line x1='{pl}' y1='{H - pb}' x2='{W - pr}' y2='{H - pb}' stroke='#5a4b41' stroke-width='1'/>"
        f"<line x1='{pl}' y1='{pt}' x2='{pl}' y2='{H - pb}' stroke='#5a4b41' stroke-width='1'/>"
        f"{dis_line}"
        f"<polyline points='{poly}' fill='none' stroke='#2b2622' stroke-width='2.2'/>"
        f"{dots}"
        f"<text x='{pl - 6}' y='{sy(max_r) + 4:.1f}' text-anchor='end' fill='#5a4b41' font-size='9' font-family='monospace'>{max_r:.1f}</text>"
        f"<text x='{pl - 6}' y='{sy(min_r) + 3:.1f}' text-anchor='end' fill='#5a4b41' font-size='9' font-family='monospace'>{min_r:.1f}</text>"
        f"<text x='{W / 2:.1f}' y='{H - 7}' text-anchor='middle' fill='#5a4b41' font-size='9.5' font-family='monospace'>Time (s) vs Response (RU) - 1:1 Langmuir</text>"
        f"</svg>"
    )


def _render_mm_svg_archival(mm: dict[str, Any]) -> str:
    vmax = float(mm.get("vmax_um_s") or 0.0)
    km = float(mm.get("km_um") or 0.0)
    raw_s = [float(x) for x in (mm.get("substrate_um") or [])]
    raw_v = [float(y) for y in (mm.get("velocity_um_s") or [])]
    if vmax <= 0 or km <= 0:
        return ""

    max_s = max(raw_s) * 1.15 if raw_s else max(km * 5.0, 10.0)
    curve_s = [max_s * (i / 45.0) for i in range(46)]
    curve_v = [(vmax * si) / (km + si) for si in curve_s]

    W, H = 400, 185
    pl, pr, pt, pb = 46, 18, 18, 32
    max_v = max(curve_v + raw_v + [vmax]) * 1.08

    def sx(v: float) -> float:
        return pl + (v / max(max_s, 1e-6)) * (W - pl - pr)

    def sy(v: float) -> float:
        return H - pb - (v / max(max_v, 1e-6)) * (H - pt - pb)

    poly = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in zip(curve_s, curve_v))
    dots = ""
    if len(raw_s) == len(raw_v) and raw_s:
        dots = "".join(
            f"<circle cx='{sx(x):.1f}' cy='{sy(y):.1f}' r='3.2' fill='#fbf7f0' stroke='#2b2622' stroke-width='1.7'/>"
            for x, y in zip(raw_s, raw_v)
        )
    km_line = ""
    if 0 < km <= max_s:
        xkm = sx(km)
        km_line = (
            f"<line x1='{xkm:.1f}' y1='{pt}' x2='{xkm:.1f}' y2='{H - pb}' stroke='#9a4a22' stroke-width='1.4' stroke-dasharray='4 3'/>"
            f"<text x='{min(W - 86, xkm + 4):.1f}' y='{H - pb - 6}' fill='#9a4a22' font-size='9' font-family='monospace'>Km {km:.2f} uM</text>"
        )
    y_vmax = sy(vmax)
    return (
        f"<svg viewBox='0 0 {W} {H}' role='img' aria-label='Michaelis-Menten enzyme saturation curve' "
        f"style='width:100%;max-width:400px;height:auto;display:block;border:1px solid #d8cfc0;border-radius:6px;background:#fbf7f0'>"
        f"<line x1='{pl}' y1='{H - pb}' x2='{W - pr}' y2='{H - pb}' stroke='#5a4b41' stroke-width='1'/>"
        f"<line x1='{pl}' y1='{pt}' x2='{pl}' y2='{H - pb}' stroke='#5a4b41' stroke-width='1'/>"
        f"<line x1='{pl}' y1='{y_vmax:.1f}' x2='{W - pr}' y2='{y_vmax:.1f}' stroke='#d8cfc0' stroke-width='1' stroke-dasharray='3 3'/>"
        f"{km_line}"
        f"<polyline points='{poly}' fill='none' stroke='#2b2622' stroke-width='2.2'/>"
        f"{dots}"
        f"<text x='{pl - 6}' y='{y_vmax + 3:.1f}' text-anchor='end' fill='#5a4b41' font-size='9' font-family='monospace'>{vmax:.1f}</text>"
        f"<text x='{pl - 6}' y='{sy(0) + 3:.1f}' text-anchor='end' fill='#5a4b41' font-size='9' font-family='monospace'>0</text>"
        f"<text x='{W / 2:.1f}' y='{H - 7}' text-anchor='middle' fill='#5a4b41' font-size='9.5' font-family='monospace'>Substrate (uM) vs Velocity (uM/s)</text>"
        f"</svg>"
    )


def _render_conservation_svg_archival(cons: dict[str, Any]) -> str:
    raw_vals = list(cons.get("values") or cons.get("trajectory") or [])
    if len(raw_vals) >= 2:
        vals = [float(v) for v in raw_vals]
    elif cons.get("initial_value") is not None and cons.get("final_value") is not None:
        vals = [float(cons["initial_value"]), float(cons["final_value"])]
    else:
        return ""

    v0 = float(cons.get("initial_value") if cons.get("initial_value") is not None else vals[0])
    tol = float(cons.get("tolerance") or 0.01)
    band = max(abs(v0), 1e-12) * tol
    hi_band = v0 + band
    lo_band = v0 - band

    W, H = 400, 185
    pl, pr, pt, pb = 50, 18, 18, 32
    all_y = vals + [hi_band, lo_band, v0]
    min_y, max_y = min(all_y), max(all_y)
    pad = max(1e-6, (max_y - min_y) * 0.12)
    min_y -= pad
    max_y += pad
    span_y = max(1e-9, max_y - min_y)
    n = max(1, len(vals) - 1)

    def sx(idx: int) -> float:
        return pl + (idx / n) * (W - pl - pr)

    def sy(v: float) -> float:
        return H - pb - ((v - min_y) / span_y) * (H - pt - pb)

    poly = " ".join(f"{sx(i):.1f},{sy(v):.1f}" for i, v in enumerate(vals))
    dots = "".join(
        f"<circle cx='{sx(i):.1f}' cy='{sy(v):.1f}' r='3.0' fill='#fbf7f0' stroke='#2b2622' stroke-width='1.6'/>"
        for i, v in enumerate(vals)
    )
    qname = html.escape(str(cons.get("quantity_name") or "quantity"))
    return (
        f"<svg viewBox='0 0 {W} {H}' role='img' aria-label='Conservation trajectory for {qname}' "
        f"style='width:100%;max-width:400px;height:auto;display:block;border:1px solid #d8cfc0;border-radius:6px;background:#fbf7f0'>"
        f"<line x1='{pl}' y1='{H - pb}' x2='{W - pr}' y2='{H - pb}' stroke='#5a4b41' stroke-width='1'/>"
        f"<line x1='{pl}' y1='{pt}' x2='{pl}' y2='{H - pb}' stroke='#5a4b41' stroke-width='1'/>"
        f"<line x1='{pl}' y1='{sy(hi_band):.1f}' x2='{W - pr}' y2='{sy(hi_band):.1f}' stroke='#9a4a22' stroke-width='1.2' stroke-dasharray='4 3'/>"
        f"<line x1='{pl}' y1='{sy(lo_band):.1f}' x2='{W - pr}' y2='{sy(lo_band):.1f}' stroke='#9a4a22' stroke-width='1.2' stroke-dasharray='4 3'/>"
        f"<line x1='{pl}' y1='{sy(v0):.1f}' x2='{W - pr}' y2='{sy(v0):.1f}' stroke='#d8cfc0' stroke-width='1'/>"
        f"<polyline points='{poly}' fill='none' stroke='#2b2622' stroke-width='2.2'/>"
        f"{dots}"
        f"<text x='{pl - 6}' y='{sy(hi_band) + 3:.1f}' text-anchor='end' fill='#9a4a22' font-size='8.5' font-family='monospace'>+{tol*100:.1f}%</text>"
        f"<text x='{pl - 6}' y='{sy(lo_band) + 3:.1f}' text-anchor='end' fill='#9a4a22' font-size='8.5' font-family='monospace'>-{tol*100:.1f}%</text>"
        f"<text x='{W / 2:.1f}' y='{H - 7}' text-anchor='middle' fill='#5a4b41' font-size='9.5' font-family='monospace'>Trajectory Step - {qname}</text>"
        f"</svg>"
    )


def render_archival_report_html(packet: dict[str, Any]) -> str:
    """Render an R5-compliant, print-ready archival HTML report with zero green/blue/innerHTML/inline-on*."""
    esc = html.escape
    pid = str(packet.get("packet_id") or "")
    persona = str(packet.get("persona") or "scientist").replace("_", " ").replace("-", " ").title()
    reviewer = str(packet.get("reviewer_name") or "Workbench Practitioner")
    ws = str(packet.get("workspace") or "tenant-demo")
    sha = str(packet.get("packet_sha256") or "")
    generated_at = str(packet.get("generated_at_utc") or "")
    events = list(packet.get("events") or [])
    artifacts = dict(packet.get("artifacts") or {})

    mol = artifacts.get("molecule") if isinstance(artifacts.get("molecule"), dict) else None
    ic50 = artifacts.get("ic50") if isinstance(artifacts.get("ic50"), dict) else None
    spr = artifacts.get("spr_bli") if isinstance(artifacts.get("spr_bli"), dict) else None
    mm = artifacts.get("michaelis_menten") if isinstance(artifacts.get("michaelis_menten"), dict) else None
    cons = artifacts.get("conservation") if isinstance(artifacts.get("conservation"), dict) else None
    plate = artifacts.get("plate_qc") if isinstance(artifacts.get("plate_qc"), dict) else None
    precursor = artifacts.get("precursor") if isinstance(artifacts.get("precursor"), dict) else None
    formal = artifacts.get("formal") if isinstance(artifacts.get("formal"), dict) else None

    visual_cards: list[str] = []
    if precursor:
        p_allowed = bool(precursor.get("allowed"))
        p_label = "CLEARED (SYNTHETIC TEST LIST)" if p_allowed else "BLOCKED FAIL-CLOSED"
        visual_cards.append(
            "<div class='vcard'>"
            "<div class='kicker'>Chemical Precursor Screening</div>"
            f"<div class='vtitle'>{esc(p_label)} - {esc(str(precursor.get('decision') or ''))}</div>"
            f"<p class='mute'>{esc(str(precursor.get('plain_summary') or ''))}</p>"
            f"<p class='mono mute'>List: {esc(str(precursor.get('screening_list') or 'built-in synthetic precursor test list'))}</p>"
            "</div>"
        )
    if mol and mol.get("ok", True):
        mol_svg = _sanitize_svg_markup(str(mol.get("svg_markup") or ""))
        visual_cards.append(
            "<div class='vcard'>"
            "<div class='kicker'>Tested Molecule (RDKit 2D)</div>"
            f"<div class='vtitle'>{esc(str(mol.get('formula') or 'Molecule'))} - QED {esc(str(mol.get('qed_score') or '-'))}</div>"
            f"<p class='mute'>{esc(str(mol.get('plain_summary') or ''))}</p>"
            f"<div class='vsvg'>{mol_svg}</div>"
            "</div>"
        )
    if ic50 and ic50.get("ok", True):
        curve_svg = _render_ic50_svg_archival(ic50)
        visual_cards.append(
            "<div class='vcard'>"
            "<div class='kicker'>Dose-Response Curve (SciPy 4PL)</div>"
            f"<div class='vtitle'>IC50 {esc(str(ic50.get('ic50_nm') or '-'))} nM - R^2 {esc(str(ic50.get('r_squared') or '-'))}</div>"
            f"<p class='mute'>{esc(str(ic50.get('plain_summary') or ''))}</p>"
            f"<div class='vsvg'>{curve_svg}</div>"
            "</div>"
        )
    if spr and spr.get("ok", True):
        spr_svg = _render_spr_bli_svg_archival(spr)
        visual_cards.append(
            "<div class='vcard'>"
            "<div class='kicker'>SPR/BLI Binding Kinetics</div>"
            f"<div class='vtitle'>KD {esc(str(spr.get('kd_nm') or '-'))} nM - R^2 {esc(str(spr.get('r_squared') or '-'))}</div>"
            f"<p class='mute'>{esc(str(spr.get('plain_summary') or ''))}</p>"
            f"<div class='vsvg'>{spr_svg}</div>"
            "</div>"
        )
    if mm and mm.get("ok", True):
        mm_svg = _render_mm_svg_archival(mm)
        visual_cards.append(
            "<div class='vcard'>"
            "<div class='kicker'>Michaelis-Menten Enzyme Kinetics</div>"
            f"<div class='vtitle'>Vmax {esc(str(mm.get('vmax_um_s') or '-'))} uM/s - Km {esc(str(mm.get('km_um') or '-'))} uM</div>"
            f"<p class='mute'>{esc(str(mm.get('plain_summary') or ''))}</p>"
            f"<div class='vsvg'>{mm_svg}</div>"
            "</div>"
        )
    if cons and cons.get("ok", True):
        cons_svg = _render_conservation_svg_archival(cons)
        visual_cards.append(
            "<div class='vcard'>"
            "<div class='kicker'>ODE / DAE Conservation Check</div>"
            f"<div class='vtitle'>{esc(str(cons.get('quantity_name') or 'Quantity'))} - {esc(str(cons.get('verdict') or ''))}</div>"
            f"<p class='mute'>{esc(str(cons.get('plain_summary') or ''))}</p>"
            f"<div class='vsvg'>{cons_svg}</div>"
            "</div>"
        )
    if plate:
        visual_cards.append(
            "<div class='vcard'>"
            "<div class='kicker'>96-Well Plate Quality (Z'-Factor)</div>"
            f"<div class='vtitle'>Z' = {esc(str(plate.get('z_prime') or '-'))} - {esc(str(plate.get('qc_status') or 'QC'))}</div>"
            f"<p class='mute'>{esc(str(plate.get('plain_summary') or ''))}</p>"
            "</div>"
        )
    if formal:
        lean_status = "Live Lean 4 Kernel" if formal.get("lean4_executed") else "Exact Fraction Math (No Lean 4 Binary)"
        visual_cards.append(
            "<div class='vcard'>"
            "<div class='kicker'>Formal Contract Check</div>"
            f"<div class='vtitle'>{esc(lean_status)} - {'PASSED' if formal.get('passed') else 'BLOCKED'}</div>"
            f"<p class='mute'>{esc(str(formal.get('plain_summary') or ''))}</p>"
            "</div>"
        )

    visual_section = (
        f"<section aria-labelledby='sec-visuals'><h2 id='sec-visuals'>Scientific Figures &amp; Instrument Checks</h2><div class='vgrid'>{''.join(visual_cards)}</div></section>"
        if visual_cards
        else ""
    )

    blocked_n = sum(
        1
        for ev in events
        if ev.get("blocked") or str(ev.get("verdict", "")).upper() in {"BLOCKED", "HALT", "REJECTED", "TAMPER CAUGHT"}
    )
    passed_n = len(events) - blocked_n

    rows = "\n".join(
        f"<tr><td class='mono'>{esc(str(ev.get('verdict', 'DONE')))}</td>"
        f"<td><strong>{esc(str(ev.get('title', 'Check')))}</strong><br><span class='mute'>{esc(str(ev.get('detail', '')))}</span></td></tr>"
        for ev in events
    )
    if not rows:
        rows = "<tr><td class='mono'>INFO</td><td>Session recorded with no individual check events attached.</td></tr>"

    key_cfg = load_signing_key()
    active_key_id = str(packet.get("signing_key_id") or key_cfg.key_id)
    active_signing_mode = str(packet.get("signing_mode") or key_cfg.signing_mode)
    disclosure = str(
        packet.get("honest_disclosure")
        or key_cfg.honest_disclosure
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Session Proof Report - {esc(pid)}</title>
  <link rel="stylesheet" href="/ux-kit/tokens.css" />
  <link rel="stylesheet" href="/ux-kit/science-tokens.css" />
  <style>
    body{{margin:0;background:var(--bg,#f3ede2);color:var(--ink,#2b2622);font:400 15px/1.55 var(--font-sans);padding:24px 16px}}
    .sheet{{max-width:920px;margin:0 auto;background:var(--surface,#fbf7f0);border:1px solid var(--border,#d8cfc0);border-radius:10px;padding:28px 30px}}
    .top{{display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:16px;border-bottom:2px solid var(--ink,#2b2622);padding-bottom:14px;margin-bottom:18px}}
    h1{{margin:4px 0;font:600 28px/1.2 var(--font-serif);color:var(--ink,#2b2622)}}
    h2{{margin:22px 0 10px;font:600 19px/1.25 var(--font-serif);color:var(--ink,#2b2622)}}
    .kicker{{font:600 14px/1.3 var(--font-mono);letter-spacing:.05em;text-transform:uppercase;color:var(--accent,#9a4a22)}}
    .mono{{font-family:var(--font-mono);font-size:14px;overflow-wrap:anywhere;word-break:break-word}}
    .mute{{color:var(--ink-muted,#5a4b41);font-size:14px}}
    .strip{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin:0 0 18px}}
    .stat{{background:var(--bg,#f3ede2);border:1px solid var(--border,#d8cfc0);border-radius:8px;padding:10px 12px}}
    .stat b{{display:block;font:600 18px/1.2 var(--font-serif);margin-top:2px;color:var(--ink,#2b2622)}}
    .vgrid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr));gap:14px;margin-bottom:18px}}
    .vcard{{background:var(--bg,#f3ede2);border:1px solid var(--border,#d8cfc0);border-radius:8px;padding:14px 16px}}
    .vtitle{{font:600 16px/1.25 var(--font-serif);margin:4px 0;color:var(--ink,#2b2622)}}
    .vsvg svg{{max-width:100%;height:auto;border:1px solid var(--border,#d8cfc0);border-radius:6px;background:var(--surface,#fbf7f0)}}
    table{{width:100%;border-collapse:collapse;margin-top:10px}}
    th,td{{text-align:left;padding:10px 8px;border-bottom:1px solid var(--border,#d8cfc0);vertical-align:top;font-size:14px}}
    th{{font:600 14px var(--font-mono);text-transform:uppercase;color:var(--ink-muted,#5a4b41);border-bottom:1.5px solid var(--ink,#2b2622)}}
    .bound{{background:var(--surface-alt,#ece4d5);border-left:3px solid var(--accent,#9a4a22);padding:14px 18px;border-radius:6px;margin-top:22px}}
    @media print{{#print-report-btn,.skip-link{{display:none}}body{{background:#fbf7f0;padding:0}}.sheet{{border:0}}}}
  </style>
</head>
<body>
  <a class="skip-link" href="#main">Skip to main content</a>
  <article class="sheet">
    <header class="top">
      <div>
        <div class="kicker">Archival Session Proof Report (Tamper-Evident)</div>
        <h1>{esc(persona)} Session ({esc(pid)})</h1>
        <div class="mono mute">Reviewer: {esc(reviewer)} - Workspace: {esc(ws)} - Timestamp: {esc(generated_at)}</div>
        <div class="mono mute">Packet SHA-256: {esc(sha)}</div>
        <div class="mono mute">Signing Key: {esc(active_key_id)} ({esc(active_signing_mode)})</div>
      </div>
      <button type="button" class="sf-btn sf-btn--primary" id="print-report-btn">Print / Save PDF</button>
    </header>
    <main id="main">
      <div class="strip">
        <div class="stat"><span class="kicker">Checks Recorded</span><b>{len(events)}</b></div>
        <div class="stat"><span class="kicker">Passed / Completed</span><b>{passed_n}</b></div>
        <div class="stat"><span class="kicker">Stopped / Blocked</span><b>{blocked_n}</b></div>
        <div class="stat"><span class="kicker">Evidence Basis</span><b>Simulation</b></div>
      </div>
      {visual_section}
      <section aria-labelledby="sec-checks">
        <h2 id="sec-checks">Recorded Checks ({len(events)})</h2>
        <table><thead><tr><th>Verdict</th><th>Check &amp; Plain Summary</th></tr></thead><tbody>{rows}</tbody></table>
      </section>
      <aside class="bound" aria-label="Honest disclosure">
        <div class="kicker">Honest Disclosure - What This Report Proves &amp; Cannot Prove</div>
        <p style="margin:6px 0 0">{esc(disclosure)}</p>
      </aside>
    </main>
  </article>
  <script>
  (function () {{
    var btn = document.getElementById("print-report-btn");
    if (btn) {{
      btn.addEventListener("click", function () {{ window.print(); }});
    }}
  }})();
  </script>
</body>
</html>"""


def _build_base_rocrate_members(packet: dict[str, Any]) -> tuple[bytes, bytes]:
    pid = str(packet.get("packet_id") or "session")
    meta_bytes = json.dumps(
        {
            "@context": "https://w3id.org/ro/crate/1.1/context",
            "@graph": [
                {
                    "@id": "ro-crate-metadata.json",
                    "@type": "CreativeWork",
                    "conformsTo": {"@id": "https://w3id.org/ro/crate/1.1"},
                    "about": {"@id": "./"},
                },
                {
                    "@id": "./",
                    "@type": "Dataset",
                    "name": f"SDL-OS Custom Session {pid}",
                    "hasPart": [{"@id": "session_packet.json"}],
                },
            ],
        },
        indent=2,
        sort_keys=True,
    ).encode("utf-8")
    pkt_bytes = json.dumps(packet, indent=2, sort_keys=True).encode("utf-8")
    return meta_bytes, pkt_bytes


def build_rocrate_zip(packet: dict[str, Any]) -> bytes:
    """Build a deterministic, offline-verifiable RO-Crate .zip archive for a session packet."""
    key_cfg = load_signing_key()
    resolve_ai_for_sciences_root()
    base_zip: bytes | None = None
    try:
        from sdl_registry.session_packet_store_v94 import build_session_rocrate_zip

        base_zip = build_session_rocrate_zip(packet)
    except ImportError:
        base_zip = None

    if key_cfg.is_demo_key and base_zip is not None:
        return base_zip

    members: list[tuple[str, bytes]] = []
    if base_zip is not None:
        with zipfile.ZipFile(io.BytesIO(base_zip), "r") as zin:
            for info in zin.infolist():
                if info.is_dir() or info.filename == "sdl-ed25519-signature.json":
                    continue
                members.append((info.filename, zin.read(info.filename)))
    else:
        meta_bytes, pkt_bytes = _build_base_rocrate_members(packet)
        members = [
            ("ro-crate-metadata.json", meta_bytes),
            ("session_packet.json", pkt_bytes),
        ]

    file_hashes = {name: hashlib.sha256(data).hexdigest() for name, data in members}
    manifest_payload = {
        "schema_version": "sdl.rocrate_ed25519_manifest.v1",
        "packet_id": str(packet.get("packet_id") or "session"),
        "file_hashes": dict(sorted(file_hashes.items())),
    }
    sig_doc = sign_manifest_payload(manifest_payload, key_config=key_cfg)
    sig_bytes = json.dumps(sig_doc, indent=2, sort_keys=True).encode("utf-8")

    out_buf = io.BytesIO()
    with zipfile.ZipFile(out_buf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in members:
            zout.writestr(name, data)
        zout.writestr("sdl-ed25519-signature.json", sig_bytes)
    return out_buf.getvalue()


def _fallback_verify_rocrate_bytes(zip_bytes: bytes) -> dict[str, Any]:
    archive_sha256 = hashlib.sha256(zip_bytes).hexdigest()
    try:
        zf = zipfile.ZipFile(io.BytesIO(zip_bytes), "r")
    except zipfile.BadZipFile:
        return {
            "verified": False,
            "archive_sha256": archive_sha256,
            "mismatches": ["invalid_zip"],
            "error": "Archive is corrupted (not a valid ZIP file).",
        }
    try:
        with zf:
            names = zf.namelist()
            if "ro-crate-metadata.json" not in names:
                return {
                    "verified": False,
                    "signature_verified": False,
                    "archive_sha256": archive_sha256,
                    "mismatches": ["missing:ro-crate-metadata.json"],
                    "error": "Missing ro-crate-metadata.json manifest.",
                }
            computed: dict[str, dict[str, Any]] = {}
            for name in names:
                data = zf.read(name)
                computed[name] = {"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            sig_doc: dict[str, Any] | None = None
            if "sdl-ed25519-signature.json" in names:
                try:
                    sig_doc = json.loads(zf.read("sdl-ed25519-signature.json").decode("utf-8"))
                except Exception:
                    sig_doc = None
    except (zipfile.BadZipFile, zlib.error, OSError, ValueError) as exc:
        return {
            "verified": False,
            "signature_verified": False,
            "archive_sha256": archive_sha256,
            "mismatches": [f"zip_corrupted:{exc}"],
            "error": f"Archive is corrupted ({exc}).",
        }
    mismatches: list[str] = []
    if sig_doc and isinstance(sig_doc.get("file_hashes"), dict):
        for fname, expected_sha in sig_doc["file_hashes"].items():
            actual = computed.get(fname, {}).get("sha256")
            if actual != expected_sha:
                mismatches.append(f"{fname}: expected {expected_sha[:16]}..., got {str(actual)[:16]}...")
    verified = len(mismatches) == 0 and len(names) >= 2
    return {
        "verified": verified,
        "mode": "offline_local_verification",
        "archive_sha256": archive_sha256,
            "zip_bytes": len(zip_bytes),
            "file_count": len(names),
            "files": list(computed.values()),
            "key_id": sig_doc.get("key_id") if isinstance(sig_doc, dict) else None,
            "mismatches": mismatches,
            "plain_summary": (
                f"Offline check passed: all {len(names)} files match their recorded SHA-256 fingerprints."
                if verified
                else f"Offline check FAILED: {len(mismatches)} verification error(s)."
            ),
        }


def verify_rocrate_bytes_offline(zip_bytes: bytes) -> dict[str, Any]:
    """Verify RO-Crate .zip bytes strictly offline including Ed25519 signature checks when configured or present."""
    resolve_ai_for_sciences_root()
    try:
        from sdl_registry.offline_verifier_v92 import verify_rocrate_zip_offline

        with tempfile.TemporaryDirectory(prefix="sf_rocrate_verify_") as td:
            zpath = Path(td) / "session-rocrate.zip"
            zpath.write_bytes(zip_bytes)
            result = verify_rocrate_zip_offline(zpath)
    except ImportError:
        result = _fallback_verify_rocrate_bytes(zip_bytes)
    except (zipfile.BadZipFile, zlib.error, OSError, ValueError) as exc:
        return {
            "verified": False,
            "signature_verified": False,
            "mismatches": [f"zip_corrupted:{exc}"],
            "error": f"Archive is corrupted ({exc}).",
        }

    mismatches = list(result.get("mismatches") or [])
    key_cfg = load_signing_key()

    try:
        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
            names = zf.namelist()
            computed_hashes = {
                name: hashlib.sha256(zf.read(name)).hexdigest()
                for name in names
                if not name.endswith("/")
            }
            sig_doc: dict[str, Any] | None = None
            sig_parse_error: str | None = None
            if "sdl-ed25519-signature.json" in names:
                try:
                    sig_doc = json.loads(zf.read("sdl-ed25519-signature.json").decode("utf-8"))
                except Exception as exc:  # noqa: BLE001
                    sig_parse_error = str(exc)
    except (zipfile.BadZipFile, zlib.error, OSError, ValueError) as exc:
        mismatches.append(f"zip_corrupted:{exc}")
        result["mismatches"] = mismatches
        result["verified"] = False
        result["signature_verified"] = False
        result.setdefault("error", f"Archive is corrupted ({exc}).")
        return result

    if sig_parse_error is not None:
        mismatches.append(f"sdl-ed25519-signature.json: malformed JSON ({sig_parse_error})")
        result["verified"] = False
        result["signature_verified"] = False
    elif sig_doc is None:
        if not key_cfg.is_demo_key:
            mismatches.append(
                "sdl-ed25519-signature.json: missing Ed25519 signature required by SDL_SIGNING_KEY_PEM"
            )
            result["verified"] = False
            result["signature_verified"] = False
    else:
        has_ed25519 = bool(sig_doc.get("signature_b64")) or sig_doc.get("algorithm") == ALGORITHM_ID
        if has_ed25519 or not key_cfg.is_demo_key:
            expected_pub = None if key_cfg.is_demo_key else key_cfg.public_key_pem
            sig_check = verify_manifest_signature(sig_doc, public_key_pem=expected_pub)
            result["signature_verified"] = bool(sig_check.get("valid"))
            result["algorithm"] = sig_doc.get("algorithm")
            result["key_id"] = sig_doc.get("key_id")
            result["signing_mode"] = sig_doc.get("signing_mode") or (
                "configured_ed25519_pem" if has_ed25519 else "demo_key_fallback"
            )
            if not sig_check.get("valid"):
                mismatches.append(f"sdl-ed25519-signature.json: {sig_check.get('reason')}")
                result["verified"] = False
            else:
                payload_hashes = (sig_doc.get("payload") or {}).get("file_hashes")
                if isinstance(payload_hashes, dict):
                    for fname, expected_sha in payload_hashes.items():
                        actual_sha = computed_hashes.get(fname)
                        if actual_sha != expected_sha:
                            mismatches.append(
                                f"{fname}: expected {str(expected_sha)[:16]}..., got {str(actual_sha)[:16]}..."
                            )
                            result["verified"] = False
        else:
            result["signature_verified"] = True
            result["algorithm"] = sig_doc.get("algorithm") or "SHA-256-MANIFEST"
            result["signing_mode"] = sig_doc.get("signing_mode") or "demo_key_fallback"

    if mismatches:
        # Deduplicate while preserving order
        seen_m: set[str] = set()
        deduped: list[str] = []
        for m in mismatches:
            if m not in seen_m:
                seen_m.add(m)
                deduped.append(m)
        result["mismatches"] = deduped
        result["verified"] = False
        result["plain_summary"] = f"Offline check FAILED: {len(deduped)} verification error(s)."
    else:
        result["mismatches"] = []
    return result


def _flip_one_ascii_byte(raw: bytes) -> bytes:
    """Flip exactly one deterministic ASCII byte in `session_packet.json` while keeping UTF-8 & JSON valid."""
    marker = b'"packet_sha256": "'
    idx = raw.find(marker)
    if idx != -1:
        pos = idx + len(marker)
        if pos < len(raw):
            ch = raw[pos : pos + 1]
            rep = b"1" if ch == b"0" else b"0"
            return raw[:pos] + rep + raw[pos + 1 :]
    for i, b in enumerate(raw):
        if 97 <= b <= 122:
            rep_b = 98 if b == 97 else 97
            return raw[:i] + bytes([rep_b]) + raw[i + 1 :]
    raise ValueError("Unable to locate a deterministic ASCII byte to flip in session_packet.json")


def run_one_byte_tamper_check(packet: dict[str, Any]) -> dict[str, Any]:
    """Verify clean RO-Crate .zip passes, flip 1 ASCII byte in session_packet.json, and confirm detection."""
    clean_zip = build_rocrate_zip(packet)
    clean_check = verify_rocrate_bytes_offline(clean_zip)

    in_buf = io.BytesIO(clean_zip)
    out_buf = io.BytesIO()
    with zipfile.ZipFile(in_buf, "r") as zin, zipfile.ZipFile(out_buf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "session_packet.json":
                data = _flip_one_ascii_byte(data)
            zout.writestr(info.filename, data)

    tampered_zip = out_buf.getvalue()
    tampered_check = verify_rocrate_bytes_offline(tampered_zip)
    tamper_detected = bool(
        clean_check.get("verified") is True
        and tampered_check.get("verified") is False
        and len(tampered_check.get("mismatches") or []) >= 1
    )
    key_cfg = load_signing_key()
    evidence_label = (
        "Tamper-evident SHA-256 manifest verification (demo key sdl-demo-key-v94)"
        if key_cfg.is_demo_key
        else f"Tamper-evident Ed25519 + SHA-256 manifest verification (key {key_cfg.key_id})"
    )
    return {
        "clean_check": clean_check,
        "tampered_check": tampered_check,
        "tamper_detected": tamper_detected,
        "evidence_label": evidence_label,
    }
