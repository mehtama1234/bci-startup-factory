"""Closed-Loop Slow-Wave Sleep (SO) Up-State Phase-Locking & Overnight Home-Use Safety Verifier.

Verifies real-time closed-loop acoustic / tFUS / tACS sleep modulation for memory
consolidation and glymphatic clearance (pure Python stdlib, zero PyPI deps):
  1. Up-State Phase-Locking Value (PLV >= 0.65) on 0.5-1.25 Hz cortical slow oscillations.
  2. Causal Phase-Detection Latency <= 45.0 ms (must land inside ~250 ms up-state window).
  3. Sleep Architecture Preservation:
     - Micro-arousal index <= 5.0 events/hour
     - REM sleep retention >= 90.0% of baseline
  4. Unattended 8-Hour Overnight Home-Use Thermal Cap (delta_T <= 1.0 C).

TRUTH-IN-EVIDENCE: Analytical sleep-phase-locking and overnight thermal safety gate;
does NOT replace polysomnography (PSG) clinical trials or FDA clearance.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_sleep_phase_lock(
    device_name: str = "SonoSleep Closed-Loop",
    stimulation_modality: str = "acoustic_or_tfus",
    phase_locking_value_plv: float = 0.78,
    phase_detection_latency_ms: float = 24.0,
    micro_arousals_per_hour: float = 2.1,
    rem_retention_pct: float = 96.5,
    overnight_8hr_delta_t_c: float = 0.65,
) -> Dict[str, Any]:
    """Verify closed-loop slow-wave up-state phase locking and unattended overnight safety."""
    violations: List[str] = []

    if phase_locking_value_plv < 0.65:
        violations.append(
            f"LOW_SLOW_WAVE_PLV: PLV={phase_locking_value_plv:.2f} < 0.65 minimum up-state targeting precision."
        )
    if phase_detection_latency_ms > 45.0:
        violations.append(
            f"PHASE_LATENCY_TOO_HIGH: {phase_detection_latency_ms:.1f} ms > 45.0 ms causal up-state window limit."
        )
    if micro_arousals_per_hour > 5.0:
        violations.append(
            f"SLEEP_FRAGMENTATION_AROUSALS: {micro_arousals_per_hour:.1f}/hr > 5.0/hr micro-arousal safety ceiling."
        )
    if rem_retention_pct < 90.0:
        violations.append(
            f"REM_SLEEP_SUPPRESSION: {rem_retention_pct:.1f}% < 90.0% baseline REM preservation limit."
        )
    if overnight_8hr_delta_t_c > 1.0:
        violations.append(
            f"OVERNIGHT_THERMAL_EXCEEDED: 8-hr unattended delta_T={overnight_8hr_delta_t_c:.2f} C > 1.00 C home-sleep limit."
        )

    passed = len(violations) == 0
    # Illustrative slow-wave power enhancement estimate when properly phase-locked
    projected_sws_boost_pct = round(18.0 * phase_locking_value_plv, 1) if passed else 0.0

    payload: Dict[str, Any] = {
        "schema": "neuroforge-sleep-phase-lock.v1",
        "device_name": device_name,
        "stimulation_modality": stimulation_modality,
        "verdict": "PASS_SLEEP_PHASE_LOCK_SAFE" if passed else "BLOCKED_SLEEP_DISRUPTION_RISK",
        "passed": passed,
        "violations": violations,
        "phase_locking_gate": {
            "passed": (phase_locking_value_plv >= 0.65) and (phase_detection_latency_ms <= 45.0),
            "phase_locking_value_plv": phase_locking_value_plv,
            "min_plv": 0.65,
            "phase_detection_latency_ms": phase_detection_latency_ms,
            "max_latency_ms": 45.0,
            "projected_sws_power_boost_pct": projected_sws_boost_pct,
        },
        "sleep_architecture_gate": {
            "passed": (micro_arousals_per_hour <= 5.0) and (rem_retention_pct >= 90.0),
            "micro_arousals_per_hour": micro_arousals_per_hour,
            "max_arousals_per_hour": 5.0,
            "rem_retention_pct": rem_retention_pct,
            "min_rem_retention_pct": 90.0,
        },
        "overnight_thermal_gate": {
            "passed": overnight_8hr_delta_t_c <= 1.0,
            "overnight_8hr_delta_t_c": overnight_8hr_delta_t_c,
            "max_overnight_delta_t_c": 1.0,
        },
        "truth_in_evidence": (
            "In-silico slow-wave sleep phase-locking and overnight thermal safety verification. "
            "Does NOT replace clinical polysomnography (PSG) trials or medical efficacy claims."
        ),
    }
    payload["sleep_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
