"""Wearable Quantum OPM-MEG (Rb-87 Vapor Cell) Safety & Performance Gate (MCP #67).

Evaluates room-temperature Optically Pumped Magnetometer (OPM-MEG) wearable helmets
(pure Python stdlib, zero PyPI deps):
  1. Active Magnetic Field Nulling Residual <= 5.0 nT (prevents SERF Rb-87 saturation).
  2. Scalp Contact Surface Temperature <= 41.0 C (IEC 60601-1 thermal insulation over 150 C vapor cell).
  3. Magnetic Sensitivity Noise Floor <= 15.0 fT/sqrt(Hz).
  4. Inter-Sensor Cross-Talk <= 3.0%.

TRUTH-IN-EVIDENCE: Analytical OPM-MEG sensor & thermal safety gate;
does NOT replace magnetically shielded room (MSR) calibration or IEC 60601-1 lab testing.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_opm_meg_wearable(
    device_name: str = "QuantumHalo OPM-64",
    channel_count: int = 64,
    residual_magnetic_field_nt: float = 1.8,
    scalp_surface_temp_c: float = 38.2,
    noise_floor_ft_rt_hz: float = 9.5,
    crosstalk_pct: float = 1.4,
) -> Dict[str, Any]:
    """Verify wearable OPM-MEG magnetic nulling, scalp thermal insulation, noise floor, and crosstalk."""
    violations: List[str] = []

    if residual_magnetic_field_nt > 5.0:
        violations.append(
            f"OPM_SERF_FIELD_SATURATION: Residual field {residual_magnetic_field_nt:.1f} nT > 5.0 nT zero-field dynamic range."
        )
    if scalp_surface_temp_c > 41.0:
        violations.append(
            f"IEC_60601_SCALP_THERMAL_BURN_RISK: Surface temp {scalp_surface_temp_c:.1f} C > 41.0 C contact limit (Rb-87 cell insulation breach)."
        )
    if noise_floor_ft_rt_hz > 15.0:
        violations.append(
            f"OPM_NOISE_FLOOR_HIGH: {noise_floor_ft_rt_hz:.1f} fT/sqrt(Hz) > 15.0 fT/sqrt(Hz) cortical SNR threshold."
        )
    if crosstalk_pct > 3.0:
        violations.append(
            f"OPM_CROSSTALK_EXCEEDED: {crosstalk_pct:.1f}% > 3.0% inter-sensor modulation crosstalk limit."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-opm-meg.v1",
        "device_name": device_name,
        "channel_count": channel_count,
        "verdict": "PASS_OPM_MEG_VERIFIED" if passed else "BLOCKED_OPM_MEG_HAZARD",
        "passed": passed,
        "violations": violations,
        "quantum_sensor_metrics": {
            "residual_magnetic_field_nt": residual_magnetic_field_nt,
            "max_residual_nt": 5.0,
            "scalp_surface_temp_c": scalp_surface_temp_c,
            "max_scalp_temp_c": 41.0,
            "noise_floor_ft_rt_hz": noise_floor_ft_rt_hz,
            "max_noise_floor_ft_rt_hz": 15.0,
            "crosstalk_pct": crosstalk_pct,
            "max_crosstalk_pct": 3.0,
        },
        "truth_in_evidence": (
            "In-silico wearable OPM-MEG magnetic nulling and IEC 60601-1 thermal verification. "
            "Does NOT replace physical magnetically shielded room testing or clinical validation."
        ),
    }
    payload["opm_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
