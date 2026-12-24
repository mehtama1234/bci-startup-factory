"""Standalone Product #6: NeuroSafety Bench (prototype). Screening sums for MRI wire tip warming, wire wear and wireless charger heat."""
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
from packages.bci_wireless_charging_thermal import verify_wireless_charging_thermal
from products._report_export import build_branded_pdf, build_signed_dossier_zip
from products._shared_saas import build_standalone_product_server

ALLOWED_CONDUCTOR_MATERIALS = {
    "MP35N_COIL",
    "PT_IR_WIRE",
    "POLYIMIDE_THIN_FILM",
    "LCP_FLEX",
}
MAX_BENCH_CSV_BYTES = 2_000_000
MAX_BENCH_CSV_ROWS = 50_000
MAX_DEVICE_NAME_LEN = 120
RF_TIP_LIMIT_C = 2.0
SKIN_TEMP_LIMIT_C = 41.0
COIL_DELTA_T_LIMIT_C = 2.0
BENCH_STRAIN_LIMIT_PCT = 0.35
KNOWN_BENCH_COLUMNS = {
    "rf_tip_delta_t_c",
    "rf_dt_c",
    "skin_temp_c",
    "skin_surface_temp_c",
    "coil_delta_t_c",
    "implant_coil_delta_t_c",
    "strain_pct",
    "peak_cyclic_strain_pct",
}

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


def _safe_filename_slug(name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9_-]+", "_", str(name or "").lower()).strip("_")
    return cleaned[:48] or "implant"


def _validate_text(val: Any, field: str, *, max_len: int = MAX_DEVICE_NAME_LEN) -> str:
    if not isinstance(val, str):
        raise ValueError(f"invalid_{field}_type")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in val):
        raise ValueError(f"invalid_{field}_control_chars")
    cleaned = val.strip()
    if not cleaned:
        raise ValueError(f"empty_{field}")
    if len(cleaned) > max_len:
        raise ValueError(f"{field}_too_long")
    return cleaned


def _validate_finite_float(
    val: Any,
    field: str,
    *,
    min_val: float,
    max_val: float,
    min_exclusive: bool = False,
) -> float:
    if isinstance(val, bool) or val is None or isinstance(val, (list, dict)):
        raise ValueError(f"invalid_{field}_type")
    try:
        num = float(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid_{field}_number") from exc
    if not math.isfinite(num):
        raise ValueError(f"non_finite_{field}")
    if (min_exclusive and num <= min_val) or (not min_exclusive and num < min_val) or num > max_val:
        raise ValueError(f"out_of_range_{field}")
    return num


def _validate_strict_int(val: Any, field: str, *, min_val: int, max_val: int) -> int:
    if isinstance(val, bool) or val is None or isinstance(val, (list, dict)):
        raise ValueError(f"invalid_{field}_type")
    if isinstance(val, int):
        num = val
    elif isinstance(val, float):
        if not math.isfinite(val) or not val.is_integer():
            raise ValueError(f"invalid_{field}_int")
        num = int(val)
    elif isinstance(val, str):
        s = val.strip()
        if not re.fullmatch(r"[+-]?\d+", s):
            raise ValueError(f"invalid_{field}_int")
        num = int(s)
    else:
        raise ValueError(f"invalid_{field}_type")
    if num < min_val or num > max_val:
        raise ValueError(f"out_of_range_{field}")
    return num


def _parse_csv_float(raw: str, col: str, *, default: float, min_val: float, max_val: float) -> float:
    if raw == "":
        return default
    try:
        num = float(raw)
    except ValueError as exc:
        raise ValueError(f"could not convert {col}: {raw!r}") from exc
    if not math.isfinite(num):
        raise ValueError(f"non_finite_{col}")
    if num < min_val or num > max_val:
        raise ValueError(f"out_of_range_{col}")
    return num


def _parse_benchlog_csv(csv_text: Any) -> Dict[str, Any]:
    if not isinstance(csv_text, str):
        raise ValueError("bench_csv_must_be_string")
    if len(csv_text.encode("utf-8")) > MAX_BENCH_CSV_BYTES:
        raise ValueError("bench_csv_too_large")
    stripped = csv_text.strip()
    if not stripped:
        raise ValueError("benchlog_csv_has_no_rows")
    reader = csv.DictReader(io.StringIO(stripped))
    fieldnames = [str(f or "").strip().lower() for f in (reader.fieldnames or [])]
    if not any(f in KNOWN_BENCH_COLUMNS for f in fieldnames):
        raise ValueError("benchlog_missing_known_columns")
    samples = 0
    max_rf_dt = 0.0
    max_skin_c = 37.0
    max_coil_dt = 0.0
    max_strain_pct = 0.0
    for r in reader:
        if not r:
            continue
        norm: Dict[str, str] = {}
        for k, v in r.items():
            if k is None:
                continue
            key = str(k).strip().lower()
            val = "" if v is None else (str(v[0]).strip() if isinstance(v, list) else str(v).strip())
            norm[key] = val
        if not any(norm.values()):
            continue
        samples += 1
        if samples > MAX_BENCH_CSV_ROWS:
            raise ValueError("benchlog_too_many_rows")
        rf_raw = norm.get("rf_tip_delta_t_c") or norm.get("rf_dt_c") or ""
        skin_raw = norm.get("skin_temp_c") or norm.get("skin_surface_temp_c") or ""
        coil_raw = norm.get("coil_delta_t_c") or norm.get("implant_coil_delta_t_c") or ""
        strain_raw = norm.get("strain_pct") or norm.get("peak_cyclic_strain_pct") or ""

        rf_val = _parse_csv_float(rf_raw, "rf_tip_delta_t_c", default=0.0, min_val=0.0, max_val=200.0)
        skin_val = _parse_csv_float(skin_raw, "skin_temp_c", default=37.0, min_val=0.0, max_val=200.0)
        coil_val = _parse_csv_float(coil_raw, "coil_delta_t_c", default=0.0, min_val=0.0, max_val=200.0)
        strain_val = _parse_csv_float(strain_raw, "strain_pct", default=0.0, min_val=0.0, max_val=100.0)

        max_rf_dt = max(max_rf_dt, rf_val)
        max_skin_c = max(max_skin_c, skin_val)
        max_coil_dt = max(max_coil_dt, coil_val)
        max_strain_pct = max(max_strain_pct, strain_val)
    if samples == 0:
        raise ValueError("benchlog_csv_has_no_rows")
    passed = (
        max_rf_dt <= RF_TIP_LIMIT_C
        and max_skin_c <= SKIN_TEMP_LIMIT_C
        and max_coil_dt <= COIL_DELTA_T_LIMIT_C
        and max_strain_pct <= BENCH_STRAIN_LIMIT_PCT
    )
    return {
        "format": "HARDWARE_BENCH_CSV",
        "sample_count": samples,
        "peak_rf_tip_delta_t_c": round(max_rf_dt, 3),
        "peak_skin_surface_temp_c": round(max_skin_c, 3),
        "peak_implant_coil_delta_t_c": round(max_coil_dt, 3),
        "peak_cyclic_strain_pct": round(max_strain_pct, 3),
        "passed": passed,
    }


def evaluate_safety_suite(
    *,
    device_name: str,
    field_strength_tesla: float,
    conductor_material: str,
    rf_tip_delta_t_c: float,
    skin_surface_temp_c: float,
    implant_coil_delta_t_c: float,
    peak_cyclic_strain_pct: float,
    target_service_years: int,
    allow_zero_strain: bool = False,
) -> Dict[str, Any]:
    """Validate inputs fail-closed and run all three hardware safety checks."""
    dev = _validate_text(device_name, "device_name")
    field_t = _validate_finite_float(field_strength_tesla, "field_strength_tesla", min_val=0.0, max_val=14.0, min_exclusive=True)
    mat_raw = _validate_text(conductor_material, "conductor_material", max_len=64).upper()
    if mat_raw not in ALLOWED_CONDUCTOR_MATERIALS:
        raise ValueError("unsupported_conductor_material")
    rf_dt = _validate_finite_float(rf_tip_delta_t_c, "rf_tip_delta_t_c", min_val=0.0, max_val=200.0)
    skin_c = _validate_finite_float(skin_surface_temp_c, "skin_surface_temp_c", min_val=0.0, max_val=200.0)
    coil_dt = _validate_finite_float(implant_coil_delta_t_c, "implant_coil_delta_t_c", min_val=0.0, max_val=200.0)
    strain = _validate_finite_float(
        peak_cyclic_strain_pct,
        "peak_cyclic_strain_pct",
        min_val=0.0,
        max_val=100.0,
        min_exclusive=not allow_zero_strain,
    )
    years = _validate_strict_int(target_service_years, "target_service_years", min_val=1, max_val=100)

    mri = verify_mri_rf_conditional(
        device_name=dev,
        field_strength_tesla=field_t,
        rf_tip_delta_t_c=rf_dt,
    )
    fatigue = verify_lead_mech_fatigue(
        assembly_name=f"{dev}-Lead",
        conductor_material=mat_raw,
        peak_cyclic_strain_pct=strain,
        target_service_years=years,
    )
    wireless = verify_wireless_charging_thermal(
        charger_name=f"{dev}-Charger",
        skin_surface_temp_c=skin_c,
        implant_coil_delta_t_c=coil_dt,
    )
    hardware_safe = bool(mri["passed"] and fatigue["passed"] and wireless["passed"])
    return {
        "device_name": dev,
        "hardware_safe": hardware_safe,
        "mri_rf": mri,
        "lead_fatigue": fatigue,
        "wireless_charging": wireless,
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

    if method == "POST" and not isinstance(body, dict):
        return 400, {"ok": False, "error": "invalid_json_object"}

    if method == "POST" and path == "/api/safety/verify":
        try:
            suite = evaluate_safety_suite(
                device_name=body.get("device_name", "SpikeLink-1024"),
                field_strength_tesla=body.get("field_strength_tesla", 3.0),
                conductor_material=body.get("conductor_material", "MP35N_COIL"),
                rf_tip_delta_t_c=body.get("rf_tip_delta_t_c", 1.15),
                skin_surface_temp_c=body.get("skin_surface_temp_c", 38.6),
                implant_coil_delta_t_c=body.get("implant_coil_delta_t_c", 1.25),
                peak_cyclic_strain_pct=body.get("peak_cyclic_strain_pct", 0.22),
                target_service_years=body.get("target_service_years", 10),
                allow_zero_strain=False,
            )
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}

        device = suite["device_name"]
        mri = suite["mri_rf"]
        fatigue = suite["lead_fatigue"]
        wireless = suite["wireless_charging"]
        hardware_safe = suite["hardware_safe"]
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
        raw_fname = body.get("filename")
        if raw_fname is None or raw_fname == "":
            fname = "bench_thermal_log.csv"
        else:
            try:
                fname = _validate_text(raw_fname, "filename", max_len=160)
            except ValueError as exc:
                return 400, {"ok": False, "error": str(exc)}

        raw_dev = body.get("device_name")
        if raw_dev is None or raw_dev == "":
            device = Path(fname).stem or "Implant"
            device = device[:MAX_DEVICE_NAME_LEN]
        else:
            try:
                device = _validate_text(raw_dev, "device_name")
            except ValueError as exc:
                return 400, {"ok": False, "error": str(exc)}

        raw_csv = body.get("bench_csv")
        if raw_csv is None or raw_csv == "":
            return 400, {"ok": False, "error": "provide_bench_csv"}
        try:
            bench = _parse_benchlog_csv(raw_csv)
        except Exception as exc:
            return 400, {"ok": False, "error": f"benchlog_parse_failed: {exc}"}

        try:
            suite = evaluate_safety_suite(
                device_name=device,
                field_strength_tesla=3.0,
                conductor_material="MP35N_COIL",
                rf_tip_delta_t_c=bench["peak_rf_tip_delta_t_c"],
                skin_surface_temp_c=bench["peak_skin_surface_temp_c"],
                implant_coil_delta_t_c=bench["peak_implant_coil_delta_t_c"],
                peak_cyclic_strain_pct=bench["peak_cyclic_strain_pct"],
                target_service_years=10,
                allow_zero_strain=True,
            )
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}

        mri = suite["mri_rf"]
        fatigue = suite["lead_fatigue"]
        wireless = suite["wireless_charging"]
        hardware_safe = bool(bench["passed"] and suite["hardware_safe"])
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
        fname = f"neurosafety_{_safe_filename_slug(device)}_screening_summary.pdf"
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
        fname = f"neurosafety_{_safe_filename_slug(device)}_data_bundle.zip"
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8306, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurosafety-bench",
        product_name="NeuroSafety Bench",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    try:
        srv.socket.listen(128)
    except OSError:
        pass
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8306"))
    srv = build_server(port=p)
    print(f"NeuroSafety Bench live on http://127.0.0.1:{p}/")
    srv.serve_forever()
