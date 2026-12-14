"""V1 Cortical Visual Prosthesis Phosphene Resolution & Seizure-Spread Auditor (Package #171, MCP #181).

Audits visual cortex (V1) intracortical/surface phosphene arrays for profound blindness:
  - Discriminable active phosphene count >= 60 & refresh rate >= 20 Hz
  - Simultaneous synchronous stimulation channels <= 16 & after-discharge seizure interlock active
  - Cortical thermal rise delta_T <= 1.5 C
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_v1_cortical_vision(
    device_name: str = "CortiSight-V1-256",
    discriminable_phosphenes: int = 96,
    simultaneous_stim_channels: int = 12,
    phosphene_refresh_hz: float = 25.0,
    cortical_delta_t_c: float = 1.05,
    afterdischarge_seizure_interlock: bool = True,
) -> Dict[str, Any]:
    """Verify V1 cortical vision prosthesis phosphene count, synchronous stim cap, and seizure interlock."""
    violations: List[str] = []
    if discriminable_phosphenes < 60:
        violations.append(
            f"PHOSPHENE_COUNT_LOW: Discriminable phosphenes ({discriminable_phosphenes}) < 60 functional mobility floor."
        )
    if simultaneous_stim_channels > 16:
        violations.append(
            f"SYNC_STIM_SEIZURE_RISK: Simultaneous active V1 channels ({simultaneous_stim_channels}) > 16 synchrony cap."
        )
    if phosphene_refresh_hz < 20.0:
        violations.append(
            f"FLICKER_FUSION_LOW: Phosphene refresh rate ({phosphene_refresh_hz:.1f} Hz) < 20.0 Hz visual stability floor."
        )
    if cortical_delta_t_c > 1.5:
        violations.append(
            f"V1_THERMAL_HIGH: Visual cortex thermal rise ({cortical_delta_t_c:.2f} C) > 1.50 C conservative cap."
        )
    if not afterdischarge_seizure_interlock:
        violations.append("AFTERDISCHARGE_GUARD_OFF: Missing real-time V1 after-discharge seizure cutoff interlock.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.v1_cortical_vision.v1",
        "device_name": device_name,
        "passed": passed,
        "verdict": "V1_CORTICAL_VISION_PASS" if passed else "V1_VISION_SAFETY_HOLD",
        "vision_metrics": {
            "discriminable_phosphenes": discriminable_phosphenes,
            "simultaneous_stim_channels": simultaneous_stim_channels,
            "phosphene_refresh_hz": round(phosphene_refresh_hz, 1),
            "cortical_delta_t_c": round(cortical_delta_t_c, 2),
            "afterdischarge_seizure_interlock": afterdischarge_seizure_interlock,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico V1 cortical visual prosthesis phosphene & seizure-spread verification; "
            "requires NHP visual-psychophysics studies and FDA IDE review."
        ),
    }
    payload["v1_vision_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
