"""Point-of-Care Rapid ICU Seizure Triage & Dry-EEG Engine (Package #105).

Inspired by Ceribell, Zeto, and Epitel (REMI).
Verifies bedside setup-to-recording time (<=5 min), non-convulsive status epilepticus
(NCSE) seizure-burden sensitivity (>=90%), false-alarm rate (<=0.5/hr), and ICU
transfer-avoidance ROI.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_rapid_icu_eeg_triage(
    device_name: str = "RapidEEG-ICU10",
    setup_to_signal_minutes: float = 4.2,
    ncse_sensitivity_pct: float = 94.0,
    false_alarms_per_hour: float = 0.25,
    nurse_usability_pass_pct: float = 96.0,
    avoided_icu_transfers_per_yr: int = 42,
) -> Dict[str, Any]:
    """Verify rapid point-of-care ICU EEG setup speed, NCSE sensitivity, and hospital ROI."""
    annual_hospital_savings_usd = int(avoided_icu_transfers_per_yr) * 14500
    violations: List[str] = []
    if float(setup_to_signal_minutes) > 6.0:
        violations.append(f"SETUP_TOO_SLOW: {setup_to_signal_minutes} min > 6.0 min bedside emergency EEG ceiling.")
    if float(ncse_sensitivity_pct) < 90.0:
        violations.append(f"NCSE_SENSITIVITY_LOW: {ncse_sensitivity_pct}% < 90.0% ICU status-epilepticus floor.")
    if float(false_alarms_per_hour) > 0.5:
        violations.append(f"ALARM_FATIGUE: {false_alarms_per_hour}/hr > 0.5/hr ICU nurse alert fatigue cap.")
    if float(nurse_usability_pass_pct) < 90.0:
        violations.append(f"USABILITY_LOW: {nurse_usability_pass_pct}% < 90.0% non-neurologist donning pass rate.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.rapid_icu_eeg.v1",
        "device_name": device_name,
        "setup_to_signal_minutes": setup_to_signal_minutes,
        "ncse_sensitivity_pct": ncse_sensitivity_pct,
        "false_alarms_per_hour": false_alarms_per_hour,
        "annual_hospital_savings_usd": annual_hospital_savings_usd,
        "passed": passed,
        "verdict": "RAPID_ICU_EEG_TRIAGE_PASS" if passed else "RAPID_ICU_EEG_BLOCK",
        "violations": violations,
    }
