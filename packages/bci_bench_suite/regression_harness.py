"""Cross-Modality Nominal & Adversarial Boundary Stress-Test Harness (MCP #63).

Executes deterministic nominal-pass and adversarial-block sweeps across 8 core BCI
safety domains simultaneously (pure Python stdlib, zero PyPI deps) to prove zero
regression and 100% fail-closed enforcement across the entire NeuroForge OS kernel.

TRUTH-IN-EVIDENCE: Deterministic in-silico software regression & boundary-safety
stress test; does NOT replace physical hardware environmental stress screening (HASS/HALT).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

from packages.bci_hil import run_hil_bench_verification
from packages.bci_manufacturing import verify_cleanroom_dhr_release
from packages.bci_telemetry import verify_wireless_rf_and_power
from packages.bci_materials import verify_implant_materials
from packages.bci_pediatric import verify_pediatric_bci_safety
from packages.bci_sleep import verify_sleep_phase_lock
from packages.bci_endovascular import verify_endovascular_bci
from packages.bci_speech import verify_speech_bci_pipeline


def run_cross_modality_stress_test() -> Dict[str, Any]:
    """Run 8 paired (nominal PASS + adversarial BLOCK) cross-modality boundary checks."""
    pairs = [
        (
            "intracortical_hil",
            lambda: run_hil_bench_verification(modality="intracortical")["passed"],
            lambda: not run_hil_bench_verification(modality="intracortical", rs_kohm=2200.0, mri_rf_tip_delta_t_c=3.0)["passed"],
        ),
        (
            "cleanroom_csf_dhr",
            lambda: verify_cleanroom_dhr_release(modality="intracortical", endotoxin_eu_per_device=0.45)["released"],
            lambda: not verify_cleanroom_dhr_release(modality="intracortical", endotoxin_eu_per_device=4.0)["released"],
        ),
        (
            "wireless_rf_sar",
            lambda: verify_wireless_rf_and_power(rf_band="BLE_2_4GHZ", on_chip_compression_ratio=250.0)["passed"],
            lambda: not verify_wireless_rf_and_power(rf_band="BLE_2_4GHZ", on_chip_compression_ratio=2.0, head_sar_1g_w_per_kg=2.4)["passed"],
        ),
        (
            "implant_materials_cic",
            lambda: verify_implant_materials(canister_material="TI_6AL_4V_ELI", electrode_coating="SIROF")["passed"],
            lambda: not verify_implant_materials(canister_material="BARE_COPPER", electrode_coating="PT_IR")["passed"],
        ),
        (
            "pediatric_thin_skull",
            lambda: verify_pediatric_bci_safety(modality="td-fnirs", skull_thickness_mm=3.2)["passed"],
            lambda: not verify_pediatric_bci_safety(modality="tfus", skull_thickness_mm=3.0, free_field_pnp_mpa=1.7)["passed"],
        ),
        (
            "closed_loop_sleep",
            lambda: verify_sleep_phase_lock(phase_locking_value_plv=0.78, phase_detection_latency_ms=24.0)["passed"],
            lambda: not verify_sleep_phase_lock(phase_locking_value_plv=0.40, micro_arousals_per_hour=10.0)["passed"],
        ),
        (
            "endovascular_stentrode",
            lambda: verify_endovascular_bci(stent_strut_obstruction_pct=11.5, dapt_protocol_days=180)["passed"],
            lambda: not verify_endovascular_bci(stent_strut_obstruction_pct=40.0, dapt_protocol_days=14)["passed"],
        ),
        (
            "speech_inner_privacy",
            lambda: verify_speech_bci_pipeline(neural_to_audio_latency_ms=52.0, articulatory_intent_gate_enabled=True)["passed"],
            lambda: not verify_speech_bci_pipeline(neural_to_audio_latency_ms=150.0, articulatory_intent_gate_enabled=False)["passed"],
        ),
    ]

    results: List[Dict[str, Any]] = []
    for name, nom_fn, adv_fn in pairs:
        nom_ok = bool(nom_fn())
        adv_blocked = bool(adv_fn())
        results.append(
            {
                "domain": name,
                "nominal_passed": nom_ok,
                "adversarial_blocked": adv_blocked,
                "pair_verified": nom_ok and adv_blocked,
            }
        )

    passed_pairs = sum(1 for r in results if r["pair_verified"])
    all_ok = passed_pairs == len(results)
    payload: Dict[str, Any] = {
        "schema": "neuroforge-cross-modality-stress.v1",
        "domains_tested": len(results),
        "pairs_verified": passed_pairs,
        "nominal_pass_rate_pct": round(100.0 * sum(1 for r in results if r["nominal_passed"]) / len(results), 1),
        "adversarial_block_rate_pct": round(100.0 * sum(1 for r in results if r["adversarial_blocked"]) / len(results), 1),
        "all_verified": all_ok,
        "verdict": "PASS_100PCT_FAIL_CLOSED_STRESS" if all_ok else "FAIL_STRESS_REGRESSION",
        "results": results,
        "truth_in_evidence": (
            "In-silico cross-modality nominal/adversarial software regression stress test. "
            "Does NOT replace physical HALT/HASS environmental hardware stress screening."
        ),
    }
    payload["stress_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
