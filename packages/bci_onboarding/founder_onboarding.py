"""90-Day Day-1-to-FDA-Pre-Sub BCI Founder Onboarding Playbook Generator (MCP #75).

Turns any plain-English BCI startup idea into an actionable 12-week execution roadmap
mapped directly to concrete NeuroForge OS CLI commands and MCP verification tools
(pure Python stdlib, zero PyPI deps).

TRUTH-IN-EVIDENCE: Operational startup execution roadmap; timelines depend on
physical lab execution, vendor lead times, IRB scheduling, and FDA review cycles.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

from packages.bci_advisor import recommend_bci_modality_and_vision


def generate_founder_onboarding_plan(
    goal_description: str = "Restore high-bandwidth speech and cursor control in ALS patients",
    proposed_name: str = "VoxForge BCI",
) -> Dict[str, Any]:
    """Generate a 90-day Day-1-to-FDA-Q-Sub BCI founder execution playbook."""
    adv = recommend_bci_modality_and_vision(goal_description=goal_description, proposed_name=proposed_name)
    mod = adv["recommended_modality"]
    name = adv["ready_to_launch_vision"]["name"]
    slug = adv["ready_to_launch_vision"]["slug"]

    phases: List[Dict[str, Any]] = [
        {
            "weeks": "Weeks 1-2",
            "phase": "Physics Lock, Pareto Co-Design & Provisional IP",
            "neuroforge_tools": ["bci_optimize_hardware_pareto", "bci_verify_implant_materials", "bci_generate_provisional_patent_outline"],
            "cli_command": f'python cli/bci_master_audit.py --goal "{goal_description}" --name "{name}" --out-dir ./audit_{slug}',
            "deliverable": "Locked safety envelope, Pareto-optimal hardware spec, and provisional patent claim outline.",
        },
        {
            "weeks": "Weeks 3-5",
            "phase": "Edge-ASIC NFM, Wireless RF/SAR & OpenNeuro/DANDI Replay",
            "neuroforge_tools": ["bci_compile_edge_nfm_budget", "bci_verify_wireless_rf_and_power", "bci_replay_public_dataset_benchmark"],
            "cli_command": "python verify_bci_factory.py",
            "deliverable": "Zero-leakage public dataset baseline, quantized edge NFM budget, and FCC SAR/link verification.",
        },
        {
            "weeks": "Weeks 6-8",
            "phase": "HIL Benchtop Protocol, Cleanroom DHR & GLP CRO RFPs",
            "neuroforge_tools": ["bci_run_hil_bench_verification", "bci_verify_cleanroom_dhr_release", "bci_design_glp_preclinical_study", "bci_audit_supply_chain_resilience"],
            "cli_command": "python run_neuroforge.py",
            "deliverable": "EIS/Arrhenius/MRI bench protocols, USP <85> CSF endotoxin spec, and dual-sourced vendor RFPs.",
        },
        {
            "weeks": "Weeks 9-12",
            "phase": "FDA Q-Sub Package, IRB/ICF & Seed Investor Pitch-Room",
            "neuroforge_tools": ["bci_generate_qsub_sap", "bci_generate_informed_consent_pack", "bci_model_hospital_vac_roi", "bci_generate_investor_pitch_room"],
            "cli_command": f'python cli/bci_launch_studio.py --goal "{goal_description}" --name "{name}" --out-dir ./pitch_{slug}',
            "deliverable": "14-doc cryptographically signed Data Room .zip, 8th-grade ICF draft, and Investor Pitch-Room.",
        },
    ]

    payload: Dict[str, Any] = {
        "schema": "neuroforge-founder-onboarding-90d.v1",
        "startup_name": name,
        "slug": slug,
        "recommended_modality": mod,
        "recommended_nfm": adv["recommended_nfm"],
        "regulatory_pathway": adv["regulatory_pathway"],
        "total_duration_days": 90,
        "phases": phases,
        "first_command_to_run": f'python cli/bci_launch_studio.py --goal "{goal_description}" --name "{name}" --out-dir ./pitch_{slug}',
        "truth_in_evidence": (
            "In-silico 90-day BCI founder execution playbook. Real-world timelines depend on "
            "physical bench testing, CRO availability, IRB review, and FDA Q-Sub feedback."
        ),
    }
    payload["onboarding_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
