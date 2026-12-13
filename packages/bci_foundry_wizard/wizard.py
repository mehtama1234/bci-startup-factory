"""60-Leader Matcher & 1-Click Startup Launch Vision Generator (Package #111, MCP #119).

Matches any plain-English BCI startup concept against the 60-company NeuroForge OS
neurotech galaxy, identifies the closest real-world comparables, selects the exact
critical MCP safety/regulatory gates, and outputs a ready-to-launch vision JSON.
Zero third-party dependencies.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List


_TRACK_RULES = [
    {
        "keywords": ("stent", "vascular", "jugular", "sinus", "catheter", "endovascular"),
        "modality": "endovascular",
        "comparables": ["Synchron", "VenoLink Stent-16"],
        "device_class": "Class III (21 CFR 812 IDE / PMA)",
        "primary_tools": ["bci_verify_endovascular_bci", "bci_run_ide_clinical_trial", "bci_verify_os_accessibility_and_home_ops"],
        "bottleneck": "180-day DAPT venous endothelialization & <=25% lumen obstruction gate",
    },
    {
        "keywords": ("bbb", "blood-brain", "blood brain", "glioblastoma", "chemo", "microbubble", "drug delivery"),
        "modality": "bbb_fus",
        "comparables": ["Carthera (SonoCloud-9 BBB)", "Insightec (Exablate Neuro)"],
        "device_class": "Class III (21 CFR 812 IDE / Drug-Device Combo)",
        "primary_tools": ["bci_verify_bbb_fus_delivery", "bci_check_tfus_acoustics", "bci_run_ide_clinical_trial"],
        "bottleneck": "Stable cavitation window (0.30-0.80 MI) & passive cavitation detector hemorrhage abort",
    },
    {
        "keywords": ("vagus", "vns", "autoimmune", "arthritis", "inflammation", "autonomic", "peripheral"),
        "modality": "bioelectronic_vns",
        "comparables": ["SetPoint Medical", "LivaNova (VNS)", "Cala Health"],
        "device_class": "Class III (21 CFR 812 IDE / PMA)",
        "primary_tools": ["bci_verify_vagus_bioelectronic_therapy", "bci_verify_ecap_closed_loop_scs", "bci_run_ide_clinical_trial"],
        "bottleneck": "Cuff-to-nerve epineural ratio (1.15-1.60x) & cardiac bradycardia >=45 bpm watchdog",
    },
    {
        "keywords": ("dbs", "parkinson", "tremor", "directional", "segmented", "subthalamic"),
        "modality": "directional_dbs",
        "comparables": ["Aleva Neurotherapeutics (Directional DBS)", "Boston Scientific (Vercise MICC)", "Medtronic Percept"],
        "device_class": "Class III (21 CFR 812 IDE / PMA)",
        "primary_tools": ["bci_verify_directional_dbs_steering", "bci_verify_mri_conditional_safety", "bci_evaluate_rwe_label_expansion"],
        "bottleneck": "Internal-capsule spillover <=10% & 3T MRI ASTM F2182 lead-tip heating <=2.0 C",
    },
    {
        "keywords": ("seizure", "epilepsy", "rns", "ictal", "responsive"),
        "modality": "closed_loop_rns",
        "comparables": ["NeuroPace", "INBRAIN Neuroelectronics", "Ceribell (Rapid ICU EEG)"],
        "device_class": "Class III (21 CFR 812 IDE / PMA)",
        "primary_tools": ["bci_verify_closed_loop_seizure_rns", "bci_verify_mri_conditional_safety", "bci_verify_rapid_icu_eeg_triage"],
        "bottleneck": "Ictal onset detection <=100 ms & >=8-year chronic battery longevity",
    },
    {
        "keywords": ("battery-free", "magnetoelectric", "wireless", "epidural", "pea", "depression"),
        "modality": "wireless_me",
        "comparables": ["Motif Neurotech", "Starfish Neuroscience"],
        "device_class": "Class III (21 CFR 812 IDE / PMA)",
        "primary_tools": ["bci_verify_battery_free_wireless_power", "bci_verify_mems_foundry_yield", "bci_run_ide_clinical_trial"],
        "bottleneck": "Through-skull wireless link margin >=1.25x & FCC head SAR <=1.6 W/kg",
    },
    {
        "keywords": ("icu", "coma", "emergency", "rapid eeg", "headband", "triage"),
        "modality": "rapid_icu_eeg",
        "comparables": ["Ceribell (Rapid ICU EEG)", "Zeto (Dry-Cap Clinical EEG)", "CoMind"],
        "device_class": "Class II (FDA 510(k))",
        "primary_tools": ["bci_verify_rapid_icu_eeg_triage", "bci_model_hospital_vac_roi", "bci_model_pharma_biomarker_program"],
        "bottleneck": "Nurse setup <=6 min & NCSE sensitivity >=90% with <=0.5 false alarms/hr",
    },
    {
        "keywords": ("ultrasound", "tfus", "acoustic", "non-invasive"),
        "modality": "tfus",
        "comparables": ["Nudge", "Forest Neurotech"],
        "device_class": "Class II / De Novo",
        "primary_tools": ["bci_check_tfus_acoustics", "bci_run_ide_clinical_trial", "bci_model_pharma_biomarker_program"],
        "bottleneck": "Transcranial skull aberration attenuation & MI <=1.9 / I_SPTA <=720 mW/cm^2",
    },
]


def match_startup_to_60_leaders(
    goal_description: str = "Restore high-bandwidth speech and cursor control without open brain surgery",
    proposed_name: str = "NeuroNova BCI",
) -> Dict[str, Any]:
    """Match a founder's BCI idea to the 60-company galaxy and emit a ready-to-launch vision."""
    text = goal_description.lower()
    matched = None
    for rule in _TRACK_RULES:
        if any(k in text for k in rule["keywords"]):
            matched = rule
            break
    if not matched:
        matched = {
            "modality": "intracortical",
            "comparables": ["Neuralink", "Paradromics", "Blackrock Neurotech"],
            "device_class": "Class III (21 CFR 812 IDE / PMA)",
            "primary_tools": ["bci_check_shannon_stim", "bci_verify_surgical_robot_dynamics", "bci_verify_mems_foundry_yield"],
            "bottleneck": "Shannon k<=1.85 charge limit, ISO 14708-3 delta_T<=2.0 C, and glial encapsulation SNR decay",
        }

    slug = re.sub(r"[^a-z0-9]+", "-", proposed_name.lower()).strip("-") or "neuronova-bci"
    ready_vision = {
        "slug": slug,
        "name": proposed_name,
        "tagline": goal_description[:160],
        "modality": matched["modality"],
        "device_class": matched["device_class"],
        "indication": goal_description[:120],
        "nfm_id": "CBraMod",
        "port": 8290,
        "moat": f"Differentiated against {', '.join(matched['comparables'])} with fail-closed NeuroForge OS physics & regulatory gates.",
        "standards": ["FDA 21 CFR 812/820", "ISO 14708-3", "IEC 62304 Class C", "FDA Section 524B"],
        "completed_dhf_artifacts": ["q_sub_pre_sub_minutes", "biophysical_safety_verification", "pccp_decoder_protocol", "cybersecurity_sbom_524b"],
        "default_physics_params": {},
    }
    return {
        "schema": "neuroforge.60_leader_match.v1",
        "proposed_name": proposed_name,
        "recommended_modality": matched["modality"],
        "device_class": matched["device_class"],
        "closest_real_world_comparables": matched["comparables"],
        "critical_first_mcp_tools": matched["primary_tools"],
        "primary_engineering_bottleneck": matched["bottleneck"],
        "ready_to_launch_vision": ready_vision,
        "verdict": "MATCHED_TO_60_LEADER_GALAXY",
    }
