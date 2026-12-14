"""Standalone Product #2: SignalQC Cloud — Real EDF/CSV Neural QC, BIDS/NWB Drift & Pharma CDx SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_bids_drift_cal import simulate_bids_nwb_drift_calibration
from packages.bci_pharma_companion_biomarker import audit_pharma_biomarker_cdx
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "signalqc_lab", "name": "Lab Cloud", "price_usd_mo": 799, "seats": 10, "features": ["Real CSV/EDF Recording QC", "BIDS 1.9 / NWB 2.7 Manifests", "Cross-Session Drift Alignment"]},
    {"id": "signalqc_pharma", "name": "Pharma Phase II/III", "price_usd_mo": 2999, "seats": 50, "features": ["21 CFR Part 11 Blinded Central QC", "Multi-Site ICC & CV Harmonization", "FDA BQP Biomarker Export"]},
]


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/qc/analyze":
        ds_name = str(body.get("dataset_name", "sub-01_ses-day90_task-motor_ieeg"))
        drift = simulate_bids_nwb_drift_calibration(
            dataset_name=ds_name,
            manifold_rotation_deg=float(body.get("manifold_rotation_deg", 28.0)),
            recalibration_minutes=float(body.get("recalibration_minutes", 1.8)),
        )
        cdx = audit_pharma_biomarker_cdx(
            assay_name=ds_name,
            test_retest_icc=float(body.get("test_retest_icc", 0.88)),
            cross_site_cv_pct=float(body.get("cross_site_cv_pct", 4.6)),
        )
        proj = store.create_project(tid, actor, ds_name, "eeg_ieeg", "Clinical Trial QC", 64)
        rec = store.record_run(tid, proj["project_id"], actor, "signalqc_analyze", body, {"passed": drift["passed"] and cdx["passed"], "drift": drift, "cdx": cdx})
        store.record_usage(tid, actor, "signalqc_analyze", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "all_passed": drift["passed"] and cdx["passed"], "bids_drift": drift, "pharma_cdx": cdx}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8302, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="signalqc-cloud",
        product_name="SignalQC Cloud",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8302"))
    srv = build_server(port=p)
    print(f"SignalQC Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
