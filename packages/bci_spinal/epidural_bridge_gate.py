"""Brain-Spine Interface (BSI) Cortical-to-Epidural Motor Bridge Safety Gate (MCP #68).

Evaluates closed-loop cortical-to-spinal epidural stimulation restoring gait/motor
function after spinal cord injury (pure Python stdlib, zero PyPI deps):
  1. Cortical-to-Epidural Gait-Phase Latency <= 100.0 ms.
  2. Charge-Balanced Spinal Macro-Electrode Charge Density <= 30.0 uC/cm^2.
  3. Autonomic Dysreflexia (AD) Watchdog for T6+ SCI:
     - Must halt epidural stimulation immediately if systolic BP >= 160 mmHg or
       rises > 20 mmHg above baseline.

TRUTH-IN-EVIDENCE: In-silico Brain-Spine Interface safety and hemodynamic watchdog gate;
does NOT replace clinical SCI rehabilitation trials or FDA IDE/PMA clearance.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_brain_spine_bridge(
    device_name: str = "SpineBridge BSI",
    cortical_to_epidural_latency_ms: float = 64.0,
    spinal_charge_density_uc_cm2: float = 14.5,
    baseline_systolic_bp_mmhg: float = 112.0,
    current_systolic_bp_mmhg: float = 118.0,
    ad_watchdog_enabled: bool = True,
) -> Dict[str, Any]:
    """Verify Brain-Spine Interface gait latency, spinal charge density, and autonomic dysreflexia safety."""
    violations: List[str] = []
    bp_delta = current_systolic_bp_mmhg - baseline_systolic_bp_mmhg
    ad_event_detected = (current_systolic_bp_mmhg >= 160.0) or (bp_delta > 20.0)

    if cortical_to_epidural_latency_ms > 100.0:
        violations.append(
            f"GAIT_PHASE_LATENCY_EXCEEDED: {cortical_to_epidural_latency_ms:.1f} ms > 100.0 ms swing/stance sync limit."
        )
    if spinal_charge_density_uc_cm2 > 30.0:
        violations.append(
            f"SPINAL_CHARGE_DENSITY_EXCEEDED: {spinal_charge_density_uc_cm2:.1f} uC/cm^2 > 30.0 uC/cm^2 epidural safety ceiling."
        )
    if not ad_watchdog_enabled:
        violations.append(
            "AUTONOMIC_DYSREFLEXIA_WATCHDOG_DISABLED: T6+ SCI epidural stimulation requires active systolic BP watchdog."
        )
    if ad_event_detected:
        violations.append(
            f"AUTONOMIC_DYSREFLEXIA_HALT: Systolic BP {current_systolic_bp_mmhg:.0f} mmHg (+{bp_delta:.0f} mmHg over baseline) — epidural stimulation HALTED."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-brain-spine-bridge.v1",
        "device_name": device_name,
        "verdict": "PASS_BSI_STIM_SAFE" if passed else "BLOCKED_BSI_SAFETY_HALT",
        "passed": passed,
        "epidural_stim_permitted": passed,
        "autonomic_dysreflexia_event": ad_event_detected,
        "violations": violations,
        "metrics": {
            "cortical_to_epidural_latency_ms": cortical_to_epidural_latency_ms,
            "max_latency_ms": 100.0,
            "spinal_charge_density_uc_cm2": spinal_charge_density_uc_cm2,
            "max_charge_density_uc_cm2": 30.0,
            "baseline_systolic_bp_mmhg": baseline_systolic_bp_mmhg,
            "current_systolic_bp_mmhg": current_systolic_bp_mmhg,
            "systolic_bp_delta_mmhg": round(bp_delta, 1),
            "ad_watchdog_enabled": ad_watchdog_enabled,
        },
        "truth_in_evidence": (
            "In-silico Brain-Spine Interface timing, charge density, and autonomic dysreflexia watchdog model. "
            "Does NOT replace clinical SCI trials or medical supervision."
        ),
    }
    payload["bsi_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
