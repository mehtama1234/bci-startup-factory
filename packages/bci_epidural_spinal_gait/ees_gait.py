"""Closed-Loop Cortical-to-Epidural Spinal Stimulation (EES) Gait Bridge Auditor (Package #162, MCP #172).

Audits digital brain-spine interface systems for chronic spinal cord injury (SCI) overground walking:
  - Cortical gait-intent decode to lumbar EES burst latency <= 80.0 ms
  - Bilateral stance/swing phase asymmetry <= 5.0%
  - Autonomic dysreflexia systolic BP spike interlock <= 20.0 mmHg
  - Overground 10-meter walk speed gain >= 0.15 m/s (MCID)
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_ees_gait_bridge(
    system_name: str = "SpineLink-Cortical-EES",
    decode_to_ees_latency_ms: float = 48.0,
    bilateral_phase_asymmetry_pct: float = 2.8,
    autonomic_dysreflexia_bp_rise_mmhg: float = 9.0,
    walk_10m_speed_gain_m_s: float = 0.24,
    fall_arrest_harness_interlock: bool = True,
) -> Dict[str, Any]:
    """Verify brain-spine EES gait latency, symmetry, autonomic dysreflexia interlock, and walk speed gain."""
    violations: List[str] = []
    if decode_to_ees_latency_ms > 80.0:
        violations.append(
            f"GAIT_LATENCY_HIGH: Cortical-to-EES burst latency ({decode_to_ees_latency_ms:.1f} ms) > 80.0 ms step-phase cap."
        )
    if bilateral_phase_asymmetry_pct > 5.0:
        violations.append(
            f"GAIT_ASYMMETRY_HIGH: Bilateral stance/swing asymmetry ({bilateral_phase_asymmetry_pct:.1f}%) > 5.0% stability limit."
        )
    if autonomic_dysreflexia_bp_rise_mmhg > 20.0:
        violations.append(
            f"AUTONOMIC_DYSREFLEXIA_TRIP: Systolic BP rise ({autonomic_dysreflexia_bp_rise_mmhg:.1f} mmHg) > 20.0 mmHg SCI interlock."
        )
    if walk_10m_speed_gain_m_s < 0.15:
        violations.append(
            f"WALK_GAIN_BELOW_MCID: Overground 10m walk speed gain ({walk_10m_speed_gain_m_s:.2f} m/s) < 0.15 m/s MCID."
        )
    if not fall_arrest_harness_interlock:
        violations.append("FALL_INTERLOCK_OFF: Clinical gait training lacks automatic fall-arrest stimulation cutoff.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.ees_gait_bridge.v1",
        "system_name": system_name,
        "passed": passed,
        "verdict": "EES_GAIT_BRIDGE_PASS" if passed else "EES_GAIT_SAFETY_HOLD",
        "locomotion": {
            "decode_to_ees_latency_ms": round(decode_to_ees_latency_ms, 1),
            "bilateral_phase_asymmetry_pct": round(bilateral_phase_asymmetry_pct, 2),
            "autonomic_dysreflexia_bp_rise_mmhg": round(autonomic_dysreflexia_bp_rise_mmhg, 1),
            "walk_10m_speed_gain_m_s": round(walk_10m_speed_gain_m_s, 2),
            "fall_arrest_harness_interlock": fall_arrest_harness_interlock,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico brain-spine EES gait timing and autonomic safety audit; "
            "requires IRB-approved SCI rehabilitation clinical trials and FDA IDE review."
        ),
    }
    payload["ees_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
