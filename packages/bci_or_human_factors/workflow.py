"""Operating Room (OR) Neurosurgical Workflow & Sterile-Field Latency Engine (Package #124, MCP #132).

Verifies added skin-to-skin OR time, anesthesia cost impact, intraoperative impedance &
evoked-potential check speed (<=5 min), sterile-field integrity, and surgeon learning-curve
cases to proficiency. Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_or_surgical_workflow(
    procedure_name: str = "Endovascular Stentrode Deployment",
    approach: str = "endovascular",
    added_or_minutes: float = 34.0,
    intraop_impedance_check_minutes: float = 2.5,
    sterile_field_crossings: int = 0,
    surgeon_cases_to_proficiency: int = 3,
    or_cost_per_minute_usd: float = 125.0,
) -> Dict[str, Any]:
    """Verify OR neurosurgical time budget, sterile-field safety, and surgeon learning curve."""
    max_or_min = 45.0 if approach.lower() in ("endovascular", "micro_slit", "epidural") else 90.0
    added_or_cost_usd = round(float(added_or_minutes) * float(or_cost_per_minute_usd), 2)

    violations: List[str] = []
    if float(added_or_minutes) > max_or_min:
        violations.append(f"OR_TIME_OVERRUN: {added_or_minutes} min > {max_or_min} min ceiling for {approach} approach.")
    if float(intraop_impedance_check_minutes) > 5.0:
        violations.append(f"INTRAOP_CHECK_SLOW: {intraop_impedance_check_minutes} min > 5.0 min open-field verification cap.")
    if int(sterile_field_crossings) > 0:
        violations.append(f"STERILE_FIELD_BREACH: {sterile_field_crossings} unshielded sterile-boundary crossings detected.")
    if int(surgeon_cases_to_proficiency) > 6:
        violations.append(f"STEEP_LEARNING_CURVE: {surgeon_cases_to_proficiency} cases > 6 cases commercial adoption ceiling.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.or_surgical_workflow.v2",
        "procedure_name": procedure_name,
        "approach": approach,
        "added_or_minutes": added_or_minutes,
        "max_or_minutes": max_or_min,
        "added_or_cost_usd": added_or_cost_usd,
        "intraop_impedance_check_minutes": intraop_impedance_check_minutes,
        "sterile_field_crossings": sterile_field_crossings,
        "surgeon_cases_to_proficiency": surgeon_cases_to_proficiency,
        "passed": passed,
        "verdict": "OR_SURGICAL_WORKFLOW_PASS" if passed else "OR_WORKFLOW_ADOPTION_BLOCK",
        "violations": violations,
    }
