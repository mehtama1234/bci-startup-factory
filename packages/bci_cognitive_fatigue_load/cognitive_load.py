"""Closed-Loop Operator Cognitive Load, Mental Fatigue & Attention-Aware BCI Pacing Auditor (Package #166, MCP #176).

Audits sustainable multi-hour daily BCI use without user cognitive exhaustion:
  - NASA-TLX subjective cognitive workload index <= 65 / 100
  - EEG/ECoG theta-to-alpha fatigue ratio drift <= 1.35x over 4-hour session
  - Sustained 4-hour WPM/ITR endurance degradation <= 10.0%
  - Adaptive rest-prompt / auto-pause pacing active on decoder entropy spikes
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_cognitive_load_pacing(
    interface_name: str = "VoxStream-Adaptive-UI",
    nasa_tlx_score_0_100: float = 42.0,
    theta_alpha_fatigue_ratio: float = 1.12,
    endurance_4hr_perf_drop_pct: float = 5.4,
    adaptive_pacing_enabled: bool = True,
) -> Dict[str, Any]:
    """Verify sustainable multi-hour BCI cognitive workload, fatigue drift, and adaptive pacing."""
    violations: List[str] = []
    if nasa_tlx_score_0_100 > 65.0:
        violations.append(
            f"COGNITIVE_LOAD_HIGH: NASA-TLX workload ({nasa_tlx_score_0_100:.1f}/100) > 65.0 sustainable daily cap."
        )
    if theta_alpha_fatigue_ratio > 1.35:
        violations.append(
            f"NEURAL_FATIGUE_DRIFT: Theta/alpha fatigue ratio ({theta_alpha_fatigue_ratio:.2f}x) > 1.35x exhaustion limit."
        )
    if endurance_4hr_perf_drop_pct > 10.0:
        violations.append(
            f"ENDURANCE_DEGRADED: 4-hour sustained ITR/WPM drop ({endurance_4hr_perf_drop_pct:.1f}%) > 10.0% ceiling."
        )
    if not adaptive_pacing_enabled:
        violations.append("ADAPTIVE_PACING_OFF: Missing entropy-triggered rest/auto-pause guard risks user burnout.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.cognitive_load_pacing.v1",
        "interface_name": interface_name,
        "passed": passed,
        "verdict": "COGNITIVE_LOAD_PACING_PASS" if passed else "COGNITIVE_FATIGUE_HOLD",
        "ergonomics": {
            "nasa_tlx_score_0_100": round(nasa_tlx_score_0_100, 1),
            "theta_alpha_fatigue_ratio": round(theta_alpha_fatigue_ratio, 2),
            "endurance_4hr_perf_drop_pct": round(endurance_4hr_perf_drop_pct, 2),
            "adaptive_pacing_enabled": adaptive_pacing_enabled,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico BCI cognitive workload and fatigue-pacing audit; "
            "requires longitudinal human-factors usability testing with target patient cohorts."
        ),
    }
    payload["cognitive_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
