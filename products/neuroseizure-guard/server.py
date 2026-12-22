"""Standalone Product #33: NeuroSeizure Closed-Loop & Paired Plasticity OS — RNS Epilepsy & Paired-VNS Rehab SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_paired_plasticity import verify_paired_stroke_plasticity
from packages.bci_seizure_closed_loop import verify_closed_loop_seizure_rns
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "seizure_pro", "name": "Epilepsy & Plasticity Pro", "price_usd_mo": 899, "seats": 10, "features": ["Closed-Loop RNS Seizure Latency & 10-Yr Longevity", "Paired-VNS Stroke Plasticity Coupling & Pinch-Force Cap", "SHA-256 Closed-Loop Neurology Receipts"]},
    {"id": "seizure_enterprise", "name": "Neurology Center Enterprise", "price_usd_mo": 3199, "seats": 50, "features": ["Multi-Center Epilepsy & Rehab Dossiers", "Dedicated PostgreSQL RLS & Regulator Export Files (planned, not built)", "Signed Telemetry Records for Regulators (planned, not built)"]},
]


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/seizure/verify":
        device = str(body.get("device_name", "NeuroShield RNS-4"))
        rns = verify_closed_loop_seizure_rns(device_name=device, detection_latency_ms=float(body.get("detection_latency_ms", 62.0)))
        plast = verify_paired_stroke_plasticity(system_name=f"{device}-Plasticity", vns_movement_pairing_ms=float(body.get("vns_movement_pairing_ms", 240.0)))
        seizure_ready = bool(rns["passed"] and plast["passed"])
        proj = store.create_project(tid, actor, device, "rns-plasticity", "Seizure RNS / Paired VNS", 8)
        rec = store.record_run(tid, proj["project_id"], actor, "neuroseizure_suite", body, {"seizure_ready": seizure_ready, "seizure_rns": rns, "paired_plasticity": plast})
        store.record_usage(tid, actor, "seizure_rns_verify", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "seizure_ready": seizure_ready, "seizure_rns": rns, "paired_plasticity": plast}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8333, data_dir: Path | None = None):
    return build_standalone_product_server("neuroseizure-guard", "NeuroSeizure & Paired Plasticity OS", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8333"))
    srv = build_server(port=p)
    print(f"NeuroSeizure & Paired Plasticity OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
