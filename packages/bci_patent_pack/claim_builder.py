"""USPTO Provisional Patent Outline & Trade-Secret Split Advisor for BCI Startups (MCP #74).

Generates a structured provisional patent claim architecture tailored to a BCI
modality (System, Method, Fail-Closed Safety Interlock, and Adaptive Decoder PCCP
claims), checks 35 U.S.C. 102 public-disclosure bar risk, and recommends what to
patent vs. keep as cleanroom/ML trade secrets (pure Python stdlib).

TRUTH-IN-EVIDENCE: Structured IP engineering preparation template; does NOT
constitute legal advice or patent prosecution by a registered USPTO patent attorney.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def generate_provisional_patent_outline(
    startup_name: str = "SpikeLink OS",
    modality: str = "intracortical",
    core_innovation: str = "Fail-closed hardware thermal/Shannon interlock coupled to adaptive PCCP neural decoding",
    public_disclosure_days_ago: int = 0,
) -> Dict[str, Any]:
    """Generate a USPTO provisional patent claim architecture and 35 U.S.C. 102 bar check."""
    mod_key = modality.strip().lower()
    violations: List[str] = []

    if public_disclosure_days_ago > 365:
        violations.append(
            f"USC_35_102_BAR_EXPIRED: Public disclosure {public_disclosure_days_ago} days ago exceeds 12-month US grace period."
        )
    foreign_bar_risk = public_disclosure_days_ago > 0

    claims = [
        {
            "claim_type": "Independent System Claim",
            "focus": f"A {mod_key} brain-computer interface apparatus comprising a biocompatible sensor interface, on-implant safety interlock, and deterministic physiological limit verifier.",
        },
        {
            "claim_type": "Independent Safety-Interlock Method Claim",
            "focus": f"A computer-implemented method for {core_innovation}, wherein actuation is automatically inhibited upon exceeding ISO 14708-3 thermal or Shannon charge bounds.",
        },
        {
            "claim_type": "Dependent Adaptive PCCP Decoder Claim",
            "focus": "Shadow-mode parity verification and automatic safe-abstention latching during chronic neural impedance drift.",
        },
    ]

    trade_secret_split = {
        "file_as_patent": [
            "Hardware-enforced fail-closed safety interlock architecture",
            "Modality-specific electrode/transducer/optical physical geometry",
            "Closed-loop neural-to-actuation safe-abstention state machine",
        ],
        "keep_as_trade_secret": [
            "Cleanroom lithography / parylene-C annealing recipes & yield tuning",
            "Proprietary NFM pretraining data curation & hyperparameter schedules",
            "Supplier-specific calibration coefficients",
        ],
    }

    filing_eligible = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-provisional-patent.v1",
        "startup_name": startup_name,
        "modality": mod_key,
        "verdict": "ELIGIBLE_FOR_USPTO_PROVISIONAL" if filing_eligible else "BLOCKED_STATUTORY_BAR_EXPIRED",
        "filing_eligible": filing_eligible,
        "foreign_absolute_novelty_risk": foreign_bar_risk,
        "public_disclosure_days_ago": public_disclosure_days_ago,
        "violations": violations,
        "claim_architecture": claims,
        "patent_vs_trade_secret_strategy": trade_secret_split,
        "truth_in_evidence": (
            "Engineering IP preparation template; does NOT constitute legal advice or "
            "substitute for a registered USPTO patent attorney / FTO opinion."
        ),
    }
    payload["patent_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
