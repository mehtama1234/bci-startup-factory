"""Post-Approval Neurosurgical Registry, RWE & FDA Section 522 Surveillance Engine (Package #141, MCP #149).

Audits FDA 21 CFR 822 / Section 522 Post-Approval Study (PAS) and Real-World Evidence registry metrics:
  - 5-year longitudinal patient follow-up retention >= 85%
  - 5-year explant-free device survival >= 90%
  - Real-world SAE rate <= 1.25x pivotal IDE safety ceiling
  - UDI / GUDID implant traceability completeness >= 99% & PAS report filing <= 30 days
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def audit_postapproval_rwe_registry(
    registry_name: str = "NeuroForge 522 National BCI Registry",
    enrolled_commercial_patients: int = 240,
    followup_retention_5yr_pct: float = 89.5,
    explant_free_survival_5yr_pct: float = 94.2,
    pivotal_sae_rate_pct: float = 4.0,
    real_world_sae_rate_pct: float = 4.4,
    udi_gudid_linkage_pct: float = 99.6,
    pas_report_delay_days: int = 12,
) -> Dict[str, Any]:
    """Audit FDA Section 522 post-approval registry retention, RWE safety ratio, and UDI linkage."""
    sae_ratio = round(real_world_sae_rate_pct / max(0.1, pivotal_sae_rate_pct), 2)
    violations: List[str] = []

    if followup_retention_5yr_pct < 85.0:
        violations.append(
            f"PAS_RETENTION_LOW: 5-year registry retention ({followup_retention_5yr_pct:.1f}%) < 85.0% FDA PAS floor."
        )
    if explant_free_survival_5yr_pct < 90.0:
        violations.append(
            f"EXPLANT_SURVIVAL_LOW: 5-year explant-free survival ({explant_free_survival_5yr_pct:.1f}%) < 90.0%."
        )
    if sae_ratio > 1.25:
        violations.append(
            f"RWE_SAFETY_SIGNAL: Real-world SAE rate ({real_world_sae_rate_pct:.1f}%) is {sae_ratio:.2f}x pivotal ceiling (> 1.25x)."
        )
    if udi_gudid_linkage_pct < 99.0:
        violations.append(
            f"UDI_TRACEABILITY_GAP: Implant UDI/GUDID linkage ({udi_gudid_linkage_pct:.1f}%) < 99.0% 21 CFR 830 requirement."
        )
    if pas_report_delay_days > 30:
        violations.append(
            f"PAS_REPORT_OVERDUE: FDA Section 522 report delay ({pas_report_delay_days} d) exceeds 30-day statutory SLA."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.rwe_522_registry.v1",
        "registry_name": registry_name,
        "enrolled_commercial_patients": enrolled_commercial_patients,
        "passed": passed,
        "verdict": "FDA_522_RWE_REGISTRY_PASS" if passed else "FDA_522_SURVEILLANCE_HOLD",
        "surveillance": {
            "followup_retention_5yr_pct": round(followup_retention_5yr_pct, 2),
            "explant_free_survival_5yr_pct": round(explant_free_survival_5yr_pct, 2),
            "real_world_to_pivotal_sae_ratio": sae_ratio,
            "udi_gudid_linkage_pct": round(udi_gudid_linkage_pct, 2),
            "pas_report_delay_days": pas_report_delay_days,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico FDA Section 522 Post-Approval Study & Real-World Evidence surveillance audit; "
            "requires live EDC/registry adjudication and formal FDA CDRH PAS reporting."
        ),
    }
    payload["rwe_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
