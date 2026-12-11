"""FDA 21 CFR Part 58 GLP Preclinical Large-Animal Study & ISO 10993-6 Histopathology Gate.

Models preclinical large-animal safety verification required before First-in-Human (FIH)
FDA IDE submission (pure Python stdlib, zero PyPI deps):
  1. Species & Survival Arm Protocol (ovine/porcine/lagomorph, acute 30d + chronic 90-180d).
  2. ISO 10993-6 Local Tissue & Neuro-Histopathology Gate:
       - GFAP astrocytic glial sheath thickness <= 100 um
       - Iba1 microglial activation score <= 2.0 (0-4 pathology scale)
       - NeuN neuronal density preservation within 50 um >= 75% vs. sham
       - Zero cortical hemorrhage, necrosis, or thermal lesion
  3. 21 CFR Part 58 GLP Compliance (QA Unit audit, Study Director sign-off, IACUC approval).

TRUTH-IN-EVIDENCE: In-silico preclinical protocol & histopathology gating model;
does NOT replace actual IACUC-approved animal studies, board-certified veterinary
neuropathology scoring, or FDA 21 CFR Part 58 GLP QA inspections.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

_MODALITY_GLP_SPECS: Dict[str, Dict[str, Any]] = {
    "intracortical": {"species": "Ovine (Sheep) / Porcine (Swine)", "min_chronic_days": 90, "recommended_n": 12, "estimated_cro_usd": 680000},
    "ecog": {"species": "Porcine (Swine) / Ovine", "min_chronic_days": 90, "recommended_n": 10, "estimated_cro_usd": 520000},
    "retinal": {"species": "Lagomorph (Rabbit) / Porcine", "min_chronic_days": 90, "recommended_n": 12, "estimated_cro_usd": 490000},
    "biohybrid": {"species": "Rodent (Acute) + Porcine/NHP (Chronic)", "min_chronic_days": 180, "recommended_n": 16, "estimated_cro_usd": 1150000},
    "tfus": {"species": "Porcine (Swine) / Ovine", "min_chronic_days": 30, "recommended_n": 8, "estimated_cro_usd": 290000},
    "td-fnirs": {"species": "Non-Invasive Optical Phantom + Human NSR", "min_chronic_days": 0, "recommended_n": 0, "estimated_cro_usd": 45000},
}


def design_glp_preclinical_study(
    device_name: str = "SpikeLink-1024",
    modality: str = "intracortical",
    chronic_duration_days: int = 180,
    cohort_n: int = 12,
    glp_21_cfr_58_compliant: bool = True,
    iacuc_approved: bool = True,
    gfap_sheath_um: float = 52.0,
    iba1_score_0_to_4: float = 1.2,
    neun_preservation_pct: float = 88.0,
    hemorrhage_or_necrosis_events: int = 0,
) -> Dict[str, Any]:
    """Evaluate 21 CFR Part 58 GLP preclinical readiness and ISO 10993-6 neuro-histopathology bounds."""
    mod_key = modality.strip().lower()
    spec = _MODALITY_GLP_SPECS.get(mod_key, _MODALITY_GLP_SPECS["intracortical"])
    violations: List[str] = []

    if not glp_21_cfr_58_compliant:
        violations.append("NON_GLP_STUDY_BLOCK: FDA IDE safety studies require 21 CFR Part 58 GLP QA Unit oversight.")
    if not iacuc_approved:
        violations.append("IACUC_APPROVAL_MISSING: Animal welfare IACUC protocol approval is mandatory before study start.")
    if chronic_duration_days < spec["min_chronic_days"]:
        violations.append(
            f"INSUFFICIENT_CHRONIC_DURATION: {chronic_duration_days}d < {spec['min_chronic_days']}d minimum for {mod_key}."
        )
    if cohort_n < spec["recommended_n"]:
        violations.append(
            f"UNDERPOWERED_GLP_COHORT: n={cohort_n} < recommended n={spec['recommended_n']} for {mod_key}."
        )

    # ISO 10993-6 Neuro-Histopathology Gate
    gfap_ok = gfap_sheath_um <= 100.0
    iba1_ok = iba1_score_0_to_4 <= 2.0
    neun_ok = neun_preservation_pct >= 75.0
    lesion_ok = hemorrhage_or_necrosis_events == 0

    if not gfap_ok:
        violations.append(f"ISO_10993_6_GLIAL_SCARRING: GFAP sheath {gfap_sheath_um:.1f} um > 100.0 um chronic limit.")
    if not iba1_ok:
        violations.append(f"ISO_10993_6_MICROGLIAL_ACTIVATION: Iba1 score {iba1_score_0_to_4:.1f} > 2.0/4.0 limit.")
    if not neun_ok:
        violations.append(f"ISO_10993_6_NEURONAL_LOSS: NeuN preservation {neun_preservation_pct:.1f}% < 75.0% within 50 um.")
    if not lesion_ok:
        violations.append(
            f"ISO_10993_6_TISSUE_LESION: {hemorrhage_or_necrosis_events} cortical hemorrhage/necrosis/thermal lesion(s) observed."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-glp-preclinical.v1",
        "regulations": ["FDA 21 CFR Part 58 (GLP)", "ISO 10993-6 (Local Effects After Implantation)", "USDA / IACUC"],
        "device_name": device_name,
        "modality": mod_key,
        "verdict": "PASS_GLP_IDE_READY" if passed else "BLOCKED_PRECLINICAL_DEFICIENCY",
        "passed": passed,
        "violations": violations,
        "study_design": {
            "recommended_species": spec["species"],
            "chronic_duration_days": chronic_duration_days,
            "min_required_days": spec["min_chronic_days"],
            "cohort_n": cohort_n,
            "recommended_n": spec["recommended_n"],
            "estimated_glp_cro_budget_usd": spec["estimated_cro_usd"],
            "glp_21_cfr_58_compliant": glp_21_cfr_58_compliant,
            "iacuc_approved": iacuc_approved,
        },
        "histopathology_iso_10993_6": {
            "passed": gfap_ok and iba1_ok and neun_ok and lesion_ok,
            "gfap_sheath_um": gfap_sheath_um,
            "gfap_limit_um": 100.0,
            "iba1_score_0_to_4": iba1_score_0_to_4,
            "iba1_limit": 2.0,
            "neun_preservation_pct": neun_preservation_pct,
            "neun_min_pct": 75.0,
            "hemorrhage_or_necrosis_events": hemorrhage_or_necrosis_events,
        },
        "truth_in_evidence": (
            "In-silico 21 CFR Part 58 GLP study design and ISO 10993-6 histopathology gating model. "
            "Does NOT replace physical GLP CRO animal studies, IACUC review, or veterinary neuropathology."
        ),
    }
    payload["glp_report_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
