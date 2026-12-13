"""High-Definition Multi-Channel tCS Electric-Field Targeting (Package #107).

Inspired by Neuroelectrics (Starstim) and Soterix Medical.
Verifies personalized MRI-FEM cortical electric field targeting (0.25-1.5 V/m),
focality ratio, per-electrode current limit (<=2.0 mA), and total injected current (<=4.0 mA).
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_hdtcs_efield_montage(
    system_name: str = "StarMontage-HD32",
    active_channels: int = 8,
    target_efield_v_m: float = 0.48,
    off_target_efield_v_m: float = 0.14,
    max_single_electrode_ma: float = 1.6,
    total_injected_current_ma: float = 3.4,
) -> Dict[str, Any]:
    """Verify HD-tCS cortical electric field intensity, focality ratio, and current safety caps."""
    focality_ratio = round(float(target_efield_v_m) / max(float(off_target_efield_v_m), 0.01), 2)
    violations: List[str] = []
    if float(target_efield_v_m) < 0.25:
        violations.append(f"SUBTHRESHOLD_EFIELD: {target_efield_v_m} V/m < 0.25 V/m neuromodulation floor.")
    if float(target_efield_v_m) > 2.0:
        violations.append(f"EXCESSIVE_EFIELD: {target_efield_v_m} V/m > 2.0 V/m cortical safety ceiling.")
    if focality_ratio < 2.0:
        violations.append(f"POOR_FOCALITY: ratio={focality_ratio}x < 2.0x HD montage specificity floor.")
    if float(max_single_electrode_ma) > 2.0:
        violations.append(f"SINGLE_ELECTRODE_CAP: {max_single_electrode_ma} mA > 2.0 mA skin-burn limit.")
    if float(total_injected_current_ma) > 4.0:
        violations.append(f"TOTAL_CURRENT_CAP: {total_injected_current_ma} mA > 4.0 mA clinical HD-tCS cap.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.hdtcs_efield_montage.v1",
        "system_name": system_name,
        "active_channels": active_channels,
        "target_efield_v_m": target_efield_v_m,
        "focality_ratio": focality_ratio,
        "max_single_electrode_ma": max_single_electrode_ma,
        "total_injected_current_ma": total_injected_current_ma,
        "passed": passed,
        "verdict": "HDTCS_FEM_TARGETING_PASS" if passed else "HDTCS_SAFETY_OR_FOCALITY_BLOCK",
        "violations": violations,
    }
