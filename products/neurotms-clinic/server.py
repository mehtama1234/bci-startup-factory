"""Standalone Product #25: NeuroTMS Clinic (prototype by NeuroForge OS) — rule checks for a TMS and home tDCS plan. Not a medical device."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_home_tdcs import verify_home_tdcs_and_acoustic
from packages.bci_saint_tms import verify_saint_tms_protocol
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "tms_pro",
        "name": "Clinic Pro",
        "price_usd_mo": 799,
        "seats": 10,
        "features": [
            "Planned: TMS strength (IFCN guidance) and coil temperature checks",
            "Planned: neuronavigation targeting error check",
            "Planned: home tDCS current and device noise checks",
        ],
    },
    {
        "id": "tms_enterprise",
        "name": "Multi-Clinic Enterprise",
        "price_usd_mo": 2799,
        "seats": 50,
        "features": [
            "Planned, not built yet: one view across several clinics",
            "Planned, not built yet: separate data store per clinic and result exports",
            "Planned: tamper-evident result receipt codes (no regulatory compliance claimed)",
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
    if method == "POST" and path == "/api/tms/verify":
        system = str(body.get("system_name", "RapidNav-iTBS"))
        tms = verify_saint_tms_protocol(
            system_name=system,
            intensity_pct_rmt=float(body.get("intensity_pct_rmt", 90.0)),
            fmri_nav_error_mm=float(body.get("fmri_nav_error_mm", 1.2)),
        )
        tdcs = verify_home_tdcs_and_acoustic(
            device_name=f"{system}-HomeTDCS",
            current_ma=float(body.get("current_ma", 2.0)),
        )
        clinic_ready = bool(tms["passed"] and tdcs["passed"])
        proj = store.create_project(tid, actor, system, "tms-tdcs", "SAINT iTBS / Home tDCS", 10)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurotms_clinic_suite",
            body,
            {"clinic_ready": clinic_ready, "saint_tms": tms, "home_tdcs": tdcs},
        )
        store.record_usage(tid, actor, "tms_clinic_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "clinic_ready": clinic_ready,
            "saint_tms": tms,
            "home_tdcs": tdcs,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8325, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurotms-clinic",
        product_name="NeuroTMS Clinic (prototype)",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8325"))
    srv = build_server(port=p)
    print(f"NeuroTMS Clinic (prototype) live on http://127.0.0.1:{p}/")
    srv.serve_forever()
