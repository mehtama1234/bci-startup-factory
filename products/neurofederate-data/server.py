"""Standalone Product #39: NeuroFederate prototype. Simulated multi-site (federated) training and an example enrolment-diversity check. Not an FDA tool; no real hospitals take part."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_diversity import verify_fda_depict_diversity
from packages.bci_federation import run_federated_nfm_simulation
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "fed_pro", "name": "Consortium Pro", "price_usd_mo": 799, "seats": 10, "features": ["Zero-Raw-Data DP-FedAvg Multi-Hospital Federation (planned, not built)", "Example enrolment-diversity and skin-tone check, not an FDA rule (planned, not built)", "SHA-256 Site Replication Receipts (planned, not built)"]},
    {"id": "fed_enterprise", "name": "Hospital Network Enterprise", "price_usd_mo": 2899, "seats": 50, "features": ["Multi-Institution Federated NFM Training Orchestrator (planned, not built)", "Dedicated PostgreSQL RLS & FDA DAP Exports (planned, not built)", "21 CFR Part 11 Signed Privacy Ledger (planned, not built)"]},
]


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/federate/run":
        modality = str(body.get("modality", "intracortical"))
        num_sites = int(body.get("num_sites", 4))
        fed = run_federated_nfm_simulation(modality=modality, num_sites=num_sites)
        div = verify_fda_depict_diversity(modality=modality)
        consortium_ready = bool(fed["hipaa_neurorights_preserved"] and fed["raw_neural_bytes_exported"] == 0 and div["passed"])
        proj = store.create_project(tid, actor, f"FedMesh-{num_sites}sites", "federated-diversity", "DP-FedAvg / FDA DEPICT", num_sites)
        rec = store.record_run(tid, proj["project_id"], actor, "neurofederate_suite", body, {"consortium_ready": consortium_ready, "federation": fed, "depict_diversity": div})
        store.record_usage(tid, actor, "federated_mesh_run", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "consortium_ready": consortium_ready, "federation": fed, "depict_diversity": div}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8339, data_dir: Path | None = None):
    return build_standalone_product_server("neurofederate-data", "NeuroFederate Privacy & Diversity Cloud", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8339"))
    srv = build_server(port=p)
    print(f"NeuroFederate Privacy & Diversity Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
