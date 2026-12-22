"""Standalone Product #13: NeuroVision & Sensory Restoration Suite — V1 Cortical Vision, S1 Tactile ICMS & Auditory BCI SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_somatosensory_icms import verify_s1_tactile_icms
from packages.bci_storage import SQLiteProjectStore
from packages.bci_tinnitus_auditory_bci import verify_auditory_tinnitus_bci
from packages.bci_v1_cortical_vision_safety import verify_v1_cortical_vision
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "sensory_pro",
        "name": "Sensory BCI Pro",
        "price_usd_mo": 899,
        "seats": 10,
        "features": [
            "Planned: sight implant rule checks (dots of light, channels pulsed at once)",
            "Planned: touch implant rule checks (charge per pulse, touch delay)",
            "Planned: hearing implant rule checks (sound delay)",
        ],
    },
    {
        "id": "sensory_enterprise",
        "name": "Clinical Restoration Enterprise",
        "price_usd_mo": 2999,
        "seats": 40,
        "features": [
            "Planned: sight, touch and hearing rule checks for larger teams",
            "Planned: exports for design records (formats not decided yet, not built yet)",
            "Planned: a fingerprint code on each saved result (not a regulatory compliance claim)",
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
    if method == "POST" and path == "/api/sensory/verify":
        device = str(body.get("device_name", "CortiSight-V1-256"))
        phosphenes = int(body.get("discriminable_phosphenes", 96))
        s1_charge_nc = float(body.get("charge_per_phase_nc", 16.0))

        vision = verify_v1_cortical_vision(
            device_name=device,
            discriminable_phosphenes=phosphenes,
            simultaneous_stim_channels=int(body.get("simultaneous_stim_channels", 12)),
        )
        tactile = verify_s1_tactile_icms(
            device_name=f"{device}-S1Touch",
            charge_per_phase_nc=s1_charge_nc,
            contact_to_s1_latency_ms=float(body.get("contact_to_s1_latency_ms", 18.5)),
        )
        auditory = verify_auditory_tinnitus_bci(
            device_name=f"{device}-Auditory",
            phase_lock_latency_ms=float(body.get("phase_lock_latency_ms", 4.5)),
            speech_in_noise_gain_db=float(body.get("speech_in_noise_gain_db", 6.2)),
        )
        sensory_safe = bool(vision["passed"] and tactile["passed"] and auditory["passed"])
        proj = store.create_project(tid, actor, device, "sensory-bci", "V1 Vision / S1 Tactile / Auditory", phosphenes)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurovision_sensory_suite",
            body,
            {"sensory_safe": sensory_safe, "v1_vision": vision, "s1_tactile": tactile, "auditory_bci": auditory},
        )
        store.record_usage(tid, actor, "sensory_bci_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "sensory_safe": sensory_safe,
            "v1_vision": vision,
            "s1_tactile": tactile,
            "auditory_bci": auditory,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8313, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurovision-sensory",
        product_name="NeuroVision & Sensory Restoration Suite",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8313"))
    srv = build_server(port=p)
    print(f"NeuroVision & Sensory Restoration Suite live on http://127.0.0.1:{p}/")
    srv.serve_forever()
