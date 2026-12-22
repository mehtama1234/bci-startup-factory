"""Standalone Product #6: NeuroSafety Bench (prototype). Screening sums for MRI wire tip warming, wire wear and wireless charger heat."""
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
        "name": "Pro (example price, not live)",
        "price_usd_mo": 699,
        "seats": 8,
        "features": [
            "Bench log upload (CSV) and typed peak values",
            "Four screening checks: MRI wire tip warming, charger skin heat, coil warming, wire wear",
            "PDF screening summary and data bundle (ZIP) downloads",
        ],
    },
    {
        "id": "safety_enterprise",
        "name": "Enterprise (example price, not live)",
        "price_usd_mo": 2499,
        "seats": 40,
        "features": [
            "Everything in Pro, for up to 40 people",
            "Separate database per customer (not built yet)",
            "Build-system hooks to run checks automatically (not built yet)",
        ],
    },
]

CHARTER = (
    "Prototype screening estimates only, no lab work. Not cleared or approved by the FDA or anyone else. "
    "Testing at a lab accredited to test medical devices (ISO/IEC 17025) is still needed."
)

# Plain sentences for each over-limit code, matching the web page.
PLAIN = {
    "ASTM_F2182_RF_HEATING_FAIL": "The wire tip warmed more than 2.0 C in the MRI test. Scanner radio waves could heat tissue near the tip.",
    "IEC60601_SKIN_BURN_RISK": "The charger got hotter than 41 C where it touches skin. That can burn skin during long contact.",
    "ISO14708_COIL_HEATING": "The implanted coil warmed more than 2.0 C while charging. That may harm nearby tissue.",
    "FATIGUE_SF_LOW": "The wire flexes too much to be sure it will last the planned life. It may crack over time.",
}


def _plain(v: Any) -> str:
    text = str(v)
    code = text.split(":")[0].strip()
    if code in PLAIN:
        return PLAIN[code]
    return text.split(":", 1)[1].strip() if ":" in text and code.isupper() else text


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
    verdict = "Within this prototype's screening limits (not a safety pass)" if passed else "Not passed: at least one check is over its limit"
    bench = res.get("bench_telemetry") or {}
    mri = res.get("mri_rf") or {}
    fatigue = res.get("lead_fatigue") or {}
    wireless = res.get("wireless_charging") or {}
    device = str(mri.get("device_name") or "Implant hardware")
    lab = mri.get("mri_labeling") or {}
    mech = fatigue.get("mechanics") or {}
    link = wireless.get("thermal_link") or {}
    wv = [str(v) for v in (wireless.get("violations") or [])]
    skin_bad = any(v.startswith("IEC60601_SKIN") for v in wv)
    coil_bad = any(v.startswith("ISO14708_COIL") for v in wv)

    def res_txt(bad: bool) -> str:
        return "Over the limit" if bad else "Within limit"

    kpis = [
        ("Device", device),
        ("Readings", f"{bench.get('sample_count', 0)} rows from a bench log (highest used)" if bench else "Typed peak values"),
        ("Wire tip warming in MRI (limit 2.0 C)", f"{lab.get('rf_tip_delta_t_c', '?')} C: {res_txt(not mri.get('passed', True))}"),
        ("Charger skin temperature (limit 41.0 C)", f"{link.get('skin_surface_temp_c', '?')} C: {res_txt(skin_bad)}"),
        ("Implant coil warming (limit 2.0 C)", f"{link.get('implant_coil_delta_t_c', '?')} C: {res_txt(coil_bad)}"),
        (
            f"Wire wear, {mech.get('target_service_years', 10)} years ("
            + ("flex 0.35 %, margin 2x" if bench else "margin 2x") + ")",
            f"margin {mech.get('fatigue_safety_factor', '?')}x: "
            + res_txt(not fatigue.get("passed", True) or (bool(bench) and float(bench.get("peak_cyclic_strain_pct") or 0) > 0.35)),
        ),
    ]
    findings: List[str] = []
    for v in (mri.get("violations") or []) + (fatigue.get("violations") or []) + (wireless.get("violations") or []):
        findings.append(_plain(v))
    if bench and not bench.get("passed", True) and not findings:
        findings.append(
            f"A bench log reading went over its limit (wire tip +{bench.get('peak_rf_tip_delta_t_c')} C, "
            f"skin {bench.get('peak_skin_surface_temp_c')} C, wire flex {bench.get('peak_cyclic_strain_pct')} %; flex limit 0.35 %)."
        )
    if not findings:
        findings.append("No reading went over the screening limits picked for this prototype (source not checked here).")
        if bench:
            findings.append("A column missing or blank in a bench log counts as zero (or 37 C for skin), so its row was not really checked. Make sure all four columns were in the log.")
    findings.append("Magnet pull, seal leaks, bend radius and charger speed were not checked. The tool used made-up passing values for these, so this report tells you nothing about them.")
    findings.append("Not cleared or approved by the FDA or anyone else. This is not a lab test.")

    pdf = build_branded_pdf(
        title="NeuroSafety Bench: Screening summary (prototype, not a lab test)",
        subtitle="Quick estimates for MRI wire tip warming, wire wear and wireless charger heat",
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
        fname = f"neurosafety_{device.lower().replace(' ', '_')}_screening_summary.pdf"
        return 200, {"_binary": pdf, "_content_type": "application/pdf", "_filename": fname}

    if method == "GET" and path == "/api/safety/export.zip":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_safety_runs_to_export"}
        pdf, verdict, device = _build_pdf_for_run(run)
        zbytes = build_signed_dossier_zip(
            product_slug="neurosafety-bench",
            title=f"NeuroSafety Bench data bundle (prototype) - {device}",
            verdict=verdict,
            receipt_sha256=run["receipt_sha256"],
            audit_payload=run["result"],
            pdf_bytes=pdf,
            charter_note=CHARTER,
        )
        fname = f"neurosafety_{device.lower().replace(' ', '_')}_data_bundle.zip"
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
