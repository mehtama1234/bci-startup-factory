"""Standalone Product #4: VenoLink Clinical Suite — Flagship Endovascular Stent-16 Portal & Pre-IDE Kit."""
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
from packages.bci_v33_170_milestone import score_startup_end_to_end_readiness
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "venolink_pilot", "name": "Hospital Pilot Access", "price_usd_mo": 0, "seats": 10, "features": ["Endovascular Stent-16 Digital Twin", "3T MRI & 10-Yr Fatigue Dossier", "IRB & Q-Sub Briefing Pack"]},
    {"id": "venolink_coe", "name": "Center-of-Excellence License", "price_usd_mo": 2500, "seats": 25, "features": ["Multi-Site Clinical Portal", "Automated Patient Digital Twin", "Dedicated Field Clinical Engineering"]},
]


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/venolink/verify":
        fat = verify_lead_mech_fatigue(
            assembly_name="VenoLink-Stent-16",
            peak_cyclic_strain_pct=float(body.get("peak_cyclic_strain_pct", 0.22)),
        )
        mri = verify_mri_rf_conditional(
            device_name="VenoLink-Stent-16",
            rf_tip_delta_t_c=float(body.get("rf_tip_delta_t_c", 1.15)),
        )
        e2e = score_startup_end_to_end_readiness("VenoLink Stent-16")
        proj = store.create_project(tid, actor, "VenoLink Stent-16", "endovascular", "ALS & Severe Paralysis", 16)
        rec = store.record_run(tid, proj["project_id"], actor, "venolink_verify", body, {"passed": fat["passed"] and mri["passed"], "fatigue": fat, "mri": mri, "e2e": e2e})
        store.record_usage(tid, actor, "venolink_verify", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "clinical_ready": fat["passed"] and mri["passed"] and e2e["ready"], "lead_fatigue_10yr": fat, "mri_3t_rf": mri, "e2e_readiness": e2e}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8304, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="venolink-clinical-suite",
        product_name="VenoLink Clinical Suite",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8304"))
    srv = build_server(port=p)
    print(f"VenoLink Clinical Suite live on http://127.0.0.1:{p}/")
    srv.serve_forever()
