"""ClinicalTrials.gov PRS Registration, DSMB Charter & FDAAA 801 Compliance Pack (Package #163, MCP #173).

Audits 42 CFR Part 11 / FDAAA 801 clinical trial transparency for BCI IDE studies:
  - Registration filed <= 21 days from First-Patient-In (FPI)
  - Explicit primary safety & efficacy outcome measures with defined timeframes
  - Independent DSMB stopping charter & results reporting <= 12 months from Primary Completion Date
  - Patient-facing lay summary Flesch-Kincaid grade <= 9.0
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def generate_ctgov_prs_pack(
    study_title: str = "VenoLink Stent-16 Pivotal IDE Study",
    days_from_fpi_to_registration: int = 7,
    primary_safety_and_efficacy_defined: bool = True,
    dsmb_charter_independent: bool = True,
    results_reporting_months_after_pcd: int = 6,
    lay_summary_fk_grade: float = 7.8,
) -> Dict[str, Any]:
    """Generate and audit a ClinicalTrials.gov PRS registration & FDAAA 801 compliance pack."""
    violations: List[str] = []
    if days_from_fpi_to_registration > 21:
        violations.append(
            f"FDAAA_801_LATE_REG: Registration ({days_from_fpi_to_registration} d post-FPI) exceeds 21-day statutory deadline."
        )
    if not primary_safety_and_efficacy_defined:
        violations.append("PRS_OUTCOMES_INCOMPLETE: Primary safety and efficacy endpoints/timeframes are not fully specified.")
    if not dsmb_charter_independent:
        violations.append("DSMB_INDEPENDENCE_FAIL: Data Safety Monitoring Board lacks independent clinical voting majority.")
    if results_reporting_months_after_pcd > 12:
        violations.append(
            f"FDAAA_801_LATE_RESULTS: Planned results reporting ({results_reporting_months_after_pcd} mo) > 12-month statutory cap."
        )
    if lay_summary_fk_grade > 9.0:
        violations.append(
            f"LAY_SUMMARY_COMPLEX: Patient lay summary Flesch-Kincaid grade ({lay_summary_fk_grade:.1f}) > 9.0 readability ceiling."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.ctgov_prs_pack.v1",
        "study_title": study_title,
        "passed": passed,
        "verdict": "CTGOV_PRS_FDAAA801_READY" if passed else "CTGOV_COMPLIANCE_HOLD",
        "prs_fields": {
            "days_from_fpi_to_registration": days_from_fpi_to_registration,
            "primary_safety_and_efficacy_defined": primary_safety_and_efficacy_defined,
            "dsmb_charter_independent": dsmb_charter_independent,
            "results_reporting_months_after_pcd": results_reporting_months_after_pcd,
            "lay_summary_fk_grade": round(lay_summary_fk_grade, 1),
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico ClinicalTrials.gov PRS & 42 CFR Part 11 readiness verification; "
            "sponsor must submit directly via NLM PRS portal after IRB approval."
        ),
    }
    payload["prs_pack_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
