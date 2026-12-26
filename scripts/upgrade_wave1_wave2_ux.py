"""North Star UX Wave — Upgrade all 12 Wave 1 & Wave 2 apps (#62-#73) with bespoke domain-specific
presets, live 4-gate SVG summary gauges, Save to Team Workspace, and Print PDF Certificates."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from upgrade_cluster8_commercial_ux import upgrade_product_index  # noqa: E402

WAVE12_UX: Dict[str, Dict[str, Any]] = {
    "opmmeg-shield": {
        "kicker": "WAVE 1 · PEDIATRIC ROOM-TEMPERATURE OPM-MEG",
        "cert_title": "Pediatric OPM-MEG Room & Motion Clearance Sheet",
        "buyer_note": "Built for pediatric epilepsy centers scanning awake children without liquid-helium tanks or sedation.",
        "presets": [
            {"label": "Awake Child Lap Scan (Safe)", "desc": "Active coil cancellation holds room drift at 0.4 nT with 0.9 mm head-tracking accuracy.", "values": {"device_name": "Pediatric-OPM-LapScan", "residual_field_nt": 0.4, "vapor_cell_temp_c": 38.2, "head_motion_mm": 0.9, "seizure_source_error_mm": 2.6}},
            {"label": "Elevator Drift & Hot Cap (Hold)", "desc": "Passing hospital elevator spikes room field to 3.2 nT and sensor shell warms to 44.5 C.", "values": {"device_name": "Unshielded-Hallway-Drift", "residual_field_nt": 3.2, "vapor_cell_temp_c": 44.5, "head_motion_mm": 5.4, "seizure_source_error_mm": 9.8}},
            {"label": "Tight Surgical Margin Check (Pass)", "desc": "Pre-surgical epilepsy mapping staying inside 1.0 nT drift and 5.0 mm source-error limits.", "values": {"device_name": "PreSurg-Focus-Map", "residual_field_nt": 0.85, "vapor_cell_temp_c": 39.8, "head_motion_mm": 1.6, "seizure_source_error_mm": 4.2}},
        ],
    },
    "ultrasound-gene-bbb": {
        "kicker": "WAVE 1 · FOCUSED ULTRASOUND DRUG & GENE DELIVERY",
        "cert_title": "Blood-Brain Barrier Opening Safety Certificate",
        "buyer_note": "Built for neuro-oncology and gene-therapy teams verifying safe microbubble acoustic pressure before dosing.",
        "presets": [
            {"label": "Safe Gene-Vector Opening (Pass)", "desc": "0.52 mechanical index with gentle 1.8 dB bubble noise and clean 12-hour vessel reclosure.", "values": {"device_name": "SonoGene-AAV-Cohort1", "mechanical_index": 0.52, "skull_temp_rise_c": 1.1, "cavitation_noise_db": 1.8, "barrier_reclosure_hours": 12.0}},
            {"label": "Inertial Cavitation Bleed Risk (Stop)", "desc": "1.15 MI and 6.2 dB bubble collapse noise risk micro-hemorrhage and 3.4 C skull heating.", "values": {"device_name": "HighMI-Overpressure", "mechanical_index": 1.15, "skull_temp_rise_c": 3.4, "cavitation_noise_db": 6.2, "barrier_reclosure_hours": 36.0}},
            {"label": "Thick Temporal Bone Margin (Pass)", "desc": "Adjusted 0.74 MI dose staying under 2.0 C bone warming and 24-hour barrier closure.", "values": {"device_name": "ThickSkull-Adjusted", "mechanical_index": 0.74, "skull_temp_rise_c": 1.8, "cavitation_noise_db": 3.0, "barrier_reclosure_hours": 20.0}},
        ],
    },
    "eareeg-sleep-bench": {
        "kicker": "WAVE 1 · IN-EAR CLINICAL SLEEP WEARABLE",
        "cert_title": "Overnight Ear-EEG Contact & Acoustic Phase Sheet",
        "buyer_note": "Built for sleep-neurotech teams verifying overnight ear-canal comfort, jaw-noise rejection, and phase-locked sound.",
        "presets": [
            {"label": "Deep-Sleep Phase Lock (Pass)", "desc": "22 kOhm soft-tip contact, 95.5% jaw-clench rejection, and 11-degree slow-wave sound timing.", "values": {"device_name": "EarEEG-Night-Good", "contact_impedance_kohm": 22.0, "jaw_artifact_rejection_pct": 95.5, "phase_lock_error_deg": 11.0, "earbud_temp_rise_c": 0.7}},
            {"label": "Dry Tip & Jaw Clench (Hold)", "desc": "Dry ear tip jumps to 95 kOhm while teeth grinding drops noise rejection to 72%.", "values": {"device_name": "DryTip-Bruxism-Fail", "contact_impedance_kohm": 95.0, "jaw_artifact_rejection_pct": 72.0, "phase_lock_error_deg": 48.0, "earbud_temp_rise_c": 2.6}},
            {"label": "8-Hour Overnight Margin (Pass)", "desc": "End-of-night 44 kOhm contact staying inside safe 1.5 C ear-canal warming ceiling.", "values": {"device_name": "EarEEG-Hour8-Check", "contact_impedance_kohm": 44.0, "jaw_artifact_rejection_pct": 91.5, "phase_lock_error_deg": 21.0, "earbud_temp_rise_c": 1.2}},
        ],
    },
    "subscalp-seizure-ops": {
        "kicker": "WAVE 1 · MULTI-MONTH SUB-SCALP SEIZURE MONITORING",
        "cert_title": "Sub-Scalp Epilepsy Clinic Operations Sheet",
        "buyer_note": "Built for epileptologists ensuring long-term under-skin seizure trackers never flood doctors with false alarms.",
        "presets": [
            {"label": "Clinic-Ready 28-Mo Lead (Pass)", "desc": "92% true seizure capture with 0.3 false alerts/day and 8.5 minutes/month neurologist review.", "values": {"device_name": "SubScalp-Clinic-Pass", "seizure_sensitivity_pct": 92.0, "false_alarms_per_day": 0.3, "battery_life_months": 28.0, "neurologist_review_min_mo": 8.5}},
            {"label": "Alert Fatigue Overload (Hold)", "desc": "3.5 false alerts/day forces 38 minutes/month of manual doctor review and misses 32% of seizures.", "values": {"device_name": "Noisy-Chew-Artifacts", "seizure_sensitivity_pct": 68.0, "false_alarms_per_day": 3.5, "battery_life_months": 10.0, "neurologist_review_min_mo": 38.0}},
            {"label": "18-Month Battery Floor (Pass)", "desc": "Compact under-skin battery meeting the exact 18-month clinic replacement floor.", "values": {"device_name": "Compact-18Mo-Unit", "seizure_sensitivity_pct": 87.5, "false_alarms_per_day": 0.8, "battery_life_months": 19.0, "neurologist_review_min_mo": 13.5}},
        ],
    },
    "home-tdcs-safety": {
        "kicker": "WAVE 1 · AT-HOME PRESCRIPTION DEPRESSION SAFETY",
        "cert_title": "Home tDCS Skin-Burn & Dose Interlock Certificate",
        "buyer_note": "Built for home psychiatry device makers preventing forehead sponge burns and verifying patient adherence.",
        "presets": [
            {"label": "Wet Saline Sponge Session (Pass)", "desc": "7.5 kOhm contact at 1.8 mA for 25 minutes with 88% weekly home patient completion.", "values": {"device_name": "HomeTDCS-Safe-Run", "sponge_impedance_kohm": 7.5, "peak_current_ma": 1.8, "session_duration_min": 25.0, "weekly_adherence_pct": 88.0}},
            {"label": "Dry Sponge Burn Hazard (Stop)", "desc": "28 kOhm dry pad pushed to 3.2 mA for 55 minutes — immediate skin-burn interlock block.", "values": {"device_name": "DryPad-BurnRisk", "sponge_impedance_kohm": 28.0, "peak_current_ma": 3.2, "session_duration_min": 55.0, "weekly_adherence_pct": 54.0}},
            {"label": "Max 2.0 mA Prescription Cap (Pass)", "desc": "Full 2.0 mA 30-minute clinic prescription staying inside 15 kOhm contact safety limit.", "values": {"device_name": "Rx-2mA-FullDose", "sponge_impedance_kohm": 13.2, "peak_current_ma": 2.0, "session_duration_min": 30.0, "weekly_adherence_pct": 82.0}},
        ],
    },
    "myosleeve-gait-lab": {
        "kicker": "WAVE 1 · WEARABLE MUSCLE-TO-NERVE WALKING REHAB",
        "cert_title": "Wearable Gait-Sleeve Timing & Fatigue Report",
        "buyer_note": "Built for stroke and MS mobility teams verifying heel-strike pulse speed and shin-muscle fatigue limits.",
        "presets": [
            {"label": "Crisp 18 ms Foot-Lift Sync (Pass)", "desc": "18 ms heel-strike trigger adds 24 mm toe clearance with 28% duty cycle and 0.8% skin redness.", "values": {"device_name": "MyoSleeve-Walk-Pass", "trigger_latency_ms": 18.0, "muscle_duty_cycle_pct": 28.0, "toe_clearance_gain_mm": 24.0, "skin_irritation_pct": 0.8}},
            {"label": "Late Trigger Trip Risk (Hold)", "desc": "62 ms lag fires too late in swing phase while 64% duty rapidly fatigues the shin muscle.", "values": {"device_name": "SlowBLE-TripHazard", "trigger_latency_ms": 62.0, "muscle_duty_cycle_pct": 64.0, "toe_clearance_gain_mm": 6.0, "skin_irritation_pct": 7.5}},
            {"label": "All-Day Commute Margin (Pass)", "desc": "31 ms timing holding above 15 mm toe clearance and under 2% 30-day skin irritation.", "values": {"device_name": "Commute-Day30-Check", "trigger_latency_ms": 31.0, "muscle_duty_cycle_pct": 36.0, "toe_clearance_gain_mm": 17.5, "skin_irritation_pct": 1.6}},
        ],
    },
    "graphene-film-qc": {
        "kicker": "WAVE 2 · ULTRA-THIN GRAPHENE CORTICAL SHEETS",
        "cert_title": "Graphene Brain-Surface Lot Acceptance Certificate",
        "buyer_note": "Built for thin-film cleanroom teams catching saline peeling, pinhole leaks, and brittle carbon before animal or human studies.",
        "presets": [
            {"label": "Cleanroom Lot Pass (Release)", "desc": "0.85 mC/cm2 charge, 6.2% 90-day warm saline drift, 0.45 mm bend, and 1.2 nA pinhole leak.", "values": {"device_name": "GrapheneLot-W24-Pass", "charge_injection_mc_cm2": 0.85, "soak_impedance_drift_pct": 6.2, "min_bend_radius_mm": 0.45, "pinhole_leak_na": 1.2}},
            {"label": "Saline Peel & Pinhole (Reject)", "desc": "31% saline drift and 18 nA insulation leak indicate fluid creeping under the carbon layer.", "values": {"device_name": "GrapheneLot-Delam", "charge_injection_mc_cm2": 2.9, "soak_impedance_drift_pct": 31.0, "min_bend_radius_mm": 2.8, "pinhole_leak_na": 18.0}},
            {"label": "Tight Sulcus Fold Check (Pass)", "desc": "0.9 mm fold radius and 13.5% soak drift staying cleanly inside all four wet-bench gates.", "values": {"device_name": "SulcusFold-Test03", "charge_injection_mc_cm2": 1.35, "soak_impedance_drift_pct": 13.5, "min_bend_radius_mm": 0.9, "pinhole_leak_na": 4.2}},
        ],
    },
    "saint-fmri-target": {
        "kicker": "WAVE 2 · 5-DAY MRI-GUIDED MAGNETIC DEPRESSION",
        "cert_title": "Accelerated TMS Targeting & Pulse Safety Sheet",
        "buyer_note": "Built for psychiatric TMS clinics verifying functional-MRI mood-circuit aim and 50-minute inter-session spacing.",
        "presets": [
            {"label": "Precision 1.8 mm fMRI Aim (Pass)", "desc": "1.8 mm target accuracy, 50-minute session spacing, 90% motor threshold, and 18,000 daily pulses.", "values": {"device_name": "SAINT-Clinic-Pass", "target_error_mm": 1.8, "inter_session_break_min": 50.0, "motor_threshold_pct": 90.0, "daily_pulses_count": 18000.0}},
            {"label": "Missed Target & Over-Pulsed (Hold)", "desc": "8.5 mm coil drift misses the mood target while 20-min spacing and 115% MT raise seizure risk.", "values": {"device_name": "CoilDrift-Overdose", "target_error_mm": 8.5, "inter_session_break_min": 20.0, "motor_threshold_pct": 115.0, "daily_pulses_count": 26000.0}},
            {"label": "3.6 mm Boundary Check (Pass)", "desc": "Stays inside the 4.0 mm functional-MRI targeting limit and 90% MT comfort ceiling.", "values": {"device_name": "Outpatient-Day3-Check", "target_error_mm": 3.6, "inter_session_break_min": 55.0, "motor_threshold_pct": 88.0, "daily_pulses_count": 18000.0}},
        ],
    },
    "cortivision-phosphene": {
        "kicker": "WAVE 2 · VISUAL CORTEX PHOSPHENE SAFETY",
        "cert_title": "Visual-Cortex Stimulation Seizure-Guard Sheet",
        "buyer_note": "Built for cortical sight-restoration teams capping simultaneous firing contacts and charge density.",
        "presets": [
            {"label": "Safe 10-Contact Frame (Pass)", "desc": "16 uC/cm2 charge density, 10 simultaneous contacts, 0.3% after-discharge risk, 24 Hz refresh.", "values": {"device_name": "CortiVision-Safe24Hz", "charge_density_uc_cm2": 16.0, "active_contacts_simultaneous": 10.0, "afterdischarge_risk_pct": 0.3, "phosphene_refresh_hz": 24.0}},
            {"label": "42-Contact Seizure Risk (Stop)", "desc": "Firing 42 contacts at 58 uC/cm2 drives after-discharge risk to 5.4% — immediate stimulation lock.", "values": {"device_name": "HighDensity-Overfire", "charge_density_uc_cm2": 58.0, "active_contacts_simultaneous": 42.0, "afterdischarge_risk_pct": 5.4, "phosphene_refresh_hz": 6.0}},
            {"label": "16-Channel Reading Pattern (Pass)", "desc": "Full 16-contact letter-outline frame staying under 30 uC/cm2 and 1.0% after-discharge limit.", "values": {"device_name": "LetterFrame-16ch", "charge_density_uc_cm2": 26.0, "active_contacts_simultaneous": 16.0, "afterdischarge_risk_pct": 0.8, "phosphene_refresh_hz": 18.0}},
        ],
    },
    "pelvic-nerve-loop": {
        "kicker": "WAVE 2 · BATTERY-FREE PELVIC NERVE IMPLANT",
        "cert_title": "Mid-Field Wireless Pelvic Implant Safety Sheet",
        "buyer_note": "Built for urology and bioelectronic teams checking wireless power coupling, tissue warming, and 12-month lead migration.",
        "presets": [
            {"label": "Cool Closed-Loop Control (Pass)", "desc": "32% wireless coupling, 0.6 C tissue rise, 14% duty cycle, and 0.8 mm 12-month lead shift.", "values": {"device_name": "PelvicLoop-Safe", "wireless_power_eff_pct": 32.0, "pelvic_temp_rise_c": 0.6, "stim_duty_cycle_pct": 14.0, "lead_migration_mm": 0.8}},
            {"label": "Weak Link & Tissue Heat (Hold)", "desc": "8% coupling forces high pad power that warms pelvic tissue by 2.8 C while lead shifts 5.5 mm.", "values": {"device_name": "MisalignedPad-Hot", "wireless_power_eff_pct": 8.0, "pelvic_temp_rise_c": 2.8, "stim_duty_cycle_pct": 52.0, "lead_migration_mm": 5.5}},
            {"label": "Deep-Tissue Margin Check (Pass)", "desc": "22% deep coupling staying below 1.5 C warming and 25% closed-loop nerve duty.", "values": {"device_name": "DeepBody-Margin", "wireless_power_eff_pct": 22.0, "pelvic_temp_rise_c": 1.3, "stim_duty_cycle_pct": 22.0, "lead_migration_mm": 1.7}},
        ],
    },
    "tonal-speech-bci": {
        "kicker": "WAVE 2 · TONAL-LANGUAGE SPEECH DECODING",
        "cert_title": "Mandarin & Tonal-Language Speech Decoder Audit",
        "buyer_note": "Built for speech-BCI teams proving pitch-tone accuracy and Day-7 drift retention across Mandarin, Cantonese, Vietnamese, and Thai.",
        "presets": [
            {"label": "4-Tone Mandarin Streaming (Pass)", "desc": "93.4% four-tone accuracy, 9.2% syllable error, 72 ms voice lag, and 91% Day-7 retention.", "values": {"device_name": "TonalSpeech-Mandarin-v2", "tone_accuracy_pct": 93.4, "syllable_error_rate_pct": 9.2, "audio_stream_lag_ms": 72.0, "cross_day_retention_pct": 91.0}},
            {"label": "English-Only Model Drift (Hold)", "desc": "Tone accuracy collapses to 69% with 28.5% syllable errors and 210 ms jarring speech lag.", "values": {"device_name": "EnglishPrior-Failure", "tone_accuracy_pct": 69.0, "syllable_error_rate_pct": 28.5, "audio_stream_lag_ms": 210.0, "cross_day_retention_pct": 64.0}},
            {"label": "Day-7 Uncalibrated Floor (Pass)", "desc": "Holds 89% tone accuracy and 86% cross-day retention without morning retraining.", "values": {"device_name": "Day7-ZeroRecal", "tone_accuracy_pct": 89.2, "syllable_error_rate_pct": 13.8, "audio_stream_lag_ms": 105.0, "cross_day_retention_pct": 86.0}},
        ],
    },
    "optical-helmet-snr": {
        "kicker": "WAVE 2 · DARK & CURLY HAIR OPTICAL EQUITY",
        "cert_title": "Optical Brain-Helmet Hair-Equity & Laser Safety Sheet",
        "buyer_note": "Built for optical brain-imaging teams proving deep-cortex signal quality across thick, dark, curly hair without exceeding laser skin limits.",
        "presets": [
            {"label": "Comb-Tip Dark-Hair Pass (Safe)", "desc": "17.5 dB late-photon SNR, 92% scalp-pulse rejection, 110 mW/cm2 laser, 3.4 dB dark-hair loss.", "values": {"device_name": "OpticalHelmet-CombTip", "late_photon_snr_db": 17.5, "scalp_rejection_pct": 92.0, "laser_skin_mw_cm2": 110.0, "dark_hair_loss_db": 3.4}},
            {"label": "Flat-Optode Hair Block (Fail)", "desc": "12.5 dB hair absorption crushes deep SNR to 6.2 dB while cranked laser hits 320 mW/cm2.", "values": {"device_name": "FlatOptode-Biased", "late_photon_snr_db": 6.2, "scalp_rejection_pct": 58.0, "laser_skin_mw_cm2": 320.0, "dark_hair_loss_db": 12.5}},
            {"label": "Dense Coily Hair Boundary (Pass)", "desc": "5.4 dB dark-hair loss staying cleanly above 12 dB deep SNR and below 200 mW/cm2 ANSI cap.", "values": {"device_name": "CoilyHair-Cohort4B", "late_photon_snr_db": 13.4, "scalp_rejection_pct": 87.5, "laser_skin_mw_cm2": 175.0, "dark_hair_loss_db": 5.4}},
        ],
    },
}


def main() -> None:
    upgraded = []
    for slug, ux in WAVE12_UX.items():
        upgrade_product_index(slug, ux)
        upgraded.append(slug)
    print(json.dumps({"status": "OK", "upgraded_wave12_apps": upgraded, "count": len(upgraded)}, indent=2))


if __name__ == "__main__":
    main()
