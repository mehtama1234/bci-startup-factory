"""Standalone Product #30: NeuroExit, Patent Pack & EU MDR Desk — USPTO Provisional Claims, EU MDR GSPR & HIPAA SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_eu_mdr_gspr import audit_eu_mdr_gspr_and_hipaa
from packages.bci_patent_pack import generate_provisional_patent_outline
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "exit_pro",
        "name": "Founder Exit Pro",
        "price_usd_mo": 999,
        "seats": 10,
        "features": [
            "USPTO Provisional Claim Architecture & 35 U.S.C. 102 Check",
            "Patent vs. Trade-Secret Split Strategy Generator",
            "EU MDR 2017/745 Annex I GSPR & HIPAA 45 CFR 164.312 Audit",
        ],
    },
    {
        "id": "exit_enterprise",
        "name": "M&A Advisory Enterprise",
        "price_usd_mo": 3499,
        "seats": 50,
        "features": [
            "Strategic Acquirer IP & Global Compliance Data Rooms",
            "Dedicated PostgreSQL RLS & CE-Mark/EUDAMED Exports",
            "SHA-256 Signed M&A Diligence Readiness Receipts",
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
    if method == "POST" and path == "/api/exit/audit":
        startup = str(body.get("startup_name", "SpikeLink OS"))
        modality = str(body.get("modality", "intracortical"))
        patent = generate_provisional_patent_outline(
            startup_name=startup,
            modality=modality,
            public_disclosure_days_ago=int(body.get("public_disclosure_days_ago", 0)),
        )
        mdr = audit_eu_mdr_gspr_and_hipaa(
            device_name=startup,
            eu_mdr_class=str(body.get("eu_mdr_class", "Class III")),
        )
        exit_ready = bool(patent["filing_eligible"] and mdr["passed"])
        proj = store.create_project(tid, actor, startup, "ip-mdr-exit", "USPTO / EU MDR / HIPAA", 1)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroexit_ip_mdr_suite",
            body,
            {"exit_ready": exit_ready, "patent_pack": patent, "eu_mdr_hipaa": mdr},
        )
        store.record_usage(tid, actor, "exit_ip_audit", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "exit_ready": exit_ready,
            "patent_pack": patent,
            "eu_mdr_hipaa": mdr,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8330, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neuroexit-ip",
        product_name="NeuroExit, Patent Pack & EU MDR Desk",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8330"))
    srv = build_server(port=p)
    print(f"NeuroExit, Patent Pack & EU MDR Desk live on http://127.0.0.1:{p}/")
    srv.serve_forever()
