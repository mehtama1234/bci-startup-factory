"""Pharma CNS Clinical-Trial Biomarker & Neurotech Fleet Operator Platform (Package #78).

Inspired by Kernel (Kernel Flow + Neurotech Operators for pharma CNS trials) and CoMind.
Models FDA Biomarker Qualification Program (BQP) readiness, multi-site operator cap-fit QC,
inter-site harmonization ICC, and early Pharma CRO biomarker SaaS revenue before PMA.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def model_pharma_biomarker_program(
    platform_name: str = "OptiNeuro BioFlow",
    cns_indication: str = "major_depressive_disorder",
    trial_sites: int = 12,
    subjects_enrolled: int = 180,
    visits_per_subject: int = 6,
    fee_per_subject_visit_usd: float = 1450.0,
    operator_setup_minutes: float = 11.0,
    inter_site_harmonization_icc: float = 0.86,
    usable_recording_rate_pct: float = 93.5,
) -> Dict[str, Any]:
    """Model Pharma CNS biomarker CRO economics, operator QC, and FDA BQP readiness."""
    total_visits = int(trial_sites) * 0 + int(subjects_enrolled) * int(visits_per_subject)
    gross_contract_usd = round(total_visits * float(fee_per_subject_visit_usd), 2)
    operator_cost_per_visit = 240.0 + (float(operator_setup_minutes) * 4.5)
    gross_margin_pct = round(((float(fee_per_subject_visit_usd) - operator_cost_per_visit) / max(float(fee_per_subject_visit_usd), 1.0)) * 100.0, 1)

    violations: List[str] = []
    if float(operator_setup_minutes) > 15.0:
        violations.append(f"OPERATOR_DONNING_TOO_SLOW: {operator_setup_minutes} min > 15.0 min clinical site throughput cap.")
    if float(inter_site_harmonization_icc) < 0.80:
        violations.append(f"INTER_SITE_DRIFT: ICC={inter_site_harmonization_icc} < 0.80 FDA BQP multi-site floor.")
    if float(usable_recording_rate_pct) < 88.0:
        violations.append(f"LOW_USABLE_CAPTURES: {usable_recording_rate_pct}% < 88.0% Pharma CRO SLA.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.pharma_biomarker_program.v1",
        "platform_name": platform_name,
        "cns_indication": cns_indication,
        "trial_sites": trial_sites,
        "subjects_enrolled": subjects_enrolled,
        "total_biomarker_visits": total_visits,
        "gross_contract_value_usd": gross_contract_usd,
        "estimated_gross_margin_pct": gross_margin_pct,
        "operator_setup_minutes": operator_setup_minutes,
        "inter_site_harmonization_icc": inter_site_harmonization_icc,
        "usable_recording_rate_pct": usable_recording_rate_pct,
        "fda_bqp_stage": "Qualification Plan Ready" if passed else "Analytical Validation Remediation",
        "passed": passed,
        "verdict": "PHARMA_CRO_BIOMARKER_READY" if passed else "PHARMA_CRO_SLA_BLOCK",
        "violations": violations,
    }
