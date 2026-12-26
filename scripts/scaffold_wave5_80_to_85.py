"""Scaffold Wave 5 Commercial Peripheral-Nerve & Bioelectronic Startups (#80-#85) end-to-end
on the NeuroForge modular platform with bespoke 2.5D house_drawkit drawings AND commercial UX."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from packages.kernel.startup_scaffolder import scaffold_startup  # noqa: E402
from scaffold_wave1_62_to_67 import _draw_25d_scene, _create_html_shells  # noqa: E402
from upgrade_cluster8_commercial_ux import upgrade_product_index  # noqa: E402

SPECS: List[Dict[str, Any]] = [
    {
        "schema_version": "1.0",
        "slug": "vagus-inflam-loop",
        "name": "VagusInflam Loop",
        "problem": "Vagus-nerve implants for rheumatoid arthritis and autoimmune inflammation risk heart-rate drops or hoarseness if daily immune-reflex pulsing exceeds brief safe doses.",
        "endpoint": "/api/vagus_inflam_loop/verify",
        "port": 8380,
        "annual_price": 68000,
        "gates": [
            {"key": "daily_pulse_sec", "label": "Daily vagus-nerve dose cap", "op": "le", "limit": 60.0, "min": 5.0, "max": 600.0, "unit": "sec", "pass_val": 45.0, "fail_val": 180.0},
            {"key": "heart_rate_drop_bpm", "label": "Heart-rate drop during pulse", "op": "le", "limit": 5.0, "min": 0.0, "max": 30.0, "unit": "bpm", "pass_val": 2.1, "fail_val": 11.5},
            {"key": "crp_reduction_pct", "label": "12-week CRP inflammation drop", "op": "ge", "limit": 30.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 42.0, "fail_val": 12.0},
            {"key": "cuff_impedance_drift_pct", "label": "12-month neck-cuff drift cap", "op": "le", "limit": 15.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 7.5, "fail_val": 32.0},
        ],
        "draw_labels": ("Neck vagus cuff", "dose <= 60 sec", "Heart-rate guard", "drop <= 5 bpm", "Immune response", "CRP >= 30% cut", "Rheumatology", "outpatient implant"),
    },
    {
        "schema_version": "1.0",
        "slug": "sleep-apnea-hgns",
        "name": "SleepApnea HGNS",
        "problem": "Implanted tongue-nerve sleep-apnea stimulators lose patient adherence or hospital margins if comfort voltage wakes sleepers or surgery runs past 75 minutes.",
        "endpoint": "/api/sleep_apnea_hgns/verify",
        "port": 8381,
        "annual_price": 72000,
        "gates": [
            {"key": "ahi_reduction_pct", "label": "Breathing-pause (AHI) drop", "op": "ge", "limit": 50.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 68.0, "fail_val": 28.0},
            {"key": "comfort_voltage_v", "label": "Tongue comfort voltage cap", "op": "le", "limit": 2.5, "min": 0.2, "max": 8.0, "unit": "V", "pass_val": 1.6, "fail_val": 4.2},
            {"key": "nightly_usage_hours", "label": "Nightly patient usage floor", "op": "ge", "limit": 6.0, "min": 0.0, "max": 12.0, "unit": "hr", "pass_val": 6.8, "fail_val": 3.4},
            {"key": "or_procedure_min", "label": "Outpatient surgery time cap", "op": "le", "limit": 75.0, "min": 15.0, "max": 240.0, "unit": "min", "pass_val": 52.0, "fail_val": 118.0},
        ],
        "draw_labels": ("Tongue nerve cuff", "<= 2.5 V comfort", "Airway response", "AHI >= 50% cut", "Outpatient OR", "<= 75 min case", "Sleep surgery", "CPT Category I"),
    },
    {
        "schema_version": "1.0",
        "slug": "baro-heart-reflex",
        "name": "BaroHeart Reflex",
        "problem": "Neck-artery baroreceptor heart-failure implants risk dizziness during tuning or frequent battery replacements if blood-pressure drops or power drain go unchecked.",
        "endpoint": "/api/baro_heart_reflex/verify",
        "port": 8382,
        "annual_price": 74000,
        "gates": [
            {"key": "walk_gain_meters", "label": "6-minute walk distance gain", "op": "ge", "limit": 40.0, "min": 0.0, "max": 200.0, "unit": "m", "pass_val": 58.0, "fail_val": 14.0},
            {"key": "systolic_drop_mmhg", "label": "Titration blood-pressure drop", "op": "le", "limit": 15.0, "min": 0.0, "max": 60.0, "unit": "mmHg", "pass_val": 8.5, "fail_val": 28.0},
            {"key": "battery_longevity_mo", "label": "Implant battery life floor", "op": "ge", "limit": 60.0, "min": 6.0, "max": 144.0, "unit": "mo", "pass_val": 74.0, "fail_val": 32.0},
            {"key": "surgical_complication_pct", "label": "Carotid placement risk cap", "op": "le", "limit": 3.0, "min": 0.0, "max": 25.0, "unit": "%", "pass_val": 1.4, "fail_val": 7.8},
        ],
        "draw_labels": ("Carotid sensor", "risk <= 3%", "BP reflex guard", "drop <= 15 mmHg", "5-yr battery", ">= 60 months", "Cardiology", "heart failure care"),
    },
    {
        "schema_version": "1.0",
        "slug": "spine-muscle-restore",
        "name": "SpineMuscle Restore",
        "problem": "Lower-back nerve stimulators that rebuild weakened spine muscles fail to cut chronic pain and opioid use if leads slip off the small nerve branch or daily sessions drag too long.",
        "endpoint": "/api/spine_muscle_restore/verify",
        "port": 8383,
        "annual_price": 62000,
        "gates": [
            {"key": "back_pain_drop_pct", "label": "12-month back-pain drop floor", "op": "ge", "limit": 50.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 64.0, "fail_val": 22.0},
            {"key": "daily_session_min", "label": "Daily home training cap", "op": "le", "limit": 60.0, "min": 10.0, "max": 180.0, "unit": "min", "pass_val": 45.0, "fail_val": 110.0},
            {"key": "lead_migration_mm", "label": "12-month lead-anchor shift", "op": "le", "limit": 2.0, "min": 0.0, "max": 20.0, "unit": "mm", "pass_val": 0.7, "fail_val": 5.2},
            {"key": "opioid_reduction_pct", "label": "Opioid pill reduction floor", "op": "ge", "limit": 40.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 56.0, "fail_val": 14.0},
        ],
        "draw_labels": ("Spine nerve lead", "shift <= 2 mm", "Muscle rehab", "<= 60 min/day", "Pain & opioid", ">= 50% relief", "Spine clinic", "restorative care"),
    },
    {
        "schema_version": "1.0",
        "slug": "phantom-nerve-block",
        "name": "PhantomNerve Block",
        "problem": "High-frequency nerve-blocking implants for post-amputation limb pain risk nerve warming or muscle spasms if carrier frequency drops below 5 kHz or cuff heating crosses 1.5 C.",
        "endpoint": "/api/phantom_nerve_block/verify",
        "port": 8384,
        "annual_price": 60000,
        "gates": [
            {"key": "carrier_freq_khz", "label": "High-frequency block floor", "op": "ge", "limit": 5.0, "min": 0.5, "max": 30.0, "unit": "kHz", "pass_val": 10.0, "fail_val": 2.2},
            {"key": "relief_onset_min", "label": "Pain-flare relief onset cap", "op": "le", "limit": 30.0, "min": 1.0, "max": 180.0, "unit": "min", "pass_val": 14.0, "fail_val": 68.0},
            {"key": "cuff_warming_c", "label": "Local nerve-cuff warming cap", "op": "le", "limit": 1.5, "min": 0.0, "max": 8.0, "unit": "C", "pass_val": 0.6, "fail_val": 2.9},
            {"key": "recharge_interval_days", "label": "Wireless recharge interval", "op": "ge", "limit": 7.0, "min": 1.0, "max": 60.0, "unit": "days", "pass_val": 12.0, "fail_val": 2.5},
        ],
        "draw_labels": ("10 kHz nerve cuff", ">= 5 kHz block", "Thermal guard", "<= 1.5 C rise", "Fast onset", "<= 30 min calm", "Amputee care", "on-demand relief"),
    },
    {
        "schema_version": "1.0",
        "slug": "bioneuron-dish-qc",
        "name": "BioNeuron Dish QC",
        "problem": "Living human brain cells grown on silicon chips lose activity or die from contamination unless sterile media, active electrode yield, and sub-25 ms closed-loop timing stay locked.",
        "endpoint": "/api/bioneuron_dish_qc/verify",
        "port": 8385,
        "annual_price": 56000,
        "gates": [
            {"key": "culture_survival_days", "label": "Living neuron survival floor", "op": "ge", "limit": 90.0, "min": 1.0, "max": 365.0, "unit": "days", "pass_val": 128.0, "fail_val": 32.0},
            {"key": "active_channel_yield_pct", "label": "Active silicon contact yield", "op": "ge", "limit": 70.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 84.0, "fail_val": 42.0},
            {"key": "closed_loop_lag_ms", "label": "Stimulus-to-spike loop lag", "op": "le", "limit": 25.0, "min": 1.0, "max": 200.0, "unit": "ms", "pass_val": 12.0, "fail_val": 64.0},
            {"key": "contamination_rate_pct", "label": "Sterile media contamination cap", "op": "le", "limit": 0.5, "min": 0.0, "max": 20.0, "unit": "%", "pass_val": 0.1, "fail_val": 3.8},
        ],
        "draw_labels": ("Human neurons", ">= 90 day life", "Silicon MEA chip", ">= 70% yield", "Closed-loop assay", "lag <= 25 ms", "Drug screening", "biocompute lab"),
    },
]

WAVE5_UX: Dict[str, Dict[str, Any]] = {
    "vagus-inflam-loop": {
        "kicker": "WAVE 5 · AUTOIMMUNE VAGUS-NERVE BIOELECTRONICS",
        "cert_title": "Vagus-Nerve Immune Dosing & Cardiac Safety Sheet",
        "buyer_note": "Built for rheumatology bioelectronics teams verifying brief daily vagus pulsing without heart-rate drops.",
        "presets": [
            {"label": "Safe 45-Sec Daily Immune Pulse (Pass)", "desc": "45-second daily dose with 2.1 bpm heart-rate dip and 42% CRP reduction at 12 weeks.", "values": {"device_name": "VagusLoop-RA-Pass", "daily_pulse_sec": 45.0, "heart_rate_drop_bpm": 2.1, "crp_reduction_pct": 42.0, "cuff_impedance_drift_pct": 7.5}},
            {"label": "Over-Pulsed Bradycardia Risk (Hold)", "desc": "180-second pulse drops heart rate by 11.5 bpm while cuff impedance drifts 32%.", "values": {"device_name": "Overdose-CardiacDip", "daily_pulse_sec": 180.0, "heart_rate_drop_bpm": 11.5, "crp_reduction_pct": 12.0, "cuff_impedance_drift_pct": 32.0}},
            {"label": "60-Sec Ceiling Margin (Pass)", "desc": "Full 60-second daily dose holding under 5 bpm cardiac margin and 15% annual cuff drift.", "values": {"device_name": "VagusLoop-MaxSafe", "daily_pulse_sec": 58.0, "heart_rate_drop_bpm": 4.2, "crp_reduction_pct": 33.0, "cuff_impedance_drift_pct": 13.0}},
        ],
    },
    "sleep-apnea-hgns": {
        "kicker": "WAVE 5 · SINGLE-LEAD SLEEP APNEA NERVE IMPLANT",
        "cert_title": "Sleep-Apnea HGNS Responder & OR Margin Sheet",
        "buyer_note": "Built for sleep-surgery centers and HGNS makers tracking AHI drops, comfort voltage, and 75-minute OR efficiency.",
        "presets": [
            {"label": "Strong Responder 52-Min Case (Pass)", "desc": "68% AHI reduction at gentle 1.6 V comfort level with 6.8 hours nightly patient use.", "values": {"device_name": "HGNS-SingleLead-Pass", "ahi_reduction_pct": 68.0, "comfort_voltage_v": 1.6, "nightly_usage_hours": 6.8, "or_procedure_min": 52.0}},
            {"label": "High Voltage & Slow OR Case (Hold)", "desc": "4.2 V wakes patient, dropping nightly use to 3.4 hours while 118-minute surgery erodes margin.", "values": {"device_name": "PoorFit-HighVolt", "ahi_reduction_pct": 28.0, "comfort_voltage_v": 4.2, "nightly_usage_hours": 3.4, "or_procedure_min": 118.0}},
            {"label": "Insurer 50% AHI Floor Check (Pass)", "desc": "54% AHI drop at 2.3 V comfort ceiling completing surgery in 70 minutes.", "values": {"device_name": "HGNS-Threshold-Run", "ahi_reduction_pct": 54.0, "comfort_voltage_v": 2.3, "nightly_usage_hours": 6.2, "or_procedure_min": 70.0}},
        ],
    },
    "baro-heart-reflex": {
        "kicker": "WAVE 5 · BARORECEPTOR HEART-FAILURE MODULATION",
        "cert_title": "Carotid Baroreceptor Titration & 5-Yr Battery Sheet",
        "buyer_note": "Built for heart-failure cardiology teams verifying walk-distance gains without hypotension or early battery swaps.",
        "presets": [
            {"label": "Stable 58 m Walk Gain (Pass)", "desc": "58-meter walk gain, mild 8.5 mmHg titration dip, 74-month battery, 1.4% surgical risk.", "values": {"device_name": "BaroReflex-HF-Pass", "walk_gain_meters": 58.0, "systolic_drop_mmhg": 8.5, "battery_longevity_mo": 74.0, "surgical_complication_pct": 1.4}},
            {"label": "Hypotension & Short Battery (Hold)", "desc": "28 mmHg systolic drop risks fainting while high output cuts battery life to 32 months.", "values": {"device_name": "AggressiveTitration-Fail", "walk_gain_meters": 14.0, "systolic_drop_mmhg": 28.0, "battery_longevity_mo": 32.0, "surgical_complication_pct": 7.8}},
            {"label": "60-Month Battery Floor (Pass)", "desc": "44-meter walk gain meeting the 60-month chest-generator longevity requirement.", "values": {"device_name": "BaroReflex-5YrFloor", "walk_gain_meters": 44.0, "systolic_drop_mmhg": 13.5, "battery_longevity_mo": 62.0, "surgical_complication_pct": 2.5}},
        ],
    },
    "spine-muscle-restore": {
        "kicker": "WAVE 5 · RESTORATIVE SPINE-MUSCLE STIMULATION",
        "cert_title": "Restorative Back-Pain & Lead-Anchor Report",
        "buyer_note": "Built for spine-pain clinics tracking 12-month muscle recovery, lead stability, and opioid dose cuts.",
        "presets": [
            {"label": "12-Mo Durable Pain Cut (Pass)", "desc": "64% back-pain drop, 45-min daily home rehab, 0.7 mm lead stability, and 56% opioid reduction.", "values": {"device_name": "SpineRestore-12Mo-Pass", "back_pain_drop_pct": 64.0, "daily_session_min": 45.0, "lead_migration_mm": 0.7, "opioid_reduction_pct": 56.0}},
            {"label": "Lead Slip & Low Relief (Hold)", "desc": "5.2 mm lead migration misses the target nerve branch, dropping pain relief to 22%.", "values": {"device_name": "LeadSlip-Revision", "back_pain_drop_pct": 22.0, "daily_session_min": 110.0, "lead_migration_mm": 5.2, "opioid_reduction_pct": 14.0}},
            {"label": "Payer 50% Relief Floor (Pass)", "desc": "52% pain reduction and 43% opioid drop with 1.6 mm lead anchor stability.", "values": {"device_name": "SpineRestore-PayerFloor", "back_pain_drop_pct": 52.0, "daily_session_min": 58.0, "lead_migration_mm": 1.6, "opioid_reduction_pct": 43.0}},
        ],
    },
    "phantom-nerve-block": {
        "kicker": "WAVE 5 · HIGH-FREQUENCY AMPUTATION PAIN BLOCK",
        "cert_title": "High-Frequency Peripheral Nerve-Block Safety Sheet",
        "buyer_note": "Built for amputee pain clinics verifying 10 kHz nerve silencing with fast flare onset and safe cuff temperature.",
        "presets": [
            {"label": "10 kHz Cool Nerve Block (Pass)", "desc": "10 kHz carrier silences pain flares in 14 minutes with 0.6 C cuff warming and 12-day battery.", "values": {"device_name": "PhantomBlock-10kHz-Pass", "carrier_freq_khz": 10.0, "relief_onset_min": 14.0, "cuff_warming_c": 0.6, "recharge_interval_days": 12.0}},
            {"label": "Low-Freq Spasm & Hot Cuff (Hold)", "desc": "2.2 kHz triggers painful muscle twitches while cuff warms 2.9 C and needs charging every 2.5 days.", "values": {"device_name": "LowFreq-HotCuff", "carrier_freq_khz": 2.2, "relief_onset_min": 68.0, "cuff_warming_c": 2.9, "recharge_interval_days": 2.5}},
            {"label": "7-Day Weekly Charge Floor (Pass)", "desc": "6.5 kHz carrier delivering 26-minute flare relief with comfortable weekly wireless charging.", "values": {"device_name": "PhantomBlock-Weekly", "carrier_freq_khz": 6.5, "relief_onset_min": 26.0, "cuff_warming_c": 1.2, "recharge_interval_days": 7.5}},
        ],
    },
    "bioneuron-dish-qc": {
        "kicker": "WAVE 5 · LIVING HUMAN NEURON-ON-SILICON ASSAY",
        "cert_title": "Biological Neuron-Chip Viability & Latency Report",
        "buyer_note": "Built for neuro-pharma and biological-computing labs checking 90-day neuron survival, contact yield, and sterility.",
        "presets": [
            {"label": "128-Day Healthy Cortical Dish (Pass)", "desc": "128-day survival, 84% active silicon contacts, 12 ms closed-loop lag, and 0.1% contamination.", "values": {"device_name": "BioDish-Cortical-Lot14", "culture_survival_days": 128.0, "active_channel_yield_pct": 84.0, "closed_loop_lag_ms": 12.0, "contamination_rate_pct": 0.1}},
            {"label": "Media Contamination & Drift (Fail)", "desc": "3.8% sterility failure kills culture at Day 32 and drops active silicon yield to 42%.", "values": {"device_name": "ContamBatch-Abort", "culture_survival_days": 32.0, "active_channel_yield_pct": 42.0, "closed_loop_lag_ms": 64.0, "contamination_rate_pct": 3.8}},
            {"label": "90-Day Assay Release Floor (Pass)", "desc": "94-day survival and 73% active channel yield holding inside 22 ms closed-loop timing.", "values": {"device_name": "BioDish-90Day-Release", "culture_survival_days": 94.0, "active_channel_yield_pct": 73.0, "closed_loop_lag_ms": 22.0, "contamination_rate_pct": 0.4}},
        ],
    },
}


def main() -> None:
    created = []
    for sp in SPECS:
        slug = sp["slug"]
        scaffold_startup(sp, ROOT / "products" / slug, ROOT / "tests" / "products" / f"test_{slug}_full_suite.py")
        fig_html = _draw_25d_scene(sp)
        _create_html_shells(sp, fig_html)
        upgrade_product_index(slug, WAVE5_UX[slug])
        created.append({"slug": slug, "port": sp["port"], "endpoint": sp["endpoint"]})
    print(json.dumps({"status": "OK", "wave5_startups_created": created}, indent=2))


if __name__ == "__main__":
    main()
