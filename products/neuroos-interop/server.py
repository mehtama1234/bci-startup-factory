"""Standalone Product #20: NeuroOS Universal Interop Hub — IEEE P2731, OS HID Bridge & Zero-Trust Sandbox SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_neural_os_sdk_interop import audit_neural_os_interop
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "os_interop_pro",
        "name": "Neural OS SDK Pro",
        "price_usd_mo": 599,
        "seats": 10,
        "features": [
            "LSL clock jitter check against a working limit (prototype)",
            "HID input delay check against a working limit (prototype)",
            "Saved run history (planned, not built yet)",
        ],
    },
    {
        "id": "os_interop_enterprise",
        "name": "Platform Ecosystem Enterprise",
        "price_usd_mo": 2299,
        "seats": 50,
        "features": [
            "Shareable partner reports, not a certification (planned, not built yet)",
            "Checks in your build pipeline (planned, not built yet)",
            "SHA-256 result fingerprints (prototype, not a compliance record)",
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
    if method == "POST" and path == "/api/interop/certify":
        bridge = str(body.get("os_bridge_name", "NeuroForge-HID-P2731-Bridge"))
        interop = audit_neural_os_interop(
            os_bridge_name=bridge,
            lsl_clock_jitter_ms=float(body.get("lsl_clock_jitter_ms", 0.35)),
            hid_bridge_latency_ms=float(body.get("hid_bridge_latency_ms", 8.2)),
            supported_os_targets=int(body.get("supported_os_targets", 4)),
        )
        interop_certified = bool(interop["passed"])
        proj = store.create_project(tid, actor, bridge, "neural-os-sdk", "IEEE P2731 / Zero-Trust HID", 4)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroos_interop_cert",
            body,
            {"interop_certified": interop_certified, "neural_os_interop": interop},
        )
        store.record_usage(tid, actor, "os_interop_cert", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "interop_certified": interop_certified,
            "neural_os_interop": interop,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8320, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neuroos-interop",
        product_name="NeuroOS Universal Interop Hub",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8320"))
    srv = build_server(port=p)
    print(f"NeuroOS Universal Interop Hub live on http://127.0.0.1:{p}/")
    srv.serve_forever()
