"""Standalone Product #8: NeuroFab Yield & Supply Ops — Cleanroom Wafer Yield, Wafermap CSV Upload, Neuromorphic ASIC & BOM Resilience SaaS."""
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

from packages.bci_cleanroom_microfab_yield import verify_cleanroom_wafer_yield
from packages.bci_neuromorphic_spike_asic import verify_neuromorphic_spike_asic
from packages.bci_storage import SQLiteProjectStore
from packages.bci_supply_resilience import audit_supply_chain_resilience
from products._report_export import build_branded_pdf, build_signed_dossier_zip
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "fabops_pro",
        "name": "Fab Ops Pro",
        "price_usd_mo": 999,
        "seats": 10,
        "features": [
            "Real Wafer Die & Electrode Impedance CSV Upload",
            "Cleanroom yield & chip power estimates (example values)",
            "PDF summary & ZIP pack with SHA-256 fingerprints (prototype, not a signed record)",
        ],
    },
    {
        "id": "fabops_enterprise",
        "name": "Foundry Enterprise",
        "price_usd_mo": 3499,
        "seats": 50,
        "features": [
            "Batch history audits (planned)",
            "Dedicated database & factory-system (MES) link (not built yet)",
            "SHA-256 batch fingerprint receipts (prototype, not a release record)",
        ],
    },
]

CHARTER = "Prototype computer estimate only. It does not inspect real wafers and cannot release a batch. Real cleanroom measurements and QA sign-off are still needed. Not FDA cleared or approved."

REQUIRED_COLUMNS = ("impedance_kohm", "leakage_na", "pass_fail")
MAX_CSV_BYTES = 2 * 1024 * 1024


def _safe_filename_slug(raw: str, fallback: str = "wafer_lot") -> str:
    slug = re.sub(r"[^a-z0-9_-]+", "_", str(raw or "").lower()).strip("_")
    return slug[:64] if slug else fallback


def _require_str(body: Dict[str, Any], key: str, default: str, *, max_len: int = 120) -> str:
    if key not in body or body[key] is None:
        return default
    raw = body[key]
    if not isinstance(raw, str):
        raise ValueError(f"invalid_{key}_must_be_string")
    val = raw.strip()
    if not val:
        return default
    if len(val) > max_len:
        raise ValueError(f"invalid_{key}_too_long")
    return val


def _require_float(
    body: Dict[str, Any],
    key: str,
    default: float,
    *,
    min_val: float | None = None,
    max_val: float | None = None,
    gt_val: float | None = None,
) -> float:
    if key not in body:
        return default
    raw = body[key]
    if raw is None or isinstance(raw, (bool, list, dict)):
        raise ValueError(f"invalid_{key}_must_be_number")
    try:
        val = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid_{key}_not_a_number") from exc
    if not math.isfinite(val):
        raise ValueError(f"invalid_{key}_must_be_finite")
    if min_val is not None and val < min_val:
        raise ValueError(f"invalid_{key}_below_min_{min_val}")
    if gt_val is not None and val <= gt_val:
        raise ValueError(f"invalid_{key}_must_exceed_{gt_val}")
    if max_val is not None and val > max_val:
        raise ValueError(f"invalid_{key}_above_max_{max_val}")
    return val


def _require_int(
    body: Dict[str, Any],
    key: str,
    default: int,
    *,
    min_val: int | None = None,
    max_val: int | None = None,
) -> int:
    if key not in body:
        return default
    raw = body[key]
    if raw is None or isinstance(raw, (bool, list, dict)):
        raise ValueError(f"invalid_{key}_must_be_integer")
    if isinstance(raw, int):
        val = raw
    elif isinstance(raw, float):
        if not math.isfinite(raw) or not raw.is_integer():
            raise ValueError(f"invalid_{key}_must_be_integer")
        val = int(raw)
    elif isinstance(raw, str):
        s = raw.strip()
        if not re.fullmatch(r"[+-]?\d+", s):
            raise ValueError(f"invalid_{key}_must_be_integer")
        val = int(s)
    else:
        raise ValueError(f"invalid_{key}_must_be_integer")
    if min_val is not None and val < min_val:
        raise ValueError(f"invalid_{key}_below_min_{min_val}")
    if max_val is not None and val > max_val:
        raise ValueError(f"invalid_{key}_above_max_{max_val}")
    return val


def _parse_wafermap_csv(csv_text: str) -> Dict[str, Any]:
    cleaned = csv_text.lstrip("\ufeff").strip()
    if not cleaned:
        raise ValueError("wafermap_csv_has_no_rows")
    if len(cleaned.encode("utf-8")) > MAX_CSV_BYTES:
        raise ValueError("wafermap_csv_too_large")
    reader = csv.DictReader(io.StringIO(cleaned))
    headers = [str(h or "").strip() for h in (reader.fieldnames or [])]
    lowered = {h.lower() for h in headers}
    missing = [c for c in REQUIRED_COLUMNS if c not in lowered and not (c == "pass_fail" and "status" in lowered)]
    if missing:
        # Fail closed: never fill a whole missing column with "good" values.
        raise ValueError("missing_columns:" + "|".join(missing) + ";found:" + "|".join(headers)[:300])
    total_dies = 0
    passed_dies = 0
    impedances: List[float] = []
    leakages: List[float] = []
    for r in reader:
        if not r or not any(str(v or "").strip() for v in r.values()):
            continue
        norm = {str(k or "").strip().lower(): str(v or "").strip() for k, v in r.items()}
        total_dies += 1
        imp = float(norm.get("impedance_kohm") or "45.0")
        leak = float(norm.get("leakage_na") or "0.8")
        if not math.isfinite(imp) or imp < 0.0:
            raise ValueError("invalid_impedance_kohm_must_be_finite_non_negative")
        if not math.isfinite(leak) or leak < 0.0:
            raise ValueError("invalid_leakage_na_must_be_finite_non_negative")
        pf = (norm.get("pass_fail") or norm.get("status") or "pass").lower()
        impedances.append(imp)
        leakages.append(leak)
        if pf in {"pass", "ok", "1", "true", "good"} and imp <= 150.0 and leak <= 5.0:
            passed_dies += 1
    if total_dies == 0:
        raise ValueError("wafermap_csv_has_no_rows")
    die_yield_pct = round(100.0 * passed_dies / total_dies, 2)
    mean_imp = round(sum(impedances) / len(impedances), 2)
    max_leak = round(max(leakages), 3)
    return {
        "format": "WAFERMAP_DIE_CSV",
        "total_dies": total_dies,
        "passed_dies": passed_dies,
        "wafer_die_yield_pct": die_yield_pct,
        "mean_impedance_kohm": mean_imp,
        "max_leakage_na": max_leak,
        "passed": die_yield_pct >= 70.0,
    }


def _build_pdf_for_run(run: Dict[str, Any]) -> Tuple[bytes, str, str]:
    res = run["result"]
    passed = bool(run["passed"])
    wmap = res.get("wafermap_qc") or {}
    if wmap:
        # Only the good-die check uses the user's file; the other checks are example values.
        passed = bool(wmap.get("passed"))
    verdict = "Passes the example good-die limit: send to QA for review (prototype estimate, not a release)" if passed else "HOLD (prototype estimate)"
    wafer = res.get("wafer_yield") or {}
    asic = res.get("neuromorphic_asic") or {}
    supply = res.get("supply_resilience") or {}
    lot_id = str(wafer.get("lot_id") or "WAFER-LOT")

    kpis = [
        ("Wafer Lot / Device", lot_id),
        ("Good dies (from your file)", f"{wmap.get('passed_dies', 0)}/{wmap.get('total_dies', 0)} dies ({wmap.get('wafer_die_yield_pct', 0)}% yield)" if wmap else "Example yield model (no file)"),
        # These checks do not use the user's file, so the PDF says "Example only", as the page does.
        ("Cleanroom air (not from your file)", "Example only"),
        ("Chip power (not from your file)", "Example only"),
        ("Parts supply (not from your file)", "Example only"),
    ]
    findings: List[str] = []
    if wmap and not wmap.get("passed", True):
        findings.append(f"Good-die rate ({wmap.get('wafer_die_yield_pct')}%) is below the 70% limit. Keep this wafer labelled HOLD and tell your QA lead.")
    for v in (wafer.get("violations") or []) + (asic.get("violations") or []) + (supply.get("violations") or []):
        v = str(v)
        if wmap and v.startswith("WAFER_YIELD_LOW"):
            continue  # already reported above from the user's file
        findings.append(("Example check, not from your file: " + v) if wmap else v)
    if not findings:
        findings.append("Computer estimates are within limits. Your QA team must still review and sign off. This is not a release record.")

    pdf = build_branded_pdf(
        title=f"NeuroFab Yield (prototype) - wafer check summary ({lot_id})",
        subtitle="Prototype, computer estimate, not a release record. Not FDA cleared or approved.",
        verdict=verdict,
        receipt_sha256=run["receipt_sha256"],
        kpi_rows=kpis,
        findings=findings,
        charter_note=CHARTER,
    )
    return pdf, verdict, lot_id


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])

    if method == "POST" and path in ("/api/fab/release", "/api/fab/upload-wafermap") and not isinstance(body, dict):
        return 400, {"ok": False, "error": "json_body_must_be_object"}

    if method == "POST" and path == "/api/fab/release":
        try:
            lot_id = _require_str(body, "lot_id", "WAFER-PI-2026-042")
            device = _require_str(body, "device_name", "SpikeLink-2048")
            modality = _require_str(body, "modality", "intracortical")
            channels = _require_int(body, "channel_count", 2048, min_val=1, max_val=1_000_000)
            site_yield = _require_float(body, "site_impedance_yield_pct", 97.6, min_val=0.0, max_val=100.0)
            die_yield = _require_float(body, "wafer_die_yield_pct", 78.5, min_val=0.0, max_val=100.0)
            particles = _require_int(body, "iso5_particles_per_m3", 1280, min_val=0, max_val=100_000_000)
            compression = _require_float(body, "compression_ratio", 240.0, gt_val=0.0, max_val=100_000.0)
            power_uw = _require_float(body, "power_uw_per_channel", 8.5, min_val=0.0, max_val=100_000.0)
            battery_months = _require_float(body, "implant_battery_buffer_months", 9.0, min_val=0.0, max_val=600.0)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}

        wafer = verify_cleanroom_wafer_yield(
            lot_id=lot_id,
            site_impedance_yield_pct=site_yield,
            wafer_die_yield_pct=die_yield,
            iso5_particles_per_m3=particles,
        )
        asic = verify_neuromorphic_spike_asic(
            asic_name=f"{device}-ASIC",
            channel_count=channels,
            compression_ratio=compression,
            power_uw_per_channel=power_uw,
        )
        supply = audit_supply_chain_resilience(
            device_name=device,
            modality=modality,
            implant_battery_buffer_months=battery_months,
        )
        lot_release_ready = bool(wafer["passed"] and asic["passed"] and supply["passed"])
        proj = store.create_project(tid, actor, f"{device} ({lot_id})", "microfab-asic", "Wafer check (prototype estimate)", channels)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurofab_lot_release",
            body,
            {"passed": lot_release_ready, "lot_release_ready": lot_release_ready, "wafer_yield": wafer, "neuromorphic_asic": asic, "supply_resilience": supply},
        )
        store.record_usage(tid, actor, "fab_lot_release", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "lot_release_ready": lot_release_ready,
            "wafer_yield": wafer,
            "neuromorphic_asic": asic,
            "supply_resilience": supply,
        }

    if method == "POST" and path == "/api/fab/upload-wafermap":
        try:
            fname = _require_str(body, "filename", "wafer_lot_042.csv")
            lot_id = _require_str(body, "lot_id", Path(fname).stem.upper() or "WAFER-LOT")
            device = _require_str(body, "device_name", "SpikeLink-2048")
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}
        raw_csv = body.get("wafermap_csv")
        if not isinstance(raw_csv, str) or not raw_csv.strip():
            return 400, {"ok": False, "error": "provide_wafermap_csv"}
        try:
            wmap = _parse_wafermap_csv(raw_csv)
        except Exception as exc:
            return 400, {"ok": False, "error": f"wafermap_parse_failed: {exc}"}

        wafer = verify_cleanroom_wafer_yield(lot_id=lot_id, site_impedance_yield_pct=97.6, wafer_die_yield_pct=wmap["wafer_die_yield_pct"], iso5_particles_per_m3=1280)
        asic = verify_neuromorphic_spike_asic(asic_name=f"{device}-ASIC", channel_count=2048, compression_ratio=240.0, power_uw_per_channel=8.5)
        supply = audit_supply_chain_resilience(device_name=device, modality="intracortical", implant_battery_buffer_months=9.0)
        lot_release_ready = bool(wmap["passed"] and wafer["passed"] and asic["passed"] and supply["passed"])
        proj = store.create_project(tid, actor, f"{device} ({lot_id})", "microfab-upload", "Uploaded wafer check (prototype estimate)", 2048)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurofab_wafermap_upload",
            {"filename": fname, "dies": wmap["total_dies"]},
            {"passed": lot_release_ready, "lot_release_ready": lot_release_ready, "wafermap_qc": wmap, "wafer_yield": wafer, "neuromorphic_asic": asic, "supply_resilience": supply},
        )
        store.record_usage(tid, actor, "fab_wafermap_upload", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "lot_release_ready": lot_release_ready,
            "wafermap_qc": wmap,
            "wafer_yield": wafer,
            "neuromorphic_asic": asic,
            "supply_resilience": supply,
        }

    if method == "GET" and path == "/api/fab/export.pdf":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_fab_runs_to_export"}
        pdf, _verdict, lot_id = _build_pdf_for_run(run)
        fname = f"neurofab_{_safe_filename_slug(lot_id)}_summary.pdf"
        return 200, {"_binary": pdf, "_content_type": "application/pdf", "_filename": fname}

    if method == "GET" and path == "/api/fab/export.zip":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_fab_runs_to_export"}
        pdf, verdict, lot_id = _build_pdf_for_run(run)
        zbytes = build_signed_dossier_zip(
            product_slug="neurofab-yield",
            title=f"NeuroFab Yield (prototype) wafer check pack - {lot_id}",
            verdict=verdict,
            receipt_sha256=run["receipt_sha256"],
            audit_payload=run["result"],
            pdf_bytes=pdf,
            charter_note=CHARTER,
        )
        fname = f"neurofab_{_safe_filename_slug(lot_id)}_pack.zip"
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8308, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurofab-yield",
        product_name="NeuroFab Yield & Supply Ops",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8308"))
    srv = build_server(port=p)
    print(f"NeuroFab Yield & Supply Ops live on http://127.0.0.1:{p}/")
    srv.serve_forever()
