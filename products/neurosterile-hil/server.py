"""Standalone Product #23: NeuroSterile & Battery Verification Bench — ISO 11135 Sterilization & 10-Yr Battery Aging SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_battery_thermal_aging import model_implant_battery_aging
from packages.bci_sterilization_val import verify_sterilization_and_packaging
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "sterile_pro",
        "name": "Pre-clinical QA (planned, example price, not live)",
        "price_usd_mo": 899,
        "seats": 10,
        "features": [
            "Prototype sterilization desk check (method and shelf life; other values fixed examples)",
            "Packaging shelf-life rule (12 months or more)",
            "Simple battery wear and swelling model (prototype, not lab-checked)",
        ],
    },
    {
        "id": "sterile_enterprise",
        "name": "Larger teams (planned, example price, not live)",
        "price_usd_mo": 2999,
        "seats": 50,
        "features": [
            "Planned: checks for many devices at once (not built yet)",
            "Planned: separate database per team (not built yet)",
            "Planned: exportable reports (not built yet)",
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
    if method == "POST" and path == "/api/sterile/verify":
        device = str(body.get("device_name", "VenoLink Stent-16"))
        sterile = verify_sterilization_and_packaging(
            device_name=device,
            method=str(body.get("method", "EtO_ISO11135")),
            astm_f1980_shelf_life_months=float(body.get("astm_f1980_shelf_life_months", 24.0)),
        )
        battery = model_implant_battery_aging(
            cell_chemistry=str(body.get("cell_chemistry", "medical_li_ion_lco")),
            target_years=int(body.get("target_years", 10)),
            recharges_per_week=float(body.get("recharges_per_week", 5.0)),
        )
        preclin_ready = bool(sterile["passed"] and battery["passed"])
        proj = store.create_project(tid, actor, device, "sterile-battery-qa", "ISO 11135 / 10-Yr Battery", 1)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurosterile_battery_suite",
            body,
            {"preclin_ready": preclin_ready, "sterilization": sterile, "battery_aging": battery},
        )
        store.record_usage(tid, actor, "sterile_battery_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "preclin_ready": preclin_ready,
            "sterilization": sterile,
            "battery_aging": battery,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8323, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurosterile-hil",
        product_name="NeuroSterile & Battery Verification Bench",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8323"))
    srv = build_server(port=p)
    print(f"NeuroSterile & Battery Verification Bench live on http://127.0.0.1:{p}/")
    srv.serve_forever()
