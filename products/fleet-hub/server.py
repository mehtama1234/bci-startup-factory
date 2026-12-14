"""NeuroForge Holdings — 20-Startup Standalone SaaS Fleet Command Center (Port 8300)."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server
from products.fleet_ops_cli import audit_fleet_production_readiness

FLEET_CATALOG: List[Dict[str, Any]] = [
    {"id": 1, "slug": "neuroreg-copilot", "name": "NeuroReg Copilot", "port": 8301, "category": "Regulatory", "pro_usd": 499, "ent_usd": 1999, "endpoint": "POST /api/audit/bundle"},
    {"id": 2, "slug": "signalqc-cloud", "name": "SignalQC Cloud", "port": 8302, "category": "Signals & Data", "pro_usd": 399, "ent_usd": 1499, "endpoint": "POST /api/qc/analyze"},
    {"id": 3, "slug": "neurovac-diligence", "name": "NeuroVAC & Diligence Desk", "port": 8303, "category": "Finance & Market", "pro_usd": 599, "ent_usd": 2499, "endpoint": "POST /api/diligence/evaluate"},
    {"id": 4, "slug": "venolink-clinical-suite", "name": "VenoLink Clinical Suite", "port": 8304, "category": "Clinical Devices", "pro_usd": 999, "ent_usd": 3999, "endpoint": "POST /api/venolink/verify"},
    {"id": 5, "slug": "neurotrial-ops", "name": "NeuroTrial Ops", "port": 8305, "category": "Clinical Ops", "pro_usd": 799, "ent_usd": 2999, "endpoint": "POST /api/trial/orchestrate"},
    {"id": 6, "slug": "neurosafety-bench", "name": "NeuroSafety Bench", "port": 8306, "category": "Hardware Safety", "pro_usd": 699, "ent_usd": 2499, "endpoint": "POST /api/safety/verify"},
    {"id": 7, "slug": "neurodecoder-cloud", "name": "NeuroDecoder Cloud", "port": 8307, "category": "Neural AI", "pro_usd": 899, "ent_usd": 3499, "endpoint": "POST /api/decoder/benchmark"},
    {"id": 8, "slug": "neurofab-yield", "name": "NeuroFab Yield & Supply Ops", "port": 8308, "category": "Manufacturing", "pro_usd": 999, "ent_usd": 3499, "endpoint": "POST /api/fab/release"},
    {"id": 9, "slug": "neuroreimburse-pro", "name": "NeuroReimburse & Payer OS", "port": 8309, "category": "Finance & Market", "pro_usd": 799, "ent_usd": 2999, "endpoint": "POST /api/reimburse/model"},
    {"id": 10, "slug": "neuroethics-shield", "name": "NeuroEthics & Neurorights Shield", "port": 8310, "category": "Regulatory", "pro_usd": 599, "ent_usd": 2199, "endpoint": "POST /api/ethics/audit"},
    {"id": 11, "slug": "neurosurgical-sim", "name": "NeuroSurgical Robotics & Cadaver Sim", "port": 8311, "category": "Clinical Devices", "pro_usd": 1199, "ent_usd": 3999, "endpoint": "POST /api/surgical/rehearse"},
    {"id": 12, "slug": "neurostim-closedloop", "name": "NeuroStim Closed-Loop Therapy OS", "port": 8312, "category": "Clinical Devices", "pro_usd": 899, "ent_usd": 3299, "endpoint": "POST /api/stim/audit"},
    {"id": 13, "slug": "neurovision-sensory", "name": "NeuroVision & Sensory Restoration", "port": 8313, "category": "Clinical Devices", "pro_usd": 899, "ent_usd": 2999, "endpoint": "POST /api/sensory/verify"},
    {"id": 14, "slug": "neurorehab-mobility", "name": "NeuroRehab & Mobility OS", "port": 8314, "category": "Clinical Ops", "pro_usd": 799, "ent_usd": 2799, "endpoint": "POST /api/rehab/evaluate"},
    {"id": 15, "slug": "neurosonic-noninvasive", "name": "NeuroSonic & Non-Invasive Frontier", "port": 8315, "category": "Frontier Hardware", "pro_usd": 799, "ent_usd": 2699, "endpoint": "POST /api/noninvasive/verify"},
    {"id": 16, "slug": "neurowear-wetware", "name": "NeuroWear sEMG, Optrode & Wetware", "port": 8316, "category": "Frontier Hardware", "pro_usd": 699, "ent_usd": 2499, "endpoint": "POST /api/frontier/verify"},
    {"id": 17, "slug": "neurobio-autonomic", "name": "NeuroBio Autonomic OS", "port": 8317, "category": "Clinical Devices", "pro_usd": 799, "ent_usd": 2899, "endpoint": "POST /api/autonomic/verify"},
    {"id": 18, "slug": "neuroicu-critical", "name": "NeuroICU & Home Care Desk", "port": 8318, "category": "Clinical Ops", "pro_usd": 699, "ent_usd": 2599, "endpoint": "POST /api/care/audit"},
    {"id": 19, "slug": "neuroforensics-capa", "name": "NeuroForensics & Post-Market CAPA", "port": 8319, "category": "Regulatory", "pro_usd": 799, "ent_usd": 2899, "endpoint": "POST /api/forensics/audit"},
    {"id": 20, "slug": "neuroos-interop", "name": "NeuroOS Universal Interop Hub", "port": 8320, "category": "Neural AI", "pro_usd": 599, "ent_usd": 2299, "endpoint": "POST /api/interop/certify"},
]

PRICING = [
    {
        "id": "holdings_suite_pass",
        "name": "NeuroForge All-20 Suite Pass",
        "price_usd_mo": 7999,
        "seats": 50,
        "features": [
            "Unified Access to All 20 Standalone Neurotech SaaS Products",
            "Cross-Product SSO / HS256 JWT & Consolidated Billing",
            "Holding-Company Portfolio Analytics & SHA-256 Audit Ledger",
        ],
    },
    {
        "id": "holdings_sovereign",
        "name": "Sovereign Enterprise Cluster",
        "price_usd_mo": 24999,
        "seats": 250,
        "features": [
            "Dedicated VPC / Kubernetes 20-Product Deployment",
            "PostgreSQL RLS Multi-Tenant Isolation & BAA Support",
            "21 CFR Part 11 Full-Fleet Regulatory Sign-Off Vault",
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

    if method == "GET" and path == "/api/fleet/catalog":
        return 200, {"ok": True, "fleet_count": len(FLEET_CATALOG), "products": FLEET_CATALOG}

    if method == "GET" and path == "/api/fleet/ops-audit":
        audit = audit_fleet_production_readiness()
        return 200, {"ok": True, **audit}

    if method == "POST" and path == "/api/fleet/simulate-arr":
        pro_per = max(0, int(body.get("pro_customers_per_product", 8)))
        ent_per = max(0, int(body.get("ent_customers_per_product", 2)))
        gm_pct = min(95.0, max(50.0, float(body.get("gross_margin_pct", 84.0))))
        multiple = max(1.0, float(body.get("arr_multiple", 10.0)))

        mrr_total = 0.0
        breakdown = []
        for item in FLEET_CATALOG:
            mrr = pro_per * item["pro_usd"] + ent_per * item["ent_usd"]
            mrr_total += mrr
            breakdown.append({"slug": item["slug"], "name": item["name"], "port": item["port"], "mrr_usd": mrr, "arr_usd": mrr * 12})

        arr_total = round(mrr_total * 12.0, 2)
        gross_profit_arr = round(arr_total * (gm_pct / 100.0), 2)
        implied_val = round(arr_total * multiple, 2)
        fleet_ready = len(FLEET_CATALOG) == 20 and arr_total > 0

        proj = store.create_project(tid, actor, "NeuroForge-Holdings-20", "saas-holdings", "20-Startup Portfolio ARR", 20)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "fleet_arr_simulation",
            body,
            {"fleet_ready": fleet_ready, "arr_total_usd": arr_total, "implied_valuation_usd": implied_val},
        )
        store.record_usage(tid, actor, "fleet_arr_sim", 1)
        return 200, {
            "ok": True,
            "fleet_ready": fleet_ready,
            "fleet_count": len(FLEET_CATALOG),
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "summary": {
                "pro_customers_per_product": pro_per,
                "ent_customers_per_product": ent_per,
                "total_paying_accounts": (pro_per + ent_per) * len(FLEET_CATALOG),
                "mrr_total_usd": round(mrr_total, 2),
                "arr_total_usd": arr_total,
                "gross_margin_pct": gm_pct,
                "gross_profit_arr_usd": gross_profit_arr,
                "arr_multiple": multiple,
                "implied_valuation_usd": implied_val,
            },
            "breakdown": breakdown,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8300, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="fleet-hub",
        product_name="NeuroForge Holdings 20-Startup Fleet Hub",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8300"))
    srv = build_server(port=p)
    print(f"NeuroForge Holdings 20-Startup Fleet Hub live on http://127.0.0.1:{p}/")
    srv.serve_forever()
