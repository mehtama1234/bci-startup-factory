"""Focused Ultrasound Blood-Brain Barrier (BBB) Opening & CNS Drug Delivery (Package #93).

Inspired by Carthera (SonoCloud-9) and Insightec (Exablate Neuro).
Verifies microbubble-mediated stable cavitation Mechanical Index window (0.30-0.80 MI),
passive cavitation detector (PCD) broadband inertial-cavitation hemorrhage guard,
microbubble dose, and 24-hour BBB re-closure kinetics.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_bbb_fus_delivery(
    device_name: str = "BarrierSonix-9",
    mechanical_index_mi: float = 0.55,
    microbubble_dose_ul_kg: float = 10.0,
    pcd_broadband_emission_db: float = 1.8,
    sonication_duration_s: float = 120.0,
    expected_reclosure_hours: float = 12.0,
) -> Dict[str, Any]:
    """Verify stable cavitation BBB opening window, PCD hemorrhage guard, and re-closure safety."""
    violations: List[str] = []
    if float(mechanical_index_mi) < 0.30:
        violations.append(f"INSUFFICIENT_CAVITATION: MI={mechanical_index_mi} < 0.30 threshold for tight-junction BBB opening.")
    if float(mechanical_index_mi) > 0.80:
        violations.append(f"INERTIAL_CAVITATION_HEMORRHAGE: MI={mechanical_index_mi} > 0.80 micro-hemorrhage ceiling.")
    if float(pcd_broadband_emission_db) > 3.5:
        violations.append(f"PCD_BROADBAND_TRIP: {pcd_broadband_emission_db} dB > 3.5 dB inertial cavitation abort threshold.")
    if float(microbubble_dose_ul_kg) > 20.0:
        violations.append(f"MICROBUBBLE_OVERDOSE: {microbubble_dose_ul_kg} uL/kg > 20 uL/kg clinical Definity/SonoVue cap.")
    if float(expected_reclosure_hours) > 24.0:
        violations.append(f"PROLONGED_BBB_OPENING: {expected_reclosure_hours} hrs > 24 hr neuro-inflammation safety window.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.bbb_fus_delivery.v1",
        "device_name": device_name,
        "mechanical_index_mi": mechanical_index_mi,
        "microbubble_dose_ul_kg": microbubble_dose_ul_kg,
        "pcd_broadband_emission_db": pcd_broadband_emission_db,
        "sonication_duration_s": sonication_duration_s,
        "expected_reclosure_hours": expected_reclosure_hours,
        "cavitation_regime": "Stable Cavitation (Safe BBB Opening)" if passed else "Unsafe / Out-of-Window Cavitation",
        "passed": passed,
        "verdict": "BBB_FUS_STABLE_CAVITATION_PASS" if passed else "BBB_FUS_CAVITATION_ABORT",
        "violations": violations,
    }
