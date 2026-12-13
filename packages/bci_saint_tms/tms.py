"""Precision Accelerated fMRI-Guided TMS (SAINT Protocol) Safety Engine (Package #90).

Inspired by Magnus Medical (SAINT), BrainsWay (Deep TMS), and Magstim.
Verifies Rossi/IFCN seizure-safety intensity (% resting motor threshold), fMRI-to-TMS
neuronavigation registration error (<=2.0 mm), inter-session interval, and coil temperature.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_saint_tms_protocol(
    system_name: str = "RapidNav-iTBS",
    intensity_pct_rmt: float = 90.0,
    pulses_per_session: int = 1800,
    sessions_per_day: int = 10,
    inter_session_minutes: float = 50.0,
    fmri_nav_error_mm: float = 1.2,
    coil_surface_temp_c: float = 38.5,
) -> Dict[str, Any]:
    """Verify accelerated iTBS/TMS IFCN seizure bounds, fMRI neuronavigation, and coil thermal cap."""
    daily_pulses = int(pulses_per_session) * int(sessions_per_day)
    violations: List[str] = []
    if float(intensity_pct_rmt) > 120.0:
        violations.append(f"IFCN_SEIZURE_RISK: {intensity_pct_rmt}% RMT > 120% Rossi/IFCN ceiling.")
    if float(inter_session_minutes) < 40.0 and int(sessions_per_day) >= 5:
        violations.append(f"INTER_SESSION_TOO_SHORT: {inter_session_minutes} min < 40 min accelerated iTBS refractory spacing.")
    if float(fmri_nav_error_mm) > 2.0:
        violations.append(f"NEURONAV_MISS: {fmri_nav_error_mm} mm > 2.0 mm DLPFC-sgACC functional target tolerance.")
    if float(coil_surface_temp_c) > 41.0:
        violations.append(f"COIL_THERMAL_CAP: {coil_surface_temp_c} C > 41.0 C IEC 60601-1 scalp contact limit.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.saint_tms_protocol.v1",
        "system_name": system_name,
        "intensity_pct_rmt": intensity_pct_rmt,
        "daily_pulses": daily_pulses,
        "inter_session_minutes": inter_session_minutes,
        "fmri_nav_error_mm": fmri_nav_error_mm,
        "coil_surface_temp_c": coil_surface_temp_c,
        "passed": passed,
        "verdict": "SAINT_TMS_IFCN_SAFE_PASS" if passed else "SAINT_TMS_SAFETY_BLOCK",
        "violations": violations,
    }
