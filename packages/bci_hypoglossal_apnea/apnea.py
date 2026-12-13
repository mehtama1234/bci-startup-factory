"""Hypoglossal Nerve (XII) Implantable Sleep-Apnea Neurostimulation (Package #99).

Inspired by Inspire Medical Systems and Nyxoah (Genio).
Verifies inspiratory-phase trigger latency (<=120 ms), Apnea-Hypopnea Index (AHI)
reduction (>=50% and residual AHI < 20), tongue fatigue duty cap, and bilateral
submental activation thermal safety.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_hypoglossal_apnea_stim(
    device_name: str = "BreatheSync-XII",
    baseline_ahi: float = 34.0,
    treated_ahi: float = 9.5,
    inspiratory_trigger_latency_ms: float = 75.0,
    tongue_duty_cycle_pct: float = 38.0,
    submental_delta_t_c: float = 0.9,
) -> Dict[str, Any]:
    """Verify hypoglossal nerve sleep-apnea neurostimulator efficacy, timing, and thermal safety."""
    ahi_reduction_pct = round(((float(baseline_ahi) - float(treated_ahi)) / max(float(baseline_ahi), 1.0)) * 100.0, 1)
    violations: List[str] = []
    if ahi_reduction_pct < 50.0 or float(treated_ahi) >= 20.0:
        violations.append(f"SHER_CRITERIA_MISS: AHI reduction {ahi_reduction_pct}% / residual {treated_ahi} (need >=50% and <20).")
    if float(inspiratory_trigger_latency_ms) > 120.0:
        violations.append(f"INSPIRATORY_LAG: {inspiratory_trigger_latency_ms} ms > 120 ms airway-patency window.")
    if float(tongue_duty_cycle_pct) > 55.0:
        violations.append(f"HYPOGLOSSAL_FATIGUE: {tongue_duty_cycle_pct}% > 55% overnight genioglossus duty cap.")
    if float(submental_delta_t_c) > 2.0:
        violations.append(f"THERMAL_LIMIT: delta_T={submental_delta_t_c} C > 2.0 C ISO 14708-3 limit.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.hypoglossal_apnea.v1",
        "device_name": device_name,
        "baseline_ahi": baseline_ahi,
        "treated_ahi": treated_ahi,
        "ahi_reduction_pct": ahi_reduction_pct,
        "inspiratory_trigger_latency_ms": inspiratory_trigger_latency_ms,
        "submental_delta_t_c": submental_delta_t_c,
        "passed": passed,
        "verdict": "HYPOGLOSSAL_APNEA_PASS" if passed else "HYPOGLOSSAL_APNEA_BLOCK",
        "violations": violations,
    }
