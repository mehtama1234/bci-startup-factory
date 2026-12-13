"""Closed-Loop ECAP-Guided Spinal Cord Stimulation Engine (Package #89).

Inspired by Saluda Medical (Evoke ECAP), Abbott, and Boston Scientific.
Verifies real-time Evoked Compound Action Potential (ECAP) blanking recovery (<=150 us),
postural therapeutic-window stability (>=90% time in target ECAP amplitude), and
charge-balanced interphase gap safety.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_ecap_closed_loop_scs(
    device_name: str = "EvokeShield-ECAP16",
    blanking_recovery_us: float = 110.0,
    time_in_ecap_window_pct: float = 94.2,
    postural_overshoot_pct: float = 4.5,
    charge_balance_error_pct: float = 0.4,
    closed_loop_update_hz: float = 50.0,
) -> Dict[str, Any]:
    """Verify ECAP artifact blanking, postural therapeutic-window stability, and charge balance."""
    violations: List[str] = []
    if float(blanking_recovery_us) > 150.0:
        violations.append(f"ARTIFACT_BLANKING_SLOW: {blanking_recovery_us} us > 150 us N1-P2 ECAP capture window.")
    if float(time_in_ecap_window_pct) < 90.0:
        violations.append(f"THERAPEUTIC_WINDOW_LOW: {time_in_ecap_window_pct}% < 90.0% closed-loop stability target.")
    if float(postural_overshoot_pct) > 12.0:
        violations.append(f"POSTURAL_SHOCK_RISK: {postural_overshoot_pct}% > 12.0% cough/bend overstimulation cap.")
    if float(charge_balance_error_pct) > 1.0:
        violations.append(f"DC_CHARGE_IMBALANCE: {charge_balance_error_pct}% > 1.0% electrochemical safety limit.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.ecap_closed_loop_scs.v1",
        "device_name": device_name,
        "blanking_recovery_us": blanking_recovery_us,
        "time_in_ecap_window_pct": time_in_ecap_window_pct,
        "postural_overshoot_pct": postural_overshoot_pct,
        "charge_balance_error_pct": charge_balance_error_pct,
        "closed_loop_update_hz": closed_loop_update_hz,
        "passed": passed,
        "verdict": "ECAP_CLOSED_LOOP_SCS_PASS" if passed else "ECAP_CLOSED_LOOP_BLOCK",
        "violations": violations,
    }
