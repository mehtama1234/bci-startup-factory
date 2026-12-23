"""Standalone Product #29: NeuroScale Animal-to-Human & Co-Design Studio — GLP Translation & 5-Domain Physics-to-P&L SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_animal_to_human_scale import verify_preclinical_to_fih_translation
from packages.bci_coupled_codesign import run_coupled_physics_to_pnl
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "scale_pro",
        "name": "Team (example price, not live)",
        "price_usd_mo": 899,
        "seats": 10,
        "features": [
            "Prototype: study length rule-of-thumb check (90 days or more)",
            "Prototype: five simple design checks with a suggested fix",
            "Planned, not built yet: saved run history",
        ],
    },
    {
        "id": "scale_enterprise",
        "name": "Company (example price, not live)",
        "price_usd_mo": 2999,
        "seats": 50,
        "features": [
            "Planned, not built yet: batch runs",
            "Planned, not built yet: export packs for regulator meetings",
            "Planned, not built yet: record fingerprints for audits (not a validated compliance system)",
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
    if method == "POST" and path == "/api/scale/codesign":
        species = str(body.get("species", "ovine_sheep"))
        modality = str(body.get("modality", "intracortical"))
        channels = int(body.get("channel_count", 1024))

        trans = verify_preclinical_to_fih_translation(
            species=species,
            glp_duration_days=int(body.get("glp_duration_days", 180)),
        )
        codesign = run_coupled_physics_to_pnl(
            modality=modality,
            channel_count=channels,
            asic_power_mw=float(body.get("asic_power_mw", 12.0)),
            compression_ratio=float(body.get("compression_ratio", 120.0)),
            asp_usd=float(body.get("asp_usd", 32000.0)),
        )
        codesign_ok = bool(codesign.get("all_passed") or (codesign.get("repair_plan") and codesign["repair_plan"].get("repaired_all_passed")))
        scale_ready = bool(trans["passed"] and codesign_ok)
        proj = store.create_project(tid, actor, f"{modality}-{channels}ch", "translational-codesign", "GLP to FIH Co-Design", channels)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroscale_codesign_suite",
            body,
            {"scale_ready": scale_ready, "translation": trans, "coupled_codesign": codesign},
        )
        store.record_usage(tid, actor, "scale_codesign", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "scale_ready": scale_ready,
            "translation": trans,
            "coupled_codesign": codesign,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8329, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neuroscale-bench",
        product_name="NeuroScale Animal-to-Human & Co-Design Studio",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8329"))
    srv = build_server(port=p)
    print(f"NeuroScale Animal-to-Human & Co-Design Studio live on http://127.0.0.1:{p}/")
    srv.serve_forever()
