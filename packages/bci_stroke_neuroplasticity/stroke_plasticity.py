"""Stroke BCI-FES / Exoskeleton Neuroplasticity Dose & FMA-UE Outcome Simulator (Package #147, MCP #155).

Models Hebbian spike-timing-dependent neuroplasticity for post-stroke motor recovery:
  - Motor-intent-to-FES/exoskeleton actuation latency <= 200 ms (Hebbian STDP contingency)
  - Intent sensitivity >= 80% & false-trigger rate <= 10% (prevents maladaptive plasticity)
  - Projected 12-week Fugl-Meyer Upper Extremity (delta FMA-UE) >= 5.25 MCID
  - Home/clinic adherence >= 80%
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def model_stroke_neuroplasticity(
    system_name: str = "NeuroRehab-FES-Exo",
    intent_to_actuation_ms: float = 125.0,
    intent_sensitivity_pct: float = 88.0,
    false_trigger_rate_pct: float = 4.5,
    sessions_per_week: int = 5,
    protocol_weeks: int = 12,
    patient_adherence_pct: float = 86.0,
) -> Dict[str, Any]:
    """Model Hebbian BCI-FES/exoskeleton neuroplasticity dose and 12-week FMA-UE MCID gain."""
    # Deterministic Hebbian contingency efficiency factor
    timing_eff = max(0.2, min(1.0, 1.0 - max(0.0, intent_to_actuation_ms - 100.0) / 300.0))
    specificity_eff = max(0.2, (intent_sensitivity_pct / 100.0) * (1.0 - false_trigger_rate_pct / 50.0))
    dose_factor = min(1.3, (sessions_per_week * protocol_weeks * (patient_adherence_pct / 100.0)) / 48.0)
    projected_delta_fma_ue = round(8.5 * timing_eff * specificity_eff * dose_factor, 2)

    violations: List[str] = []
    if intent_to_actuation_ms > 200.0:
        violations.append(
            f"HEBBIAN_WINDOW_MISSED: Intent-to-FES latency ({intent_to_actuation_ms:.1f} ms) > 200.0 ms STDP window."
        )
    if intent_sensitivity_pct < 80.0:
        violations.append(
            f"INTENT_SENSITIVITY_LOW: Motor imagery sensitivity ({intent_sensitivity_pct:.1f}%) < 80.0% floor."
        )
    if false_trigger_rate_pct > 10.0:
        violations.append(
            f"MALADAPTIVE_FALSE_TRIGGERS: False-trigger rate ({false_trigger_rate_pct:.1f}%) > 10.0% maladaptive threshold."
        )
    if patient_adherence_pct < 80.0:
        violations.append(
            f"ADHERENCE_LOW: Patient rehab adherence ({patient_adherence_pct:.1f}%) < 80.0% protocol threshold."
        )
    if projected_delta_fma_ue < 5.25:
        violations.append(
            f"FMA_UE_BELOW_MCID: Projected 12-wk FMA-UE gain ({projected_delta_fma_ue:.2f}) < 5.25 MCID clinical target."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.stroke_neuroplasticity.v1",
        "system_name": system_name,
        "passed": passed,
        "verdict": "STROKE_NEUROPLASTICITY_PASS" if passed else "STROKE_REHAB_EFFICACY_HOLD",
        "outcomes": {
            "intent_to_actuation_ms": round(intent_to_actuation_ms, 1),
            "intent_sensitivity_pct": round(intent_sensitivity_pct, 1),
            "false_trigger_rate_pct": round(false_trigger_rate_pct, 1),
            "patient_adherence_pct": round(patient_adherence_pct, 1),
            "projected_12wk_delta_fma_ue": projected_delta_fma_ue,
            "fma_ue_mcid_threshold": 5.25,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico Hebbian neuroplasticity dose-response model; "
            "requires randomized controlled clinical trial (RCT) FMA-UE endpoint validation."
        ),
    }
    payload["plasticity_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
