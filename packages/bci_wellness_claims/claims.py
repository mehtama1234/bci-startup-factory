"""FDA General Wellness vs. Medical Device Claim-Boundary Auditor (Package #108).

Inspired by Muse (InteraXon), Humm, and Halo Neuroscience.
Screens consumer neuro-wearable marketing copy against FDA 2019 General Wellness
Guidance and FTC health-claim rules to prevent unapproved disease-treatment claims
(ADHD, depression, Alzheimer's, epilepsy, cure/treat/diagnose) from triggering FDA
Warning Letters.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


_MEDICAL_TRIGGER_TERMS = (
    "cure", "cures", "treat", "treats", "treatment", "diagnose", "diagnoses",
    "prevent", "alzheimer", "epilepsy", "seizure", "adhd", "depression",
    "parkinson", "stroke", "ptsd", "autism", "fda approved", "clinically proven to cure",
)


def audit_wellness_vs_device_claims(
    product_name: str = "FocusHalo Consumer EEG",
    intended_tier: str = "general_wellness",
    marketing_copy: str = "Supports calm focus, mindfulness practice, and everyday relaxation habits.",
) -> Dict[str, Any]:
    """Audit consumer neuro-wearable copy for FDA General Wellness vs. Class II device boundary."""
    lower = marketing_copy.lower()
    flagged = [term for term in _MEDICAL_TRIGGER_TERMS if term in lower]
    violations: List[str] = []
    if intended_tier.lower() == "general_wellness" and flagged:
        violations.append(
            f"UNAPPROVED_MEDICAL_CLAIM: Found regulated disease/treatment terms {flagged} in General Wellness copy."
        )

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.wellness_claim_boundary.v1",
        "product_name": product_name,
        "intended_tier": intended_tier,
        "flagged_terms": flagged,
        "regulatory_classification": "General Wellness (Low Risk)" if passed else "Regulated Medical Device (Requires 510(k)/De Novo/PMA)",
        "passed": passed,
        "verdict": "WELLNESS_CLAIM_BOUNDARY_PASS" if passed else "FDA_WARNING_LETTER_RISK_BLOCK",
        "violations": violations,
    }
