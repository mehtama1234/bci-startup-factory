"""FDA DEPICT Act / FDORA Diversity Action Plan & Fitzpatrick I-VI Optical/EEG Equity Gate.

Verifies mandatory clinical trial diversity and hardware optical/sensor equity
under FDA FDORA / DEPICT Act guidance (pure Python stdlib, zero PyPI deps):
  1. Diversity Action Plan (DAP) filed with FDA prior to pivotal trial initiation.
  2. Fitzpatrick Skin Tone I-VI & Coarse-Hair Optical/EEG SNR Parity:
     - Verifies SNR gap across Fitzpatrick I-VI skin tones & hair types <= 3.0 dB
       (prevents biased TD-fNIRS / EEG hardware from failing underrepresented populations).
  3. Sex & Underrepresented Cohort Enrollment Balance + Home-Visit Accessibility
     for mobility-impaired ALS / spinal cord injury participants.

TRUTH-IN-EVIDENCE: In-silico FDA DEPICT Act / Diversity Action Plan compliance gate;
does NOT replace actual FDA DAP review or clinical enrollment monitoring.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_fda_depict_diversity(
    device_name: str = "OptiNeuro ICU",
    modality: str = "td-fnirs",
    dap_filed_with_fda: bool = True,
    fitzpatrick_i_vi_snr_gap_db: float = 1.8,
    female_enrollment_target_pct: float = 48.0,
    underrepresented_enrollment_target_pct: float = 32.0,
    decentralized_home_visit_support: bool = True,
) -> Dict[str, Any]:
    """Verify FDA DEPICT Act Diversity Action Plan and Fitzpatrick I-VI sensor equity."""
    mod_key = modality.strip().lower()
    violations: List[str] = []

    if not dap_filed_with_fda:
        violations.append("FDA_DAP_MISSING: Pivotal IDE/PMA studies require an FDA Diversity Action Plan (FDORA / DEPICT Act).")
    if mod_key in {"td-fnirs", "tfus", "eeg"} and fitzpatrick_i_vi_snr_gap_db > 3.0:
        violations.append(
            f"OPTICAL_MELANIN_EQUITY_BIAS: Fitzpatrick I-VI SNR gap {fitzpatrick_i_vi_snr_gap_db:.1f} dB > 3.0 dB hardware equity limit."
        )
    if not (35.0 <= female_enrollment_target_pct <= 65.0):
        violations.append(
            f"SEX_ENROLLMENT_IMBALANCE: Target female enrollment {female_enrollment_target_pct:.1f}% outside 35%-65% balanced band."
        )
    if underrepresented_enrollment_target_pct < 20.0:
        violations.append(
            f"UNDERREPRESENTED_COHORT_LOW: {underrepresented_enrollment_target_pct:.1f}% < 20.0% minimum pivotal diversity target."
        )
    if not decentralized_home_visit_support:
        violations.append(
            "MOBILITY_ACCESS_BARRIER: Severe ALS/SCI BCI trials should provide decentralized home-visit or transport support."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-fda-depict-diversity.v1",
        "regulations": ["FDA FDORA / DEPICT Act Diversity Action Plan", "FDA Guidance on Optical Pulse/fNIRS Skin-Tone Calibration"],
        "device_name": device_name,
        "modality": mod_key,
        "verdict": "PASS_DEPICT_EQUITY_COMPLIANT" if passed else "BLOCKED_DIVERSITY_OR_BIAS_DEFICIENCY",
        "passed": passed,
        "violations": violations,
        "equity_metrics": {
            "dap_filed_with_fda": dap_filed_with_fda,
            "fitzpatrick_i_vi_snr_gap_db": fitzpatrick_i_vi_snr_gap_db,
            "max_snr_gap_db": 3.0,
            "female_enrollment_target_pct": female_enrollment_target_pct,
            "underrepresented_enrollment_target_pct": underrepresented_enrollment_target_pct,
            "decentralized_home_visit_support": decentralized_home_visit_support,
        },
        "truth_in_evidence": (
            "In-silico FDA DEPICT Act Diversity Action Plan and optical skin-tone SNR parity verification. "
            "Does NOT replace actual FDA DAP review or physical Fitzpatrick I-VI phantom/human validation."
        ),
    }
    payload["diversity_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
