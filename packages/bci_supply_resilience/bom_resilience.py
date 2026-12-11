"""BCI Implantable Supply-Chain Dual-Sourcing, Geopolitical & ISO 13485 Resilience Gate (MCP #65).

Evaluates a BCI startup's critical hardware BOM for single-source fragility,
cleanroom/foundry lead-time risk, medical-grade battery/feedthrough buffers, and
ISO 13485 supplier qualification (pure Python stdlib, zero PyPI deps).

TRUTH-IN-EVIDENCE: Analytical BOM resilience & supplier qualification model;
does NOT replace actual vendor audits, binding supply agreements, or ISO 13485 ASL records.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def audit_supply_chain_resilience(
    device_name: str = "SpikeLink-1024",
    modality: str = "intracortical",
    asic_foundry_dual_sourced: bool = True,
    feedthrough_dual_sourced: bool = True,
    implant_battery_buffer_months: float = 9.0,
    iso_13485_suppliers_pct: float = 100.0,
    max_single_region_concentration_pct: float = 55.0,
) -> Dict[str, Any]:
    """Audit BCI BOM dual-sourcing, safety-stock runway, and ISO 13485 supplier readiness."""
    mod_key = modality.strip().lower()
    is_implantable = mod_key in {"intracortical", "ecog", "retinal", "biohybrid"}
    violations: List[str] = []

    if is_implantable and not asic_foundry_dual_sourced:
        violations.append(
            "SINGLE_SOURCE_ASIC_FOUNDRY: Critical neural ASIC lacks qualified secondary foundry/packaging path."
        )
    if is_implantable and not feedthrough_dual_sourced:
        violations.append(
            "SINGLE_SOURCE_HERMETIC_FEEDTHROUGH: Ceramic/titanium hermetic feedthrough is single-sourced (18-36 wk outage risk)."
        )
    if is_implantable and implant_battery_buffer_months < 6.0:
        violations.append(
            f"LOW_IMPLANT_BATTERY_BUFFER: {implant_battery_buffer_months:.1f} mos safety stock < 6.0 mos minimum clinical continuity buffer."
        )
    if iso_13485_suppliers_pct < 90.0:
        violations.append(
            f"ISO_13485_SUPPLIER_GAP: Only {iso_13485_suppliers_pct:.1f}% of critical BOM suppliers are ISO 13485 qualified (< 90% floor)."
        )
    if max_single_region_concentration_pct > 70.0:
        violations.append(
            f"GEOPOLITICAL_CONCENTRATION_HIGH: {max_single_region_concentration_pct:.1f}% BOM in one region (> 70% resilience cap)."
        )

    passed = len(violations) == 0
    score = max(0, 100 - 22 * len(violations))
    payload: Dict[str, Any] = {
        "schema": "neuroforge-supply-resilience.v1",
        "device_name": device_name,
        "modality": mod_key,
        "verdict": "PASS_SUPPLY_CHAIN_RESILIENT" if passed else "BLOCKED_SINGLE_SOURCE_FRAGILITY",
        "passed": passed,
        "resilience_score_0_100": score,
        "violations": violations,
        "bom_controls": {
            "asic_foundry_dual_sourced": asic_foundry_dual_sourced,
            "feedthrough_dual_sourced": feedthrough_dual_sourced,
            "implant_battery_buffer_months": implant_battery_buffer_months,
            "iso_13485_suppliers_pct": iso_13485_suppliers_pct,
            "max_single_region_concentration_pct": max_single_region_concentration_pct,
        },
        "truth_in_evidence": (
            "In-silico BCI BOM supply-chain resilience and ISO 13485 supplier-qualification audit. "
            "Does NOT replace executed supplier quality agreements or physical cleanroom audits."
        ),
    }
    payload["resilience_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
