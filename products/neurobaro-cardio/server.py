"""Standalone Product #31: NeuroBaro & Cardio-Autonomic Pacing OS — Baroreflex & Vagus Bioelectronics SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_baroreflex_pacing import verify_baroreflex_cardiac_pacing
from packages.bci_storage import SQLiteProjectStore
from packages.bci_vagus_bioelec import verify_vagus_bioelectronic_therapy
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "baro_pro", "name": "Cardio-Neuro Pro", "price_usd_mo": 899, "seats": 10, "features": ["Carotid Baroreflex Syncope & Arrhythmia Guard", "Vagus Nerve Cuff Sizing & Bradycardia Watchdog", "SHA-256 reference code per saved check (checking a code is planned, not built)"]},
    {"id": "baro_enterprise", "name": "Vascular Enterprise", "price_usd_mo": 3199, "seats": 50, "features": ["Multi-Center HF & Hypertension IDE Packs (planned, not built)", "Dedicated PostgreSQL RLS & FDA PMA Exports (planned, not built)", "21 CFR Part 11 Signed Telemetry Ledger (planned, not built)"]},
]


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/baro/verify":
        device = str(body.get("device_name", "BaroSync-CPG"))
        baro = verify_baroreflex_cardiac_pacing(device_name=device, systolic_bp_drop_mmhg=float(body.get("systolic_bp_drop_mmhg", 18.0)))
        vagus = verify_vagus_bioelectronic_therapy(device_name=f"{device}-VNS", min_heart_rate_bpm=float(body.get("min_heart_rate_bpm", 56.0)))
        cardio_safe = bool(baro["passed"] and vagus["passed"])
        proj = store.create_project(tid, actor, device, "cardio-autonomic", "Baroreflex / VNS", 4)
        rec = store.record_run(tid, proj["project_id"], actor, "neurobaro_suite", body, {"cardio_safe": cardio_safe, "baroreflex": baro, "vagus": vagus})
        store.record_usage(tid, actor, "baro_cardio_verify", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "cardio_safe": cardio_safe, "baroreflex": baro, "vagus": vagus}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8331, data_dir: Path | None = None):
    return build_standalone_product_server("neurobaro-cardio", "NeuroBaro & Cardio-Autonomic OS", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8331"))
    srv = build_server(port=p)
    print(f"NeuroBaro & Cardio-Autonomic OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
