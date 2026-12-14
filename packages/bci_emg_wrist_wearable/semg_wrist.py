"""High-Density Surface EMG (sEMG) Wristband Gesture & Sweat-Drift Auditor (Package #176, MCP #186).

Audits non-invasive wrist sEMG neural interfaces (consumer XR + clinical assistive control):
  - Micro-gesture decoding accuracy >= 94.0% & gesture-to-OS latency <= 30.0 ms
  - Accuracy degradation under sweat/hydration drift <= 4.0%
  - Dry-electrode skin irritation pass (ISO 10993-10/23) & continuous battery life >= 16.0 hours
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_semg_wrist_bci(
    band_name: str = "PulseBand-sEMG-16",
    gesture_accuracy_pct: float = 96.4,
    gesture_to_os_latency_ms: float = 18.0,
    sweat_drift_acc_drop_pct: float = 2.1,
    battery_runtime_hours: float = 20.0,
    dry_electrode_skin_safe: bool = True,
) -> Dict[str, Any]:
    """Verify wrist sEMG decoding accuracy, sweat-drift resilience, skin safety, and battery life."""
    violations: List[str] = []
    if gesture_accuracy_pct < 94.0:
        violations.append(
            f"SEMG_ACC_LOW: Micro-gesture decoding accuracy ({gesture_accuracy_pct:.1f}%) < 94.0% consumer/clinical floor."
        )
    if gesture_to_os_latency_ms > 30.0:
        violations.append(
            f"SEMG_LATENCY_HIGH: Wrist-to-OS actuation latency ({gesture_to_os_latency_ms:.1f} ms) > 30.0 ms cap."
        )
    if sweat_drift_acc_drop_pct > 4.0:
        violations.append(
            f"SWEAT_DRIFT_EXCESSIVE: Accuracy drop under sweat impedance shift ({sweat_drift_acc_drop_pct:.1f}%) > 4.0%."
        )
    if battery_runtime_hours < 16.0:
        violations.append(
            f"BATTERY_LIFE_SHORT: Continuous wearable runtime ({battery_runtime_hours:.1f} h) < 16.0 h all-day target."
        )
    if not dry_electrode_skin_safe:
        violations.append("SKIN_IRRITATION_FAIL: Dry-electrode band failed ISO 10993-10/23 dermal sensitization check.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.semg_wrist_bci.v1",
        "band_name": band_name,
        "passed": passed,
        "verdict": "SEMG_WRIST_BCI_PASS" if passed else "SEMG_WEARABLE_HOLD",
        "wearable_metrics": {
            "gesture_accuracy_pct": round(gesture_accuracy_pct, 2),
            "gesture_to_os_latency_ms": round(gesture_to_os_latency_ms, 1),
            "sweat_drift_acc_drop_pct": round(sweat_drift_acc_drop_pct, 2),
            "battery_runtime_hours": round(battery_runtime_hours, 1),
            "dry_electrode_skin_safe": dry_electrode_skin_safe,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico high-density wrist sEMG robustness and ergonomics check; "
            "requires multi-user empirical wear-trials and FCC/ISO 10993 testing."
        ),
    }
    payload["semg_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
