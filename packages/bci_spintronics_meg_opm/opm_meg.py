"""Room-Temperature Quantum OPM / Spintronic MEG Motion & Shielding Auditor (Package #155, MCP #164).

Audits wearable room-temperature OPM / TMR spintronic MEG systems:
  - Magnetic sensor noise floor <= 15.0 fT/rtHz
  - Active coil nulling residual field <= 2.0 nT under >= 30 deg free head movement
  - Cortical source SNR >= 12.0 dB & wearable helmet mass <= 1.20 kg
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_opm_spintronic_meg(
    system_name: str = "QuantWear-OPM-192",
    sensor_noise_ft_rthz: float = 9.5,
    residual_nulling_field_nt: float = 0.85,
    head_motion_tolerance_deg: float = 42.0,
    cortical_source_snr_db: float = 16.4,
    wearable_helmet_mass_kg: float = 0.78,
) -> Dict[str, Any]:
    """Verify wearable OPM/spintronic MEG sensitivity, active nulling, motion tolerance, and ergonomics."""
    violations: List[str] = []
    if sensor_noise_ft_rthz > 15.0:
        violations.append(
            f"MEG_NOISE_HIGH: Magnetic sensor floor ({sensor_noise_ft_rthz:.1f} fT/rtHz) > 15.0 fT/rtHz cortical ceiling."
        )
    if residual_nulling_field_nt > 2.0:
        violations.append(
            f"FIELD_NULLING_FAIL: Residual background field ({residual_nulling_field_nt:.2f} nT) > 2.00 nT dynamic-range cap."
        )
    if head_motion_tolerance_deg < 30.0:
        violations.append(
            f"MOTION_TOLERANCE_LOW: Free head rotation tolerance ({head_motion_tolerance_deg:.1f} deg) < 30.0 deg wearable target."
        )
    if cortical_source_snr_db < 12.0:
        violations.append(
            f"SOURCE_SNR_LOW: Cortical source-localized SNR ({cortical_source_snr_db:.1f} dB) < 12.0 dB decoding floor."
        )
    if wearable_helmet_mass_kg > 1.20:
        violations.append(
            f"HELMET_MASS_HEAVY: Wearable MEG helmet mass ({wearable_helmet_mass_kg:.2f} kg) > 1.20 kg ergonomic limit."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.opm_spintronic_meg.v1",
        "system_name": system_name,
        "passed": passed,
        "verdict": "OPM_SPINTRONIC_MEG_PASS" if passed else "MEG_SHIELDING_SENSITIVITY_HOLD",
        "metrics": {
            "sensor_noise_ft_rthz": round(sensor_noise_ft_rthz, 2),
            "residual_nulling_field_nt": round(residual_nulling_field_nt, 2),
            "head_motion_tolerance_deg": round(head_motion_tolerance_deg, 1),
            "cortical_source_snr_db": round(cortical_source_snr_db, 2),
            "wearable_helmet_mass_kg": round(wearable_helmet_mass_kg, 2),
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico wearable OPM/spintronic MEG sensitivity and active-nulling check; "
            "requires shielded-room phantom characterization and IRB human MEG validation."
        ),
    }
    payload["meg_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
