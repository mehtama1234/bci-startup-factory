"""Standalone Product #6: NeuroSafety Bench — MRI RF Heating, 10-Yr Lead Fatigue, Bench Telemetry CSV Upload & Wireless Thermal SaaS."""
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
from packages.bci_wireless_charging_thermal import verify_wireless_charging_thermal
from products._report_export import build_branded_pdf, build_signed_dossier_zip
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "safety_pro",
        "name": "Hardware Verification Pro",
        "price_usd_mo": 699,
        "seats": 8,
        "features": [
            "Real MRI RF / Thermal / Fatigue Bench CSV Upload",
            "ISO/TS 10974 1.5T/3.0T & 10-Year Lead Fatigue",
            "Branded PDF 1.4 & SHA-256 Signed DHF ZIP Exports",
        ],
    },
    {
        "id": "safety_enterprise",
        "name": "Foundry Enterprise",
        "price_usd_mo": 2499,
        "seats": 40,
        "features": [
            "Unlimited Hardware Revisions & DHF Sign-Offs",
            "Dedicated PostgreSQL RLS & CI Gate Webhooks",
            "21 CFR Part 11 SHA-256 Verification Receipts",
        ],
    },
]

CHARTER = "NeuroSafety Bench runs deterministic in-silico MRI RF heating, cyclic lead fatigue, and IEC 60601-1 wireless thermal verification; accredited ISO/IEC 17025 lab testing remains required."


def _parse_benchlog_csv(csv_text: str) -> Dict[str, Any]:
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    samples = 0
    max_rf_dt = 0.0
    max_skin_c = 37.0
    max_coil_dt = 0.0
    max_strain_pct = 0.0
    for r in reader:
        if not r:
            continue
        norm = {str(k or "").strip().lower(): str(v or "").strip() for k, v in r.items()}
        samples += 1
        max_rf_dt = max(max_rf_dt, float(norm.get("rf_tip_delta_t_c") or norm.get("rf_dt_c") or "0"))
        max_skin_c = max(max_skin_c, float(norm.get("skin_temp_c") or norm.get("skin_surface_temp_c") or "37.0"))
        max_coil_dt = max(max_coil_dt, float(norm.get("coil_delta_t_c") or norm.get("implant_coil_delta_t_c") or "0"))
        max_strain_pct = max(max_strain_pct, float(norm.get("strain_pct") or norm.get("peak_cyclic_strain_pct") or "0"))
    if samples == 0:
        raise ValueError("benchlog_csv_has_no_rows")
    passed = max_rf_dt <= 2.0 and max_skin_c <= 41.0 and max_coil_dt <= 2.0 and max_strain_pct <= 0.35
    return {
        "format": "HARDWARE_BENCH_CSV",
        "sample_count": samples,
        "peak_rf_tip_delta_t_c": round(max_rf_dt, 3),
        "peak_skin_surface_temp_c": round(max_skin_c, 3),
        "peak_implant_coil_delta_t_c": round(max_coil_dt, 3),
        "peak_cyclic_strain_pct": round(max_strain_pct, 3),
        "passed": passed,
    }


def _build_pdf_for_run(run: Dict[str, Any]) -> Tuple[bytes, str, str]:
    res = run["result"]
    passed = bool(run["passed"])
    verdict = "HARDWARE_DHF_SAFE" if passed else "HARDWARE_SAFETY_HOLD"
    bench = res.get("bench_telemetry") or {}
    mri = res.get("mri_rf") or {}
    fatigue = res.get("lead_fatigue") or {}
    wireless = res.get("wireless_charging") or {}
    device = str(mri.get("device_name") or "Implant Hardware")

    kpis = [
        ("Implant Assembly", device),
        ("Tenant / Verification Eng", f"{run['tenant_id']} / {run['actor']}"),
        ("Bench Telemetry Upload", f"{bench.get('sample_count', 0)} pts · RF +{bench.get('peak_rf_tip_delta_t_c', 0)} C · Skin {bench.get('peak_skin_surface_temp_c', 37)} C" if bench else "Standard Parametric Bench"),
        ("ISO/TS 10974 MRI RF", "PASS" if mri.get("passed") else "HOLD"),
        ("10-Yr Lead Fatigue", "PASS" if fatigue.get("passed") else "HOLD"),
        ("IEC 60601-1 Wireless Thermal", "PASS" if wireless.get("passed") else "HOLD"),
    ]
    findings: List[str] = []
    if bench and not bench.get("passed", True):
        findings.append(f"Uploaded bench telemetry exceeded ceiling (RF +{bench.get('peak_rf_tip_delta_t_c')} C, Skin {bench.get('peak_skin_surface_temp_c')} C, Strain {bench.get('peak_cyclic_strain_pct')}%).")
    for v in (mri.get("violations") or []) + (fatigue.get("violations") or []) + (wireless.get("violations") or []):
        findings.append(str(v))
    if not findings:
        findings.append("All ISO/TS 10974 MRI RF heating, 10-year lead fatigue, and IEC 60601-1 wireless thermal checks passed.")

    pdf = build_branded_pdf(
        title=f"NeuroSafety Bench — Hardware Verification & DHF Report ({device})",
        subtitle="ISO/TS 10974 MRI RF Heating, Cyclic Lead Fatigue & IEC 60601-1 Wireless Thermal Audit",
        verdict=verdict,
        receipt_sha256=run["receipt_sha256"],
        kpi_rows=kpis,
        findings=findings,
        charter_note=CHARTER,
    )
    return pdf, verdict, device


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])

    if method == "POST" and path == "/api/safety/verify":
        device = str(body.get("device_name", "SpikeLink-1024"))
        field_t = float(body.get("field_strength_tesla", 3.0))
        material = str(body.get("conductor_material", "MP35N_COIL"))

        mri = verify_mri_rf_conditional(
            device_name=device,
            field_strength_tesla=field_t,
            rf_tip_delta_t_c=float(body.get("rf_tip_delta_t_c", 1.15)),
        )
        fatigue = verify_lead_mech_fatigue(
            assembly_name=f"{device}-Lead",
            conductor_material=material,
            peak_cyclic_strain_pct=float(body.get("peak_cyclic_strain_pct", 0.22)),
            target_service_years=int(body.get("target_service_years", 10)),
        )
        wireless = verify_wireless_charging_thermal(
            charger_name=f"{device}-Charger",
            skin_surface_temp_c=float(body.get("skin_surface_temp_c", 38.6)),
            implant_coil_delta_t_c=float(body.get("implant_coil_delta_t_c", 1.25)),
        )
        hardware_safe = bool(mri["passed"] and fatigue["passed"] and wireless["passed"])
        proj = store.create_project(tid, actor, device, "implant-hw", "ISO 10974 / 14708-3", 16)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurosafety_bench_suite",
            body,
            {"passed": hardware_safe, "hardware_safe": hardware_safe, "mri_rf": mri, "lead_fatigue": fatigue, "wireless_charging": wireless},
        )
        store.record_usage(tid, actor, "hardware_safety_bench", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "hardware_safe": hardware_safe,
            "mri_rf": mri,
            "lead_fatigue": fatigue,
            "wireless_charging": wireless,
        }

    if method == "POST" and path == "/api/safety/upload-benchlog":
        fname = str(body.get("filename") or "bench_thermal_log.csv")
        device = str(body.get("device_name") or Path(fname).stem)
        if not body.get("bench_csv"):
            return 400, {"ok": False, "error": "provide_bench_csv"}
        try:
            bench = _parse_benchlog_csv(str(body["bench_csv"]))
        except Exception as exc:
            return 400, {"ok": False, "error": f"benchlog_parse_failed: {exc}"}

        mri = verify_mri_rf_conditional(device_name=device, field_strength_tesla=3.0, rf_tip_delta_t_c=bench["peak_rf_tip_delta_t_c"])
        fatigue = verify_lead_mech_fatigue(assembly_name=f"{device}-Lead", conductor_material="MP35N_COIL", peak_cyclic_strain_pct=bench["peak_cyclic_strain_pct"], target_service_years=10)
        wireless = verify_wireless_charging_thermal(charger_name=f"{device}-Charger", skin_surface_temp_c=bench["peak_skin_surface_temp_c"], implant_coil_delta_t_c=bench["peak_implant_coil_delta_t_c"])
        hardware_safe = bool(bench["passed"] and mri["passed"] and fatigue["passed"] and wireless["passed"])
        proj = store.create_project(tid, actor, device, "implant-hw-upload", "Uploaded Bench Telemetry", 16)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurosafety_bench_upload",
            {"filename": fname, "samples": bench["sample_count"]},
            {"passed": hardware_safe, "hardware_safe": hardware_safe, "bench_telemetry": bench, "mri_rf": mri, "lead_fatigue": fatigue, "wireless_charging": wireless},
        )
        store.record_usage(tid, actor, "hardware_safety_upload", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "hardware_safe": hardware_safe,
            "bench_telemetry": bench,
            "mri_rf": mri,
            "lead_fatigue": fatigue,
            "wireless_charging": wireless,
        }

    if method == "GET" and path == "/api/safety/export.pdf":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_safety_runs_to_export"}
        pdf, _verdict, device = _build_pdf_for_run(run)
        fname = f"neurosafety_{device.lower().replace(' ', '_')}_dhf_report.pdf"
        return 200, {"_binary": pdf, "_content_type": "application/pdf", "_filename": fname}

    if method == "GET" and path == "/api/safety/export.zip":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_safety_runs_to_export"}
        pdf, verdict, device = _build_pdf_for_run(run)
        zbytes = build_signed_dossier_zip(
            product_slug="neurosafety-bench",
            title=f"NeuroSafety Bench DHF Dossier — {device}",
            verdict=verdict,
            receipt_sha256=run["receipt_sha256"],
            audit_payload=run["result"],
            pdf_bytes=pdf,
            charter_note=CHARTER,
        )
        fname = f"neurosafety_{device.lower().replace(' ', '_')}_dossier.zip"
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8306, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurosafety-bench",
        product_name="NeuroSafety Bench",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8306"))
    srv = build_server(port=p)
    print(f"NeuroSafety Bench live on http://127.0.0.1:{p}/")
    srv.serve_forever()
