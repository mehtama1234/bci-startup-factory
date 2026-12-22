"""Standalone Product #14: NeuroRehab & Mobility OS — Stroke BCI-FES, Epidural Spinal Gait & Shared-Autonomy Wheelchair SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_epidural_spinal_gait import verify_ees_gait_bridge
from packages.bci_storage import SQLiteProjectStore
from packages.bci_stroke_neuroplasticity import model_stroke_neuroplasticity
from packages.bci_wheelchair_mobility_safety import verify_bci_wheelchair_safety
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "rehab_pro",
        "name": "Rehab Pro",
        "price_usd_mo": 799,
        "seats": 10,
        "features": [
            "Stroke arm therapy check (computer model, prototype)",
            "Assisted walking timing check (computer model, prototype)",
            "Brain-steered wheelchair with automatic braking check (model limits, not an ISO standard test)",
        ],
    },
    {
        "id": "rehab_enterprise",
        "name": "Rehab Network Enterprise",
        "price_usd_mo": 2799,
        "seats": 50,
        "features": [
            "Shared result history across clinics: not built yet",
            "Separate data storage per clinic and exports: not built yet",
            "Records for regulators: not built yet (no compliance claimed)",
        ],
    },
]


def _run_models(system: str, body: Dict[str, Any]):
    stroke = model_stroke_neuroplasticity(
        system_name=f"{system}-FES",
        intent_to_actuation_ms=float(body.get("intent_to_actuation_ms", 125.0)),
        sessions_per_week=int(body.get("sessions_per_week", 5)),
    )
    gait = verify_ees_gait_bridge(
        system_name=f"{system}-EES",
        decode_to_ees_latency_ms=float(body.get("decode_to_ees_latency_ms", 48.0)),
        walk_10m_speed_gain_m_s=float(body.get("walk_10m_speed_gain_m_s", 0.24)),
    )
    wheelchair = verify_bci_wheelchair_safety(
        platform_name=f"{system}-Chair",
        emergency_stop_latency_ms=float(body.get("emergency_stop_latency_ms", 140.0)),
        min_obstacle_clearance_m=float(body.get("min_obstacle_clearance_m", 0.45)),
    )
    return stroke, gait, wheelchair


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/rehab/evaluate":
        system = str(body.get("system_name", "NeuroRehab-Suite-v2"))
        try:
            stroke, gait, wheelchair = _run_models(system, body)
        except (TypeError, ValueError):
            # Bad input should get a plain 400 reply, not a dropped connection.
            return 400, {"ok": False, "error": "one of the numbers could not be used"}
        rehab_ready = bool(stroke["passed"] and gait["passed"] and wheelchair["passed"])
        proj = store.create_project(tid, actor, system, "neurorehab-mobility", "Stroke / SCI Gait / Mobility", 32)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurorehab_mobility_suite",
            body,
            {"rehab_ready": rehab_ready, "stroke_plasticity": stroke, "ees_gait": gait, "wheelchair_safety": wheelchair},
        )
        store.record_usage(tid, actor, "neurorehab_eval", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "rehab_ready": rehab_ready,
            "stroke_plasticity": stroke,
            "ees_gait": gait,
            "wheelchair_safety": wheelchair,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8314, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurorehab-mobility",
        product_name="NeuroRehab & Mobility OS",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8314"))
    srv = build_server(port=p)
    print(f"NeuroRehab & Mobility OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
