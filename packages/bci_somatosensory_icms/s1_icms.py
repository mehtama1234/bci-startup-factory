"""Bidirectional S1 Tactile ICMS Feedback & Closed-Loop Grasp Safety Auditor (Package #143, MCP #151).

Verifies somatosensory cortex (S1) intracortical microstimulation (ICMS) safety and M1 co-recording:
  - Per-channel charge per phase <= 40 nC & multi-channel charge density <= 120 uC/cm^2
  - Contact-to-S1-pulse closed-loop latency <= 35 ms
  - M1 stimulation-artifact blanking window <= 2.5 ms (retains >= 85% motor spikes)
  - Biomimetic onset-transient encoding enabled to prevent sensory habituation/paresthesia
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_s1_tactile_icms(
    device_name: str = "TouchLink-Bidirectional",
    charge_per_phase_nc: float = 16.0,
    multi_channel_charge_density_uc_cm2: float = 68.0,
    contact_to_s1_latency_ms: float = 18.5,
    m1_artifact_blanking_ms: float = 1.4,
    biomimetic_transient_encoding: bool = True,
    s1_channels_active: int = 32,
) -> Dict[str, Any]:
    """Verify bidirectional S1 tactile ICMS safety and M1 motor decoding coexistence."""
    violations: List[str] = []
    if charge_per_phase_nc > 40.0:
        violations.append(
            f"S1_ICMS_CHARGE_HIGH: Per-channel charge ({charge_per_phase_nc:.1f} nC/phase) exceeds 40.0 nC limit."
        )
    if multi_channel_charge_density_uc_cm2 > 120.0:
        violations.append(
            f"S1_CHARGE_DENSITY_HIGH: Multi-channel charge density ({multi_channel_charge_density_uc_cm2:.1f} uC/cm2) > 120.0 uC/cm2."
        )
    if contact_to_s1_latency_ms > 35.0:
        violations.append(
            f"TACTILE_LATENCY_SLOW: Prosthetic contact-to-S1 latency ({contact_to_s1_latency_ms:.1f} ms) > 35.0 ms reflex cap."
        )
    if m1_artifact_blanking_ms > 2.5:
        violations.append(
            f"M1_BLANKING_EXCESSIVE: Stim-artifact blanking ({m1_artifact_blanking_ms:.2f} ms) > 2.50 ms; degrades M1 decoding."
        )
    if not biomimetic_transient_encoding:
        violations.append("BIOMIMETIC_ENCODING_OFF: Tonic constant-frequency ICMS risks rapid sensory adaptation/paresthesia.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.s1_tactile_icms.v1",
        "device_name": device_name,
        "s1_channels_active": s1_channels_active,
        "passed": passed,
        "verdict": "S1_TACTILE_ICMS_PASS" if passed else "S1_ICMS_SAFETY_HOLD",
        "metrics": {
            "charge_per_phase_nc": round(charge_per_phase_nc, 2),
            "multi_channel_charge_density_uc_cm2": round(multi_channel_charge_density_uc_cm2, 2),
            "contact_to_s1_latency_ms": round(contact_to_s1_latency_ms, 2),
            "m1_artifact_blanking_ms": round(m1_artifact_blanking_ms, 2),
            "biomimetic_transient_encoding": biomimetic_transient_encoding,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico bidirectional S1 ICMS charge and M1 artifact-blanking verification; "
            "requires chronic large-animal histology and human IDE titration."
        ),
    }
    payload["icms_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
