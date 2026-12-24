"""Standalone Product #4: VenoLink Clinical Suite (prototype) - vein fit screen check for a planned stent, CSV upload, PDF and ZIP export."""
from __future__ import annotations

import csv
import io
import math
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_lead_fatigue_mech import verify_lead_mech_fatigue
from packages.bci_mri_rf_heating import verify_mri_rf_conditional
from packages.bci_storage import SQLiteProjectStore
from packages.bci_v33_170_milestone import score_startup_end_to_end_readiness
from products._report_export import build_branded_pdf, build_signed_dossier_zip
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "venolink_pilot", "name": "Hospital Pilot Access", "price_usd_mo": 0, "seats": 10, "features": ["Vein-measurement CSV screen check (prototype)", "Model-only wear check and a 3 tesla MRI heating number compared with a limit, not calculated (prototype)", "PDF report and ZIP pack with a SHA-256 fingerprint (prototype)", "Example price, not live"]},
    {"id": "venolink_coe", "name": "Center-of-Excellence License", "price_usd_mo": 2500, "seats": 25, "features": ["Several hospital sites (planned, not built yet)", "Patient-specific feature (planned, not defined yet)", "Engineering support (planned, not built yet)", "Example price, not live"]},
]

CHARTER = "Prototype. VenoLink Clinical Suite checks vein size and 10-year wire wear with simple computer models. It compares an MRI heating number with a limit; it does not calculate heating. Not FDA cleared or approved. Radiologist review, IRB approval and an FDA IDE are still required before any human use."


MAX_CSV_BYTES = 1_000_000
MAX_CSV_ROWS = 5_000
MAX_LABEL_LEN = 120


def _sanitize_label(val: Any, default: str) -> str:
    """Validate optional string label/filename and strip control characters."""
    if val is None:
        return default
    if not isinstance(val, str):
        raise ValueError("invalid_string_field")
    cleaned = re.sub(r"[\x00-\x1f\x7f]+", " ", val).strip()
    if len(cleaned) > MAX_LABEL_LEN:
        raise ValueError("label_too_long")
    return cleaned or default


def _safe_export_filename(patient: str, ext: str) -> str:
    """Generate a strict Content-Disposition-safe export filename (zero CRLF/quote/path injection)."""
    slug = re.sub(r"[^a-z0-9_-]+", "_", str(patient or "").lower()).strip("_")[:48] or "case"
    return f"venolink_{slug}_prototype_screen_check.{ext}"


def _parse_finite_float(val: Any, field: str, lo: float, hi: float, *, strict_lo: bool = False) -> float:
    """Parse a finite numeric value within [lo, hi] (or (lo, hi] if strict_lo). Rejects bool, None, NaN, Inf."""
    if isinstance(val, bool) or val is None or isinstance(val, (dict, list, tuple, set)):
        raise ValueError(f"invalid_{field}")
    try:
        num = float(val)
    except (ValueError, TypeError):
        raise ValueError(f"invalid_{field}") from None
    if not math.isfinite(num):
        raise ValueError(f"non_finite_{field}")
    if (strict_lo and num <= lo) or (not strict_lo and num < lo) or num > hi:
        raise ValueError(f"out_of_range_{field}")
    return num


def _parse_vessels_csv(csv_text: str) -> Dict[str, Any]:
    """Read the vein table. Blank, non-number, non-finite, or physically impossible cells are rejected."""
    if not isinstance(csv_text, str):
        raise ValueError("vessels_csv_must_be_string")
    if len(csv_text.encode("utf-8", errors="ignore")) > MAX_CSV_BYTES:
        raise ValueError("vessels_csv_too_large")
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    head = [str(h or "").strip().lower() for h in (reader.fieldnames or [])]
    diam_col = "lumen_diameter_mm" if "lumen_diameter_mm" in head else ("diameter_mm" if "diameter_mm" in head else "")
    for col, present in (("lumen_diameter_mm", bool(diam_col)), ("stenosis_pct", "stenosis_pct" in head), ("tortuosity_deg", "tortuosity_deg" in head)):
        if not present:
            raise ValueError(f"missing_column_{col}")
    segments = 0
    min_diam = float("inf")
    max_diam = float("-inf")
    max_stenosis = float("-inf")
    max_tort = float("-inf")
    bounds = {
        "lumen_diameter_mm": (0.0, 100.0, True),
        "stenosis_pct": (0.0, 100.0, False),
        "tortuosity_deg": (0.0, 180.0, False),
    }
    for line_no, r in enumerate(reader, start=2):
        if not r or not any(str(v or "").strip() for v in r.values()):
            continue
        if segments >= MAX_CSV_ROWS:
            raise ValueError("vessels_csv_too_many_rows")
        norm = {str(k or "").strip().lower(): str(v or "").strip() for k, v in r.items()}
        vals: Dict[str, float] = {}
        for col, key in ((diam_col, "lumen_diameter_mm"), ("stenosis_pct", "stenosis_pct"), ("tortuosity_deg", "tortuosity_deg")):
            raw = norm.get(col, "")
            if raw == "":
                raise ValueError(f"row_{line_no}_blank_{key}")
            try:
                num = float(raw)
            except ValueError:
                raise ValueError(f"row_{line_no}_not_a_number_{key}") from None
            if not math.isfinite(num):
                raise ValueError(f"row_{line_no}_not_a_number_{key}")
            lo, hi, strict_lo = bounds[key]
            if (strict_lo and num <= lo) or (not strict_lo and num < lo) or num > hi:
                raise ValueError(f"row_{line_no}_out_of_range_{key}")
            vals[key] = num
        segments += 1
        d, st, tort = vals["lumen_diameter_mm"], vals["stenosis_pct"], vals["tortuosity_deg"]
        min_diam = min(min_diam, d)
        max_diam = max(max_diam, d)
        max_stenosis = max(max_stenosis, st)
        max_tort = max(max_tort, tort)
    if segments == 0:
        raise ValueError("vessels_csv_has_no_rows")
    passed = bool(min_diam >= 2.4 and max_diam <= 6.0 and max_stenosis <= 35.0 and max_tort <= 65.0)
    return {
        "format": "VENOGRAM_VESSEL_SIZING_CSV",
        "segment_count": segments,
        "min_lumen_diameter_mm": round(min_diam, 2),
        "max_lumen_diameter_mm": round(max_diam, 2),
        "max_stenosis_pct": round(max_stenosis, 1),
        "max_tortuosity_deg": round(max_tort, 1),
        "passed": passed,
    }


def evaluate_venolink_models(peak_cyclic_strain_pct: Any = 0.22, rf_tip_delta_t_c: Any = 1.15) -> Dict[str, Any]:
    """Validate inputs fail-closed and run the 10-year fatigue and 3T MRI RF screen checks."""
    strain = _parse_finite_float(peak_cyclic_strain_pct, "peak_cyclic_strain_pct", 0.0, 100.0, strict_lo=True)
    delta_t = _parse_finite_float(rf_tip_delta_t_c, "rf_tip_delta_t_c", 0.0, 100.0, strict_lo=False)
    fat = _plain_fatigue(verify_lead_mech_fatigue(assembly_name="VenoLink-Stent-16", peak_cyclic_strain_pct=strain))
    mri = _plain_mri(verify_mri_rf_conditional(device_name="VenoLink-Stent-16", rf_tip_delta_t_c=delta_t))
    e2e = _placeholder_e2e("VenoLink Stent-16")
    clinical_ready = bool(fat["passed"] and mri["passed"])
    return {
        "clinical_ready": clinical_ready,
        "fatigue": fat,
        "mri": mri,
        "e2e": e2e,
        "peak_cyclic_strain_pct": strain,
        "rf_tip_delta_t_c": delta_t,
    }


PLACEHOLDER_NOTE = "Study planning checklist placeholder. Planned but not built yet. These values are fixed, not assessed, and nothing in this result depends on them."


def _placeholder_e2e(startup_name: str) -> Dict[str, Any]:
    """The shared readiness list returns fixed values. Keep the keys but mark everything as not assessed."""
    raw = score_startup_end_to_end_readiness(startup_name)
    out = dict(raw)
    out.update({
        "readiness_score_0_100": None,
        "gates_passed": 0,
        "ready": False,
        "verdict": "PLACEHOLDER_NOT_ASSESSED",
        "gates": {k: None for k in (raw.get("gates") or {})},
        "placeholder": True,
        "note": PLACEHOLDER_NOTE,
    })
    out.pop("readiness_sha256", None)
    return out


def _plain_mri(mri: Dict[str, Any]) -> Dict[str, Any]:
    """The model is a screen check only, so it must not carry a formal MRI labelling status."""
    out = dict(mri)
    lab = dict(out.get("mri_labeling") or {})
    if "status" in lab:
        lab["status"] = "No MRI labelling. Model screen only, not tested."
    out["mri_labeling"] = lab
    out["verdict"] = "MODEL_SCREEN_WITHIN_LIMIT" if out.get("passed") else "MODEL_SCREEN_HOLD"
    return out


def _plain_fatigue(fat: Dict[str, Any]) -> Dict[str, Any]:
    """The wear model is a screen check only, so its verdict must not read like a 10-year pass."""
    out = dict(fat)
    out["verdict"] = "MODEL_SCREEN_WITHIN_LIMIT" if out.get("passed") else "MODEL_SCREEN_HOLD"
    return out


def _num_in(text: str) -> str:
    m = re.search(r"\(([0-9.]+)", text)
    if not m:
        return ""
    try:
        return f"{float(m.group(1)):g}"
    except ValueError:
        return ""


def _plain_finding(v: Any) -> str:
    """Turn a model code such as FATIGUE_SF_LOW into one plain sentence."""
    text = str(v)
    code = text.split(":", 1)[0].strip().upper()
    n = _num_in(text)
    if code == "FATIGUE_SF_LOW":
        return f"The wires may wear out before 10 years: safety margin {n} times, needs 2 or more."
    if code == "ASTM_F2182_RF_HEATING_FAIL":
        return f"The tip heating number given is above the limit: {n} C, limit 2.0 C. This is a comparison, not a heating calculation."
    return "One built-in model check is outside its limit. See the raw results in the ZIP pack."


def _build_pdf_for_run(run: Dict[str, Any]) -> Tuple[bytes, str, str]:
    res = run["result"]
    passed = bool(run["passed"])
    vessel = res.get("vessel_sizing") or {}
    if vessel:
        verdict = "Fits the planned stent limits (computer check only)" if passed else "Hold: does not fit the planned stent limits"
    else:
        verdict = "Models within limits (no vein data)" if passed else "Hold: a model check is outside its limit"
    fat = res.get("fatigue") or {}
    mri = res.get("mri") or {}
    case_label = str(res.get("patient_case") or "Model-only run")

    kpis = [
        ("Case label", case_label),
        ("Account", "Demo session (no account)" if str(run['actor']).startswith("demo@") else f"{run['actor']}"),
        ("Vein size and shape (from your table)", (f"{vessel.get('segment_count', 0)} segments, narrowest {vessel.get('min_lumen_diameter_mm', 0)} mm, {vessel.get('max_stenosis_pct', 0):g}% narrowed") if vessel else "No vein data in this run"),
        ("Vein check result", ("Within limits" if vessel.get("passed") else "Hold") if vessel else "Not run"),
        ("10-year wire wear (model only)", "Within limit" if fat.get("passed") else "Hold"),
        ("3 tesla MRI heating (number compared with the limit, not calculated)", "Within limit" if mri.get("passed") else "Hold"),
        ("Study planning checklist", "Not built yet. Nothing here uses it."),
    ]
    findings: List[str] = []
    if not vessel:
        findings.append("This run used the wear and heating checks only. It has no vein measurements.")
    elif not vessel.get("passed", True):
        findings.append(f"Hold: the vein is outside the planned stent limits. Narrowest {vessel.get('min_lumen_diameter_mm')} mm (needs 2.4 or more), widest {vessel.get('max_lumen_diameter_mm')} mm (limit 6.0), most narrowing {vessel.get('max_stenosis_pct')}% (limit 35), sharpest bend {vessel.get('max_tortuosity_deg')} degrees (limit 65).")
    for v in (fat.get("violations") or []) + (mri.get("violations") or []):
        findings.append(_plain_finding(v))
    if passed and vessel:
        findings.append("Fits the planned stent limits (computer check only). These are computer-only checks, not measured on any device or patient.")
    findings.append("Next step: a specialist radiologist must confirm the measurements on the real scan." if vessel else "Next step: real bench tests would be needed. Run a vein check to add vein data.")

    pdf = build_branded_pdf(
        title="VenoLink screen check - Prototype, not for patient care",
        subtitle="Computer check of vein size and 10-year wire wear, plus a 3 tesla MRI heating number compared with a limit. Not a diagnosis.",
        verdict=verdict,
        receipt_sha256=run["receipt_sha256"],
        kpi_rows=kpis,
        findings=findings,
        charter_note=CHARTER,
    )
    return pdf, verdict, case_label


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])

    if method == "POST" and not isinstance(body, dict):
        return 400, {"ok": False, "error": "invalid_json_object"}

    if method == "POST" and path == "/api/venolink/verify":
        try:
            ev = evaluate_venolink_models(
                peak_cyclic_strain_pct=body.get("peak_cyclic_strain_pct", 0.22),
                rf_tip_delta_t_c=body.get("rf_tip_delta_t_c", 1.15),
            )
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}
        fat, mri, e2e = ev["fatigue"], ev["mri"], ev["e2e"]
        clinical_ready = ev["clinical_ready"]
        proj = store.create_project(tid, actor, "VenoLink Stent-16", "endovascular", "ALS & Severe Paralysis", 16)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "venolink_verify",
            {"peak_cyclic_strain_pct": ev["peak_cyclic_strain_pct"], "rf_tip_delta_t_c": ev["rf_tip_delta_t_c"]},
            {"passed": clinical_ready, "fatigue": fat, "mri": mri, "e2e": e2e},
        )
        store.record_usage(tid, actor, "venolink_verify", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "clinical_ready": clinical_ready, "lead_fatigue_10yr": fat, "mri_3t_rf": mri, "e2e_readiness": e2e}

    if method == "POST" and path == "/api/venolink/upload-vessels":
        try:
            fname = _sanitize_label(body.get("filename"), "sss_venogram_sizing.csv")
            patient = _sanitize_label(body.get("patient_case"), Path(fname).stem or "case")
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}
        raw_csv = body.get("vessels_csv")
        if not isinstance(raw_csv, str) or not raw_csv.strip():
            return 400, {"ok": False, "error": "provide_vessels_csv"}
        try:
            vessel = _parse_vessels_csv(raw_csv)
        except ValueError as exc:
            return 400, {"ok": False, "error": f"vessels_parse_failed: {exc}"}

        ev = evaluate_venolink_models(peak_cyclic_strain_pct=0.22, rf_tip_delta_t_c=1.15)
        fat, mri, e2e = ev["fatigue"], ev["mri"], ev["e2e"]
        clinical_ready = bool(vessel["passed"] and fat["passed"] and mri["passed"])
        proj = store.create_project(tid, actor, patient, "endovascular-upload", "Uploaded Venogram Sizing", 16)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "venolink_vessel_upload",
            {"filename": fname, "segments": vessel["segment_count"]},
            {"passed": clinical_ready, "patient_case": patient, "vessel_sizing": vessel, "fatigue": fat, "mri": mri, "e2e": e2e},
        )
        store.record_usage(tid, actor, "venolink_upload", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "clinical_ready": clinical_ready,
            "vessel_sizing": vessel,
            "lead_fatigue_10yr": fat,
            "mri_3t_rf": mri,
            "e2e_readiness": e2e,
        }

    if method == "GET" and path == "/api/venolink/export.pdf":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_venolink_runs_to_export"}
        pdf, _verdict, patient = _build_pdf_for_run(run)
        fname = _safe_export_filename(patient, "pdf")
        return 200, {"_binary": pdf, "_content_type": "application/pdf", "_filename": fname}

    if method == "GET" and path == "/api/venolink/export.zip":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_venolink_runs_to_export"}
        pdf, verdict, patient = _build_pdf_for_run(run)
        zbytes = build_signed_dossier_zip(
            product_slug="venolink-clinical-suite",
            title=f"VenoLink prototype screen check (not signed, fingerprint only) - {patient}",
            verdict=verdict,
            receipt_sha256=run["receipt_sha256"],
            audit_payload=run["result"],
            pdf_bytes=pdf,
            charter_note=CHARTER,
        )
        fname = _safe_export_filename(patient, "zip")
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8304, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="venolink-clinical-suite",
        product_name="VenoLink Clinical Suite",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    srv.socket.listen(128)
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8304"))
    srv = build_server(port=p)
    print(f"VenoLink Clinical Suite live on http://127.0.0.1:{p}/")
    srv.serve_forever()
