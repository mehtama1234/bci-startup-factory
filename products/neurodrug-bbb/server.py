"""Standalone Product #21: NeuroDrug BBB (prototype). Rule checks for a planned focused-ultrasound brain drug-delivery session."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_bbb_delivery import verify_bbb_fus_delivery
from packages.bci_pharma_companion_biomarker import audit_pharma_biomarker_cdx
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "bbb_pro",
        "name": "CNS Delivery Pro",
        "price_usd_mo": 1099,
        "seats": 10,
        "features": [
            "Example price, not live. Payments are not built yet.",
            "Ultrasound strength (MI) and bubble noise rule checks (prototype)",
            "Brain-signal (EEG) repeat-test score check (prototype)",
        ],
    },
    {
        "id": "bbb_enterprise",
        "name": "Pharma BBB Enterprise",
        "price_usd_mo": 3799,
        "seats": 50,
        "features": [
            "Example price, not live. Payments are not built yet.",
            "Shared checks across trial sites: planned, not built yet",
            "Audit logs and exports: planned, not built yet",
        ],
    },
]


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/bbb/verify":
        device = str(body.get("device_name", "BarrierSonix-9"))
        bbb = verify_bbb_fus_delivery(
            device_name=device,
            mechanical_index_mi=float(body.get("mechanical_index_mi", 0.55)),
            pcd_broadband_emission_db=float(body.get("pcd_broadband_emission_db", 1.8)),
        )
        cdx = audit_pharma_biomarker_cdx(
            assay_name=f"{device}-CDx",
            test_retest_icc=float(body.get("test_retest_icc", 0.88)),
        )
        bbb_ready = bool(bbb["passed"] and cdx["passed"])
        proj = store.create_project(tid, actor, device, "fus-bbb-pharma", "BBB Drug Delivery / CDx", 9)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurodrug_bbb_suite",
            body,
            {"bbb_ready": bbb_ready, "bbb_fus": bbb, "pharma_cdx": cdx},
        )
        store.record_usage(tid, actor, "bbb_delivery_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "bbb_ready": bbb_ready,
            "bbb_fus": bbb,
            "pharma_cdx": cdx,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8321, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurodrug-bbb",
        product_name="NeuroDrug BBB & CNS Delivery OS",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8321"))
    srv = build_server(port=p)
    print(f"NeuroDrug BBB & CNS Delivery OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
