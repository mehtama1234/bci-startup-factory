"""Hebbian Neuro-Rehabilitation (Stroke/SCI) Contingent Feedback & FMA-UE MCID Verifier (MCP #73).

Verifies closed-loop motor-imagery BCI neuro-rehabilitation protocols against
Hebbian spike-timing-dependent plasticity (STDP) timing and clinical dosage bounds
(pure Python stdlib, zero PyPI deps):
  1. Contingent FES / Exoskeleton Feedback Latency <= 250.0 ms (Hebbian pairing window).
  2. Therapy Dosage: >= 3 sessions/week, >= 30 min/session, >= 6 weeks duration.
  3. Projected Fugl-Meyer Upper Extremity (FMA-UE) Gain >= 5.25 pts (clinical MCID).

TRUTH-IN-EVIDENCE: Analytical neuro-rehabilitation protocol & MCID projection model;
does NOT constitute clinical stroke/SCI efficacy proof or FDA clearance.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def design_neurorehab_protocol(
    device_name: str = "CortexFilm Rehab",
    indication: str = "chronic_stroke_upper_extremity",
    contingent_feedback_latency_ms: float = 140.0,
    sessions_per_week: int = 4,
    minutes_per_session: int = 40,
    protocol_weeks: int = 8,
    decoder_accuracy_pct: float = 82.0,
) -> Dict[str, Any]:
    """Verify Hebbian contingent feedback latency, therapy dosage, and projected FMA-UE MCID gain."""
    violations: List[str] = []

    if contingent_feedback_latency_ms > 250.0:
        violations.append(
            f"HEBBIAN_TIMING_WINDOW_MISSED: Feedback latency {contingent_feedback_latency_ms:.0f} ms > 250 ms plasticity pairing limit."
        )
    if sessions_per_week < 3 or minutes_per_session < 30 or protocol_weeks < 6:
        violations.append(
            f"SUBTHERAPEUTIC_REHAB_DOSAGE: {sessions_per_week}x/wk * {minutes_per_session}min * {protocol_weeks}wks below minimum neuroplasticity dose."
        )
    if decoder_accuracy_pct < 70.0:
        violations.append(
            f"LOW_DECODER_CONTINGENCY: {decoder_accuracy_pct:.1f}% < 70.0% minimum contingent reinforcement accuracy."
        )

    total_therapy_hours = round((sessions_per_week * minutes_per_session * protocol_weeks) / 60.0, 1)
    # Analytical FMA-UE projection scaled by dosage & contingency accuracy when timing is valid
    latency_factor = 1.0 if contingent_feedback_latency_ms <= 250.0 else 0.45
    projected_fma_ue_gain = round(
        min(12.5, (total_therapy_hours / 18.0) * (decoder_accuracy_pct / 80.0) * 6.2 * latency_factor),
        2,
    )
    meets_mcid = projected_fma_ue_gain >= 5.25
    if not meets_mcid:
        violations.append(
            f"BELOW_FMA_UE_MCID: Projected FMA-UE gain +{projected_fma_ue_gain:.2f} pts < +5.25 pts clinical MCID."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-neurorehab-protocol.v1",
        "device_name": device_name,
        "indication": indication,
        "verdict": "PASS_HEBBIAN_REHAB_CLINICAL_MCID" if passed else "BLOCKED_SUBTHERAPEUTIC_PROTOCOL",
        "passed": passed,
        "violations": violations,
        "protocol_metrics": {
            "contingent_feedback_latency_ms": contingent_feedback_latency_ms,
            "max_hebbian_latency_ms": 250.0,
            "total_therapy_hours": total_therapy_hours,
            "decoder_accuracy_pct": decoder_accuracy_pct,
            "projected_fma_ue_gain_pts": projected_fma_ue_gain,
            "fma_ue_mcid_pts": 5.25,
            "meets_mcid": meets_mcid,
        },
        "truth_in_evidence": (
            "In-silico Hebbian neuro-rehabilitation protocol and Fugl-Meyer MCID projection. "
            "Does NOT replace randomized controlled clinical rehabilitation trials."
        ),
    }
    payload["rehab_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
