"""Neural Foundation Model (NFM) Registry & FDA PCCP Shadow Governance Gate."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Dict, Any, List

NFM_CATALOG: Dict[str, Dict[str, Any]] = {
    "NDT3": {
        "modality": "intracortical",
        "architecture": "Causal Neural Data Transformer (2,000+ hr pretraining)",
        "primary_task": "Motor cursor & speech kinematics decoding",
        "target_latency_ms": 15.0,
        "calibration_minutes": 3.0,
    },
    "POYO": {
        "modality": "intracortical",
        "architecture": "Perceiver-IO Spike-Time Population Transformer",
        "primary_task": "Arbitrary-array multi-session spike decoding",
        "target_latency_ms": 18.0,
        "calibration_minutes": 4.0,
    },
    "CBraMod": {
        "modality": "eeg_ecog",
        "architecture": "Criss-Cross Spatial-Temporal EEG Transformer (ICLR)",
        "primary_task": "Cross-task surface EEG / ECoG decoding",
        "target_latency_ms": 25.0,
        "calibration_minutes": 5.0,
    },
    "LaBraM": {
        "modality": "eeg",
        "architecture": "Vector-Quantized Neural Tokenizer Transformer",
        "primary_task": "Large-scale clinical EEG representation",
        "target_latency_ms": 30.0,
        "calibration_minutes": 6.0,
    },
    "NeuroFlow-FM": {
        "modality": "td_fnirs_eeg",
        "architecture": "Criss-Cross + Top-2 Sparse MoE with Trait/State Disentanglement",
        "primary_task": "Longitudinal TD-fNIRS + EEG clinical biomarkers (ICC=0.997)",
        "target_latency_ms": 45.0,
        "calibration_minutes": 2.0,
    },
}


@dataclass
class PCCPVerdict:
    verdict: str  # "promote" | "hold" | "block"
    abstain_live_actuation: bool
    model_id: str
    candidate_version: str
    drift_zscore: float
    bitrate_delta_bps: float
    latency_p95_ms: float
    safety_regressions: int
    reasons: List[str]
    digest_sha256: str
    signature_hmac: str
    issued_at: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def evaluate_pccp_decoder_update(
    model_id: str,
    candidate_version: str,
    drift_zscore: float,
    baseline_bitrate_bps: float,
    candidate_bitrate_bps: float,
    latency_p95_ms: float,
    safety_regressions: int = 0,
    max_drift_zscore: float = 2.5,
    max_latency_ms: float = 20.0,
    hmac_secret: str | None = None,
) -> PCCPVerdict:
    """Evaluate a candidate neural decoder update against FDA PCCP envelope bounds.

    Hard-blocks any safety regression or latency budget breach; triggers safe abstention
    and HITL clinical recalibration when neural drift exceeds the PCCP boundary.
    """
    bitrate_delta = round(candidate_bitrate_bps - baseline_bitrate_bps, 3)
    reasons: List[str] = []
    abstain = False
    verdict = "promote"

    if safety_regressions > 0:
        verdict = "block"
        abstain = True
        reasons.append(f"Hard block: {safety_regressions} safety regression(s) detected in shadow parity.")
    if latency_p95_ms > max_latency_ms:
        verdict = "block"
        reasons.append(f"Edge latency p95={latency_p95_ms:.1f} ms exceeds PCCP bound ({max_latency_ms:.1f} ms).")
    if drift_zscore > max_drift_zscore:
        abstain = True
        if verdict != "block":
            verdict = "hold"
        reasons.append(
            f"Neural embedding drift z={drift_zscore:.2f} exceeds PCCP auto-adaptation bound ({max_drift_zscore:.2f}); safe abstention active, route to HITL recalibration."
        )
    if bitrate_delta < -0.25 and verdict == "promote":
        verdict = "hold"
        reasons.append(f"Candidate bitrate regressed by {bitrate_delta:.2f} bps; requires neuroengineer HITL review.")

    issued_at = datetime.now(timezone.utc).isoformat()
    payload = {
        "verdict": verdict,
        "abstain_live_actuation": abstain,
        "model_id": model_id,
        "candidate_version": candidate_version,
        "drift_zscore": round(drift_zscore, 3),
        "bitrate_delta_bps": bitrate_delta,
        "latency_p95_ms": round(latency_p95_ms, 2),
        "safety_regressions": safety_regressions,
        "issued_at": issued_at,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()
    secret = (hmac_secret or os.environ.get("SF_LEDGER_HMAC_SECRET") or "neuroforge-dev-pccp-secret").encode("utf-8")
    sig = hmac.new(secret, canonical, hashlib.sha256).hexdigest()

    return PCCPVerdict(
        verdict=verdict,
        abstain_live_actuation=abstain,
        model_id=model_id,
        candidate_version=candidate_version,
        drift_zscore=round(drift_zscore, 3),
        bitrate_delta_bps=bitrate_delta,
        latency_p95_ms=round(latency_p95_ms, 2),
        safety_regressions=safety_regressions,
        reasons=reasons,
        digest_sha256=digest,
        signature_hmac=sig,
        issued_at=issued_at,
    )
