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
from products.fleet_hub_catalog import FLEET_SERVICES
from products.fleet_ops_cli import audit_fleet_production_readiness

FLEET_CATALOG: List[Dict[str, Any]] = [s for s in FLEET_SERVICES if s["slug"] != "fleet-hub"]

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
        fleet_ready = len(FLEET_CATALOG) >= 35 and arr_total > 0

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
