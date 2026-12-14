"""Shared-Autonomy BCI Wheelchair & Assistive Mobility Safety Auditor (Package #172, MCP #182).

Audits ISO 7176 shared-autonomy neural wheelchair navigation with LiDAR/cliff fail-closed override:
  - Emergency stop latency <= 250 ms (neural veto or LiDAR override)
  - Minimum obstacle clearance >= 0.35 m & cliff/stair-drop cutoff enabled
  - Indoor speed cap <= 1.2 m/s & false-start actuation rate <= 0.05 / hr
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_bci_wheelchair_safety(
    platform_name: str = "NeuroDrive-SharedAutonomy-v2",
    emergency_stop_latency_ms: float = 140.0,
    min_obstacle_clearance_m: float = 0.45,
    max_indoor_speed_m_s: float = 0.95,
    false_start_rate_per_hr: float = 0.01,
    cliff_stair_drop_cutoff: bool = True,
) -> Dict[str, Any]:
    """Verify shared-autonomy BCI wheelchair braking latency, obstacle clearance, and false-start safety."""
    violations: List[str] = []
    if emergency_stop_latency_ms > 250.0:
        violations.append(
            f"ESTOP_LATENCY_SLOW: Emergency brake latency ({emergency_stop_latency_ms:.1f} ms) > 250.0 ms ISO 7176 cap."
        )
    if min_obstacle_clearance_m < 0.35:
        violations.append(
            f"COLLISION_MARGIN_LOW: LiDAR obstacle clearance ({min_obstacle_clearance_m:.2f} m) < 0.35 m safety buffer."
        )
    if max_indoor_speed_m_s > 1.2:
        violations.append(
            f"INDOOR_SPEED_HIGH: Max indoor shared-autonomy speed ({max_indoor_speed_m_s:.2f} m/s) > 1.20 m/s limit."
        )
    if false_start_rate_per_hr > 0.05:
        violations.append(
            f"FALSE_START_UNSAFE: Unintended movement rate ({false_start_rate_per_hr:.3f}/hr) > 0.050/hr ceiling."
        )
    if not cliff_stair_drop_cutoff:
        violations.append("CLIFF_SENSOR_OFF: Downward stair/curb drop-off hardware cutoff is disabled.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.bci_wheelchair_safety.v1",
        "platform_name": platform_name,
        "passed": passed,
        "verdict": "BCI_WHEELCHAIR_SAFETY_PASS" if passed else "MOBILITY_SAFETY_HOLD",
        "mobility_metrics": {
            "emergency_stop_latency_ms": round(emergency_stop_latency_ms, 1),
            "min_obstacle_clearance_m": round(min_obstacle_clearance_m, 2),
            "max_indoor_speed_m_s": round(max_indoor_speed_m_s, 2),
            "false_start_rate_per_hr": round(false_start_rate_per_hr, 3),
            "cliff_stair_drop_cutoff": cliff_stair_drop_cutoff,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico shared-autonomy BCI wheelchair safety check; "
            "requires physical ISO 7176 obstacle-course testing and clinical human-factors validation."
        ),
    }
    payload["wheelchair_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
