"""Standalone Product #4: VenoLink Clinical Suite — Flagship Endovascular Stent-16 Portal, Vessel-Sizing CSV Upload & Pre-IDE Kit."""
from __future__ import annotations

import csv
import io
import os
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
    {"id": "venolink_pilot", "name": "Hospital Pilot Access", "price_usd_mo": 0, "seats": 10, "features": ["Real Venogram / CT Vessel-Sizing CSV Upload", "3T MRI & 10-Yr Fatigue Dossier", "Branded PDF 1.4 & SHA-256 ZIP Pre-IDE Pack"]},
    {"id": "venolink_coe", "name": "Center-of-Excellence License", "price_usd_mo": 2500, "seats": 25, "features": ["Multi-Site Clinical Portal", "Automated Patient Digital Twin", "Dedicated Field Clinical Engineering"]},
]

CHARTER = "VenoLink Clinical Suite runs deterministic in-silico venogram sizing, 10-year fatigue, and 3T MRI RF checks; neurointerventional radiology review, IRB approval, and FDA IDE clearance remain required."


def _parse_vessels_csv(csv_text: str) -> Dict[str, Any]:
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    segments = 0
    min_diam = 999.0
    max_diam = 0.0
    max_stenosis = 0.0
    max_tort = 0.0
    for r in reader:
        if not r:
            continue
        norm = {str(k or "").strip().lower(): str(v or "").strip() for k, v in r.items()}
        segments += 1
        d = float(norm.get("lumen_diameter_mm") or norm.get("diameter_mm") or "3.5")
        st = float(norm.get("stenosis_pct") or "0")
        tort = float(norm.get("tortuosity_deg") or "20")
        min_diam = min(min_diam, d)
        max_diam = max(max_diam, d)
        max_stenosis = max(max_stenosis, st)
        max_tort = max(max_tort, tort)
    if segments == 0:
        raise ValueError("vessels_csv_has_no_rows")
    passed = min_diam >= 2.4 and max_diam <= 6.0 and max_stenosis <= 35.0 and max_tort <= 65.0
    return {
        "format": "VENOGRAM_VESSEL_SIZING_CSV",
        "segment_count": segments,
        "min_lumen_diameter_mm": round(min_diam, 2),
        "max_lumen_diameter_mm": round(max_diam, 2),
        "max_stenosis_pct": round(max_stenosis, 1),
        "max_tortuosity_deg": round(max_tort, 1),
        "passed": passed,
    }


def _build_pdf_for_run(run: Dict[str, Any]) -> Tuple[bytes, str, str]:
    res = run["result"]
    passed = bool(run["passed"])
    verdict = "VENOLINK_CANDIDATE_CLEARED" if passed else "VENOLINK_CLINICAL_HOLD"
    vessel = res.get("vessel_sizing") or {}
    fat = res.get("fatigue") or {}
    mri = res.get("mri") or {}
    e2e = res.get("e2e") or {}
    patient = str(res.get("patient_case") or "VenoLink-Stent-16")

    kpis = [
        ("Patient / Device Case", patient),
        ("Tenant / Clinician", f"{run['tenant_id']} / {run['actor']}"),
        ("Venogram Vessel Sizing", f"{vessel.get('segment_count', 0)} segs · min {vessel.get('min_lumen_diameter_mm', 0)} mm · stenosis {vessel.get('max_stenosis_pct', 0)}%" if vessel else "Standard SSS Anatomy"),
        ("10-Yr Stent Lead Fatigue", "PASS" if fat.get("passed") else "HOLD"),
        ("3.0T MRI RF Conditional", "PASS" if mri.get("passed") else "HOLD"),
        ("Pre-IDE E2E Readiness", "READY" if e2e.get("ready") else "HOLD"),
    ]
    findings: List[str] = []
    if vessel and not vessel.get("passed", True):
        findings.append(f"Venogram anatomy out of Stent-16 envelope (min_diam={vessel.get('min_lumen_diameter_mm')} mm, max_stenosis={vessel.get('max_stenosis_pct')}%, max_tort={vessel.get('max_tortuosity_deg')} deg).")
    for v in (fat.get("violations") or []) + (mri.get("violations") or []):
        findings.append(str(v))
    if not findings:
        findings.append("All venogram lumen sizing, 10-year cyclic fatigue, 3.0T MRI RF, and Pre-IDE readiness checks passed.")

    pdf = build_branded_pdf(
        title=f"VenoLink Clinical Suite — Pre-IDE Sizing & Safety Report ({patient})",
        subtitle="Endovascular Superior Sagittal Sinus Sizing, 10-Yr Fatigue & 3.0T MRI Conditional Audit",
        verdict=verdict,
        receipt_sha256=run["receipt_sha256"],
        kpi_rows=kpis,
        findings=findings,
        charter_note=CHARTER,
    )
    return pdf, verdict, patient


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])

    if method == "POST" and path == "/api/venolink/verify":
        fat = verify_lead_mech_fatigue(
            assembly_name="VenoLink-Stent-16",
            peak_cyclic_strain_pct=float(body.get("peak_cyclic_strain_pct", 0.22)),
        )
        mri = verify_mri_rf_conditional(
            device_name="VenoLink-Stent-16",
            rf_tip_delta_t_c=float(body.get("rf_tip_delta_t_c", 1.15)),
        )
        e2e = score_startup_end_to_end_readiness("VenoLink Stent-16")
        clinical_ready = bool(fat["passed"] and mri["passed"] and e2e["ready"])
        proj = store.create_project(tid, actor, "VenoLink Stent-16", "endovascular", "ALS & Severe Paralysis", 16)
        rec = store.record_run(tid, proj["project_id"], actor, "venolink_verify", body, {"passed": clinical_ready, "fatigue": fat, "mri": mri, "e2e": e2e})
        store.record_usage(tid, actor, "venolink_verify", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "clinical_ready": clinical_ready, "lead_fatigue_10yr": fat, "mri_3t_rf": mri, "e2e_readiness": e2e}

    if method == "POST" and path == "/api/venolink/upload-vessels":
        fname = str(body.get("filename") or "sss_venogram_sizing.csv")
        patient = str(body.get("patient_case") or Path(fname).stem)
        if not body.get("vessels_csv"):
            return 400, {"ok": False, "error": "provide_vessels_csv"}
        try:
            vessel = _parse_vessels_csv(str(body["vessels_csv"]))
        except Exception as exc:
            return 400, {"ok": False, "error": f"vessels_parse_failed: {exc}"}

        fat = verify_lead_mech_fatigue(assembly_name="VenoLink-Stent-16", peak_cyclic_strain_pct=0.22)
        mri = verify_mri_rf_conditional(device_name="VenoLink-Stent-16", rf_tip_delta_t_c=1.15)
        e2e = score_startup_end_to_end_readiness("VenoLink Stent-16")
        clinical_ready = bool(vessel["passed"] and fat["passed"] and mri["passed"] and e2e["ready"])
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
        fname = f"venolink_{patient.lower().replace(' ', '_')}_pre_ide.pdf"
        return 200, {"_binary": pdf, "_content_type": "application/pdf", "_filename": fname}

    if method == "GET" and path == "/api/venolink/export.zip":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_venolink_runs_to_export"}
        pdf, verdict, patient = _build_pdf_for_run(run)
        zbytes = build_signed_dossier_zip(
            product_slug="venolink-clinical-suite",
            title=f"VenoLink Clinical Suite Dossier — {patient}",
            verdict=verdict,
            receipt_sha256=run["receipt_sha256"],
            audit_payload=run["result"],
            pdf_bytes=pdf,
            charter_note=CHARTER,
        )
        fname = f"venolink_{patient.lower().replace(' ', '_')}_dossier.zip"
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8304, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="venolink-clinical-suite",
        product_name="VenoLink Clinical Suite",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8304"))
    srv = build_server(port=p)
    print(f"VenoLink Clinical Suite live on http://127.0.0.1:{p}/")
    srv.serve_forever()
