"""Paired-VNS & Ipsilesional Cortical Stroke-Rehab Neuroplasticity (Package #100).

Inspired by MicroTransponder (Vivistim) and Neurolutions (IpsiHand).
Verifies burst-to-movement paired-plasticity coupling window (<=500 ms), exoskeleton
pinch-force safety cap (<=25 N), and Fugl-Meyer Upper Extremity (FMA-UE) responder gain.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_paired_stroke_plasticity(
    system_name: str = "PlasticityLink-Stroke",
    vns_movement_pairing_ms: float = 240.0,
    exoskeleton_max_force_n: float = 16.0,
    rehab_repetitions_per_session: int = 320,
    projected_fma_ue_gain_pts: float = 6.4,
    emergency_release_ms: float = 150.0,
) -> Dict[str, Any]:
    """Verify paired-VNS / ipsilesional BCI stroke rehabilitation timing, force, and clinical gain."""
    violations: List[str] = []
    if float(vns_movement_pairing_ms) > 500.0:
        violations.append(f"PLASTICITY_WINDOW_MISS: {vns_movement_pairing_ms} ms > 500 ms cholinergic pairing window.")
    if float(exoskeleton_max_force_n) > 25.0:
        violations.append(f"EXOSKELETON_PINCH_HAZARD: {exoskeleton_max_force_n} N > 25 N spastic-hand safety cap.")
    if int(rehab_repetitions_per_session) < 150:
        violations.append(f"LOW_DOSAGE: {rehab_repetitions_per_session} reps < 150 reps/session plasticity threshold.")
    if float(projected_fma_ue_gain_pts) < 5.0:
        violations.append(f"BELOW_MCID: +{projected_fma_ue_gain_pts} FMA-UE pts < +5.0 pt clinical responder floor.")
    if float(emergency_release_ms) > 300.0:
        violations.append(f"SLOW_RELEASE: {emergency_release_ms} ms > 300 ms mechanical hand-release limit.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.paired_stroke_plasticity.v1",
        "system_name": system_name,
        "vns_movement_pairing_ms": vns_movement_pairing_ms,
        "exoskeleton_max_force_n": exoskeleton_max_force_n,
        "rehab_repetitions_per_session": rehab_repetitions_per_session,
        "projected_fma_ue_gain_pts": projected_fma_ue_gain_pts,
        "passed": passed,
        "verdict": "PAIRED_STROKE_PLASTICITY_PASS" if passed else "PAIRED_STROKE_PLASTICITY_BLOCK",
        "violations": violations,
    }
