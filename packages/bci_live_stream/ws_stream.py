"""Real-Time Closed-Loop BCI Telemetry Frame Generator & Fail-Closed Safety Interlock.

Generates deterministic, physics-grounded closed-loop telemetry frames (pure Python
stdlib) suitable for SSE live oscilloscope streaming, edge watchdog testing, and
live fault-injection demos (impedance spike, bioheat excursion, confidence drop):
  - Evaluates every frame against ISO 14708-3 delta_T <= 2.0 C, decoder confidence >= 0.70,
    and electrode impedance <= 1500 kOhm.
  - Automatically triggers PCCP Safe Abstention (zero actuation) and hardware interlock
    latch on any frame that breaches a safety boundary.

TRUTH-IN-EVIDENCE: Synthetic physics-grounded telemetry generator for closed-loop
interlock verification; does NOT represent live human neural recordings.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Dict, List


def stream_closed_loop_telemetry(
    modality: str = "intracortical",
    frames: int = 20,
    inject_fault: str = "none",
) -> Dict[str, Any]:
    """Generate N closed-loop BCI telemetry frames with real-time fail-closed interlock evaluation."""
    mod_key = modality.strip().lower()
    fault = inject_fault.strip().lower()
    n_frames = max(1, min(int(frames), 120))

    stream_frames: List[Dict[str, Any]] = []
    interlock_trips = 0
    abstention_frames = 0

    for i in range(n_frames):
        t_ms = i * 20
        # Smooth physiological carrier + neural signal
        neural_uv = round(42.0 * math.sin(0.45 * i) + 14.0 * math.cos(1.15 * i), 2)
        impedance_kohm = round(310.0 + 18.0 * math.sin(0.2 * i), 1)
        delta_t_c = round(1.05 + 0.08 * math.sin(0.15 * i), 3)
        confidence = round(0.89 + 0.05 * math.cos(0.3 * i), 3)

        # Deterministic fault injection window (frames 8..13)
        if 8 <= i <= 13:
            if fault == "thermal_spike":
                delta_t_c = round(2.35 + 0.05 * (i - 8), 3)
            elif fault == "confidence_drop":
                confidence = round(0.42 - 0.02 * (i - 8), 3)
            elif fault == "impedance_open":
                impedance_kohm = 2450.0

        reasons: List[str] = []
        if delta_t_c > 2.0:
            reasons.append("ISO_14708_3_THERMAL_TRIP")
        if impedance_kohm > 1500.0:
            reasons.append("ELECTRODE_IMPEDANCE_OPEN")
        if confidence < 0.70:
            reasons.append("PCCP_LOW_CONFIDENCE_ABSTAIN")

        interlock_active = len(reasons) > 0
        if interlock_active:
            interlock_trips += 1
            abstention_frames += 1

        stream_frames.append(
            {
                "frame": i,
                "t_ms": t_ms,
                "neural_uv": neural_uv,
                "impedance_kohm": impedance_kohm,
                "delta_t_c": delta_t_c,
                "decoder_confidence": confidence,
                "actuation_command_enabled": not interlock_active,
                "interlock_active": interlock_active,
                "interlock_reasons": reasons,
            }
        )

    all_safe = (interlock_trips == 0) if fault == "none" else (interlock_trips >= 6)
    payload: Dict[str, Any] = {
        "schema": "neuroforge-live-telemetry.v1",
        "modality": mod_key,
        "inject_fault": fault,
        "frames_count": n_frames,
        "interlock_trips": interlock_trips,
        "abstention_frames": abstention_frames,
        "fail_closed_verified": all_safe,
        "verdict": "PASS_LIVE_INTERLOCK_VERIFIED" if all_safe else "FAIL_INTERLOCK_MISSED",
        "frames": stream_frames,
        "truth_in_evidence": (
            "Synthetic physics-grounded closed-loop telemetry stream for real-time interlock "
            "and PCCP safe-abstention verification; not live human neural recordings."
        ),
    }
    payload["stream_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
