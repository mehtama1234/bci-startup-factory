"""FDA Q-Submission (Pre-Sub) Briefing Book & Clinical EFS Statistical Analysis Plan (SAP) Generator.

Generates modality-specific Early Feasibility Study (EFS) protocols, statistical power
estimates (two-sided alpha=0.05, 80% power), DSMB stopping rules, and CPT reimbursement
mapping for BCI startups.
"""
from __future__ import annotations

import math
from typing import Dict, Any

MODALITY_CLINICAL_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "intracortical": {
        "study_design": "Prospective, single-arm, multi-center Early Feasibility Study (21 CFR 812 IDE)",
        "primary_safety_endpoint": "Freedom from device-related Serious Adverse Events (SAEs) at 12 months post-implant",
        "primary_efficacy_endpoint": "Online motor cursor throughput (bits/s) or speech decoding WER <= 10% at 90 days",
        "target_effect_size_d": 1.25,
        "recommended_efs_n": 10,
        "cpt_codes": ["61867 (Intracranial neurostimulator array implant)", "95970/95976 (Electronic analysis & programming)"],
        "dsmb_stopping_rule": "Immediate enrollment pause upon >=1 device-related hemorrhage, infection requiring explant, or thermal injury.",
    },
    "ecog": {
        "study_design": "Intraoperative 510(k) mapping validation followed by 30-day subchronic IDE feasibility study",
        "primary_safety_endpoint": "Zero cortical pial laceration or post-operative neurological deficit attributable to thin-film array",
        "primary_efficacy_endpoint": "High-gamma (70-150 Hz) functional motor/speech localization concordance >= 90% vs. clinical gold standard",
        "target_effect_size_d": 1.10,
        "recommended_efs_n": 15,
        "cpt_codes": ["95961 (Functional cortical mapping)", "61531 (Subdural strip/grid electrode placement)"],
        "dsmb_stopping_rule": "Halt upon any unexpected focal seizure triggered by array placement or impedance failure >25% of sites.",
    },
    "tfus": {
        "study_design": "Randomized, sham-controlled, double-blind crossover Non-Significant Risk (NSR/SR) feasibility study",
        "primary_safety_endpoint": "Zero MRI-detected microhemorrhage or thermal lesion (T2*/SWI) at 24h and 30 days",
        "primary_efficacy_endpoint": "Statistically significant modulation of target deep-brain BOLD/symptom score vs. sham (p < 0.05)",
        "target_effect_size_d": 0.85,
        "recommended_efs_n": 24,
        "cpt_codes": ["90867/90868 (Non-invasive therapeutic neuromodulation delivery)", "70551 (Brain MRI targeting)"],
        "dsmb_stopping_rule": "Stop session immediately if real-time thermometry or skull model predicts delta_T > 2.0 C or MI > 1.9.",
    },
    "biohybrid": {
        "study_design": "First-in-human Combination Product (CDRH + CBER) dose-escalation & acoustic coupling safety study",
        "primary_safety_endpoint": "Absence of immunogenic neuroinflammation, off-target biodistribution, or vector shedding through 24 months",
        "primary_efficacy_endpoint": "Reproducible low-pressure (<400 kPa) ultrasound-evoked neural response in targeted cell population",
        "target_effect_size_d": 1.15,
        "recommended_efs_n": 12,
        "cpt_codes": ["Combination Biologic + Device HCPCS/NTAP pathway"],
        "dsmb_stopping_rule": "Mandatory sentinel dosing (6-week stagger between subjects 1-3); halt on any Grade 3+ immune AE.",
    },
    "td-fnirs": {
        "study_design": "Prospective observational & paired-reference ICU bedside accuracy study (510(k) / De Novo)",
        "primary_safety_endpoint": "Zero thermal skin injury or optical MPE exceedance (ANSI Z136.1) across 72h continuous wear",
        "primary_efficacy_endpoint": "Root-mean-square error (ARMS <= 3.0%) vs. invasive ICP/jugular venous oximetry + longitudinal ICC(2,1) >= 0.85",
        "target_effect_size_d": 0.95,
        "recommended_efs_n": 30,
        "cpt_codes": ["95957 (Digital neurophysiological analysis)", "93970/93886 (Cerebral hemodynamic monitoring)"],
        "dsmb_stopping_rule": "Auto-abstain alert output whenever cardiac pulse SNR < 3.0 dB or optode coupling drops below 80%.",
    },
    "retinal": {
        "study_design": "Multi-center pivotal / HDE study in patients with geographic atrophy (AMD) or Stargardt disease",
        "primary_safety_endpoint": "Retinal stability without persistent detachment, endophthalmitis, or ocular MPE violation at 12 months",
        "primary_efficacy_endpoint": "Clinically meaningful improvement in prosthetic visual acuity (>= 0.2 logMAR / reading letters) at 12 months",
        "target_effect_size_d": 1.05,
        "recommended_efs_n": 20,
        "cpt_codes": ["0100T (Placement of subretinal retinal prosthesis receiver/pulse generator)"],
        "dsmb_stopping_rule": "Pause surgical implantation if >=2 subjects experience persistent retinal detachment or thermal phototoxicity.",
    },
}


def generate_qsub_and_sap(
    device_name: str,
    modality: str,
    device_class: str,
    indication: str,
    alpha: float = 0.05,
    power: float = 0.80,
) -> Dict[str, Any]:
    """Generate a structured FDA Q-Sub briefing outline and Clinical SAP with sample size estimate."""
    tmpl = MODALITY_CLINICAL_TEMPLATES.get(modality.lower(), MODALITY_CLINICAL_TEMPLATES["intracortical"])
    d = float(tmpl["target_effect_size_d"])
    # Standard normal quantiles for two-sided alpha=0.05 (1.96) and 80% power (0.84)
    z_alpha = 1.96 if alpha <= 0.05 else 1.645
    z_beta = 0.84 if power <= 0.80 else 1.28
    # Paired / single-arm n = ((z_alpha + z_beta) / d)^2, adjusted +20% for attrition
    n_calc = int(math.ceil((((z_alpha + z_beta) / max(d, 0.2)) ** 2) * 1.2))
    n_recommended = max(n_calc, int(tmpl["recommended_efs_n"]))

    return {
        "document_type": "FDA Q-Submission (Pre-Sub) & Clinical SAP Draft",
        "disclaimer": "Engineering & clinical planning draft — must be reviewed by a board-certified biostatistician, clinical PI, and IRB prior to FDA submission.",
        "device_name": device_name,
        "modality": modality,
        "device_class": device_class,
        "indication": indication,
        "study_design": tmpl["study_design"],
        "endpoints": {
            "primary_safety": tmpl["primary_safety_endpoint"],
            "primary_efficacy": tmpl["primary_efficacy_endpoint"],
        },
        "statistical_power": {
            "two_sided_alpha": alpha,
            "target_power": power,
            "assumed_effect_size_cohens_d": d,
            "attrition_buffer_pct": 20,
            "recommended_sample_size_n": n_recommended,
        },
        "dsmb_stopping_rule": tmpl["dsmb_stopping_rule"],
        "reimbursement_cpt_pathway": tmpl["cpt_codes"],
        "fda_qsub_questions": [
            f"Does FDA agree that the non-clinical physics & bench V&V matrix (ISO 14708-3 / ISO 10993-1 / IEC 62304) supports initiating an Early Feasibility Study (N={n_recommended})?",
            "Does FDA concur with the Predetermined Change Control Plan (PCCP) envelope for bounded cross-day neural decoder adaptation with mandatory safe abstention?",
            f"Does FDA agree that the proposed primary efficacy endpoint ({tmpl['primary_efficacy_endpoint']}) is clinically meaningful for {indication}?",
        ],
    }
