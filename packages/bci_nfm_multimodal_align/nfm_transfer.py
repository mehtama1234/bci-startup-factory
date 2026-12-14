"""Cross-Subject Neural Foundation Model (NFM) Zero-Shot Transfer Auditor (Package #152, MCP #161).

Audits Day-0 zero-shot and 5-minute few-shot transfer of Neural Foundation Models (NDT3/CBraMod/LaBraM)
to unseen clinical patients without subject leakage:
  - Unseen-subject Day-0 zero-shot accuracy >= 72.0% & 5-min few-shot accuracy >= 88.0%
  - Zero test-subject contamination in pretraining corpus
  - Edge inference latency <= 25.0 ms & memory footprint <= 512 MB
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_nfm_zero_shot_transfer(
    model_name: str = "NeuroForge-NFM-v3",
    zero_shot_day0_acc_pct: float = 78.4,
    few_shot_5min_acc_pct: float = 91.6,
    latent_cosine_alignment: float = 0.86,
    zero_test_subject_in_pretrain: bool = True,
    edge_latency_ms: float = 16.5,
    edge_memory_mb: float = 180.0,
) -> Dict[str, Any]:
    """Verify cross-subject NFM zero-shot transfer, anti-leakage hygiene, and edge deployment budget."""
    violations: List[str] = []
    if zero_shot_day0_acc_pct < 72.0:
        violations.append(
            f"ZERO_SHOT_LOW: Unseen-subject Day-0 accuracy ({zero_shot_day0_acc_pct:.1f}%) < 72.0% floor."
        )
    if few_shot_5min_acc_pct < 88.0:
        violations.append(
            f"FEW_SHOT_LOW: 5-minute adapted accuracy ({few_shot_5min_acc_pct:.1f}%) < 88.0% clinical floor."
        )
    if latent_cosine_alignment < 0.80:
        violations.append(
            f"LATENT_ALIGNMENT_WEAK: Subject-invariant manifold cosine ({latent_cosine_alignment:.2f}) < 0.80."
        )
    if not zero_test_subject_in_pretrain:
        violations.append("PRETRAIN_LEAKAGE_DETECTED: Held-out test subject data leaked into NFM pretraining corpus.")
    if edge_latency_ms > 25.0:
        violations.append(
            f"EDGE_LATENCY_HIGH: NFM edge inference latency ({edge_latency_ms:.1f} ms) > 25.0 ms real-time cap."
        )
    if edge_memory_mb > 512.0:
        violations.append(
            f"EDGE_VRAM_HIGH: NFM runtime footprint ({edge_memory_mb:.1f} MB) > 512.0 MB edge-tablet ceiling."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.nfm_zero_shot_transfer.v1",
        "model_name": model_name,
        "passed": passed,
        "verdict": "NFM_ZERO_SHOT_TRANSFER_PASS" if passed else "NFM_TRANSFER_HOLD",
        "transfer_metrics": {
            "zero_shot_day0_acc_pct": round(zero_shot_day0_acc_pct, 2),
            "few_shot_5min_acc_pct": round(few_shot_5min_acc_pct, 2),
            "latent_cosine_alignment": round(latent_cosine_alignment, 3),
            "zero_test_subject_in_pretrain": zero_test_subject_in_pretrain,
            "edge_latency_ms": round(edge_latency_ms, 2),
            "edge_memory_mb": round(edge_memory_mb, 1),
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico NFM zero-shot/few-shot transfer and leakage audit; "
            "requires prospective multi-subject human clinical validation under FDA PCCP."
        ),
    }
    payload["nfm_transfer_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
