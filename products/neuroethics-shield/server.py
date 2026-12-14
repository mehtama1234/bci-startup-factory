"""Standalone Product #10: NeuroEthics & Neurorights Shield — EU AI Act Annex III, Neurorights & Explant Escrow SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_explant_decomm import plan_explant_and_eol_escrow
from packages.bci_neurorights_gov import audit_neurorights_and_ai_act
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "ethics_pro",
        "name": "Compliance Pro",
        "price_usd_mo": 599,
        "seats": 8,
        "features": [
            "Colorado HB24-1058 & California SB 1223 Neural Privacy Audit",
            "EU AI Act High-Risk Annex III & Kill-Switch Verification",
            "Patient Explant & Firmware Continuity Escrow Calculator",
        ],
    },
    {
        "id": "ethics_enterprise",
        "name": "Global Governance Enterprise",
        "price_usd_mo": 2199,
        "seats": 40,
        "features": [
            "Multi-Product IRB & DPO Governance Dossiers",
            "Dedicated PostgreSQL RLS & Audit Exports",
            "SHA-256 Signed Neurorights Compliance Receipts",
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
    if method == "POST" and path == "/api/ethics/audit":
        product = str(body.get("product_name", "VoxStream Speech BCI"))
        patients = int(body.get("implanted_patients", 40))
        escrow_usd = float(body.get("escrow_reserve_usd", 2_400_000.0))

        neurorights = audit_neurorights_and_ai_act(
            product_name=product,
            human_override_kill_switch_ms=float(body.get("human_override_kill_switch_ms", 45.0)),
            patient_data_deletion_sla_hours=int(body.get("patient_data_deletion_sla_hours", 24)),
        )
        explant = plan_explant_and_eol_escrow(
            device_name=product,
            implanted_patients=patients,
            escrow_reserve_usd=escrow_usd,
        )
        governance_compliant = bool(neurorights["passed"] and explant["passed"])
        proj = store.create_project(tid, actor, product, "neurorights-gov", "EU AI Act / Neurorights / EOL", patients)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroethics_shield_audit",
            body,
            {"governance_compliant": governance_compliant, "neurorights_ai_act": neurorights, "explant_escrow": explant},
        )
        store.record_usage(tid, actor, "neurorights_audit", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "governance_compliant": governance_compliant,
            "neurorights_ai_act": neurorights,
            "explant_escrow": explant,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8310, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neuroethics-shield",
        product_name="NeuroEthics & Neurorights Shield",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8310"))
    srv = build_server(port=p)
    print(f"NeuroEthics & Neurorights Shield live on http://127.0.0.1:{p}/")
    srv.serve_forever()
