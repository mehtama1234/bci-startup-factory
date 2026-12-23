"""Standalone Product #12: NeuroStim Closed-Loop (prototype).

A learning prototype that compares a few brain stimulation design numbers with
fixed example limits for mood DBS, chronic pain and child epilepsy (RNS) designs.
It is threshold comparisons only. Not FDA-cleared, not a therapy system, not for patient care.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_chronic_pain_closedloop import verify_pain_biomarker_bci
from packages.bci_pediatric_epilepsy_rns import verify_pediatric_rns_growth
from packages.bci_psych_biomarker_dbs import verify_psych_biomarker_dbs
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "neuromod_pro",
        "name": "Team (example price, not live)",
        "price_usd_mo": 899,
        "seats": 10,
        "features": [
            "Planned: mood DBS design pre-check against example limits",
            "Planned: chronic pain design pre-check against example limits",
            "Planned: child epilepsy implant design pre-check against example limits",
        ],
    },
    {
        "id": "neuromod_enterprise",
        "name": "Clinic group (example price, not live)",
        "price_usd_mo": 3299,
        "seats": 50,
        "features": [
            "Planned: reports that cover several therapies (not built yet)",
            "Planned: separate data space per team (not built yet)",
            "Planned: result fingerprints to spot later changes (not a regulatory compliance claim)",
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
    if method == "POST" and path == "/api/stim/audit":
        program = str(body.get("program_name", "NeuroStim-Adaptive-v4"))
        psych = verify_psych_biomarker_dbs(
            program_name=f"{program}-PsychDBS",
            biomarker_auc=float(body.get("biomarker_auc", 0.87)),
            daily_charge_budget_mc=float(body.get("daily_charge_budget_mc", 8.4)),
        )
        pain = verify_pain_biomarker_bci(
            system_name=f"{program}-PainLoop",
            pain_biomarker_auc=float(body.get("pain_biomarker_auc", 0.88)),
            nrs_pain_reduction_pct=float(body.get("nrs_pain_reduction_pct", 46.0)),
        )
        peds = verify_pediatric_rns_growth(
            device_name=f"{program}-PediRNS",
            patient_age_years=int(body.get("patient_age_years", 9)),
            skull_thickness_mm=float(body.get("skull_thickness_mm", 5.2)),
        )
        therapy_safe = bool(psych["passed"] and pain["passed"] and peds["passed"])
        proj = store.create_project(tid, actor, program, "closed-loop-neuromod", "DBS / Pain / Pediatric RNS", 16)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurostim_closedloop_suite",
            body,
            {"therapy_safe": therapy_safe, "psych_dbs": psych, "pain_bci": pain, "pediatric_rns": peds},
        )
        store.record_usage(tid, actor, "closedloop_stim_audit", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "therapy_safe": therapy_safe,
            "psych_dbs": psych,
            "pain_bci": pain,
            "pediatric_rns": peds,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8312, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurostim-closedloop",
        product_name="NeuroStim Closed-Loop (prototype)",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8312"))
    srv = build_server(port=p)
    print(f"NeuroStim Closed-Loop prototype running on http://127.0.0.1:{p}/")
    srv.serve_forever()
