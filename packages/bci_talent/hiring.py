"""BCI Startup Talent, Org Blueprint & Hiring Plan Engine (zero dependencies).

Grounded in 2026 BCI market compensation & role benchmarks across Neuralink, Paradromics,
Precision Neuroscience, Science Corp, Merge Labs, Nudge, Kernel, and CoMind. Maps each
modality to its Seed -> IDE/EFS hiring sequence and quantifies QMS/software headcount
augmented by NeuroForge OS.
"""
from __future__ import annotations

from typing import Any, Dict, List

MODALITY_HIRING_BLUEPRINTS: Dict[str, Dict[str, Any]] = {
    "intracortical": {
        "benchmark_peers": ["Neuralink", "Paradromics"],
        "seed_core_roles": [
            {"role": "Embedded Software Engineer (Real-Time Firmware)", "stage": "Seed", "comp_band_usd": "$160K-$220K"},
            {"role": "Neuroengineer, Next-Gen Arrays & Packaging", "stage": "Seed", "comp_band_usd": "$175K-$240K"},
            {"role": "Preclinical Research Assistant (GLP Animal Studies)", "stage": "Pre-IDE", "comp_band_usd": "$90K-$125K"},
            {"role": "ML Neural Decoder Engineer (NDT3/POYO)", "stage": "Pre-IDE", "comp_band_usd": "$180K-$250K"},
        ],
        "roles_augmented_by_neuroforge": [
            "QMS & 21 CFR 820 DHF Traceability Engineer (automated draft generation)",
            "PCCP Shadow-Mode MLOps & Audit Ledger Engineer",
            "FDA 524B Cybersecurity & SBOM Documentation Lead",
        ],
        "estimated_annual_payroll_saved_usd": 520000,
    },
    "ecog": {
        "benchmark_peers": ["Precision Neuroscience", "Synchron"],
        "seed_core_roles": [
            {"role": "Thin-Film Microfabrication / MEMS Process Engineer", "stage": "Seed", "comp_band_usd": "$155K-$210K"},
            {"role": "Senior Product Manager, Machine Learning", "stage": "Series A", "comp_band_usd": "$190K-$250K"},
            {"role": "ML Research Scientist (High-Gamma ECoG / CBraMod)", "stage": "Seed", "comp_band_usd": "$175K-$240K"},
        ],
        "roles_augmented_by_neuroforge": [
            "510(k) / IDE Design Controls & Traceability Engineer",
            "NWB/BIDS Signal QC & Anti-Leakage Infrastructure Engineer",
        ],
        "estimated_annual_payroll_saved_usd": 380000,
    },
    "tfus": {
        "benchmark_peers": ["Nudge", "Forest Neurotech"],
        "seed_core_roles": [
            {"role": "Research Scientist, Ultrasound Imaging & Phased Arrays", "stage": "Seed", "comp_band_usd": "$175K-$240K"},
            {"role": "Human Neuroscientist (fMRI / Brain Stimulation)", "stage": "Seed", "comp_band_usd": "$145K-$195K"},
            {"role": "Acoustic Hardware & RF Power Systems Engineer", "stage": "Pre-IDE", "comp_band_usd": "$160K-$215K"},
        ],
        "roles_augmented_by_neuroforge": [
            "MI/TI Acoustic Safety Gate & k-Wave Automation Engineer",
            "IRB Protocol / Clinical SAP & Q-Sub Drafting Support",
        ],
        "estimated_annual_payroll_saved_usd": 360000,
    },
    "biohybrid": {
        "benchmark_peers": ["Merge Labs", "Science Corp (Biohybrid)"],
        "seed_core_roles": [
            {"role": "Research Associate (Cell Culture, Cloning, Protein Purification)", "stage": "Seed", "comp_band_usd": "$100K-$135K"},
            {"role": "Synthetic Biology & Gas-Vesicle Protein Engineer", "stage": "Seed", "comp_band_usd": "$165K-$225K"},
            {"role": "In-Vivo Sonogenetics & AAV Delivery Scientist", "stage": "Pre-IND/IDE", "comp_band_usd": "$170K-$230K"},
        ],
        "roles_augmented_by_neuroforge": [
            "Pre-Synthesis DNA Biosecurity & Protein Stability Gate Engineer",
            "Dual CDRH + CBER Combination Product Regulatory Tracker",
        ],
        "estimated_annual_payroll_saved_usd": 420000,
    },
    "td-fnirs": {
        "benchmark_peers": ["Kernel", "CoMind"],
        "seed_core_roles": [
            {"role": "Photonics & Picosecond SPAD/TDC Systems Engineer", "stage": "Seed", "comp_band_usd": "$160K-$215K"},
            {"role": "Neurotech Operator (Human Recording Sessions)", "stage": "Seed", "comp_band_usd": "$45K-$60K (or $20-$25/hr PT)"},
            {"role": "Quality Management (ISO 13485) & Clinical Software Lead", "stage": "Series A", "comp_band_usd": "$150K-$200K"},
        ],
        "roles_augmented_by_neuroforge": [
            "DTOF Optical Physics & Cardiac SNR QC Pipeline Engineer",
            "Longitudinal ICC(2,1) Biomarker Verification & HIPAA Audit Engineer",
        ],
        "estimated_annual_payroll_saved_usd": 340000,
    },
    "retinal": {
        "benchmark_peers": ["Science Corp (PRIMA)"],
        "seed_core_roles": [
            {"role": "Clinical Research Associate (Medical Device Trial Monitoring)", "stage": "Clinical", "comp_band_usd": "$120K-$145K"},
            {"role": "Photovoltaic Implant & Optical Projection Engineer", "stage": "Seed", "comp_band_usd": "$165K-$220K"},
            {"role": "Vitreoretinal Clinical Affairs Specialist", "stage": "Pre-Pivotal", "comp_band_usd": "$150K-$195K"},
        ],
        "roles_augmented_by_neuroforge": [
            "21 CFR Part 11 eTMF / Signed Clinical Receipt Engineer",
            "Ocular MPE & Retinal Shannon Safety Verification Engineer",
        ],
        "estimated_annual_payroll_saved_usd": 350000,
    },
    "cmos_afe": {
        "benchmark_peers": ["Neuralink Silicon", "Implantable ASIC Vendors"],
        "seed_core_roles": [
            {"role": "Analog/Mixed-Signal Neural AFE IC Designer", "stage": "Seed", "comp_band_usd": "$185K-$260K"},
            {"role": "Silicon Bring-Up & ISO 14708-3 Verification Engineer", "stage": "Seed", "comp_band_usd": "$155K-$210K"},
        ],
        "roles_augmented_by_neuroforge": [
            "PVT-to-Bioheat Coupled Thermal Verification & DHF Automation",
        ],
        "estimated_annual_payroll_saved_usd": 280000,
    },
}


def plan_bci_hiring_and_org(device_name: str, modality: str) -> Dict[str, Any]:
    """Generate a stage-gated BCI hiring blueprint and NeuroForge OS payroll leverage estimate."""
    mod = modality.strip().lower()
    bp = MODALITY_HIRING_BLUEPRINTS.get(mod, MODALITY_HIRING_BLUEPRINTS["intracortical"])
    return {
        "device_name": device_name,
        "modality": mod,
        "evidence_tier": "2026 BCI market hiring & compensation benchmark (BrainMind / public role bands)",
        "benchmark_peers": bp["benchmark_peers"],
        "priority_hires": bp["seed_core_roles"],
        "roles_augmented_by_neuroforge": bp["roles_augmented_by_neuroforge"],
        "estimated_annual_payroll_saved_usd": bp["estimated_annual_payroll_saved_usd"],
    }
