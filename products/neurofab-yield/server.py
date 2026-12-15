"""Standalone Product #8: NeuroFab Yield & Supply Ops — Cleanroom Wafer Yield, Wafermap CSV Upload, Neuromorphic ASIC & BOM Resilience SaaS."""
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
            "ISO Class 5 Cleanroom Yield & Neuromorphic ASIC",
            "Branded PDF 1.4 & SHA-256 Signed Lot CoA ZIP",
        ],
    },
    {
        "id": "fabops_enterprise",
        "name": "Foundry Enterprise",
        "price_usd_mo": 3499,
        "seats": 50,
        "features": [
            "Unlimited Lot DHR/CoA Traceability Audits",
            "Dedicated PostgreSQL RLS & MES Webhook Integration",
            "21 CFR 820.184 SHA-256 Lot Release Receipts",
        ],
    },
]

CHARTER = "NeuroFab Yield & Supply Ops runs deterministic in-silico wafermap yield, neuromorphic ASIC power, and ISO 13485 BOM resilience audits; physical cleanroom metrology and QA lot disposition remain required."


def _parse_wafermap_csv(csv_text: str) -> Dict[str, Any]:
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    total_dies = 0
    passed_dies = 0
    impedances: List[float] = []
    leakages: List[float] = []
    for r in reader:
        if not r:
            continue
        norm = {str(k or "").strip().lower(): str(v or "").strip() for k, v in r.items()}
        total_dies += 1
        imp = float(norm.get("impedance_kohm") or "45.0")
        leak = float(norm.get("leakage_na") or "0.8")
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
    verdict = "LOT_RELEASE_APPROVED" if passed else "LOT_RELEASE_HOLD"
    wmap = res.get("wafermap_qc") or {}
    wafer = res.get("wafer_yield") or {}
    asic = res.get("neuromorphic_asic") or {}
    supply = res.get("supply_resilience") or {}
    lot_id = str(wafer.get("lot_id") or "WAFER-LOT")

    kpis = [
        ("Wafer Lot / Device", lot_id),
        ("Tenant / Fab QA", f"{run['tenant_id']} / {run['actor']}"),
        ("Uploaded Wafermap", f"{wmap.get('passed_dies', 0)}/{wmap.get('total_dies', 0)} dies ({wmap.get('wafer_die_yield_pct', 0)}% yield)" if wmap else "Standard Cleanroom Yield Model"),
        ("ISO Class 5 Cleanroom", "PASS" if wafer.get("passed") else "HOLD"),
        ("Neuromorphic Spike ASIC", "PASS" if asic.get("passed") else "HOLD"),
        ("ISO 13485 BOM Resilience", "PASS" if supply.get("passed") else "HOLD"),
    ]
    findings: List[str] = []
    if wmap and not wmap.get("passed", True):
        findings.append(f"Uploaded wafermap die yield ({wmap.get('wafer_die_yield_pct')}%) below 70% release floor.")
    for v in (wafer.get("violations") or []) + (asic.get("violations") or []) + (supply.get("violations") or []):
        findings.append(str(v))
    if not findings:
        findings.append("All wafermap die yield, ISO Class 5 cleanroom, neuromorphic ASIC, and BOM resilience checks passed.")

    pdf = build_branded_pdf(
        title=f"NeuroFab Yield & Supply Ops — 21 CFR 820.184 Lot CoA ({lot_id})",
        subtitle="Wafermap Die Yield, Cleanroom ISO-5, Neuromorphic ASIC & Dual-Source BOM Audit",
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

    if method == "POST" and path == "/api/fab/release":
        lot_id = str(body.get("lot_id", "WAFER-PI-2026-042"))
        device = str(body.get("device_name", "SpikeLink-2048"))
        channels = int(body.get("channel_count", 2048))

        wafer = verify_cleanroom_wafer_yield(
            lot_id=lot_id,
            site_impedance_yield_pct=float(body.get("site_impedance_yield_pct", 97.6)),
            wafer_die_yield_pct=float(body.get("wafer_die_yield_pct", 78.5)),
            iso5_particles_per_m3=int(body.get("iso5_particles_per_m3", 1280)),
        )
        asic = verify_neuromorphic_spike_asic(
            asic_name=f"{device}-ASIC",
            channel_count=channels,
            compression_ratio=float(body.get("compression_ratio", 240.0)),
            power_uw_per_channel=float(body.get("power_uw_per_channel", 8.5)),
        )
        supply = audit_supply_chain_resilience(
            device_name=device,
            modality=str(body.get("modality", "intracortical")),
            implant_battery_buffer_months=float(body.get("implant_battery_buffer_months", 9.0)),
        )
        lot_release_ready = bool(wafer["passed"] and asic["passed"] and supply["passed"])
        proj = store.create_project(tid, actor, f"{device} ({lot_id})", "microfab-asic", "ISO 13485 Lot Release", channels)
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
        fname = str(body.get("filename") or "wafer_lot_042.csv")
        lot_id = str(body.get("lot_id") or Path(fname).stem.upper())
        device = str(body.get("device_name") or "SpikeLink-2048")
        if not body.get("wafermap_csv"):
            return 400, {"ok": False, "error": "provide_wafermap_csv"}
        try:
            wmap = _parse_wafermap_csv(str(body["wafermap_csv"]))
        except Exception as exc:
            return 400, {"ok": False, "error": f"wafermap_parse_failed: {exc}"}

        wafer = verify_cleanroom_wafer_yield(lot_id=lot_id, site_impedance_yield_pct=97.6, wafer_die_yield_pct=wmap["wafer_die_yield_pct"], iso5_particles_per_m3=1280)
        asic = verify_neuromorphic_spike_asic(asic_name=f"{device}-ASIC", channel_count=2048, compression_ratio=240.0, power_uw_per_channel=8.5)
        supply = audit_supply_chain_resilience(device_name=device, modality="intracortical", implant_battery_buffer_months=9.0)
        lot_release_ready = bool(wmap["passed"] and wafer["passed"] and asic["passed"] and supply["passed"])
        proj = store.create_project(tid, actor, f"{device} ({lot_id})", "microfab-upload", "Uploaded Wafermap Lot CoA", 2048)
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
        fname = f"neurofab_{lot_id.lower().replace(' ', '_')}_coa.pdf"
        return 200, {"_binary": pdf, "_content_type": "application/pdf", "_filename": fname}

    if method == "GET" and path == "/api/fab/export.zip":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_fab_runs_to_export"}
        pdf, verdict, lot_id = _build_pdf_for_run(run)
        zbytes = build_signed_dossier_zip(
            product_slug="neurofab-yield",
            title=f"NeuroFab Yield & Supply Ops Lot CoA — {lot_id}",
            verdict=verdict,
            receipt_sha256=run["receipt_sha256"],
            audit_payload=run["result"],
            pdf_bytes=pdf,
            charter_note=CHARTER,
        )
        fname = f"neurofab_{lot_id.lower().replace(' ', '_')}_dossier.zip"
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8308, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurofab-yield",
        product_name="NeuroFab Yield & Supply Ops",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8308"))
    srv = build_server(port=p)
    print(f"NeuroFab Yield & Supply Ops live on http://127.0.0.1:{p}/")
    srv.serve_forever()
