"""Standalone Product #27: NeuroECAP Spinal & Sacral Autonomic OS — Closed-Loop ECAP SCS & Pelvic Continence SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_ecap_scs import verify_ecap_closed_loop_scs
from packages.bci_sacral_autonomic import verify_sacral_autonomic_bci
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "spine_pro",
        "name": "Spine & Sacral Pro",
        "price_usd_mo": 899,
        "seats": 10,
        "features": [
            "Prototype check: sensor recovery time and time in target range (spinal stimulator)",
            "Prototype check: bladder calming delay (sacral S3 stimulator)",
            "Planned, not built yet: checks you can edit for battery life and charge balance",
        ],
    },
    {
        "id": "spine_enterprise",
        "name": "Neuromod Enterprise",
        "price_usd_mo": 3199,
        "seats": 50,
        "features": [
            "Planned, not built yet: checks for many devices at once",
            "Planned, not built yet: separate record space for each team",
            "Planned, not built yet: record export with fingerprint codes (not reviewed by any regulator)",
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
    if method == "POST" and path == "/api/ecap/verify":
        device = str(body.get("device_name", "Example-Stimulator-1"))
        ecap = verify_ecap_closed_loop_scs(
            device_name=device,
            blanking_recovery_us=float(body.get("blanking_recovery_us", 110.0)),
            time_in_ecap_window_pct=float(body.get("time_in_ecap_window_pct", 94.2)),
        )
        sacral = verify_sacral_autonomic_bci(
            device_name=f"{device}-S3",
            detrusor_inhibition_latency_ms=float(body.get("detrusor_inhibition_latency_ms", 180.0)),
        )
        ecap_ready = bool(ecap["passed"] and sacral["passed"])
        proj = store.create_project(tid, actor, device, "ecap-sacral", "ECAP SCS / Sacral S3", 16)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroecap_spine_suite",
            body,
            {"ecap_ready": ecap_ready, "passed": ecap_ready, "ecap_scs": ecap, "sacral_bci": sacral},
        )
        store.record_usage(tid, actor, "ecap_spine_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "ecap_ready": ecap_ready,
            "ecap_scs": ecap,
            "sacral_bci": sacral,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8327, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neuroecap-spine",
        product_name="NeuroECAP Spinal & Sacral Autonomic OS",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8327"))
    srv = build_server(port=p)
    print(f"NeuroECAP Spinal & Sacral Autonomic OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
