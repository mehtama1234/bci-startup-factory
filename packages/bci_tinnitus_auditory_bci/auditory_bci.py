"""Closed-Loop Auditory Cortex / Cochlear-Brainstem Tinnitus & Speech-in-Noise BCI Auditor (Package #158, MCP #167).

Audits auditory neuroprosthetics and bimodal/closed-loop tinnitus suppression systems:
  - Acoustic-to-stimulation phase-lock latency <= 8.0 ms (binaural ITD & speech intelligibility)
  - Speech-in-Noise SNR gain >= 4.0 dB or Tinnitus Handicap Inventory (THI) reduction >= 15 pts
  - Modiolar/brainstem charge density <= 30.0 uC/cm^2 & 0% facial-nerve off-target co-activation
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_auditory_tinnitus_bci(
    device_name: str = "ClearHear-Cortical-CI",
    phase_lock_latency_ms: float = 4.5,
    speech_in_noise_gain_db: float = 6.2,
    thi_tinnitus_reduction_pts: float = 22.0,
    charge_density_uc_cm2: float = 18.5,
    facial_nerve_coactivation_pct: float = 0.0,
) -> Dict[str, Any]:
    """Verify auditory/tinnitus BCI latency, Speech-in-Noise/THI benefit, charge safety, and off-target isolation."""
    violations: List[str] = []
    if phase_lock_latency_ms > 8.0:
        violations.append(
            f"AUDITORY_LATENCY_HIGH: Acoustic-to-stim latency ({phase_lock_latency_ms:.1f} ms) > 8.0 ms binaural ceiling."
        )
    if speech_in_noise_gain_db < 4.0 and thi_tinnitus_reduction_pts < 15.0:
        violations.append(
            f"AUDITORY_EFFICACY_LOW: Neither SiN gain ({speech_in_noise_gain_db:.1f} dB >= 4.0) nor THI drop ({thi_tinnitus_reduction_pts:.1f} >= 15) met."
        )
    if charge_density_uc_cm2 > 30.0:
        violations.append(
            f"COCHLEAR_CHARGE_HIGH: Charge density ({charge_density_uc_cm2:.1f} uC/cm2) > 30.0 uC/cm2 delicate-nerve limit."
        )
    if facial_nerve_coactivation_pct > 0.0:
        violations.append(
            f"FACIAL_NERVE_COACTIVATION: Off-target facial nerve stimulation ({facial_nerve_coactivation_pct:.1f}%) must be 0.0%."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.auditory_tinnitus_bci.v1",
        "device_name": device_name,
        "passed": passed,
        "verdict": "AUDITORY_TINNITUS_BCI_PASS" if passed else "AUDITORY_SAFETY_EFFICACY_HOLD",
        "metrics": {
            "phase_lock_latency_ms": round(phase_lock_latency_ms, 2),
            "speech_in_noise_gain_db": round(speech_in_noise_gain_db, 2),
            "thi_tinnitus_reduction_pts": round(thi_tinnitus_reduction_pts, 1),
            "charge_density_uc_cm2": round(charge_density_uc_cm2, 2),
            "facial_nerve_coactivation_pct": round(facial_nerve_coactivation_pct, 2),
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico auditory neuroprosthetic latency and charge safety check; "
            "requires audiology booth speech-in-noise trials and FDA IDE/PMA review."
        ),
    }
    payload["auditory_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
