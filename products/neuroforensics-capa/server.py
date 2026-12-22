"""Standalone Product #19: NeuroForensics & Post-Market CAPA — Explant SEM/EIS Forensics & FDA Part 7 Recall SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_explant_histology_forensics import audit_explant_forensics
from packages.bci_postmarket_capas import audit_qms_capa_and_recall
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "capa_pro",
        "name": "Post-Market QA Pro",
        "price_usd_mo": 799,
        "seats": 10,
        "features": [
            "Removed-implant (explant) EIS check against fixed limits (prototype)",
            "First-sort recall class and Part 806 report hint (prototype, not a legal decision)",
            "CAPA deadline tracking (planned, not built yet)",
        ],
    },
    {
        "id": "capa_enterprise",
        "name": "QMS Vigilance Enterprise",
        "price_usd_mo": 2899,
        "seats": 50,
        "features": [
            "Larger case limits (planned, not built yet)",
            "Separate database per company and FDA report exports (planned, not built yet)",
            "Signed audit records (planned, not built yet; not Part 11 validated)",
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
    if method == "POST" and path == "/api/forensics/audit":
        case_id = str(body.get("case_id", "EXPLANT-2026-009"))
        event_title = str(body.get("event_title", "BLE Telemetry Packet Drop Anomaly"))
        forensics = audit_explant_forensics(
            case_id=case_id,
            eis_impedance_drift_ratio=float(body.get("eis_impedance_drift_ratio", 1.45)),
            capa_root_cause_days=int(body.get("capa_root_cause_days", 18)),
        )
        capa = audit_qms_capa_and_recall(
            event_title=event_title,
            affected_implanted_units=int(body.get("affected_implanted_units", 120)),
            severity_level=str(body.get("severity_level", "moderate")),
            probability_of_harm=str(body.get("probability_of_harm", "low")),
            capa_age_days=int(body.get("capa_age_days", 22)),
        )
        vigilance_clear = bool(forensics["passed"] and capa["passed"])
        proj = store.create_project(tid, actor, case_id, "postmarket-qms", "21 CFR 820 / Part 7 CAPA", 1)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroforensics_capa_suite",
            body,
            {"vigilance_clear": vigilance_clear, "explant_forensics": forensics, "qms_capa": capa},
        )
        store.record_usage(tid, actor, "forensics_capa_audit", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "vigilance_clear": vigilance_clear,
            "explant_forensics": forensics,
            "qms_capa": capa,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8319, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neuroforensics-capa",
        product_name="NeuroForensics & Post-Market CAPA",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8319"))
    srv = build_server(port=p)
    print(f"NeuroForensics & Post-Market CAPA live on http://127.0.0.1:{p}/")
    srv.serve_forever()
