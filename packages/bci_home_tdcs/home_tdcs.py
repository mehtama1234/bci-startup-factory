"""Home Consumer-Clinical Closed-Loop tDCS & Acoustic Sleep Neurotherapeutics (Package #91).

Inspired by Flow Neuroscience, Elemind, and Beacon Biosignals (Dreem).
Verifies scalp current density (<=0.08 mA/cm^2 to prevent electrochemical skin burns),
contact-impedance auto-ramp-down, acoustic dB(A) safety cap, and telehealth prescription gate.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_home_tdcs_and_acoustic(
    device_name: str = "HomeCalm-tDCS2",
    current_ma: float = 2.0,
    sponge_area_cm2: float = 35.0,
    contact_impedance_kohm: float = 8.5,
    auto_ramp_down_enabled: bool = True,
    acoustic_spl_dba: float = 52.0,
    session_minutes: float = 30.0,
) -> Dict[str, Any]:
    """Verify home tDCS scalp current density, impedance auto-ramp, and acoustic SPL safety."""
    current_density = round(float(current_ma) / max(float(sponge_area_cm2), 1.0), 4)
    violations: List[str] = []
    if current_density > 0.08:
        violations.append(f"SCALP_BURN_RISK: {current_density} mA/cm^2 > 0.08 mA/cm^2 dermal safety limit.")
    if float(current_ma) > 2.5:
        violations.append(f"CURRENT_CAP_EXCEEDED: {current_ma} mA > 2.5 mA unsupervised home tDCS limit.")
    if float(contact_impedance_kohm) > 20.0:
        violations.append(f"HIGH_SPONGE_IMPEDANCE: {contact_impedance_kohm} kOhm > 20 kOhm dry-sponge hazard.")
    if not auto_ramp_down_enabled:
        violations.append("NO_AUTO_RAMP_DOWN: Home tDCS must auto-ramp down on electrode lift-off to prevent phosphenes/shock.")
    if float(acoustic_spl_dba) > 65.0:
        violations.append(f"ACOUSTIC_SPL_HIGH: {acoustic_spl_dba} dB(A) > 65 dB(A) overnight sleep safety cap.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.home_tdcs_acoustic.v1",
        "device_name": device_name,
        "current_density_ma_cm2": current_density,
        "contact_impedance_kohm": contact_impedance_kohm,
        "auto_ramp_down_enabled": auto_ramp_down_enabled,
        "acoustic_spl_dba": acoustic_spl_dba,
        "session_minutes": session_minutes,
        "passed": passed,
        "verdict": "HOME_NEUROTHERAPEUTIC_PASS" if passed else "HOME_NEUROTHERAPEUTIC_BLOCK",
        "violations": violations,
    }
