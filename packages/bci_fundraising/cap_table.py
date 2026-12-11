"""BCI Venture Fundraising, Milestone Step-Up & Founder Dilution Simulator (zero dependencies).

Compares Traditional Build-from-Scratch vs. NeuroForge OS Capital-Efficient fundraising
across Seed -> Series A (IDE/EFS) -> Series B (Pivotal) -> Series C (Commercial),
quantifying founder ownership retention (%) and total capital saved.
"""
from __future__ import annotations

from typing import Any, Dict, List

from packages.bci_economics import model_bci_unit_economics


def _simulate_rounds(rounds: List[Dict[str, Any]]) -> Dict[str, Any]:
    founder_pct = 100.0
    total_raised_m = 0.0
    schedule: List[Dict[str, Any]] = []
    for r in rounds:
        raise_m = float(r["raise_m"])
        pre_m = float(r["pre_money_m"])
        post_m = pre_m + raise_m
        dilution_pct = 100.0 * (raise_m / max(post_m, 0.1))
        founder_pct = founder_pct * (1.0 - raise_m / max(post_m, 0.1))
        total_raised_m += raise_m
        schedule.append(
            {
                "stage": r["stage"],
                "milestone_trigger": r["milestone"],
                "raise_m": round(raise_m, 2),
                "pre_money_m": round(pre_m, 2),
                "post_money_m": round(post_m, 2),
                "round_dilution_pct": round(dilution_pct, 1),
                "founder_ownership_after_pct": round(founder_pct, 1),
            }
        )
    return {
        "total_capital_raised_m": round(total_raised_m, 2),
        "final_founder_ownership_pct": round(founder_pct, 1),
        "rounds": schedule,
    }


def model_bci_venture_fundraising(modality: str = "intracortical") -> Dict[str, Any]:
    """Compare scratch vs. NeuroForge OS fundraising rounds and founder equity retention."""
    mod = modality.strip().lower()
    econ = model_bci_unit_economics(mod)
    scratch_fih_m = econ["neuroforge_acceleration"]["scratch_cost_to_fih_m"]
    nf_fih_m = econ["neuroforge_acceleration"]["neuroforge_cost_to_fih_m"]

    scratch_path = _simulate_rounds(
        [
            {"stage": "Seed", "milestone": "Benchtop prototype & initial QMS", "raise_m": round(scratch_fih_m * 0.35, 1), "pre_money_m": round(scratch_fih_m * 0.8, 1)},
            {"stage": "Series A", "milestone": "FDA 21 CFR 812 IDE & First-in-Human EFS", "raise_m": round(scratch_fih_m * 0.85, 1), "pre_money_m": round(scratch_fih_m * 2.2, 1)},
            {"stage": "Series B", "milestone": "Multi-center Pivotal Trial", "raise_m": round(scratch_fih_m * 1.6, 1), "pre_money_m": round(scratch_fih_m * 5.0, 1)},
            {"stage": "Series C", "milestone": "PMA / 510(k) Commercial Scale", "raise_m": round(scratch_fih_m * 2.0, 1), "pre_money_m": round(scratch_fih_m * 11.0, 1)},
        ]
    )

    neuroforge_path = _simulate_rounds(
        [
            {"stage": "Seed", "milestone": "Pareto-verified physics + Q-Sub/DHF + 14-Doc Data Room", "raise_m": round(nf_fih_m * 0.30, 1), "pre_money_m": round(scratch_fih_m * 1.1, 1)},
            {"stage": "Series A", "milestone": "Accelerated IDE & EFS (6-12 mos faster)", "raise_m": round(nf_fih_m * 0.75, 1), "pre_money_m": round(scratch_fih_m * 2.8, 1)},
            {"stage": "Series B", "milestone": "Pivotal Trial + DP-FedAvg Multi-Site NFM", "raise_m": round(nf_fih_m * 1.4, 1), "pre_money_m": round(scratch_fih_m * 6.2, 1)},
            {"stage": "Series C", "milestone": "Global Commercial Launch (FDA + EU MDR)", "raise_m": round(nf_fih_m * 1.8, 1), "pre_money_m": round(scratch_fih_m * 13.0, 1)},
        ]
    )

    equity_preserved_pts = round(
        neuroforge_path["final_founder_ownership_pct"] - scratch_path["final_founder_ownership_pct"], 1
    )
    capital_saved_total_m = round(
        scratch_path["total_capital_raised_m"] - neuroforge_path["total_capital_raised_m"], 2
    )

    return {
        "modality": mod,
        "evidence_tier": "in-silico illustrative BCI venture financing model (not financial or legal advice)",
        "founder_equity_preserved_pct_pts": equity_preserved_pts,
        "total_capital_efficiency_saved_m": capital_saved_total_m,
        "traditional_scratch_path": scratch_path,
        "neuroforge_accelerated_path": neuroforge_path,
    }
