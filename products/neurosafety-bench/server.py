"""Standalone Product #6: NeuroSafety Bench — MRI RF Heating, 10-Yr Lead Fatigue & Wireless Charging Thermal SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_lead_fatigue_mech import verify_lead_mech_fatigue
from packages.bci_mri_rf_heating import verify_mri_rf_conditional
from packages.bci_storage import SQLiteProjectStore
from packages.bci_wireless_charging_thermal import verify_wireless_charging_thermal
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "safety_pro",
        "name": "Hardware Verification Pro",
        "price_usd_mo": 699,
        "seats": 8,
        "features": [
            "ISO/TS 10974 1.5T/3.0T MRI RF Lead-Tip Heating",
            "10-Year Lead Fatigue & MIL-STD-883 Hermeticity",
            "IEC 60601-1 Wireless Charging Thermal & FOD",
        ],
    },
    {
        "id": "safety_enterprise",
        "name": "Foundry Enterprise",
        "price_usd_mo": 2499,
        "seats": 40,
        "features": [
            "Unlimited Hardware Revisions & DHF Sign-Offs",
            "Dedicated PostgreSQL RLS & CI Gate Webhooks",
            "21 CFR Part 11 SHA-256 Verification Receipts",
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
    if method == "POST" and path == "/api/safety/verify":
        device = str(body.get("device_name", "SpikeLink-1024"))
        field_t = float(body.get("field_strength_tesla", 3.0))
        material = str(body.get("conductor_material", "MP35N_COIL"))

        mri = verify_mri_rf_conditional(
            device_name=device,
            field_strength_tesla=field_t,
            rf_tip_delta_t_c=float(body.get("rf_tip_delta_t_c", 1.15)),
        )
        fatigue = verify_lead_mech_fatigue(
            assembly_name=f"{device}-Lead",
            conductor_material=material,
            peak_cyclic_strain_pct=float(body.get("peak_cyclic_strain_pct", 0.22)),
            target_service_years=int(body.get("target_service_years", 10)),
        )
        wireless = verify_wireless_charging_thermal(
            charger_name=f"{device}-Charger",
            skin_surface_temp_c=float(body.get("skin_surface_temp_c", 38.6)),
            implant_coil_delta_t_c=float(body.get("implant_coil_delta_t_c", 1.25)),
        )
        hardware_safe = bool(mri["passed"] and fatigue["passed"] and wireless["passed"])
        proj = store.create_project(tid, actor, device, "implant-hw", "ISO 10974 / 14708-3", 16)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurosafety_bench_suite",
            body,
            {"hardware_safe": hardware_safe, "mri_rf": mri, "lead_fatigue": fatigue, "wireless_charging": wireless},
        )
        store.record_usage(tid, actor, "hardware_safety_bench", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "hardware_safe": hardware_safe,
            "mri_rf": mri,
            "lead_fatigue": fatigue,
            "wireless_charging": wireless,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8306, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurosafety-bench",
        product_name="NeuroSafety Bench",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8306"))
    srv = build_server(port=p)
    print(f"NeuroSafety Bench live on http://127.0.0.1:{p}/")
    srv.serve_forever()
