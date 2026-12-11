"""BCI Strategic M&A Acquirer Fit & Clinical Milestone Exit Valuation Modeler (MCP #64).

Models illustrative strategic acquisition pathways for BCI startups across major
MedTech and NeuroTech acquirers (Medtronic, Boston Scientific, Abbott, Stryker,
Cochlear, Philips, Apple/Meta) by modality and clinical inflection stage
(pure Python stdlib, zero PyPI deps).

TRUTH-IN-EVIDENCE: Illustrative MedTech M&A comp & strategic fit model;
not investment advice, investment banking valuation, or a guarantee of exit value.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

_MODALITY_ACQUIRERS: Dict[str, Dict[str, Any]] = {
    "intracortical": {
        "top_acquirers": ["Medtronic Neuromodulation", "Boston Scientific", "Abbott Neuromodulation", "Stryker Neurotechnology"],
        "stage_valuations_usd_m": {"pre_ide": 65, "efs_complete": 280, "pivotal_pma": 1150, "commercial_ntap": 2400},
        "key_diligence_drivers": ["5-yr chronic impedance & glial stability", "FDA 524B cyber + PCCP", "CMS NTAP/DRG reimbursement"],
    },
    "ecog": {
        "top_acquirers": ["Medtronic", "Stryker", "Zimmer Biomet", "Boston Scientific"],
        "stage_valuations_usd_m": {"pre_ide": 55, "efs_complete": 220, "pivotal_pma": 850, "commercial_ntap": 1650},
        "key_diligence_drivers": ["Minimally invasive cranial slit workflow", "510(k) acute -> IDE chronic bridge", "Cleanroom thin-film yield"],
    },
    "tfus": {
        "top_acquirers": ["Insightec / Koch", "Philips Healthcare", "Siemens Healthineers", "Boston Scientific"],
        "stage_valuations_usd_m": {"pre_ide": 45, "efs_complete": 190, "pivotal_pma": 720, "commercial_ntap": 1400},
        "key_diligence_drivers": ["Skull aberration phase correction", "MI <= 1.9 & I_SPTA <= 720 compliance", "Outpatient CPT billing"],
    },
    "td-fnirs": {
        "top_acquirers": ["Philips Patient Monitoring", "GE HealthCare", "Masimo", "Medtronic Acute Care"],
        "stage_valuations_usd_m": {"pre_ide": 35, "efs_complete": 130, "pivotal_pma": 480, "commercial_ntap": 980},
        "key_diligence_drivers": ["Fitzpatrick I-VI melanin SNR parity", "HL7 FHIR R4 ICU EMR integration", "510(k) rapid hospital adoption"],
    },
    "retinal": {
        "top_acquirers": ["Alcon", "Johnson & Johnson Vision", "Carl Zeiss Meditec", "Bausch + Lomb"],
        "stage_valuations_usd_m": {"pre_ide": 50, "efs_complete": 210, "pivotal_pma": 890, "commercial_ntap": 1800},
        "key_diligence_drivers": ["Visual acuity letter gain vs. sham", "Ocular MPE safety", "Ophthalmic surgical workflow <= 60 min"],
    },
    "biohybrid": {
        "top_acquirers": ["Roche / Genentech", "Regeneron", "Biogen", "Medtronic Ventures"],
        "stage_valuations_usd_m": {"pre_ide": 70, "efs_complete": 360, "pivotal_pma": 1600, "commercial_ntap": 3200},
        "key_diligence_drivers": ["CDRH + CBER combination product CMC", "Zero immunogenicity / GLP 180d", "Durable living synaptic integration"],
    },
}


def model_strategic_exit_fit(
    startup_name: str = "SpikeLink OS",
    modality: str = "intracortical",
    current_stage: str = "efs_complete",
    signed_dataroom_complete: bool = True,
    fda_524b_and_dhr_verified: bool = True,
) -> Dict[str, Any]:
    """Model strategic M&A acquirer fit, milestone valuation step-ups, and diligence premium."""
    mod_key = modality.strip().lower()
    spec = _MODALITY_ACQUIRERS.get(mod_key, _MODALITY_ACQUIRERS["intracortical"])
    stage_key = current_stage.strip().lower()
    base_val_m = spec["stage_valuations_usd_m"].get(stage_key, spec["stage_valuations_usd_m"]["efs_complete"])

    # Clean, cryptographically verified 14-doc Data Room + 524B + DHR compresses diligence & lifts multiple
    diligence_multiplier = 1.0
    if signed_dataroom_complete:
        diligence_multiplier += 0.10
    if fda_524b_and_dhr_verified:
        diligence_multiplier += 0.08
    adjusted_val_m = round(base_val_m * diligence_multiplier, 1)

    payload: Dict[str, Any] = {
        "schema": "neuroforge-strategic-exit.v1",
        "startup_name": startup_name,
        "modality": mod_key,
        "current_stage": stage_key,
        "top_strategic_acquirers": spec["top_acquirers"],
        "key_diligence_drivers": spec["key_diligence_drivers"],
        "milestone_valuation_curve_usd_m": spec["stage_valuations_usd_m"],
        "base_stage_valuation_usd_m": base_val_m,
        "neuroforge_diligence_multiplier": round(diligence_multiplier, 2),
        "adjusted_exit_valuation_usd_m": adjusted_val_m,
        "diligence_readiness": {
            "signed_dataroom_complete": signed_dataroom_complete,
            "fda_524b_and_dhr_verified": fda_524b_and_dhr_verified,
            "estimated_diligence_weeks_saved": 8 if (signed_dataroom_complete and fda_524b_and_dhr_verified) else 0,
        },
        "truth_in_evidence": (
            "Illustrative MedTech/NeuroTech strategic M&A valuation and acquirer-fit model. "
            "Not financial advice, investment banking opinion, or a guarantee of acquisition."
        ),
    }
    payload["exit_model_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
