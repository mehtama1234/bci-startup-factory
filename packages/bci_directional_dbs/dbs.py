"""Directional Segmented DBS Current Steering & VTA Side-Effect Avoidance (Package #101).

Inspired by Aleva Neurotherapeutics, Boston Scientific Vercise, and Nexeon MedSystems.
Verifies Volume-of-Tissue-Activated (VTA) sweet-spot overlap (>=70%), internal-capsule
off-target spillover (<=10%), therapeutic window width (>=1.5 mA), and MICC current balance.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_directional_dbs_steering(
    device_name: str = "SteerDBS-8Seg",
    segmented_contacts: int = 8,
    target_vta_overlap_pct: float = 82.0,
    internal_capsule_spillover_pct: float = 4.5,
    therapeutic_window_ma: float = 2.4,
    micc_imbalance_pct: float = 0.3,
) -> Dict[str, Any]:
    """Verify directional segmented DBS VTA steering, side-effect avoidance, and MICC balance."""
    violations: List[str] = []
    if float(target_vta_overlap_pct) < 70.0:
        violations.append(f"LOW_TARGET_VTA: {target_vta_overlap_pct}% < 70% STN/GPi sweet-spot coverage.")
    if float(internal_capsule_spillover_pct) > 10.0:
        violations.append(f"CAPSULAR_SIDE_EFFECT_RISK: {internal_capsule_spillover_pct}% > 10% dysarthria/contraction cap.")
    if float(therapeutic_window_ma) < 1.5:
        violations.append(f"NARROW_THERAPEUTIC_WINDOW: {therapeutic_window_ma} mA < 1.5 mA clinical programming margin.")
    if float(micc_imbalance_pct) > 1.0:
        violations.append(f"MICC_IMBALANCE: {micc_imbalance_pct}% > 1.0% independent current-source charge error.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.directional_dbs_steering.v1",
        "device_name": device_name,
        "segmented_contacts": segmented_contacts,
        "target_vta_overlap_pct": target_vta_overlap_pct,
        "internal_capsule_spillover_pct": internal_capsule_spillover_pct,
        "therapeutic_window_ma": therapeutic_window_ma,
        "micc_imbalance_pct": micc_imbalance_pct,
        "passed": passed,
        "verdict": "DIRECTIONAL_DBS_VTA_PASS" if passed else "DIRECTIONAL_DBS_SPILLOVER_BLOCK",
        "violations": violations,
    }
