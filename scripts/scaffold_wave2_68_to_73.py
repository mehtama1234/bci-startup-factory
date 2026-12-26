"""Scaffold Wave 2 startups (#68-#73) end-to-end on the NeuroForge modular platform,
including bespoke 30-degree 2.5D house_drawkit drawings and Sense-to-Silicon HTML shells."""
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

SPECS: List[Dict[str, Any]] = [
    {
        "schema_version": "1.0",
        "slug": "graphene-film-qc",
        "name": "GrapheneFilm QC",
        "problem": "Ultra-thin graphene and elastic brain-surface sheets peel or lose signal in warm salty fluid if coating thickness, bend radius, or charge injection crosses safe limits.",
        "endpoint": "/api/graphene_film_qc/verify",
        "port": 8368,
        "annual_price": 62000,
        "gates": [
            {"key": "charge_injection_mc_cm2", "label": "Safe charge injection limit", "op": "le", "limit": 1.5, "min": 0.05, "max": 10.0, "unit": "mC/cm2", "pass_val": 0.85, "fail_val": 2.9},
            {"key": "soak_impedance_drift_pct", "label": "90-day warm saline drift", "op": "le", "limit": 15.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 6.2, "fail_val": 31.0},
            {"key": "min_bend_radius_mm", "label": "Cortical fold bend radius", "op": "le", "limit": 1.0, "min": 0.1, "max": 15.0, "unit": "mm", "pass_val": 0.45, "fail_val": 2.8},
            {"key": "pinhole_leak_na", "label": "Insulation pinhole leak current", "op": "le", "limit": 5.0, "min": 0.0, "max": 100.0, "unit": "nA", "pass_val": 1.2, "fail_val": 18.0},
        ],
        "draw_labels": ("Graphene contact", "<= 1.5 mC/cm2", "Saline soak guard", "drift <= 15%", "Fold flexibility", "radius <= 1 mm", "Chronic implant", "not cleared yet"),
    },
    {
        "schema_version": "1.0",
        "slug": "saint-fmri-target",
        "name": "SAINT fMRI Target",
        "problem": "Five-day accelerated magnetic depression treatment fails to relieve symptoms or causes scalp pain if functional MRI targeting misses the mood circuit by more than 4 millimeters.",
        "endpoint": "/api/saint_fmri_target/verify",
        "port": 8369,
        "annual_price": 56000,
        "gates": [
            {"key": "target_error_mm", "label": "MRI coil-to-target error", "op": "le", "limit": 4.0, "min": 0.0, "max": 25.0, "unit": "mm", "pass_val": 1.8, "fail_val": 8.5},
            {"key": "inter_session_break_min", "label": "Break between daily sessions", "op": "ge", "limit": 50.0, "min": 5.0, "max": 180.0, "unit": "min", "pass_val": 50.0, "fail_val": 20.0},
            {"key": "motor_threshold_pct", "label": "Pulse intensity cap (% MT)", "op": "le", "limit": 90.0, "min": 30.0, "max": 140.0, "unit": "%MT", "pass_val": 90.0, "fail_val": 115.0},
            {"key": "daily_pulses_count", "label": "Daily magnetic pulse cap", "op": "le", "limit": 18000.0, "min": 600.0, "max": 40000.0, "unit": "pulses", "pass_val": 18000.0, "fail_val": 26000.0},
        ],
        "draw_labels": ("Brain fMRI map", "error <= 4 mm", "5-day pulse guard", "<= 18,000/day", "50-min rest lock", "safe spacing", "Outpatient clinic", "not cleared yet"),
    },
    {
        "schema_version": "1.0",
        "slug": "cortivision-phosphene",
        "name": "CortiVision Guard",
        "problem": "Visual cortex implants that draw light spots directly in the brain risk triggering seizures if too many contacts fire simultaneously or charge per pulse crosses safe tissue limits.",
        "endpoint": "/api/cortivision_phosphene/verify",
        "port": 8370,
        "annual_price": 74000,
        "gates": [
            {"key": "charge_density_uc_cm2", "label": "Charge density per pulse", "op": "le", "limit": 30.0, "min": 1.0, "max": 150.0, "unit": "uC/cm2", "pass_val": 16.0, "fail_val": 58.0},
            {"key": "active_contacts_simultaneous", "label": "Simultaneous firing contacts", "op": "le", "limit": 16.0, "min": 1.0, "max": 256.0, "unit": "ch", "pass_val": 10.0, "fail_val": 42.0},
            {"key": "afterdischarge_risk_pct", "label": "Seizure after-discharge risk", "op": "le", "limit": 1.0, "min": 0.0, "max": 30.0, "unit": "%", "pass_val": 0.3, "fail_val": 5.4},
            {"key": "phosphene_refresh_hz", "label": "Visual frame refresh floor", "op": "ge", "limit": 15.0, "min": 1.0, "max": 120.0, "unit": "Hz", "pass_val": 24.0, "fail_val": 6.0},
        ],
        "draw_labels": ("Camera glasses", ">= 15 Hz frame", "Phosphene limiter", "<= 16 ch at once", "Tissue charge cap", "<= 30 uC/cm2", "Blindness trial", "not cleared yet"),
    },
    {
        "schema_version": "1.0",
        "slug": "pelvic-nerve-loop",
        "name": "PelvicNerve Loop",
        "problem": "Battery-free bladder nerve implants lose relief or warm deep pelvic tissue if wireless power coupling drops or stimulation fires continuously without sensing bladder pressure.",
        "endpoint": "/api/pelvic_nerve_loop/verify",
        "port": 8371,
        "annual_price": 52000,
        "gates": [
            {"key": "wireless_power_eff_pct", "label": "Mid-field wireless efficiency", "op": "ge", "limit": 20.0, "min": 1.0, "max": 95.0, "unit": "%", "pass_val": 32.0, "fail_val": 8.0},
            {"key": "pelvic_temp_rise_c", "label": "Local tissue warming cap", "op": "le", "limit": 1.5, "min": 0.0, "max": 8.0, "unit": "C", "pass_val": 0.6, "fail_val": 2.8},
            {"key": "stim_duty_cycle_pct", "label": "Closed-loop nerve duty cap", "op": "le", "limit": 25.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 14.0, "fail_val": 52.0},
            {"key": "lead_migration_mm", "label": "12-month lead shift cap", "op": "le", "limit": 2.0, "min": 0.0, "max": 20.0, "unit": "mm", "pass_val": 0.8, "fail_val": 5.5},
        ],
        "draw_labels": ("External power pad", ">= 20% link", "Closed-loop nerve", "duty <= 25%", "Thermal monitor", "<= 1.5 C rise", "Urology clinic", "not cleared yet"),
    },
    {
        "schema_version": "1.0",
        "slug": "tonal-speech-bci",
        "name": "TonalSpeech BCI",
        "problem": "Brain-to-speech decoders built for English fail in Mandarin and other tonal languages when pitch-tone errors scramble word meanings or streaming audio lags past 120 milliseconds.",
        "endpoint": "/api/tonal_speech_bci/verify",
        "port": 8372,
        "annual_price": 64000,
        "gates": [
            {"key": "tone_accuracy_pct", "label": "Four-tone classification floor", "op": "ge", "limit": 88.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 93.4, "fail_val": 69.0},
            {"key": "syllable_error_rate_pct", "label": "Syllable error ceiling", "op": "le", "limit": 15.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 9.2, "fail_val": 28.5},
            {"key": "audio_stream_lag_ms", "label": "Streaming speech delay cap", "op": "le", "limit": 120.0, "min": 5.0, "max": 600.0, "unit": "ms", "pass_val": 72.0, "fail_val": 210.0},
            {"key": "cross_day_retention_pct", "label": "Day-7 tone retention floor", "op": "ge", "limit": 85.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 91.0, "fail_val": 64.0},
        ],
        "draw_labels": ("Speech cortex grid", "lag <= 120 ms", "Pitch-tone decoder", ">= 88% tones", "Day-7 drift check", ">= 85% kept", "Speech trial", "not cleared yet"),
    },
    {
        "schema_version": "1.0",
        "slug": "optical-helmet-snr",
        "name": "OpticalHelmet SNR",
        "problem": "Wearable laser brain helmets lose deep cortex signal across thick dark hair or scalp blood-pulse surges unless photon timing rejects shallow reflections cleanly.",
        "endpoint": "/api/optical_helmet_snr/verify",
        "port": 8373,
        "annual_price": 58000,
        "gates": [
            {"key": "late_photon_snr_db", "label": "Deep-brain late-photon SNR", "op": "ge", "limit": 12.0, "min": 0.0, "max": 50.0, "unit": "dB", "pass_val": 17.5, "fail_val": 6.2},
            {"key": "scalp_rejection_pct", "label": "Shallow scalp-pulse rejection", "op": "ge", "limit": 85.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 92.0, "fail_val": 58.0},
            {"key": "laser_skin_mw_cm2", "label": "ANSI laser skin safety cap", "op": "le", "limit": 200.0, "min": 1.0, "max": 600.0, "unit": "mW/cm2", "pass_val": 110.0, "fail_val": 320.0},
            {"key": "dark_hair_loss_db", "label": "Dark-hair signal loss cap", "op": "le", "limit": 6.0, "min": 0.0, "max": 30.0, "unit": "dB", "pass_val": 3.4, "fail_val": 12.5},
        ],
        "draw_labels": ("Picosecond laser", "<= 200 mW/cm2", "Time-gate filter", ">= 85% scalp cut", "Dark-hair check", "loss <= 6 dB", "Clinic rollout", "not cleared yet"),
    },
]


def main() -> None:
    created = []
    for sp in SPECS:
        slug = sp["slug"]
        scaffold_startup(sp, ROOT / "products" / slug, ROOT / "tests" / "products" / f"test_{slug}_full_suite.py")
        fig_html = _draw_25d_scene(sp)
        _create_html_shells(sp, fig_html)
        created.append({"slug": slug, "port": sp["port"], "endpoint": sp["endpoint"]})
    print(json.dumps({"status": "OK", "wave2_startups_created": created}, indent=2))


if __name__ == "__main__":
    main()
