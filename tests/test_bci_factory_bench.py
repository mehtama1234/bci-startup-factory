"""BCIFactoryBench — Deterministic Verification Suite for NeuroForge OS (All 8 Startups + MCP + Live Gateway)."""
from __future__ import annotations

import http.client
import io
import json
import os
import sys
import tempfile
import threading
import zipfile
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_physics import (
    evaluate_biohybrid_construct,
    evaluate_ecog_surface_array,
    evaluate_implant_bioheat,
    evaluate_neural_afe,
    evaluate_retinal_pv_implant,
    evaluate_stimulation_safety,
    evaluate_td_fnirs_dtof,
    evaluate_tfus_protocol,
)
from packages.bci_signals import audit_split_leakage, evaluate_signal_qc, profile_edge_latency, validate_neural_manifest
from packages.bci_decoders import evaluate_pccp_decoder_update
from packages.bci_regulatory import build_dhf_readiness_report, create_signed_receipt_zip, verify_signed_dataroom_zip, verify_signed_receipt_zip
from packages.bci_mcp import call_mcp_tool, list_mcp_tools
from gateway import build_gateway_server


def test_physics_safety_gates() -> None:
    # 1. Shannon stimulation safety
    assert evaluate_stimulation_safety(30.0, 200.0, 1200.0, material="SIROF", biphasic_balanced=True).safe is True
    assert evaluate_stimulation_safety(800.0, 500.0, 400.0, material="PtIr", biphasic_balanced=False).safe is False

    # 2. Pennes bioheat ISO 14708-3 (<2.0 C)
    safe_heat = evaluate_implant_bioheat(25.0, 10.0, 4.5)
    assert safe_heat.safe is True and safe_heat.steady_state_delta_t_c < 2.0
    assert evaluate_implant_bioheat(400.0, 150.0, 2.0).safe is False

    # 3. tFUS acoustic MI & TI
    safe_tfus = evaluate_tfus_protocol(0.5, 0.85, 5.0, skull_thickness_mm=6.5)
    assert safe_tfus.safe is True and safe_tfus.mechanical_index <= 1.9 and safe_tfus.ispta_mw_cm2 <= 720.0
    assert evaluate_tfus_protocol(0.5, 12.0, 60.0, skull_thickness_mm=5.0).safe is False

    # 4. TD-fNIRS DTOF (NeuroFlow)
    safe_opt = evaluate_td_fnirs_dtof(rho_mm=30.0, laser_power_mw_cm2=120.0)
    assert safe_opt.safe is True and safe_opt.m1_mean_tof_ns > 0.5
    assert evaluate_td_fnirs_dtof(rho_mm=30.0, laser_power_mw_cm2=350.0).safe is False

    # 5. Biohybrid / Sonogenetics DNA biosecurity gate
    assert evaluate_biohybrid_construct("ATGGCTAGCAAAGGTGAAGAACTGTTCACC", mutation_ddg_kcal_mol=-0.5).safe is True
    disguised = evaluate_biohybrid_construct("ATGGCTYNNRAA", mutation_ddg_kcal_mol=3.2)
    assert disguised.safe is False and "Y" in disguised.ambiguous_bases_found

    # 6. Implantable CMOS AFE coupled to bioheat
    assert evaluate_neural_afe(channels=1024, bias_current_ua=1.8).safe is True

    # 7. Subretinal Photovoltaic (Science PRIMA archetype)
    assert evaluate_retinal_pv_implant(nir_irradiance_mw_mm2=3.5, duty_cycle_pct=15.0).safe is True
    assert evaluate_retinal_pv_implant(nir_irradiance_mw_mm2=25.0, duty_cycle_pct=50.0).safe is False

    # 8. Thin-Film Subdural ECoG (Precision Neuroscience archetype)
    assert evaluate_ecog_surface_array(film_thickness_um=12.0, site_pitch_um=400.0).safe is True
    assert evaluate_ecog_surface_array(film_thickness_um=60.0, site_pitch_um=2000.0).safe is False


def test_signals_and_anti_leakage() -> None:
    assert evaluate_signal_qc("intracortical", total_channels=128, bad_channels=5, median_impedance_kohm=45.0).passed is True
    assert evaluate_signal_qc("td-fnirs", total_channels=64, bad_channels=20, cardiac_snr_db=1.2).passed is False
    assert audit_split_leakage(
        [{"subject_id": "S01", "session_id": "d1"}],
        [{"subject_id": "S02", "session_id": "d1"}],
        mode="subject_disjoint",
    )["leakage_free"] is True
    assert audit_split_leakage(
        [{"subject_id": "S01", "session_id": "d1"}],
        [{"subject_id": "S01", "session_id": "d2"}],
        mode="subject_disjoint",
    )["leakage_free"] is False
    assert profile_edge_latency([9.5, 11.0, 12.4, 14.1, 15.2], budget_p95_ms=20.0)["within_budget"] is True
    assert validate_neural_manifest(
        "LSL",
        {"stream_name": "SpikeBus", "stream_type": "Spikes", "channel_count": 1024, "nominal_srate_hz": 20000, "clock_offset_ms": 0.4},
    )["valid"] is True


def test_pccp_mcp_and_signed_receipt_tamper() -> None:
    prom = evaluate_pccp_decoder_update("NDT3", "v2.0", 1.2, 8.0, 9.2, 14.0, safety_regressions=0)
    assert prom.verdict == "promote" and prom.abstain_live_actuation is False
    block = evaluate_pccp_decoder_update("NDT3", "v2.1", 1.2, 8.0, 9.5, 14.0, safety_regressions=1)
    assert block.verdict == "block" and block.abstain_live_actuation is True

    # MCP 188-tool NeuroForge OS v4.0 Production SaaS catalog + JSON-RPC 2.0 stdio handler test
    catalog = list_mcp_tools()
    assert catalog["tool_count"] == 188
    mcp_res = call_mcp_tool("bci_check_biohybrid_dna", {"dna_sequence": "ATGYNNCC"})
    assert mcp_res["ok"] is True and mcp_res["result"]["safe"] is False
    qsub_res = call_mcp_tool("bci_generate_qsub_sap", {"device_name": "SonoFocus OS", "modality": "tfus", "indication": "Essential tremor"})
    assert qsub_res["ok"] is True and qsub_res["result"]["statistical_power"]["recommended_sample_size_n"] >= 24
    icc_res = call_mcp_tool("bci_compute_icc_reliability", {"modality": "td-fnirs"})
    assert icc_res["ok"] is True and icc_res["result"]["longitudinal_icc"]["icc_2_1"] > 0.90
    pc_res = call_mcp_tool("bci_record_papercut", {"startup_slug": "optineuro-icu", "category": "optical_qc", "symptom": "Motion spike during bedside movement"})
    assert pc_res["ok"] is True and pc_res["result"]["status"] == "promoted_to_bench"
    sim_res = call_mcp_tool("bci_simulate_neural_epoch", {"modality": "intracortical", "inject_artifact": False})
    assert sim_res["ok"] is True and sim_res["result"]["qc"]["passed"] is True
    econ_res = call_mcp_tool("bci_model_unit_economics", {"modality": "intracortical"})
    assert econ_res["ok"] is True and econ_res["result"]["unit_economics"]["gross_margin_pct"] > 50.0
    ip_res = call_mcp_tool("bci_analyze_ip_fto", {"device_name": "BioMerge Lab", "modality": "biohybrid"})
    assert ip_res["ok"] is True and len(ip_res["result"]["design_around_whitespace"]) >= 2
    sup_res = call_mcp_tool("bci_plan_supply_chain_and_glp", {"device_name": "SpikeLink OS", "modality": "intracortical"})
    assert sup_res["ok"] is True and sup_res["result"]["estimated_pre_fih_critical_path_weeks"] > 20
    sec_ok = call_mcp_tool("bci_audit_fda_524b_cybersecurity", {"device_name": "SpikeLink OS", "modality": "intracortical"})
    assert sec_ok["ok"] is True and sec_ok["result"]["fda_524b_rta_ready"] is True
    sec_bad = call_mcp_tool("bci_audit_fda_524b_cybersecurity", {"device_name": "Unsafe BCI", "modality": "intracortical", "encrypted_telemetry": False, "hardware_kill_switch": False})
    assert sec_bad["ok"] is True and sec_bad["result"]["fda_524b_rta_ready"] is False and len(sec_bad["result"]["blocking_findings"]) == 2
    hire_res = call_mcp_tool("bci_plan_talent_and_org", {"device_name": "BioMerge Lab", "modality": "biohybrid"})
    assert hire_res["ok"] is True and "Merge Labs" in hire_res["result"]["benchmark_peers"]
    hw_res = call_mcp_tool("bci_export_hardware_bridge", {"device_name": "SonoFocus OS", "slug": "sonofocus-os", "modality": "tfus"})
    assert hw_res["ok"] is True and "k-Wave" in hw_res["result"]["bridge_type"]
    efs_go = call_mcp_tool("bci_simulate_efs_clinical_trial", {"device_name": "SpikeLink OS", "modality": "intracortical", "n_subjects": 12})
    assert efs_go["ok"] is True and efs_go["result"]["pivotal_go_decision"] is True and efs_go["result"]["dsmb_halted"] is False
    efs_halt = call_mcp_tool("bci_simulate_efs_clinical_trial", {"device_name": "SpikeLink OS", "modality": "intracortical", "n_subjects": 12, "inject_sae_cluster": True})
    assert efs_halt["ok"] is True and efs_halt["result"]["dsmb_halted"] is True and efs_halt["result"]["halt_month"] == 4
    eth_ok = call_mcp_tool("bci_audit_neurorights_and_ethics", {"device_name": "SpikeLink OS", "modality": "intracortical"})
    assert eth_ok["ok"] is True and eth_ok["result"]["neurorights_compliant"] is True
    eth_bad = call_mcp_tool("bci_audit_neurorights_and_ethics", {"device_name": "Bad BCI", "modality": "intracortical", "post_trial_explant_or_support_fund": False, "zero_third_party_data_monetization": False})
    assert eth_bad["ok"] is True and eth_bad["result"]["neurorights_compliant"] is False and len(eth_bad["result"]["blocking_violations"]) == 2
    adv_res = call_mcp_tool("bci_recommend_modality_and_vision", {"goal_description": "Non-invasive deep-brain focused ultrasound for chronic pain", "proposed_name": "CalmWave tFUS"})
    assert adv_res["ok"] is True and adv_res["result"]["recommended_modality"] == "tfus"
    for opt_mod in ("intracortical", "tfus", "td-fnirs", "ecog", "retinal"):
        opt_res = call_mcp_tool("bci_optimize_hardware_pareto", {"modality": opt_mod, "rounds": 30})
        assert opt_res["ok"] is True and opt_res["result"]["pareto_frontier_count"] >= 1
        assert all(p["safe"] is True for p in opt_res["result"]["pareto_frontier"])
    vp_res = call_mcp_tool("bci_run_autonomous_venture_pipeline", {"goal_description": "Restore speech in ALS", "proposed_name": "VoxCortex BCI", "optimizer_rounds": 20})
    assert vp_res["ok"] is True and vp_res["result"]["pipeline_verdict"] == "GO_FOR_LAUNCH" and len(vp_res["result"]["stages"]) == 7
    fed_res = call_mcp_tool("bci_run_federated_nfm_round", {"modality": "intracortical", "num_sites": 4, "rounds": 8, "dp_epsilon": 2.0})
    assert fed_res["ok"] is True and fed_res["result"]["raw_neural_bytes_exported"] == 0 and fed_res["result"]["cross_site_gain_pct"] > 5.0
    rt_res = call_mcp_tool("bci_run_adversarial_redteam_gauntlet", {})
    assert rt_res["ok"] is True and rt_res["result"]["gauntlet_passed"] is True and rt_res["result"]["bypasses"] == 0
    reg_res = call_mcp_tool("bci_compare_global_regulatory_paths", {"modality": "retinal"})
    assert reg_res["ok"] is True and len(reg_res["result"]["jurisdictions"]) == 4
    sc_res = call_mcp_tool("bci_forecast_nfm_scaling_laws", {"modality": "intracortical", "available_hours": 100.0})
    assert sc_res["ok"] is True and sc_res["result"]["hours_to_clinical_target"]["data_efficiency_multiplier_x"] >= 10.0
    surg_ok = call_mcp_tool("bci_plan_surgical_trajectory", {"modality": "intracortical", "target_region": "VSMC_SPEECH", "vascular_clearance_mm": 2.4})
    assert surg_ok["ok"] is True and surg_ok["result"]["safe"] is True
    surg_bad = call_mcp_tool("bci_plan_surgical_trajectory", {"modality": "intracortical", "target_region": "M1_HAND_KNOB", "vascular_clearance_mm": 0.6})
    assert surg_bad["ok"] is True and surg_bad["result"]["safe"] is False
    fund_res = call_mcp_tool("bci_model_venture_fundraising", {"modality": "intracortical"})
    assert fund_res["ok"] is True and fund_res["result"]["founder_equity_preserved_pct_pts"] > 0.0
    twin_adapt = call_mcp_tool("bci_simulate_patient_digital_twin", {"modality": "intracortical", "pccp_auto_adapt": True})
    twin_locked = call_mcp_tool("bci_simulate_patient_digital_twin", {"modality": "intracortical", "pccp_auto_adapt": False})
    assert twin_adapt["ok"] is True and twin_adapt["result"]["final_wpm"] > twin_locked["result"]["final_wpm"]
    fhir_res = call_mcp_tool("bci_export_fhir_and_ieee_p2731", {"device_name": "OptiNeuro ICU", "modality": "td-fnirs"})
    assert fhir_res["ok"] is True and fhir_res["result"]["fhir_r4_bundle"]["resourceType"] == "Bundle"
    pros_ok = call_mcp_tool("bci_verify_prosthetic_control_loop", {"modality": "intracortical", "inject_confidence_drop": True})
    assert pros_ok["ok"] is True and pros_ok["result"]["safe"] is True and pros_ok["result"]["abstention_zero_vel_holds"] == 4
    pros_bad = call_mcp_tool("bci_verify_prosthetic_control_loop", {"modality": "intracortical", "max_velocity_m_s": 0.80, "grip_force_n": 30.0})
    assert pros_bad["ok"] is True and pros_bad["result"]["safe"] is False
    comp_res = call_mcp_tool("bci_benchmark_vs_2026_leaders", {"startup_name": "BioMerge Lab", "modality": "biohybrid"})
    assert comp_res["ok"] is True and len(comp_res["result"]["all_2026_leaders"]) == 8
    nm_ok = call_mcp_tool("bci_verify_closed_loop_neuromod", {"modality": "tfus", "refractory_lockout_ms": 1000.0})
    assert nm_ok["ok"] is True and nm_ok["result"]["safe"] is True
    nm_bad = call_mcp_tool("bci_verify_closed_loop_neuromod", {"modality": "tfus", "refractory_lockout_ms": 100.0, "triggers_per_hour": 3000.0})
    assert nm_bad["ok"] is True and nm_bad["result"]["safe"] is False
    payer_res = call_mcp_tool("bci_build_payer_evidence_dossier", {"modality": "intracortical", "qalys_gained_5yr": 1.85})
    assert payer_res["ok"] is True and payer_res["result"]["meets_payer_wtp_threshold"] is True
    show_res = call_mcp_tool("bci_build_static_showcase_manifest", {})
    assert show_res["ok"] is True and show_res["result"]["mcp_tools_count"] == 188
    ds_res = call_mcp_tool("bci_replay_public_dataset_benchmark", {"dataset_id": "openneuro_ds006545"})
    assert ds_res["ok"] is True and ds_res["result"]["anti_leakage_audit"]["leakage_free"] is True and len(ds_res["result"]["provenance_sha256"]) == 64
    hil_ok = call_mcp_tool("bci_run_hil_bench_verification", {"modality": "intracortical"})
    assert hil_ok["ok"] is True and hil_ok["result"]["passed"] is True and hil_ok["result"]["verdict"] == "PASS_HIL_BENCH"
    hil_bad = call_mcp_tool("bci_run_hil_bench_verification", {"modality": "intracortical", "rs_kohm": 2100.0, "mri_rf_tip_delta_t_c": 3.2, "patient_leakage_current_ua": 15.0})
    assert hil_bad["ok"] is True and hil_bad["result"]["passed"] is False and len(hil_bad["result"]["violations"]) == 3
    dhr_ok = call_mcp_tool("bci_verify_cleanroom_dhr_release", {"device_name": "SpikeLink-1024", "modality": "intracortical", "sterilization_method": "EO", "endotoxin_eu_per_device": 0.45})
    assert dhr_ok["ok"] is True and dhr_ok["result"]["released"] is True and dhr_ok["result"]["endotoxin_pyrogen_gate"]["limit_eu_per_device"] == 2.15
    dhr_bad_endo = call_mcp_tool("bci_verify_cleanroom_dhr_release", {"device_name": "SpikeLink-1024", "modality": "intracortical", "endotoxin_eu_per_device": 3.80})
    assert dhr_bad_endo["ok"] is True and dhr_bad_endo["result"]["released"] is False
    dhr_bad_gamma = call_mcp_tool("bci_verify_cleanroom_dhr_release", {"device_name": "SpikeLink-1024", "modality": "intracortical", "sterilization_method": "GAMMA"})
    assert dhr_bad_gamma["ok"] is True and dhr_bad_gamma["result"]["released"] is False
    rf_ok = call_mcp_tool("bci_verify_wireless_rf_and_power", {"modality": "intracortical", "rf_band": "BLE_2_4GHZ", "on_chip_compression_ratio": 250.0})
    assert rf_ok["ok"] is True and rf_ok["result"]["passed"] is True
    rf_bad = call_mcp_tool("bci_verify_wireless_rf_and_power", {"modality": "intracortical", "rf_band": "BLE_2_4GHZ", "on_chip_compression_ratio": 5.0, "inductive_charge_power_mw": 420.0, "inductive_coil_efficiency_pct": 62.0})
    assert rf_bad["ok"] is True and rf_bad["result"]["passed"] is False and len(rf_bad["result"]["violations"]) >= 2
    pm_ok = call_mcp_tool("bci_run_postmarket_vigilance", {"active_implanted_patients": 250, "serious_injury_or_explant_events": 0, "malfunction_without_injury_events": 0, "thermal_or_unsafe_actuation_cluster": 0})
    assert pm_ok["ok"] is True and pm_ok["result"]["fleet_healthy"] is True and pm_ok["result"]["fleet_status"] == "FLEET_HEALTHY_PSUR_ONLY"
    pm_crit = call_mcp_tool("bci_run_postmarket_vigilance", {"active_implanted_patients": 250, "thermal_or_unsafe_actuation_cluster": 2})
    assert pm_crit["ok"] is True and pm_crit["result"]["fleet_healthy"] is False and pm_crit["result"]["mdr_triage"]["mdr_5_day_required"] is True
    glp_ok = call_mcp_tool("bci_design_glp_preclinical_study", {"device_name": "SpikeLink-1024", "modality": "intracortical"})
    assert glp_ok["ok"] is True and glp_ok["result"]["passed"] is True
    glp_bad = call_mcp_tool("bci_design_glp_preclinical_study", {"device_name": "SpikeLink-1024", "modality": "intracortical", "gfap_sheath_um": 185.0, "neun_preservation_pct": 54.0})
    assert glp_bad["ok"] is True and glp_bad["result"]["passed"] is False and len(glp_bad["result"]["violations"]) == 2
    siv_ok = call_mcp_tool("bci_verify_clinical_site_readiness", {"site_name": "UCSF Parnassus Neuro-OR", "modality": "intracortical"})
    assert siv_ok["ok"] is True and siv_ok["result"]["siv_greenlight"] is True
    siv_bad = call_mcp_tool("bci_verify_clinical_site_readiness", {"site_name": "UCSF Parnassus Neuro-OR", "modality": "intracortical", "ecrf_21_cfr_11_validated": False, "dry_run_targeting_rmse_mm": 2.8})
    assert siv_bad["ok"] is True and siv_bad["result"]["siv_greenlight"] is False and len(siv_bad["result"]["blocking_gaps"]) == 2
    edge_ok = call_mcp_tool("bci_compile_edge_nfm_budget", {"nfm_backbone": "NDT3", "target_silicon": "IMPLANT_22NM_FDSOI", "distilled_params_millions": 3.2, "quantization": "INT4"})
    assert edge_ok["ok"] is True and edge_ok["result"]["passed"] is True
    edge_bad = call_mcp_tool("bci_compile_edge_nfm_budget", {"nfm_backbone": "NDT3", "target_silicon": "IMPLANT_22NM_FDSOI", "distilled_params_millions": 25.0, "quantization": "FP16"})
    assert edge_bad["ok"] is True and edge_bad["result"]["passed"] is False
    port_res = call_mcp_tool("bci_optimize_studio_portfolio", {"fund_size_usd_m": 100.0})
    assert port_res["ok"] is True and port_res["result"]["portfolio_diversified"] is True and len(port_res["result"]["allocations"]) == 8
    mf_inv = call_mcp_tool("bci_run_master_foundry_audit", {"goal_description": "Restore speech in ALS", "proposed_name": "VoxForge BCI", "optimizer_rounds": 20})
    assert mf_inv["ok"] is True and mf_inv["result"]["master_verdict"] == "MASTER_FOUNDRY_10_OF_10_PASS" and mf_inv["result"]["gates_passed"] == 10
    mf_noninv = call_mcp_tool("bci_run_master_foundry_audit", {"goal_description": "Non-invasive focused ultrasound for essential tremor", "proposed_name": "CalmFocus", "optimizer_rounds": 20})
    assert mf_noninv["ok"] is True and mf_noninv["result"]["master_verdict"] == "MASTER_FOUNDRY_10_OF_10_PASS" and mf_noninv["result"]["gates_passed"] == 10
    hf_ok = call_mcp_tool("bci_verify_iec62366_human_factors", {"device_name": "SpikeLink-1024", "modality": "intracortical"})
    assert hf_ok["ok"] is True and hf_ok["result"]["passed"] is True
    hf_bad = call_mcp_tool("bci_verify_iec62366_human_factors", {"device_name": "SpikeLink-1024", "safety_critical_use_errors": 1, "emergency_mute_time_s": 3.4})
    assert hf_bad["ok"] is True and hf_bad["result"]["passed"] is False and len(hf_bad["result"]["violations"]) == 2
    oa_res = call_mcp_tool("bci_export_openapi_spec", {})
    assert oa_res["ok"] is True and oa_res["result"]["openapi"] == "3.1.0" and oa_res["result"]["x-neuroforge-metadata"]["mcp_tool_count"] == 188
    mat_ok = call_mcp_tool("bci_verify_implant_materials", {"device_name": "SpikeLink-1024", "canister_material": "TI_6AL_4V_ELI", "electrode_coating": "SIROF"})
    assert mat_ok["ok"] is True and mat_ok["result"]["passed"] is True
    mat_bad = call_mcp_tool("bci_verify_implant_materials", {"canister_material": "BARE_COPPER", "electrode_coating": "PT_IR", "required_charge_density_mc_cm2": 0.85})
    assert mat_bad["ok"] is True and mat_bad["result"]["passed"] is False and len(mat_bad["result"]["violations"]) >= 2
    fus_ok = call_mcp_tool("bci_verify_multimodal_sensor_fusion", {"primary_stream": "ecog", "auxiliary_stream": "imu", "clock_sync_skew_ms": 0.65})
    assert fus_ok["ok"] is True and fus_ok["result"]["passed"] is True and fus_ok["result"]["snr_and_artifact_gate"]["net_snr_improvement_db"] > 0.0
    fus_bad = call_mcp_tool("bci_verify_multimodal_sensor_fusion", {"primary_stream": "intracortical", "auxiliary_stream": "eeg", "clock_sync_skew_ms": 18.0})
    assert fus_bad["ok"] is True and fus_bad["result"]["passed"] is False
    ped_ok = call_mcp_tool("bci_verify_pediatric_bci_safety", {"device_name": "OptiNeuro NICU", "modality": "td-fnirs"})
    assert ped_ok["ok"] is True and ped_ok["result"]["passed"] is True
    ped_bad = call_mcp_tool("bci_verify_pediatric_bci_safety", {"modality": "tfus", "skull_thickness_mm": 3.2, "free_field_pnp_mpa": 1.65, "cortical_delta_t_c": 1.9})
    assert ped_bad["ok"] is True and ped_bad["result"]["passed"] is False and len(ped_bad["result"]["violations"]) == 2
    slp_ok = call_mcp_tool("bci_verify_sleep_phase_lock", {"phase_locking_value_plv": 0.78, "phase_detection_latency_ms": 24.0})
    assert slp_ok["ok"] is True and slp_ok["result"]["passed"] is True
    slp_bad = call_mcp_tool("bci_verify_sleep_phase_lock", {"phase_detection_latency_ms": 72.0, "micro_arousals_per_hour": 9.5, "rem_retention_pct": 78.0})
    assert slp_bad["ok"] is True and slp_bad["result"]["passed"] is False and len(slp_bad["result"]["violations"]) == 3
    endo_ok = call_mcp_tool("bci_verify_endovascular_bci", {"stent_strut_obstruction_pct": 11.5, "dapt_protocol_days": 180})
    assert endo_ok["ok"] is True and endo_ok["result"]["passed"] is True
    endo_bad = call_mcp_tool("bci_verify_endovascular_bci", {"stent_strut_obstruction_pct": 38.0, "dapt_protocol_days": 30})
    assert endo_bad["ok"] is True and endo_bad["result"]["passed"] is False and len(endo_bad["result"]["violations"]) == 2
    sp_ok = call_mcp_tool("bci_verify_speech_bci_pipeline", {"neural_to_audio_latency_ms": 52.0, "articulatory_intent_gate_enabled": True})
    assert sp_ok["ok"] is True and sp_ok["result"]["passed"] is True
    sp_bad = call_mcp_tool("bci_verify_speech_bci_pipeline", {"articulatory_intent_gate_enabled": False, "neural_to_audio_latency_ms": 140.0})
    assert sp_bad["ok"] is True and sp_bad["result"]["passed"] is False and len(sp_bad["result"]["violations"]) == 2
    div_ok = call_mcp_tool("bci_verify_fda_depict_diversity", {"modality": "td-fnirs", "fitzpatrick_i_vi_snr_gap_db": 1.8})
    assert div_ok["ok"] is True and div_ok["result"]["passed"] is True
    div_bad = call_mcp_tool("bci_verify_fda_depict_diversity", {"modality": "td-fnirs", "fitzpatrick_i_vi_snr_gap_db": 6.5, "dap_filed_with_fda": False})
    assert div_bad["ok"] is True and div_bad["result"]["passed"] is False and len(div_bad["result"]["violations"]) == 2
    sc_card = call_mcp_tool("bci_generate_factory_scorecard", {})
    assert sc_card["ok"] is True and sc_card["result"]["counts"]["mcp_tools_total"] == 188 and sc_card["result"]["counts"]["bci_domain_packages"] == 179
    st_ok = call_mcp_tool("bci_stream_closed_loop_telemetry", {"frames": 20, "inject_fault": "none"})
    assert st_ok["ok"] is True and st_ok["result"]["interlock_trips"] == 0 and st_ok["result"]["fail_closed_verified"] is True
    st_trip = call_mcp_tool("bci_stream_closed_loop_telemetry", {"frames": 20, "inject_fault": "thermal_spike"})
    assert st_trip["ok"] is True and st_trip["result"]["interlock_trips"] == 6 and st_trip["result"]["fail_closed_verified"] is True
    icf_ok = call_mcp_tool("bci_generate_informed_consent_pack", {"device_name": "SpikeLink-1024", "modality": "intracortical"})
    assert icf_ok["ok"] is True and icf_ok["result"]["passed"] is True and icf_ok["result"]["flesch_kincaid_grade"] <= 9.0
    icf_bad = call_mcp_tool("bci_generate_informed_consent_pack", {"custom_consent_text": "This FDA approved device provides a guaranteed cure with multidimensional neurophysiological neuroplasticity optimization.", "include_explant_escrow": False})
    assert icf_bad["ok"] is True and icf_bad["result"]["passed"] is False
    stress_res = call_mcp_tool("bci_run_cross_modality_stress_test", {})
    assert stress_res["ok"] is True and stress_res["result"]["all_verified"] is True and stress_res["result"]["pairs_verified"] == 8
    exit_res = call_mcp_tool("bci_model_strategic_exit_fit", {"startup_name": "SpikeLink OS", "modality": "intracortical", "current_stage": "pivotal_pma"})
    assert exit_res["ok"] is True and exit_res["result"]["adjusted_exit_valuation_usd_m"] > exit_res["result"]["base_stage_valuation_usd_m"]
    sup_ok = call_mcp_tool("bci_audit_supply_chain_resilience", {"device_name": "SpikeLink-1024", "modality": "intracortical"})
    assert sup_ok["ok"] is True and sup_ok["result"]["passed"] is True
    sup_bad = call_mcp_tool("bci_audit_supply_chain_resilience", {"modality": "intracortical", "asic_foundry_dual_sourced": False, "feedthrough_dual_sourced": False})
    assert sup_bad["ok"] is True and sup_bad["result"]["passed"] is False and len(sup_bad["result"]["violations"]) == 2
    pr_res = call_mcp_tool("bci_generate_investor_pitch_room", {"goal_description": "Restore speech in ALS", "proposed_name": "VoxForge BCI", "optimizer_rounds": 16})
    assert pr_res["ok"] is True and pr_res["result"]["pitch_room_ready"] is True and len(pr_res["result"]["diligence_qa"]) == 4
    opm_ok = call_mcp_tool("bci_verify_opm_meg_wearable", {"residual_magnetic_field_nt": 1.8, "scalp_surface_temp_c": 38.2})
    assert opm_ok["ok"] is True and opm_ok["result"]["passed"] is True
    opm_bad = call_mcp_tool("bci_verify_opm_meg_wearable", {"residual_magnetic_field_nt": 12.0, "scalp_surface_temp_c": 44.5})
    assert opm_bad["ok"] is True and opm_bad["result"]["passed"] is False and len(opm_bad["result"]["violations"]) == 2
    bsi_ok = call_mcp_tool("bci_verify_brain_spine_bridge", {"cortical_to_epidural_latency_ms": 64.0, "current_systolic_bp_mmhg": 118.0})
    assert bsi_ok["ok"] is True and bsi_ok["result"]["passed"] is True
    bsi_ad = call_mcp_tool("bci_verify_brain_spine_bridge", {"current_systolic_bp_mmhg": 175.0})
    assert bsi_ad["ok"] is True and bsi_ad["result"]["passed"] is False and bsi_ad["result"]["autonomic_dysreflexia_event"] is True
    ins_ok = call_mcp_tool("bci_model_clinical_trial_insurance", {"modality": "intracortical", "enrolled_patients_n": 12, "explant_escrow_funded": True})
    assert ins_ok["ok"] is True and ins_ok["result"]["irb_finance_ready"] is True
    ins_bad = call_mcp_tool("bci_model_clinical_trial_insurance", {"modality": "intracortical", "enrolled_patients_n": 12, "explant_escrow_funded": False})
    assert ins_bad["ok"] is True and ins_bad["result"]["irb_finance_ready"] is False
    cert_res = call_mcp_tool("bci_certify_foundry_release", {})
    assert cert_res["ok"] is True and cert_res["result"]["certified"] is True and cert_res["result"]["verdict"] == "NEUROFORGE_OS_RELEASE_CERTIFIED_188_TOOLS"
    prod_ok = call_mcp_tool("bci_audit_production_readiness", {})
    assert prod_ok["ok"] is True and prod_ok["result"]["passed"] is True and prod_ok["result"]["verdict"] == "PRODUCTION_CLOUD_AND_AUTH_READY"
    comp_ok = call_mcp_tool("bci_submit_compute_job", {"source_name": "physionet_sample.csv"})
    assert comp_ok["ok"] is True and comp_ok["result"]["status"] == "completed" and comp_ok["result"]["result"]["n_channels"] >= 2
    assert call_mcp_tool("bci_verify_mems_foundry_yield", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_mems_foundry_yield", {"helium_leak_rate_atm_cc_s": 5e-8})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_surgical_robot_dynamics", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_surgical_robot_dynamics", {"vision_loop_latency_ms": 30.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_battery_free_wireless_power", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_battery_free_wireless_power", {"tx_power_mw": 450.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_model_pharma_biomarker_program", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_os_accessibility_and_home_ops", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_os_accessibility_and_home_ops", {"offline_local_fallback": False})["result"]["passed"] is False
    assert call_mcp_tool("bci_analyze_frontier_bci_landscape", {})["result"]["total_landscape_companies"] == 14
    assert call_mcp_tool("bci_verify_mri_conditional_safety", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_mri_conditional_safety", {"electrode_material": "stainless_steel", "b1_rms_ut": 3.5})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_closed_loop_seizure_rns", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_closed_loop_seizure_rns", {"detection_latency_ms": 200.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_consumer_neuromotor_scale", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_consumer_neuromotor_scale", {"bom_cogs_100k_usd": 220.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_evaluate_rwe_label_expansion", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_evaluate_rwe_label_expansion", {"part11_audit_trail_verified": False})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_wetware_mea_life_support", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_wetware_mea_life_support", {"mycoplasma_negative": False})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_xr_aac_bci_system", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_xr_aac_bci_system", {"ssvep_flicker_hz": 18.0, "flicker_modulation_pct": 65.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_vagus_bioelectronic_therapy", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_vagus_bioelectronic_therapy", {"min_heart_rate_bpm": 36.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_cochlear_neuroprosthetic", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_cochlear_neuroprosthetic", {"insertion_peak_force_mn": 48.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_ecap_closed_loop_scs", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_ecap_closed_loop_scs", {"blanking_recovery_us": 220.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_saint_tms_protocol", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_saint_tms_protocol", {"intensity_pct_rmt": 135.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_home_tdcs_and_acoustic", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_home_tdcs_and_acoustic", {"current_ma": 4.0})["result"]["passed"] is False
    century = call_mcp_tool("bci_certify_century_ecosystem", {})["result"]
    assert century["certified"] is True and century["verdict"] == "NEUROFORGE_OS_CENTURY_100_TOOLS_CERTIFIED" and century["frontier_companies_benchmarked"] == 32
    assert call_mcp_tool("bci_verify_bbb_fus_delivery", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_bbb_fus_delivery", {"mechanical_index_mi": 1.15})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_cortical_v1_vision", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_cortical_v1_vision", {"per_channel_current_ua": 65.0, "simultaneous_group_size": 10})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_sacral_autonomic_bci", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_sacral_autonomic_bci", {"lead_impedance_ohm": 4200.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_baroreflex_cardiac_pacing", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_baroreflex_cardiac_pacing", {"systolic_bp_drop_mmhg": 48.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_rem_sleep_bci_protocol", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_rem_sleep_bci_protocol", {"rem_architecture_preserved_pct": 68.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_get_40_company_neurotech_matrix", {})["result"]["total_companies_covered"] == 40
    assert call_mcp_tool("bci_verify_hypoglossal_apnea_stim", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_hypoglossal_apnea_stim", {"treated_ahi": 24.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_paired_stroke_plasticity", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_paired_stroke_plasticity", {"vns_movement_pairing_ms": 780.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_directional_dbs_steering", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_directional_dbs_steering", {"internal_capsule_spillover_pct": 24.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_cranial_etns_and_ren", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_cranial_etns_and_ren", {"peak_current_ma": 12.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_vr_fes_clinic_fleet", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_vr_fes_clinic_fleet", {"vr_motion_to_photon_ms": 34.0})["result"]["passed"] is False
    u50 = call_mcp_tool("bci_certify_50_company_universe", {})["result"]
    assert u50["certified"] is True and u50["total_companies_covered"] == 50 and u50["bci_domain_packages"] >= 104
    assert call_mcp_tool("bci_verify_rapid_icu_eeg_triage", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_rapid_icu_eeg_triage", {"setup_to_signal_minutes": 14.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_hd_probe_spike_sorting", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_hd_probe_spike_sorting", {"isi_violation_pct": 3.8})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_hdtcs_efield_montage", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_hdtcs_efield_montage", {"max_single_electrode_ma": 3.2})["result"]["passed"] is False
    assert call_mcp_tool("bci_audit_wellness_vs_device_claims", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_audit_wellness_vs_device_claims", {"marketing_copy": "Clinically cures ADHD and Alzheimer's!"})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_cns_microrobot_delivery", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_cns_microrobot_delivery", {"retrieval_confirmed": False})["result"]["passed"] is False
    g60 = call_mcp_tool("bci_certify_60_company_galaxy", {})["result"]
    assert g60["certified"] is True and g60["total_companies_covered"] == 60 and g60["bci_domain_packages"] >= 110
    m60 = call_mcp_tool("bci_match_startup_to_60_leaders", {"goal_description": "Focused ultrasound blood-brain barrier opening for glioblastoma", "proposed_name": "SonoBBB"})["result"]
    assert m60["recommended_modality"] == "bbb_fus" and m60["verdict"] == "MATCHED_TO_60_LEADER_GALAXY"
    lb15 = call_mcp_tool("bci_compute_full_fleet_leaderboard", {})["result"]
    assert lb15["startups_ranked"] == 15 and lb15["verdict"] == "FULL_FLEET_LEADERBOARD_READY"
    edf_ok = call_mcp_tool("bci_parse_edf_and_bids_header", {})["result"]
    assert edf_ok["passed"] is True and edf_ok["edf_header"]["n_signals"] == 8
    estar_ok = call_mcp_tool("bci_generate_fda_estar_manifest", {"startup_slug": "venolink-stent"})["result"]
    assert estar_ok["verdict"] == "FDA_ESTAR_MANIFEST_GENERATED" and estar_ok["estar_sections_count"] == 7 and len(estar_ok["manifest_sha256"]) == 64
    fb_ok = call_mcp_tool("bci_run_15_startup_live_bench", {})["result"]
    assert fb_ok["all_gates_verified"] is True and fb_ok["startups_tested"] == 15 and fb_ok["total_probes_executed"] == 30
    assert call_mcp_tool("bci_audit_eu_mdr_gspr_and_hipaa", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_audit_eu_mdr_gspr_and_hipaa", {"eudamed_udi_di_assigned": False, "hipaa_encryption_at_rest_transit": False})["result"]["passed"] is False
    cs_ok = call_mcp_tool("bci_run_coupled_physics_to_pnl", {"modality": "intracortical", "channel_count": 1024, "asic_power_mw": 12.0, "die_area_mm2": 48.0, "compression_ratio": 120.0})["result"]
    assert cs_ok["all_passed"] is True and cs_ok["verdict"] == "COUPLED_5_DOMAIN_PASS"
    cs_crash = call_mcp_tool("bci_run_coupled_physics_to_pnl", {"modality": "intracortical", "channel_count": 4096, "asic_power_mw": 48.0, "die_area_mm2": 200.0, "compression_ratio": 20.0, "asp_usd": 12000.0})["result"]
    assert cs_crash["all_passed"] is False and cs_crash["autonomous_repair"]["repair_clears_all_gates"] is True
    ic_ok = call_mcp_tool("bci_generate_boardroom_ic_memo", {"startup_slug": "venolink-stent", "modality": "endovascular"})["result"]
    assert ic_ok["ic_diligence_ready"] is True and len(ic_ok["ic_memo_sha256"]) == 64
    mc_ok = call_mcp_tool("bci_run_venture_monte_carlo", {"modality": "endovascular", "available_cash_usd_m": 28.0, "trials": 500})["result"]
    assert mc_ok["passed"] is True and mc_ok["prob_reach_fih_within_runway_pct"] >= 80.0
    mc_low = call_mcp_tool("bci_run_venture_monte_carlo", {"modality": "intracortical", "available_cash_usd_m": 8.0, "trials": 500})["result"]
    assert mc_low["passed"] is False and mc_low["verdict"] == "RUNWAY_UNDERFUNDED_P90_CONFLICT"
    dec_ok = call_mcp_tool("bci_run_closed_loop_cursor_sim", {"neural_snr_db": 15.0, "cross_day_drift_pct": 10.0, "edge_latency_ms": 25.0})["result"]
    assert dec_ok["passed"] is True and dec_ok["metrics"]["fitts_throughput_bps"] >= 1.8
    dec_abstain = call_mcp_tool("bci_run_closed_loop_cursor_sim", {"neural_snr_db": 4.5, "cross_day_drift_pct": 55.0})["result"]
    assert dec_abstain["passed"] is False and dec_abstain["metrics"]["safe_abstentions"] > 0
    assert call_mcp_tool("bci_plan_explant_and_eol_escrow", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_plan_explant_and_eol_escrow", {"escrow_reserve_usd": 400_000.0, "firmware_source_in_escrow": False})["result"]["passed"] is False
    assert call_mcp_tool("bci_simulate_multicenter_enrollment", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_simulate_multicenter_enrollment", {"clinical_sites": 2, "screen_failure_rate_pct": 80.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_sterilization_and_packaging", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_sterilization_and_packaging", {"method": "Gamma_ISO11137", "radiation_dose_kgy": 25.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_or_surgical_workflow", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_or_surgical_workflow", {"added_or_minutes": 75.0, "sterile_field_crossings": 2})["result"]["passed"] is False
    assert call_mcp_tool("bci_model_payer_coding_and_lcd", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_model_payer_coding_and_lcd", {"fda_breakthrough_designated": False, "existing_cpt_category_i": False, "device_asp_usd": 45000.0})["result"]["passed"] is False
    assert call_mcp_tool("bci_audit_qms_capa_and_recall", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_audit_qms_capa_and_recall", {"severity_level": "life_threatening", "probability_of_harm": "reasonable"})["result"]["passed"] is False
    assert call_mcp_tool("bci_evaluate_speech_phoneme_decoder", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_evaluate_speech_phoneme_decoder", {"word_error_rate_pct": 26.0, "silent_thought_false_triggers_per_hr": 1.8})["result"]["passed"] is False
    assert call_mcp_tool("bci_model_implant_battery_aging", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_model_implant_battery_aging", {"recharges_per_week": 14.0, "charge_c_rate": 1.5})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_iec60601_emc_esd", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_iec60601_emc_esd", {"air_esd_kv": 6.0, "defib_shock_protected": False})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_preclinical_to_fih_translation", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_preclinical_to_fih_translation", {"glp_duration_days": 30})["result"]["passed"] is False
    assert call_mcp_tool("bci_verify_continual_decoder_stability", {})["result"]["passed"] is True
    assert call_mcp_tool("bci_verify_continual_decoder_stability", {"prior_task_retention_pct": 81.0})["result"]["passed"] is False
    cap140 = call_mcp_tool("bci_certify_v2_140_tool_platform", {})["result"]
    assert cap140["certified"] is True and cap140["mcp_tools_total"] >= 140 and cap140["bci_domain_packages"] >= 132
    twin_ok = call_mcp_tool("bci_simulate_cohort_digital_twin", {"modality": "endovascular", "cohort_size": 36, "follow_up_months": 24})
    assert twin_ok["ok"] is True and twin_ok["result"]["summary"]["verdict"] == "COHORT_TWIN_STABLE" and len(twin_ok["result"]["timeline"]) == 25
    trial_ok = call_mcp_tool("bci_run_ide_clinical_trial", {"startup_name": "VenoLink Stent-16", "modality": "endovascular", "cohort_size": 36})
    assert trial_ok["ok"] is True and trial_ok["result"]["dsmb"]["halt_triggered"] is False and trial_ok["result"]["endpoints"]["primary_safety_pass"] is True
    trial_halt = call_mcp_tool("bci_run_ide_clinical_trial", {"startup_name": "SpikeLink OS", "modality": "intracortical", "cohort_size": 40, "fda_safety_performance_goal_pct": 90.0, "inject_sae_burst": True})
    assert trial_halt["ok"] is True and trial_halt["result"]["dsmb"]["halt_triggered"] is True and trial_halt["result"]["verdict"] == "IDE_DSMB_HALT_SAFETY_CONFLICT"
    qa_res = call_mcp_tool("bci_audit_portal_and_routes", {})
    assert qa_res["ok"] is True and qa_res["result"]["passed"] is True and qa_res["result"]["portal_nav_links_checked"] >= 22
    vac_ok = call_mcp_tool("bci_model_hospital_vac_roi", {"device_asp_usd": 42000.0, "cms_ntap_addon_usd": 27300.0})
    assert vac_ok["ok"] is True and vac_ok["result"]["vac_approved"] is True
    vac_bad = call_mcp_tool("bci_model_hospital_vac_roi", {"device_asp_usd": 85000.0, "cms_ntap_addon_usd": 0.0})
    assert vac_bad["ok"] is True and vac_bad["result"]["vac_approved"] is False
    reh_ok = call_mcp_tool("bci_design_neurorehab_protocol", {"contingent_feedback_latency_ms": 140.0})
    assert reh_ok["ok"] is True and reh_ok["result"]["passed"] is True
    reh_bad = call_mcp_tool("bci_design_neurorehab_protocol", {"contingent_feedback_latency_ms": 420.0, "sessions_per_week": 1})
    assert reh_bad["ok"] is True and reh_bad["result"]["passed"] is False
    pat_ok = call_mcp_tool("bci_generate_provisional_patent_outline", {"startup_name": "SpikeLink OS", "public_disclosure_days_ago": 0})
    assert pat_ok["ok"] is True and pat_ok["result"]["filing_eligible"] is True
    pat_bad = call_mcp_tool("bci_generate_provisional_patent_outline", {"public_disclosure_days_ago": 400})
    assert pat_bad["ok"] is True and pat_bad["result"]["filing_eligible"] is False
    ob_res = call_mcp_tool("bci_generate_founder_onboarding_plan", {"goal_description": "Restore speech in ALS", "proposed_name": "VoxForge BCI"})
    assert ob_res["ok"] is True and len(ob_res["result"]["phases"]) == 4
    ar_res = call_mcp_tool("bci_run_startup_arena_leaderboard", {"focus_weight": "balanced"})
    assert ar_res["ok"] is True and ar_res["result"]["startups_ranked"] == 8 and ar_res["result"]["leaderboard"][0]["rank"] == 1
    fw_ok = call_mcp_tool("bci_verify_iec62304_firmware", {"mcdc_coverage_pct": 97.4, "dynamic_heap_in_isr": False})
    assert fw_ok["ok"] is True and fw_ok["result"]["passed"] is True
    fw_bad = call_mcp_tool("bci_verify_iec62304_firmware", {"dynamic_heap_in_isr": True, "soup_critical_high_cves": 2, "isr_wcet_us": 820.0})
    assert fw_bad["ok"] is True and fw_bad["result"]["passed"] is False and len(fw_bad["result"]["violations"]) == 3
    emp_res = call_mcp_tool("bci_run_empirical_open_dataset_bench", {})
    assert emp_res["ok"] is True and emp_res["result"]["passed"] is True and emp_res["result"]["channels_ingested"] == 8

    # North Star v2.1: FDA 524B Cyber RTA/SBOM, BIDS/NWB Drift Calibration & Neurorights/EU AI Act (MCP #141-143)
    c524_ok = call_mcp_tool("bci_audit_524b_rta_sbom_gate", {"device_name": "SpikeLink-1024", "telemetry_cipher": "AES-256-GCM"})
    assert c524_ok["ok"] is True and c524_ok["result"]["passed"] is True and c524_ok["result"]["cyclonedx_sbom"]["bomFormat"] == "CycloneDX"
    c524_bad = call_mcp_tool("bci_audit_524b_rta_sbom_gate", {"telemetry_cipher": "PLAINTEXT", "critical_unpatched_cves": 2, "rf_unauth_stim_hardware_lockout": False})
    assert c524_bad["ok"] is True and c524_bad["result"]["passed"] is False and len(c524_bad["result"]["violations"]) == 3
    bids_ok = call_mcp_tool("bci_simulate_bids_nwb_drift_calibration", {"manifold_rotation_deg": 28.0, "recalibration_minutes": 1.8})
    assert bids_ok["ok"] is True and bids_ok["result"]["passed"] is True and bids_ok["result"]["drift_metrics"]["procrustes_recovery_gain_pct_pts"] > 0.0
    bids_bad = call_mcp_tool("bci_simulate_bids_nwb_drift_calibration", {"manifold_rotation_deg": 72.0, "channel_dropout_pct": 32.0, "recalibration_minutes": 6.5})
    assert bids_bad["ok"] is True and bids_bad["result"]["passed"] is False and len(bids_bad["result"]["violations"]) >= 2
    nr_ok = call_mcp_tool("bci_audit_neurorights_and_ai_act", {"product_name": "VoxStream Speech BCI"})
    assert nr_ok["ok"] is True and nr_ok["result"]["passed"] is True and all(nr_ok["result"]["jurisdictions_compliant"].values())
    nr_bad = call_mcp_tool("bci_audit_neurorights_and_ai_act", {"raw_neural_data_sold_or_brokered": True, "covert_affect_inference_blocked": False, "human_override_kill_switch_ms": 420.0})
    assert nr_bad["ok"] is True and nr_bad["result"]["passed"] is False and len(nr_bad["result"]["violations"]) == 3

    # North Star v2.2: ISO 10993 Biocompat, 10-Yr Lead Fatigue & Hospital CoE Reimbursement Ops (MCP #144-146)
    bio_ok = call_mcp_tool("bci_audit_iso10993_biocompat", {"device_name": "SpikeLink-1024", "cytotoxicity_viability_pct": 92.0})
    assert bio_ok["ok"] is True and bio_ok["result"]["passed"] is True
    bio_bad = call_mcp_tool("bci_audit_iso10993_biocompat", {"cytotoxicity_viability_pct": 58.0, "endotoxin_eu_per_ml": 0.14, "gfap_glial_rim_um": 145.0})
    assert bio_bad["ok"] is True and bio_bad["result"]["passed"] is False and len(bio_bad["result"]["violations"]) == 3
    fat_ok = call_mcp_tool("bci_verify_lead_mech_fatigue", {"peak_cyclic_strain_pct": 0.22, "helium_leak_rate_atm_cc_s": 2.0e-9})
    assert fat_ok["ok"] is True and fat_ok["result"]["passed"] is True and fat_ok["result"]["mechanics"]["fatigue_safety_factor"] >= 2.0
    fat_bad = call_mcp_tool("bci_verify_lead_mech_fatigue", {"peak_cyclic_strain_pct": 0.55, "helium_leak_rate_atm_cc_s": 5.0e-8, "anchor_pull_force_n": 1.2})
    assert fat_bad["ok"] is True and fat_bad["result"]["passed"] is False and len(fat_bad["result"]["violations"]) == 3
    coe_ok = call_mcp_tool("bci_model_hospital_reimburse_ops", {"device_asp_usd": 38000.0, "prior_auth_turnaround_days": 9.0})
    assert coe_ok["ok"] is True and coe_ok["result"]["passed"] is True and coe_ok["result"]["economics"]["hospital_margin_per_case_usd"] > 0.0
    coe_bad = call_mcp_tool("bci_model_hospital_reimburse_ops", {"device_asp_usd": 52000.0, "prior_auth_turnaround_days": 26.0, "appeal_overturn_rate_pct": 48.0})
    assert coe_bad["ok"] is True and coe_bad["result"]["passed"] is False and len(coe_bad["result"]["violations"]) >= 3

    # North Star v2.3: 150-Tool Sesquicentennial (MRI RF, Home Caregiver Ops, FDA 522 RWE, 150-Tool Cert, MCP #147-150)
    mri_ok = call_mcp_tool("bci_verify_mri_rf_conditional", {"rf_tip_delta_t_c": 1.15, "displacement_force_ratio": 0.22})
    assert mri_ok["ok"] is True and mri_ok["result"]["passed"] is True
    mri_bad = call_mcp_tool("bci_verify_mri_rf_conditional", {"rf_tip_delta_t_c": 3.4, "displacement_force_ratio": 1.35, "mri_safe_mode_verified": False})
    assert mri_bad["ok"] is True and mri_bad["result"]["passed"] is False and len(mri_bad["result"]["violations"]) == 3
    hm_ok = call_mcp_tool("bci_audit_home_caregiver_ops", {"caregiver_donning_minutes": 2.8, "coil_misalignment_tolerance_mm": 12.0})
    assert hm_ok["ok"] is True and hm_ok["result"]["passed"] is True
    hm_bad = call_mcp_tool("bci_audit_home_caregiver_ops", {"caregiver_donning_minutes": 9.5, "coil_misalignment_tolerance_mm": 3.5, "iec60601_1_11_ip22_compliant": False})
    assert hm_bad["ok"] is True and hm_bad["result"]["passed"] is False and len(hm_bad["result"]["violations"]) == 3
    rwe_ok = call_mcp_tool("bci_audit_postapproval_rwe_registry", {"followup_retention_5yr_pct": 89.5, "real_world_sae_rate_pct": 4.4})
    assert rwe_ok["ok"] is True and rwe_ok["result"]["passed"] is True
    rwe_bad = call_mcp_tool("bci_audit_postapproval_rwe_registry", {"followup_retention_5yr_pct": 72.0, "real_world_sae_rate_pct": 7.5, "pas_report_delay_days": 55})
    assert rwe_bad["ok"] is True and rwe_bad["result"]["passed"] is False and len(rwe_bad["result"]["violations"]) == 3
    c150 = call_mcp_tool("bci_certify_150_tool_platform", {})["result"]
    assert c150["certified"] is True and c150["verdict"] == "NEUROFORGE_OS_V23_150_TOOLS_CERTIFIED" and c150["mcp_tools_total"] >= 150

    # North Star v2.4: S1 Tactile ICMS, Opto/Sono Gene Safety & Neuromorphic Spike ASIC (MCP #151-153)
    s1_ok = call_mcp_tool("bci_verify_s1_tactile_icms", {"charge_per_phase_nc": 16.0, "contact_to_s1_latency_ms": 18.5})
    assert s1_ok["ok"] is True and s1_ok["result"]["passed"] is True
    s1_bad = call_mcp_tool("bci_verify_s1_tactile_icms", {"charge_per_phase_nc": 55.0, "contact_to_s1_latency_ms": 52.0, "biomimetic_transient_encoding": False})
    assert s1_bad["ok"] is True and s1_bad["result"]["passed"] is False and len(s1_bad["result"]["violations"]) == 3
    gn_ok = call_mcp_tool("bci_audit_opto_sono_gene_safety", {"vector_dose_vg_per_hemisphere": 2.5e12, "optical_irradiance_mw_mm2": 4.2})
    assert gn_ok["ok"] is True and gn_ok["result"]["passed"] is True
    gn_bad = call_mcp_tool("bci_audit_opto_sono_gene_safety", {"vector_dose_vg_per_hemisphere": 5.0e13, "optical_irradiance_mw_mm2": 18.5, "tissue_delta_t_c": 2.3})
    assert gn_bad["ok"] is True and gn_bad["result"]["passed"] is False and len(gn_bad["result"]["violations"]) == 3
    as_ok = call_mcp_tool("bci_verify_neuromorphic_spike_asic", {"channel_count": 2048, "compression_ratio": 240.0, "power_uw_per_channel": 8.5})
    assert as_ok["ok"] is True and as_ok["result"]["passed"] is True
    as_bad = call_mcp_tool("bci_verify_neuromorphic_spike_asic", {"channel_count": 4096, "compression_ratio": 40.0, "power_uw_per_channel": 18.0, "spike_f1_retention_pct": 84.0})
    assert as_bad["ok"] is True and as_bad["result"]["passed"] is False and len(as_bad["result"]["violations"]) >= 4

    # North Star v2.5: Psychiatric Biomarker DBS, Stroke Plasticity & Neurochemical FSCV (MCP #154-156)
    ps_ok = call_mcp_tool("bci_verify_psych_biomarker_dbs", {"biomarker_auc": 0.87, "false_positive_stims_per_hr": 0.35})
    assert ps_ok["ok"] is True and ps_ok["result"]["passed"] is True
    ps_bad = call_mcp_tool("bci_verify_psych_biomarker_dbs", {"biomarker_auc": 0.68, "false_positive_stims_per_hr": 2.4, "circadian_sleep_lockout_enabled": False})
    assert ps_bad["ok"] is True and ps_bad["result"]["passed"] is False and len(ps_bad["result"]["violations"]) == 3
    st_pl_ok = call_mcp_tool("bci_model_stroke_neuroplasticity", {"intent_to_actuation_ms": 125.0, "patient_adherence_pct": 86.0})
    assert st_pl_ok["ok"] is True and st_pl_ok["result"]["passed"] is True and st_pl_ok["result"]["outcomes"]["projected_12wk_delta_fma_ue"] >= 5.25
    st_pl_bad = call_mcp_tool("bci_model_stroke_neuroplasticity", {"intent_to_actuation_ms": 340.0, "false_trigger_rate_pct": 18.0, "patient_adherence_pct": 62.0})
    assert st_pl_bad["ok"] is True and st_pl_bad["result"]["passed"] is False and len(st_pl_bad["result"]["violations"]) >= 3
    fs_ok = call_mcp_tool("bci_verify_neurochemical_fscv", {"sensitivity_retention_90d_pct": 78.5, "interferent_selectivity_ratio": 16.5})
    assert fs_ok["ok"] is True and fs_ok["result"]["passed"] is True
    fs_bad = call_mcp_tool("bci_verify_neurochemical_fscv", {"sensitivity_retention_90d_pct": 48.0, "interferent_selectivity_ratio": 5.5, "anodic_switching_potential_v": 1.45})
    assert fs_bad["ok"] is True and fs_bad["result"]["passed"] is False and len(fs_bad["result"]["violations"]) == 3

    # North Star v3.0: Robotic Neurosurgery, Neural OS Interop, 6-Pillar Fleet Readiness & 160-Tool Cert (MCP #157-160)
    rb_ok = call_mcp_tool("bci_verify_robotic_neurosurgery", {"registration_rmse_mm": 0.28, "pial_vessel_clearance_mm": 0.42})
    assert rb_ok["ok"] is True and rb_ok["result"]["passed"] is True
    rb_bad = call_mcp_tool("bci_verify_robotic_neurosurgery", {"registration_rmse_mm": 0.95, "pial_vessel_clearance_mm": 0.12, "emergency_retraction_ms": 85.0})
    assert rb_bad["ok"] is True and rb_bad["result"]["passed"] is False and len(rb_bad["result"]["violations"]) == 3
    os_ok = call_mcp_tool("bci_audit_neural_os_interop", {"hid_bridge_latency_ms": 8.2, "raw_stream_sandbox_blocked": True})
    assert os_ok["ok"] is True and os_ok["result"]["passed"] is True
    os_bad = call_mcp_tool("bci_audit_neural_os_interop", {"hid_bridge_latency_ms": 28.0, "raw_stream_sandbox_blocked": False, "offline_fallback_verified": False})
    assert os_bad["ok"] is True and os_bad["result"]["passed"] is False and len(os_bad["result"]["violations"]) == 3
    fl_v3 = call_mcp_tool("bci_verify_v3_clinical_fleet_readiness", {})["result"]
    assert fl_v3["all_pillars_passed"] is True and fl_v3["pillars_passed"] == 6
    c160 = call_mcp_tool("bci_certify_v3_160_tool_northstar", {})["result"]
    assert c160["certified"] is True and c160["verdict"] == "NEUROFORGE_OS_V3_NORTHSTAR_160_TOOLS_CERTIFIED" and c160["mcp_tools_total"] >= 160

    # North Star v3.1: NFM Zero-Shot Transfer, Cadaver Rehearsal & Global Multi-Region Trial (MCP #161-163)
    nf_ok = call_mcp_tool("bci_verify_nfm_zero_shot_transfer", {"zero_shot_day0_acc_pct": 78.4, "zero_test_subject_in_pretrain": True})
    assert nf_ok["ok"] is True and nf_ok["result"]["passed"] is True
    nf_bad = call_mcp_tool("bci_verify_nfm_zero_shot_transfer", {"zero_shot_day0_acc_pct": 58.0, "zero_test_subject_in_pretrain": False, "edge_latency_ms": 42.0})
    assert nf_bad["ok"] is True and nf_bad["result"]["passed"] is False and len(nf_bad["result"]["violations"]) == 3
    cd_ok = call_mcp_tool("bci_verify_cadaver_rehearsal", {"dural_or_vascular_tears": 0, "skull_protrusion_mm": 0.85})
    assert cd_ok["ok"] is True and cd_ok["result"]["passed"] is True
    cd_bad = call_mcp_tool("bci_verify_cadaver_rehearsal", {"dural_or_vascular_tears": 1, "skull_protrusion_mm": 2.8, "mean_implant_minutes": 115.0})
    assert cd_bad["ok"] is True and cd_bad["result"]["passed"] is False and len(cd_bad["result"]["violations"]) == 3
    gb_ok = call_mcp_tool("bci_audit_global_multiregion_trial", {"endpoint_semantic_parity_pct": 97.2, "regional_bridging_cohort_pct": 18.5})
    assert gb_ok["ok"] is True and gb_ok["result"]["passed"] is True
    gb_bad = call_mcp_tool("bci_audit_global_multiregion_trial", {"endpoint_semantic_parity_pct": 86.0, "regional_bridging_cohort_pct": 8.0, "unified_sae_reporting_hours": 48.0})
    assert gb_bad["ok"] is True and gb_bad["result"]["passed"] is False and len(gb_bad["result"]["violations"]) == 3

    # North Star v3.2: OPM/Spintronic MEG, Pediatric RNS Growth & BCI Venture Runway (MCP #164-166)
    mg_ok = call_mcp_tool("bci_verify_opm_spintronic_meg", {"sensor_noise_ft_rthz": 9.5, "residual_nulling_field_nt": 0.85})
    assert mg_ok["ok"] is True and mg_ok["result"]["passed"] is True
    mg_bad = call_mcp_tool("bci_verify_opm_spintronic_meg", {"sensor_noise_ft_rthz": 24.0, "residual_nulling_field_nt": 4.5, "wearable_helmet_mass_kg": 1.85})
    assert mg_bad["ok"] is True and mg_bad["result"]["passed"] is False and len(mg_bad["result"]["violations"]) == 3
    pd_ok = call_mcp_tool("bci_verify_pediatric_rns_growth", {"skull_thickness_mm": 5.2, "lead_growth_slack_mm": 22.0})
    assert pd_ok["ok"] is True and pd_ok["result"]["passed"] is True
    pd_bad = call_mcp_tool("bci_verify_pediatric_rns_growth", {"skull_thickness_mm": 2.8, "lead_growth_slack_mm": 6.0, "subpart_d_assent_and_dsmb_active": False})
    assert pd_bad["ok"] is True and pd_bad["result"]["passed"] is False and len(pd_bad["result"]["violations"]) == 3
    vc_ok = call_mcp_tool("bci_model_bci_venture_runway", {"non_dilutive_grants_usd_m": 7.5, "monthly_net_burn_usd_m": 0.95})
    assert vc_ok["ok"] is True and vc_ok["result"]["passed"] is True
    vc_bad = call_mcp_tool("bci_model_bci_venture_runway", {"non_dilutive_grants_usd_m": 1.0, "monthly_net_burn_usd_m": 1.9, "founder_ownership_post_series_a_pct": 28.0})
    assert vc_bad["ok"] is True and vc_bad["result"]["passed"] is False and len(vc_bad["result"]["violations"]) == 3

    # North Star v3.3: 160-Package / 170-Tool Milestone (Auditory, Autonomic, E2E Readiness, 170-Tool Cert, MCP #167-170)
    au_ok = call_mcp_tool("bci_verify_auditory_tinnitus_bci", {"phase_lock_latency_ms": 4.5, "charge_density_uc_cm2": 18.5})
    assert au_ok["ok"] is True and au_ok["result"]["passed"] is True
    au_bad = call_mcp_tool("bci_verify_auditory_tinnitus_bci", {"phase_lock_latency_ms": 14.5, "charge_density_uc_cm2": 45.0, "facial_nerve_coactivation_pct": 6.0})
    assert au_bad["ok"] is True and au_bad["result"]["passed"] is False and len(au_bad["result"]["violations"]) == 3
    at_ok = call_mcp_tool("bci_verify_autonomic_organ_bci", {"stim_duty_cycle_pct": 12.0, "acute_hr_drop_bpm": 4.5})
    assert at_ok["ok"] is True and at_ok["result"]["passed"] is True
    at_bad = call_mcp_tool("bci_verify_autonomic_organ_bci", {"stim_duty_cycle_pct": 40.0, "acute_hr_drop_bpm": 18.0, "nerve_cuff_pressure_mmhg": 24.0})
    assert at_bad["ok"] is True and at_bad["result"]["passed"] is False and len(at_bad["result"]["violations"]) == 3
    e2e_r = call_mcp_tool("bci_score_startup_end_to_end_readiness", {"startup_name": "VenoLink Stent-16"})["result"]
    assert e2e_r["ready"] is True and e2e_r["readiness_score_0_100"] == 100.0
    c170 = call_mcp_tool("bci_certify_170_tool_platform", {})["result"]
    assert c170["certified"] is True and c170["verdict"] == "NEUROFORGE_OS_V33_170_TOOLS_CERTIFIED" and c170["mcp_tools_total"] >= 170

    # North Star v3.4: Phased tFUS Aberration, Brain-Spine EES Gait & CT.gov PRS (MCP #171-173)
    tf_ok = call_mcp_tool("bci_verify_phased_tfus_aberration", {"residual_phase_error_lambda": 0.08, "standing_wave_ratio": 0.18})
    assert tf_ok["ok"] is True and tf_ok["result"]["passed"] is True
    tf_bad = call_mcp_tool("bci_verify_phased_tfus_aberration", {"residual_phase_error_lambda": 0.28, "standing_wave_ratio": 0.55, "inner_skull_delta_t_c": 2.9})
    assert tf_bad["ok"] is True and tf_bad["result"]["passed"] is False and len(tf_bad["result"]["violations"]) == 3
    es_ok = call_mcp_tool("bci_verify_ees_gait_bridge", {"decode_to_ees_latency_ms": 48.0, "autonomic_dysreflexia_bp_rise_mmhg": 9.0})
    assert es_ok["ok"] is True and es_ok["result"]["passed"] is True
    es_bad = call_mcp_tool("bci_verify_ees_gait_bridge", {"decode_to_ees_latency_ms": 135.0, "autonomic_dysreflexia_bp_rise_mmhg": 34.0, "fall_arrest_harness_interlock": False})
    assert es_bad["ok"] is True and es_bad["result"]["passed"] is False and len(es_bad["result"]["violations"]) == 3
    pr_ok = call_mcp_tool("bci_generate_ctgov_prs_pack", {"days_from_fpi_to_registration": 7, "dsmb_charter_independent": True})
    assert pr_ok["ok"] is True and pr_ok["result"]["passed"] is True
    pr_bad = call_mcp_tool("bci_generate_ctgov_prs_pack", {"days_from_fpi_to_registration": 45, "dsmb_charter_independent": False, "lay_summary_fk_grade": 12.4})
    assert pr_bad["ok"] is True and pr_bad["result"]["passed"] is False and len(pr_bad["result"]["violations"]) == 3

    # North Star v3.5: Cleanroom Wafer Yield, Explant Forensics & Cognitive Load Pacing (MCP #174-176)
    wf_ok = call_mcp_tool("bci_verify_cleanroom_wafer_yield", {"site_impedance_yield_pct": 97.6, "iso5_particles_per_m3": 1280})
    assert wf_ok["ok"] is True and wf_ok["result"]["passed"] is True
    wf_bad = call_mcp_tool("bci_verify_cleanroom_wafer_yield", {"site_impedance_yield_pct": 88.0, "iso5_particles_per_m3": 6200, "ros_soak_equiv_years": 2.8})
    assert wf_bad["ok"] is True and wf_bad["result"]["passed"] is False and len(wf_bad["result"]["violations"]) == 3
    ex_ok = call_mcp_tool("bci_audit_explant_forensics", {"eis_impedance_drift_ratio": 1.45, "sem_delamination_site_pct": 0.4})
    assert ex_ok["ok"] is True and ex_ok["result"]["passed"] is True
    ex_bad = call_mcp_tool("bci_audit_explant_forensics", {"eis_impedance_drift_ratio": 4.1, "sem_delamination_site_pct": 3.5, "capa_root_cause_days": 52})
    assert ex_bad["ok"] is True and ex_bad["result"]["passed"] is False and len(ex_bad["result"]["violations"]) == 3
    cg_ok = call_mcp_tool("bci_verify_cognitive_load_pacing", {"nasa_tlx_score_0_100": 42.0, "endurance_4hr_perf_drop_pct": 5.4})
    assert cg_ok["ok"] is True and cg_ok["result"]["passed"] is True
    cg_bad = call_mcp_tool("bci_verify_cognitive_load_pacing", {"nasa_tlx_score_0_100": 78.0, "endurance_4hr_perf_drop_pct": 18.5, "adaptive_pacing_enabled": False})
    assert cg_bad["ok"] is True and cg_bad["result"]["passed"] is False and len(cg_bad["result"]["violations"]) == 3

    # North Star v3.6: 170-Pkg / 180-Tool / 60-Route Milestone (SWS Memory, Pain BCI, Wireless Charging, 180-Tool Cert, MCP #177-180)
    sw_ok = call_mcp_tool("bci_verify_sws_memory_bci", {"upstate_phase_lock_pct": 86.5, "micro_arousals_per_hr": 1.4})
    assert sw_ok["ok"] is True and sw_ok["result"]["passed"] is True
    sw_bad = call_mcp_tool("bci_verify_sws_memory_bci", {"upstate_phase_lock_pct": 64.0, "micro_arousals_per_hr": 6.5, "rem_preservation_pct": 82.0})
    assert sw_bad["ok"] is True and sw_bad["result"]["passed"] is False and len(sw_bad["result"]["violations"]) == 3
    pn_ok = call_mcp_tool("bci_verify_pain_biomarker_bci", {"pain_biomarker_auc": 0.88, "nrs_pain_reduction_pct": 46.0})
    assert pn_ok["ok"] is True and pn_ok["result"]["passed"] is True
    pn_bad = call_mcp_tool("bci_verify_pain_biomarker_bci", {"pain_biomarker_auc": 0.70, "nrs_pain_reduction_pct": 18.0, "sub_perception_paresthesia_free": False})
    assert pn_bad["ok"] is True and pn_bad["result"]["passed"] is False and len(pn_bad["result"]["violations"]) == 3
    ch_ok = call_mcp_tool("bci_verify_wireless_charging_thermal", {"skin_surface_temp_c": 38.6, "implant_coil_delta_t_c": 1.25})
    assert ch_ok["ok"] is True and ch_ok["result"]["passed"] is True
    ch_bad = call_mcp_tool("bci_verify_wireless_charging_thermal", {"skin_surface_temp_c": 43.2, "implant_coil_delta_t_c": 2.8, "fod_metallic_cutoff_ms": 450.0})
    assert ch_bad["ok"] is True and ch_bad["result"]["passed"] is False and len(ch_bad["result"]["violations"]) == 3
    c180 = call_mcp_tool("bci_certify_180_tool_platform", {})["result"]
    assert c180["certified"] is True and c180["verdict"] == "NEUROFORGE_OS_V36_180_TOOLS_60_ROUTES_CERTIFIED" and c180["mcp_tools_total"] >= 180

    # North Star v3.7: V1 Cortical Vision, Shared-Autonomy Wheelchair & CNS Pharma CDx (MCP #181-183)
    v1_ok = call_mcp_tool("bci_verify_v1_cortical_vision", {"discriminable_phosphenes": 96, "simultaneous_stim_channels": 12})
    assert v1_ok["ok"] is True and v1_ok["result"]["passed"] is True
    v1_bad = call_mcp_tool("bci_verify_v1_cortical_vision", {"discriminable_phosphenes": 32, "simultaneous_stim_channels": 28, "afterdischarge_seizure_interlock": False})
    assert v1_bad["ok"] is True and v1_bad["result"]["passed"] is False and len(v1_bad["result"]["violations"]) == 3
    wc_ok = call_mcp_tool("bci_verify_bci_wheelchair_safety", {"emergency_stop_latency_ms": 140.0, "min_obstacle_clearance_m": 0.45})
    assert wc_ok["ok"] is True and wc_ok["result"]["passed"] is True
    wc_bad = call_mcp_tool("bci_verify_bci_wheelchair_safety", {"emergency_stop_latency_ms": 420.0, "min_obstacle_clearance_m": 0.15, "cliff_stair_drop_cutoff": False})
    assert wc_bad["ok"] is True and wc_bad["result"]["passed"] is False and len(wc_bad["result"]["violations"]) == 3
    cx_ok = call_mcp_tool("bci_audit_pharma_biomarker_cdx", {"test_retest_icc": 0.88, "cross_site_cv_pct": 4.6})
    assert cx_ok["ok"] is True and cx_ok["result"]["passed"] is True
    cx_bad = call_mcp_tool("bci_audit_pharma_biomarker_cdx", {"test_retest_icc": 0.62, "cross_site_cv_pct": 14.5, "part11_blinded_central_qc": False})
    assert cx_bad["ok"] is True and cx_bad["result"]["passed"] is False and len(cx_bad["result"]["violations"]) == 3

    # North Star v3.8: Optrode Photonics, Organoid Wetware MEA & Wrist sEMG (MCP #184-186)
    op_ok = call_mcp_tool("bci_verify_optrode_photonics", {"waveguide_loss_db_per_cm": 1.8, "peak_tissue_delta_t_c": 0.82})
    assert op_ok["ok"] is True and op_ok["result"]["passed"] is True
    op_bad = call_mcp_tool("bci_verify_optrode_photonics", {"waveguide_loss_db_per_cm": 5.2, "peak_tissue_delta_t_c": 2.3, "optical_crosstalk_db": -12.0})
    assert op_bad["ok"] is True and op_bad["result"]["passed"] is False and len(op_bad["result"]["violations"]) == 3
    or_ok = call_mcp_tool("bci_audit_organoid_wetware_mea", {"perfusion_po2_mmhg": 54.0, "necrotic_core_pct": 4.2})
    assert or_ok["ok"] is True and or_ok["result"]["passed"] is True
    or_bad = call_mcp_tool("bci_audit_organoid_wetware_mea", {"perfusion_po2_mmhg": 24.0, "necrotic_core_pct": 19.0, "isscr_ethics_and_ipsc_consent": False})
    assert or_bad["ok"] is True and or_bad["result"]["passed"] is False and len(or_bad["result"]["violations"]) == 3
    em_ok = call_mcp_tool("bci_verify_semg_wrist_bci", {"gesture_accuracy_pct": 96.4, "sweat_drift_acc_drop_pct": 2.1})
    assert em_ok["ok"] is True and em_ok["result"]["passed"] is True
    em_bad = call_mcp_tool("bci_verify_semg_wrist_bci", {"gesture_accuracy_pct": 84.0, "sweat_drift_acc_drop_pct": 9.5, "battery_runtime_hours": 8.0})
    assert em_bad["ok"] is True and em_bad["result"]["passed"] is False and len(em_bad["result"]["violations"]) == 3

    # NeuroForge OS v4.0 Production Modular SaaS Readiness & Certifier (MCP #187-188)
    pr4 = call_mcp_tool("bci_audit_prod_saas_readiness", {})["result"]
    assert pr4["passed"] is True and pr4["verdict"] == "NEUROFORGE_V4_PROD_SAAS_READY"
    c_v4 = call_mcp_tool("bci_certify_v4_prod_platform", {})["result"]
    assert c_v4["certified"] is True and c_v4["verdict"] == "NEUROFORGE_OS_V4_PROD_MODULAR_CERTIFIED" and c_v4["mcp_tools_total"] == 188

    from cli.bci_mcp_stdio import handle_jsonrpc_message
    init_resp = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init_resp["result"]["serverInfo"]["name"] == "neuroforge-bci-mcp"
    list_resp = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    assert len(list_resp["result"]["tools"]) == 188
    call_resp = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "bci_check_retinal_pv", "arguments": {"nir_irradiance_mw_mm2": 3.5}}})
    assert call_resp["result"]["isError"] is False

    dhf = build_dhf_readiness_report("SpikeLink OS", "intracortical", "Class III", ["q_sub_pre_sub_minutes"])
    raw_zip, _manifest = create_signed_receipt_zip("spikelink-os", {"dhf": dhf})
    assert verify_signed_receipt_zip(raw_zip)["valid"] is True

    tampered_buf = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw_zip), "r") as zin, zipfile.ZipFile(tampered_buf, "w") as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "dossier.json":
                data = data[:-1] + (b" " if data[-1:] != b" " else b"\n")
            zout.writestr(item, data)
    assert verify_signed_receipt_zip(tampered_buf.getvalue())["valid"] is False

    # Verify standalone offline CLI receipt verifier (valid -> exit 0, tampered -> exit 1)
    from cli.bci_verify_receipt import main as verify_cli_main
    with tempfile.TemporaryDirectory() as tmp:
        good_zip = Path(tmp) / "good.zip"
        bad_zip = Path(tmp) / "bad.zip"
        good_zip.write_bytes(raw_zip)
        bad_zip.write_bytes(tampered_buf.getvalue())
        assert verify_cli_main([str(good_zip)]) == 0
        assert verify_cli_main([str(bad_zip)]) == 1


def test_live_single_entry_gateway() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["SF_DATA_DIR"] = tmp
        os.environ["SF_LAUNCH_APPS_DIR"] = str(Path(tmp) / "launched_apps")
        server, fleet = build_gateway_server("127.0.0.1", 0)
        port = server.server_address[1]
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        def _req(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
            try:
                payload = json.dumps(body).encode("utf-8") if body is not None else None
                headers = {"Content-Type": "application/json"} if payload is not None else {}
                conn.request(method, path, body=payload, headers=headers)
                resp = conn.getresponse()
                raw = resp.read().decode("utf-8")
                return resp.status, json.loads(raw)
            finally:
                conn.close()

        try:
            st, health = _req("GET", "/health")
            assert st == 200 and health["status"] == "ok" and health["apps_count"] == 15 and health["all_ledgers_valid"] is True

            st, ops = _req("GET", "/bci-ops")
            assert st == 200 and ops["apps_count"] == 15 and ops["mcp_tool_count"] == 188
            st, oa_http = _req("GET", "/api/openapi.json")
            assert st == 200 and oa_http["openapi"] == "3.1.0" and oa_http["x-neuroforge-metadata"]["mcp_tool_count"] == 188

            # Verify live Server-Sent Events (SSE) closed-loop telemetry stream with thermal fault injection
            sse_conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            sse_conn.request("GET", "/bci-ops/stream?fault=thermal_spike&frames=16")
            sse_resp = sse_conn.getresponse()
            sse_body = sse_resp.read().decode("utf-8")
            sse_conn.close()
            assert sse_resp.status == 200 and "text/event-stream" in (sse_resp.getheader("Content-Type") or "")
            assert "ISO_14708_3_THERMAL_TRIP" in sse_body and "event: summary" in sse_body

            st, rt_http = _req("POST", "/bci-ops/redteam", {})
            assert st == 200 and rt_http["gauntlet_passed"] is True and rt_http["attacks_blocked"] == 8

            # Verify Zero-Raw-Data DP-FedAvg Multi-Site Federation over HTTP
            st, fed_http = _req("POST", "/bci-ops/federation/run", {"modality": "td-fnirs", "num_sites": 5, "rounds": 8, "dp_epsilon": 2.5})
            assert st == 200 and fed_http["raw_neural_bytes_exported"] == 0 and len(fed_http["site_replication_receipts"]) == 5

            # Run full 7-stage Autonomous Venture Studio Pipeline over HTTP!
            st, vp_http = _req("POST", "/bci-ops/venture-pipeline", {"goal_description": "Continuous non-invasive ICU cerebral oxygenation monitoring", "proposed_name": "OptiGuard ICU", "optimizer_rounds": 20})
            assert st == 200 and vp_http["pipeline_verdict"] == "GO_FOR_LAUNCH" and vp_http["all_stages_passed"] is True

            # Pipe plain-English BCI goal -> Advisor -> Ready-to-Launch Vision -> Live Hot-Launch!
            st, advised = _req("POST", "/bci-ops/advisor", {"goal_description": "Non-invasive focused ultrasound for refractory depression", "proposed_name": "SynapsePulse"})
            assert st == 200 and advised["recommended_modality"] == "tfus"
            st, launched = _req("POST", "/bci-ops/launch", advised["ready_to_launch_vision"])
            assert st == 200 and launched["launched"] is True and launched["fleet_count"] == 16
            hot_slug = advised["ready_to_launch_vision"]["slug"]
            st, hot_meta = _req("GET", f"/{hot_slug}/api/meta")
            assert st == 200 and hot_meta["slug"] == hot_slug
            st, hot_phys = _req("POST", f"/{hot_slug}/api/physics/evaluate", {})
            assert st == 200 and hot_phys["result"]["safe"] is True
            st, hot_eth = _req("GET", f"/{hot_slug}/api/ethics/neurorights")
            assert st == 200 and hot_eth["neurorights_compliant"] is True

            st, pcs = _req("GET", "/bci-ops/papercuts")
            assert st == 200 and pcs["promoted_review_rules"] >= 3
            st, pc_new = _req("POST", "/bci-ops/papercuts", {"startup_slug": "spikelink-os", "category": "latency", "symptom": "Edge p95 spike > 20ms under thermal throttling"})
            assert st == 200 and pc_new["summary"]["total_papercuts"] == pcs["total_papercuts"] + 1

            # Verify /bci-ops/ui HTML Control Tower serves cleanly
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request("GET", "/bci-ops/ui")
            ui_resp = conn.getresponse()
            ui_body = ui_resp.read().decode("utf-8")
            conn.close()
            assert ui_resp.status == 200 and "MCP Playground" in ui_body

            # Probe MCP HTTP call
            st, mcp_http = _req("POST", "/mcp/call", {"tool": "bci_check_ecog_surface", "arguments": {"film_thickness_um": 12.0}})
            assert st == 200 and mcp_http["ok"] is True and mcp_http["result"]["safe"] is True

            # Probe all 8 startups through single-entry /<slug>/api/meta, /api/physics/evaluate, /api/benchmarks/run & /dossier
            for slug in sorted(fleet.keys()):
                st, meta = _req("GET", f"/{slug}/api/meta")
                assert st == 200 and meta["slug"] == slug
                st, pres = _req("POST", f"/{slug}/api/physics/evaluate", {})
                assert st == 200 and pres["result"]["safe"] is True, f"Gateway physics probe failed for {slug}: {pres}"
                st, bres = _req("GET", f"/{slug}/api/benchmarks/run")
                assert st == 200 and bres["longitudinal_icc"]["icc_2_1"] > 0.75
                st, eres = _req("GET", f"/{slug}/api/economics/model")
                assert st == 200 and eres["unit_economics"]["gross_margin_pct"] > 50.0
                st, ires = _req("GET", f"/{slug}/api/ip/fto")
                assert st == 200 and len(ires["design_around_whitespace"]) >= 2
                st, sres = _req("GET", f"/{slug}/api/ops/supply-chain")
                assert st == 200 and sres["estimated_pre_fih_critical_path_weeks"] >= 16
                st, secres = _req("GET", f"/{slug}/api/security/524b")
                assert st == 200 and secres["fda_524b_rta_ready"] is True
                st, hres = _req("GET", f"/{slug}/api/org/hiring-plan")
                assert st == 200 and hres["estimated_annual_payroll_saved_usd"] >= 200000
                st, hwres = _req("GET", f"/{slug}/api/hardware/export")
                assert st == 200 and "export_filename" in hwres
                dconn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                dconn.request("GET", f"/{slug}/dossier")
                dresp = dconn.getresponse()
                dbody = dresp.read().decode("utf-8")
                dconn.close()
                assert dresp.status == 200 and "Printable Signed BCI Dossier" in dbody

            # Test NeuroForgeClient Python SDK in both local in-process and live HTTP gateway modes
            from packages.bci_sdk import NeuroForgeClient
            with NeuroForgeClient() as local_sdk:
                assert local_sdk.list_tools()["tool_count"] == 188
                lrec = local_sdk.advise("Subretinal photovoltaic prosthesis for AMD blindness", name="SightSpark")
                assert lrec["recommended_modality"] == "retinal"
                lopt = local_sdk.optimize_design("tfus", rounds=24)
                assert lopt["pareto_frontier_count"] >= 1 and lopt["best_balanced_design"]["safe"] is True
                lvp = local_sdk.run_venture_pipeline("Non-invasive ultrasound for essential tremor", name="SteadyWave", optimizer_rounds=20)
                assert lvp["pipeline_verdict"] == "GO_FOR_LAUNCH"
                lfed = local_sdk.run_federation("ecog", num_sites=4, rounds=6, dp_epsilon=2.0)
                assert lfed["raw_neural_bytes_exported"] == 0 and lfed["hipaa_neurorights_preserved"] is True
                assert local_sdk.run_redteam()["gauntlet_passed"] is True
                assert len(local_sdk.compare_global_regulatory("intracortical")["jurisdictions"]) == 4
                assert local_sdk.forecast_scaling_laws("td-fnirs", 100.0)["at_available_hours"]["meets_clinical_target_with_nfm"] is True
                assert local_sdk.plan_surgical_trajectory("ecog", "VSMC_SPEECH", 2.2)["safe"] is True
                assert local_sdk.model_fundraising("tfus")["founder_equity_preserved_pct_pts"] > 0.0
                assert local_sdk.simulate_patient_twin("intracortical")["final_wpm"] > 50.0
                assert local_sdk.export_fhir_p2731()["ieee_p2731_descriptor"]["hipaa_safe_harbor_deidentified"] is True
                assert local_sdk.verify_prosthetic_loop("intracortical", 15.0, True)["safe"] is True
                assert len(local_sdk.benchmark_vs_leaders("SonoFocus OS", "tfus")["all_2026_leaders"]) == 8
                assert local_sdk.verify_closed_loop_neuromod("tfus", 1000.0)["safe"] is True
                assert local_sdk.build_payer_dossier("intracortical", 1.85)["meets_payer_wtp_threshold"] is True
                assert local_sdk.replay_public_dataset("dandi_000128")["anti_leakage_audit"]["leakage_free"] is True
                assert local_sdk.run_hil_bench("intracortical")["passed"] is True
                assert local_sdk.verify_cleanroom_dhr("SpikeLink-1024", "intracortical")["released"] is True
                assert local_sdk.verify_wireless_rf_power("intracortical")["passed"] is True
                assert local_sdk.run_postmarket_vigilance("SpikeLink-1024", "intracortical", malfunction_without_injury_events=0)["fleet_healthy"] is True
                assert local_sdk.design_glp_preclinical("SpikeLink-1024", "intracortical")["passed"] is True
                assert local_sdk.verify_clinical_site("UCSF Parnassus Neuro-OR", "intracortical")["siv_greenlight"] is True
                assert local_sdk.compile_edge_nfm("NDT3", "IMPLANT_22NM_FDSOI")["passed"] is True
                assert local_sdk.optimize_studio_portfolio(100.0)["portfolio_diversified"] is True
                assert local_sdk.run_master_foundry("Restore speech in ALS", "VoxForge BCI", 20)["gates_passed"] == 10
                assert local_sdk.verify_human_factors("SpikeLink-1024", "intracortical")["passed"] is True
                assert local_sdk.export_openapi_spec()["openapi"] == "3.1.0"
                assert local_sdk.verify_implant_materials("SpikeLink-1024")["passed"] is True
                assert local_sdk.verify_multimodal_fusion("ecog", "imu")["passed"] is True
                assert local_sdk.verify_pediatric_safety("OptiNeuro NICU", "td-fnirs")["passed"] is True
                assert local_sdk.verify_sleep_phase_lock("SonoSleep Closed-Loop")["passed"] is True
                assert local_sdk.verify_endovascular("VenoLink Stent-16")["passed"] is True
                assert local_sdk.verify_speech_bci("VoxForge Speech BCI")["passed"] is True
                assert local_sdk.verify_fda_depict_diversity("OptiNeuro ICU", "td-fnirs")["passed"] is True
                assert local_sdk.generate_factory_scorecard()["counts"]["mcp_tools_total"] == 188
                assert local_sdk.stream_closed_loop_telemetry("intracortical", 16, "confidence_drop")["interlock_trips"] == 6
                assert local_sdk.generate_informed_consent("SpikeLink-1024")["passed"] is True
                assert local_sdk.run_cross_modality_stress_test()["all_verified"] is True
                assert local_sdk.model_strategic_exit("SpikeLink OS", "intracortical")["neuroforge_diligence_multiplier"] >= 1.15
                assert local_sdk.audit_supply_resilience("SpikeLink-1024")["passed"] is True
                assert local_sdk.generate_pitch_room("Restore speech in ALS", "VoxForge BCI", 16)["pitch_room_ready"] is True
                assert local_sdk.verify_opm_meg()["passed"] is True
                assert local_sdk.verify_brain_spine_bridge()["passed"] is True
                assert local_sdk.model_trial_insurance()["irb_finance_ready"] is True
                assert local_sdk.certify_foundry_release()["certified"] is True
                assert local_sdk.audit_portal_qa()["passed"] is True
                assert local_sdk.model_hospital_vac_roi()["vac_approved"] is True
                assert local_sdk.design_neurorehab()["passed"] is True
                assert local_sdk.generate_provisional_patent()["filing_eligible"] is True
                assert len(local_sdk.generate_onboarding_plan("Restore speech in ALS")["phases"]) == 4
                assert local_sdk.run_startup_arena("fast_cashflow")["startups_ranked"] == 8
                assert local_sdk.verify_iec62304_firmware()["passed"] is True
                assert local_sdk.run_empirical_open_dataset_bench()["passed"] is True
            with NeuroForgeClient(base_url=f"http://127.0.0.1:{port}") as http_sdk:
                assert http_sdk.list_tools()["tool_count"] == 188
                assert http_sdk.fleet_matrix()["fleet_count"] == 16
                t_res = http_sdk.call_tool("bci_check_shannon_stim", current_ua=30.0, pulse_width_us=200.0, electrode_area_um2=1200.0, material="SIROF")
                assert t_res["ok"] is True and t_res["result"]["safe"] is True

            # Verify all 63 interactive executive, publication & engineering HTML routes serve cleanly
            for doc_route, marker in (
                ("/workspace-v4", "Production Multi-Tenant SaaS Founder Workspace"),
                ("/bci-ops/northstar-v38", "Optrode Photonics, Organoid Wetware MEA &amp; Wrist sEMG Console"),
                ("/bci-ops/northstar-v37", "V1 Cortical Vision, Shared-Autonomy Wheelchair &amp; Pharma CDx Console"),
                ("/bci-ops/northstar-v36-180", "180-Tool / 60-Route Milestone"),
                ("/bci-ops/northstar-v35", "Cleanroom Wafer Yield, Explant Forensics &amp; Cognitive Pacing Console"),
                ("/bci-ops/northstar-v34", "Phased-Array tFUS, Brain-Spine EES Gait &amp; ClinicalTrials.gov PRS Console"),
                ("/bci-ops/northstar-v33", "160-Package / 170-Tool Milestone"),
                ("/bci-ops/northstar-v32", "OPM/Spintronic MEG, Pediatric RNS Growth &amp; BCI Venture Runway Console"),
                ("/bci-ops/northstar-v31", "NFM Zero-Shot Transfer, Cadaver Rehearsal &amp; Global Trial Console"),
                ("/bci-ops/northstar-v3", "North Star v3.0 · 160-Tool Autonomous Neural OS &amp; Surgical Robot Console"),
                ("/bci-ops/neuropsych-vascular-v25", "Psychiatric Biomarker DBS, Stroke Plasticity &amp; Neurochemical FSCV Console"),
                ("/bci-ops/sensory-opto-asic-v24", "S1 Tactile ICMS, Opto/Sono Gene Safety &amp; Neuromorphic ASIC Console"),
                ("/bci-ops/sesquicentennial-150", "150-Tool Sesquicentennial Console"),
                ("/bci-ops/biocompat-fatigue-v22", "ISO 10993 Biocompat, 10-Yr Lead Fatigue &amp; Hospital CoE Ops Console"),
                ("/bci-ops/cyber-bids-v21", "FDA 524B Cyber, BIDS/NWB Drift Calibration &amp; Neurorights Console"),
                ("/bci-ops/v2-capstone", "NeuroForge OS v2.0 · 140-Tool Grand Capstone Console"),
                ("/bci-ops/speech-battery-v2", "Streaming Neural Speech &amp; 10-Year Implant Battery Aging Lab"),
                ("/bci-ops/payer-capa-v2", "CMS Payer Coding (NTAP / TCET) &amp; FDA CAPA / Recall Triage"),
                ("/bci-ops/sterile-or-v2", "Implant Sterilization (ISO 11135/11137) &amp; OR Neurosurgical Workflow"),
                ("/bci-ops/clinical-eol-v2", "Patient EOL Explant Escrow &amp; Multi-Center Enrollment Ops"),
                ("/bci-ops/risk-decoder-v2", "Monte Carlo 1,000-Trial Venture Risk &amp; Closed-Loop Fitts's Law Decoder"),
                ("/bci-ops/codesign-v2", "Coupled Physics-to-P&amp;L Co-Design &amp; Autonomous Spec Repair"),
                ("/bci-ops/audit-warroom", "15-Startup Live Safety Stress-Test &amp; Global Compliance War Room"),
                ("/bci-ops/mcp-explorer", "Interactive 188-Tool BCI MCP Explorer &amp; FDA eSTAR Runner"),
                ("/bci-ops/launchpad", "Founder Launchpad &amp; Live 15-Startup Fleet Arena"),
                ("/bci-ops/wave6-galaxy", "60-Company Neurotech Galaxy &amp; Rapid ICU / Micro-Robot Labs"),
                ("/bci-ops/wave5-universe", "50-Company Neurotech Universe &amp; 104-Package Foundry Console"),
                ("/bci-ops/wave4-frontier", "Wave 4 Uncharted Frontier Labs &amp; 40-Company Matrix"),
                ("/bci-ops/wave3-century", "Wave 3 Bioelectronic, Auditory, ECAP, SAINT-TMS &amp; 100-Tool Century Console"),
                ("/bci-ops/wave2-frontier", "Wave 2 Frontier Neurotech Labs (24-Company Coverage)"),
                ("/bci-ops/frontier-radar", "14-Startup Frontier BCI Radar &amp; Deep-Tech Platform Labs"),
                ("/bci-ops/workspace", "Cloud Multi-Tenant Workspace &amp; Async Neural Compute"),
                ("/bci-ops/clinical-twin", "Clinical Digital Twin &amp; FDA IDE Trial Simulator"),
                ("/bci-ops/venture-studio", "5-Agent Autonomous BCI Venture Studio"),
                ("/bci-ops/3d-model", "Rotatable 3D Cranial &amp; Implant"),
                ("/bci-ops/interactive-lab", "Interactive 2.5D Exploded Cutaway"),
                ("/whitepaper", "Technical Monograph"),
                ("/signal-desk", "Signal Desk Research UI"),
                ("/deck", "12-Slide Master Deck"),
                ("/one-pager", "1-Page Executive Leave-Behind"),
                ("/docs", "Interactive OpenAPI 3.1 &amp; Live BCI MCP Explorer"),
                ("/bci-ops/arena", "8-Startup BCI Venture Arena Leaderboard"),
                ("/bci-ops/onboarding", "90-Day BCI Founder Onboarding Wizard"),
                ("/bci-ops/vac", "Hospital Value Analysis Committee (VAC) ROI"),
                ("/bci-ops/quantum-spine", "Quantum OPM-MEG, Brain-Spine Bridge"),
                ("/bci-ops/pitchroom", "Autonomous BCI Investor Pitch-Room"),
                ("/bci-ops/exits", "Cross-Modality Stress-Test Harness &amp; Strategic M&amp;A Exit Boardroom"),
                ("/bci-ops/live-monitor", "Live Closed-Loop BCI Telemetry Oscilloscope (SSE)"),
                ("/bci-ops/speech-vascular", "Endovascular Stentrode, Speech BCI Mental Privacy"),
                ("/bci-ops/frontier", "Pediatric Neuro-Safety (21 CFR 50 Subpart D)"),
                ("/bci-ops/materials", "Implant Materials (CIC / Modulus / ISO 10993)"),
                ("/bci-ops/foundry", "Master 10-Gate End-to-End BCI Foundry Capstone"),
                ("/bci-ops/preclinical", "GLP Preclinical Histopathology &amp; Clinical Site SIV"),
                ("/bci-ops/telemetry", "Wireless RF/Power Budget &amp; Post-Market 21 CFR 803 MDR"),
                ("/bci-ops/hil", "Bench-to-OR Hardware-in-the-Loop (HIL)"),
                ("/bci-ops/optimizer", "Autonomous BCI Hardware-Algorithm Pareto Co-Design Studio"),
                ("/bci-ops/studio", "7-Stage Autonomous BCI Venture Studio"),
                ("/bci-ops/federation", "Zero-Raw-Data Multi-Site DP-FedAvg Clinical Mesh"),
                ("/bci-ops/redteam/ui", "8-Attack Adversarial BCI Red-Team Gauntlet"),
                ("/bci-ops/architecture", "Interactive 4-Layer Live Architecture Explorer"),
                ("/bci-ops/strategy", "3D MNI Surgical Trajectory &amp; Venture Fundraising Strategy"),
                ("/bci-ops/twin", "365-Day Patient Digital Twin &amp; HL7 FHIR R4"),
                ("/bci-ops/prosthetics", "Closed-Loop Neural Prosthetic Control &amp; 2026 BCI Leaders"),
            ):
                hc = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                hc.request("GET", doc_route)
                hr = hc.getresponse()
                hb = hr.read().decode("utf-8")
                hc.close()
                assert hr.status == 200 and marker in hb

            # Verify 14-document signed Investor Data Room .zip download + offline CLI verification
            dr_conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            dr_conn.request("GET", "/spikelink-os/api/dataroom.zip")
            dr_resp = dr_conn.getresponse()
            dr_bytes = dr_resp.read()
            dr_conn.close()
            assert dr_resp.status == 200
            dr_check = verify_signed_dataroom_zip(dr_bytes)
            assert dr_check["valid"] is True and dr_check["verified_documents"] == 14
            from cli.bci_verify_receipt import main as verify_cli_main
            dr_file = Path(tmp) / "spikelink-dataroom.zip"
            dr_file.write_bytes(dr_bytes)
            assert verify_cli_main([str(dr_file)]) == 0

            # Verify one-command Master 10-Gate Foundry CLI certificate exporter (JSON + printable HTML)
            from cli.bci_master_audit import main as master_cli_main
            cert_dir = Path(tmp) / "master_cert"
            assert master_cli_main(["--goal", "Restore speech in ALS", "--name", "VoxForge BCI", "--rounds", "20", "--out-dir", str(cert_dir)]) == 0
            assert (cert_dir / "master_foundry_certificate.json").is_file()
            assert "MASTER_FOUNDRY_10_OF_10_PASS" in (cert_dir / "master_foundry_certificate.html").read_text(encoding="utf-8")

            from cli.bci_launch_studio import main as pitch_cli_main
            pitch_dir = Path(tmp) / "pitch_out"
            assert pitch_cli_main(["--goal", "Restore speech in ALS", "--name", "VoxForge BCI", "--rounds", "16", "--out-dir", str(pitch_dir)]) == 0
            assert (pitch_dir / "pitch_room.json").is_file()
            assert "INVESTOR_PITCH_ROOM_READY" in (pitch_dir / "pitch_room.html").read_text(encoding="utf-8")

            # Test real multichannel CSV neural ingestion with SHA-256 provenance over HTTP
            sample_csv = "ch1,ch2,ch3,ch4\n12.1,-4.2,8.3,1.5\n14.5,-2.1,6.4,2.8\n9.2,-6.8,11.2,0.4\n15.0,-1.0,7.9,3.1\n11.4,-3.5,9.1,1.9\n"
            st, ing_ok = _req("POST", "/spikelink-os/api/signals/ingest", {"csv_text": sample_csv, "source_name": "dandi_sample.csv"})
            assert st == 200 and ing_ok["qc"]["passed"] is True and len(ing_ok["dataset_sha256"]) == 64
            bad_csv = "ch1,ch2\n0.0,1500.0\n0.0,1500.0\n0.0,1500.0\n0.0,1500.0\n0.0,1500.0\n"
            st, ing_bad = _req("POST", "/spikelink-os/api/signals/ingest", {"csv_text": bad_csv, "source_name": "railed_flat.csv"})
            assert st == 200 and ing_bad["qc"]["passed"] is False and len(ing_bad["bad_channels"]) == 2

            # Test Production Multi-Tenant Auth (register/login/api-key), Async Compute Jobs & Prometheus /metrics
            st, reg = _req("POST", "/api/auth/register", {"email": "ci-founder@venolink.bio", "password": "StrongPassword2026!", "role": "founder"})
            assert st == 201 and reg["ok"] is True and reg["session_token"].startswith("nf_sess_")
            auth_conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            auth_conn.request("POST", "/api/auth/api-keys", body=json.dumps({"label": "ci-key"}), headers={"Content-Type": "application/json", "Authorization": f"Bearer {reg['session_token']}"})
            ak_resp = auth_conn.getresponse()
            ak_data = json.loads(ak_resp.read().decode("utf-8"))
            auth_conn.close()
            assert ak_resp.status == 201 and ak_data["api_key"].startswith("nf_live_")

            job_conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            job_conn.request("POST", "/api/jobs/submit", body=json.dumps({"source_name": "ci_eeg.csv", "csv_text": sample_csv, "sync": True}), headers={"Content-Type": "application/json", "X-API-Key": ak_data["api_key"]})
            jr = job_conn.getresponse()
            jdata = json.loads(jr.read().decode("utf-8"))
            job_conn.close()
            assert jr.status == 200 and jdata["job"]["status"] == "completed" and jdata["job"]["result"]["qc_passed"] is True

            m_conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            m_conn.request("GET", "/metrics")
            mr = m_conn.getresponse()
            mtxt = mr.read().decode("utf-8")
            m_conn.close()
            assert mr.status == 200 and "neuroforge_http_requests_total" in mtxt and "neuroforge_compute_jobs_submitted_total" in mtxt
            st, estar_http = _req("GET", "/api/estar/venolink-stent")
            assert st == 200 and estar_http["verdict"] == "FDA_ESTAR_MANIFEST_GENERATED" and estar_http["startup_slug"] == "venolink-stent"
            st, doc_http = _req("GET", "/api/doctor")
            assert st == 200 and doc_http["healthy"] is True and doc_http["verdict"] == "NEUROFORGE_OS_DOCTOR_ALL_GREEN"
        finally:
            server.shutdown()
            server.server_close()
            for entry in fleet.values():
                entry["app"].ledger.close()


def main() -> None:
    test_physics_safety_gates()
    test_signals_and_anti_leakage()
    test_pccp_mcp_and_signed_receipt_tamper()
    test_live_single_entry_gateway()
    print("[PASS] BCIFactoryBench passed ALL 188 BCI MCP tools (NeuroForge OS v4.0 Production Modular SaaS, HTTP+stdio) across 179 bci_* packages, 63 HTML routes, 60 frontier leaders, and 15-Startup Fleet.")


if __name__ == "__main__":
    main()
