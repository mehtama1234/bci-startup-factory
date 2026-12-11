"""Hospital Value Analysis Committee (VAC) Contribution Margin & Adoption ROI Modeler (MCP #72).

Models per-procedure hospital economics that determine whether a hospital VAC
approves purchasing a cleared BCI system (pure Python stdlib, zero PyPI deps):
  - Total Hospital Revenue = MS-DRG Base Payment + CMS NTAP Add-On (up to 65-75% of device cost)
  - Total Hospital Direct Cost = Device ASP + OR Time Cost + ICU/Ward Stay Cost
  - Net Hospital Contribution Margin = Revenue + ICU/Readmission Savings - Direct Cost
  - Fails closed (`VAC_REJECT_NEGATIVE_MARGIN`) if the hospital loses money per procedure.

TRUTH-IN-EVIDENCE: Illustrative hospital VAC reimbursement & contribution-margin model;
does NOT guarantee CMS DRG/NTAP assignment or hospital purchasing approval.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def model_hospital_vac_roi(
    device_name: str = "SpikeLink-1024",
    modality: str = "intracortical",
    device_asp_usd: float = 42000.0,
    ms_drg_reimbursement_usd: float = 34000.0,
    cms_ntap_addon_usd: float = 27300.0,
    or_hours: float = 2.2,
    or_cost_per_hour_usd: float = 3800.0,
    icu_and_readmission_savings_usd: float = 6500.0,
    annual_hospital_cases: int = 24,
) -> Dict[str, Any]:
    """Compute hospital VAC per-case contribution margin, annual profit impact, and approval verdict."""
    or_cost = round(or_hours * or_cost_per_hour_usd, 2)
    total_reimb = round(ms_drg_reimbursement_usd + cms_ntap_addon_usd, 2)
    total_direct_cost = round(device_asp_usd + or_cost, 2)
    net_margin_per_case = round(total_reimb + icu_and_readmission_savings_usd - total_direct_cost, 2)
    margin_pct = round(100.0 * net_margin_per_case / max(total_reimb, 1.0), 1)
    annual_hospital_net_usd = round(net_margin_per_case * max(annual_hospital_cases, 1), 2)

    violations: List[str] = []
    if net_margin_per_case <= 0.0:
        violations.append(
            f"VAC_NEGATIVE_CONTRIBUTION_MARGIN: Hospital loses ${abs(net_margin_per_case):,.0f}/case (lower ASP, shorten OR time, or secure NTAP)."
        )
    if or_hours > 4.5:
        violations.append(
            f"OR_THROUGHPUT_BOTTLENECK: {or_hours:.1f} hrs OR duration exceeds 4.5 hr high-volume neuro-OR target."
        )

    approved = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-hospital-vac-roi.v1",
        "device_name": device_name,
        "modality": modality.strip().lower(),
        "verdict": "VAC_APPROVAL_READY_POSITIVE_MARGIN" if approved else "VAC_REJECT_NEGATIVE_OR_BOTTLENECK",
        "vac_approved": approved,
        "violations": violations,
        "per_case_economics_usd": {
            "ms_drg_reimbursement": ms_drg_reimbursement_usd,
            "cms_ntap_addon": cms_ntap_addon_usd,
            "total_reimbursement": total_reimb,
            "device_asp": device_asp_usd,
            "or_direct_cost": or_cost,
            "icu_and_readmission_savings": icu_and_readmission_savings_usd,
            "net_hospital_contribution_margin": net_margin_per_case,
            "contribution_margin_pct": margin_pct,
        },
        "annual_hospital_impact": {
            "annual_cases": annual_hospital_cases,
            "annual_net_contribution_usd": annual_hospital_net_usd,
        },
        "truth_in_evidence": (
            "Illustrative Hospital Value Analysis Committee (VAC) reimbursement and contribution-margin model. "
            "Does NOT guarantee CMS DRG/NTAP payment rates or hospital formulary approval."
        ),
    }
    payload["vac_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
