"""Standalone Product #9: NeuroReimburse & Payer OS — CMS CPT/NTAP/TCET Coding & Global Market Access SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_global_mhra_pmda_nmpa import audit_global_multiregion_trial
from packages.bci_reimbursement_coding import model_payer_coding_and_lcd
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "reimburse_pro",
        "name": "Market Access Pro",
        "price_usd_mo": 799,
        "seats": 8,
        "features": [
            "CMS CPT Cat I/III, NTAP & TCET Reimbursement Modeler",
            "Hospital MS-DRG Margin & Prior-Auth Denial Audit",
            "FDA / EU-MDR / MHRA / PMDA Global Harmonization",
        ],
    },
    {
        "id": "reimburse_enterprise",
        "name": "Payer Enterprise",
        "price_usd_mo": 2999,
        "seats": 40,
        "features": [
            "Multi-Region Commercial Launch Packs",
            "Dedicated PostgreSQL RLS & Payer Dossier Exports",
            "SHA-256 Signed Health-Economics Audit Trail",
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
    if method == "POST" and path == "/api/reimburse/model":
        device = str(body.get("device_name", "VenoLink Stent-16"))
        asp = float(body.get("device_asp_usd", 34000.0))
        drg = float(body.get("ms_drg_base_payment_usd", 42000.0))

        payer = model_payer_coding_and_lcd(
            device_name=device,
            fda_breakthrough_designated=bool(body.get("fda_breakthrough_designated", True)),
            existing_cpt_category_i=bool(body.get("existing_cpt_category_i", True)),
            device_asp_usd=asp,
            ms_drg_base_payment_usd=drg,
            prior_auth_denial_rate_pct=float(body.get("prior_auth_denial_rate_pct", 18.0)),
        )
        global_harm = audit_global_multiregion_trial(
            trial_name=f"{device} Global Access Protocol",
            regions_included=int(body.get("regions_included", 4)),
        )
        market_access_ready = bool(payer["passed"] and global_harm["passed"])
        proj = store.create_project(tid, actor, device, "market-access", "CMS NTAP / TCET / Global", 16)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroreimburse_payer_model",
            body,
            {"market_access_ready": market_access_ready, "payer_coding": payer, "global_harmonization": global_harm},
        )
        store.record_usage(tid, actor, "reimbursement_model", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "market_access_ready": market_access_ready,
            "payer_coding": payer,
            "global_harmonization": global_harm,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8309, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neuroreimburse-pro",
        product_name="NeuroReimburse & Payer OS",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8309"))
    srv = build_server(port=p)
    print(f"NeuroReimburse & Payer OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
