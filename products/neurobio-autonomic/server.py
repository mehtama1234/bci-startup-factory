"""Standalone Product #17: NeuroBio Autonomic — prototype desk check for nerve-stimulation implant designs (not a medical device, not an IEC test)."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_autonomic_organ_bci import verify_autonomic_organ_bci
from packages.bci_emc_iec60601 import verify_iec60601_emc_esd
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "bioelec_pro",
        "name": "Bioelectronic Pro",
        "price_usd_mo": 799,
        "seats": 10,
        "features": [
            "Planned (prototype): desk check of nerve stimulation duty cycle and cuff pressure",
            "Planned (prototype): heart-rate drop and side-effect rules of thumb, not a clinical test",
            "Planned (prototype): compares static and radio test levels you enter with common test levels; not an IEC test or certificate",
        ],
    },
    {
        "id": "bioelec_enterprise",
        "name": "Bioelectronic Enterprise",
        "price_usd_mo": 2899,
        "seats": 40,
        "features": [
            "Planned, not built yet: checks for more than one organ or nerve",
            "Planned, not built yet: separate database per team and export of results",
            "Prototype run codes (SHA-256 hash) to identify a run; not a compliance or tamper-proof record",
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
    if method == "POST" and path == "/api/autonomic/verify":
        system = str(body.get("system_name", "VagoLoop-Bioelectronic"))
        autonomic = verify_autonomic_organ_bci(
            system_name=system,
            stim_duty_cycle_pct=float(body.get("stim_duty_cycle_pct", 12.0)),
            nerve_cuff_pressure_mmhg=float(body.get("nerve_cuff_pressure_mmhg", 8.5)),
        )
        emc = verify_iec60601_emc_esd(
            device_name=system,
            air_esd_kv=float(body.get("air_esd_kv", 15.0)),
            rf_immunity_v_per_m=float(body.get("rf_immunity_v_per_m", 10.0)),
        )
        bioelec_safe = bool(autonomic["passed"] and emc["passed"])
        proj = store.create_project(tid, actor, system, "bioelectronic-vns", "Autonomic / VNS / EMC", 8)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurobio_autonomic_suite",
            body,
            {"bioelec_safe": bioelec_safe, "autonomic_bci": autonomic, "emc_iec60601": emc},
        )
        store.record_usage(tid, actor, "bioelec_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "bioelec_safe": bioelec_safe,
            "autonomic_bci": autonomic,
            "emc_iec60601": emc,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8317, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurobio-autonomic",
        product_name="NeuroBio Autonomic OS",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8317"))
    srv = build_server(port=p)
    print(f"NeuroBio Autonomic OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
