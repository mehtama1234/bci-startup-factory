"""Standalone Product #11: Neurosurgical Sim (prototype). Compares typed surgery-plan numbers with fixed prototype limits. Not a medical device."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_storage import SQLiteProjectStore
from packages.bci_surgical_cadaver_sim import verify_cadaver_rehearsal
from packages.bci_surgical_nav_robot import verify_robotic_neurosurgery
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "surg_pro",
        "name": "Team",
        "price_usd_mo": 1199,
        "seats": 10,
        "features": [
            "Example price, not live. Price not set yet.",
            "Compares typed robot accuracy numbers (position error, vessel gap) with fixed prototype limits",
            "Compares typed cadaver practice numbers (surgeons, time, implant height) with fixed prototype limits",
        ],
    },
    {
        "id": "surg_enterprise",
        "name": "Hospital",
        "price_usd_mo": 3999,
        "seats": 50,
        "features": [
            "Example price, not live. Price not set yet.",
            "Records across many surgeons (planned, not built yet)",
            "Audit trail of who checked what (planned, not built yet, not validated)",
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
    if method == "POST" and path == "/api/surgical/rehearse":
        robot_name = str(body.get("robot_name", "NeuroForge-MicroThread-R3"))
        device = str(body.get("device_name", "SpikeLink-1024"))
        threads = int(body.get("threads_planned", 64))

        robot = verify_robotic_neurosurgery(
            robot_name=robot_name,
            registration_rmse_mm=float(body.get("registration_rmse_mm", 0.28)),
            pial_vessel_clearance_mm=float(body.get("pial_vessel_clearance_mm", 0.42)),
            threads_planned=threads,
        )
        cadaver = verify_cadaver_rehearsal(
            device_name=device,
            independent_surgeons_n=int(body.get("independent_surgeons_n", 4)),
            mean_implant_minutes=float(body.get("mean_implant_minutes", 64.0)),
            skull_protrusion_mm=float(body.get("skull_protrusion_mm", 0.85)),
        )
        surgical_ready = bool(robot["passed"] and cadaver["passed"])
        proj = store.create_project(tid, actor, f"{robot_name} / {device}", "robotic-neurosurgery", "Pre-IDE Surgical Rehearsal", threads)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurosurgical_rehearsal_suite",
            body,
            {"surgical_ready": surgical_ready, "robotic_nav": robot, "cadaver_rehearsal": cadaver},
        )
        store.record_usage(tid, actor, "surgical_rehearsal", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "surgical_ready": surgical_ready,
            "robotic_nav": robot,
            "cadaver_rehearsal": cadaver,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8311, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurosurgical-sim",
        product_name="NeuroSurgical Robotics & Cadaver Sim",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8311"))
    srv = build_server(port=p)
    print(f"NeuroSurgical Robotics & Cadaver Sim live on http://127.0.0.1:{p}/")
    srv.serve_forever()
