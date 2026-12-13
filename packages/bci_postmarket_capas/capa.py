"""21 CFR 820.100 CAPA & 21 CFR Part 7 Field Recall Health Hazard Evaluation (Package #126, MCP #134).

Triages post-market BCI firmware/hardware anomalies into FDA Class I, II, or III Recall
categories, determines 21 CFR 806 10-working-day reporting obligations, and enforces
CAPA root-cause & effectiveness closure SLAs. Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def audit_qms_capa_and_recall(
    event_title: str = "BLE Telemetry Packet Drop Anomaly",
    affected_implanted_units: int = 120,
    severity_level: str = "moderate",  # minor | moderate | life_threatening
    probability_of_harm: str = "low",  # remote | low | reasonable
    ota_firmware_mitigation_available: bool = True,
    root_cause_verified: bool = True,
    capa_age_days: int = 22,
) -> Dict[str, Any]:
    """Triage FDA 21 CFR Part 7 recall class, 21 CFR 806 reporting, and 820.100 CAPA SLA."""
    sev = severity_level.lower().strip()
    prob = probability_of_harm.lower().strip()

    if sev == "life_threatening" and prob in ("low", "reasonable"):
        recall_class = "FDA_CLASS_I_RECALL_IMMEDIATE"
        fda_806_required = True
        sla_days = 10
    elif sev == "moderate" or (sev == "life_threatening" and prob == "remote"):
        recall_class = "FDA_CLASS_II_FIELD_CORRECTION"
        fda_806_required = not ota_firmware_mitigation_available or affected_implanted_units >= 50
        sla_days = 30
    else:
        recall_class = "FDA_CLASS_III_OR_ROUTINE_CAPA"
        fda_806_required = False
        sla_days = 60

    violations: List[str] = []
    if recall_class == "FDA_CLASS_I_RECALL_IMMEDIATE":
        violations.append("CLASS_I_RECALL_TRIGGER: Reasonable probability of serious injury/death — immediate field halt & 21 CFR 806 notice.")
    if not root_cause_verified and int(capa_age_days) > sla_days:
        violations.append(f"OVERDUE_CAPA_SLA: CAPA open {capa_age_days} days > {sla_days}-day SLA without verified root cause.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.qms_capa_recall.v2",
        "event_title": event_title,
        "affected_implanted_units": affected_implanted_units,
        "recall_classification": recall_class,
        "fda_21cfr806_10day_report_required": fda_806_required,
        "ota_firmware_mitigation_available": ota_firmware_mitigation_available,
        "capa_sla_days": sla_days,
        "capa_age_days": capa_age_days,
        "root_cause_verified": root_cause_verified,
        "passed": passed,
        "verdict": "CAPA_UNDER_CONTROL" if passed else "FDA_RECALL_OR_CAPA_ESCALATION",
        "violations": violations,
    }
