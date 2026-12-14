"""NeuroForge OS MCP Tool Registry & Dispatcher (zero external dependencies).

Exposes all BCI physics safety gates, signal QC, anti-leakage splitters, FDA PCCP
decoder governance, DHF readiness, and signed .zip receipt verification as callable
Model Context Protocol (MCP) tools so AI coding/science agents never skip safety gates.
"""
from __future__ import annotations

import base64
import json
from typing import Any, Callable, Dict, List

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
from packages.bci_signals import audit_split_leakage, evaluate_signal_qc, profile_edge_latency, simulate_neural_epoch, validate_neural_manifest
from packages.bci_decoders import NFM_CATALOG, evaluate_pccp_decoder_update
from packages.bci_regulatory import build_dhf_readiness_report, create_signed_receipt_zip, generate_qsub_and_sap, verify_signed_receipt_zip
from packages.bci_benchmarks import compute_icc_2_1, run_modality_benchmark
from packages.bci_loops import PaperCutLedger
from packages.bci_economics import model_bci_unit_economics
from packages.bci_ip import analyze_bci_ip_fto
from packages.bci_supply_chain import plan_bci_supply_chain
from packages.bci_security import audit_fda_524b_cybersecurity
from packages.bci_talent import plan_bci_hiring_and_org
from packages.bci_hardware import export_hardware_bridge_config
from packages.bci_clinical import simulate_efs_clinical_trial
from packages.bci_ethics import audit_neurorights_and_ethics
from packages.bci_advisor import recommend_bci_modality_and_vision
from packages.bci_optimizer import optimize_bci_design_pareto
from packages.bci_pipeline import run_autonomous_bci_venture_pipeline
from packages.bci_federation import run_federated_nfm_simulation
from packages.bci_redteam import run_adversarial_bci_redteam
from packages.bci_global_reg import compare_global_bci_regulatory_paths
from packages.bci_scaling import forecast_nfm_scaling_laws
from packages.bci_surgical import plan_bci_surgical_trajectory
from packages.bci_fundraising import model_bci_venture_fundraising
from packages.bci_rehab import simulate_patient_digital_twin
from packages.bci_interop import export_fhir_and_ieee_p2731
from packages.bci_robotics import verify_bci_prosthetic_control_loop
from packages.bci_competitive import benchmark_startup_vs_2026_leaders
from packages.bci_neuromod import verify_closed_loop_neuromod
from packages.bci_payer import build_payer_evidence_dossier
from packages.bci_showcase import build_static_showcase_site
from packages.bci_datasets import replay_public_dataset_benchmark
from packages.bci_hil import run_hil_bench_verification
from packages.bci_manufacturing import verify_cleanroom_dhr_release
from packages.bci_telemetry import verify_wireless_rf_and_power
from packages.bci_postmarket import run_postmarket_vigilance
from packages.bci_preclinical import design_glp_preclinical_study
from packages.bci_clinical_ops import verify_clinical_site_readiness
from packages.bci_edge_ai import compile_edge_nfm_budget
from packages.bci_portfolio import optimize_studio_portfolio
from packages.bci_orchestrator import run_master_foundry_audit
from packages.bci_human_factors import verify_iec62366_human_factors
from packages.bci_openapi import export_openapi_spec
from packages.bci_materials import verify_implant_materials
from packages.bci_fusion import verify_multimodal_sensor_fusion
from packages.bci_pediatric import verify_pediatric_bci_safety
from packages.bci_sleep import verify_sleep_phase_lock
from packages.bci_endovascular import verify_endovascular_bci
from packages.bci_speech import verify_speech_bci_pipeline
from packages.bci_diversity import verify_fda_depict_diversity
from packages.bci_scorecard import generate_factory_scorecard
from packages.bci_live_stream import stream_closed_loop_telemetry
from packages.bci_consent import generate_informed_consent_pack
from packages.bci_bench_suite import run_cross_modality_stress_test
from packages.bci_exits import model_strategic_exit_fit
from packages.bci_supply_resilience import audit_supply_chain_resilience
from packages.bci_pitchroom import generate_investor_pitch_room
from packages.bci_opm_meg import verify_opm_meg_wearable
from packages.bci_spinal import verify_brain_spine_bridge
from packages.bci_insurance import model_clinical_trial_insurance
from packages.bci_certifier import certify_foundry_release
from packages.bci_qa import audit_portal_and_routes
from packages.bci_hospital_vac import model_hospital_vac_roi
from packages.bci_neurorehab import design_neurorehab_protocol
from packages.bci_patent_pack import generate_provisional_patent_outline
from packages.bci_onboarding import generate_founder_onboarding_plan
from packages.bci_arena import run_startup_arena_leaderboard
from packages.bci_firmware import verify_iec62304_firmware
from packages.bci_realdata import run_empirical_open_dataset_bench
from packages.bci_digital_twin import simulate_cohort_digital_twin
from packages.bci_trial_sim import run_ide_clinical_trial_sim
from packages.bci_prod_auth import audit_production_readiness
from packages.bci_compute_jobs import run_sync_compute_job_mcp
from packages.bci_mems_foundry import verify_mems_foundry_yield
from packages.bci_surgical_robotics import verify_surgical_robot_dynamics
from packages.bci_wireless_power import verify_battery_free_wireless_power
from packages.bci_pharma_biomarker import model_pharma_biomarker_program
from packages.bci_os_accessibility import verify_os_accessibility_and_home_ops
from packages.bci_landscape_intel import analyze_frontier_bci_landscape
from packages.bci_mri_safety import verify_mri_conditional_safety
from packages.bci_seizure_closed_loop import verify_closed_loop_seizure_rns
from packages.bci_consumer_emg import verify_consumer_neuromotor_scale
from packages.bci_rwe_registry import evaluate_rwe_label_expansion
from packages.bci_wetware_mea import verify_wetware_mea_life_support
from packages.bci_xr_aac import verify_xr_aac_bci_system
from packages.bci_vagus_bioelec import verify_vagus_bioelectronic_therapy
from packages.bci_cochlear_neuro import verify_cochlear_neuroprosthetic
from packages.bci_ecap_scs import verify_ecap_closed_loop_scs
from packages.bci_saint_tms import verify_saint_tms_protocol
from packages.bci_home_tdcs import verify_home_tdcs_and_acoustic
from packages.bci_century_certifier import certify_century_ecosystem
from packages.bci_bbb_delivery import verify_bbb_fus_delivery
from packages.bci_cortical_vision import verify_cortical_v1_vision
from packages.bci_sacral_autonomic import verify_sacral_autonomic_bci
from packages.bci_baroreflex_pacing import verify_baroreflex_cardiac_pacing
from packages.bci_rem_dream_bci import verify_rem_sleep_bci_protocol
from packages.bci_wave4_matrix import get_40_company_neurotech_matrix
from packages.bci_hypoglossal_apnea import verify_hypoglossal_apnea_stim
from packages.bci_paired_plasticity import verify_paired_stroke_plasticity
from packages.bci_directional_dbs import verify_directional_dbs_steering
from packages.bci_cranial_ren import verify_cranial_etns_and_ren
from packages.bci_vr_neurorehab import verify_vr_fes_clinic_fleet
from packages.bci_universe_50 import certify_50_company_universe
from packages.bci_rapid_icu_eeg import verify_rapid_icu_eeg_triage
from packages.bci_spike_sorting import verify_hd_probe_spike_sorting
from packages.bci_hdtcs_fem import verify_hdtcs_efield_montage
from packages.bci_wellness_claims import audit_wellness_vs_device_claims
from packages.bci_cns_microrobot import verify_cns_microrobot_delivery
from packages.bci_galaxy_60 import certify_60_company_galaxy
from packages.bci_foundry_wizard import match_startup_to_60_leaders
from packages.bci_roi_benchmark import compute_full_fleet_leaderboard
from packages.bci_edf_nwb_parser import parse_edf_and_bids_header
from packages.bci_fda_estar_export import generate_fda_estar_manifest
from packages.bci_fleet_bench import run_15_startup_live_bench
from packages.bci_eu_mdr_gspr import audit_eu_mdr_gspr_and_hipaa
from packages.bci_coupled_codesign import run_coupled_physics_to_pnl
from packages.bci_boardroom_diligence import generate_boardroom_ic_memo
from packages.bci_monte_carlo_risk import run_venture_monte_carlo
from packages.bci_realtime_decoder_sim import run_closed_loop_cursor_sim
from packages.bci_explant_decomm import plan_explant_and_eol_escrow
from packages.bci_site_enrollment_ops import simulate_multicenter_enrollment
from packages.bci_sterilization_val import verify_sterilization_and_packaging
from packages.bci_or_human_factors import verify_or_surgical_workflow
from packages.bci_reimbursement_coding import model_payer_coding_and_lcd
from packages.bci_postmarket_capas import audit_qms_capa_and_recall
from packages.bci_speech_phoneme_eval import evaluate_speech_phoneme_decoder
from packages.bci_battery_thermal_aging import model_implant_battery_aging
from packages.bci_emc_iec60601 import verify_iec60601_emc_esd
from packages.bci_animal_to_human_scale import verify_preclinical_to_fih_translation
from packages.bci_decoder_continual_learn import verify_continual_decoder_stability
from packages.bci_v2_capstone_cert import certify_v2_140_tool_platform
from packages.bci_cyber_524b import audit_fda_524b_cybersecurity as audit_524b_rta_sbom_gate
from packages.bci_bids_drift_cal import simulate_bids_nwb_drift_calibration
from packages.bci_neurorights_gov import audit_neurorights_and_ai_act
from packages.bci_iso10993_biocompat import audit_iso10993_biocompat
from packages.bci_lead_fatigue_mech import verify_lead_mech_fatigue
from packages.bci_clinical_reimburse_ops import model_hospital_reimburse_ops
from packages.bci_mri_rf_heating import verify_mri_rf_conditional
from packages.bci_home_caregiver_ux import audit_home_caregiver_ops
from packages.bci_surgical_registry_rwe import audit_postapproval_rwe_registry
from packages.bci_150_sesqui_cert import certify_150_tool_platform
from packages.bci_somatosensory_icms import verify_s1_tactile_icms
from packages.bci_opto_gene_safety import audit_opto_sono_gene_safety
from packages.bci_neuromorphic_spike_asic import verify_neuromorphic_spike_asic
from packages.bci_psych_biomarker_dbs import verify_psych_biomarker_dbs
from packages.bci_stroke_neuroplasticity import model_stroke_neuroplasticity
from packages.bci_neurometabolic_implant import verify_neurochemical_fscv
from packages.bci_surgical_nav_robot import verify_robotic_neurosurgery
from packages.bci_neural_os_sdk_interop import audit_neural_os_interop
from packages.bci_v3_northstar_cert import verify_v3_clinical_fleet_readiness, certify_v3_160_tool_northstar
from packages.bci_nfm_multimodal_align import verify_nfm_zero_shot_transfer
from packages.bci_surgical_cadaver_sim import verify_cadaver_rehearsal
from packages.bci_global_mhra_pmda_nmpa import audit_global_multiregion_trial
from packages.bci_spintronics_meg_opm import verify_opm_spintronic_meg
from packages.bci_pediatric_epilepsy_rns import verify_pediatric_rns_growth
from packages.bci_venture_cap_table_diligence import model_bci_venture_runway
from packages.bci_tinnitus_auditory_bci import verify_auditory_tinnitus_bci
from packages.bci_autonomic_organ_bci import verify_autonomic_organ_bci
from packages.bci_v33_170_milestone import score_startup_end_to_end_readiness, certify_170_tool_platform
from packages.bci_focused_us_neuromod import verify_phased_tfus_aberration
from packages.bci_epidural_spinal_gait import verify_ees_gait_bridge
from packages.bci_clinical_trials_gov_export import generate_ctgov_prs_pack
from packages.bci_cleanroom_microfab_yield import verify_cleanroom_wafer_yield
from packages.bci_explant_histology_forensics import audit_explant_forensics
from packages.bci_cognitive_fatigue_load import verify_cognitive_load_pacing
from packages.bci_sleep_memory_reactivation import verify_sws_memory_bci
from packages.bci_chronic_pain_closedloop import verify_pain_biomarker_bci
from packages.bci_wireless_charging_thermal import verify_wireless_charging_thermal
from packages.bci_v36_180_milestone import certify_180_tool_platform
from packages.bci_v1_cortical_vision_safety import verify_v1_cortical_vision
from packages.bci_wheelchair_mobility_safety import verify_bci_wheelchair_safety
from packages.bci_pharma_companion_biomarker import audit_pharma_biomarker_cdx
from packages.bci_optrode_photonics import verify_optrode_photonics
from packages.bci_brain_organoid_biocompute import audit_organoid_wetware_mea
from packages.bci_emg_wrist_wearable import verify_semg_wrist_bci
from packages.bci_v4_prod_cert import audit_prod_saas_readiness, certify_v4_prod_platform

_MCP_PAPERCUTS = PaperCutLedger()

MCP_TOOL_SPECS: List[Dict[str, Any]] = [
    {"name": "bci_check_shannon_stim", "description": "Verify intracortical/cortical electrical stimulation against Shannon k<=1.85 & water window.", "category": "physics"},
    {"name": "bci_check_bioheat_iso14708", "description": "Verify implanted ASIC + RF power dissipation stays under ISO 14708-3 delta_T <= 2.0 C.", "category": "physics"},
    {"name": "bci_check_tfus_acoustics", "description": "Verify transcranial focused ultrasound skull attenuation, MI <= 1.9, I_SPTA <= 720 mW/cm^2, and k-Wave dx.", "category": "physics"},
    {"name": "bci_check_td_fnirs_dtof", "description": "Compute NeuroFlow TD-fNIRS DTOF moments (m0,m1,m2), 690/850nm HbO/HbR, and ANSI laser MPE.", "category": "physics"},
    {"name": "bci_check_biohybrid_dna", "description": "Screen sonogenetic/biohybrid DNA constructs for ambiguous IUPAC bases, protein ddG, and GV pressure.", "category": "physics"},
    {"name": "bci_check_cmos_afe", "description": "Size implantable neural AFE noise (uV_rms), NEF, power, and coupled Pennes bioheat.", "category": "physics"},
    {"name": "bci_check_retinal_pv", "description": "Verify subretinal photovoltaic NIR ocular MPE and retinal stimulation Shannon k-limit.", "category": "physics"},
    {"name": "bci_check_ecog_surface", "description": "Verify thin-film subdural ECoG conformability, site impedance, and high-gamma Nyquist pitch.", "category": "physics"},
    {"name": "bci_signal_qc_and_manifest", "description": "Run NWB/BIDS/SNIRF/LSL validation, channel impedance/cardiac SNR QC, and edge latency check.", "category": "signals"},
    {"name": "bci_audit_split_leakage", "description": "Audit ML train/test splits for subject, session, or chronological leakage.", "category": "signals"},
    {"name": "bci_evaluate_pccp_decoder", "description": "Evaluate adaptive neural decoder update against FDA PCCP envelope and emit HMAC verdict.", "category": "decoders"},
    {"name": "bci_dhf_and_signed_receipt", "description": "Compute FDA 21 CFR 812 / ISO 14708-3 / ISO 10993 / IEC 62304 DHF readiness and mint a signed .zip receipt.", "category": "regulatory"},
    {"name": "bci_generate_qsub_sap", "description": "Generate FDA Q-Sub briefing questions, EFS statistical power sample size, DSMB stopping rules, and CPT codes.", "category": "regulatory"},
    {"name": "bci_compute_icc_reliability", "description": "Compute Shrout & Fleiss ICC(2,1) longitudinal test-retest reliability or full modality Wolpaw ITR/Fitts benchmark.", "category": "benchmarks"},
    {"name": "bci_record_papercut", "description": "Log an operational BCI paper-cut and promote it into a self-updating BCIFactoryBench review rule.", "category": "factory_loops"},
    {"name": "bci_simulate_neural_epoch", "description": "Simulate a physics-grounded neural waveform epoch (with optional artifact injection) and run live QC + latency profiling.", "category": "signals"},
    {"name": "bci_model_unit_economics", "description": "Compute BCI per-patient gross margin, CPT/NTAP payer pathway, break-even volume, and NeuroForge OS FIH capital/time acceleration.", "category": "economics"},
    {"name": "bci_analyze_ip_fto", "description": "Analyze 2026 BCI patent clusters, Freedom-to-Operate (FTO) risk, design-around white-space, and provisional claim focus.", "category": "ip_fto"},
    {"name": "bci_plan_supply_chain_and_glp", "description": "Generate cleanroom microfab/GMP BOM lead times, GLP large-animal CRO schedule, and clinical site readiness critical path.", "category": "supply_chain"},
    {"name": "bci_audit_fda_524b_cybersecurity", "description": "Audit BCI wireless/implantable telemetry, hardware kill-switch, signed OTA, STRIDE threats, and CycloneDX SBOM against FDA Section 524B.", "category": "cybersecurity"},
    {"name": "bci_plan_talent_and_org", "description": "Generate stage-gated BCI hiring plan, 2026 market comp bands (Neuralink/Merge/Nudge/Kernel/Science/Precision), and NeuroForge payroll savings.", "category": "talent"},
    {"name": "bci_export_hardware_bridge", "description": "Export ready-to-run k-Wave, NWB/BIDS/LSL, SNIRF MNI-152, or ISO 14708-3 bench test fixture bridge configs.", "category": "hardware"},
    {"name": "bci_simulate_efs_clinical_trial", "description": "Simulate a 12-month Early Feasibility Study (EFS) cohort with monthly efficacy, PCCP recalibrations, and DSMB SAE stopping watchdog.", "category": "clinical"},
    {"name": "bci_audit_neurorights_and_ethics", "description": "Audit neural data privacy (CA/CO statutes, EU AI Act High-Risk, HIPAA), cognitive mute switch, and post-trial explant escrow.", "category": "ethics"},
    {"name": "bci_recommend_modality_and_vision", "description": "Recommend optimal BCI modality, NFM, regulatory path, FIH budget, and a ready-to-launch vision spec from a plain-English goal.", "category": "advisor"},
    {"name": "bci_optimize_hardware_pareto", "description": "Run N-round safety-constrained hardware/stimulation/acoustic/optical co-design optimization and extract the non-dominated Pareto frontier.", "category": "optimizer"},
    {"name": "bci_run_autonomous_venture_pipeline", "description": "Execute the full 7-stage Autonomous BCI Venture Studio pipeline from plain-English goal to Pareto-optimized launch vision & 14-doc signed Data Room.", "category": "venture_studio"},
    {"name": "bci_run_federated_nfm_round", "description": "Simulate zero-raw-data DP-FedAvg Neural Foundation Model training across K clinical BCI sites with SHA-256 replication receipts.", "category": "federation"},
    {"name": "bci_run_adversarial_redteam_gauntlet", "description": "Fire 8 deterministic physical, biological, ML leakage, PCCP, 524B cyber, and 1-byte tamper attacks to verify 100% fail-closed defense.", "category": "redteam"},
    {"name": "bci_compare_global_regulatory_paths", "description": "Compare US FDA, EU MDR (CE Mark), UK MHRA, and China NMPA pathways, timelines, cost indices, and optimal global launch sequence.", "category": "global_regulatory"},
    {"name": "bci_forecast_nfm_scaling_laws", "description": "Forecast power-law neural decoding scaling curves, scratch vs. NFM fine-tune data efficiency multiplier, and H100 GPU compute cost.", "category": "scaling_laws"},
    {"name": "bci_plan_surgical_trajectory", "description": "Validate 3D MNI-152 cortical/subcortical BCI surgical or acoustic entry trajectory, vascular clearance (>=1.5 mm), and OR duration.", "category": "surgical"},
    {"name": "bci_model_venture_fundraising", "description": "Simulate Seed-to-Series-C BCI milestone financing comparing Traditional Scratch vs. NeuroForge OS founder equity retention.", "category": "fundraising"},
    {"name": "bci_simulate_patient_digital_twin", "description": "Simulate a 365-day longitudinal BCI patient digital twin tracking neuroplasticity WPM gains, chronic impedance drift, and PCCP recalibration load.", "category": "rehab_twin"},
    {"name": "bci_export_fhir_and_ieee_p2731", "description": "Export a HIPAA-deidentified HL7 FHIR R4 Observation/DeviceMetric bundle and IEEE P2731 BCI functional model descriptor.", "category": "interop"},
    {"name": "bci_verify_prosthetic_control_loop", "description": "Verify closed-loop BCI-to-robot prosthetic reach trajectory under ISO/TS 15066 velocity/force limits and neural-abstention zero-vel hold.", "category": "robotics"},
    {"name": "bci_benchmark_vs_2026_leaders", "description": "Benchmark a BCI startup head-to-head against Neuralink, Paradromics, Precision, Science, Merge Labs, Nudge, Kernel, and CoMind.", "category": "competitive"},
    {"name": "bci_verify_closed_loop_neuromod", "description": "Verify responsive closed-loop sense-and-stimulate neuromodulation against refractory lockout (>=500 ms) and daily duty cap (<=15%).", "category": "neuromodulation"},
    {"name": "bci_build_payer_evidence_dossier", "description": "Compute 5-year net payer cost, ICER ($/QALY vs. $150K WTP), and CMS Medicare TCET/NTAP coverage eligibility.", "category": "payer_heor"},
    {"name": "bci_build_static_showcase_manifest", "description": "Generate a zero-backend GitHub Pages static showcase site/ bundle with live portfolio metrics, Master Deck, and 1-Pager.", "category": "showcase"},
    {"name": "bci_replay_public_dataset_benchmark", "description": "Validate OpenNeuro/DANDI public dataset schema (SNIRF/BIDS/NWB), audit zero subject leakage, and emit SHA-256 benchmark receipt.", "category": "datasets"},
    {"name": "bci_run_hil_bench_verification", "description": "Run fail-closed Hardware-in-the-Loop (HIL) benchtop verification: Randles EIS sweep (1Hz-100kHz), Arrhenius Q10=2.0 5-yr aging, MIL-STD-883 helium leak, ISO/TS 10974 MRI safety, and IEC 60601-1 Type CF leakage.", "category": "hil_bench"},
    {"name": "bci_verify_cleanroom_dhr_release", "description": "Verify BCI cleanroom ISO 14644-1 compliance, sterilization compatibility (EO/VHP vs. CMOS-damaging GAMMA/AUTOCLAVE), ISO 10993-7 residuals, strict CSF endotoxin (<=2.15 EU/device), and 21 CFR 820.184 DHR lot release.", "category": "manufacturing"},
    {"name": "bci_verify_wireless_rf_and_power", "description": "Verify implantable BCI RF link margin (MICS/BLE/UWB), on-chip compression vs. bitrate capacity, battery autonomy (>=12h), inductive charging bioheat (<=2.0 C), and FCC 1g Head SAR (<=1.6 W/kg).", "category": "telemetry"},
    {"name": "bci_run_postmarket_vigilance", "description": "Run post-market BCI fleet surveillance, 5-yr freedom-from-explant reliability, FDA 21 CFR Part 803 (5-day/30-day eMDR) & EU MDR Art. 87 triage, and 21 CFR 820.100 CAPA/FSCA actions.", "category": "postmarket"},
    {"name": "bci_design_glp_preclinical_study", "description": "Verify FDA 21 CFR Part 58 GLP large-animal study design and ISO 10993-6 neuro-histopathology bounds (GFAP <=100 um, Iba1 <=2.0, NeuN >=75%, zero lesions).", "category": "preclinical"},
    {"name": "bci_verify_clinical_site_readiness", "description": "Verify hospital Site Initiation Visit (SIV) & FPI readiness: FDA IDE, IRB, 21 CFR Part 11 eCRF, >=3 surgeon OR dry-runs (RMSE <=1.5 mm), OR EMI <=5 uV, and ICH E6(R3) GCP.", "category": "clinical_ops"},
    {"name": "bci_compile_edge_nfm_budget", "description": "Verify distilled/quantized Neural Foundation Model (INT4/INT8) fits target BCI silicon SRAM, <=20ms causal latency, power/bioheat <=2.0 C, and <=3% accuracy drop.", "category": "edge_ai"},
    {"name": "bci_optimize_studio_portfolio", "description": "Optimize multi-modality BCI venture studio capital allocation across invasive, non-invasive, and picks-and-shovels startups using real-options PTRS & TVPI.", "category": "portfolio"},
    {"name": "bci_run_master_foundry_audit", "description": "Master 10-Gate Capstone Orchestrator: runs Idea -> Pareto -> Edge-ASIC -> RF -> HIL -> DHR -> GLP -> SIV -> Payer -> Post-Market in one atomic SHA-256 certificate.", "category": "orchestrator"},
    {"name": "bci_verify_iec62366_human_factors", "description": "Verify IEC 62366-1 & FDA Human Factors summative usability (n>=15 per user group, >=95% critical task success, 0 safety-critical use errors, <=2.0s emergency mute).", "category": "human_factors"},
    {"name": "bci_export_openapi_spec", "description": "Dynamically export a complete OpenAPI 3.1.0 specification JSON covering the NeuroForge OS Gateway and all BCI MCP tools.", "category": "openapi"},
    {"name": "bci_verify_implant_materials", "description": "Verify biocompatible implant materials (ISO 10993-5/18), reversible electrode coating CIC (SIROF/PEDOT/TiN/PtIr), thin-film bending stiffness, and 5-yr WVTR moisture barrier.", "category": "materials"},
    {"name": "bci_verify_multimodal_sensor_fusion", "description": "Verify real-time multi-modal BCI sensor fusion (ECoG+IMU, TD-fNIRS+EEG, etc.): PTP/LSL clock skew, artifact cancellation SNR gain, and graceful single-stream fallback.", "category": "fusion"},
    {"name": "bci_verify_pediatric_bci_safety", "description": "Verify pediatric/neonatal BCI scaling: thin-skull tFUS MI (<=1.5), developing-cortex thermal cap (<=1.5 C), growing-skull lead slack (>=15 mm), and 21 CFR 50 Subpart D.", "category": "pediatric"},
    {"name": "bci_verify_sleep_phase_lock", "description": "Verify closed-loop slow-wave sleep (0.5-1.25 Hz) up-state phase locking (PLV >=0.65, latency <=45 ms), REM preservation (>=90%), micro-arousals (<=5/hr), and 8-hr thermal cap (<=1.0 C).", "category": "sleep_bci"},
    {"name": "bci_verify_endovascular_bci", "description": "Verify no-craniotomy endovascular stent-electrode BCI: venous lumen obstruction <=25%, DAPT >=90 days, radial safety factor >=2.0x, and fluoroscopy <=2.0 Gy.", "category": "endovascular"},
    {"name": "bci_verify_speech_bci_pipeline", "description": "Verify real-time speech BCI streaming latency (<=80 ms), large-vocab WER (<=15%), and inner-speech mental privacy articulatory gate (<=0.5 false triggers/hr).", "category": "speech_bci"},
    {"name": "bci_verify_fda_depict_diversity", "description": "Verify FDA DEPICT Act / FDORA Diversity Action Plan, Fitzpatrick I-VI skin-tone optical SNR parity (<=3.0 dB gap), and decentralized mobility-impaired trial access.", "category": "diversity_equity"},
    {"name": "bci_generate_factory_scorecard", "description": "Dynamically introspect NeuroForge OS to emit a cryptographically signed 60-tool Factory Readiness Scorecard.", "category": "scorecard"},
    {"name": "bci_stream_closed_loop_telemetry", "description": "Generate physics-grounded closed-loop BCI telemetry frames with live fault injection (thermal spike, confidence drop, impedance open) and fail-closed PCCP interlock verification.", "category": "live_stream"},
    {"name": "bci_generate_informed_consent_pack", "description": "Generate and audit a patient-facing FDA 21 CFR 50.25 BCI Informed Consent Form with Flesch-Kincaid <=9.0 readability, explant escrow disclosure, and zero hype.", "category": "consent_ethics"},
    {"name": "bci_run_cross_modality_stress_test", "description": "Execute 8 paired nominal-PASS + adversarial-BLOCK cross-modality boundary stress tests (HIL, DHR, RF/SAR, CIC, Pediatric, Sleep, Endovascular, Speech) in one sweep.", "category": "stress_bench"},
    {"name": "bci_model_strategic_exit_fit", "description": "Model strategic MedTech/NeuroTech M&A acquirer fit, clinical milestone exit valuation curves (Pre-IDE -> EFS -> PMA -> Commercial), and diligence readiness premium.", "category": "strategic_exits"},
    {"name": "bci_audit_supply_chain_resilience", "description": "Audit BCI implantable BOM dual-sourcing (ASIC foundry, hermetic feedthrough), battery buffer runway, ISO 13485 supplier qualification, and geopolitical concentration.", "category": "supply_resilience"},
    {"name": "bci_generate_investor_pitch_room", "description": "Synthesize a complete BCI Investor Pitch-Room & Diligence Q&A pack chaining 10-Gate Master Foundry, Strategic Exit Fit, and Supply-Chain Resilience.", "category": "pitchroom"},
    {"name": "bci_verify_opm_meg_wearable", "description": "Verify wearable quantum OPM-MEG (Rb-87 vapor cell): active magnetic nulling (<=5 nT), scalp surface temp (<=41 C), noise floor (<=15 fT/rtHz), and crosstalk (<=3%).", "category": "quantum_opm"},
    {"name": "bci_verify_brain_spine_bridge", "description": "Verify Brain-Spine Interface (BSI) cortical-to-epidural motor bridge: gait latency (<=100 ms), spinal charge density (<=30 uC/cm^2), and autonomic dysreflexia BP halt watchdog.", "category": "brain_spine"},
    {"name": "bci_model_clinical_trial_insurance", "description": "Model IRB-mandated BCI clinical trial liability insurance premiums ($5M-$10M aggregate) and ring-fenced post-trial explant escrow reserves.", "category": "insurance_escrow"},
    {"name": "bci_certify_foundry_release", "description": "Master 70-Tool Release Certifier: runs live Scorecard, 8/8 Red-Team Gauntlet, 8/8 Cross-Modality Stress Test, and OpenAPI 3.1 sync into one signed certificate.", "category": "release_cert"},
    {"name": "bci_audit_portal_and_routes", "description": "Zero-Drift Portal QA Auditor: verifies every navigation link on / has a valid gateway handler, MCP counts are synced, and Truth-in-Evidence banner is present.", "category": "qa_audit"},
    {"name": "bci_model_hospital_vac_roi", "description": "Model Hospital Value Analysis Committee (VAC) per-case contribution margin (MS-DRG + CMS NTAP + ICU savings - ASP - OR cost) and hospital adoption approval readiness.", "category": "hospital_vac"},
    {"name": "bci_design_neurorehab_protocol", "description": "Verify Hebbian closed-loop stroke/SCI neuro-rehabilitation contingent feedback latency (<=250 ms), dosage, and projected Fugl-Meyer FMA-UE MCID gain (>=+5.25 pts).", "category": "neurorehab"},
    {"name": "bci_generate_provisional_patent_outline", "description": "Generate USPTO provisional patent claim architecture (System, Interlock, PCCP), check 35 U.S.C. 102 disclosure bar, and recommend patent vs. trade-secret split.", "category": "patent_ip"},
    {"name": "bci_generate_founder_onboarding_plan", "description": "Generate a 90-day Day-1-to-FDA-Pre-Sub BCI founder execution playbook mapped to exact NeuroForge CLI commands and MCP tools.", "category": "onboarding"},
    {"name": "bci_run_startup_arena_leaderboard", "description": "Rank all 8 NeuroForge OS reference BCI startups head-to-head across safety, ITR, speed-to-revenue, Hospital VAC ROI, reg/cyber, and M&A exit ceiling.", "category": "arena"},
    {"name": "bci_verify_iec62304_firmware", "description": "Verify IEC 62304 Class C safety-critical BCI firmware: MC/DC >=95%, ISR WCET <=500 us, zero malloc() in ISR, hardware WDT <=50 ms, 0 SOUP CVEs, and signed A/B bootloader.", "category": "firmware"},
    {"name": "bci_run_empirical_open_dataset_bench", "description": "Run real-file 8-channel PhysioNet EEGBCI-schema CSV ingestion, SHA-256 provenance, subject-disjoint anti-leakage, ICC(2,1), and FDA PCCP benchmark.", "category": "empirical_data"},
    {"name": "bci_simulate_cohort_digital_twin", "description": "Simulate an N-patient longitudinal BCI cohort (12-36 mo) with glial scar impedance Z(t), micro-motion SNR decay, PCCP recalibration burden, and Kaplan-Meier survival.", "category": "digital_twin"},
    {"name": "bci_run_ide_clinical_trial", "description": "Run an in-silico FDA 21 CFR 812 IDE clinical trial with O'Brien-Fleming DSMB stopping gate, primary safety/efficacy endpoints, statistical power, and CMS TCET readiness.", "category": "clinical_trial"},
    {"name": "bci_audit_production_readiness", "description": "Audit multi-tenant PBKDF2 auth, API keys, rate limiting, CORS, Prometheus /metrics, and cloud container artifacts (Dockerfile, compose, render.yaml, fly.toml).", "category": "cloud_prod"},
    {"name": "bci_submit_compute_job", "description": "Run neural CSV ingestion, SHA-256 provenance, channel QC, and Delta/Theta/Alpha/Beta/Gamma spectral bandpower analysis via the compute worker.", "category": "compute_jobs"},
    {"name": "bci_verify_mems_foundry_yield", "description": "Verify MEMS/thin-film polyimide wafer yield (Murphy model), MIL-STD-883 hermetic helium leak rate (<=1e-9), and Arrhenius ROS soak longevity.", "category": "mems_foundry"},
    {"name": "bci_verify_surgical_robot_dynamics", "description": "Verify robotic micro-insertion Euler needle buckling safety factor, brain-pulsation vision loop latency (<=15 ms), and cortical vessel clearance.", "category": "surgical_robotics"},
    {"name": "bci_verify_battery_free_wireless_power", "description": "Verify Motif/Starfish-class battery-free magnetoelectric/inductive/ultrasonic wireless power margin, FCC SAR, ISO 14708-3 heating, and multi-node TDMA sync.", "category": "wireless_power"},
    {"name": "bci_model_pharma_biomarker_program", "description": "Model Kernel/CoMind-class Pharma CNS clinical-trial biomarker CRO contract economics, Neurotech Operator cap-fit QC, inter-site ICC, and FDA BQP readiness.", "category": "pharma_biomarker"},
    {"name": "bci_verify_os_accessibility_and_home_ops", "description": "Verify Synchron/Blackrock-class consumer OS HID Switch-Control latency (<=45 ms), caregiver donning burden, offline local fallback, and home uptime SLA.", "category": "os_accessibility"},
    {"name": "bci_analyze_frontier_bci_landscape", "description": "Teardown of 14 real-world frontier BCI startups (Neuralink, Precision, Synchron, Paradromics, Science, Merge, Nudge, Kernel, CoMind, ONWARD, Motif, Forest, Starfish, Blackrock) mapped to NeuroForge OS.", "category": "landscape_intel"},
    {"name": "bci_verify_mri_conditional_safety", "description": "Verify INBRAIN/ClearPoint-class 3T MRI conditional safety: ASTM F2182 RF heating (<=2.0 C), F2052 deflection, graphene artifact radius, and iMRI targeting error (<=1.0 mm).", "category": "mri_safety"},
    {"name": "bci_verify_closed_loop_seizure_rns", "description": "Verify NeuroPace/Percept-class responsive closed-loop seizure detection latency (<=100 ms), sensitivity (>=92%), false-stim rate (<=2/day), and >=8-year battery longevity.", "category": "seizure_rns"},
    {"name": "bci_verify_consumer_neuromotor_scale", "description": "Verify CTRL-labs/Neurable/Emotiv-class consumer sEMG/dry-EEG impedance, BLE gesture latency (<=15 ms), 100k-unit BOM COGS (<=$150), and blended LTV/CAC (>=3.0x).", "category": "consumer_emg"},
    {"name": "bci_evaluate_rwe_label_expansion", "description": "Verify Rune Labs/BrainSense-class longitudinal RWE registry (patient-years, LFP+wearable completeness, 21 CFR Part 11 audit, missingness bias) for FDA sPMA label expansion.", "category": "rwe_registry"},
    {"name": "bci_verify_wetware_mea_life_support", "description": "Verify Cortical Labs/Koniku-class biological neuron CMOS-MEA incubator homeostasis (37 C, 5% CO2, pH 7.35, osmolarity), mycoplasma sterility, and ISSCR bioethics.", "category": "wetware_mea"},
    {"name": "bci_verify_xr_aac_bci_system", "description": "Verify Cognixion/NextMind-class AR/XR SSVEP/P300 photosensitive safety (IEEE 1789), gaze+EEG fusion latency (<=120 ms), and Medicare DMEPOS HCPCS E2510 margin.", "category": "xr_aac"},
    {"name": "bci_verify_vagus_bioelectronic_therapy", "description": "Verify SetPoint/LivaNova/Cala-class vagus/peripheral nerve cuff ratio (1.15-1.6x), bradycardia floor (>=45 bpm), and off-target C-fiber selectivity.", "category": "vagus_bioelec"},
    {"name": "bci_verify_cochlear_neuroprosthetic", "description": "Verify Cochlear/Envoy-class intracochlear insertion force (<=30 mN), CIS latency (<=10 ms), channel crosstalk, and subcutaneous mic SNR.", "category": "cochlear_neuro"},
    {"name": "bci_verify_ecap_closed_loop_scs", "description": "Verify Saluda Evoke-class closed-loop ECAP spinal cord stimulation artifact blanking (<=150 us), postural therapeutic window (>=90%), and charge balance.", "category": "ecap_scs"},
    {"name": "bci_verify_saint_tms_protocol", "description": "Verify Magnus SAINT/BrainsWay-class accelerated fMRI-guided TMS IFCN seizure bounds (<=120% RMT), neuronav error (<=2.0 mm), and coil temp (<=41 C).", "category": "saint_tms"},
    {"name": "bci_verify_home_tdcs_and_acoustic", "description": "Verify Flow/Elemind/Beacon-class home tDCS scalp current density (<=0.08 mA/cm^2), impedance auto-ramp-down, and overnight acoustic SPL cap (<=65 dBA).", "category": "home_tdcs"},
    {"name": "bci_certify_century_ecosystem", "description": "MCP Tool #100: Emit the SHA-256 signed NeuroForge OS 100-Tool Century Certificate verifying 92 bci_* packages, 12 flagship startups, and 32 frontier neurotech leaders.", "category": "century_cert"},
    {"name": "bci_verify_bbb_fus_delivery", "description": "Verify Carthera/Insightec-class focused ultrasound Blood-Brain Barrier (BBB) opening: stable cavitation MI (0.3-0.8), PCD broadband hemorrhage guard, and 24h re-closure.", "category": "bbb_delivery"},
    {"name": "bci_verify_cortical_v1_vision", "description": "Verify Blindsight/Orion-class occipital V1 cortical visual prosthesis simultaneous current summation (<=400 uA afterdischarge limit), >=20 Hz fusion, and LogMAR acuity.", "category": "cortical_vision"},
    {"name": "bci_verify_sacral_autonomic_bci", "description": "Verify Axonics/InterStim-class closed-loop sacral continence neuroprosthetic inhibition latency, lead impedance, 10+ yr IPG longevity, and FDA responder threshold.", "category": "sacral_autonomic"},
    {"name": "bci_verify_baroreflex_cardiac_pacing", "description": "Verify CVRx Barostim/Ceryx-class carotid baroreflex & RSA autonomic pacing hemodynamic syncope guard (delta_SBP <=35 mmHg) and arrhythmia blanking interlock.", "category": "baroreflex_pacing"},
    {"name": "bci_verify_rem_sleep_bci_protocol", "description": "Verify Prophetic/Remspace-class REM-sleep lucidity BCI staging F1 (>=0.80), REM architecture preservation (>=85%), arousal cap, and nocturnal MI limit.", "category": "rem_sleep"},
    {"name": "bci_get_40_company_neurotech_matrix", "description": "Return the complete 4-wave, 40-company frontier neurotech ecosystem matrix covered by NeuroForge OS.", "category": "wave4_matrix"},
    {"name": "bci_verify_hypoglossal_apnea_stim", "description": "Verify Inspire/Nyxoah-class hypoglossal nerve (XII) sleep-apnea stimulation: Sher AHI reduction (>=50% & <20), inspiratory trigger (<=120 ms), and thermal cap.", "category": "hypoglossal_apnea"},
    {"name": "bci_verify_paired_stroke_plasticity", "description": "Verify Vivistim/IpsiHand-class paired-VNS & ipsilesional stroke neuroplasticity coupling window (<=500 ms), exoskeleton force cap (<=25 N), and FMA-UE gain.", "category": "paired_plasticity"},
    {"name": "bci_verify_directional_dbs_steering", "description": "Verify Aleva/Vercise-class 8-contact directional segmented DBS VTA sweet-spot overlap (>=70%), internal-capsule spillover (<=10%), and MICC balance.", "category": "directional_dbs"},
    {"name": "bci_verify_cranial_etns_and_ren", "description": "Verify NeuroSigma/Cefaly/Theranica-class pediatric ADHD eTNS & migraine REN dermal current density, nocturnal adherence, and Class II clinical responder rate.", "category": "cranial_ren"},
    {"name": "bci_verify_vr_fes_clinic_fleet", "description": "Verify g.tec recoveriX/MindMaze/Bitbrain-class VR+FES clinical EEG-BCI latency (<=20 ms), FES artifact rejection, and multi-patient therapist clinic ROI.", "category": "vr_neurorehab"},
    {"name": "bci_certify_50_company_universe", "description": "Emit the SHA-256 signed 50-Company Neurotech Universe & 100+ Package Centennial Certificate across all 5 waves, 104 packages, 112 MCP tools, and 14 startups.", "category": "universe_50"},
    {"name": "bci_verify_rapid_icu_eeg_triage", "description": "Verify Ceribell/Zeto/Epitel-class point-of-care ICU EEG setup speed (<=6 min), NCSE sensitivity (>=90%), false-alarm rate (<=0.5/hr), and hospital transfer savings.", "category": "rapid_icu_eeg"},
    {"name": "bci_verify_hd_probe_spike_sorting", "description": "Verify Neuropixels/Open Ephys/Ripple-class silicon-probe spike sorting (ISI <=1.5%, presence >=0.85, drift <=15 um) and zero-drop DMA telemetry.", "category": "spike_sorting"},
    {"name": "bci_verify_hdtcs_efield_montage", "description": "Verify Neuroelectrics/Soterix-class HD-tCS MRI-FEM cortical E-field (0.25-2.0 V/m), focality ratio (>=2.0x), and per-electrode/total current caps.", "category": "hdtcs_fem"},
    {"name": "bci_audit_wellness_vs_device_claims", "description": "Audit Muse/Humm/Halo-class consumer neuro-wearable marketing copy against FDA General Wellness vs. regulated medical-device claim boundaries.", "category": "wellness_claims"},
    {"name": "bci_verify_cns_microrobot_delivery", "description": "Verify Bionaut/MagnebotiX-class magnetically-guided CNS micro-robot propulsion speed (<=2 mm/s), tracking error (<=0.5 mm), tissue shear, and retrieval.", "category": "cns_microrobot"},
    {"name": "bci_certify_60_company_galaxy", "description": "Emit the SHA-256 signed 60-Company Neurotech Galaxy Certificate across all 6 waves, 110 bci_* packages, 118 MCP tools, and 15 flagship startups.", "category": "galaxy_60"},
    {"name": "bci_match_startup_to_60_leaders", "description": "Match any plain-English BCI startup idea against the 60-company galaxy, identify top safety/reg MCP tools and bottlenecks, and generate a 1-click launch vision.", "category": "foundry_wizard"},
    {"name": "bci_compute_full_fleet_leaderboard", "description": "MCP Tool #120: Dynamically rank all 15 live scaffolded NeuroForge OS BCI startups across speed-to-revenue, gross margin, DHF artifacts, and composite score.", "category": "roi_benchmark"},
    {"name": "bci_parse_edf_and_bids_header", "description": "Parse a real 256-byte clinical EDF/EDF+ binary header (base64) and validate BIDS *_eeg.json sidecar fields with zero external dependencies.", "category": "clinical_interop"},
    {"name": "bci_generate_fda_estar_manifest", "description": "Generate a SHA-256 signed FDA CDRH eSTAR-aligned 510(k)/De Novo/IDE Pre-Submission manifest for any NeuroForge OS startup.", "category": "fda_estar"},
    {"name": "bci_run_15_startup_live_bench", "description": "Execute 30 paired Nominal-PASS + Adversarial-BLOCK safety probes across all 15 flagship startups and emit a SHA-256 signed fleet verification certificate.", "category": "fleet_bench"},
    {"name": "bci_audit_eu_mdr_gspr_and_hipaa", "description": "Audit EU MDR 2017/745 Annex I GSPR (EUDAMED UDI-DI, CER, ISO 13485) and US HIPAA 45 CFR 164.312 technical safeguards.", "category": "global_compliance"},
    {"name": "bci_run_coupled_physics_to_pnl", "description": "North Star v2.0: Run 5-domain coupled Physics-to-P&L cascade (Bioheat, MEMS Yield, Wireless BW, IDE Trial, VAC Margin) with deterministic Autonomous Spec-Repair.", "category": "codesign_v2"},
    {"name": "bci_generate_boardroom_ic_memo", "description": "Synthesize a SHA-256 signed Boardroom Investment Committee & FDA Diligence Memo combining Coupled Co-Design, FDA eSTAR, EU MDR/HIPAA, and 60-Leader positioning.", "category": "boardroom_ic"},
    {"name": "bci_run_venture_monte_carlo", "description": "Run a 1,000-trial deterministic Monte Carlo BCI venture & clinical risk simulation (GLP/FDA/fab rework) outputting P10/P50/P90 Months-to-FIH and Cash-to-FIH.", "category": "monte_carlo_risk"},
    {"name": "bci_run_closed_loop_cursor_sim", "description": "Run a closed-loop 2D BCI cursor Fitts's Law throughput simulation under configurable neural SNR, cross-day drift, edge latency, and PCCP safe abstention.", "category": "realtime_decoder"},
    {"name": "bci_plan_explant_and_eol_escrow", "description": "Verify ring-fenced patient explant surgical escrow (>=1.0x coverage), third-party firmware continuity escrow, and passive safe EOL deactivation to prevent patient abandonment.", "category": "explant_eol"},
    {"name": "bci_simulate_multicenter_enrollment", "description": "MCP Tool #130: Simulate multi-center academic neurosurgical trial site activation, screen-failure yield, monthly enrollment curve, and projected Last-Patient-In (LPI) month.", "category": "site_enrollment"},
    {"name": "bci_verify_sterilization_and_packaging", "description": "Verify ISO 11135/11137 terminal sterilization (SAL <= 1e-6), ISO 10993-7 EtO/ECH residuals, Gamma/E-Beam CMOS tolerance, and ASTM F1980 shelf-life packaging.", "category": "sterilization_val"},
    {"name": "bci_verify_or_surgical_workflow", "description": "Verify Operating Room (OR) neurosurgical skin-to-skin time budget, sterile-field integrity, intraoperative impedance check speed, and surgeon learning curve.", "category": "or_workflow"},
    {"name": "bci_model_payer_coding_and_lcd", "description": "Model CMS CPT Category I/III, MS-DRG + NTAP add-on payment headroom, CMS TCET Breakthrough eligibility, and commercial prior-authorization denial risk.", "category": "payer_coding"},
    {"name": "bci_audit_qms_capa_and_recall", "description": "Triage FDA 21 CFR Part 7 Class I/II/III recall health hazard evaluation, 21 CFR 806 10-day reporting trigger, and 21 CFR 820.100 CAPA closure SLA.", "category": "qms_capa"},
    {"name": "bci_evaluate_speech_phoneme_decoder", "description": "Evaluate streaming neural speech prostheses: open-vocab WER (<=15%), PER (<=18%), WPM (>=55), audio latency (<=160 ms), and silent-thought inner-speech privacy.", "category": "speech_eval"},
    {"name": "bci_model_implant_battery_aging", "description": "Model 10-year implantable Li-ion/solid-state battery cycle-aging SoH curve at 37 C, inductive charge delta_T (<=2.0 C), and hermetic canister swelling margin.", "category": "battery_aging"},
    {"name": "bci_verify_iec60601_emc_esd", "description": "Verify IEC 60601-1-2 Ed. 4.1 EMC/ESD (>=15/8 kV, >=10 V/m RF) and ISO 14708-3 defibrillator/electrocautery survival.", "category": "emc_safety"},
    {"name": "bci_verify_preclinical_to_fih_translation", "description": "Verify GLP large-animal (ovine/porcine/NHP) to human skull/CSF anatomical scaling and cadaveric surgical rehearsal for FDA IDE translation.", "category": "preclinical_scale"},
    {"name": "bci_verify_continual_decoder_stability", "description": "Verify nightly self-supervised BCI decoder adaptation against catastrophic forgetting (<=3% drop), KL-divergence PCCP bounds, and auto-rollback.", "category": "continual_ai"},
    {"name": "bci_certify_v2_140_tool_platform", "description": "MCP Tool #140: Emit the SHA-256 signed NeuroForge OS v2.0 140-Tool Master Capstone Certificate across 132 packages, 15 startups, and 60 frontier leaders.", "category": "v2_capstone"},
    {"name": "bci_audit_524b_rta_sbom_gate", "description": "MCP Tool #141: Audit FDA Section 524B Refuse-to-Accept premarket cybersecurity controls, AEAD wireless telemetry, hardware stim lockout, and CycloneDX 1.5 SBOM.", "category": "cyber_524b_v21"},
    {"name": "bci_simulate_bids_nwb_drift_calibration", "description": "MCP Tool #142: Simulate Day-1-to-Day-N latent neural manifold rotation/impedance creep, Procrustes few-shot re-calibration, and BIDS 1.9 / NWB 2.7 manifest.", "category": "bids_drift_v21"},
    {"name": "bci_audit_neurorights_and_ai_act", "description": "MCP Tool #143: Audit Colorado HB24-1058, California SB 1223, EU AI Act High-Risk Annex III, and UNESCO/Chile neurorights cognitive-liberty compliance.", "category": "neurorights_v21"},
    {"name": "bci_audit_iso10993_biocompat", "description": "MCP Tool #144: Audit ISO 10993 CNS biocompatibility matrix (cytotoxicity, USP <85> CSF endotoxin, GFAP/NeuN gliosis, ISO 10993-18 TRA MoS).", "category": "biocompat_v22"},
    {"name": "bci_verify_lead_mech_fatigue", "description": "MCP Tool #145: Verify 10-year chronic implantable lead S-N pulsatility fatigue safety factor, MIL-STD-883 He hermeticity, bend radius, and anchor strength.", "category": "lead_fatigue_v22"},
    {"name": "bci_model_hospital_reimburse_ops", "description": "MCP Tool #146: Model Hospital Center-of-Excellence (CoE) MS-DRG/NTAP margin, CMS-0057-F prior-auth SLA, appeal overturn, and FCE gross margin.", "category": "reimburse_ops_v22"},
    {"name": "bci_verify_mri_rf_conditional", "description": "MCP Tool #147: Verify 1.5T/3.0T MRI RF lead-tip heating (<=2.0 C), ASTM F2052/F2213 force/torque, and ISO/TS 10974 MR-Conditional labeling.", "category": "mri_rf_v23"},
    {"name": "bci_audit_home_caregiver_ops", "description": "MCP Tool #148: Audit IEC 60601-1-11 home healthcare readiness, caregiver donning burden, coil misalignment margin, and tele-BCI MTTR.", "category": "home_ops_v23"},
    {"name": "bci_audit_postapproval_rwe_registry", "description": "MCP Tool #149: Audit FDA Section 522 post-approval neurosurgical RWE registry 5-year retention, explant-free survival, SAE ratio, and UDI linkage.", "category": "rwe_522_v23"},
    {"name": "bci_certify_150_tool_platform", "description": "MCP Tool #150: Emit the SHA-256 signed NeuroForge OS v2.3 150-Tool Sesquicentennial Master Certificate across 142 packages, 51 routes, 15 startups, and 60 leaders.", "category": "sesqui_150_v23"},
    {"name": "bci_verify_s1_tactile_icms", "description": "MCP Tool #151: Verify bidirectional S1 somatosensory ICMS tactile feedback charge (<=40 nC), grasp latency (<=35 ms), and M1 blanking coexistence.", "category": "s1_icms_v24"},
    {"name": "bci_audit_opto_sono_gene_safety", "description": "MCP Tool #152: Audit optogenetic/sonogenetic AAV vector dose, DRG biodistribution, NAb exclusion, and photothermal safety.", "category": "opto_gene_v24"},
    {"name": "bci_verify_neuromorphic_spike_asic", "description": "MCP Tool #153: Budget 1,024-65,536 ch event-driven neuromorphic spike-compression ASICs (>=100x compression, <=25 mW, >=92% F1).", "category": "neuromorphic_v24"},
    {"name": "bci_verify_psych_biomarker_dbs", "description": "MCP Tool #154: Verify closed-loop TRD/OCD psychiatric DBS biomarker AUC (>=0.80), sleep lockout, and hypomania watchdog.", "category": "psych_dbs_v25"},
    {"name": "bci_model_stroke_neuroplasticity", "description": "MCP Tool #155: Model Hebbian BCI-FES/exoskeleton stroke neuroplasticity (<=200 ms contingency) and 12-wk FMA-UE >=5.25 MCID.", "category": "stroke_rehab_v25"},
    {"name": "bci_verify_neurochemical_fscv", "description": "MCP Tool #156: Verify chronic implantable FSCV dopamine/serotonin sensor 90-day biofouling retention, selectivity, and etch safety.", "category": "neurochem_fscv_v25"},
    {"name": "bci_verify_robotic_neurosurgery", "description": "MCP Tool #157: Verify robotic micro-thread/stereotactic neurosurgical insertion (<=0.50 mm RMSE, >=0.25 mm pial vessel clearance, <=50 ms E-stop).", "category": "surgical_robot_v3"},
    {"name": "bci_audit_neural_os_interop", "description": "MCP Tool #158: Audit cross-vendor Neural OS IEEE P2731 metadata, LSL sync, <=15 ms OS HID bridge, and zero-trust raw-stream app sandbox.", "category": "neural_os_v3"},
    {"name": "bci_verify_v3_clinical_fleet_readiness", "description": "MCP Tool #159: Orchestrate 6-pillar North Star v3.0 clinical & OS readiness audit across Cyber 524B, ISO 10993, 3T MRI, Home, Robot & OS Interop.", "category": "v3_northstar"},
    {"name": "bci_certify_v3_160_tool_northstar", "description": "MCP Tool #160: Emit the SHA-256 signed NeuroForge OS v3.0 North Star 160-Tool / 151-Package Master Certificate.", "category": "v3_northstar"},
    {"name": "bci_verify_nfm_zero_shot_transfer", "description": "MCP Tool #161: Verify cross-subject NFM Day-0 zero-shot (>=72%) & 5-min few-shot (>=88%) transfer with zero pretrain leakage.", "category": "nfm_transfer_v31"},
    {"name": "bci_verify_cadaver_rehearsal", "description": "MCP Tool #162: Audit Pre-IDE human cadaver implantation/explantation rehearsal (>=3 surgeons, 0 tears, <=1.5 mm flush-fit).", "category": "cadaver_sim_v31"},
    {"name": "bci_audit_global_multiregion_trial", "description": "MCP Tool #163: Harmonize simultaneous FDA IDE, EU MDR, UK MHRA & Japan PMDA pivotal BCI trials (ISO 14155 + ICH E6(R3)).", "category": "global_trial_v31"},
    {"name": "bci_verify_opm_spintronic_meg", "description": "MCP Tool #164: Verify wearable room-temperature OPM/spintronic MEG sensitivity (<=15 fT/rtHz), <=2 nT active nulling, and >=30 deg motion.", "category": "opm_meg_v32"},
    {"name": "bci_verify_pediatric_rns_growth", "description": "MCP Tool #165: Audit pediatric refractory epilepsy RNS skull thickness, >=15 mm somatic growth slack, and FDA 21 CFR 50 Subpart D.", "category": "pediatric_rns_v32"},
    {"name": "bci_model_bci_venture_runway", "description": "MCP Tool #166: Model BCI venture non-dilutive NIH/ARPA-H grant leverage (>=20%), FIH cash runway (>=18 mo), and founder dilution.", "category": "venture_runway_v32"},
    {"name": "bci_verify_auditory_tinnitus_bci", "description": "MCP Tool #167: Verify auditory/tinnitus BCI phase-lock latency (<=8 ms), SiN/THI gain, <=30 uC/cm^2 charge, and 0% facial-nerve co-activation.", "category": "auditory_v33"},
    {"name": "bci_verify_autonomic_organ_bci", "description": "MCP Tool #168: Verify autonomic bioelectronic VNS/baroreflex duty cycle (<=25%), bradycardia interlock, and <=15 mmHg cuff pressure.", "category": "autonomic_v33"},
    {"name": "bci_score_startup_end_to_end_readiness", "description": "MCP Tool #169: Compute 0-100 End-to-End BCI Startup Readiness Index across Cyber 524B, ISO 10993, Cadaver, CoE, VC Runway & Neural OS.", "category": "e2e_readiness_v33"},
    {"name": "bci_certify_170_tool_platform", "description": "MCP Tool #170: Emit the SHA-256 signed NeuroForge OS v3.3 170-Tool / 160-Package Master Certificate.", "category": "milestone_170_v33"},
    {"name": "bci_verify_phased_tfus_aberration", "description": "MCP Tool #171: Verify CT-guided phased-array tFUS skull aberration (<=0.15 lambda), standing-wave ratio (<=0.35), and FDA acoustic limits.", "category": "phased_tfus_v34"},
    {"name": "bci_verify_ees_gait_bridge", "description": "MCP Tool #172: Audit cortical-to-epidural spinal stimulation (EES) gait burst latency (<=80 ms), symmetry, and autonomic dysreflexia interlock.", "category": "ees_gait_v34"},
    {"name": "bci_generate_ctgov_prs_pack", "description": "MCP Tool #173: Generate and audit a 42 CFR Part 11 / FDAAA 801 ClinicalTrials.gov PRS registration & independent DSMB charter pack.", "category": "ctgov_prs_v34"},
    {"name": "bci_verify_cleanroom_wafer_yield", "description": "MCP Tool #174: Verify ISO Class 5 thin-film BCI wafer yield (>=95% site, >=70% die), particle hygiene, and >=5 yr ROS soak.", "category": "cleanroom_yield_v35"},
    {"name": "bci_audit_explant_forensics", "description": "MCP Tool #175: Audit post-explant SEM/EIS failure analysis, micro-CT chain-of-custody, <=1% delamination, and <=30-day CAPA.", "category": "explant_forensics_v35"},
    {"name": "bci_verify_cognitive_load_pacing", "description": "MCP Tool #176: Verify sustainable multi-hour BCI NASA-TLX cognitive load (<=65), theta/alpha fatigue drift, and adaptive pacing.", "category": "cognitive_load_v35"},
    {"name": "bci_verify_sws_memory_bci", "description": "MCP Tool #177: Verify closed-loop SWS up-state phase-locking (>=80%), spindle enhancement, <=3/hr micro-arousals, and REM preservation.", "category": "sws_memory_v36"},
    {"name": "bci_verify_pain_biomarker_bci", "description": "MCP Tool #178: Verify chronic neuropathic pain biomarker decoding (AUC >=0.82), >=30% NRS reduction, and >=25% opioid sparing.", "category": "pain_bci_v36"},
    {"name": "bci_verify_wireless_charging_thermal", "description": "MCP Tool #179: Verify transcutaneous wireless implant charging skin temp (<=41 C), receiver delta_T (<=2 C), and <=200 ms FOD cutoff.", "category": "wireless_charge_v36"},
    {"name": "bci_certify_180_tool_platform", "description": "MCP Tool #180: Emit the SHA-256 signed NeuroForge OS v3.6 180-Tool / 170-Package / 60-Route Master Certificate.", "category": "milestone_180_v36"},
    {"name": "bci_verify_v1_cortical_vision", "description": "MCP Tool #181: Verify V1 visual cortex phosphene count (>=60), <=16 sync channels, >=20 Hz refresh, and after-discharge seizure guard.", "category": "v1_vision_v37"},
    {"name": "bci_verify_bci_wheelchair_safety", "description": "MCP Tool #182: Audit ISO 7176 shared-autonomy BCI wheelchair braking (<=250 ms), >=0.35 m LiDAR clearance, and cliff cutoff.", "category": "wheelchair_v37"},
    {"name": "bci_audit_pharma_biomarker_cdx", "description": "MCP Tool #183: Qualify CNS pharma Phase II/III EEG/MEG/fNIRS companion biomarkers (ICC >=0.80, CV <=8%, >=1.5x enrichment lift).", "category": "pharma_cdx_v37"},
    {"name": "bci_verify_optrode_photonics", "description": "MCP Tool #184: Verify silicon-photonics optrode waveguide loss (<=3.5 dB/cm), micro-LED WPE (>=12%), and <=1.5 C photothermal rise.", "category": "optrode_v38"},
    {"name": "bci_audit_organoid_wetware_mea", "description": "MCP Tool #185: Audit living brain organoid wetware MEA perfusion oxygenation (>=40 mmHg), <=10% necrosis, and ISSCR ethics.", "category": "organoid_v38"},
    {"name": "bci_verify_semg_wrist_bci", "description": "MCP Tool #186: Verify high-density wrist sEMG gesture accuracy (>=94%), <=30 ms latency, <=4% sweat drift, and >=16 h battery.", "category": "semg_wrist_v38"},
    {"name": "bci_audit_prod_saas_readiness", "description": "MCP Tool #187: Audit all 5 NeuroForge OS v4.0 production SaaS pillars (modular WSGI, SQLite/PG RLS storage, RBAC/JWT, /workspace-v4, K8s/Nginx).", "category": "prod_saas_v4"},
    {"name": "bci_certify_v4_prod_platform", "description": "MCP Tool #188: Emit the SHA-256 signed NeuroForge OS v4.0 Production Modular Scalable SaaS Certificate (179 packages, 188 tools, 63 routes).", "category": "prod_saas_v4"},
]


def _call_dhf_and_receipt(args: Dict[str, Any]) -> Dict[str, Any]:
    dhf = build_dhf_readiness_report(
        device_name=str(args.get("device_name", "NeuroForge Device")),
        modality=str(args.get("modality", "intracortical")),
        device_class=str(args.get("device_class", "Class III")),
        completed_artifacts=list(args.get("completed_artifacts", [])),
    )
    raw_zip, manifest = create_signed_receipt_zip(
        startup_slug=str(args.get("startup_slug", "neuroforge-device")),
        dossier_payload={"dhf_readiness": dhf},
    )
    verified = verify_signed_receipt_zip(raw_zip)
    return {
        "dhf_readiness": dhf,
        "receipt_manifest": manifest,
        "receipt_verified": verified["valid"],
        "receipt_zip_b64_len": len(base64.b64encode(raw_zip)),
    }


_DISPATCH: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]] = {
    "bci_check_shannon_stim": lambda a: evaluate_stimulation_safety(**a).to_dict(),
    "bci_check_bioheat_iso14708": lambda a: evaluate_implant_bioheat(**a).to_dict(),
    "bci_check_tfus_acoustics": lambda a: evaluate_tfus_protocol(**a).to_dict(),
    "bci_check_td_fnirs_dtof": lambda a: evaluate_td_fnirs_dtof(**a).to_dict(),
    "bci_check_biohybrid_dna": lambda a: evaluate_biohybrid_construct(**a).to_dict(),
    "bci_check_cmos_afe": lambda a: evaluate_neural_afe(**a).to_dict(),
    "bci_check_retinal_pv": lambda a: evaluate_retinal_pv_implant(**a).to_dict(),
    "bci_check_ecog_surface": lambda a: evaluate_ecog_surface_array(**a).to_dict(),
    "bci_signal_qc_and_manifest": lambda a: {
        "qc": evaluate_signal_qc(
            modality=a.get("modality", "intracortical"),
            total_channels=int(a.get("total_channels", 128)),
            bad_channels=int(a.get("bad_channels", 4)),
        ).to_dict(),
        "manifest": validate_neural_manifest(a.get("format", "NWB"), a.get("manifest", {})),
        "latency": profile_edge_latency(a.get("latency_samples_ms", [11.0, 12.5, 14.0])),
    },
    "bci_audit_split_leakage": lambda a: audit_split_leakage(
        a.get("train_records", []), a.get("test_records", []), mode=a.get("mode", "subject_disjoint")
    ),
    "bci_evaluate_pccp_decoder": lambda a: evaluate_pccp_decoder_update(**a).to_dict(),
    "bci_dhf_and_signed_receipt": _call_dhf_and_receipt,
    "bci_generate_qsub_sap": lambda a: generate_qsub_and_sap(
        device_name=str(a.get("device_name", "NeuroForge Device")),
        modality=str(a.get("modality", "intracortical")),
        device_class=str(a.get("device_class", "Class III")),
        indication=str(a.get("indication", "Severe neurological restoration")),
    ),
    "bci_compute_icc_reliability": lambda a: (
        compute_icc_2_1(a["ratings_matrix"]) if "ratings_matrix" in a else run_modality_benchmark(str(a.get("modality", "td-fnirs")))
    ),
    "bci_record_papercut": lambda a: _MCP_PAPERCUTS.record_papercut(
        startup_slug=str(a.get("startup_slug", "spikelink-os")),
        category=str(a.get("category", "physics_safety")),
        symptom=str(a.get("symptom", "Operational friction captured")),
        rule_predicate=str(a.get("rule_predicate", "")),
        promote=bool(a.get("promote", True)),
    ),
    "bci_simulate_neural_epoch": lambda a: simulate_neural_epoch(
        modality=str(a.get("modality", "intracortical")),
        n_samples=int(a.get("n_samples", 120)),
        inject_artifact=bool(a.get("inject_artifact", False)),
    ),
    "bci_model_unit_economics": lambda a: model_bci_unit_economics(
        modality=str(a.get("modality", "intracortical")),
        annual_fixed_opex_m=float(a.get("annual_fixed_opex_m", 6.0)),
        target_patients_yr3=int(a.get("target_patients_yr3", 500)),
    ),
    "bci_analyze_ip_fto": lambda a: analyze_bci_ip_fto(
        device_name=str(a.get("device_name", "NeuroForge Device")),
        modality=str(a.get("modality", "intracortical")),
        custom_moat=str(a.get("custom_moat", "")),
    ),
    "bci_plan_supply_chain_and_glp": lambda a: plan_bci_supply_chain(
        device_name=str(a.get("device_name", "NeuroForge Device")),
        modality=str(a.get("modality", "intracortical")),
    ),
    "bci_audit_fda_524b_cybersecurity": lambda a: audit_fda_524b_cybersecurity(
        device_name=str(a.get("device_name", "NeuroForge Device")),
        modality=str(a.get("modality", "intracortical")),
        encrypted_telemetry=bool(a.get("encrypted_telemetry", True)),
        hardware_kill_switch=bool(a.get("hardware_kill_switch", True)),
        signed_ota=bool(a.get("signed_ota", True)),
    ),
    "bci_plan_talent_and_org": lambda a: plan_bci_hiring_and_org(
        device_name=str(a.get("device_name", "NeuroForge Device")),
        modality=str(a.get("modality", "intracortical")),
    ),
    "bci_export_hardware_bridge": lambda a: export_hardware_bridge_config(
        device_name=str(a.get("device_name", "NeuroForge Device")),
        slug=str(a.get("slug", "neuroforge-device")),
        modality=str(a.get("modality", "intracortical")),
        physics_params=a.get("physics_params"),
    ),
    "bci_simulate_efs_clinical_trial": lambda a: simulate_efs_clinical_trial(
        device_name=str(a.get("device_name", "NeuroForge Device")),
        modality=str(a.get("modality", "intracortical")),
        n_subjects=int(a.get("n_subjects", 10)),
        months=int(a.get("months", 12)),
        inject_sae_cluster=bool(a.get("inject_sae_cluster", False)),
    ),
    "bci_audit_neurorights_and_ethics": lambda a: audit_neurorights_and_ethics(
        device_name=str(a.get("device_name", "NeuroForge Device")),
        modality=str(a.get("modality", "intracortical")),
        edge_only_raw_neural_data=bool(a.get("edge_only_raw_neural_data", True)),
        cognitive_mute_switch=bool(a.get("cognitive_mute_switch", True)),
        revocable_consent_ledger=bool(a.get("revocable_consent_ledger", True)),
        post_trial_explant_or_support_fund=bool(a.get("post_trial_explant_or_support_fund", True)),
        zero_third_party_data_monetization=bool(a.get("zero_third_party_data_monetization", True)),
    ),
    "bci_recommend_modality_and_vision": lambda a: recommend_bci_modality_and_vision(
        goal_description=str(a.get("goal_description", "Restore speech in ALS")),
        proposed_name=str(a.get("proposed_name", "")),
    ),
    "bci_optimize_hardware_pareto": lambda a: optimize_bci_design_pareto(
        modality=str(a.get("modality", "intracortical")),
        rounds=int(a.get("rounds", 36)),
    ),
    "bci_run_autonomous_venture_pipeline": lambda a: run_autonomous_bci_venture_pipeline(
        goal_description=str(a.get("goal_description", "Restore speech in ALS")),
        proposed_name=str(a.get("proposed_name", "")),
        optimizer_rounds=int(a.get("optimizer_rounds", 32)),
    ),
    "bci_run_federated_nfm_round": lambda a: run_federated_nfm_simulation(
        modality=str(a.get("modality", "intracortical")),
        num_sites=int(a.get("num_sites", 4)),
        rounds=int(a.get("rounds", 8)),
        dp_epsilon=float(a.get("dp_epsilon", 2.0)),
    ),
    "bci_run_adversarial_redteam_gauntlet": lambda _a: run_adversarial_bci_redteam(),
    "bci_compare_global_regulatory_paths": lambda a: compare_global_bci_regulatory_paths(
        modality=str(a.get("modality", "intracortical")),
    ),
    "bci_forecast_nfm_scaling_laws": lambda a: forecast_nfm_scaling_laws(
        modality=str(a.get("modality", "intracortical")),
        available_hours=float(a.get("available_hours", 100.0)),
        gpu_hourly_usd=float(a.get("gpu_hourly_usd", 3.20)),
    ),
    "bci_plan_surgical_trajectory": lambda a: plan_bci_surgical_trajectory(
        modality=str(a.get("modality", "intracortical")),
        target_region=str(a.get("target_region", "M1_HAND_KNOB")),
        vascular_clearance_mm=float(a.get("vascular_clearance_mm", 2.4)),
        entry_angle_deg=float(a.get("entry_angle_deg", 12.0)),
    ),
    "bci_model_venture_fundraising": lambda a: model_bci_venture_fundraising(
        modality=str(a.get("modality", "intracortical")),
    ),
    "bci_simulate_patient_digital_twin": lambda a: simulate_patient_digital_twin(
        modality=str(a.get("modality", "intracortical")),
        days=int(a.get("days", 365)),
        pccp_auto_adapt=bool(a.get("pccp_auto_adapt", True)),
    ),
    "bci_export_fhir_and_ieee_p2731": lambda a: export_fhir_and_ieee_p2731(
        device_name=str(a.get("device_name", "OptiNeuro ICU")),
        modality=str(a.get("modality", "td-fnirs")),
        patient_pseudo_id=str(a.get("patient_pseudo_id", "SUBJ-ANON-001")),
        metric_value=float(a.get("metric_value", 72.4)),
        metric_unit=str(a.get("metric_unit", "% StO2")),
    ),
    "bci_verify_prosthetic_control_loop": lambda a: verify_bci_prosthetic_control_loop(
        modality=str(a.get("modality", "intracortical")),
        decoder_latency_ms=float(a.get("decoder_latency_ms", 15.0)),
        max_velocity_m_s=float(a.get("max_velocity_m_s", 0.22)),
        grip_force_n=float(a.get("grip_force_n", 10.5)),
        inject_confidence_drop=bool(a.get("inject_confidence_drop", False)),
    ),
    "bci_benchmark_vs_2026_leaders": lambda a: benchmark_startup_vs_2026_leaders(
        startup_name=str(a.get("startup_name", "SpikeLink OS")),
        modality=str(a.get("modality", "intracortical")),
    ),
    "bci_verify_closed_loop_neuromod": lambda a: verify_closed_loop_neuromod(
        modality=str(a.get("modality", "tfus")),
        biomarker=str(a.get("biomarker", "subthalamic_beta_burst")),
        refractory_lockout_ms=float(a.get("refractory_lockout_ms", 1000.0)),
        pulse_train_duration_ms=float(a.get("pulse_train_duration_ms", 500.0)),
        triggers_per_hour=float(a.get("triggers_per_hour", 18.0)),
    ),
    "bci_build_payer_evidence_dossier": lambda a: build_payer_evidence_dossier(
        modality=str(a.get("modality", "intracortical")),
        qalys_gained_5yr=float(a.get("qalys_gained_5yr", 1.85)),
        annual_caregiver_or_icu_savings_usd=float(a.get("annual_caregiver_or_icu_savings_usd", 18000.0)),
    ),
    "bci_build_static_showcase_manifest": lambda _a: build_static_showcase_site(),
    "bci_replay_public_dataset_benchmark": lambda a: replay_public_dataset_benchmark(
        dataset_id=str(a.get("dataset_id", "openneuro_ds006545")),
    ),
    "bci_run_hil_bench_verification": lambda a: run_hil_bench_verification(
        modality=str(a.get("modality", "intracortical")),
        channel_count=int(a.get("channel_count", 1024)),
        rs_kohm=float(a.get("rs_kohm", 12.0)),
        rct_kohm=float(a.get("rct_kohm", 420.0)),
        cdl_nf=float(a.get("cdl_nf", 1.2)),
        soak_temp_c=float(a.get("soak_temp_c", 60.0)),
        soak_days=float(a.get("soak_days", 371.0)),
        daily_failure_rate_at_37c=float(a.get("daily_failure_rate_at_37c", 0.00004)),
        helium_leak_rate_atm_cc_s=float(a.get("helium_leak_rate_atm_cc_s", 1.2e-8)),
        mri_field_tesla=float(a.get("mri_field_tesla", 3.0)),
        mri_rf_tip_delta_t_c=float(a.get("mri_rf_tip_delta_t_c", 1.35)),
        mri_force_ratio_fm_fg=float(a.get("mri_force_ratio_fm_fg", 0.18)),
        patient_leakage_current_ua=float(a.get("patient_leakage_current_ua", 4.2)),
    ),
    "bci_verify_cleanroom_dhr_release": lambda a: verify_cleanroom_dhr_release(
        device_name=str(a.get("device_name", "SpikeLink-1024")),
        lot_id=str(a.get("lot_id", "LOT-2026-Q4-001")),
        modality=str(a.get("modality", "intracortical")),
        csf_contacting=a.get("csf_contacting"),
        sterilization_method=str(a.get("sterilization_method", "EO")),
        sal_exponent=int(a.get("sal_exponent", -6)),
        eo_residual_mg_per_device=float(a.get("eo_residual_mg_per_device", 0.85)),
        ech_residual_mg_per_device=float(a.get("ech_residual_mg_per_device", 1.40)),
        endotoxin_eu_per_device=float(a.get("endotoxin_eu_per_device", 0.45)),
        cleanroom_iso_class=int(a.get("cleanroom_iso_class", 5)),
        particles_0_5um_per_m3=int(a.get("particles_0_5um_per_m3", 1280)),
        lot_units_built=int(a.get("lot_units_built", 24)),
        lot_units_passed_qc=int(a.get("lot_units_passed_qc", 22)),
        hil_bench_passed=bool(a.get("hil_bench_passed", True)),
    ),
    "bci_verify_wireless_rf_and_power": lambda a: verify_wireless_rf_and_power(
        modality=str(a.get("modality", "intracortical")),
        rf_band=str(a.get("rf_band", "BLE_2_4GHZ")),
        channel_count=int(a.get("channel_count", 1024)),
        sample_rate_hz=float(a.get("sample_rate_hz", 20000.0)),
        adc_bits=int(a.get("adc_bits", 12)),
        on_chip_compression_ratio=float(a.get("on_chip_compression_ratio", 250.0)),
        tx_power_dbm=float(a.get("tx_power_dbm", 0.0)),
        tissue_depth_cm=float(a.get("tissue_depth_cm", 1.2)),
        air_distance_m=float(a.get("air_distance_m", 0.35)),
        battery_capacity_mah=float(a.get("battery_capacity_mah", 120.0)),
        battery_voltage_v=float(a.get("battery_voltage_v", 3.7)),
        implant_total_power_mw=float(a.get("implant_total_power_mw", 22.0)),
        inductive_charge_power_mw=float(a.get("inductive_charge_power_mw", 180.0)),
        inductive_coil_efficiency_pct=float(a.get("inductive_coil_efficiency_pct", 78.0)),
        head_sar_1g_w_per_kg=float(a.get("head_sar_1g_w_per_kg", 0.42)),
    ),
    "bci_run_postmarket_vigilance": lambda a: run_postmarket_vigilance(
        device_name=str(a.get("device_name", "SpikeLink-1024")),
        modality=str(a.get("modality", "intracortical")),
        active_implanted_patients=int(a.get("active_implanted_patients", 250)),
        mean_followup_years=float(a.get("mean_followup_years", 1.8)),
        minor_impedance_drift_events=int(a.get("minor_impedance_drift_events", 14)),
        serious_injury_or_explant_events=int(a.get("serious_injury_or_explant_events", 0)),
        malfunction_without_injury_events=int(a.get("malfunction_without_injury_events", 1)),
        thermal_or_unsafe_actuation_cluster=int(a.get("thermal_or_unsafe_actuation_cluster", 0)),
    ),
    "bci_design_glp_preclinical_study": lambda a: design_glp_preclinical_study(
        device_name=str(a.get("device_name", "SpikeLink-1024")),
        modality=str(a.get("modality", "intracortical")),
        chronic_duration_days=int(a.get("chronic_duration_days", 180)),
        cohort_n=int(a.get("cohort_n", 12)),
        glp_21_cfr_58_compliant=bool(a.get("glp_21_cfr_58_compliant", True)),
        iacuc_approved=bool(a.get("iacuc_approved", True)),
        gfap_sheath_um=float(a.get("gfap_sheath_um", 52.0)),
        iba1_score_0_to_4=float(a.get("iba1_score_0_to_4", 1.2)),
        neun_preservation_pct=float(a.get("neun_preservation_pct", 88.0)),
        hemorrhage_or_necrosis_events=int(a.get("hemorrhage_or_necrosis_events", 0)),
    ),
    "bci_verify_clinical_site_readiness": lambda a: verify_clinical_site_readiness(
        site_name=str(a.get("site_name", "UCSF Parnassus Neuro-OR")),
        modality=str(a.get("modality", "intracortical")),
        fda_ide_letter_on_file=bool(a.get("fda_ide_letter_on_file", True)),
        irb_approved=bool(a.get("irb_approved", True)),
        ecrf_21_cfr_11_validated=bool(a.get("ecrf_21_cfr_11_validated", True)),
        surgeon_dry_runs_completed=int(a.get("surgeon_dry_runs_completed", 4)),
        dry_run_targeting_rmse_mm=float(a.get("dry_run_targeting_rmse_mm", 0.85)),
        or_emi_noise_floor_uv_rms=float(a.get("or_emi_noise_floor_uv_rms", 2.4)),
        gcp_ich_e6_certified=bool(a.get("gcp_ich_e6_certified", True)),
        dsmb_charter_signed=bool(a.get("dsmb_charter_signed", True)),
    ),
    "bci_compile_edge_nfm_budget": lambda a: compile_edge_nfm_budget(
        nfm_backbone=str(a.get("nfm_backbone", "NDT3")),
        target_silicon=str(a.get("target_silicon", "IMPLANT_22NM_FDSOI")),
        distilled_params_millions=float(a.get("distilled_params_millions", 3.2)),
        quantization=str(a.get("quantization", "INT4")),
        frame_window_ms=float(a.get("frame_window_ms", 20.0)),
        channel_count=int(a.get("channel_count", 1024)),
    ),
    "bci_optimize_studio_portfolio": lambda a: optimize_studio_portfolio(
        fund_size_usd_m=float(a.get("fund_size_usd_m", 100.0)),
        reserve_ratio_pct=float(a.get("reserve_ratio_pct", 35.0)),
        max_single_venture_pct=float(a.get("max_single_venture_pct", 22.0)),
    ),
    "bci_run_master_foundry_audit": lambda a: run_master_foundry_audit(
        goal_description=str(a.get("goal_description", "Restore high-bandwidth speech and cursor control in ALS patients")),
        proposed_name=str(a.get("proposed_name", "VoxForge BCI")),
        optimizer_rounds=int(a.get("optimizer_rounds", 24)),
    ),
    "bci_verify_iec62366_human_factors": lambda a: verify_iec62366_human_factors(
        device_name=str(a.get("device_name", "SpikeLink-1024")),
        modality=str(a.get("modality", "intracortical")),
        home_use_intended=bool(a.get("home_use_intended", True)),
        patients_tested_n=int(a.get("patients_tested_n", 15)),
        caregivers_tested_n=int(a.get("caregivers_tested_n", 15)),
        clinicians_tested_n=int(a.get("clinicians_tested_n", 15)),
        critical_task_success_pct=float(a.get("critical_task_success_pct", 97.5)),
        safety_critical_use_errors=int(a.get("safety_critical_use_errors", 0)),
        emergency_mute_time_s=float(a.get("emergency_mute_time_s", 1.1)),
        charger_misalignment_alarm_verified=bool(a.get("charger_misalignment_alarm_verified", True)),
    ),
    "bci_export_openapi_spec": lambda a: export_openapi_spec(
        server_url=str(a.get("server_url", "http://127.0.0.1:8200")),
    ),
    "bci_verify_implant_materials": lambda a: verify_implant_materials(
        device_name=str(a.get("device_name", "SpikeLink-1024")),
        canister_material=str(a.get("canister_material", "TI_6AL_4V_ELI")),
        substrate_material=str(a.get("substrate_material", "POLYIMIDE")),
        substrate_thickness_um=float(a.get("substrate_thickness_um", 8.0)),
        electrode_coating=str(a.get("electrode_coating", "SIROF")),
        required_charge_density_mc_cm2=float(a.get("required_charge_density_mc_cm2", 0.85)),
        wvtr_g_m2_day=float(a.get("wvtr_g_m2_day", 1.0e-5)),
    ),
    "bci_verify_multimodal_sensor_fusion": lambda a: verify_multimodal_sensor_fusion(
        primary_stream=str(a.get("primary_stream", "ecog")),
        auxiliary_stream=str(a.get("auxiliary_stream", "imu")),
        clock_sync_skew_ms=float(a.get("clock_sync_skew_ms", 0.65)),
        primary_snr_db=float(a.get("primary_snr_db", 14.5)),
        auxiliary_snr_db=float(a.get("auxiliary_snr_db", 11.0)),
        artifact_cancellation_gain_db=float(a.get("artifact_cancellation_gain_db", 4.2)),
        graceful_single_stream_fallback=bool(a.get("graceful_single_stream_fallback", True)),
    ),
    "bci_verify_pediatric_bci_safety": lambda a: verify_pediatric_bci_safety(
        device_name=str(a.get("device_name", "OptiNeuro NICU")),
        modality=str(a.get("modality", "td-fnirs")),
        patient_age_years=float(a.get("patient_age_years", 4.0)),
        skull_thickness_mm=float(a.get("skull_thickness_mm", 3.2)),
        free_field_pnp_mpa=float(a.get("free_field_pnp_mpa", 0.45)),
        frequency_mhz=float(a.get("frequency_mhz", 0.5)),
        cortical_delta_t_c=float(a.get("cortical_delta_t_c", 0.85)),
        lead_growth_slack_mm=float(a.get("lead_growth_slack_mm", 20.0)),
        parental_permission_and_assent=bool(a.get("parental_permission_and_assent", True)),
    ),
    "bci_verify_sleep_phase_lock": lambda a: verify_sleep_phase_lock(
        device_name=str(a.get("device_name", "SonoSleep Closed-Loop")),
        stimulation_modality=str(a.get("stimulation_modality", "acoustic_or_tfus")),
        phase_locking_value_plv=float(a.get("phase_locking_value_plv", 0.78)),
        phase_detection_latency_ms=float(a.get("phase_detection_latency_ms", 24.0)),
        micro_arousals_per_hour=float(a.get("micro_arousals_per_hour", 2.1)),
        rem_retention_pct=float(a.get("rem_retention_pct", 96.5)),
        overnight_8hr_delta_t_c=float(a.get("overnight_8hr_delta_t_c", 0.65)),
    ),
    "bci_verify_endovascular_bci": lambda a: verify_endovascular_bci(
        device_name=str(a.get("device_name", "VenoLink Stent-16")),
        target_vessel=str(a.get("target_vessel", "superior_sagittal_sinus")),
        vessel_diameter_mm=float(a.get("vessel_diameter_mm", 4.2)),
        stent_strut_obstruction_pct=float(a.get("stent_strut_obstruction_pct", 11.5)),
        dapt_protocol_days=int(a.get("dapt_protocol_days", 180)),
        radial_force_safety_factor=float(a.get("radial_force_safety_factor", 2.8)),
        fluoroscopy_skin_dose_gy=float(a.get("fluoroscopy_skin_dose_gy", 0.85)),
    ),
    "bci_verify_speech_bci_pipeline": lambda a: verify_speech_bci_pipeline(
        device_name=str(a.get("device_name", "VoxForge Speech BCI")),
        neural_to_audio_latency_ms=float(a.get("neural_to_audio_latency_ms", 52.0)),
        vocabulary_size=int(a.get("vocabulary_size", 125000)),
        word_error_rate_pct=float(a.get("word_error_rate_pct", 8.4)),
        decoding_rate_wpm=float(a.get("decoding_rate_wpm", 78.0)),
        articulatory_intent_gate_enabled=bool(a.get("articulatory_intent_gate_enabled", True)),
        inner_speech_false_triggers_per_hr=float(a.get("inner_speech_false_triggers_per_hr", 0.15)),
    ),
    "bci_verify_fda_depict_diversity": lambda a: verify_fda_depict_diversity(
        device_name=str(a.get("device_name", "OptiNeuro ICU")),
        modality=str(a.get("modality", "td-fnirs")),
        dap_filed_with_fda=bool(a.get("dap_filed_with_fda", True)),
        fitzpatrick_i_vi_snr_gap_db=float(a.get("fitzpatrick_i_vi_snr_gap_db", 1.8)),
        female_enrollment_target_pct=float(a.get("female_enrollment_target_pct", 48.0)),
        underrepresented_enrollment_target_pct=float(a.get("underrepresented_enrollment_target_pct", 32.0)),
        decentralized_home_visit_support=bool(a.get("decentralized_home_visit_support", True)),
    ),
    "bci_generate_factory_scorecard": lambda _a: generate_factory_scorecard(),
    "bci_stream_closed_loop_telemetry": lambda a: stream_closed_loop_telemetry(
        modality=str(a.get("modality", "intracortical")),
        frames=int(a.get("frames", 20)),
        inject_fault=str(a.get("inject_fault", "none")),
    ),
    "bci_generate_informed_consent_pack": lambda a: generate_informed_consent_pack(
        device_name=str(a.get("device_name", "SpikeLink-1024")),
        modality=str(a.get("modality", "intracortical")),
        include_explant_escrow=bool(a.get("include_explant_escrow", True)),
        include_cognitive_mute_right=bool(a.get("include_cognitive_mute_right", True)),
        custom_consent_text=str(a.get("custom_consent_text", "")),
    ),
    "bci_run_cross_modality_stress_test": lambda _a: run_cross_modality_stress_test(),
    "bci_model_strategic_exit_fit": lambda a: model_strategic_exit_fit(
        startup_name=str(a.get("startup_name", "SpikeLink OS")),
        modality=str(a.get("modality", "intracortical")),
        current_stage=str(a.get("current_stage", "efs_complete")),
        signed_dataroom_complete=bool(a.get("signed_dataroom_complete", True)),
        fda_524b_and_dhr_verified=bool(a.get("fda_524b_and_dhr_verified", True)),
    ),
    "bci_audit_supply_chain_resilience": lambda a: audit_supply_chain_resilience(
        device_name=str(a.get("device_name", "SpikeLink-1024")),
        modality=str(a.get("modality", "intracortical")),
        asic_foundry_dual_sourced=bool(a.get("asic_foundry_dual_sourced", True)),
        feedthrough_dual_sourced=bool(a.get("feedthrough_dual_sourced", True)),
        implant_battery_buffer_months=float(a.get("implant_battery_buffer_months", 9.0)),
        iso_13485_suppliers_pct=float(a.get("iso_13485_suppliers_pct", 100.0)),
        max_single_region_concentration_pct=float(a.get("max_single_region_concentration_pct", 55.0)),
    ),
    "bci_generate_investor_pitch_room": lambda a: generate_investor_pitch_room(
        goal_description=str(a.get("goal_description", "Restore high-bandwidth speech and cursor control in ALS patients")),
        proposed_name=str(a.get("proposed_name", "VoxForge BCI")),
        optimizer_rounds=int(a.get("optimizer_rounds", 20)),
    ),
    "bci_verify_opm_meg_wearable": lambda a: verify_opm_meg_wearable(
        device_name=str(a.get("device_name", "QuantumHalo OPM-64")),
        channel_count=int(a.get("channel_count", 64)),
        residual_magnetic_field_nt=float(a.get("residual_magnetic_field_nt", 1.8)),
        scalp_surface_temp_c=float(a.get("scalp_surface_temp_c", 38.2)),
        noise_floor_ft_rt_hz=float(a.get("noise_floor_ft_rt_hz", 9.5)),
        crosstalk_pct=float(a.get("crosstalk_pct", 1.4)),
    ),
    "bci_verify_brain_spine_bridge": lambda a: verify_brain_spine_bridge(
        device_name=str(a.get("device_name", "SpineBridge BSI")),
        cortical_to_epidural_latency_ms=float(a.get("cortical_to_epidural_latency_ms", 64.0)),
        spinal_charge_density_uc_cm2=float(a.get("spinal_charge_density_uc_cm2", 14.5)),
        baseline_systolic_bp_mmhg=float(a.get("baseline_systolic_bp_mmhg", 112.0)),
        current_systolic_bp_mmhg=float(a.get("current_systolic_bp_mmhg", 118.0)),
        ad_watchdog_enabled=bool(a.get("ad_watchdog_enabled", True)),
    ),
    "bci_model_clinical_trial_insurance": lambda a: model_clinical_trial_insurance(
        device_name=str(a.get("device_name", "SpikeLink-1024")),
        modality=str(a.get("modality", "intracortical")),
        enrolled_patients_n=int(a.get("enrolled_patients_n", 12)),
        trial_years=float(a.get("trial_years", 2.0)),
        explant_escrow_funded=bool(a.get("explant_escrow_funded", True)),
    ),
    "bci_certify_foundry_release": lambda _a: certify_foundry_release(),
    "bci_audit_portal_and_routes": lambda _a: audit_portal_and_routes(),
    "bci_model_hospital_vac_roi": lambda a: model_hospital_vac_roi(
        device_name=str(a.get("device_name", "SpikeLink-1024")),
        modality=str(a.get("modality", "intracortical")),
        device_asp_usd=float(a.get("device_asp_usd", 42000.0)),
        ms_drg_reimbursement_usd=float(a.get("ms_drg_reimbursement_usd", 34000.0)),
        cms_ntap_addon_usd=float(a.get("cms_ntap_addon_usd", 27300.0)),
        or_hours=float(a.get("or_hours", 2.2)),
        or_cost_per_hour_usd=float(a.get("or_cost_per_hour_usd", 3800.0)),
        icu_and_readmission_savings_usd=float(a.get("icu_and_readmission_savings_usd", 6500.0)),
        annual_hospital_cases=int(a.get("annual_hospital_cases", 24)),
    ),
    "bci_design_neurorehab_protocol": lambda a: design_neurorehab_protocol(
        device_name=str(a.get("device_name", "CortexFilm Rehab")),
        indication=str(a.get("indication", "chronic_stroke_upper_extremity")),
        contingent_feedback_latency_ms=float(a.get("contingent_feedback_latency_ms", 140.0)),
        sessions_per_week=int(a.get("sessions_per_week", 4)),
        minutes_per_session=int(a.get("minutes_per_session", 40)),
        protocol_weeks=int(a.get("protocol_weeks", 8)),
        decoder_accuracy_pct=float(a.get("decoder_accuracy_pct", 82.0)),
    ),
    "bci_generate_provisional_patent_outline": lambda a: generate_provisional_patent_outline(
        startup_name=str(a.get("startup_name", "SpikeLink OS")),
        modality=str(a.get("modality", "intracortical")),
        core_innovation=str(a.get("core_innovation", "Fail-closed hardware thermal/Shannon interlock coupled to adaptive PCCP neural decoding")),
        public_disclosure_days_ago=int(a.get("public_disclosure_days_ago", 0)),
    ),
    "bci_generate_founder_onboarding_plan": lambda a: generate_founder_onboarding_plan(
        goal_description=str(a.get("goal_description", "Restore high-bandwidth speech and cursor control in ALS patients")),
        proposed_name=str(a.get("proposed_name", "VoxForge BCI")),
    ),
    "bci_run_startup_arena_leaderboard": lambda a: run_startup_arena_leaderboard(
        focus_weight=str(a.get("focus_weight", "balanced")),
    ),
    "bci_verify_iec62304_firmware": lambda a: verify_iec62304_firmware(
        firmware_version=str(a.get("firmware_version", "v1.4.2-classC")),
        mcdc_coverage_pct=float(a.get("mcdc_coverage_pct", 97.4)),
        isr_wcet_us=float(a.get("isr_wcet_us", 210.0)),
        dynamic_heap_in_isr=bool(a.get("dynamic_heap_in_isr", False)),
        watchdog_timeout_ms=float(a.get("watchdog_timeout_ms", 25.0)),
        soup_critical_high_cves=int(a.get("soup_critical_high_cves", 0)),
        signed_ab_rollback_bootloader=bool(a.get("signed_ab_rollback_bootloader", True)),
    ),
    "bci_run_empirical_open_dataset_bench": lambda _a: run_empirical_open_dataset_bench(),
    "bci_simulate_cohort_digital_twin": lambda a: simulate_cohort_digital_twin(
        modality=str(a.get("modality", "endovascular")),
        cohort_size=int(a.get("cohort_size", 30)),
        follow_up_months=int(a.get("follow_up_months", 24)),
        glial_rate_multiplier=float(a.get("glial_rate_multiplier", 1.0)),
        pccp_auto_recalibration=bool(a.get("pccp_auto_recalibration", True)),
        inject_sae_burst=bool(a.get("inject_sae_burst", False)),
        seed=int(a.get("seed", 2026)),
    ),
    "bci_run_ide_clinical_trial": lambda a: run_ide_clinical_trial_sim(
        startup_name=str(a.get("startup_name", "VenoLink Stent-16")),
        modality=str(a.get("modality", "endovascular")),
        cohort_size=int(a.get("cohort_size", 36)),
        follow_up_months=int(a.get("follow_up_months", 24)),
        fda_safety_pg_pct=float(a.get("fda_safety_performance_goal_pct", 85.0)),
        glial_rate_multiplier=float(a.get("glial_rate_multiplier", 1.0)),
        pccp_auto_recalibration=bool(a.get("pccp_auto_recalibration", True)),
        inject_sae_burst=bool(a.get("inject_sae_burst", False)),
    ),
    "bci_audit_production_readiness": lambda _a: audit_production_readiness(),
    "bci_submit_compute_job": lambda a: run_sync_compute_job_mcp(
        csv_text=str(a.get("csv_text", "")),
        source_name=str(a.get("source_name", "physionet_sample.csv")),
        fs_hz=float(a.get("fs_hz", 160.0)),
    ),
    "bci_verify_mems_foundry_yield": lambda a: verify_mems_foundry_yield(
        device_name=str(a.get("device_name", "Layer7-1024 Thin-Film")),
        substrate=str(a.get("substrate", "polyimide")),
        wafer_diameter_mm=int(a.get("wafer_diameter_mm", 200)),
        die_area_mm2=float(a.get("die_area_mm2", 48.0)),
        defect_density_per_cm2=float(a.get("defect_density_per_cm2", 0.35)),
        trace_pitch_um=float(a.get("trace_pitch_um", 6.0)),
        helium_leak_rate_atm_cc_s=float(a.get("helium_leak_rate_atm_cc_s", 2.0e-10)),
        ros_soak_temp_c=float(a.get("ros_soak_temp_c", 77.0)),
        ros_soak_days=float(a.get("ros_soak_days", 120.0)),
    ),
    "bci_verify_surgical_robot_dynamics": lambda a: verify_surgical_robot_dynamics(
        robot_name=str(a.get("robot_name", "NeuroSew-R2")),
        shuttle_diameter_um=float(a.get("shuttle_diameter_um", 28.0)),
        shuttle_length_mm=float(a.get("shuttle_length_mm", 4.0)),
        shuttle_modulus_gpa=float(a.get("shuttle_modulus_gpa", 400.0)),
        pial_penetration_force_mn=float(a.get("pial_penetration_force_mn", 1.8)),
        vision_loop_latency_ms=float(a.get("vision_loop_latency_ms", 8.5)),
        brain_pulsation_mm=float(a.get("brain_pulsation_mm", 1.2)),
        pulsation_freq_hz=float(a.get("pulsation_freq_hz", 1.2)),
        insertion_speed_mm_s=float(a.get("insertion_speed_mm_s", 12.0)),
        vessel_clearance_um=float(a.get("vessel_clearance_um", 180.0)),
    ),
    "bci_verify_battery_free_wireless_power": lambda a: verify_battery_free_wireless_power(
        device_name=str(a.get("device_name", "PulseDot-ME1")),
        link_modality=str(a.get("link_modality", "magnetoelectric")),
        tx_power_mw=float(a.get("tx_power_mw", 120.0)),
        implant_depth_mm=float(a.get("implant_depth_mm", 12.0)),
        lateral_misalignment_mm=float(a.get("lateral_misalignment_mm", 3.0)),
        implant_load_mw=float(a.get("implant_load_mw", 4.5)),
        distributed_nodes=int(a.get("distributed_nodes", 4)),
        tdma_sync_jitter_us=float(a.get("tdma_sync_jitter_us", 45.0)),
    ),
    "bci_model_pharma_biomarker_program": lambda a: model_pharma_biomarker_program(
        platform_name=str(a.get("platform_name", "OptiNeuro BioFlow")),
        cns_indication=str(a.get("cns_indication", "major_depressive_disorder")),
        trial_sites=int(a.get("trial_sites", 12)),
        subjects_enrolled=int(a.get("subjects_enrolled", 180)),
        visits_per_subject=int(a.get("visits_per_subject", 6)),
        fee_per_subject_visit_usd=float(a.get("fee_per_subject_visit_usd", 1450.0)),
        operator_setup_minutes=float(a.get("operator_setup_minutes", 11.0)),
        inter_site_harmonization_icc=float(a.get("inter_site_harmonization_icc", 0.86)),
        usable_recording_rate_pct=float(a.get("usable_recording_rate_pct", 93.5)),
    ),
    "bci_verify_os_accessibility_and_home_ops": lambda a: verify_os_accessibility_and_home_ops(
        device_name=str(a.get("device_name", "VenoLink Home HID")),
        target_os=str(a.get("target_os", "iOS_macOS_SwitchControl")),
        hid_bridge_latency_ms=float(a.get("hid_bridge_latency_ms", 28.0)),
        caregiver_donning_minutes=float(a.get("caregiver_donning_minutes", 2.2)),
        daily_recal_minutes=float(a.get("daily_recal_minutes", 1.8)),
        offline_local_fallback=bool(a.get("offline_local_fallback", True)),
        home_uptime_sla_pct=float(a.get("home_uptime_sla_pct", 99.4)),
        false_click_rate_per_hour=float(a.get("false_click_rate_per_hour", 0.6)),
    ),
    "bci_analyze_frontier_bci_landscape": lambda a: analyze_frontier_bci_landscape(
        target_modality=str(a.get("target_modality", "all")),
    ),
    "bci_verify_mri_conditional_safety": lambda a: verify_mri_conditional_safety(
        device_name=str(a.get("device_name", "NeuroShield-Graphene-16")),
        electrode_material=str(a.get("electrode_material", "nanoporous_graphene")),
        field_strength_tesla=float(a.get("field_strength_tesla", 3.0)),
        b1_rms_ut=float(a.get("b1_rms_ut", 2.0)),
        lead_length_cm=float(a.get("lead_length_cm", 18.0)),
        magnetic_deflection_angle_deg=float(a.get("magnetic_deflection_angle_deg", 2.5)),
        imri_targeting_error_mm=float(a.get("imri_targeting_error_mm", 0.65)),
    ),
    "bci_verify_closed_loop_seizure_rns": lambda a: verify_closed_loop_seizure_rns(
        device_name=str(a.get("device_name", "NeuroShield RNS-4")),
        detection_latency_ms=float(a.get("detection_latency_ms", 62.0)),
        seizure_sensitivity_pct=float(a.get("seizure_sensitivity_pct", 95.4)),
        false_stim_per_day=float(a.get("false_stim_per_day", 0.8)),
        battery_capacity_mah=float(a.get("battery_capacity_mah", 1200.0)),
        quiescent_current_ua=float(a.get("quiescent_current_ua", 9.5)),
        stim_avg_current_ua=float(a.get("stim_avg_current_ua", 4.2)),
    ),
    "bci_verify_consumer_neuromotor_scale": lambda a: verify_consumer_neuromotor_scale(
        product_name=str(a.get("product_name", "PulseBand sEMG-16")),
        dry_electrode_impedance_kohm=float(a.get("dry_electrode_impedance_kohm", 180.0)),
        ble_gesture_latency_ms=float(a.get("ble_gesture_latency_ms", 11.5)),
        bom_cogs_100k_usd=float(a.get("bom_cogs_100k_usd", 82.0)),
        retail_price_usd=float(a.get("retail_price_usd", 299.0)),
        monthly_sub_usd=float(a.get("monthly_sub_usd", 14.99)),
        avg_retention_months=float(a.get("avg_retention_months", 22.0)),
        cac_usd=float(a.get("cac_usd", 95.0)),
    ),
    "bci_evaluate_rwe_label_expansion": lambda a: evaluate_rwe_label_expansion(
        registry_name=str(a.get("registry_name", "NeuroSense PD-RWE")),
        enrolled_patients=int(a.get("enrolled_patients", 420)),
        median_followup_months=float(a.get("median_followup_months", 18.0)),
        lfp_wearable_sync_completeness_pct=float(a.get("lfp_wearable_sync_completeness_pct", 89.5)),
        epro_adherence_pct=float(a.get("epro_adherence_pct", 84.0)),
        part11_audit_trail_verified=bool(a.get("part11_audit_trail_verified", True)),
        missing_data_bias_pct=float(a.get("missing_data_bias_pct", 3.2)),
    ),
    "bci_verify_wetware_mea_life_support": lambda a: verify_wetware_mea_life_support(
        system_name=str(a.get("system_name", "CorticalChip-MEA64")),
        incubator_temp_c=float(a.get("incubator_temp_c", 37.0)),
        co2_pct=float(a.get("co2_pct", 5.0)),
        media_ph=float(a.get("media_ph", 7.36)),
        osmolarity_mosm_kg=float(a.get("osmolarity_mosm_kg", 302.0)),
        mycoplasma_negative=bool(a.get("mycoplasma_negative", True)),
        spontaneous_firing_hz=float(a.get("spontaneous_firing_hz", 4.2)),
        isscr_oversight_approved=bool(a.get("isscr_oversight_approved", True)),
    ),
    "bci_verify_xr_aac_bci_system": lambda a: verify_xr_aac_bci_system(
        device_name=str(a.get("device_name", "SpatialVox AR-BCI")),
        ssvep_flicker_hz=float(a.get("ssvep_flicker_hz", 34.0)),
        flicker_modulation_pct=float(a.get("flicker_modulation_pct", 22.0)),
        gaze_eeg_fusion_latency_ms=float(a.get("gaze_eeg_fusion_latency_ms", 85.0)),
        typing_speed_wpm=float(a.get("typing_speed_wpm", 24.0)),
        medicare_e2510_reimbursement_usd=float(a.get("medicare_e2510_reimbursement_usd", 8400.0)),
        unit_cogs_usd=float(a.get("unit_cogs_usd", 1950.0)),
    ),
    "bci_verify_vagus_bioelectronic_therapy": lambda a: verify_vagus_bioelectronic_therapy(
        device_name=str(a.get("device_name", "VagusPulse-Cuff-4")),
        nerve_diameter_mm=float(a.get("nerve_diameter_mm", 2.4)),
        cuff_inner_diameter_mm=float(a.get("cuff_inner_diameter_mm", 3.1)),
        stim_current_ma=float(a.get("stim_current_ma", 1.25)),
        pulse_width_us=float(a.get("pulse_width_us", 250.0)),
        min_heart_rate_bpm=float(a.get("min_heart_rate_bpm", 56.0)),
        off_target_c_fiber_pct=float(a.get("off_target_c_fiber_pct", 6.5)),
        duty_cycle_pct=float(a.get("duty_cycle_pct", 10.0)),
    ),
    "bci_verify_cochlear_neuroprosthetic": lambda a: verify_cochlear_neuroprosthetic(
        device_name=str(a.get("device_name", "AuriLink-CI24")),
        electrode_contacts=int(a.get("electrode_contacts", 22)),
        insertion_peak_force_mn=float(a.get("insertion_peak_force_mn", 18.5)),
        cis_processing_latency_ms=float(a.get("cis_processing_latency_ms", 6.2)),
        channel_crosstalk_pct=float(a.get("channel_crosstalk_pct", 14.0)),
        subcutaneous_mic_snr_db=float(a.get("subcutaneous_mic_snr_db", 22.0)),
    ),
    "bci_verify_ecap_closed_loop_scs": lambda a: verify_ecap_closed_loop_scs(
        device_name=str(a.get("device_name", "EvokeShield-ECAP16")),
        blanking_recovery_us=float(a.get("blanking_recovery_us", 110.0)),
        time_in_ecap_window_pct=float(a.get("time_in_ecap_window_pct", 94.2)),
        postural_overshoot_pct=float(a.get("postural_overshoot_pct", 4.5)),
        charge_balance_error_pct=float(a.get("charge_balance_error_pct", 0.4)),
        closed_loop_update_hz=float(a.get("closed_loop_update_hz", 50.0)),
    ),
    "bci_verify_saint_tms_protocol": lambda a: verify_saint_tms_protocol(
        system_name=str(a.get("system_name", "RapidNav-iTBS")),
        intensity_pct_rmt=float(a.get("intensity_pct_rmt", 90.0)),
        pulses_per_session=int(a.get("pulses_per_session", 1800)),
        sessions_per_day=int(a.get("sessions_per_day", 10)),
        inter_session_minutes=float(a.get("inter_session_minutes", 50.0)),
        fmri_nav_error_mm=float(a.get("fmri_nav_error_mm", 1.2)),
        coil_surface_temp_c=float(a.get("coil_surface_temp_c", 38.5)),
    ),
    "bci_verify_home_tdcs_and_acoustic": lambda a: verify_home_tdcs_and_acoustic(
        device_name=str(a.get("device_name", "HomeCalm-tDCS2")),
        current_ma=float(a.get("current_ma", 2.0)),
        sponge_area_cm2=float(a.get("sponge_area_cm2", 35.0)),
        contact_impedance_kohm=float(a.get("contact_impedance_kohm", 8.5)),
        auto_ramp_down_enabled=bool(a.get("auto_ramp_down_enabled", True)),
        acoustic_spl_dba=float(a.get("acoustic_spl_dba", 52.0)),
        session_minutes=float(a.get("session_minutes", 30.0)),
    ),
    "bci_certify_century_ecosystem": lambda _a: certify_century_ecosystem(),
    "bci_verify_bbb_fus_delivery": lambda a: verify_bbb_fus_delivery(
        device_name=str(a.get("device_name", "BarrierSonix-9")),
        mechanical_index_mi=float(a.get("mechanical_index_mi", 0.55)),
        microbubble_dose_ul_kg=float(a.get("microbubble_dose_ul_kg", 10.0)),
        pcd_broadband_emission_db=float(a.get("pcd_broadband_emission_db", 1.8)),
        sonication_duration_s=float(a.get("sonication_duration_s", 120.0)),
        expected_reclosure_hours=float(a.get("expected_reclosure_hours", 12.0)),
    ),
    "bci_verify_cortical_v1_vision": lambda a: verify_cortical_v1_vision(
        device_name=str(a.get("device_name", "PhospheneV1-256")),
        active_phosphene_channels=int(a.get("active_phosphene_channels", 128)),
        per_channel_current_ua=float(a.get("per_channel_current_ua", 28.0)),
        simultaneous_group_size=int(a.get("simultaneous_group_size", 8)),
        refresh_rate_hz=float(a.get("refresh_rate_hz", 30.0)),
        projected_logmar_acuity=float(a.get("projected_logmar_acuity", 1.15)),
    ),
    "bci_verify_sacral_autonomic_bci": lambda a: verify_sacral_autonomic_bci(
        device_name=str(a.get("device_name", "ContinenceLink-S3")),
        detrusor_inhibition_latency_ms=float(a.get("detrusor_inhibition_latency_ms", 180.0)),
        lead_impedance_ohm=float(a.get("lead_impedance_ohm", 950.0)),
        rechargeable_ipg_years=float(a.get("rechargeable_ipg_years", 15.0)),
        weekly_recharge_minutes=float(a.get("weekly_recharge_minutes", 35.0)),
        urinary_episode_reduction_pct=float(a.get("urinary_episode_reduction_pct", 78.0)),
    ),
    "bci_verify_baroreflex_cardiac_pacing": lambda a: verify_baroreflex_cardiac_pacing(
        device_name=str(a.get("device_name", "BaroSync-CPG")),
        systolic_bp_drop_mmhg=float(a.get("systolic_bp_drop_mmhg", 18.0)),
        min_systolic_bp_mmhg=float(a.get("min_systolic_bp_mmhg", 104.0)),
        rsa_breath_phase_error_ms=float(a.get("rsa_breath_phase_error_ms", 28.0)),
        arrhythmia_blanking_active=bool(a.get("arrhythmia_blanking_active", True)),
        hf_nyha_class_improvement=float(a.get("hf_nyha_class_improvement", 1.0)),
    ),
    "bci_verify_rem_sleep_bci_protocol": lambda a: verify_rem_sleep_bci_protocol(
        device_name=str(a.get("device_name", "LucidHalo-REM")),
        rem_classifier_f1=float(a.get("rem_classifier_f1", 0.88)),
        rem_architecture_preserved_pct=float(a.get("rem_architecture_preserved_pct", 92.0)),
        micro_arousals_per_hour=float(a.get("micro_arousals_per_hour", 3.2)),
        tachycardia_abort_bpm=float(a.get("tachycardia_abort_bpm", 110.0)),
        acoustic_or_tfus_mi=float(a.get("acoustic_or_tfus_mi", 0.35)),
    ),
    "bci_get_40_company_neurotech_matrix": lambda _a: get_40_company_neurotech_matrix(),
    "bci_verify_hypoglossal_apnea_stim": lambda a: verify_hypoglossal_apnea_stim(
        device_name=str(a.get("device_name", "BreatheSync-XII")),
        baseline_ahi=float(a.get("baseline_ahi", 34.0)),
        treated_ahi=float(a.get("treated_ahi", 9.5)),
        inspiratory_trigger_latency_ms=float(a.get("inspiratory_trigger_latency_ms", 75.0)),
        tongue_duty_cycle_pct=float(a.get("tongue_duty_cycle_pct", 38.0)),
        submental_delta_t_c=float(a.get("submental_delta_t_c", 0.9)),
    ),
    "bci_verify_paired_stroke_plasticity": lambda a: verify_paired_stroke_plasticity(
        system_name=str(a.get("system_name", "PlasticityLink-Stroke")),
        vns_movement_pairing_ms=float(a.get("vns_movement_pairing_ms", 240.0)),
        exoskeleton_max_force_n=float(a.get("exoskeleton_max_force_n", 16.0)),
        rehab_repetitions_per_session=int(a.get("rehab_repetitions_per_session", 320)),
        projected_fma_ue_gain_pts=float(a.get("projected_fma_ue_gain_pts", 6.4)),
        emergency_release_ms=float(a.get("emergency_release_ms", 150.0)),
    ),
    "bci_verify_directional_dbs_steering": lambda a: verify_directional_dbs_steering(
        device_name=str(a.get("device_name", "SteerDBS-8Seg")),
        segmented_contacts=int(a.get("segmented_contacts", 8)),
        target_vta_overlap_pct=float(a.get("target_vta_overlap_pct", 82.0)),
        internal_capsule_spillover_pct=float(a.get("internal_capsule_spillover_pct", 4.5)),
        therapeutic_window_ma=float(a.get("therapeutic_window_ma", 2.4)),
        micc_imbalance_pct=float(a.get("micc_imbalance_pct", 0.3)),
    ),
    "bci_verify_cranial_etns_and_ren": lambda a: verify_cranial_etns_and_ren(
        device_name=str(a.get("device_name", "TrigemCalm-eTNS")),
        indication=str(a.get("indication", "pediatric_adhd_or_migraine")),
        peak_current_ma=float(a.get("peak_current_ma", 4.2)),
        pad_area_cm2=float(a.get("pad_area_cm2", 16.0)),
        nocturnal_adherence_pct=float(a.get("nocturnal_adherence_pct", 86.0)),
        pain_or_symptom_responder_pct=float(a.get("pain_or_symptom_responder_pct", 64.0)),
    ),
    "bci_verify_vr_fes_clinic_fleet": lambda a: verify_vr_fes_clinic_fleet(
        system_name=str(a.get("system_name", "RecoverXR-Fleet")),
        vr_motion_to_photon_ms=float(a.get("vr_motion_to_photon_ms", 14.5)),
        fes_artifact_rejection_db=float(a.get("fes_artifact_rejection_db", 26.0)),
        patients_per_therapist=int(a.get("patients_per_therapist", 4)),
        session_reimbursement_usd=float(a.get("session_reimbursement_usd", 185.0)),
        clinic_cost_per_session_usd=float(a.get("clinic_cost_per_session_usd", 72.0)),
    ),
    "bci_certify_50_company_universe": lambda _a: certify_50_company_universe(),
    "bci_verify_rapid_icu_eeg_triage": lambda a: verify_rapid_icu_eeg_triage(
        device_name=str(a.get("device_name", "RapidEEG-ICU10")),
        setup_to_signal_minutes=float(a.get("setup_to_signal_minutes", 4.2)),
        ncse_sensitivity_pct=float(a.get("ncse_sensitivity_pct", 94.0)),
        false_alarms_per_hour=float(a.get("false_alarms_per_hour", 0.25)),
        nurse_usability_pass_pct=float(a.get("nurse_usability_pass_pct", 96.0)),
        avoided_icu_transfers_per_yr=int(a.get("avoided_icu_transfers_per_yr", 42)),
    ),
    "bci_verify_hd_probe_spike_sorting": lambda a: verify_hd_probe_spike_sorting(
        probe_name=str(a.get("probe_name", "NeuroPixel-384x4")),
        channel_count=int(a.get("channel_count", 1536)),
        sample_rate_hz=int(a.get("sample_rate_hz", 30000)),
        isi_violation_pct=float(a.get("isi_violation_pct", 0.85)),
        unit_presence_ratio=float(a.get("unit_presence_ratio", 0.94)),
        residual_drift_um=float(a.get("residual_drift_um", 6.5)),
        dma_packet_drop_pct=float(a.get("dma_packet_drop_pct", 0.0)),
    ),
    "bci_verify_hdtcs_efield_montage": lambda a: verify_hdtcs_efield_montage(
        system_name=str(a.get("system_name", "StarMontage-HD32")),
        active_channels=int(a.get("active_channels", 8)),
        target_efield_v_m=float(a.get("target_efield_v_m", 0.48)),
        off_target_efield_v_m=float(a.get("off_target_efield_v_m", 0.14)),
        max_single_electrode_ma=float(a.get("max_single_electrode_ma", 1.6)),
        total_injected_current_ma=float(a.get("total_injected_current_ma", 3.4)),
    ),
    "bci_audit_wellness_vs_device_claims": lambda a: audit_wellness_vs_device_claims(
        product_name=str(a.get("product_name", "FocusHalo Consumer EEG")),
        intended_tier=str(a.get("intended_tier", "general_wellness")),
        marketing_copy=str(a.get("marketing_copy", "Supports calm focus, mindfulness practice, and everyday relaxation habits.")),
    ),
    "bci_verify_cns_microrobot_delivery": lambda a: verify_cns_microrobot_delivery(
        robot_name=str(a.get("robot_name", "Bionaut-M1")),
        propulsion_speed_mm_s=float(a.get("propulsion_speed_mm_s", 1.2)),
        tracking_error_mm=float(a.get("tracking_error_mm", 0.32)),
        tissue_shear_stress_pa=float(a.get("tissue_shear_stress_pa", 180.0)),
        magnetic_field_mt=float(a.get("magnetic_field_mt", 85.0)),
        retrieval_confirmed=bool(a.get("retrieval_confirmed", True)),
    ),
    "bci_certify_60_company_galaxy": lambda _a: certify_60_company_galaxy(),
    "bci_match_startup_to_60_leaders": lambda a: match_startup_to_60_leaders(
        goal_description=str(a.get("goal_description", "Restore high-bandwidth speech and cursor control without open brain surgery")),
        proposed_name=str(a.get("proposed_name", "NeuroNova BCI")),
    ),
    "bci_compute_full_fleet_leaderboard": lambda _a: compute_full_fleet_leaderboard(),
    "bci_parse_edf_and_bids_header": lambda a: parse_edf_and_bids_header(
        edf_header_b64=str(a.get("edf_header_b64", "")),
        bids_sidecar=a.get("bids_sidecar"),
    ),
    "bci_generate_fda_estar_manifest": lambda a: generate_fda_estar_manifest(
        startup_slug=str(a.get("startup_slug", "venolink-stent")),
        submission_type=str(a.get("submission_type", "Q-Sub / IDE Pre-Submission")),
    ),
    "bci_run_15_startup_live_bench": lambda _a: run_15_startup_live_bench(),
    "bci_audit_eu_mdr_gspr_and_hipaa": lambda a: audit_eu_mdr_gspr_and_hipaa(
        device_name=str(a.get("device_name", "VenoLink Stent-16")),
        eu_mdr_class=str(a.get("eu_mdr_class", "Class III")),
        eudamed_udi_di_assigned=bool(a.get("eudamed_udi_di_assigned", True)),
        cer_clinical_evaluation_ready=bool(a.get("cer_clinical_evaluation_ready", True)),
        iso_13485_qms_active=bool(a.get("iso_13485_qms_active", True)),
        hipaa_encryption_at_rest_transit=bool(a.get("hipaa_encryption_at_rest_transit", True)),
        hipaa_unique_user_id_and_audit=bool(a.get("hipaa_unique_user_id_and_audit", True)),
        hipaa_auto_logoff_minutes=int(a.get("hipaa_auto_logoff_minutes", 15)),
    ),
    "bci_run_coupled_physics_to_pnl": lambda a: run_coupled_physics_to_pnl(
        modality=str(a.get("modality", "intracortical")),
        channel_count=int(a.get("channel_count", 1024)),
        asic_power_mw=float(a.get("asic_power_mw", 16.0)),
        die_area_mm2=float(a.get("die_area_mm2", 48.0)),
        compression_ratio=float(a.get("compression_ratio", 120.0)),
        cohort_size=int(a.get("cohort_size", 36)),
        asp_usd=float(a.get("asp_usd", 32000.0)),
    ),
    "bci_generate_boardroom_ic_memo": lambda a: generate_boardroom_ic_memo(
        startup_slug=str(a.get("startup_slug", "venolink-stent")),
        startup_name=str(a.get("startup_name", "VenoLink Stent-16")),
        modality=str(a.get("modality", "endovascular")),
        goal_description=str(a.get("goal_description", "No-craniotomy endovascular stent-electrode BCI for ALS speech and cursor control")),
    ),
    "bci_run_venture_monte_carlo": lambda a: run_venture_monte_carlo(
        modality=str(a.get("modality", "endovascular")),
        available_cash_usd_m=float(a.get("available_cash_usd_m", 28.0)),
        trials=int(a.get("trials", 1000)),
        neuroforge_accel_enabled=bool(a.get("neuroforge_accel_enabled", True)),
        seed=int(a.get("seed", 2026)),
    ),
    "bci_run_closed_loop_cursor_sim": lambda a: run_closed_loop_cursor_sim(
        neural_snr_db=float(a.get("neural_snr_db", 14.5)),
        cross_day_drift_pct=float(a.get("cross_day_drift_pct", 12.0)),
        edge_latency_ms=float(a.get("edge_latency_ms", 28.0)),
        pccp_abstention_enabled=bool(a.get("pccp_abstention_enabled", True)),
        target_trials=int(a.get("target_trials", 24)),
        seed=int(a.get("seed", 2026)),
    ),
    "bci_plan_explant_and_eol_escrow": lambda a: plan_explant_and_eol_escrow(
        device_name=str(a.get("device_name", "SpikeLink-1024")),
        implanted_patients=int(a.get("implanted_patients", 40)),
        escrow_reserve_usd=float(a.get("escrow_reserve_usd", 2_400_000.0)),
        explant_cost_per_patient_usd=float(a.get("explant_cost_per_patient_usd", 48_000.0)),
        firmware_source_in_escrow=bool(a.get("firmware_source_in_escrow", True)),
        passive_safe_deactivation_verified=bool(a.get("passive_safe_deactivation_verified", True)),
        legacy_support_years_funded=int(a.get("legacy_support_years_funded", 5)),
    ),
    "bci_simulate_multicenter_enrollment": lambda a: simulate_multicenter_enrollment(
        trial_name=str(a.get("trial_name", "VenoLink Pivotal IDE")),
        target_enrollment=int(a.get("target_enrollment", 40)),
        clinical_sites=int(a.get("clinical_sites", 8)),
        avg_site_activation_months=float(a.get("avg_site_activation_months", 4.0)),
        screened_per_site_per_month=float(a.get("screened_per_site_per_month", 1.6)),
        screen_failure_rate_pct=float(a.get("screen_failure_rate_pct", 55.0)),
        target_lpi_months=int(a.get("target_lpi_months", 18)),
    ),
    "bci_verify_sterilization_and_packaging": lambda a: verify_sterilization_and_packaging(
        device_name=str(a.get("device_name", "VenoLink Stent-16")),
        method=str(a.get("method", "EtO_ISO11135")),
        sal_exponent=int(a.get("sal_exponent", -6)),
        eto_residual_mg_per_device=float(a.get("eto_residual_mg_per_device", 1.2)),
        ech_residual_mg_per_device=float(a.get("ech_residual_mg_per_device", 2.5)),
        radiation_dose_kgy=float(a.get("radiation_dose_kgy", 0.0)),
        has_active_cmos_or_battery=bool(a.get("has_active_cmos_or_battery", True)),
        astm_f1980_shelf_life_months=float(a.get("astm_f1980_shelf_life_months", 24.0)),
        sterile_barrier_leak_pass=bool(a.get("sterile_barrier_leak_pass", True)),
    ),
    "bci_verify_or_surgical_workflow": lambda a: verify_or_surgical_workflow(
        procedure_name=str(a.get("procedure_name", "Endovascular Stentrode Deployment")),
        approach=str(a.get("approach", "endovascular")),
        added_or_minutes=float(a.get("added_or_minutes", 34.0)),
        intraop_impedance_check_minutes=float(a.get("intraop_impedance_check_minutes", 2.5)),
        sterile_field_crossings=int(a.get("sterile_field_crossings", 0)),
        surgeon_cases_to_proficiency=int(a.get("surgeon_cases_to_proficiency", 3)),
        or_cost_per_minute_usd=float(a.get("or_cost_per_minute_usd", 125.0)),
    ),
    "bci_model_payer_coding_and_lcd": lambda a: model_payer_coding_and_lcd(
        device_name=str(a.get("device_name", "VenoLink Stent-16")),
        fda_breakthrough_designated=bool(a.get("fda_breakthrough_designated", True)),
        existing_cpt_category_i=bool(a.get("existing_cpt_category_i", True)),
        device_asp_usd=float(a.get("device_asp_usd", 34_000.0)),
        ms_drg_base_payment_usd=float(a.get("ms_drg_base_payment_usd", 42_000.0)),
        peer_reviewed_clinical_pubs=int(a.get("peer_reviewed_clinical_pubs", 3)),
        prior_auth_denial_rate_pct=float(a.get("prior_auth_denial_rate_pct", 18.0)),
    ),
    "bci_audit_qms_capa_and_recall": lambda a: audit_qms_capa_and_recall(
        event_title=str(a.get("event_title", "BLE Telemetry Packet Drop Anomaly")),
        affected_implanted_units=int(a.get("affected_implanted_units", 120)),
        severity_level=str(a.get("severity_level", "moderate")),
        probability_of_harm=str(a.get("probability_of_harm", "low")),
        ota_firmware_mitigation_available=bool(a.get("ota_firmware_mitigation_available", True)),
        root_cause_verified=bool(a.get("root_cause_verified", True)),
        capa_age_days=int(a.get("capa_age_days", 22)),
    ),
    "bci_evaluate_speech_phoneme_decoder": lambda a: evaluate_speech_phoneme_decoder(
        decoder_name=str(a.get("decoder_name", "VoxStream-RNN-LLM")),
        vocab_size_words=int(a.get("vocab_size_words", 125000)),
        word_error_rate_pct=float(a.get("word_error_rate_pct", 11.4)),
        phoneme_error_rate_pct=float(a.get("phoneme_error_rate_pct", 14.2)),
        speaking_rate_wpm=float(a.get("speaking_rate_wpm", 72.0)),
        streaming_audio_latency_ms=float(a.get("streaming_audio_latency_ms", 110.0)),
        silent_thought_false_triggers_per_hr=float(a.get("silent_thought_false_triggers_per_hr", 0.2)),
    ),
    "bci_model_implant_battery_aging": lambda a: model_implant_battery_aging(
        cell_chemistry=str(a.get("cell_chemistry", "medical_li_ion_lco")),
        target_years=int(a.get("target_years", 10)),
        recharges_per_week=float(a.get("recharges_per_week", 5.0)),
        charge_c_rate=float(a.get("charge_c_rate", 0.5)),
        nominal_capacity_mah=float(a.get("nominal_capacity_mah", 180.0)),
        canister_headspace_ok=bool(a.get("canister_headspace_ok", True)),
    ),
    "bci_verify_iec60601_emc_esd": lambda a: verify_iec60601_emc_esd(
        device_name=str(a.get("device_name", "SpikeLink-1024")),
        air_esd_kv=float(a.get("air_esd_kv", 15.0)),
        contact_esd_kv=float(a.get("contact_esd_kv", 8.0)),
        rf_immunity_v_per_m=float(a.get("rf_immunity_v_per_m", 10.0)),
        defib_shock_protected=bool(a.get("defib_shock_protected", True)),
        electrocautery_clamp_verified=bool(a.get("electrocautery_clamp_verified", True)),
        cispr11_class_b_margin_db=float(a.get("cispr11_class_b_margin_db", 4.5)),
    ),
    "bci_verify_preclinical_to_fih_translation": lambda a: verify_preclinical_to_fih_translation(
        species=str(a.get("species", "ovine_sheep")),
        glp_duration_days=int(a.get("glp_duration_days", 180)),
        animal_skull_mm=float(a.get("animal_skull_mm", 5.8)),
        human_target_skull_mm=float(a.get("human_target_skull_mm", 6.5)),
        animal_csf_gap_mm=float(a.get("animal_csf_gap_mm", 1.6)),
        human_csf_gap_mm=float(a.get("human_csf_gap_mm", 2.8)),
        cadaver_human_usability_done=bool(a.get("cadaver_human_usability_done", True)),
    ),
    "bci_verify_continual_decoder_stability": lambda a: verify_continual_decoder_stability(
        decoder_id=str(a.get("decoder_id", "CBraMod-Nightly-v3")),
        baseline_accuracy_pct=float(a.get("baseline_accuracy_pct", 91.5)),
        adapted_accuracy_pct=float(a.get("adapted_accuracy_pct", 93.2)),
        prior_task_retention_pct=float(a.get("prior_task_retention_pct", 90.4)),
        weight_kl_divergence=float(a.get("weight_kl_divergence", 0.08)),
        pccp_envelope_kl_max=float(a.get("pccp_envelope_kl_max", 0.20)),
        auto_rollback_enabled=bool(a.get("auto_rollback_enabled", True)),
    ),
    "bci_certify_v2_140_tool_platform": lambda _a: certify_v2_140_tool_platform(),
    "bci_audit_524b_rta_sbom_gate": lambda a: audit_524b_rta_sbom_gate(
        device_name=str(a.get("device_name", "SpikeLink-1024")),
        wireless_interface=str(a.get("wireless_interface", "MICS_402MHz+BLE_5.3")),
        telemetry_cipher=str(a.get("telemetry_cipher", "AES-256-GCM")),
        anti_replay_nonce_enabled=bool(a.get("anti_replay_nonce_enabled", True)),
        secure_boot_signed_ota=bool(a.get("secure_boot_signed_ota", True)),
        rf_unauth_stim_hardware_lockout=bool(a.get("rf_unauth_stim_hardware_lockout", True)),
        sbom_cyclonedx_complete=bool(a.get("sbom_cyclonedx_complete", True)),
        critical_unpatched_cves=int(a.get("critical_unpatched_cves", 0)),
        cvd_patch_sla_days=int(a.get("cvd_patch_sla_days", 15)),
        stride_threat_coverage_pct=float(a.get("stride_threat_coverage_pct", 96.0)),
    ),
    "bci_simulate_bids_nwb_drift_calibration": lambda a: simulate_bids_nwb_drift_calibration(
        dataset_name=str(a.get("dataset_name", "sub-01_ses-day90_task-motor_ieeg")),
        modality=str(a.get("modality", "ieeg")),
        channels=int(a.get("channels", 128)),
        days_post_implant=int(a.get("days_post_implant", 90)),
        manifold_rotation_deg=float(a.get("manifold_rotation_deg", 28.0)),
        impedance_creep_pct=float(a.get("impedance_creep_pct", 35.0)),
        channel_dropout_pct=float(a.get("channel_dropout_pct", 6.0)),
        recalibration_minutes=float(a.get("recalibration_minutes", 1.8)),
        seed=int(a.get("seed", 2026)),
    ),
    "bci_audit_neurorights_and_ai_act": lambda a: audit_neurorights_and_ai_act(
        product_name=str(a.get("product_name", "VoxStream Speech BCI")),
        explicit_neural_opt_in_consent=bool(a.get("explicit_neural_opt_in_consent", True)),
        raw_neural_data_sold_or_brokered=bool(a.get("raw_neural_data_sold_or_brokered", False)),
        on_device_edge_zero_retention=bool(a.get("on_device_edge_zero_retention", True)),
        covert_affect_inference_blocked=bool(a.get("covert_affect_inference_blocked", True)),
        human_override_kill_switch_ms=float(a.get("human_override_kill_switch_ms", 45.0)),
        eu_ai_act_annex_iii_dossier_ready=bool(a.get("eu_ai_act_annex_iii_dossier_ready", True)),
        patient_data_deletion_sla_hours=int(a.get("patient_data_deletion_sla_hours", 24)),
    ),
    "bci_audit_iso10993_biocompat": lambda a: audit_iso10993_biocompat(
        device_name=str(a.get("device_name", "SpikeLink-1024")),
        contact_category=str(a.get("contact_category", "permanent_cns_implant")),
        cytotoxicity_viability_pct=float(a.get("cytotoxicity_viability_pct", 92.0)),
        sensitization_irritation_pass=bool(a.get("sensitization_irritation_pass", True)),
        endotoxin_eu_per_ml=float(a.get("endotoxin_eu_per_ml", 0.02)),
        endotoxin_eu_per_device=float(a.get("endotoxin_eu_per_device", 0.45)),
        gfap_glial_rim_um=float(a.get("gfap_glial_rim_um", 52.0)),
        neun_survival_pct=float(a.get("neun_survival_pct", 88.5)),
        extractables_mos=float(a.get("extractables_mos", 3.4)),
        genotoxicity_pass=bool(a.get("genotoxicity_pass", True)),
    ),
    "bci_verify_lead_mech_fatigue": lambda a: verify_lead_mech_fatigue(
        assembly_name=str(a.get("assembly_name", "VenoLink-Lead-16")),
        conductor_material=str(a.get("conductor_material", "MP35N_COIL")),
        peak_cyclic_strain_pct=float(a.get("peak_cyclic_strain_pct", 0.22)),
        target_service_years=int(a.get("target_service_years", 10)),
        helium_leak_rate_atm_cc_s=float(a.get("helium_leak_rate_atm_cc_s", 2.0e-9)),
        bend_radius_ratio=float(a.get("bend_radius_ratio", 2.4)),
        anchor_pull_force_n=float(a.get("anchor_pull_force_n", 4.5)),
    ),
    "bci_model_hospital_reimburse_ops": lambda a: model_hospital_reimburse_ops(
        program_name=str(a.get("program_name", "NeuroForge CoE Launch")),
        device_asp_usd=float(a.get("device_asp_usd", 38_000.0)),
        device_cogs_usd=float(a.get("device_cogs_usd", 9_500.0)),
        hospital_drg_plus_ntap_usd=float(a.get("hospital_drg_plus_ntap_usd", 64_500.0)),
        hospital_or_and_stay_cost_usd=float(a.get("hospital_or_and_stay_cost_usd", 19_500.0)),
        prior_auth_turnaround_days=float(a.get("prior_auth_turnaround_days", 9.0)),
        appeal_overturn_rate_pct=float(a.get("appeal_overturn_rate_pct", 74.0)),
        patients_per_fce=int(a.get("patients_per_fce", 20)),
        coe_fixed_setup_usd=float(a.get("coe_fixed_setup_usd", 48_000.0)),
    ),
    "bci_verify_mri_rf_conditional": lambda a: verify_mri_rf_conditional(
        device_name=str(a.get("device_name", "SpikeLink-1024")),
        field_strength_tesla=float(a.get("field_strength_tesla", 3.0)),
        b1_plus_rms_ut=float(a.get("b1_plus_rms_ut", 2.0)),
        whole_body_sar_w_kg=float(a.get("whole_body_sar_w_kg", 2.0)),
        rf_tip_delta_t_c=float(a.get("rf_tip_delta_t_c", 1.15)),
        displacement_force_ratio=float(a.get("displacement_force_ratio", 0.22)),
        torque_ratio=float(a.get("torque_ratio", 0.18)),
        gradient_induced_voltage_v=float(a.get("gradient_induced_voltage_v", 0.08)),
        mri_safe_mode_verified=bool(a.get("mri_safe_mode_verified", True)),
    ),
    "bci_audit_home_caregiver_ops": lambda a: audit_home_caregiver_ops(
        system_name=str(a.get("system_name", "VenoLink Home Kit")),
        caregiver_donning_minutes=float(a.get("caregiver_donning_minutes", 2.8)),
        caregiver_first_try_success_pct=float(a.get("caregiver_first_try_success_pct", 97.5)),
        coil_misalignment_tolerance_mm=float(a.get("coil_misalignment_tolerance_mm", 12.0)),
        home_30day_uptime_pct=float(a.get("home_30day_uptime_pct", 98.4)),
        remote_tele_mttr_minutes=float(a.get("remote_tele_mttr_minutes", 8.5)),
        iec60601_1_11_ip22_compliant=bool(a.get("iec60601_1_11_ip22_compliant", True)),
    ),
    "bci_audit_postapproval_rwe_registry": lambda a: audit_postapproval_rwe_registry(
        registry_name=str(a.get("registry_name", "NeuroForge 522 National BCI Registry")),
        enrolled_commercial_patients=int(a.get("enrolled_commercial_patients", 240)),
        followup_retention_5yr_pct=float(a.get("followup_retention_5yr_pct", 89.5)),
        explant_free_survival_5yr_pct=float(a.get("explant_free_survival_5yr_pct", 94.2)),
        pivotal_sae_rate_pct=float(a.get("pivotal_sae_rate_pct", 4.0)),
        real_world_sae_rate_pct=float(a.get("real_world_sae_rate_pct", 4.4)),
        udi_gudid_linkage_pct=float(a.get("udi_gudid_linkage_pct", 99.6)),
        pas_report_delay_days=int(a.get("pas_report_delay_days", 12)),
    ),
    "bci_certify_150_tool_platform": lambda _a: certify_150_tool_platform(),
    "bci_verify_s1_tactile_icms": lambda a: verify_s1_tactile_icms(
        device_name=str(a.get("device_name", "TouchLink-Bidirectional")),
        charge_per_phase_nc=float(a.get("charge_per_phase_nc", 16.0)),
        multi_channel_charge_density_uc_cm2=float(a.get("multi_channel_charge_density_uc_cm2", 68.0)),
        contact_to_s1_latency_ms=float(a.get("contact_to_s1_latency_ms", 18.5)),
        m1_artifact_blanking_ms=float(a.get("m1_artifact_blanking_ms", 1.4)),
        biomimetic_transient_encoding=bool(a.get("biomimetic_transient_encoding", True)),
        s1_channels_active=int(a.get("s1_channels_active", 32)),
    ),
    "bci_audit_opto_sono_gene_safety": lambda a: audit_opto_sono_gene_safety(
        program_name=str(a.get("program_name", "OptoSight-ChrimsonR")),
        vector_serotype=str(a.get("vector_serotype", "AAV9-PHP.eB-CellSpecific")),
        vector_dose_vg_per_hemisphere=float(a.get("vector_dose_vg_per_hemisphere", 2.5e12)),
        off_target_biodistribution_pct=float(a.get("off_target_biodistribution_pct", 0.35)),
        nab_exclusion_titer_ratio=int(a.get("nab_exclusion_titer_ratio", 5)),
        optical_irradiance_mw_mm2=float(a.get("optical_irradiance_mw_mm2", 4.2)),
        tissue_delta_t_c=float(a.get("tissue_delta_t_c", 0.75)),
        immunosuppression_taper_defined=bool(a.get("immunosuppression_taper_defined", True)),
    ),
    "bci_verify_neuromorphic_spike_asic": lambda a: verify_neuromorphic_spike_asic(
        asic_name=str(a.get("asic_name", "NeuroSpike-22nm-FDX")),
        channel_count=int(a.get("channel_count", 2048)),
        sample_rate_khz=float(a.get("sample_rate_khz", 30.0)),
        adc_bits=int(a.get("adc_bits", 12)),
        compression_ratio=float(a.get("compression_ratio", 240.0)),
        power_uw_per_channel=float(a.get("power_uw_per_channel", 8.5)),
        spike_f1_retention_pct=float(a.get("spike_f1_retention_pct", 95.4)),
        fifo_drop_rate_pct=float(a.get("fifo_drop_rate_pct", 0.02)),
    ),
    "bci_verify_psych_biomarker_dbs": lambda a: verify_psych_biomarker_dbs(
        program_name=str(a.get("program_name", "MoodLoop-VCVS-Adaptive")),
        indication=str(a.get("indication", "treatment_resistant_depression")),
        biomarker_auc=float(a.get("biomarker_auc", 0.87)),
        false_positive_stims_per_hr=float(a.get("false_positive_stims_per_hr", 0.35)),
        daily_charge_budget_mc=float(a.get("daily_charge_budget_mc", 8.4)),
        circadian_sleep_lockout_enabled=bool(a.get("circadian_sleep_lockout_enabled", True)),
        hypomania_watchdog_active=bool(a.get("hypomania_watchdog_active", True)),
    ),
    "bci_model_stroke_neuroplasticity": lambda a: model_stroke_neuroplasticity(
        system_name=str(a.get("system_name", "NeuroRehab-FES-Exo")),
        intent_to_actuation_ms=float(a.get("intent_to_actuation_ms", 125.0)),
        intent_sensitivity_pct=float(a.get("intent_sensitivity_pct", 88.0)),
        false_trigger_rate_pct=float(a.get("false_trigger_rate_pct", 4.5)),
        sessions_per_week=int(a.get("sessions_per_week", 5)),
        protocol_weeks=int(a.get("protocol_weeks", 12)),
        patient_adherence_pct=float(a.get("patient_adherence_pct", 86.0)),
    ),
    "bci_verify_neurochemical_fscv": lambda a: verify_neurochemical_fscv(
        sensor_name=str(a.get("sensor_name", "DopaSense-Diamond-FSCV")),
        target_analyte=str(a.get("target_analyte", "dopamine")),
        sensitivity_retention_90d_pct=float(a.get("sensitivity_retention_90d_pct", 78.5)),
        interferent_selectivity_ratio=float(a.get("interferent_selectivity_ratio", 16.5)),
        limit_of_detection_nm=float(a.get("limit_of_detection_nm", 12.0)),
        anodic_switching_potential_v=float(a.get("anodic_switching_potential_v", 1.25)),
        scan_rate_v_per_s=float(a.get("scan_rate_v_per_s", 400.0)),
    ),
    "bci_verify_robotic_neurosurgery": lambda a: verify_robotic_neurosurgery(
        robot_name=str(a.get("robot_name", "NeuroForge-MicroThread-R3")),
        registration_rmse_mm=float(a.get("registration_rmse_mm", 0.28)),
        pial_vessel_clearance_mm=float(a.get("pial_vessel_clearance_mm", 0.42)),
        pulsatility_tracking_latency_ms=float(a.get("pulsatility_tracking_latency_ms", 6.5)),
        pial_dimpling_depth_mm=float(a.get("pial_dimpling_depth_mm", 0.22)),
        emergency_retraction_ms=float(a.get("emergency_retraction_ms", 24.0)),
        threads_planned=int(a.get("threads_planned", 64)),
    ),
    "bci_audit_neural_os_interop": lambda a: audit_neural_os_interop(
        os_bridge_name=str(a.get("os_bridge_name", "NeuroForge-HID-P2731-Bridge")),
        ieee_p2731_compliant=bool(a.get("ieee_p2731_compliant", True)),
        lsl_clock_jitter_ms=float(a.get("lsl_clock_jitter_ms", 0.35)),
        hid_bridge_latency_ms=float(a.get("hid_bridge_latency_ms", 8.2)),
        raw_stream_sandbox_blocked=bool(a.get("raw_stream_sandbox_blocked", True)),
        offline_fallback_verified=bool(a.get("offline_fallback_verified", True)),
        supported_os_targets=int(a.get("supported_os_targets", 4)),
    ),
    "bci_verify_v3_clinical_fleet_readiness": lambda a: verify_v3_clinical_fleet_readiness(
        fleet_label=str(a.get("fleet_label", "NeuroForge 15-Startup Flagship Fleet")),
    ),
    "bci_certify_v3_160_tool_northstar": lambda _a: certify_v3_160_tool_northstar(),
    "bci_verify_nfm_zero_shot_transfer": lambda a: verify_nfm_zero_shot_transfer(
        model_name=str(a.get("model_name", "NeuroForge-NFM-v3")),
        zero_shot_day0_acc_pct=float(a.get("zero_shot_day0_acc_pct", 78.4)),
        few_shot_5min_acc_pct=float(a.get("few_shot_5min_acc_pct", 91.6)),
        latent_cosine_alignment=float(a.get("latent_cosine_alignment", 0.86)),
        zero_test_subject_in_pretrain=bool(a.get("zero_test_subject_in_pretrain", True)),
        edge_latency_ms=float(a.get("edge_latency_ms", 16.5)),
        edge_memory_mb=float(a.get("edge_memory_mb", 180.0)),
    ),
    "bci_verify_cadaver_rehearsal": lambda a: verify_cadaver_rehearsal(
        device_name=str(a.get("device_name", "SpikeLink-1024")),
        independent_surgeons_n=int(a.get("independent_surgeons_n", 4)),
        dural_or_vascular_tears=int(a.get("dural_or_vascular_tears", 0)),
        mean_implant_minutes=float(a.get("mean_implant_minutes", 64.0)),
        mean_explant_minutes=float(a.get("mean_explant_minutes", 28.0)),
        explant_lead_fragmentation_events=int(a.get("explant_lead_fragmentation_events", 0)),
        skull_protrusion_mm=float(a.get("skull_protrusion_mm", 0.85)),
    ),
    "bci_audit_global_multiregion_trial": lambda a: audit_global_multiregion_trial(
        trial_name=str(a.get("trial_name", "NeuroForge Global Pivotal BCI-1")),
        iso14155_ich_e6r3_compliant=bool(a.get("iso14155_ich_e6r3_compliant", True)),
        endpoint_semantic_parity_pct=float(a.get("endpoint_semantic_parity_pct", 97.2)),
        regional_bridging_cohort_pct=float(a.get("regional_bridging_cohort_pct", 18.5)),
        unified_sae_reporting_hours=float(a.get("unified_sae_reporting_hours", 18.0)),
        regions_included=int(a.get("regions_included", 4)),
    ),
    "bci_verify_opm_spintronic_meg": lambda a: verify_opm_spintronic_meg(
        system_name=str(a.get("system_name", "QuantWear-OPM-192")),
        sensor_noise_ft_rthz=float(a.get("sensor_noise_ft_rthz", 9.5)),
        residual_nulling_field_nt=float(a.get("residual_nulling_field_nt", 0.85)),
        head_motion_tolerance_deg=float(a.get("head_motion_tolerance_deg", 42.0)),
        cortical_source_snr_db=float(a.get("cortical_source_snr_db", 16.4)),
        wearable_helmet_mass_kg=float(a.get("wearable_helmet_mass_kg", 0.78)),
    ),
    "bci_verify_pediatric_rns_growth": lambda a: verify_pediatric_rns_growth(
        device_name=str(a.get("device_name", "PediShield-RNS-Mini")),
        patient_age_years=int(a.get("patient_age_years", 9)),
        skull_thickness_mm=float(a.get("skull_thickness_mm", 5.2)),
        lead_growth_slack_mm=float(a.get("lead_growth_slack_mm", 22.0)),
        seizure_detection_latency_s=float(a.get("seizure_detection_latency_s", 0.85)),
        median_seizure_reduction_pct=float(a.get("median_seizure_reduction_pct", 64.0)),
        subpart_d_assent_and_dsmb_active=bool(a.get("subpart_d_assent_and_dsmb_active", True)),
    ),
    "bci_model_bci_venture_runway": lambda a: model_bci_venture_runway(
        startup_name=str(a.get("startup_name", "VenoLink Stent-16")),
        equity_raised_usd_m=float(a.get("equity_raised_usd_m", 22.0)),
        non_dilutive_grants_usd_m=float(a.get("non_dilutive_grants_usd_m", 7.5)),
        monthly_net_burn_usd_m=float(a.get("monthly_net_burn_usd_m", 0.95)),
        months_to_next_fda_milestone=int(a.get("months_to_next_fda_milestone", 20)),
        founder_ownership_post_series_a_pct=float(a.get("founder_ownership_post_series_a_pct", 46.5)),
        burn_multiple=float(a.get("burn_multiple", 1.25)),
    ),
    "bci_verify_auditory_tinnitus_bci": lambda a: verify_auditory_tinnitus_bci(
        device_name=str(a.get("device_name", "ClearHear-Cortical-CI")),
        phase_lock_latency_ms=float(a.get("phase_lock_latency_ms", 4.5)),
        speech_in_noise_gain_db=float(a.get("speech_in_noise_gain_db", 6.2)),
        thi_tinnitus_reduction_pts=float(a.get("thi_tinnitus_reduction_pts", 22.0)),
        charge_density_uc_cm2=float(a.get("charge_density_uc_cm2", 18.5)),
        facial_nerve_coactivation_pct=float(a.get("facial_nerve_coactivation_pct", 0.0)),
    ),
    "bci_verify_autonomic_organ_bci": lambda a: verify_autonomic_organ_bci(
        system_name=str(a.get("system_name", "VagoLoop-Bioelectronic")),
        stim_duty_cycle_pct=float(a.get("stim_duty_cycle_pct", 12.0)),
        acute_hr_drop_bpm=float(a.get("acute_hr_drop_bpm", 4.5)),
        off_target_voice_cough_pct=float(a.get("off_target_voice_cough_pct", 2.0)),
        nerve_cuff_pressure_mmhg=float(a.get("nerve_cuff_pressure_mmhg", 8.5)),
        biomarker_feedback_closed_loop=bool(a.get("biomarker_feedback_closed_loop", True)),
    ),
    "bci_score_startup_end_to_end_readiness": lambda a: score_startup_end_to_end_readiness(
        startup_name=str(a.get("startup_name", "VenoLink Stent-16")),
    ),
    "bci_certify_170_tool_platform": lambda _a: certify_170_tool_platform(),
    "bci_verify_phased_tfus_aberration": lambda a: verify_phased_tfus_aberration(
        system_name=str(a.get("system_name", "SonoArray-256-tFUS")),
        residual_phase_error_lambda=float(a.get("residual_phase_error_lambda", 0.08)),
        focal_targeting_error_mm=float(a.get("focal_targeting_error_mm", 0.85)),
        standing_wave_ratio=float(a.get("standing_wave_ratio", 0.18)),
        mechanical_index=float(a.get("mechanical_index", 0.95)),
        ispta_mw_cm2=float(a.get("ispta_mw_cm2", 420.0)),
        inner_skull_delta_t_c=float(a.get("inner_skull_delta_t_c", 1.15)),
    ),
    "bci_verify_ees_gait_bridge": lambda a: verify_ees_gait_bridge(
        system_name=str(a.get("system_name", "SpineLink-Cortical-EES")),
        decode_to_ees_latency_ms=float(a.get("decode_to_ees_latency_ms", 48.0)),
        bilateral_phase_asymmetry_pct=float(a.get("bilateral_phase_asymmetry_pct", 2.8)),
        autonomic_dysreflexia_bp_rise_mmhg=float(a.get("autonomic_dysreflexia_bp_rise_mmhg", 9.0)),
        walk_10m_speed_gain_m_s=float(a.get("walk_10m_speed_gain_m_s", 0.24)),
        fall_arrest_harness_interlock=bool(a.get("fall_arrest_harness_interlock", True)),
    ),
    "bci_generate_ctgov_prs_pack": lambda a: generate_ctgov_prs_pack(
        study_title=str(a.get("study_title", "VenoLink Stent-16 Pivotal IDE Study")),
        days_from_fpi_to_registration=int(a.get("days_from_fpi_to_registration", 7)),
        primary_safety_and_efficacy_defined=bool(a.get("primary_safety_and_efficacy_defined", True)),
        dsmb_charter_independent=bool(a.get("dsmb_charter_independent", True)),
        results_reporting_months_after_pcd=int(a.get("results_reporting_months_after_pcd", 6)),
        lay_summary_fk_grade=float(a.get("lay_summary_fk_grade", 7.8)),
    ),
    "bci_verify_cleanroom_wafer_yield": lambda a: verify_cleanroom_wafer_yield(
        lot_id=str(a.get("lot_id", "WAFER-PI-2026-042")),
        site_impedance_yield_pct=float(a.get("site_impedance_yield_pct", 97.6)),
        wafer_die_yield_pct=float(a.get("wafer_die_yield_pct", 78.5)),
        iso5_particles_per_m3=int(a.get("iso5_particles_per_m3", 1280)),
        ros_soak_equiv_years=float(a.get("ros_soak_equiv_years", 6.2)),
        dhr_coa_complete=bool(a.get("dhr_coa_complete", True)),
    ),
    "bci_audit_explant_forensics": lambda a: audit_explant_forensics(
        case_id=str(a.get("case_id", "EXPLANT-2026-009")),
        chain_of_custody_and_microct_done=bool(a.get("chain_of_custody_and_microct_done", True)),
        eis_impedance_drift_ratio=float(a.get("eis_impedance_drift_ratio", 1.45)),
        sem_delamination_site_pct=float(a.get("sem_delamination_site_pct", 0.4)),
        capa_root_cause_days=int(a.get("capa_root_cause_days", 18)),
    ),
    "bci_verify_cognitive_load_pacing": lambda a: verify_cognitive_load_pacing(
        interface_name=str(a.get("interface_name", "VoxStream-Adaptive-UI")),
        nasa_tlx_score_0_100=float(a.get("nasa_tlx_score_0_100", 42.0)),
        theta_alpha_fatigue_ratio=float(a.get("theta_alpha_fatigue_ratio", 1.12)),
        endurance_4hr_perf_drop_pct=float(a.get("endurance_4hr_perf_drop_pct", 5.4)),
        adaptive_pacing_enabled=bool(a.get("adaptive_pacing_enabled", True)),
    ),
    "bci_verify_sws_memory_bci": lambda a: verify_sws_memory_bci(
        system_name=str(a.get("system_name", "MemWave-SWS-PhaseLock")),
        upstate_phase_lock_pct=float(a.get("upstate_phase_lock_pct", 86.5)),
        spindle_power_gain_pct=float(a.get("spindle_power_gain_pct", 18.0)),
        micro_arousals_per_hr=float(a.get("micro_arousals_per_hr", 1.4)),
        rem_preservation_pct=float(a.get("rem_preservation_pct", 96.0)),
    ),
    "bci_verify_pain_biomarker_bci": lambda a: verify_pain_biomarker_bci(
        system_name=str(a.get("system_name", "PainLoop-OFC-Adaptive")),
        pain_biomarker_auc=float(a.get("pain_biomarker_auc", 0.88)),
        breakthrough_fnr_pct=float(a.get("breakthrough_fnr_pct", 5.5)),
        nrs_pain_reduction_pct=float(a.get("nrs_pain_reduction_pct", 46.0)),
        opioid_mme_reduction_pct=float(a.get("opioid_mme_reduction_pct", 38.0)),
        sub_perception_paresthesia_free=bool(a.get("sub_perception_paresthesia_free", True)),
    ),
    "bci_verify_wireless_charging_thermal": lambda a: verify_wireless_charging_thermal(
        charger_name=str(a.get("charger_name", "NeuroCharge-Inductive-v3")),
        skin_surface_temp_c=float(a.get("skin_surface_temp_c", 38.6)),
        implant_coil_delta_t_c=float(a.get("implant_coil_delta_t_c", 1.25)),
        recharge_0_to_80_minutes=float(a.get("recharge_0_to_80_minutes", 55.0)),
        fod_metallic_cutoff_ms=float(a.get("fod_metallic_cutoff_ms", 85.0)),
        offset_10mm_efficiency_pct=float(a.get("offset_10mm_efficiency_pct", 64.0)),
    ),
    "bci_certify_180_tool_platform": lambda _a: certify_180_tool_platform(),
    "bci_verify_v1_cortical_vision": lambda a: verify_v1_cortical_vision(
        device_name=str(a.get("device_name", "CortiSight-V1-256")),
        discriminable_phosphenes=int(a.get("discriminable_phosphenes", 96)),
        simultaneous_stim_channels=int(a.get("simultaneous_stim_channels", 12)),
        phosphene_refresh_hz=float(a.get("phosphene_refresh_hz", 25.0)),
        cortical_delta_t_c=float(a.get("cortical_delta_t_c", 1.05)),
        afterdischarge_seizure_interlock=bool(a.get("afterdischarge_seizure_interlock", True)),
    ),
    "bci_verify_bci_wheelchair_safety": lambda a: verify_bci_wheelchair_safety(
        platform_name=str(a.get("platform_name", "NeuroDrive-SharedAutonomy-v2")),
        emergency_stop_latency_ms=float(a.get("emergency_stop_latency_ms", 140.0)),
        min_obstacle_clearance_m=float(a.get("min_obstacle_clearance_m", 0.45)),
        max_indoor_speed_m_s=float(a.get("max_indoor_speed_m_s", 0.95)),
        false_start_rate_per_hr=float(a.get("false_start_rate_per_hr", 0.01)),
        cliff_stair_drop_cutoff=bool(a.get("cliff_stair_drop_cutoff", True)),
    ),
    "bci_audit_pharma_biomarker_cdx": lambda a: audit_pharma_biomarker_cdx(
        assay_name=str(a.get("assay_name", "NeuroStrat-EEG-Phase2-CDx")),
        test_retest_icc=float(a.get("test_retest_icc", 0.88)),
        cross_site_cv_pct=float(a.get("cross_site_cv_pct", 4.6)),
        usable_epoch_qc_pct=float(a.get("usable_epoch_qc_pct", 97.2)),
        effect_size_enrichment_lift_x=float(a.get("effect_size_enrichment_lift_x", 1.85)),
        part11_blinded_central_qc=bool(a.get("part11_blinded_central_qc", True)),
    ),
    "bci_verify_optrode_photonics": lambda a: verify_optrode_photonics(
        probe_name=str(a.get("probe_name", "SiN-Optrode-64")),
        waveguide_loss_db_per_cm=float(a.get("waveguide_loss_db_per_cm", 1.8)),
        microled_wpe_pct=float(a.get("microled_wpe_pct", 18.5)),
        peak_tissue_delta_t_c=float(a.get("peak_tissue_delta_t_c", 0.82)),
        optical_crosstalk_db=float(a.get("optical_crosstalk_db", -26.5)),
    ),
    "bci_audit_organoid_wetware_mea": lambda a: audit_organoid_wetware_mea(
        platform_name=str(a.get("platform_name", "BioCompute-Organoid-MEA64")),
        perfusion_po2_mmhg=float(a.get("perfusion_po2_mmhg", 54.0)),
        necrotic_core_pct=float(a.get("necrotic_core_pct", 4.2)),
        viable_firing_days=int(a.get("viable_firing_days", 60)),
        closed_loop_latency_ms=float(a.get("closed_loop_latency_ms", 22.0)),
        isscr_ethics_and_ipsc_consent=bool(a.get("isscr_ethics_and_ipsc_consent", True)),
    ),
    "bci_verify_semg_wrist_bci": lambda a: verify_semg_wrist_bci(
        band_name=str(a.get("band_name", "PulseBand-sEMG-16")),
        gesture_accuracy_pct=float(a.get("gesture_accuracy_pct", 96.4)),
        gesture_to_os_latency_ms=float(a.get("gesture_to_os_latency_ms", 18.0)),
        sweat_drift_acc_drop_pct=float(a.get("sweat_drift_acc_drop_pct", 2.1)),
        battery_runtime_hours=float(a.get("battery_runtime_hours", 20.0)),
        dry_electrode_skin_safe=bool(a.get("dry_electrode_skin_safe", True)),
    ),
    "bci_audit_prod_saas_readiness": lambda _a: audit_prod_saas_readiness(),
    "bci_certify_v4_prod_platform": lambda _a: certify_v4_prod_platform(),
}


def list_mcp_tools() -> Dict[str, Any]:
    return {"protocol": "mcp-1.0", "server": "neuroforge-bci-mcp", "tool_count": len(MCP_TOOL_SPECS), "tools": MCP_TOOL_SPECS, "nfm_catalog": NFM_CATALOG}


def call_mcp_tool(tool_name: str, arguments: Dict[str, Any] | None = None) -> Dict[str, Any]:
    if tool_name not in _DISPATCH:
        raise ValueError(f"Unknown MCP tool '{tool_name}'. Available: {', '.join(_DISPATCH)}")
    return {"tool": tool_name, "ok": True, "result": _DISPATCH[tool_name](arguments or {})}


if __name__ == "__main__":
    print(json.dumps(list_mcp_tools(), indent=2))
