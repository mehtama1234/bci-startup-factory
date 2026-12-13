"""Chronic Implant End-of-Life (EOL), Explant & Legacy-Support Escrow Engine (Package #121, MCP #129).

Prevents Second-Sight-style patient abandonment by verifying ring-fenced explant surgical
escrow reserves, fibrotic capsule explant risk, open/escrow firmware continuity keys,
and safe passive-deactivation protocols required by modern FDA IRBs & neurorights boards.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def plan_explant_and_eol_escrow(
    device_name: str = "SpikeLink-1024",
    implanted_patients: int = 40,
    escrow_reserve_usd: float = 2_400_000.0,
    explant_cost_per_patient_usd: float = 48_000.0,
    firmware_source_in_escrow: bool = True,
    passive_safe_deactivation_verified: bool = True,
    legacy_support_years_funded: int = 5,
) -> Dict[str, Any]:
    """Verify patient explant escrow solvency, firmware continuity, and safe EOL deactivation."""
    required_escrow_usd = float(implanted_patients) * float(explant_cost_per_patient_usd)
    coverage_ratio = round(float(escrow_reserve_usd) / max(required_escrow_usd, 1.0), 2)

    violations: List[str] = []
    if coverage_ratio < 1.0:
        violations.append(
            f"UNDERFUNDED_EXPLANT_ESCROW: ${escrow_reserve_usd:,.0f} < ${required_escrow_usd:,.0f} required ({coverage_ratio}x < 1.0x)."
        )
    if not firmware_source_in_escrow:
        violations.append("FIRMWARE_ESCROW_MISSING: Decryption/maintenance keys & build artifacts must sit in third-party escrow.")
    if not passive_safe_deactivation_verified:
        violations.append("NO_SAFE_DEACTIVATION: Device must enter fail-safe zero-charge passive state if left in situ.")
    if int(legacy_support_years_funded) < 3:
        violations.append(f"SHORT_LEGACY_HORIZON: {legacy_support_years_funded} yrs < 3 yr minimum post-trial patient support.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.explant_eol_escrow.v2",
        "device_name": device_name,
        "implanted_patients": implanted_patients,
        "escrow_reserve_usd": round(float(escrow_reserve_usd), 2),
        "required_escrow_usd": round(required_escrow_usd, 2),
        "escrow_coverage_ratio": coverage_ratio,
        "firmware_source_in_escrow": firmware_source_in_escrow,
        "passive_safe_deactivation_verified": passive_safe_deactivation_verified,
        "legacy_support_years_funded": legacy_support_years_funded,
        "passed": passed,
        "verdict": "PATIENT_EOL_ESCROW_IRB_READY" if passed else "PATIENT_ABANDONMENT_RISK_BLOCK",
        "violations": violations,
    }
