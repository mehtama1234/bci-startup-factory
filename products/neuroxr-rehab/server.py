"""Standalone Product #26: NeuroXR Spatial AAC & VR Rehab Cloud (prototype). Rough rule-of-thumb checks for AR speech boards and VR rehab setups. Not tested against IEEE 1789 or any other standard."""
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
from packages.bci_vr_neurorehab import verify_vr_fes_clinic_fleet
from packages.bci_xr_aac import verify_xr_aac_bci_system
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "xr_pro",
        "name": "XR Rehab Pro",
        "price_usd_mo": 699,
        "seats": 10,
        "features": [
            "Flicker-rate and eye-plus-brain delay check (rough rules of thumb, not IEEE 1789 tested)",
            "Example device margin estimate (guessed figures, not a real Medicare rate)",
            "VR screen delay and patients-per-therapist check",
        ],
    },
    {
        "id": "xr_enterprise",
        "name": "Spatial Enterprise",
        "price_usd_mo": 2399,
        "seats": 40,
        "features": [
            "Several clinics in one account: not built yet",
            "Billing exports: not built yet",
            "Result codes (a fingerprint of each saved result); no regulatory compliance claimed",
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
    if method == "POST" and path == "/api/xr/verify":
        device = str(body.get("device_name", "SpatialVox AR-BCI"))
        xr = verify_xr_aac_bci_system(
            device_name=device,
            ssvep_flicker_hz=float(body.get("ssvep_flicker_hz", 34.0)),
            typing_speed_wpm=float(body.get("typing_speed_wpm", 24.0)),
        )
        vr = verify_vr_fes_clinic_fleet(
            system_name=f"{device}-VRFleet",
            vr_motion_to_photon_ms=float(body.get("vr_motion_to_photon_ms", 14.5)),
            patients_per_therapist=int(body.get("patients_per_therapist", 4)),
        )
        xr_ready = bool(xr["passed"] and vr["passed"])
        proj = store.create_project(tid, actor, device, "xr-vr-bci", "AR-AAC / VR-FES Clinic", 8)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroxr_rehab_suite",
            body,
            {"xr_ready": xr_ready, "xr_aac": xr, "vr_fleet": vr},
        )
        store.record_usage(tid, actor, "xr_rehab_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "xr_ready": xr_ready,
            "xr_aac": xr,
            "vr_fleet": vr,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8326, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neuroxr-rehab",
        product_name="NeuroXR Spatial AAC & VR Rehab Cloud",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8326"))
    srv = build_server(port=p)
    print(f"NeuroXR Spatial AAC & VR Rehab Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
