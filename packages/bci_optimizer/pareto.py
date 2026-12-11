"""Autonomous Safety-Constrained BCI Hardware-Algorithm Co-Design Optimizer (zero dependencies).

Inspired by SDL-OS's governed closed-loop optimizer (`sdl domain optimize --rounds N`):
explores N candidate hardware/stimulation/acoustic/optical designs per modality,
hard-rejects every candidate that violates fail-closed biophysical safety gates, and
extracts the non-dominated Pareto frontier maximizing performance vs. safety margin.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List

from packages.bci_physics import (
    evaluate_ecog_surface_array,
    evaluate_neural_afe,
    evaluate_retinal_pv_implant,
    evaluate_stimulation_safety,
    evaluate_td_fnirs_dtof,
    evaluate_tfus_protocol,
)


def _halton(index: int, base: int) -> float:
    """Deterministic low-discrepancy Halton quasi-random sequence in (0, 1)."""
    f = 1.0
    r = 0.0
    i = index
    while i > 0:
        f /= base
        r += f * (i % base)
        i //= base
    return r


def _is_pareto_dominated(cand: Dict[str, Any], others: List[Dict[str, Any]]) -> bool:
    for o in others:
        if o is cand:
            continue
        if (
            o["performance_score"] >= cand["performance_score"]
            and o["safety_margin_score"] >= cand["safety_margin_score"]
            and (
                o["performance_score"] > cand["performance_score"]
                or o["safety_margin_score"] > cand["safety_margin_score"]
            )
        ):
            return True
    return False


def optimize_bci_design_pareto(modality: str, rounds: int = 36) -> Dict[str, Any]:
    """Run N-round safety-constrained co-design optimization and return the Pareto frontier."""
    mod = modality.strip().lower()
    n_rounds = max(12, min(int(rounds), 120))
    evaluated: List[Dict[str, Any]] = []
    safe_candidates: List[Dict[str, Any]] = []
    rejected_count = 0

    for idx in range(1, n_rounds + 1):
        u1 = _halton(idx, 2)
        u2 = _halton(idx, 3)
        u3 = _halton(idx, 5)

        if mod == "tfus":
            freq = round(0.25 + 0.75 * u1, 3)
            pnp = round(0.4 + 2.2 * u2, 3)
            duty = round(2.0 + 25.0 * u3, 2)
            res = evaluate_tfus_protocol(freq, pnp, duty, skull_thickness_mm=6.5)
            # Performance: derated focal pressure * sqrt(freq) (higher spatial focus + stronger target engagement)
            perf = round(res.derated_pnp_mpa * math.sqrt(freq) * 100.0, 2)
            margin = round(min(1.0 - res.mechanical_index / 1.9, 1.0 - res.ispta_mw_cm2 / 720.0) * 100.0, 2)
            params = {"frequency_mhz": freq, "free_field_pnp_mpa": pnp, "duty_cycle_pct": duty}
            safe, reasons = res.safe, res.reasons

        elif mod == "td-fnirs":
            rho = round(15.0 + 30.0 * u1, 2)
            laser = round(40.0 + 220.0 * u2, 1)
            res = evaluate_td_fnirs_dtof(rho_mm=rho, laser_power_mw_cm2=laser)
            # Performance: cortical depth (m1) * log photon count proxy
            perf = round(res.m1_mean_tof_ns * 45.0 + min(laser / 4.0, 40.0), 2)
            margin = round((1.0 - laser / 200.0) * 100.0, 2)
            params = {"rho_mm": rho, "laser_power_mw_cm2": laser}
            safe, reasons = res.safe, res.reasons

        elif mod == "ecog":
            thick = round(5.0 + 28.0 * u1, 2)
            diam = round(25.0 + 85.0 * u2, 1)
            pitch = round(200.0 + 1100.0 * u3, 1)
            res = evaluate_ecog_surface_array(thick, diam, pitch)
            # Performance: spatial density (1000 / pitch) * conformability (25 / thick)
            perf = round((1000.0 / pitch) * 35.0 + (25.0 / thick) * 15.0, 2)
            margin = round(min(1.0 - thick / 25.0, 1.0 - res.estimated_impedance_kohm / 150.0) * 100.0, 2)
            params = {"film_thickness_um": thick, "electrode_diameter_um": diam, "site_pitch_um": pitch}
            safe, reasons = res.safe, res.reasons

        elif mod == "retinal":
            irr = round(1.5 + 14.0 * u1, 2)
            duty = round(5.0 + 35.0 * u2, 1)
            pitch = round(50.0 + 100.0 * u3, 1)
            res = evaluate_retinal_pv_implant(irr, duty, pulse_width_ms=4.0, pixel_pitch_um=pitch)
            # Performance: photocurrent & acuity resolution (smaller pitch = higher visual acuity)
            perf = round(res.photocurrent_ua * 18.0 + (150.0 / pitch) * 20.0, 2)
            margin = round(min(1.0 - res.avg_retinal_irradiance_mw_mm2 / 2.0, 1.0 - res.shannon_k / 1.85) * 100.0, 2)
            params = {"nir_irradiance_mw_mm2": irr, "duty_cycle_pct": duty, "pixel_pitch_um": pitch}
            safe, reasons = res.safe, res.reasons

        else:
            # Intracortical / CMOS AFE co-design: maximize channels / noise SNR while staying <2.0 C & Shannon k<=1.85
            channels = int(256 + round(2048 * u1))
            bias_ua = round(0.8 + 4.0 * u2, 2)
            stim_ua = round(10.0 + 90.0 * u3, 1)
            afe = evaluate_neural_afe(channels=channels, bias_current_ua=bias_ua)
            stim = evaluate_stimulation_safety(stim_ua, 200.0, 1200.0, material="SIROF", biphasic_balanced=True)
            perf = round((channels / 25.0) + (5.0 / max(afe.input_referred_noise_uv_rms, 0.5)) * 18.0, 2)
            margin = round(min(1.0 - afe.steady_state_delta_t_c / 2.0, 1.0 - stim.shannon_k / 1.85) * 100.0, 2)
            params = {"channels": channels, "bias_current_ua": bias_ua, "current_ua": stim_ua}
            safe = afe.safe and stim.safe
            reasons = afe.reasons + stim.reasons

        record = {
            "round": idx,
            "safe": safe,
            "performance_score": perf,
            "safety_margin_score": margin,
            "params": params,
            "reasons": reasons,
        }
        evaluated.append(record)
        if safe:
            safe_candidates.append(record)
        else:
            rejected_count += 1

    pareto = [c for c in safe_candidates if not _is_pareto_dominated(c, safe_candidates)]
    pareto.sort(key=lambda x: x["performance_score"], reverse=True)

    # Best balanced design maximizes geometric-like blend of performance and positive safety margin
    best_design = max(
        pareto or safe_candidates,
        key=lambda x: x["performance_score"] * (1.0 + max(0.0, x["safety_margin_score"]) / 100.0),
    ) if (pareto or safe_candidates) else None

    return {
        "modality": mod,
        "evidence_tier": "in-silico safety-constrained Halton quasi-random Pareto co-design optimizer",
        "rounds_evaluated": n_rounds,
        "safe_candidates_count": len(safe_candidates),
        "rejected_unsafe_count": rejected_count,
        "pareto_frontier_count": len(pareto),
        "best_balanced_design": best_design,
        "pareto_frontier": pareto,
        "all_evaluated": evaluated,
    }
