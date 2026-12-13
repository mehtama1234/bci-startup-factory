"""Longitudinal Real-World Evidence (RWE) & Adaptive Biomarker Label Expansion (Package #84).

Inspired by Rune Labs and Medtronic Percept BrainSense.
Verifies multi-year wearable + LFP biomarker completeness, FDA 21 CFR Part 11 auditability,
missing-data bias bounds, and FDA RWE supplemental PMA (sPMA) label-expansion readiness.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def evaluate_rwe_label_expansion(
    registry_name: str = "NeuroSense PD-RWE",
    enrolled_patients: int = 420,
    median_followup_months: float = 18.0,
    lfp_wearable_sync_completeness_pct: float = 89.5,
    epro_adherence_pct: float = 84.0,
    part11_audit_trail_verified: bool = True,
    missing_data_bias_pct: float = 3.2,
) -> Dict[str, Any]:
    """Evaluate longitudinal RWE registry quality for FDA sPMA label expansion."""
    patient_years = round(int(enrolled_patients) * (float(median_followup_months) / 12.0), 1)
    violations: List[str] = []
    if patient_years < 250.0:
        violations.append(f"INSUFFICIENT_PATIENT_YEARS: {patient_years} pt-yrs < 250 pt-yrs FDA RWE power floor.")
    if float(lfp_wearable_sync_completeness_pct) < 80.0:
        violations.append(f"LOW_TELEMETRY_COMPLETENESS: {lfp_wearable_sync_completeness_pct}% < 80.0% RWE threshold.")
    if float(epro_adherence_pct) < 75.0:
        violations.append(f"LOW_EPRO_ADHERENCE: {epro_adherence_pct}% < 75.0% clinical outcome floor.")
    if not part11_audit_trail_verified:
        violations.append("PART11_AUDIT_MISSING: 21 CFR Part 11 electronic signature/audit trail required for FDA RWE.")
    if float(missing_data_bias_pct) > 5.0:
        violations.append(f"MISSINGNESS_BIAS_HIGH: {missing_data_bias_pct}% > 5.0% sensitivity bound.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.rwe_label_expansion.v1",
        "registry_name": registry_name,
        "enrolled_patients": enrolled_patients,
        "median_followup_months": median_followup_months,
        "total_patient_years": patient_years,
        "lfp_wearable_sync_completeness_pct": lfp_wearable_sync_completeness_pct,
        "epro_adherence_pct": epro_adherence_pct,
        "fda_spma_rwe_ready": passed,
        "passed": passed,
        "verdict": "FDA_RWE_SPMA_READY" if passed else "FDA_RWE_DATA_QUALITY_BLOCK",
        "violations": violations,
    }
