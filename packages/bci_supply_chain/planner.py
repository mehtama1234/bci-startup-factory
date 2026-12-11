"""BCI Cleanroom Foundry, GLP Preclinical CRO & Clinical Site Readiness Planner (zero dependencies).

Models the physical critical path for every BCI modality:
  - Cleanroom microfabrication / hermetic packaging / GMP vector BOM & yield risks
  - ISO 10993 biocompatibility & GLP large-animal preclinical milestones
  - Clinical trial site activation, IRB, DSMB & CRA monitoring readiness
"""
from __future__ import annotations

from typing import Any, Dict, List

MODALITY_SUPPLY_CHAIN: Dict[str, Dict[str, Any]] = {
    "intracortical": {
        "foundry_process": "Thin-film polymer thread / high-density microwire MEMS + titanium laser-welded hermetic can",
        "lead_time_weeks": 22,
        "estimated_wafer_yield_pct": 68.0,
        "glp_animal_model": "Chronic ovine/porcine GLP implantation (90-day & 180-day CNS histology + explant impedance)",
        "glp_duration_weeks": 32,
        "clinical_site_requirements": [
            "Level 1 academic neurosurgery center with stereotactic/robotic OR suite",
            "IRB approval (21 CFR 50/56) + independent DSMB charter",
            "21 CFR Part 11 EDC & dedicated CRA monitoring (Science/Neuralink standard)",
        ],
        "longest_pole_bottleneck": "Hermetic feedthrough accelerated aging (ISO 14708-3) & 180-day GLP CNS histology",
    },
    "ecog": {
        "foundry_process": "Class 100 cleanroom polyimide thin-film lithography (<=12 um) + PtIr/PEDOT:PSS sputter",
        "lead_time_weeks": 14,
        "estimated_wafer_yield_pct": 78.0,
        "glp_animal_model": "Subchronic 30-day porcine subdural biocompatibility & pial conformability GLP study",
        "glp_duration_weeks": 18,
        "clinical_site_requirements": [
            "Epilepsy/tumor neurosurgery OR for intraoperative 510(k) mapping",
            "Intraoperative neuromonitoring (IONM) & sterile cable sterilization validation (EtO/VHP)",
        ],
        "longest_pole_bottleneck": "Sterilization compatibility of ultra-thin polyimide + chronic interconnect strain relief",
    },
    "tfus": {
        "foundry_process": "Multi-element 256-ch piezoelectric phased-array transducer + RF matching network + acoustic coupling gel pad",
        "lead_time_weeks": 12,
        "estimated_wafer_yield_pct": 85.0,
        "glp_animal_model": "Ex-vivo human cadaver skull hydrophone tank calibration + 14-day porcine T2*/SWI MRI safety study",
        "glp_duration_weeks": 14,
        "clinical_site_requirements": [
            "3T MRI / fMRI research center for target engagement & safety T2* scans",
            "Acoustic hydrophone QA rig for daily pre-session output verification",
        ],
        "longest_pole_bottleneck": "Patient-specific CT/MRI skull phase-aberration calibration & acoustic tank verification",
    },
    "biohybrid": {
        "foundry_process": "GMP viral vector (AAV) / engineered acoustic reporter gene (GV) cell-line manufacturing + wet-lab biosecurity",
        "lead_time_weeks": 28,
        "estimated_wafer_yield_pct": 60.0,
        "glp_animal_model": "GLP biodistribution, immunogenicity, vector shedding & acoustic activation study (NHP/rodent)",
        "glp_duration_weeks": 40,
        "clinical_site_requirements": [
            "Dual CDRH + CBER clinical site with Biosafety Level 2 gene-therapy pharmacy",
            "Long-term 24-month immune & shedding follow-up registry",
        ],
        "longest_pole_bottleneck": "GMP vector CMC release testing & dual CDRH/CBER preclinical toxicology",
    },
    "td-fnirs": {
        "foundry_process": "Picosecond 690/850 nm gain-switched laser diodes + silicon SPAD/TDC ASIC + ergonomic scalp optode cap",
        "lead_time_weeks": 10,
        "estimated_wafer_yield_pct": 88.0,
        "glp_animal_model": "Optical tissue-phantom DTOF validation + ANSI Z136.1 skin MPE thermal bench verification (no animal implant required)",
        "glp_duration_weeks": 8,
        "clinical_site_requirements": [
            "Neuro-ICU / cardiac surgery bedside validation unit with paired arterial/ICP reference",
            "IEC 60601-1 electrical & EMC hospital bedside certification",
        ],
        "longest_pole_bottleneck": "SPAD/TDC picosecond module calibration across dark-hair/skin-tone melanin diversity",
    },
    "retinal": {
        "foundry_process": "2x2 mm silicon photovoltaic photodiode array + iridium oxide electrodes + NIR projection glasses",
        "lead_time_weeks": 18,
        "estimated_wafer_yield_pct": 74.0,
        "glp_animal_model": "GLP subretinal implantation in porcine/feline eye + OCT retinal stability & ANSI ocular MPE testing",
        "glp_duration_weeks": 24,
        "clinical_site_requirements": [
            "Vitreoretinal surgical centers with OCT & low-vision rehabilitation specialists",
            "CRA trial monitoring & 21 CFR Part 11 visual acuity eCRF verification",
        ],
        "longest_pole_bottleneck": "Subretinal surgical reproducibility & 12-month ocular hermeticity verification",
    },
    "cmos_afe": {
        "foundry_process": "65nm / 180nm mixed-signal CMOS MPW shuttle tape-out + wafer-level probe & biocompatible encapsulation",
        "lead_time_weeks": 16,
        "estimated_wafer_yield_pct": 82.0,
        "glp_animal_model": "Benchtop PVT corner noise/CMRR characterization + saline soak accelerated aging (ISO 14708-3)",
        "glp_duration_weeks": 12,
        "clinical_site_requirements": [
            "OEM integration validation with downstream Class III BCI implant partner",
        ],
        "longest_pole_bottleneck": "Foundry MPW tape-out queue & wafer-level noise/power yield screening",
    },
}


def plan_bci_supply_chain(device_name: str, modality: str) -> Dict[str, Any]:
    """Return cleanroom foundry, GLP preclinical CRO, and clinical site critical-path plan."""
    mod = modality.strip().lower()
    info = MODALITY_SUPPLY_CHAIN.get(mod, MODALITY_SUPPLY_CHAIN["intracortical"])
    total_critical_path_weeks = int(info["lead_time_weeks"]) + int(info["glp_duration_weeks"])
    return {
        "device_name": device_name,
        "modality": mod,
        "evidence_tier": "in-silico hardware, GLP CRO & clinical site operational planner",
        "foundry_manufacturing": {
            "process": info["foundry_process"],
            "lead_time_weeks": info["lead_time_weeks"],
            "estimated_yield_pct": info["estimated_wafer_yield_pct"],
        },
        "glp_preclinical": {
            "protocol": info["glp_animal_model"],
            "duration_weeks": info["glp_duration_weeks"],
        },
        "clinical_site_readiness": info["clinical_site_requirements"],
        "longest_pole_bottleneck": info["longest_pole_bottleneck"],
        "estimated_pre_fih_critical_path_weeks": total_critical_path_weeks,
    }
