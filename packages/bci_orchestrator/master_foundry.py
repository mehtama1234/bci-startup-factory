"""Master 10-Gate End-to-End BCI Foundry Orchestrator (MCP Tool #50).

Chains all 10 lifecycle verification gates of NeuroForge OS from a plain-English
BCI startup goal through post-market vigilance into one atomic, SHA-256 chained
Master Foundry Readiness Certificate (pure Python stdlib, zero PyPI deps):
  Gate 1:  Modality & Vision Recommendation (bci_advisor)
  Gate 2:  Pareto Safety-Constrained Hardware Co-Design (bci_optimizer)
  Gate 3:  Edge-ASIC NFM Quantization & SRAM/Latency/Power Budget (bci_edge_ai)
  Gate 4:  Wireless RF Link, Compression & FCC SAR Budget (bci_telemetry)
  Gate 5:  HIL Benchtop EIS, Arrhenius 5-Yr Soak & ISO/TS 10974 MRI (bci_hil)
  Gate 6:  Cleanroom Sterilization, CSF Endotoxin & 21 CFR 820.184 DHR (bci_manufacturing)
  Gate 7:  21 CFR Part 58 GLP Preclinical & ISO 10993-6 Histopathology (bci_preclinical)
  Gate 8:  Clinical Site IRB, 21 CFR Part 11 eCRF & OR Dry-Run SIV (bci_clinical_ops)
  Gate 9:  Payer ICER/QALY & CMS TCET/NTAP Coverage (bci_payer)
  Gate 10: Post-Market 21 CFR Part 803 MDR Fleet Vigilance (bci_postmarket)

TRUTH-IN-EVIDENCE: Complete end-to-end in-silico engineering & regulatory readiness
orchestration; does NOT replace physical lab testing, GLP animal studies, IRB approval, or FDA clearance.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

from packages.bci_advisor import recommend_bci_modality_and_vision
from packages.bci_optimizer import optimize_bci_design_pareto
from packages.bci_edge_ai import compile_edge_nfm_budget
from packages.bci_telemetry import verify_wireless_rf_and_power
from packages.bci_hil import run_hil_bench_verification
from packages.bci_manufacturing import verify_cleanroom_dhr_release
from packages.bci_preclinical import design_glp_preclinical_study
from packages.bci_clinical_ops import verify_clinical_site_readiness
from packages.bci_payer import build_payer_evidence_dossier
from packages.bci_postmarket import run_postmarket_vigilance


def run_master_foundry_audit(
    goal_description: str = "Restore high-bandwidth speech and cursor control in ALS patients",
    proposed_name: str = "VoxForge BCI",
    optimizer_rounds: int = 24,
) -> Dict[str, Any]:
    """Run all 10 lifecycle gates end-to-end and emit a SHA-256 Master Foundry Certificate."""
    adv = recommend_bci_modality_and_vision(goal_description=goal_description, proposed_name=proposed_name)
    mod = adv["recommended_modality"]
    name = adv["ready_to_launch_vision"]["name"]
    is_noninvasive = mod in {"tfus", "td-fnirs"}

    opt_mod = mod if mod in {"intracortical", "tfus", "td-fnirs", "ecog", "retinal"} else "intracortical"
    opt = optimize_bci_design_pareto(modality=opt_mod, rounds=optimizer_rounds)

    edge = compile_edge_nfm_budget(
        nfm_backbone=adv["recommended_nfm"],
        target_silicon="WEARABLE_NPU_5NM" if is_noninvasive else "IMPLANT_22NM_FDSOI",
        distilled_params_millions=12.0 if is_noninvasive else 3.2,
        quantization="INT8" if is_noninvasive else "INT4",
    )

    rf = verify_wireless_rf_and_power(
        modality=mod,
        rf_band="WIFI_WEARABLE_5GHZ" if is_noninvasive else "BLE_2_4GHZ",
        tissue_depth_cm=0.0 if is_noninvasive else 1.2,
        on_chip_compression_ratio=250.0,
    )

    hil = run_hil_bench_verification(
        modality=mod,
        rs_kohm=0.15 if is_noninvasive else 12.0,
        rct_kohm=0.80 if is_noninvasive else 420.0,
        daily_failure_rate_at_37c=0.00001 if is_noninvasive else 0.00004,
    )

    dhr = verify_cleanroom_dhr_release(
        device_name=name,
        modality=mod,
        sterilization_method="VHP" if is_noninvasive else "EO",
        endotoxin_eu_per_device=0.45,
        hil_bench_passed=hil["passed"],
    )

    glp = design_glp_preclinical_study(
        device_name=name,
        modality=mod,
        chronic_duration_days=0 if mod == "td-fnirs" else 180,
        cohort_n=0 if mod == "td-fnirs" else 16,
    )

    siv = verify_clinical_site_readiness(
        site_name=f"{name} Lead Academic Neuro-Center",
        modality=mod,
    )

    payer = build_payer_evidence_dossier(modality=opt_mod, qalys_gained_5yr=1.85)
    postmarket = run_postmarket_vigilance(
        device_name=name,
        modality=mod,
        active_implanted_patients=250,
        serious_injury_or_explant_events=0,
        malfunction_without_injury_events=0,
        thermal_or_unsafe_actuation_cluster=0,
    )

    gates: List[Dict[str, Any]] = [
        {"gate": 1, "name": "Modality & Vision Advisor", "passed": True, "summary": f"Selected {mod} + {adv['recommended_nfm']} ({adv['regulatory_pathway']})"},
        {"gate": 2, "name": "Pareto Hardware Co-Design", "passed": opt["pareto_frontier_count"] >= 1, "summary": f"{opt['pareto_frontier_count']} Pareto-optimal safe designs from {optimizer_rounds} rounds"},
        {"gate": 3, "name": "Edge-ASIC NFM Compiler", "passed": edge["passed"], "summary": f"{edge['quantization']} on {edge['target_silicon']}: {edge['memory_budget']['total_sram_mb']} MB SRAM, {edge['compute_and_power']['inference_latency_ms']} ms"},
        {"gate": 4, "name": "Wireless RF, Compression & SAR", "passed": rf["passed"], "summary": f"{rf['rf_band']} margin {rf['rf_link_gate']['link_margin_db']} dB, autonomy {rf['power_and_charging_gate']['autonomy_hours']} h"},
        {"gate": 5, "name": "HIL Bench (EIS/Arrhenius/MRI/CF)", "passed": hil["passed"], "summary": f"|Z(1kHz)|={hil['eis_gate']['z_1khz_kohm']} kOhm, 5-yr survival {hil['accelerated_aging_gate']['projected_5yr_channel_survival_pct']}%"},
        {"gate": 6, "name": "Cleanroom & 21 CFR 820.184 DHR", "passed": dhr["released"], "summary": f"{dhr['verdict']} ({dhr['sterilization_gate']['method']}, endotoxin {dhr['endotoxin_pyrogen_gate']['measured_eu_per_device']} EU)"},
        {"gate": 7, "name": "21 CFR 58 GLP & ISO 10993-6", "passed": glp["passed"], "summary": f"GFAP {glp['histopathology_iso_10993_6']['gfap_sheath_um']} um, NeuN {glp['histopathology_iso_10993_6']['neun_preservation_pct']}%"},
        {"gate": 8, "name": "Clinical Site IRB/SIV/OR", "passed": siv["siv_greenlight"], "summary": f"{siv['verdict']} (FPI in ~{siv['estimated_weeks_to_fpi']} wks)"},
        {"gate": 9, "name": "Payer ICER/QALY & CMS TCET", "passed": payer["meets_payer_wtp_threshold"], "summary": f"ICER ${payer['icer_usd_per_qaly']:,.0f}/QALY vs $150K WTP"},
        {"gate": 10, "name": "Post-Market 21 CFR 803 MDR", "passed": postmarket["fleet_healthy"], "summary": f"{postmarket['fleet_status']} (5-yr freedom from explant {postmarket['reliability_metrics']['freedom_from_explant_5yr_pct']}%)"},
    ]

    passed_count = sum(1 for g in gates if g["passed"])
    all_passed = passed_count == 10
    payload: Dict[str, Any] = {
        "schema": "neuroforge-master-foundry-audit.v1",
        "startup_name": name,
        "recommended_modality": mod,
        "gates_passed": passed_count,
        "gates_total": 10,
        "all_gates_passed": all_passed,
        "master_verdict": "MASTER_FOUNDRY_10_OF_10_PASS" if all_passed else "MASTER_FOUNDRY_HOLD",
        "gates": gates,
        "ready_to_launch_vision": adv["ready_to_launch_vision"],
        "truth_in_evidence": (
            "End-to-end 10-gate in-silico BCI venture readiness audit chaining physics, silicon, "
            "RF, HIL, DHR, GLP, SIV, payer, and post-market models. Not clinical efficacy or FDA clearance."
        ),
    }
    payload["master_certificate_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
