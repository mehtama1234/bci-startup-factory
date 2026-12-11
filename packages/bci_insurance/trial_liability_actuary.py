"""BCI Clinical Trial Liability Insurance & Explant Escrow Actuarial Modeler (MCP #69).

Models IRB-mandated clinical trial liability coverage ($5M-$10M aggregate) and
ring-fenced post-trial explant / 5-year maintenance escrow reserves so BCI startups
budget ethical patient continuity from Day 1 (pure Python stdlib, zero PyPI deps).

TRUTH-IN-EVIDENCE: Illustrative actuarial budgeting model; does NOT constitute an
insurance quote, underwriting commitment, or legal advice.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict

_CLASS_ACTUARY: Dict[str, Dict[str, float]] = {
    "intracortical": {"base_premium_usd": 85000.0, "per_patient_risk_usd": 4200.0, "explant_escrow_per_patient_usd": 65000.0, "min_coverage_m": 10.0},
    "biohybrid": {"base_premium_usd": 110000.0, "per_patient_risk_usd": 5500.0, "explant_escrow_per_patient_usd": 75000.0, "min_coverage_m": 10.0},
    "ecog": {"base_premium_usd": 72000.0, "per_patient_risk_usd": 3600.0, "explant_escrow_per_patient_usd": 55000.0, "min_coverage_m": 10.0},
    "retinal": {"base_premium_usd": 68000.0, "per_patient_risk_usd": 3200.0, "explant_escrow_per_patient_usd": 48000.0, "min_coverage_m": 10.0},
    "tfus": {"base_premium_usd": 38000.0, "per_patient_risk_usd": 1400.0, "explant_escrow_per_patient_usd": 0.0, "min_coverage_m": 5.0},
    "td-fnirs": {"base_premium_usd": 22000.0, "per_patient_risk_usd": 650.0, "explant_escrow_per_patient_usd": 0.0, "min_coverage_m": 5.0},
}


def model_clinical_trial_insurance(
    device_name: str = "SpikeLink-1024",
    modality: str = "intracortical",
    enrolled_patients_n: int = 12,
    trial_years: float = 2.0,
    explant_escrow_funded: bool = True,
) -> Dict[str, Any]:
    """Compute illustrative IRB clinical trial insurance premium and ring-fenced explant escrow."""
    mod_key = modality.strip().lower()
    spec = _CLASS_ACTUARY.get(mod_key, _CLASS_ACTUARY["intracortical"])
    n = max(enrolled_patients_n, 1)
    yrs = max(trial_years, 0.5)

    annual_premium = round(spec["base_premium_usd"] + n * spec["per_patient_risk_usd"], 2)
    total_trial_premium = round(annual_premium * yrs, 2)
    required_explant_escrow = round(n * spec["explant_escrow_per_patient_usd"], 2)
    irb_finance_ready = explant_escrow_funded or (required_explant_escrow == 0.0)

    payload: Dict[str, Any] = {
        "schema": "neuroforge-trial-insurance.v1",
        "device_name": device_name,
        "modality": mod_key,
        "verdict": "PASS_IRB_INSURANCE_AND_ESCROW_FUNDED" if irb_finance_ready else "BLOCKED_UNFUNDED_EXPLANT_ESCROW",
        "irb_finance_ready": irb_finance_ready,
        "coverage_and_premium": {
            "required_aggregate_coverage_usd_m": spec["min_coverage_m"],
            "estimated_annual_premium_usd": annual_premium,
            "total_trial_premium_usd": total_trial_premium,
            "enrolled_patients_n": n,
            "trial_years": yrs,
        },
        "patient_continuity_escrow": {
            "explant_escrow_per_patient_usd": spec["explant_escrow_per_patient_usd"],
            "total_ring_fenced_escrow_usd": required_explant_escrow,
            "explant_escrow_funded": explant_escrow_funded,
        },
        "truth_in_evidence": (
            "Illustrative MedTech clinical trial liability insurance and post-trial explant escrow budget. "
            "Does NOT constitute an insurance binder, legal advice, or underwriting quote."
        ),
    }
    payload["insurance_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
