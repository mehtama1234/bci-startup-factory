"""Standalone Product #24: NeuroChem FSCV & Opto-Gene Safety OS — Dopamine Sensing & AAV Opto/Sonogenetic SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_neurometabolic_implant import verify_neurochemical_fscv
from packages.bci_opto_gene_safety import audit_opto_sono_gene_safety
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "neurochem_pro",
        "name": "Frontier Bio Pro",
        "price_usd_mo": 999,
        "seats": 10,
        "features": [
            "Chronic FSCV Dopamine/Serotonin Biofouling & LOD Auditor",
            "Optogenetic / Sonogenetic AAV Biodistribution & NAb Gate",
            "Photothermal Irradiance & Anodic Etch Safety Verification",
        ],
    },
    {
        "id": "neurochem_enterprise",
        "name": "Translational Enterprise",
        "price_usd_mo": 3499,
        "seats": 40,
        "features": [
            "Multi-Program Gene-BCI & Neurochemical IND Packs",
            "Dedicated PostgreSQL RLS & FDA CBER/CDRH Exports",
            "21 CFR Part 11 SHA-256 Translational Safety Receipts",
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
    if method == "POST" and path == "/api/neurochem/verify":
        program = str(body.get("program_name", "DopaOpto-v2"))
        fscv = verify_neurochemical_fscv(
            sensor_name=f"{program}-FSCV",
            sensitivity_retention_90d_pct=float(body.get("sensitivity_retention_90d_pct", 78.5)),
            limit_of_detection_nm=float(body.get("limit_of_detection_nm", 12.0)),
        )
        gene = audit_opto_sono_gene_safety(
            program_name=f"{program}-AAV",
            off_target_biodistribution_pct=float(body.get("off_target_biodistribution_pct", 0.35)),
            optical_irradiance_mw_mm2=float(body.get("optical_irradiance_mw_mm2", 4.2)),
        )
        translational_safe = bool(fscv["passed"] and gene["passed"])
        proj = store.create_project(tid, actor, program, "neurochem-optogene", "FSCV / AAV Optogenetics", 16)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurochem_optogene_suite",
            body,
            {"translational_safe": translational_safe, "fscv_sensor": fscv, "opto_gene_safety": gene},
        )
        store.record_usage(tid, actor, "neurochem_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "translational_safe": translational_safe,
            "fscv_sensor": fscv,
            "opto_gene_safety": gene,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8324, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurochem-ecap",
        product_name="NeuroChem FSCV & Opto-Gene Safety OS",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8324"))
    srv = build_server(port=p)
    print(f"NeuroChem FSCV & Opto-Gene Safety OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
