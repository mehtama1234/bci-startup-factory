"""Standalone Product #34: NeuroWellness Claims & Consumer EMG Desk — FDA Wellness Boundary & Mass-Scale sEMG SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_consumer_emg import verify_consumer_neuromotor_scale
from packages.bci_storage import SQLiteProjectStore
from packages.bci_wellness_claims import audit_wellness_vs_device_claims
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "wellness_pro", "name": "Consumer Neuro Pro", "price_usd_mo": 499, "seats": 10, "features": ["FDA General Wellness vs. SaMD Marketing Copy Screener", "100k-Unit sEMG/Dry-EEG BOM COGS & LTV/CAC Modeler", "SHA-256 Consumer Launch Compliance Receipts"]},
    {"id": "wellness_enterprise", "name": "Brand Compliance Enterprise", "price_usd_mo": 1799, "seats": 40, "features": ["Multi-SKU FTC/FDA Claim Screening Pipeline", "Dedicated PostgreSQL RLS & Legal Review Exports", "21 CFR Part 11 Marketing Audit Trail"]},
]


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/wellness/audit":
        product = str(body.get("product_name", "FocusHalo Consumer EEG"))
        copy_txt = str(body.get("marketing_copy", "Supports calm focus, mindfulness practice, and everyday relaxation habits."))
        claim_res = audit_wellness_vs_device_claims(product_name=product, marketing_copy=copy_txt)
        scale_res = verify_consumer_neuromotor_scale(product_name=product, retail_price_usd=float(body.get("retail_price_usd", 299.0)))
        launch_clear = bool(claim_res["passed"] and scale_res["passed"])
        proj = store.create_project(tid, actor, product, "consumer-wellness", "FDA Wellness / sEMG Scale", 16)
        rec = store.record_run(tid, proj["project_id"], actor, "neurowellness_suite", body, {"launch_clear": launch_clear, "wellness_claims": claim_res, "consumer_scale": scale_res})
        store.record_usage(tid, actor, "wellness_claims_audit", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "launch_clear": launch_clear, "wellness_claims": claim_res, "consumer_scale": scale_res}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8334, data_dir: Path | None = None):
    return build_standalone_product_server("neurowellness-claims", "NeuroWellness Claims & Consumer EMG Desk", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8334"))
    srv = build_server(port=p)
    print(f"NeuroWellness Claims & Consumer EMG Desk live on http://127.0.0.1:{p}/")
    srv.serve_forever()
