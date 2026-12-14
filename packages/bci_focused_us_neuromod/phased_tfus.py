"""Multi-Element Phased-Array tFUS Skull-Aberration & Standing-Wave Auditor (Package #161, MCP #171).

Audits CT-guided non-invasive deep-brain transcranial focused ultrasound (tFUS) neuromodulation:
  - Residual phase aberration error <= 0.15 wavelengths & focal targeting error <= 1.5 mm
  - Standing-wave peak-to-focal pressure ratio <= 0.35 (prevents off-target skull-base heating)
  - Mechanical Index <= 1.9, I_SPTA <= 720 mW/cm^2, and inner-skull delta_T <= 2.0 C
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_phased_tfus_aberration(
    system_name: str = "SonoArray-256-tFUS",
    residual_phase_error_lambda: float = 0.08,
    focal_targeting_error_mm: float = 0.85,
    standing_wave_ratio: float = 0.18,
    mechanical_index: float = 0.95,
    ispta_mw_cm2: float = 420.0,
    inner_skull_delta_t_c: float = 1.15,
) -> Dict[str, Any]:
    """Verify phased-array tFUS skull aberration correction, standing-wave safety, and FDA acoustic limits."""
    violations: List[str] = []
    if residual_phase_error_lambda > 0.15:
        violations.append(
            f"PHASE_ABERRATION_HIGH: Residual skull phase error ({residual_phase_error_lambda:.2f} lambda) > 0.15 lambda."
        )
    if focal_targeting_error_mm > 1.5:
        violations.append(
            f"FOCAL_SHIFT_HIGH: Deep-brain focal targeting error ({focal_targeting_error_mm:.2f} mm) > 1.50 mm precision cap."
        )
    if standing_wave_ratio > 0.35:
        violations.append(
            f"STANDING_WAVE_RISK: Intracranial standing-wave ratio ({standing_wave_ratio:.2f}) > 0.35 off-target limit."
        )
    if mechanical_index > 1.9 or ispta_mw_cm2 > 720.0:
        violations.append(
            f"FDA_ACOUSTIC_LIMIT: MI ({mechanical_index:.2f} <= 1.9) or I_SPTA ({ispta_mw_cm2:.1f} <= 720 mW/cm2) exceeded."
        )
    if inner_skull_delta_t_c > 2.0:
        violations.append(
            f"SKULL_HEATING_HIGH: Inner-table cortical/skull delta_T ({inner_skull_delta_t_c:.2f} C) > 2.00 C limit."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.phased_tfus_aberration.v1",
        "system_name": system_name,
        "passed": passed,
        "verdict": "PHASED_TFUS_ABERRATION_PASS" if passed else "TFUS_ACOUSTIC_TARGETING_HOLD",
        "acoustics": {
            "residual_phase_error_lambda": round(residual_phase_error_lambda, 3),
            "focal_targeting_error_mm": round(focal_targeting_error_mm, 2),
            "standing_wave_ratio": round(standing_wave_ratio, 3),
            "mechanical_index": round(mechanical_index, 2),
            "ispta_mw_cm2": round(ispta_mw_cm2, 1),
            "inner_skull_delta_t_c": round(inner_skull_delta_t_c, 2),
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico phased-array tFUS aberration and acoustic safety verification; "
            "requires hydrophone tank skull-phantom mapping and FDA IDE clearance."
        ),
    }
    payload["tfus_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
