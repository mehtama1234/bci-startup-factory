"""BCI Health-Economics, CMS Medicare TCET/NTAP & Payer ICER/QALY Dossier Builder (zero dependencies).

Evaluates whether a BCI therapy meets US/EU payer cost-effectiveness thresholds
(ICER <= $150,000 / QALY gained) and estimates annual caregiver/ICU cost offsets.
"""
from __future__ import annotations

from typing import Any, Dict

from packages.bci_economics import model_bci_unit_economics


def build_payer_evidence_dossier(
    modality: str = "intracortical",
    qalys_gained_5yr: float = 1.85,
    annual_caregiver_or_icu_savings_usd: float = 18000.0,
    wtp_threshold_usd_per_qaly: float = 150000.0,
) -> Dict[str, Any]:
    """Compute 5-year net payer cost, ICER ($/QALY), and CMS TCET/NTAP coverage readiness."""
    mod = modality.strip().lower()
    econ = model_bci_unit_economics(mod)
    device_asp = econ["unit_economics"]["reimbursement_asp_usd"]
    saas_5yr = econ["unit_economics"]["annual_saas_monitoring_usd"] * 5.0
    total_5yr_cost = device_asp + saas_5yr
    total_5yr_offset = float(annual_caregiver_or_icu_savings_usd) * 5.0
    net_5yr_cost = total_5yr_cost - total_5yr_offset

    qaly = max(0.05, float(qalys_gained_5yr))
    icer = round(net_5yr_cost / qaly, 2)
    cost_effective = icer <= wtp_threshold_usd_per_qaly

    return {
        "modality": mod,
        "evidence_tier": "in-silico health-economic ICER/QALY payer coverage model (CMS TCET/NTAP framework)",
        "payer_pathway": econ["payer_pathway"],
        "five_year_total_therapy_cost_usd": round(total_5yr_cost, 2),
        "five_year_care_offset_savings_usd": round(total_5yr_offset, 2),
        "net_five_year_payer_cost_usd": round(net_5yr_cost, 2),
        "qalys_gained_5yr": round(qaly, 2),
        "icer_usd_per_qaly": icer,
        "cost_saving_dominant": net_5yr_cost < 0,
        "meets_payer_wtp_threshold": cost_effective,
        "wtp_threshold_usd_per_qaly": wtp_threshold_usd_per_qaly,
        "cms_tcet_eligible_candidate": mod in ("intracortical", "ecog", "retinal", "tfus", "biohybrid"),
    }
