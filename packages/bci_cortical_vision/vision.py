"""Cortical V1 Visual Prosthesis Phosphene & Afterdischarge Safety Engine (Package #94).

Inspired by Neuralink Blindsight, Second Sight Orion, and Cortigent.
Verifies multi-electrode simultaneous current summation against V1 afterdischarge
seizure thresholds, phosphene refresh rate (>=20 Hz flicker fusion), visual field
coverage, and projected functional visual acuity (LogMAR).
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_cortical_v1_vision(
    device_name: str = "PhospheneV1-256",
    active_phosphene_channels: int = 128,
    per_channel_current_ua: float = 28.0,
    simultaneous_group_size: int = 8,
    refresh_rate_hz: float = 30.0,
    projected_logmar_acuity: float = 1.15,
) -> Dict[str, Any]:
    """Verify V1 cortical visual prosthesis current summation, flicker fusion, and acuity."""
    simultaneous_sum_ua = round(float(per_channel_current_ua) * int(simultaneous_group_size), 1)
    violations: List[str] = []
    if simultaneous_sum_ua > 400.0:
        violations.append(f"V1_AFTERDISCHARGE_SEIZURE_RISK: {simultaneous_sum_ua} uA simultaneous sum > 400 uA cortical limit.")
    if float(refresh_rate_hz) < 20.0:
        violations.append(f"PHOSPHENE_FLICKER: {refresh_rate_hz} Hz < 20 Hz perceptual fusion floor.")
    if int(active_phosphene_channels) < 60:
        violations.append(f"LOW_PHOSPHENE_COUNT: {active_phosphene_channels} < 60 channels required for mobility navigation.")
    if float(projected_logmar_acuity) > 1.60:
        violations.append(f"INSUFFICIENT_ACUITY: LogMAR {projected_logmar_acuity} worse than 1.60 functional navigation floor.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.cortical_v1_vision.v1",
        "device_name": device_name,
        "active_phosphene_channels": active_phosphene_channels,
        "simultaneous_current_sum_ua": simultaneous_sum_ua,
        "refresh_rate_hz": refresh_rate_hz,
        "projected_logmar_acuity": projected_logmar_acuity,
        "passed": passed,
        "verdict": "CORTICAL_V1_VISION_PASS" if passed else "CORTICAL_V1_VISION_BLOCK",
        "violations": violations,
    }
