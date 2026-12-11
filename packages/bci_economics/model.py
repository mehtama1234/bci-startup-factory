"""BCI Startup Unit Economics, Clinical Runway & CPT Reimbursement Engine (zero dependencies).

Models modality-specific hardware/implant COGS, CPT/NTAP payer reimbursement,
gross margin, break-even patient volume, and R&D / QMS / IDE runway acceleration
from building on NeuroForge OS (~80% shared kernel) vs. building from scratch.
"""
from __future__ import annotations

import math
from typing import Any, Dict

MODALITY_ECONOMICS_BASELINES: Dict[str, Dict[str, Any]] = {
    "intracortical": {
        "hardware_cogs_usd": 8500.0,
        "reimbursement_asp_usd": 42000.0,
        "annual_saas_monitoring_usd": 3600.0,
        "scratch_ide_cost_m": 24.0,
        "scratch_months_to_fih": 36,
        "neuroforge_cost_savings_pct": 28.0,
        "neuroforge_months_saved": 11,
        "payer_pathway": "Medicare DRG + NTAP + CPT 61867 / 95970",
    },
    "ecog": {
        "hardware_cogs_usd": 4200.0,
        "reimbursement_asp_usd": 24000.0,
        "annual_saas_monitoring_usd": 2400.0,
        "scratch_ide_cost_m": 16.0,
        "scratch_months_to_fih": 26,
        "neuroforge_cost_savings_pct": 32.0,
        "neuroforge_months_saved": 9,
        "payer_pathway": "510(k) Intraop Mapping (CPT 95961) -> IDE Chronic",
    },
    "tfus": {
        "hardware_cogs_usd": 6500.0,
        "reimbursement_asp_usd": 18000.0,
        "annual_saas_monitoring_usd": 4800.0,
        "scratch_ide_cost_m": 12.0,
        "scratch_months_to_fih": 20,
        "neuroforge_cost_savings_pct": 35.0,
        "neuroforge_months_saved": 8,
        "payer_pathway": "Outpatient Neuromodulation Capital + Per-Session (CPT 90867/90868)",
    },
    "biohybrid": {
        "hardware_cogs_usd": 14000.0,
        "reimbursement_asp_usd": 85000.0,
        "annual_saas_monitoring_usd": 6000.0,
        "scratch_ide_cost_m": 38.0,
        "scratch_months_to_fih": 44,
        "neuroforge_cost_savings_pct": 22.0,
        "neuroforge_months_saved": 12,
        "payer_pathway": "Combination Product (CDRH + CBER) Specialty Biologic + NTAP",
    },
    "td-fnirs": {
        "hardware_cogs_usd": 3800.0,
        "reimbursement_asp_usd": 14500.0,
        "annual_saas_monitoring_usd": 3000.0,
        "scratch_ide_cost_m": 8.5,
        "scratch_months_to_fih": 16,
        "neuroforge_cost_savings_pct": 40.0,
        "neuroforge_months_saved": 7,
        "payer_pathway": "ICU Capital + Disposable Optode Consumables (CPT 95957 / 93886)",
    },
    "retinal": {
        "hardware_cogs_usd": 9200.0,
        "reimbursement_asp_usd": 52000.0,
        "annual_saas_monitoring_usd": 2400.0,
        "scratch_ide_cost_m": 22.0,
        "scratch_months_to_fih": 32,
        "neuroforge_cost_savings_pct": 26.0,
        "neuroforge_months_saved": 10,
        "payer_pathway": "CE Mark Commercial + FDA HDE / PMA (CPT 0100T)",
    },
    "cmos_afe": {
        "hardware_cogs_usd": 450.0,
        "reimbursement_asp_usd": 3200.0,
        "annual_saas_monitoring_usd": 1200.0,
        "scratch_ide_cost_m": 6.0,
        "scratch_months_to_fih": 14,
        "neuroforge_cost_savings_pct": 42.0,
        "neuroforge_months_saved": 6,
        "payer_pathway": "B2B OEM Silicon + Verification Licensing to BCI OEMs",
    },
}


def model_bci_unit_economics(
    modality: str,
    annual_fixed_opex_m: float = 6.0,
    target_patients_yr3: int = 500,
) -> Dict[str, Any]:
    """Compute unit economics, gross margin, break-even volume, and NeuroForge OS acceleration."""
    mod = modality.strip().lower()
    base = MODALITY_ECONOMICS_BASELINES.get(mod, MODALITY_ECONOMICS_BASELINES["intracortical"])

    cogs = float(base["hardware_cogs_usd"])
    asp = float(base["reimbursement_asp_usd"])
    saas = float(base["annual_saas_monitoring_usd"])
    yr1_rev_per_unit = asp + saas
    gross_profit_per_unit = yr1_rev_per_unit - cogs
    gross_margin_pct = 100.0 * gross_profit_per_unit / max(yr1_rev_per_unit, 1.0)

    breakeven_units = int(math.ceil((annual_fixed_opex_m * 1e6) / max(gross_profit_per_unit, 1.0)))
    yr3_revenue_m = round((target_patients_yr3 * yr1_rev_per_unit) / 1e6, 2)

    scratch_cost = float(base["scratch_ide_cost_m"])
    savings_pct = float(base["neuroforge_cost_savings_pct"])
    neuroforge_cost = round(scratch_cost * (1.0 - savings_pct / 100.0), 2)
    capital_saved_m = round(scratch_cost - neuroforge_cost, 2)
    months_to_fih_nf = max(6, int(base["scratch_months_to_fih"]) - int(base["neuroforge_months_saved"]))

    return {
        "modality": mod,
        "evidence_tier": "in-silico commercial & reimbursement benchmark model (not financial advice)",
        "payer_pathway": base["payer_pathway"],
        "unit_economics": {
            "hardware_cogs_usd": cogs,
            "reimbursement_asp_usd": asp,
            "annual_saas_monitoring_usd": saas,
            "year1_revenue_per_unit_usd": yr1_rev_per_unit,
            "gross_profit_per_unit_usd": gross_profit_per_unit,
            "gross_margin_pct": round(gross_margin_pct, 1),
            "annual_breakeven_units": breakeven_units,
            "projected_yr3_revenue_m": yr3_revenue_m,
        },
        "neuroforge_acceleration": {
            "scratch_cost_to_fih_m": scratch_cost,
            "neuroforge_cost_to_fih_m": neuroforge_cost,
            "estimated_capital_saved_m": capital_saved_m,
            "scratch_months_to_fih": int(base["scratch_months_to_fih"]),
            "neuroforge_months_to_fih": months_to_fih_nf,
            "months_accelerated": int(base["neuroforge_months_saved"]),
        },
    }
