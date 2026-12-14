"""Standalone Product #5: NeuroTrial Ops — Multi-Center BCI Enrollment, CT.gov PRS & FDA 522 RWE SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_clinical_trials_gov_export import generate_ctgov_prs_pack
from packages.bci_site_enrollment_ops import simulate_multicenter_enrollment
from packages.bci_storage import SQLiteProjectStore
from packages.bci_surgical_registry_rwe import audit_postapproval_rwe_registry
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "trialops_pro",
        "name": "Trial Ops Pro",
        "price_usd_mo": 799,
        "seats": 10,
        "features": [
            "Multi-Center Site Activation & LPI Forecasting",
            "ClinicalTrials.gov PRS & FDAAA 801 Pack",
            "FDA Section 522 RWE Surveillance Audits",
        ],
    },
    {
        "id": "trialops_enterprise",
        "name": "Multi-Center Enterprise",
        "price_usd_mo": 2999,
        "seats": 50,
        "features": [
            "Unlimited Pivotal IDE & PAS Registries",
            "Dedicated PostgreSQL RLS & DSMB Exports",
            "21 CFR Part 11 Signed Audit Receipts",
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
    if method == "POST" and path == "/api/trial/orchestrate":
        trial_name = str(body.get("trial_name", "VenoLink Pivotal IDE"))
        target_n = int(body.get("target_enrollment", 40))
        sites = int(body.get("clinical_sites", 8))
        target_lpi = int(body.get("target_lpi_months", 18))

        enrollment = simulate_multicenter_enrollment(
            trial_name=trial_name,
            target_enrollment=target_n,
            clinical_sites=sites,
            target_lpi_months=target_lpi,
        )
        ctgov = generate_ctgov_prs_pack(
            study_title=f"{trial_name} Study",
            days_from_fpi_to_registration=int(body.get("days_from_fpi_to_registration", 7)),
            lay_summary_fk_grade=float(body.get("lay_summary_fk_grade", 7.8)),
        )
        rwe = audit_postapproval_rwe_registry(
            registry_name=f"{trial_name} FDA 522 Registry",
            enrolled_commercial_patients=int(body.get("enrolled_commercial_patients", 240)),
            followup_retention_5yr_pct=float(body.get("followup_retention_5yr_pct", 89.5)),
            explant_free_survival_5yr_pct=float(body.get("explant_free_survival_5yr_pct", 94.2)),
        )
        trial_ready = bool(enrollment["passed"] and ctgov["passed"] and rwe["passed"])
        proj = store.create_project(tid, actor, trial_name, "clinical-trial", "Pivotal IDE / FDA 522", sites)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurotrial_full_orchestration",
            body,
            {"trial_ready": trial_ready, "enrollment": enrollment, "ctgov_prs": ctgov, "rwe_522": rwe},
        )
        store.record_usage(tid, actor, "trialops_orchestration", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "trial_ready": trial_ready,
            "enrollment": enrollment,
            "ctgov_prs": ctgov,
            "rwe_522": rwe,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8305, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurotrial-ops",
        product_name="NeuroTrial Ops",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8305"))
    srv = build_server(port=p)
    print(f"NeuroTrial Ops live on http://127.0.0.1:{p}/")
    srv.serve_forever()
