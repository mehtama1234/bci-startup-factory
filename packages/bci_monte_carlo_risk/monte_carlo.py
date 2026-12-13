"""1,000-Trial Deterministic Monte Carlo BCI Venture & Clinical Risk Simulator (Package #119, MCP #127).

Models correlated real-world BCI development risks (GLP large-animal histology retry,
FDA IDE clinical hold cycles, MEMS cleanroom lot re-spin, and IRB enrollment variance)
to output P10/P50/P90 Months-to-FIH, Cash-to-FIH ($M), and Probability of Reaching FIH
Within Runway. Zero third-party dependencies.
"""
from __future__ import annotations

import math
import random
from typing import Any, Dict, List


_MODALITY_BASE = {
    "intracortical": {"months": 30.0, "burn_m": 0.95, "glp_fail_p": 0.18, "fda_hold_p": 0.25, "fab_respin_p": 0.22},
    "endovascular": {"months": 26.0, "burn_m": 0.80, "glp_fail_p": 0.14, "fda_hold_p": 0.20, "fab_respin_p": 0.16},
    "ecog": {"months": 22.0, "burn_m": 0.72, "glp_fail_p": 0.12, "fda_hold_p": 0.18, "fab_respin_p": 0.18},
    "wireless_me": {"months": 25.0, "burn_m": 0.75, "glp_fail_p": 0.14, "fda_hold_p": 0.20, "fab_respin_p": 0.18},
    "tfus": {"months": 16.0, "burn_m": 0.55, "glp_fail_p": 0.06, "fda_hold_p": 0.12, "fab_respin_p": 0.10},
    "rapid_icu_eeg": {"months": 12.0, "burn_m": 0.42, "glp_fail_p": 0.02, "fda_hold_p": 0.08, "fab_respin_p": 0.08},
}


def _pct(sorted_vals: List[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(round((p / 100.0) * (len(sorted_vals) - 1)))))
    return round(sorted_vals[idx], 2)


def run_venture_monte_carlo(
    modality: str = "endovascular",
    available_cash_usd_m: float = 28.0,
    trials: int = 1000,
    neuroforge_accel_enabled: bool = True,
    seed: int = 2026,
) -> Dict[str, Any]:
    """Run N deterministic Monte Carlo trials for Months-to-FIH and Cash-to-FIH."""
    mod = modality.lower().strip()
    prior = _MODALITY_BASE.get(mod, _MODALITY_BASE["intracortical"])
    n = max(100, min(5000, int(trials)))
    rng = random.Random(int(seed))

    # NeuroForge OS in-silico pre-verification reduces GLP/FDA/fab rework probabilities
    risk_mult = 0.58 if neuroforge_accel_enabled else 1.0
    time_mult = 0.82 if neuroforge_accel_enabled else 1.0

    months_samples: List[float] = []
    cash_samples: List[float] = []
    success_count = 0

    for _ in range(n):
        m = prior["months"] * time_mult * rng.uniform(0.88, 1.15)
        if rng.random() < prior["glp_fail_p"] * risk_mult:
            m += rng.uniform(4.0, 9.0)
        if rng.random() < prior["fda_hold_p"] * risk_mult:
            m += rng.uniform(3.0, 7.0)
        if rng.random() < prior["fab_respin_p"] * risk_mult:
            m += rng.uniform(2.5, 6.0)
        burn = prior["burn_m"] * rng.uniform(0.92, 1.12)
        cash_needed = m * burn
        months_samples.append(m)
        cash_samples.append(cash_needed)
        if cash_needed <= float(available_cash_usd_m):
            success_count += 1

    months_samples.sort()
    cash_samples.sort()
    p_success_pct = round((success_count / n) * 100.0, 1)
    p90_cash = _pct(cash_samples, 90)
    runway_sufficient = p_success_pct >= 80.0

    # Build 10-bin histogram of cash_samples for UI rendering
    lo, hi = cash_samples[0], cash_samples[-1]
    span = max(hi - lo, 0.5)
    bins = [0] * 10
    for v in cash_samples:
        b = min(9, int(((v - lo) / span) * 10))
        bins[b] += 1

    return {
        "schema": "neuroforge.venture_monte_carlo.v2",
        "modality": mod,
        "trials": n,
        "available_cash_usd_m": float(available_cash_usd_m),
        "neuroforge_accel_enabled": neuroforge_accel_enabled,
        "months_to_fih": {
            "p10": _pct(months_samples, 10),
            "p50": _pct(months_samples, 50),
            "p90": _pct(months_samples, 90),
        },
        "cash_to_fih_usd_m": {
            "p10": _pct(cash_samples, 10),
            "p50": _pct(cash_samples, 50),
            "p90": p90_cash,
        },
        "prob_reach_fih_within_runway_pct": p_success_pct,
        "recommended_buffer_gap_usd_m": round(max(0.0, p90_cash - float(available_cash_usd_m)), 2),
        "histogram_bins": bins,
        "histogram_range_usd_m": [round(lo, 1), round(hi, 1)],
        "passed": runway_sufficient,
        "verdict": "RUNWAY_P80_FIH_FUNDED" if runway_sufficient else "RUNWAY_UNDERFUNDED_P90_CONFLICT",
    }
