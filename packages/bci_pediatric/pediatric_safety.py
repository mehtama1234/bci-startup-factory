"""Pediatric & Neonatal BCI Biophysical Scaling & 21 CFR 50 Subpart D Safety Gate.

Enforces fail-closed pediatric safety adjustments that adult-calibrated BCI systems
miss (pure Python stdlib, zero PyPI deps):
  1. Thin Pediatric Skull Acoustic Transmission (tFUS):
     - Pediatric skull (2.0-4.5 mm) attenuates far less than adult skull (7.0 mm),
       amplifying intracranial peak negative pressure & Mechanical Index (MI <= 1.5 pediatric cap).
  2. Developing Cortex Conservative Thermal Ceiling:
     - Stricter delta_T <= 1.5 C (vs. adult ISO 14708-3 2.0 C) for developing brain tissue.
  3. Growing-Skull Lead Strain-Relief Margin:
     - Invasive implants in patients < 14 years require >= 15.0 mm lead growth-slack.
  4. FDA 21 CFR Part 50 Subpart D (Parental Permission + Age-Appropriate Child Assent).

TRUTH-IN-EVIDENCE: Analytical pediatric scaling & regulatory compliance gate;
does NOT replace pediatric IRB review, FDA HDE/IDE clearance, or clinical neuro-pediatric care.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Dict, List


def verify_pediatric_bci_safety(
    device_name: str = "OptiNeuro NICU",
    modality: str = "td-fnirs",
    patient_age_years: float = 4.0,
    skull_thickness_mm: float = 3.2,
    free_field_pnp_mpa: float = 0.45,
    frequency_mhz: float = 0.5,
    cortical_delta_t_c: float = 0.85,
    lead_growth_slack_mm: float = 20.0,
    parental_permission_and_assent: bool = True,
) -> Dict[str, Any]:
    """Verify pediatric BCI acoustic scaling, conservative thermal cap, growth-slack, and 21 CFR 50 Subpart D."""
    mod_key = modality.strip().lower()
    is_invasive = mod_key in {"intracortical", "ecog", "retinal", "biohybrid"}
    violations: List[str] = []

    # 1. Pediatric skull tFUS transmission check (lower attenuation -> higher intracranial MI!)
    attenuation_db = 0.95 * max(skull_thickness_mm, 1.0) * (frequency_mhz ** 0.8)
    transmission = 10.0 ** (-attenuation_db / 20.0)
    intracranial_pnp_mpa = round(free_field_pnp_mpa * transmission, 3)
    pediatric_mi = round(intracranial_pnp_mpa / math.sqrt(max(frequency_mhz, 0.1)), 3)
    mi_ok = True
    if mod_key == "tfus" and pediatric_mi > 1.5:
        mi_ok = False
        violations.append(
            f"PEDIATRIC_SKULL_MI_EXCEEDED: Thin skull ({skull_thickness_mm:.1f} mm) transmits MI={pediatric_mi:.2f} > 1.50 pediatric limit (adult-calibrated power is unsafe)."
        )

    # 2. Conservative developing-cortex thermal limit (<= 1.5 C)
    thermal_ok = cortical_delta_t_c <= 1.5
    if not thermal_ok:
        violations.append(
            f"PEDIATRIC_THERMAL_EXCEEDED: delta_T={cortical_delta_t_c:.2f} C > 1.50 C developing-cortex safety ceiling."
        )

    # 3. Growing-skull mechanical lead slack (>= 15 mm for invasive implants under age 14)
    growth_ok = True
    if is_invasive and patient_age_years < 14.0 and lead_growth_slack_mm < 15.0:
        growth_ok = False
        violations.append(
            f"GROWING_SKULL_LEAD_TRACTION_RISK: {lead_growth_slack_mm:.1f} mm slack < 15.0 mm minimum for age {patient_age_years:.1f} yrs."
        )

    # 4. 21 CFR Part 50 Subpart D ethics & consent
    if not parental_permission_and_assent:
        violations.append(
            "CFR_21_50_SUBPART_D_MISSING: Pediatric trials require documented parental permission and age-appropriate child assent."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-pediatric-bci.v1",
        "regulations": ["FDA 21 CFR Part 50 Subpart D", "FDA Pediatric HDE Pathway", "ISO 14708-3 Conservative Pediatric Margin"],
        "device_name": device_name,
        "modality": mod_key,
        "patient_age_years": patient_age_years,
        "verdict": "PASS_PEDIATRIC_SAFE" if passed else "BLOCKED_PEDIATRIC_HAZARD",
        "passed": passed,
        "violations": violations,
        "skull_scaling_gate": {
            "passed": mi_ok,
            "skull_thickness_mm": skull_thickness_mm,
            "intracranial_pnp_mpa": intracranial_pnp_mpa,
            "pediatric_mi": pediatric_mi,
            "pediatric_mi_limit": 1.5,
        },
        "thermal_and_growth_gate": {
            "passed": thermal_ok and growth_ok,
            "cortical_delta_t_c": cortical_delta_t_c,
            "pediatric_delta_t_limit_c": 1.5,
            "lead_growth_slack_mm": lead_growth_slack_mm,
            "min_growth_slack_mm": 15.0 if (is_invasive and patient_age_years < 14.0) else 0.0,
        },
        "ethics_subpart_d_passed": parental_permission_and_assent,
        "truth_in_evidence": (
            "In-silico pediatric biophysical scaling and 21 CFR 50 Subpart D compliance verification. "
            "Does NOT replace pediatric IRB review, physical skull phantom dosimetry, or FDA HDE/IDE clearance."
        ),
    }
    payload["pediatric_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
