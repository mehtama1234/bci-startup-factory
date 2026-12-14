"""Standalone Product #37: NeuroSpike Sorting & Edge AI Runtime Cloud — HD Probe Spike Sorting & NFM Compiler SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_edge_ai import compile_edge_nfm_budget
from packages.bci_spike_sorting import verify_hd_probe_spike_sorting
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "edge_pro", "name": "Edge AI Pro", "price_usd_mo": 899, "seats": 10, "features": ["1,536+ Ch HD-Probe Spike Sorting & DMA Zero-Drop QA", "On-Implant 22nm FDSOI NFM Quantization & SRAM Compiler", "SHA-256 Silicon Runtime Receipts"]},
    {"id": "edge_enterprise", "name": "Silicon Runtime Enterprise", "price_usd_mo": 2999, "seats": 50, "features": ["Multi-Silicon NFM Roofline & Thermal Sign-Off", "Dedicated PostgreSQL RLS & CI/CD Compiler Gates", "21 CFR Part 11 Signed Firmware Ledger"]},
]


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/edge/compile":
        probe = str(body.get("probe_name", "NeuroPixel-384x4"))
        sorting = verify_hd_probe_spike_sorting(probe_name=probe, channel_count=int(body.get("channel_count", 1536)))
        edge = compile_edge_nfm_budget(nfm_backbone=str(body.get("nfm_backbone", "NDT3")), target_silicon=str(body.get("target_silicon", "IMPLANT_22NM_FDSOI")))
        edge_ready = bool(sorting["passed"] and edge["memory_budget"]["passed"] and edge["compute_and_power"]["passed"] and edge["accuracy_retention"]["passed"])
        proj = store.create_project(tid, actor, probe, "edge-ai-spikes", "Spike Sorting / Edge NFM", int(body.get("channel_count", 1536)))
        rec = store.record_run(tid, proj["project_id"], actor, "neurospike_edge_suite", body, {"edge_ready": edge_ready, "spike_sorting": sorting, "edge_nfm": edge})
        store.record_usage(tid, actor, "edge_ai_compile", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "edge_ready": edge_ready, "spike_sorting": sorting, "edge_nfm": edge}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8337, data_dir: Path | None = None):
    return build_standalone_product_server("neurospike-edge", "NeuroSpike Sorting & Edge AI Cloud", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8337"))
    srv = build_server(port=p)
    print(f"NeuroSpike Sorting & Edge AI Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
