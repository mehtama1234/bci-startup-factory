"""Pediatric Refractory Epilepsy RNS & Developing-Skull Growth Margin Auditor (Package #156, MCP #165).

Audits closed-loop pediatric responsive neurostimulation (ages 4-17):
  - Skull thickness >= 4.0 mm (or sub-pectoral routing) & lead slack growth loop >= 15.0 mm
  - Seizure-onset detection latency <= 1.5 s & median seizure reduction >= 50%
  - FDA 21 CFR 50 Subpart D pediatric assent & pediatric neurologist DSMB oversight active
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_pediatric_rns_growth(
    device_name: str = "PediShield-RNS-Mini",
    patient_age_years: int = 9,
    skull_thickness_mm: float = 5.2,
    lead_growth_slack_mm: float = 22.0,
    seizure_detection_latency_s: float = 0.85,
    median_seizure_reduction_pct: float = 64.0,
    subpart_d_assent_and_dsmb_active: bool = True,
) -> Dict[str, Any]:
    """Verify pediatric RNS cranial seating, somatic lead growth slack, seizure latency, and Subpart D."""
    violations: List[str] = []
    if skull_thickness_mm < 4.0:
        violations.append(
            f"SKULL_THIN_RISK: Pediatric skull thickness ({skull_thickness_mm:.1f} mm) < 4.0 mm cranial ferrule floor."
        )
    if lead_growth_slack_mm < 15.0:
        violations.append(
            f"GROWTH_TETHER_RISK: Lead strain-relief slack ({lead_growth_slack_mm:.1f} mm) < 15.0 mm 5-yr growth margin."
        )
    if seizure_detection_latency_s > 1.5:
        violations.append(
            f"SEIZURE_DETECT_SLOW: Onset detection latency ({seizure_detection_latency_s:.2f} s) > 1.50 s abort window."
        )
    if median_seizure_reduction_pct < 50.0:
        violations.append(
            f"EFFICACY_BELOW_RESPONDER: Median seizure reduction ({median_seizure_reduction_pct:.1f}%) < 50.0% responder floor."
        )
    if not subpart_d_assent_and_dsmb_active:
        violations.append("SUBPART_D_MISSING: FDA 21 CFR 50 Subpart D pediatric assent or pediatric DSMB is inactive.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.pediatric_rns_growth.v1",
        "device_name": device_name,
        "patient_age_years": patient_age_years,
        "passed": passed,
        "verdict": "PEDIATRIC_RNS_GROWTH_PASS" if passed else "PEDIATRIC_RNS_SAFETY_HOLD",
        "pediatric_metrics": {
            "skull_thickness_mm": round(skull_thickness_mm, 2),
            "lead_growth_slack_mm": round(lead_growth_slack_mm, 2),
            "seizure_detection_latency_s": round(seizure_detection_latency_s, 2),
            "median_seizure_reduction_pct": round(median_seizure_reduction_pct, 1),
            "subpart_d_assent_and_dsmb_active": subpart_d_assent_and_dsmb_active,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico pediatric RNS anatomical growth-margin and Subpart D readiness check; "
            "requires pediatric IRB approval and FDA IDE/HDE clinical review."
        ),
    }
    payload["pediatric_rns_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
