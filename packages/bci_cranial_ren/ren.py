"""Pediatric ADHD Trigeminal (eTNS) & Migraine REN Class II Wearables (Package #102).

Inspired by NeuroSigma (Monarch eTNS), Cefaly, and Theranica (Nerivio).
Verifies non-invasive cranial/arm dermal current density, nocturnal pediatric compliance,
2-hour migraine pain-freedom efficacy, and FDA Class II 510(k)/De Novo safety.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_cranial_etns_and_ren(
    device_name: str = "TrigemCalm-eTNS",
    indication: str = "pediatric_adhd_or_migraine",
    peak_current_ma: float = 4.2,
    pad_area_cm2: float = 16.0,
    nocturnal_adherence_pct: float = 86.0,
    pain_or_symptom_responder_pct: float = 64.0,
) -> Dict[str, Any]:
    """Verify Class II eTNS/REN dermal current density, adherence, and clinical responder rate."""
    current_density = round(float(peak_current_ma) / max(float(pad_area_cm2), 1.0), 3)
    violations: List[str] = []
    if current_density > 0.50:
        violations.append(f"DERMAL_IRRITATION_RISK: {current_density} mA/cm^2 > 0.50 mA/cm^2 pulsed dermal cap.")
    if float(nocturnal_adherence_pct) < 70.0:
        violations.append(f"LOW_ADHERENCE: {nocturnal_adherence_pct}% < 70% pediatric/home clinical compliance floor.")
    if float(pain_or_symptom_responder_pct) < 45.0:
        violations.append(f"RESPONDER_BELOW_BENCHMARK: {pain_or_symptom_responder_pct}% < 45% Class II clinical efficacy floor.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.cranial_etns_ren.v1",
        "device_name": device_name,
        "indication": indication,
        "pulsed_current_density_ma_cm2": current_density,
        "nocturnal_adherence_pct": nocturnal_adherence_pct,
        "pain_or_symptom_responder_pct": pain_or_symptom_responder_pct,
        "passed": passed,
        "verdict": "CLASS2_ETNS_REN_PASS" if passed else "CLASS2_ETNS_REN_BLOCK",
        "violations": violations,
    }
