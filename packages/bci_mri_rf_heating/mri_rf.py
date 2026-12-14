"""1.5T / 3.0T MRI RF Lead-Tip Heating & ISO/TS 10974 MR-Conditional Auditor (Package #139, MCP #147).

Evaluates active implantable BCI MR-Conditional safety under ISO/TS 10974 & ASTM F2182/F2052/F2213:
  - RF-induced lead-tip delta_T <= 2.0 C (ISO 14708-3 / ASTM F2182) at target B1+rms & whole-body SAR
  - Magnetically induced displacement force ratio < 1.0 (ASTM F2052) & torque ratio < 1.0 (ASTM F2213)
  - Gradient-induced unintended stimulation voltage < 0.25 V & MR-Safe mode switch verified
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_mri_rf_conditional(
    device_name: str = "SpikeLink-1024",
    field_strength_tesla: float = 3.0,
    b1_plus_rms_ut: float = 2.0,
    whole_body_sar_w_kg: float = 2.0,
    rf_tip_delta_t_c: float = 1.15,
    displacement_force_ratio: float = 0.22,
    torque_ratio: float = 0.18,
    gradient_induced_voltage_v: float = 0.08,
    mri_safe_mode_verified: bool = True,
) -> Dict[str, Any]:
    """Verify ISO/TS 10974 MR-Conditional safety and emit MRI labeling block."""
    violations: List[str] = []
    if rf_tip_delta_t_c > 2.0:
        violations.append(
            f"ASTM_F2182_RF_HEATING_FAIL: Lead-tip RF heating ({rf_tip_delta_t_c:.2f} C) exceeds 2.00 C thermal ceiling."
        )
    if displacement_force_ratio >= 1.0:
        violations.append(
            f"ASTM_F2052_FORCE_FAIL: Magnetic displacement force ratio ({displacement_force_ratio:.2f}) >= 1.0x gravity."
        )
    if torque_ratio >= 1.0:
        violations.append(
            f"ASTM_F2213_TORQUE_FAIL: Magnetic torque ratio ({torque_ratio:.2f}) >= 1.0x worst-case gravity torque."
        )
    if gradient_induced_voltage_v >= 0.25:
        violations.append(
            f"ISO_10974_GRADIENT_STIM_FAIL: Gradient-induced lead voltage ({gradient_induced_voltage_v:.2f} V) >= 0.25 V."
        )
    if not mri_safe_mode_verified:
        violations.append("MRI_MODE_UNVERIFIED: Active implant lacks verified passive MRI-Safe mode switch.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.mri_rf_conditional.v1",
        "device_name": device_name,
        "field_strength_tesla": field_strength_tesla,
        "passed": passed,
        "verdict": "MR_CONDITIONAL_VERIFIED" if passed else "MR_UNSAFE_HOLD",
        "mri_labeling": {
            "status": f"MR Conditional ({field_strength_tesla:.1f}T)" if passed else "MR Unsafe",
            "max_b1_plus_rms_ut": round(b1_plus_rms_ut, 2),
            "max_whole_body_sar_w_kg": round(whole_body_sar_w_kg, 2),
            "rf_tip_delta_t_c": round(rf_tip_delta_t_c, 2),
            "displacement_force_ratio": round(displacement_force_ratio, 2),
            "torque_ratio": round(torque_ratio, 2),
            "gradient_induced_voltage_v": round(gradient_induced_voltage_v, 3),
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico ISO/TS 10974 & ASTM F2182 MR-Conditional screening calculation; "
            "requires accredited RF phantom calorimetry and Tier-3/4 electromagnetic testing prior to MRI labeling."
        ),
    }
    payload["mri_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
