"""Longitudinal Multi-Patient Cohort Digital Twin (Package #71).

Deterministic in-silico longitudinal cohort simulator (N=5..200 virtual patients,
12..36 months) modeling glial encapsulation impedance Z(t), micro-motion SNR decay,
PCCP decoder recalibration burden, and Kaplan-Meier device/efficacy survival curves.
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import math
from typing import Any, Dict, List


_MODALITY_PRIORS: Dict[str, Dict[str, float]] = {
    "intracortical": {
        "z0_kohm": 180.0,
        "z_asymp_kohm": 460.0,
        "glial_tau_mo": 4.5,
        "snr0_db": 18.5,
        "snr_floor_db": 9.5,
        "monthly_sae_rate": 0.0085,
        "recal_drift_per_mo": 0.14,
        "efficacy_target": 62.0,
        "efficacy_unit": "WPM",
    },
    "ecog": {
        "z0_kohm": 28.0,
        "z_asymp_kohm": 62.0,
        "glial_tau_mo": 6.0,
        "snr0_db": 15.2,
        "snr_floor_db": 10.8,
        "monthly_sae_rate": 0.0045,
        "recal_drift_per_mo": 0.08,
        "efficacy_target": 54.0,
        "efficacy_unit": "WPM",
    },
    "endovascular": {
        "z0_kohm": 14.0,
        "z_asymp_kohm": 31.0,
        "glial_tau_mo": 5.5,
        "snr0_db": 13.8,
        "snr_floor_db": 10.2,
        "monthly_sae_rate": 0.0038,
        "recal_drift_per_mo": 0.07,
        "efficacy_target": 4.8,
        "efficacy_unit": "bps ITR",
    },
    "tfus": {
        "z0_kohm": 1.0,
        "z_asymp_kohm": 1.05,
        "glial_tau_mo": 12.0,
        "snr0_db": 14.0,
        "snr_floor_db": 13.2,
        "monthly_sae_rate": 0.0012,
        "recal_drift_per_mo": 0.04,
        "efficacy_target": 28.0,
        "efficacy_unit": "% symptom reduction",
    },
    "fnirs": {
        "z0_kohm": 1.0,
        "z_asymp_kohm": 1.02,
        "glial_tau_mo": 12.0,
        "snr0_db": 16.0,
        "snr_floor_db": 15.4,
        "monthly_sae_rate": 0.0005,
        "recal_drift_per_mo": 0.03,
        "efficacy_target": 88.0,
        "efficacy_unit": "% AUROC",
    },
    "optogenetics": {
        "z0_kohm": 45.0,
        "z_asymp_kohm": 95.0,
        "glial_tau_mo": 7.0,
        "snr0_db": 17.0,
        "snr_floor_db": 12.0,
        "monthly_sae_rate": 0.0060,
        "recal_drift_per_mo": 0.09,
        "efficacy_target": 0.35,
        "efficacy_unit": "LogMAR gain",
    },
    "retinal": {
        "z0_kohm": 35.0,
        "z_asymp_kohm": 72.0,
        "glial_tau_mo": 6.5,
        "snr0_db": 14.5,
        "snr_floor_db": 11.0,
        "monthly_sae_rate": 0.0050,
        "recal_drift_per_mo": 0.06,
        "efficacy_target": 15.0,
        "efficacy_unit": "ETDRS letters",
    },
}


def _det_uniform(seed_str: str) -> float:
    h = hashlib.sha256(seed_str.encode("utf-8")).digest()
    val = int.from_bytes(h[:4], "big")
    return val / 4294967295.0


def simulate_cohort_digital_twin(
    modality: str = "endovascular",
    cohort_size: int = 30,
    follow_up_months: int = 24,
    glial_rate_multiplier: float = 1.0,
    pccp_auto_recalibration: bool = True,
    inject_sae_burst: bool = False,
    seed: int = 2026,
) -> Dict[str, Any]:
    """Run a deterministic N-patient longitudinal BCI digital twin simulation."""
    mod = modality.lower().strip()
    if mod not in _MODALITY_PRIORS:
        mod = "intracortical"
    prior = _MODALITY_PRIORS[mod]
    n = max(5, min(200, int(cohort_size)))
    months = max(6, min(36, int(follow_up_months)))
    glial_mult = max(0.3, min(3.0, float(glial_rate_multiplier)))

    monthly_sae = prior["monthly_sae_rate"] * (2.6 if inject_sae_burst else 1.0)
    recal_gain = 0.62 if pccp_auto_recalibration else 0.0

    # Simulate per-patient longitudinal trajectories deterministically
    patient_records: List[Dict[str, Any]] = []
    event_month_counts: Dict[int, int] = {m: 0 for m in range(1, months + 1)}
    sae_patients = 0
    explants = 0

    for pid in range(1, n + 1):
        u_skull = _det_uniform(f"{seed}:{mod}:{pid}:skull")
        u_glial = _det_uniform(f"{seed}:{mod}:{pid}:glial")
        u_sae = _det_uniform(f"{seed}:{mod}:{pid}:sae")
        # Inter-subject variability (+/- 20%)
        subj_glial = glial_mult * (0.8 + 0.4 * u_glial)
        subj_snr_offset = (u_skull - 0.5) * 3.0

        # Cumulative hazard for first device-related SAE
        p_any_sae = 1.0 - math.exp(-monthly_sae * months)
        had_sae = u_sae < p_any_sae
        sae_month = None
        if had_sae:
            sae_patients += 1
            frac = u_sae / max(p_any_sae, 1e-9)
            sae_month = max(1, min(months, int(round(1 + frac * (months - 1)))))
            event_month_counts[sae_month] += 1
            if inject_sae_burst and (pid % 3 == 0):
                explants += 1

        patient_records.append(
            {
                "patient_id": f"PT-{pid:03d}",
                "glial_factor": round(subj_glial, 3),
                "snr_offset_db": round(subj_snr_offset, 2),
                "had_device_sae": had_sae,
                "sae_month": sae_month,
            }
        )

    # Build monthly cohort curves (Kaplan-Meier survival, mean impedance, mean SNR, efficacy)
    timeline: List[Dict[str, Any]] = []
    at_risk = n
    km_survival = 1.0
    total_recalibrations = 0

    for m in range(0, months + 1):
        if m > 0:
            d_m = event_month_counts[m]
            if at_risk > 0 and d_m > 0:
                km_survival *= (1.0 - d_m / at_risk)
            at_risk = max(0, at_risk - d_m)

        # Glial encapsulation exponential rise Z(t)
        tau = max(1.5, prior["glial_tau_mo"] / glial_mult)
        z_mean = prior["z0_kohm"] + (prior["z_asymp_kohm"] - prior["z0_kohm"]) * (1.0 - math.exp(-m / tau))
        # SNR decay partially recovered by PCCP adaptive recalibration
        raw_snr_drop = (prior["snr0_db"] - prior["snr_floor_db"]) * (1.0 - math.exp(-m / (tau * 1.4)))
        effective_snr = prior["snr0_db"] - raw_snr_drop * (1.0 - 0.45 * recal_gain)
        # Efficacy retention
        drift_penalty = min(0.45, prior["recal_drift_per_mo"] * m * (1.0 - recal_gain) * 0.25)
        efficacy_val = prior["efficacy_target"] * (1.0 - drift_penalty) * (0.94 + 0.06 * km_survival)
        recal_this_mo = int(round(n * prior["recal_drift_per_mo"] * (0.35 if pccp_auto_recalibration else 1.0))) if m > 0 else 0
        total_recalibrations += recal_this_mo

        timeline.append(
            {
                "month": m,
                "patients_at_risk": at_risk,
                "km_sae_free_survival": round(km_survival, 4),
                "mean_impedance_kohm": round(z_mean, 2),
                "mean_snr_db": round(effective_snr, 2),
                "mean_efficacy": round(efficacy_val, 2),
                "recalibrations": recal_this_mo,
            }
        )

    m12 = timeline[min(12, months)]
    m_end = timeline[-1]
    sae_free_12m_pct = round(m12["km_sae_free_survival"] * 100.0, 2)
    sae_free_end_pct = round(m_end["km_sae_free_survival"] * 100.0, 2)
    snr_retention_pct = round((m_end["mean_snr_db"] / max(prior["snr0_db"], 1e-6)) * 100.0, 1)

    verdict = "COHORT_TWIN_STABLE"
    if sae_free_12m_pct < 85.0:
        verdict = "COHORT_TWIN_SAFETY_CONFLICT"
    elif snr_retention_pct < 68.0:
        verdict = "COHORT_TWIN_DRIFT_WARNING"

    return {
        "schema": "neuroforge.cohort_digital_twin.v1",
        "modality": mod,
        "cohort_size": n,
        "follow_up_months": months,
        "glial_rate_multiplier": glial_mult,
        "pccp_auto_recalibration": pccp_auto_recalibration,
        "inject_sae_burst": inject_sae_burst,
        "efficacy_unit": prior["efficacy_unit"],
        "summary": {
            "sae_patients": sae_patients,
            "explant_events": explants,
            "km_12m_sae_free_pct": sae_free_12m_pct,
            "km_end_sae_free_pct": sae_free_end_pct,
            "end_mean_impedance_kohm": m_end["mean_impedance_kohm"],
            "end_mean_snr_db": m_end["mean_snr_db"],
            "snr_retention_pct": snr_retention_pct,
            "end_mean_efficacy": m_end["mean_efficacy"],
            "total_recalibrations": total_recalibrations,
            "verdict": verdict,
        },
        "timeline": timeline,
        "sample_patients": patient_records[:10],
        "truth_in_evidence": (
            "In-silico longitudinal digital twin simulation using literature biophysical priors; "
            "not human clinical trial data or FDA clearance."
        ),
    }
