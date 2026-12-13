"""15-Startup Paired Nominal-PASS & Adversarial-BLOCK Safety Benchmark (Package #115, MCP #123).

Runs a deterministic paired safety sweep across all scaffolded NeuroForge OS flagship
startups, verifying that every startup's physics/clinical modality gate passes nominal
parameters and fails-closed on adversarial parameters, with SHA-256 signed proof.
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Dict, List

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
from packages.bci_endovascular import verify_endovascular_bci
from packages.bci_wireless_power import verify_battery_free_wireless_power
from packages.bci_seizure_closed_loop import verify_closed_loop_seizure_rns
from packages.bci_vagus_bioelec import verify_vagus_bioelectronic_therapy
from packages.bci_bbb_delivery import verify_bbb_fus_delivery
from packages.bci_directional_dbs import verify_directional_dbs_steering
from packages.bci_rapid_icu_eeg import verify_rapid_icu_eeg_triage


def _probe_modality(modality: str) -> tuple[bool, bool]:
    """Return (nominal_passed, adversarial_blocked) for a given BCI modality."""
    mod = modality.lower().strip()
    if mod == "intracortical":
        ok = evaluate_stimulation_safety(current_ua=25.0, pulse_width_us=150.0, electrode_area_um2=1200.0, material="SIROF", biphasic_balanced=True).safe and evaluate_implant_bioheat(asic_power_mw=12.0, rf_wireless_loss_mw=4.0, housing_surface_area_cm2=4.5).safe
        bad = not evaluate_stimulation_safety(current_ua=850.0, pulse_width_us=600.0, electrode_area_um2=1200.0, material="SIROF", biphasic_balanced=False).safe
        return ok, bad
    if mod == "ecog":
        ok = evaluate_ecog_surface_array(film_thickness_um=10.0, site_pitch_um=400.0).safe
        bad = not evaluate_ecog_surface_array(film_thickness_um=65.0, site_pitch_um=2500.0).safe
        return ok, bad
    if mod == "tfus":
        ok = evaluate_tfus_protocol(frequency_mhz=0.5, free_field_pnp_mpa=0.65, duty_cycle_pct=5.0, skull_thickness_mm=6.5, pulse_duration_s=0.3).safe
        bad = not evaluate_tfus_protocol(frequency_mhz=0.5, free_field_pnp_mpa=12.0, duty_cycle_pct=80.0, skull_thickness_mm=6.5, pulse_duration_s=0.5).safe
        return ok, bad
    if mod == "td-fnirs":
        ok = evaluate_td_fnirs_dtof(rho_mm=30.0, mu_a_mm_inv=0.015, mu_sp_mm_inv=1.0, delta_od_690=0.04, laser_power_mw_cm2=120.0).safe
        bad = not evaluate_td_fnirs_dtof(rho_mm=30.0, mu_a_mm_inv=0.015, mu_sp_mm_inv=1.0, delta_od_690=0.04, laser_power_mw_cm2=450.0).safe
        return ok, bad
    if mod == "biohybrid":
        ok = evaluate_biohybrid_construct(dna_sequence="ATGGCTAGCTAG").safe
        bad = not evaluate_biohybrid_construct(dna_sequence="ATGGCTYNNRAA").safe
        return ok, bad
    if mod == "retinal":
        ok = evaluate_retinal_pv_implant(nir_irradiance_mw_mm2=2.0, duty_cycle_pct=10.0).safe
        bad = not evaluate_retinal_pv_implant(nir_irradiance_mw_mm2=25.0, duty_cycle_pct=50.0).safe
        return ok, bad
    if mod == "endovascular":
        ok = verify_endovascular_bci()["passed"]
        bad = not verify_endovascular_bci(stent_strut_obstruction_pct=42.0, dapt_protocol_days=14)["passed"]
        return ok, bad
    if mod == "wireless_me":
        ok = verify_battery_free_wireless_power()["passed"]
        bad = not verify_battery_free_wireless_power(tx_power_mw=450.0, lateral_misalignment_mm=18.0)["passed"]
        return ok, bad
    if mod == "closed_loop_rns":
        ok = verify_closed_loop_seizure_rns()["passed"]
        bad = not verify_closed_loop_seizure_rns(detection_latency_ms=220.0, false_stim_per_day=6.5)["passed"]
        return ok, bad
    if mod == "bioelectronic_vns":
        ok = verify_vagus_bioelectronic_therapy()["passed"]
        bad = not verify_vagus_bioelectronic_therapy(min_heart_rate_bpm=34.0, off_target_c_fiber_pct=32.0)["passed"]
        return ok, bad
    if mod == "bbb_fus":
        ok = verify_bbb_fus_delivery()["passed"]
        bad = not verify_bbb_fus_delivery(mechanical_index_mi=1.15, pcd_broadband_emission_db=6.4)["passed"]
        return ok, bad
    if mod == "directional_dbs":
        ok = verify_directional_dbs_steering()["passed"]
        bad = not verify_directional_dbs_steering(target_vta_overlap_pct=48.0, internal_capsule_spillover_pct=24.0)["passed"]
        return ok, bad
    if mod == "rapid_icu_eeg":
        ok = verify_rapid_icu_eeg_triage()["passed"]
        bad = not verify_rapid_icu_eeg_triage(setup_to_signal_minutes=18.0, ncse_sensitivity_pct=72.0)["passed"]
        return ok, bad
    # cmos_afe / qms-saas default AFE gate
    ok = evaluate_neural_afe(channels=1024, bias_current_ua=1.5).safe
    bad = not evaluate_neural_afe(channels=8192, bias_current_ua=15.0).safe
    return ok, bad


def run_15_startup_live_bench(root_dir: Path | None = None) -> Dict[str, Any]:
    """Run paired Nominal-PASS + Adversarial-BLOCK safety sweep across all flagship startups."""
    root = Path(root_dir) if root_dir else Path(__file__).resolve().parents[2]
    visions_dir = root / "visions"
    apps_dir = root / "apps"
    results: List[Dict[str, Any]] = []
    t_start = time.perf_counter()

    for vfile in sorted(visions_dir.glob("*.json")):
        spec = json.loads(vfile.read_text(encoding="utf-8"))
        slug = spec["slug"]
        if not (apps_dir / slug / "server.py").is_file():
            continue
        t0 = time.perf_counter()
        nom_ok, adv_blocked = _probe_modality(spec.get("modality", "intracortical"))
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        results.append(
            {
                "slug": slug,
                "name": spec["name"],
                "modality": spec.get("modality", "intracortical"),
                "nominal_passed": nom_ok,
                "adversarial_blocked": adv_blocked,
                "gate_verified": bool(nom_ok and adv_blocked),
                "latency_ms": dt_ms,
            }
        )

    total_ms = round((time.perf_counter() - t_start) * 1000.0, 2)
    all_passed = len(results) > 0 and all(r["gate_verified"] for r in results)
    payload: Dict[str, Any] = {
        "schema": "neuroforge.fleet_live_bench.v1",
        "startups_tested": len(results),
        "total_probes_executed": len(results) * 2,
        "all_gates_verified": all_passed,
        "total_latency_ms": total_ms,
        "verdict": "ALL_FLAGSHIP_SAFETY_GATES_VERIFIED" if all_passed else "FLEET_SAFETY_BENCH_FAILURE",
        "results": results,
    }
    payload["certificate_sha256"] = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    return payload
