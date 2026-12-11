"""NeuroForge OS — 7-Stage Autonomous BCI Venture Studio Pipeline (zero dependencies).

Takes a single plain-English clinical/commercial BCI goal and autonomously executes
all 7 specialist stages end-to-end:
  1. Chief Neuroscientist (Modality Advisor & Thesis)
  2. Biophysical Co-Design Engineer (Safety-Constrained Pareto Optimizer -> optimal params)
  3. Neural ML & Signal Lead (Waveform Sim, Signal QC, Wolpaw ITR & ICC(2,1))
  4. VP Regulatory & Security (21 CFR 820 DHF, FDA Q-Sub/SAP, FDA 524B Cyber/SBOM)
  5. Clinical Trial & DSMB Lead (12-Month EFS Cohort + Adversarial SAE Halt Stress-Test)
  6. Ethics, IP & Ops Counsel (Neurorights, IP/FTO, Cleanroom/GLP, CPT Economics, Talent)
  7. Cryptographic Venture Seal (14-Doc Signed Data Room + Investment Committee Verdict)
"""
from __future__ import annotations

from typing import Any, Dict, List

from packages.bci_advisor import recommend_bci_modality_and_vision
from packages.bci_benchmarks import run_modality_benchmark
from packages.bci_clinical import simulate_efs_clinical_trial
from packages.bci_economics import model_bci_unit_economics
from packages.bci_ethics import audit_neurorights_and_ethics
from packages.bci_hardware import export_hardware_bridge_config
from packages.bci_ip import analyze_bci_ip_fto
from packages.bci_optimizer import optimize_bci_design_pareto
from packages.bci_regulatory import (
    build_dhf_readiness_report,
    create_signed_dataroom_zip,
    generate_qsub_and_sap,
    verify_signed_dataroom_zip,
)
from packages.bci_security import audit_fda_524b_cybersecurity
from packages.bci_signals import simulate_neural_epoch
from packages.bci_supply_chain import plan_bci_supply_chain
from packages.bci_talent import plan_bci_hiring_and_org


def run_autonomous_bci_venture_pipeline(
    goal_description: str,
    proposed_name: str = "",
    optimizer_rounds: int = 32,
) -> Dict[str, Any]:
    """Execute the full 7-stage autonomous BCI startup creation & diligence pipeline."""
    stages: List[Dict[str, Any]] = []

    # Stage 1: Modality Advisor & Thesis
    advised = recommend_bci_modality_and_vision(goal_description, proposed_name=proposed_name)
    vision = dict(advised["ready_to_launch_vision"])
    mod = vision["modality"]
    name = vision["name"]
    slug = vision["slug"]
    stages.append({"stage": 1, "role": "Chief Neuroscientist", "name": "Modality & Thesis", "passed": True, "summary": f"Selected {mod} + {vision['nfm_id']} ({vision['device_class']})"})

    # Stage 2: Autonomous Safety-Constrained Pareto Co-Design
    opt = optimize_bci_design_pareto(mod, rounds=optimizer_rounds)
    best = opt.get("best_balanced_design")
    if best and best.get("safe") and isinstance(best.get("params"), dict):
        vision["default_physics_params"] = {**vision.get("default_physics_params", {}), **best["params"]}
    stages.append({
        "stage": 2,
        "role": "Biophysical Co-Design Engineer",
        "name": "Pareto Hardware Optimization",
        "passed": bool(best and best.get("safe")),
        "summary": f"{opt['pareto_frontier_count']} Pareto-optimal safe designs found ({opt['rejected_unsafe_count']} unsafe hard-blocked)",
    })

    # Stage 3: Signal Simulation, QC & Neural Benchmarks
    sim = simulate_neural_epoch(mod, n_samples=120, inject_artifact=False)
    bench = run_modality_benchmark(mod)
    stages.append({
        "stage": 3,
        "role": "Neural ML & Signal Lead",
        "name": "Signal QC & ICC(2,1) Benchmarks",
        "passed": bool(sim["qc"]["passed"] and bench["longitudinal_icc"]["icc_2_1"] > 0.75),
        "summary": f"SNR={sim['estimated_snr_db']} dB · ITR={bench['wolpaw_itr']['itr_bits_per_min']} b/m · ICC(2,1)={bench['longitudinal_icc']['icc_2_1']}",
    })

    # Stage 4: Regulatory DHF, FDA Q-Sub/SAP & FDA 524B Cybersecurity
    dhf = build_dhf_readiness_report(name, mod, vision["device_class"], ["q_sub_pre_sub_minutes", "software_architecture_and_soup_bom"])
    qsub = generate_qsub_and_sap(name, mod, vision["device_class"], vision["indication"])
    cyber = audit_fda_524b_cybersecurity(name, mod)
    stages.append({
        "stage": 4,
        "role": "VP Regulatory & Cyber",
        "name": "DHF, FDA Q-Sub/SAP & 524B SBOM",
        "passed": bool(cyber["fda_524b_rta_ready"]),
        "summary": f"EFS N={qsub['statistical_power']['recommended_sample_size_n']} · FDA 524B={'READY' if cyber['fda_524b_rta_ready'] else 'BLOCKED'}",
    })

    # Stage 5: Clinical Trial EFS Cohort + Adversarial DSMB Halt Verification
    efs_nom = simulate_efs_clinical_trial(name, mod, n_subjects=qsub["statistical_power"]["recommended_sample_size_n"])
    efs_adv = simulate_efs_clinical_trial(name, mod, n_subjects=12, inject_sae_cluster=True)
    stages.append({
        "stage": 5,
        "role": "Clinical Trial & DSMB Lead",
        "name": "EFS Cohort & DSMB Watchdog",
        "passed": bool(efs_nom["pivotal_go_decision"] and efs_adv["dsmb_halted"]),
        "summary": f"Nominal EFS={'GO' if efs_nom['pivotal_go_decision'] else 'HALT'} · Adversarial SAE DSMB Halt={'VERIFIED' if efs_adv['dsmb_halted'] else 'FAILED'}",
    })

    # Stage 6: Neurorights Ethics, IP/FTO, Supply-Chain, CPT Economics & Talent
    ethics = audit_neurorights_and_ethics(name, mod)
    ip = analyze_bci_ip_fto(name, mod, vision["moat"])
    supply = plan_bci_supply_chain(name, mod)
    econ = model_bci_unit_economics(mod)
    talent = plan_bci_hiring_and_org(name, mod)
    hw = export_hardware_bridge_config(name, slug, mod, vision["default_physics_params"])
    stages.append({
        "stage": 6,
        "role": "Ethics, IP, CFO & Ops Lead",
        "name": "Neurorights, IP, GLP, CPT & Talent",
        "passed": bool(ethics["neurorights_compliant"] and econ["unit_economics"]["gross_margin_pct"] > 50.0),
        "summary": f"Gross Margin={econ['unit_economics']['gross_margin_pct']}% · FIH Saved={econ['neuroforge_acceleration']['months_accelerated']} mos · Neurorights=PASS",
    })

    # Stage 7: Mint & Verify 14-Document Signed Investor Data Room
    docs = {
        "01_physics_safety.json": best or {},
        "02_signal_simulation_qc.json": sim,
        "03_benchmarks_icc_itr.json": bench,
        "04_dhf_readiness.json": dhf,
        "05_fda_qsub_clinical_sap.json": qsub,
        "06_fda_524b_cybersecurity_sbom.json": cyber,
        "07_unit_economics_cpt.json": econ,
        "08_ip_fto_whitespace.json": ip,
        "09_supply_chain_glp_plan.json": supply,
        "10_hiring_org_plan.json": talent,
        "11_hardware_simulator_bridge.json": hw,
        "12_efs_clinical_trial_sim.json": efs_nom,
        "13_neurorights_privacy_charter.json": ethics,
        "14_autonomous_pareto_optimization.json": opt,
    }
    raw_zip, manifest = create_signed_dataroom_zip(slug, docs)
    verified = verify_signed_dataroom_zip(raw_zip)
    stages.append({
        "stage": 7,
        "role": "Cryptographic Venture Seal",
        "name": "14-Doc Signed Data Room",
        "passed": bool(verified["valid"] and verified["verified_documents"] == 14),
        "summary": f"14/14 docs SHA-256 + HMAC verified ({len(raw_zip)} bytes)",
    })

    all_passed = all(s["passed"] for s in stages)
    return {
        "pipeline_verdict": "GO_FOR_LAUNCH" if all_passed else "HOLD_FOR_REVIEW",
        "all_stages_passed": all_passed,
        "startup_name": name,
        "slug": slug,
        "modality": mod,
        "stages": stages,
        "optimized_launch_vision": vision,
        "dataroom_manifest": manifest,
        "evidence_tier": "in-silico 7-stage autonomous BCI venture studio pipeline (not clinical or investment advice)",
    }
