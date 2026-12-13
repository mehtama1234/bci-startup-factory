"""Preclinical Large-Animal-to-Human Allometric & Anatomical Translation (Package #130, MCP #138).

Bridges GLP ovine/porcine/NHP preclinical data to human FDA IDE justification by
verifying skull-thickness scaling, CSF subarachnoid clearance, chronic study duration
(>=90 days GLP), and surgical tool geometry transferability. Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_preclinical_to_fih_translation(
    species: str = "ovine_sheep",
    glp_duration_days: int = 180,
    animal_skull_mm: float = 5.8,
    human_target_skull_mm: float = 6.5,
    animal_csf_gap_mm: float = 1.6,
    human_csf_gap_mm: float = 2.8,
    cadaver_human_usability_done: bool = True,
) -> Dict[str, Any]:
    """Verify GLP large-animal-to-human anatomical scaling and FDA IDE translation readiness."""
    skull_ratio = round(float(human_target_skull_mm) / max(float(animal_skull_mm), 0.5), 2)
    csf_ratio = round(float(human_csf_gap_mm) / max(float(animal_csf_gap_mm), 0.2), 2)

    violations: List[str] = []
    if int(glp_duration_days) < 90:
        violations.append(f"SHORT_GLP_DURATION: {glp_duration_days} days < 90-day minimum chronic implant GLP floor.")
    if not (0.5 <= skull_ratio <= 2.2):
        violations.append(f"SKULL_SCALING_OUTLIER: Human/animal skull ratio {skull_ratio}x outside 0.5-2.2x transfer window.")
    if csf_ratio > 3.5:
        violations.append(f"CSF_MICROMOTION_MISMATCH: Human/animal CSF ratio {csf_ratio}x > 3.5x — add cadaveric strain validation.")
    if not cadaver_human_usability_done:
        violations.append("NO_HUMAN_CADAVER_VALIDATION: Human cadaveric surgical rehearsal required before FIH IDE.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.preclinical_translation.v2",
        "species": species,
        "glp_duration_days": glp_duration_days,
        "human_to_animal_skull_ratio": skull_ratio,
        "human_to_animal_csf_ratio": csf_ratio,
        "cadaver_human_usability_done": cadaver_human_usability_done,
        "passed": passed,
        "verdict": "PRECLINICAL_TO_FIH_TRANSLATION_PASS" if passed else "FDA_IDE_TRANSLATION_HOLD_RISK",
        "violations": violations,
    }
