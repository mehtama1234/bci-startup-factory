"""IEC 62366-1 & FDA Human Factors Engineering (HFE) Summative Usability Gate for BCI Devices.

Evaluates home-use and clinical-OR human factors safety required by FDA CDRH Human
Factors Guidance (2016/2022) and IEC 62366-1 (pure Python stdlib, zero PyPI deps):
  1. Summative Cohort Sizing: >= 15 representative participants per distinct user group
     (Patient, Caregiver, Clinician/Surgeon) per FDA guidance.
  2. Critical Task Completion Rate >= 95.0% (donning/doffing headpiece, inductive charger
     alignment, wireless pairing, safe-mode mute).
  3. Zero Residual Safety-Critical Use Errors (e.g., unintended stimulation trigger,
     wrong-patient pairing, missed battery/thermal alarm).
  4. Emergency Cognitive Mute / Hardware Kill-Switch Actuation Time <= 2.0 seconds.

TRUTH-IN-EVIDENCE: In-silico IEC 62366-1 uFMEA and summative usability readiness gate;
does NOT replace actual IRB-exempt human factors summative testing with representative users.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_iec62366_human_factors(
    device_name: str = "SpikeLink-1024",
    modality: str = "intracortical",
    home_use_intended: bool = True,
    patients_tested_n: int = 15,
    caregivers_tested_n: int = 15,
    clinicians_tested_n: int = 15,
    critical_task_success_pct: float = 97.5,
    safety_critical_use_errors: int = 0,
    emergency_mute_time_s: float = 1.1,
    charger_misalignment_alarm_verified: bool = True,
) -> Dict[str, Any]:
    """Verify IEC 62366-1 & FDA Human Factors summative validation criteria fail-closed."""
    violations: List[str] = []

    if patients_tested_n < 15:
        violations.append(f"FDA_HF_COHORT_PATIENTS_LOW: n={patients_tested_n} < 15 minimum representative patients.")
    if home_use_intended and caregivers_tested_n < 15:
        violations.append(f"FDA_HF_COHORT_CAREGIVERS_LOW: n={caregivers_tested_n} < 15 minimum home-use caregivers.")
    if clinicians_tested_n < 15:
        violations.append(f"FDA_HF_COHORT_CLINICIANS_LOW: n={clinicians_tested_n} < 15 minimum clinicians.")
    if critical_task_success_pct < 95.0:
        violations.append(
            f"IEC_62366_CRITICAL_TASK_RATE_LOW: {critical_task_success_pct:.1f}% < 95.0% summative threshold."
        )
    if safety_critical_use_errors > 0:
        violations.append(
            f"IEC_62366_RESIDUAL_CRITICAL_USE_ERROR: {safety_critical_use_errors} safety-critical use error(s) require UI/hardware redesign & re-test."
        )
    if emergency_mute_time_s > 2.0:
        violations.append(
            f"EMERGENCY_MUTE_TOO_SLOW: {emergency_mute_time_s:.2f} s > 2.0 s maximum emergency cognitive mute latency."
        )
    if home_use_intended and not charger_misalignment_alarm_verified:
        violations.append(
            "CHARGER_THERMAL_ALARM_UNVERIFIED: Home-use inductive charger misalignment/over-temp alarm must be human-factors verified."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-iec62366-human-factors.v1",
        "standards": ["IEC 62366-1:2015+A1:2020", "FDA CDRH Human Factors Guidance", "ISO 14971 uFMEA"],
        "device_name": device_name,
        "modality": modality.strip().lower(),
        "home_use_intended": home_use_intended,
        "verdict": "PASS_IEC62366_SUMMATIVE_READY" if passed else "BLOCKED_HUMAN_FACTORS_REDESIGN_REQUIRED",
        "passed": passed,
        "violations": violations,
        "summative_cohorts": {
            "patients_n": patients_tested_n,
            "caregivers_n": caregivers_tested_n,
            "clinicians_n": clinicians_tested_n,
            "fda_min_per_group": 15,
        },
        "critical_tasks": {
            "critical_task_success_pct": critical_task_success_pct,
            "min_success_pct": 95.0,
            "safety_critical_use_errors": safety_critical_use_errors,
            "emergency_mute_time_s": emergency_mute_time_s,
            "max_mute_time_s": 2.0,
            "charger_misalignment_alarm_verified": charger_misalignment_alarm_verified,
        },
        "truth_in_evidence": (
            "In-silico IEC 62366-1 and FDA Human Factors uFMEA verification gate. "
            "Does NOT replace physical summative usability testing with representative patients, caregivers, and clinicians."
        ),
    }
    payload["hf_report_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
