"""BCI Early Feasibility Study (EFS) Cohort & DSMB Stopping-Rule Watchdog Simulator (zero dependencies).

Deterministically simulates a 12-month multi-subject clinical EFS cohort for any BCI
modality, tracking monthly efficacy trajectories, cross-day PCCP recalibrations,
device-related Serious Adverse Events (SAEs), and automatic DSMB trial halt triggers.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List


def simulate_efs_clinical_trial(
    device_name: str,
    modality: str,
    n_subjects: int = 10,
    months: int = 12,
    inject_sae_cluster: bool = False,
) -> Dict[str, Any]:
    """Simulate a 12-month EFS clinical trial cohort with automated DSMB safety watchdog."""
    n = max(5, min(int(n_subjects), 60))
    m_total = max(3, min(int(months), 24))
    mod = modality.strip().lower()

    monthly_trajectory: List[Dict[str, Any]] = []
    cumulative_saes = 0
    dsmb_halted = False
    halt_month: int | None = None
    halt_reason = ""

    # Modality-specific efficacy unit & baseline/plateau
    eff_meta = {
        "intracortical": ("Online Decoder Throughput (bps)", 4.2, 9.8),
        "ecog": ("High-Gamma Localization Concordance (%)", 82.0, 94.5),
        "tfus": ("Deep-Brain Symptom Reduction (%)", 18.0, 56.0),
        "biohybrid": ("Acoustic-Evoked Cell Selectivity (%)", 70.0, 91.0),
        "td-fnirs": ("Bedside StO2/ICP Correlation (r)", 0.84, 0.94),
        "retinal": ("Prosthetic Visual Acuity Gain (logMAR)", 0.10, 0.34),
        "cmos_afe": ("Chronic Channel Survival (%)", 99.0, 96.5),
    }.get(mod, ("Primary Efficacy Score", 50.0, 88.0))

    metric_name, start_val, plateau_val = eff_meta

    for mo in range(1, m_total + 1):
        # Smooth learning / adaptation curve
        progress = 1.0 - math.exp(-mo / 3.2)
        mean_eff = round(start_val + (plateau_val - start_val) * progress, 3)
        pccp_recalibrations = max(1, int(round(n * (0.45 if mo <= 3 else 0.15))))

        # Inject an SAE cluster at month 4 if stress-testing DSMB stopping rule
        month_saes = 2 if (inject_sae_cluster and mo == 4) else 0
        cumulative_saes += month_saes

        # DSMB stopping rule: halt if >=2 device-related SAEs or SAE rate > 10%
        if not dsmb_halted and (cumulative_saes >= 2 or (cumulative_saes / n) > 0.10):
            dsmb_halted = True
            halt_month = mo
            halt_reason = f"DSMB Stopping Rule Triggered at Month {mo}: {cumulative_saes} device-related SAEs in N={n} cohort."

        monthly_trajectory.append(
            {
                "month": mo,
                "active_subjects": n - cumulative_saes,
                "mean_primary_efficacy": mean_eff,
                "pccp_recalibrations": pccp_recalibrations,
                "device_saes_this_month": month_saes,
                "dsmb_status": "HALTED" if dsmb_halted else "CONTINUE",
            }
        )
        if dsmb_halted:
            break

    sae_free_rate_pct = round(100.0 * max(0, n - cumulative_saes) / n, 1)
    return {
        "device_name": device_name,
        "modality": mod,
        "evidence_tier": "in-silico EFS clinical trial & DSMB watchdog simulation (not real human trial data)",
        "cohort_size_n": n,
        "planned_months": m_total,
        "completed_months": len(monthly_trajectory),
        "primary_efficacy_metric": metric_name,
        "final_mean_efficacy": monthly_trajectory[-1]["mean_primary_efficacy"],
        "cumulative_device_saes": cumulative_saes,
        "sae_free_rate_pct": sae_free_rate_pct,
        "dsmb_halted": dsmb_halted,
        "halt_month": halt_month,
        "halt_reason": halt_reason,
        "pivotal_go_decision": (not dsmb_halted) and sae_free_rate_pct >= 90.0,
        "monthly_trajectory": monthly_trajectory,
    }
