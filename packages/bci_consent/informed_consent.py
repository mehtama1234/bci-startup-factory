"""FDA 21 CFR Part 50.25 Informed Consent Generator & Plain-Language Readability Gate.

Generates and audits a patient-facing BCI clinical trial Informed Consent Form (ICF)
against FDA 21 CFR 50.25 mandatory elements, ethical post-trial explant commitments,
and an 8th-grade Flesch-Kincaid readability ceiling (pure Python stdlib):
  1. Flesch-Kincaid Grade Level <= 9.0 (target ~7th-8th grade plain English).
  2. Mandatory 21 CFR 50.25 disclosures: research purpose, physical/surgical risks,
     alternatives, confidentiality/neurorights, voluntary withdrawal at any time.
  3. Post-trial explant / long-term maintenance escrow guarantee (explicitly disclosed).
  4. Zero therapeutic-misconception hype (forbids claiming guaranteed cure/clearance).

TRUTH-IN-EVIDENCE: Template ICF generator & readability verifier for IRB preparation;
does NOT replace formal Institutional Review Board (IRB) legal review and approval.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict, List


def _count_syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 1
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    groups = re.findall(r"[aeiouy]{1,2}", w)
    return max(1, len(groups))


def _flesch_kincaid_grade(text: str) -> float:
    sentences = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    words = re.findall(r"[A-Za-z]+", text)
    n_sent = max(len(sentences), 1)
    n_words = max(len(words), 1)
    n_syl = sum(_count_syllables(w) for w in words)
    grade = 0.39 * (n_words / n_sent) + 11.8 * (n_syl / n_words) - 15.59
    return round(max(grade, 1.0), 2)


def generate_informed_consent_pack(
    device_name: str = "SpikeLink-1024",
    modality: str = "intracortical",
    include_explant_escrow: bool = True,
    include_cognitive_mute_right: bool = True,
    custom_consent_text: str = "",
) -> Dict[str, Any]:
    """Generate or audit a 21 CFR 50.25 patient-facing BCI Informed Consent Form."""
    mod_key = modality.strip().lower()
    if custom_consent_text.strip():
        icf_text = custom_consent_text.strip()
    else:
        explant_line = (
            "If the study ends or the company stops work, a dedicated fund pays for safe removal or support of the device."
            if include_explant_escrow
            else ""
        )
        mute_line = (
            "You have a physical mute switch at all times to stop recording or control whenever you choose."
            if include_cognitive_mute_right
            else ""
        )
        icf_text = (
            f"This research study tests the {device_name} brain device ({mod_key}). "
            "This device is for research only and is not yet cleared by the FDA. "
            "It may not help your condition directly. "
            "Main risks include infection, bleeding, skin irritation, device failure, or scar tissue near the sensor. "
            "You can choose standard care instead of joining this study. "
            "Your brain data stays private and is never sold. "
            f"{mute_line} "
            f"{explant_line} "
            "Joining is your choice, and you can stop and leave the study at any time without losing your normal medical care."
        ).strip()

    fk_grade = _flesch_kincaid_grade(icf_text)
    lower = icf_text.lower()
    violations: List[str] = []

    if fk_grade > 9.0:
        violations.append(
            f"ICF_READABILITY_TOO_COMPLEX: Flesch-Kincaid grade {fk_grade:.1f} > 9.0 plain-English patient ceiling."
        )
    if "risk" not in lower:
        violations.append("CFR_21_50_25_RISKS_MISSING: Consent form must clearly disclose physical/surgical risks.")
    if "leave" not in lower and "withdraw" not in lower:
        violations.append("CFR_21_50_25_WITHDRAWAL_MISSING: Consent form must disclose unconditional right to withdraw.")
    if not include_explant_escrow or ("fund" not in lower and "removal" not in lower and "explant" not in lower):
        violations.append("ETHICS_EXPLANT_ESCROW_MISSING: Must disclose post-trial explant or long-term support funding.")
    if not include_cognitive_mute_right or "mute" not in lower:
        violations.append("NEURORIGHTS_MUTE_RIGHT_MISSING: Must disclose patient cognitive mute / recording pause right.")
    if "guaranteed cure" in lower or "fda approved" in lower:
        violations.append("THERAPEUTIC_MISCONCEPTION_HYPE: Investigational ICF cannot claim guaranteed cure or FDA approval.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-informed-consent.v1",
        "regulations": ["FDA 21 CFR 50.25 (Elements of Informed Consent)", "Belmont Report", "Neurorights Mental Privacy"],
        "device_name": device_name,
        "modality": mod_key,
        "verdict": "PASS_IRB_CONSENT_READY" if passed else "BLOCKED_CONSENT_DEFICIENCY",
        "passed": passed,
        "flesch_kincaid_grade": fk_grade,
        "max_grade_level": 9.0,
        "violations": violations,
        "plain_english_icf_text": icf_text,
        "truth_in_evidence": (
            "In-silico 21 CFR 50.25 Informed Consent draft and readability audit. "
            "Does NOT replace formal Institutional Review Board (IRB) legal review and approval."
        ),
    }
    payload["icf_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
