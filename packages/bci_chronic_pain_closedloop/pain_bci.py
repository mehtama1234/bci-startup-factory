"""Closed-Loop Chronic Neuropathic Pain Biomarker (ACC/OFC) & Adaptive SCS/DBS Auditor (Package #168, MCP #178).

Audits closed-loop chronic refractory pain decoding and sub-perception adaptive neuromodulation:
  - Pain-state neural biomarker AUC >= 0.82 & breakthrough false-negative rate <= 10.0%
  - Pain Numeric Rating Scale (NRS) reduction >= 30.0% & opioid dose reduction >= 25.0%
  - Paresthesia-free sub-perception waveform mode verified
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_pain_biomarker_bci(
    system_name: str = "PainLoop-OFC-Adaptive",
    pain_biomarker_auc: float = 0.88,
    breakthrough_fnr_pct: float = 5.5,
    nrs_pain_reduction_pct: float = 46.0,
    opioid_mme_reduction_pct: float = 38.0,
    sub_perception_paresthesia_free: bool = True,
) -> Dict[str, Any]:
    """Verify closed-loop chronic pain biomarker decoding, NRS responder rate, and opioid sparing."""
    violations: List[str] = []
    if pain_biomarker_auc < 0.82:
        violations.append(
            f"PAIN_DECODER_AUC_LOW: Neural pain biomarker AUC ({pain_biomarker_auc:.2f}) < 0.82 clinical floor."
        )
    if breakthrough_fnr_pct > 10.0:
        violations.append(
            f"BREAKTHROUGH_FNR_HIGH: Missed pain-episode rate ({breakthrough_fnr_pct:.1f}%) > 10.0% ceiling."
        )
    if nrs_pain_reduction_pct < 30.0:
        violations.append(
            f"NRS_NON_RESPONDER: Pain NRS reduction ({nrs_pain_reduction_pct:.1f}%) < 30.0% MCID responder bar."
        )
    if opioid_mme_reduction_pct < 25.0:
        violations.append(
            f"OPIOID_SPARING_LOW: Morphine milligram equivalent reduction ({opioid_mme_reduction_pct:.1f}%) < 25.0%."
        )
    if not sub_perception_paresthesia_free:
        violations.append("PARESTHESIA_BURDEN: Stimulation waveform lacks paresthesia-free sub-perception mode.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.pain_biomarker_bci.v1",
        "system_name": system_name,
        "passed": passed,
        "verdict": "PAIN_BIOMARKER_BCI_PASS" if passed else "PAIN_CLOSEDLOOP_HOLD",
        "pain_metrics": {
            "pain_biomarker_auc": round(pain_biomarker_auc, 3),
            "breakthrough_fnr_pct": round(breakthrough_fnr_pct, 2),
            "nrs_pain_reduction_pct": round(nrs_pain_reduction_pct, 1),
            "opioid_mme_reduction_pct": round(opioid_mme_reduction_pct, 1),
            "sub_perception_paresthesia_free": sub_perception_paresthesia_free,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico chronic pain biomarker and closed-loop neuromodulation check; "
            "requires randomized controlled clinical trials and FDA IDE/PMA approval."
        ),
    }
    payload["pain_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
