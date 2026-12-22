"""Standalone Product #28: NeuroMicro (prototype). Compares four typed numbers for a brain micro-robot plan and a
directional DBS lead setting with fixed rule-of-thumb limits. It does not navigate, steer or simulate anything."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_cns_microrobot import verify_cns_microrobot_delivery
from packages.bci_directional_dbs import verify_directional_dbs_steering
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "micro_pro",
        "name": "Precision Neuro Pro",
        "price_usd_mo": 1199,
        "seats": 10,
        "features": [
            "Micro-robot speed and tracking-error limit check (prototype)",
            "Directional DBS target coverage and spill limit check (prototype)",
            "Saved history of runs (planned, not built yet)",
        ],
    },
    {
        "id": "micro_enterprise",
        "name": "Deep-Brain Enterprise",
        "price_usd_mo": 3999,
        "seats": 50,
        "features": [
            "Shared records across several research sites (planned, not built yet)",
            "Separate database per customer (planned, not built yet)",
            "Export of results (planned, formats not decided yet)",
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
    if method == "POST" and path == "/api/micro/verify":
        robot_name = str(body.get("robot_name", "Demo-Robot-1"))
        micro = verify_cns_microrobot_delivery(
            robot_name=robot_name,
            propulsion_speed_mm_s=float(body.get("propulsion_speed_mm_s", 1.2)),
            tracking_error_mm=float(body.get("tracking_error_mm", 0.32)),
        )
        dbs = verify_directional_dbs_steering(
            device_name=f"{robot_name}-SteerDBS",
            target_vta_overlap_pct=float(body.get("target_vta_overlap_pct", 82.0)),
            internal_capsule_spillover_pct=float(body.get("internal_capsule_spillover_pct", 4.5)),
        )
        precision_safe = bool(micro["passed"] and dbs["passed"])
        proj = store.create_project(tid, actor, robot_name, "cns-microrobot-dbs", "Microrobot / Directional DBS", 8)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuromicro_dbs_suite",
            body,
            {"precision_safe": precision_safe, "cns_microrobot": micro, "directional_dbs": dbs},
        )
        store.record_usage(tid, actor, "micro_dbs_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "precision_safe": precision_safe,
            "cns_microrobot": micro,
            "directional_dbs": dbs,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8328, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neuromicro-robot",
        product_name="NeuroMicro (prototype): safety-limit check for brain micro-robots and directional DBS",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8328"))
    srv = build_server(port=p)
    print(f"NeuroMicro prototype (safety-limit check) running on http://127.0.0.1:{p}/")
    srv.serve_forever()
