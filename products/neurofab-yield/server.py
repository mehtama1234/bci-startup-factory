"""Standalone Product #8: NeuroFab Yield & Supply Ops — Cleanroom Wafer Yield, Neuromorphic ASIC & BOM Resilience SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_cleanroom_microfab_yield import verify_cleanroom_wafer_yield
from packages.bci_neuromorphic_spike_asic import verify_neuromorphic_spike_asic
from packages.bci_storage import SQLiteProjectStore
from packages.bci_supply_resilience import audit_supply_chain_resilience
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "fabops_pro",
        "name": "Fab Ops Pro",
        "price_usd_mo": 999,
        "seats": 10,
        "features": [
            "ISO Class 5 Cleanroom Wafer Yield & Lot Release",
            "Neuromorphic Spike-Compression ASIC Power Budget",
            "ISO 13485 Dual-Source BOM Resilience Audit",
        ],
    },
    {
        "id": "fabops_enterprise",
        "name": "Foundry Enterprise",
        "price_usd_mo": 3499,
        "seats": 50,
        "features": [
            "Unlimited Lot DHR/CoA Traceability Audits",
            "Dedicated PostgreSQL RLS & MES Webhook Integration",
            "21 CFR 820.184 SHA-256 Lot Release Receipts",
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
    if method == "POST" and path == "/api/fab/release":
        lot_id = str(body.get("lot_id", "WAFER-PI-2026-042"))
        device = str(body.get("device_name", "SpikeLink-2048"))
        channels = int(body.get("channel_count", 2048))

        wafer = verify_cleanroom_wafer_yield(
            lot_id=lot_id,
            site_impedance_yield_pct=float(body.get("site_impedance_yield_pct", 97.6)),
            wafer_die_yield_pct=float(body.get("wafer_die_yield_pct", 78.5)),
            iso5_particles_per_m3=int(body.get("iso5_particles_per_m3", 1280)),
        )
        asic = verify_neuromorphic_spike_asic(
            asic_name=f"{device}-ASIC",
            channel_count=channels,
            compression_ratio=float(body.get("compression_ratio", 240.0)),
            power_uw_per_channel=float(body.get("power_uw_per_channel", 8.5)),
        )
        supply = audit_supply_chain_resilience(
            device_name=device,
            modality=str(body.get("modality", "intracortical")),
            implant_battery_buffer_months=float(body.get("implant_battery_buffer_months", 9.0)),
        )
        lot_release_ready = bool(wafer["passed"] and asic["passed"] and supply["passed"])
        proj = store.create_project(tid, actor, f"{device} ({lot_id})", "microfab-asic", "ISO 13485 Lot Release", channels)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurofab_lot_release",
            body,
            {"lot_release_ready": lot_release_ready, "wafer_yield": wafer, "neuromorphic_asic": asic, "supply_resilience": supply},
        )
        store.record_usage(tid, actor, "fab_lot_release", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "lot_release_ready": lot_release_ready,
            "wafer_yield": wafer,
            "neuromorphic_asic": asic,
            "supply_resilience": supply,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8308, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurofab-yield",
        product_name="NeuroFab Yield & Supply Ops",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8308"))
    srv = build_server(port=p)
    print(f"NeuroFab Yield & Supply Ops live on http://127.0.0.1:{p}/")
    srv.serve_forever()
