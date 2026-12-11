"""Real-Time Speech BCI Phoneme-to-Voice Latency, WER & Inner-Speech Privacy Gate.

Evaluates streaming speech neuroprosthesis performance and mental privacy boundaries
(pure Python stdlib, zero PyPI deps):
  1. End-to-End Neural-to-Audio Streaming Latency <= 80.0 ms (natural turn-taking without
     delayed auditory feedback stutter).
  2. Large-Vocabulary Word Error Rate (WER) <= 15.0% clinical communication threshold.
  3. Inner-Speech Mental Privacy Boundary:
     - Requires explicit articulatory speech-attempt gating.
     - Unintended inner-thought false-trigger rate <= 0.5 events/hour.

TRUTH-IN-EVIDENCE: Analytical speech neuroprosthesis & privacy gating model;
does NOT replace clinical speech-restoration trials or FDA IDE/PMA validation.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_speech_bci_pipeline(
    device_name: str = "VoxForge Speech BCI",
    neural_to_audio_latency_ms: float = 52.0,
    vocabulary_size: int = 125000,
    word_error_rate_pct: float = 8.4,
    decoding_rate_wpm: float = 78.0,
    articulatory_intent_gate_enabled: bool = True,
    inner_speech_false_triggers_per_hr: float = 0.15,
) -> Dict[str, Any]:
    """Verify streaming speech BCI latency, WER, and inner-speech mental privacy boundary."""
    violations: List[str] = []

    if neural_to_audio_latency_ms > 80.0:
        violations.append(
            f"SPEECH_LATENCY_STUTTER_RISK: {neural_to_audio_latency_ms:.1f} ms > 80.0 ms causal voice-streaming threshold."
        )
    if word_error_rate_pct > 15.0:
        violations.append(
            f"SPEECH_WER_TOO_HIGH: {word_error_rate_pct:.1f}% > 15.0% clinical intelligibility limit."
        )
    if not articulatory_intent_gate_enabled:
        violations.append(
            "INNER_SPEECH_PRIVACY_BREACH: Articulatory speech-attempt gate is disabled (private inner thoughts could vocalize)."
        )
    if inner_speech_false_triggers_per_hr > 0.5:
        violations.append(
            f"INNER_SPEECH_FALSE_TRIGGER_HIGH: {inner_speech_false_triggers_per_hr:.2f}/hr > 0.50/hr mental privacy limit."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-speech-bci.v1",
        "device_name": device_name,
        "verdict": "PASS_SPEECH_AND_PRIVACY_SAFE" if passed else "BLOCKED_SPEECH_OR_PRIVACY_FAILURE",
        "passed": passed,
        "violations": violations,
        "streaming_performance": {
            "neural_to_audio_latency_ms": neural_to_audio_latency_ms,
            "max_latency_ms": 80.0,
            "vocabulary_size": vocabulary_size,
            "word_error_rate_pct": word_error_rate_pct,
            "max_wer_pct": 15.0,
            "decoding_rate_wpm": decoding_rate_wpm,
        },
        "mental_privacy_gate": {
            "articulatory_intent_gate_enabled": articulatory_intent_gate_enabled,
            "inner_speech_false_triggers_per_hr": inner_speech_false_triggers_per_hr,
            "max_false_triggers_per_hr": 0.5,
        },
        "truth_in_evidence": (
            "In-silico speech BCI latency, WER, and inner-speech privacy verification. "
            "Does NOT constitute clinical speech efficacy proof or FDA clearance."
        ),
    }
    payload["speech_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
