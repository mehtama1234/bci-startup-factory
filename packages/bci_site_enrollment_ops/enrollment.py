"""Multi-Center Clinical Trial Site Activation & Enrollment Velocity Engine (Package #122, MCP #130).

Models academic neurosurgical site activation lag (IRB + CTA + SIV), anatomical/clinical
screen-failure rates, cumulative monthly enrollment curves, and Last-Patient-In (LPI)
projection against pivotal trial timelines. Zero third-party dependencies.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List


def simulate_multicenter_enrollment(
    trial_name: str = "VenoLink Pivotal IDE",
    target_enrollment: int = 40,
    clinical_sites: int = 8,
    avg_site_activation_months: float = 4.0,
    screened_per_site_per_month: float = 1.6,
    screen_failure_rate_pct: float = 55.0,
    target_lpi_months: int = 18,
) -> Dict[str, Any]:
    """Simulate multi-center BCI clinical enrollment ramp and Last-Patient-In (LPI) month."""
    n_target = max(5, int(target_enrollment))
    n_sites = max(1, int(clinical_sites))
    yield_rate = max(0.05, 1.0 - (float(screen_failure_rate_pct) / 100.0))
    enroll_per_active_site = float(screened_per_site_per_month) * yield_rate

    curve: List[Dict[str, Any]] = []
    cum = 0.0
    lpi_month = None
    max_months = 48

    for m in range(1, max_months + 1):
        # Staggered site activation ramp centered around avg_site_activation_months
        active_sites = sum(
            1 for s in range(n_sites)
            if m >= max(1, int(round(float(avg_site_activation_months) + (s - n_sites / 2.0) * 0.45)))
        )
        added = active_sites * enroll_per_active_site
        cum = min(float(n_target), cum + added)
        curve.append({"month": m, "active_sites": active_sites, "cumulative_enrolled": round(cum, 1)})
        if cum >= n_target and lpi_month is None:
            lpi_month = m
            break

    projected_lpi = lpi_month if lpi_month is not None else max_months
    total_screens_needed = int(math.ceil(n_target / yield_rate))
    on_schedule = lpi_month is not None and lpi_month <= int(target_lpi_months)

    return {
        "schema": "neuroforge.multicenter_enrollment.v2",
        "trial_name": trial_name,
        "target_enrollment": n_target,
        "clinical_sites": n_sites,
        "screen_failure_rate_pct": float(screen_failure_rate_pct),
        "total_patients_to_screen": total_screens_needed,
        "projected_lpi_month": projected_lpi,
        "target_lpi_months": int(target_lpi_months),
        "months_slip": max(0, projected_lpi - int(target_lpi_months)),
        "curve": curve,
        "passed": on_schedule,
        "verdict": "ENROLLMENT_ON_SCHEDULE" if on_schedule else "ENROLLMENT_SLIP_ADD_SITES",
    }
