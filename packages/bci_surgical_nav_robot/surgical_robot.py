"""Autonomous Micro-Thread / Stereotactic Neurosurgical Robot Verifier (Package #149, MCP #157).

Verifies robotic cortical electrode insertion safety:
  - Optical-to-MRI fiducial registration RMSE <= 0.50 mm
  - Cortical pial vasculature avoidance clearance >= 0.25 mm
  - Real-time brain-pulsatility tracking latency <= 12.0 ms
  - Pial surface dimpling depth <= 0.40 mm & emergency retraction <= 50.0 ms
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_robotic_neurosurgery(
    robot_name: str = "NeuroForge-MicroThread-R3",
    registration_rmse_mm: float = 0.28,
    pial_vessel_clearance_mm: float = 0.42,
    pulsatility_tracking_latency_ms: float = 6.5,
    pial_dimpling_depth_mm: float = 0.22,
    emergency_retraction_ms: float = 24.0,
    threads_planned: int = 64,
) -> Dict[str, Any]:
    """Verify robotic micro-thread/stereotactic neurosurgical insertion safety gates."""
    violations: List[str] = []
    if registration_rmse_mm > 0.50:
        violations.append(
            f"REG_RMSE_HIGH: Optical-to-MRI registration RMSE ({registration_rmse_mm:.2f} mm) > 0.50 mm precision ceiling."
        )
    if pial_vessel_clearance_mm < 0.25:
        violations.append(
            f"VESSEL_CLEARANCE_UNSAFE: Pial vessel avoidance margin ({pial_vessel_clearance_mm:.2f} mm) < 0.25 mm hemorrhage floor."
        )
    if pulsatility_tracking_latency_ms > 12.0:
        violations.append(
            f"PULSATILITY_LAG_HIGH: Cortical motion-tracking latency ({pulsatility_tracking_latency_ms:.1f} ms) > 12.0 ms."
        )
    if pial_dimpling_depth_mm > 0.40:
        violations.append(
            f"PIAL_DIMPLING_EXCESSIVE: Insertion dimpling ({pial_dimpling_depth_mm:.2f} mm) > 0.40 mm vascular rupture limit."
        )
    if emergency_retraction_ms > 50.0:
        violations.append(
            f"E_STOP_RETRACT_SLOW: Emergency needle retraction ({emergency_retraction_ms:.1f} ms) > 50.0 ms safety interlock."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.robotic_neurosurgery.v1",
        "robot_name": robot_name,
        "threads_planned": threads_planned,
        "passed": passed,
        "verdict": "ROBOTIC_NEUROSURGERY_PASS" if passed else "SURGICAL_ROBOT_INTERLOCK_HOLD",
        "kinematics": {
            "registration_rmse_mm": round(registration_rmse_mm, 3),
            "pial_vessel_clearance_mm": round(pial_vessel_clearance_mm, 3),
            "pulsatility_tracking_latency_ms": round(pulsatility_tracking_latency_ms, 2),
            "pial_dimpling_depth_mm": round(pial_dimpling_depth_mm, 3),
            "emergency_retraction_ms": round(emergency_retraction_ms, 2),
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico neurosurgical robotics registration and vessel-clearance verification; "
            "requires phantom/cadaveric surgical validation and FDA IDE clearance."
        ),
    }
    payload["robot_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
