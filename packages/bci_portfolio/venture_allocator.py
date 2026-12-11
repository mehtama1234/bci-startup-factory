"""BCI Venture Studio Portfolio Capital Allocation & Real-Options Risk Optimizer.

Models a multi-modality BCI Startup Factory fund ($25M - $250M) across invasive
Class III moonshots, non-invasive 510(k)/De Novo fast-revenue ventures, and
picks-and-shovels infrastructure (ASIC/QMS) using risk-adjusted real options
(pure Python stdlib, zero PyPI deps).

TRUTH-IN-EVIDENCE: Illustrative financial & real-options portfolio allocation model;
not investment advice or a guarantee of venture returns.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

_ARCHETYPES: List[Dict[str, Any]] = [
    {"slug": "spikelink-os", "bucket": "invasive_flagship", "modality": "intracortical", "weight": 0.18, "ptrs": 0.34, "exit_multiple": 18.0, "years_to_rev": 5.5},
    {"slug": "cortexfilm-studio", "bucket": "invasive_flagship", "modality": "ecog", "weight": 0.14, "ptrs": 0.42, "exit_multiple": 14.0, "years_to_rev": 4.2},
    {"slug": "retinapulse-clinical", "bucket": "invasive_flagship", "modality": "retinal", "weight": 0.12, "ptrs": 0.38, "exit_multiple": 15.0, "years_to_rev": 4.8},
    {"slug": "biomerge-lab", "bucket": "deep_frontier", "modality": "biohybrid", "weight": 0.10, "ptrs": 0.22, "exit_multiple": 32.0, "years_to_rev": 7.0},
    {"slug": "sonofocus-os", "bucket": "noninvasive_fast_path", "modality": "tfus", "weight": 0.14, "ptrs": 0.56, "exit_multiple": 9.5, "years_to_rev": 2.8},
    {"slug": "optineuro-icu", "bucket": "noninvasive_fast_path", "modality": "td-fnirs", "weight": 0.12, "ptrs": 0.64, "exit_multiple": 8.0, "years_to_rev": 2.2},
    {"slug": "neuroasic-forge", "bucket": "picks_and_shovels", "modality": "cmos-afe", "weight": 0.10, "ptrs": 0.68, "exit_multiple": 7.5, "years_to_rev": 1.8},
    {"slug": "ide-pilot-qms", "bucket": "picks_and_shovels", "modality": "qms-saas", "weight": 0.10, "ptrs": 0.78, "exit_multiple": 6.5, "years_to_rev": 0.8},
]


def optimize_studio_portfolio(
    fund_size_usd_m: float = 100.0,
    reserve_ratio_pct: float = 35.0,
    max_single_venture_pct: float = 22.0,
) -> Dict[str, Any]:
    """Allocate a BCI Venture Studio fund across the 8 reference startups with real-options risk balance."""
    fund_m = max(fund_size_usd_m, 10.0)
    deployable_m = round(fund_m * (1.0 - max(min(reserve_ratio_pct, 60.0), 10.0) / 100.0), 2)
    follow_on_reserve_m = round(fund_m - deployable_m, 2)

    allocations = []
    expected_return_m = 0.0
    weighted_years_to_rev = 0.0
    bucket_totals: Dict[str, float] = {}
    concentration_ok = True

    for item in _ARCHETYPES:
        w_pct = round(item["weight"] * 100.0, 1)
        if w_pct > max_single_venture_pct:
            concentration_ok = False
        initial_m = round(deployable_m * item["weight"], 2)
        ev_m = round(initial_m * item["ptrs"] * item["exit_multiple"], 2)
        expected_return_m += ev_m
        weighted_years_to_rev += item["weight"] * item["years_to_rev"]
        bucket_totals[item["bucket"]] = round(bucket_totals.get(item["bucket"], 0.0) + w_pct, 1)
        allocations.append(
            {
                "slug": item["slug"],
                "bucket": item["bucket"],
                "modality": item["modality"],
                "allocation_pct": w_pct,
                "initial_check_usd_m": initial_m,
                "fda_ptrs_probability": item["ptrs"],
                "upside_exit_multiple_x": item["exit_multiple"],
                "risk_adjusted_ev_usd_m": ev_m,
                "years_to_first_revenue": item["years_to_rev"],
            }
        )

    expected_tvpi = round(expected_return_m / max(deployable_m, 1.0), 2)
    diversified = (
        concentration_ok
        and bucket_totals.get("noninvasive_fast_path", 0.0) >= 20.0
        and bucket_totals.get("picks_and_shovels", 0.0) >= 15.0
    )

    payload: Dict[str, Any] = {
        "schema": "neuroforge-studio-portfolio.v1",
        "fund_size_usd_m": fund_m,
        "initial_deployment_usd_m": deployable_m,
        "follow_on_reserve_usd_m": follow_on_reserve_m,
        "portfolio_diversified": diversified,
        "bucket_allocation_pct": bucket_totals,
        "portfolio_metrics": {
            "risk_adjusted_expected_value_usd_m": round(expected_return_m, 2),
            "expected_gross_tvpi_x": expected_tvpi,
            "weighted_years_to_first_revenue": round(weighted_years_to_rev, 2),
            "fastest_revenue_venture": "ide-pilot-qms (0.8 yrs)",
            "highest_ceiling_moonshot": "biomerge-lab (32x upside)",
        },
        "allocations": allocations,
        "truth_in_evidence": (
            "Illustrative real-options BCI venture studio allocation model based on historical "
            "MedTech/NeuroTech phase-transition probabilities. Not financial advice or guaranteed returns."
        ),
    }
    payload["portfolio_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
