"""Standalone Product #3: NeuroVAC & Diligence Desk — Medtech VC Monte Carlo & Hospital ROI SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_clinical_reimburse_ops import model_hospital_reimburse_ops
from packages.bci_monte_carlo_risk import run_venture_monte_carlo
from packages.bci_venture_cap_table_diligence import model_bci_venture_runway
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "diligence_founder", "name": "Founder Desk", "price_usd_mo": 399, "seats": 3, "features": ["1,000-Trial Monte Carlo FIH Risk", "Hospital MS-DRG + NTAP ROI", "NIH/ARPA-H Runway Planner"]},
    {"id": "diligence_fund", "name": "VC Fund / Hospital VAC", "price_usd_mo": 1499, "seats": 20, "features": ["60-Company Neurotech Benchmarks", "Signed Boardroom IC Memos", "Multi-Deal Portfolio Diligence"]},
]


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/diligence/evaluate":
        name = str(body.get("startup_name", "VenoLink Stent-16"))
        mc = run_venture_monte_carlo(
            modality=str(body.get("modality", "endovascular")),
            available_cash_usd_m=float(body.get("available_cash_usd_m", 28.0)),
            trials=500,
        )
        coe = model_hospital_reimburse_ops(
            program_name=name,
            device_asp_usd=float(body.get("device_asp_usd", 38_000.0)),
        )
        vc = model_bci_venture_runway(
            startup_name=name,
            non_dilutive_grants_usd_m=float(body.get("non_dilutive_grants_usd_m", 7.5)),
        )
        proj = store.create_project(tid, actor, name, str(body.get("modality", "endovascular")), "VC & Hospital VAC Diligence", 16)
        rec = store.record_run(tid, proj["project_id"], actor, "diligence_eval", body, {"passed": coe["passed"] and vc["passed"], "mc": mc, "coe": coe, "vc": vc})
        store.record_usage(tid, actor, "diligence_eval", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "investable": coe["passed"] and vc["passed"], "monte_carlo": mc, "hospital_coe": coe, "venture_runway": vc}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8303, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurovac-diligence",
        product_name="NeuroVAC & Diligence Desk",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8303"))
    srv = build_server(port=p)
    print(f"NeuroVAC & Diligence Desk live on http://127.0.0.1:{p}/")
    srv.serve_forever()
