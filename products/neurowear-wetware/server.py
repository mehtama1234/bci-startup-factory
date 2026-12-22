"""Standalone Product #16: NeuroWear sEMG, Optrode & Wetware Lab Cloud — Wrist sEMG, SiN Optrode & Organoid MEA SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_brain_organoid_biocompute import audit_organoid_wetware_mea
from packages.bci_emg_wrist_wearable import verify_semg_wrist_bci
from packages.bci_optrode_photonics import verify_optrode_photonics
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "frontier_pro",
        "name": "Frontier Dev Pro",
        "price_usd_mo": 699,
        "seats": 10,
        "features": [
            "Wristband desk check: gesture accuracy and delay (prototype)",
            "Light probe desk check: light loss and tissue warming (prototype)",
            "Organoid chip desk check: oxygen and lifespan (prototype)",
        ],
    },
    {
        "id": "frontier_enterprise",
        "name": "BioCompute Enterprise",
        "price_usd_mo": 2499,
        "seats": 40,
        "features": [
            "Batch checks for all three designs (planned)",
            "Separate database and data exports (planned)",
            "Run receipt codes (SHA-256 fingerprint, planned, not a compliance feature)",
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
    if method == "POST" and path == "/api/frontier/verify":
        platform = str(body.get("platform_name", "FrontierLab-v4"))
        semg = verify_semg_wrist_bci(
            band_name=f"{platform}-sEMG",
            gesture_accuracy_pct=float(body.get("gesture_accuracy_pct", 96.4)),
            gesture_to_os_latency_ms=float(body.get("gesture_to_os_latency_ms", 18.0)),
        )
        optrode = verify_optrode_photonics(
            probe_name=f"{platform}-Optrode",
            waveguide_loss_db_per_cm=float(body.get("waveguide_loss_db_per_cm", 1.8)),
            peak_tissue_delta_t_c=float(body.get("peak_tissue_delta_t_c", 0.82)),
        )
        wetware = audit_organoid_wetware_mea(
            platform_name=f"{platform}-MEA64",
            perfusion_po2_mmhg=float(body.get("perfusion_po2_mmhg", 54.0)),
            viable_firing_days=int(body.get("viable_firing_days", 60)),
        )
        frontier_ready = bool(semg["passed"] and optrode["passed"] and wetware["passed"])
        proj = store.create_project(tid, actor, platform, "wearable-photonics-wetware", "sEMG / Optrode / Organoid", 64)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurowear_wetware_suite",
            body,
            {"frontier_ready": frontier_ready, "semg_wrist": semg, "optrode_photonics": optrode, "organoid_wetware": wetware},
        )
        store.record_usage(tid, actor, "frontier_lab_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "frontier_ready": frontier_ready,
            "semg_wrist": semg,
            "optrode_photonics": optrode,
            "organoid_wetware": wetware,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8316, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurowear-wetware",
        product_name="NeuroWear sEMG, Optrode & Wetware Lab Cloud",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8316"))
    srv = build_server(port=p)
    print(f"NeuroWear sEMG, Optrode & Wetware Lab Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
