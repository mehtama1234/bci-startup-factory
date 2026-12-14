"""Closed-Loop Psychiatric Biomarker DBS & Affective Guardrail Auditor (Package #146, MCP #154).

Audits closed-loop adaptive DBS for Treatment-Resistant Depression (TRD) and OCD:
  - Personalized neural biomarker AUC >= 0.80 & false-positive stim rate <= 1.0 / hr
  - Daily cumulative charge budget <= 15.0 mC/day & mandatory circadian sleep lockout
  - Independent hypomania/agitation affective safety watchdog active
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_psych_biomarker_dbs(
    program_name: str = "MoodLoop-VCVS-Adaptive",
    indication: str = "treatment_resistant_depression",
    biomarker_auc: float = 0.87,
    false_positive_stims_per_hr: float = 0.35,
    daily_charge_budget_mc: float = 8.4,
    circadian_sleep_lockout_enabled: bool = True,
    hypomania_watchdog_active: bool = True,
) -> Dict[str, Any]:
    """Verify closed-loop psychiatric DBS biomarker specificity, charge cap, and affective guardrails."""
    violations: List[str] = []
    if biomarker_auc < 0.80:
        violations.append(
            f"BIOMARKER_AUC_LOW: Personalized symptom biomarker AUC ({biomarker_auc:.2f}) < 0.80 clinical floor."
        )
    if false_positive_stims_per_hr > 1.0:
        violations.append(
            f"FALSE_POS_STIM_HIGH: False-positive stimulation rate ({false_positive_stims_per_hr:.2f}/hr) > 1.00/hr hypomania risk."
        )
    if daily_charge_budget_mc > 15.0:
        violations.append(
            f"DAILY_CHARGE_CAP_EXCEEDED: Cumulative daily charge ({daily_charge_budget_mc:.1f} mC/day) > 15.0 mC/day cap."
        )
    if not circadian_sleep_lockout_enabled:
        violations.append("CIRCADIAN_LOCKOUT_OFF: Missing nighttime sleep-window stimulation lockout risks insomnia/mania.")
    if not hypomania_watchdog_active:
        violations.append("AFFECTIVE_WATCHDOG_OFF: Independent hypomania/agitation clinician-alert interlock is disabled.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.psych_biomarker_dbs.v1",
        "program_name": program_name,
        "indication": indication,
        "passed": passed,
        "verdict": "PSYCH_BIOMARKER_DBS_PASS" if passed else "PSYCH_AFFECTIVE_SAFETY_HOLD",
        "guardrails": {
            "biomarker_auc": round(biomarker_auc, 3),
            "false_positive_stims_per_hr": round(false_positive_stims_per_hr, 2),
            "daily_charge_budget_mc": round(daily_charge_budget_mc, 2),
            "circadian_sleep_lockout_enabled": circadian_sleep_lockout_enabled,
            "hypomania_watchdog_active": hypomania_watchdog_active,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico psychiatric adaptive DBS biomarker & affective safety check; "
            "requires IRB-approved clinical psychiatry oversight and FDA IDE review."
        ),
    }
    payload["psych_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
