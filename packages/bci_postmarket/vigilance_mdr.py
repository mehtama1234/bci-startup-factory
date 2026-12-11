"""Post-Market BCI Fleet Surveillance, FDA 21 CFR Part 803 MDR & 21 CFR 820.100 CAPA Engine.

Monitors a deployed fleet of BCI implants or clinical wearables across patient-years,
triaging field anomalies into regulatory reporting buckets (pure Python stdlib):
  - FDA 21 CFR 803.53 (5-Day MDR): Remedial action required to prevent unreasonable risk
    of substantial harm (e.g., thermal runaway cluster, battery swelling, systemic unsafe actuation).
  - FDA 21 CFR 803.50 (30-Day MDR): Death, serious injury, or device malfunction likely
    to cause serious injury if it recurs (e.g., explant due to infection/erosion, hermetic breach).
  - Periodic PSUR / Trend Only: Minor impedance drift or recalibration within FDA PCCP envelope.

Computes cumulative 5-year freedom-from-explant reliability, recall class triage
(Class I / II / III / None), and emits a SHA-256 signed Vigilance & CAPA record.

TRUTH-IN-EVIDENCE: In-silico post-market vigilance simulation & regulatory triage model;
does NOT submit actual FDA eMDR Form 3500A filings or replace a Quality & Regulatory Officer.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Dict, List


def run_postmarket_vigilance(
    device_name: str = "SpikeLink-1024",
    modality: str = "intracortical",
    active_implanted_patients: int = 250,
    mean_followup_years: float = 1.8,
    minor_impedance_drift_events: int = 14,
    serious_injury_or_explant_events: int = 0,
    malfunction_without_injury_events: int = 1,
    thermal_or_unsafe_actuation_cluster: int = 0,
) -> Dict[str, Any]:
    """Evaluate post-market BCI fleet reliability, 21 CFR 803 MDR timelines, and CAPA/FSCA actions."""
    patients = max(active_implanted_patients, 1)
    patient_years = round(patients * max(mean_followup_years, 0.1), 2)

    # Annualized explant/serious hazard rate -> 5-year cumulative freedom from explant
    annual_explant_hazard = (serious_injury_or_explant_events + thermal_or_unsafe_actuation_cluster) / max(patient_years, 0.1)
    freedom_from_explant_5yr_pct = round(100.0 * math.exp(-annual_explant_hazard * 5.0), 2)
    mtbf_patient_years = round(
        patient_years / max(serious_injury_or_explant_events + malfunction_without_injury_events + thermal_or_unsafe_actuation_cluster, 1),
        2,
    )

    mdr_5_day_required = thermal_or_unsafe_actuation_cluster > 0
    mdr_30_day_count = serious_injury_or_explant_events + malfunction_without_injury_events

    required_actions: List[str] = []
    if mdr_5_day_required:
        recall_class = "CLASS_I_RECALL_OR_FSCA_HOLD"
        fleet_status = "CRITICAL_5_DAY_MDR_AND_FSCA_HOLD"
        required_actions.append(
            f"FILE_FDA_5_DAY_MDR (21 CFR 803.53): {thermal_or_unsafe_actuation_cluster} thermal/unsafe-actuation cluster event(s) detected."
        )
        required_actions.append(
            "ISSUE_IMMEDIATE_FSCA_AND_OTA_LOCKOUT: Push signed safe-mode firmware / halt new implants pending root-cause CAPA."
        )
        required_actions.append(
            "NOTIFY_EU_CA_2_DAYS (EU MDR Art. 87): Serious public health threat vigilance report required within 2 calendar days."
        )
    elif serious_injury_or_explant_events > 0:
        recall_class = "CLASS_II_INVESTIGATION_CAPA"
        fleet_status = "ELEVATED_30_DAY_MDR_CAPA_OPEN"
        required_actions.append(
            f"FILE_FDA_30_DAY_MDR (21 CFR 803.50): Submit Form 3500A eMDR for {mdr_30_day_count} reportable event(s) within 30 calendar days."
        )
        required_actions.append(
            "OPEN_21_CFR_820_100_CAPA: Perform returned-product explant analysis (SEM/EIS) and update ISO 14971 Risk Management File."
        )
    elif malfunction_without_injury_events > 0:
        recall_class = "NONE_CAPA_MONITORING"
        fleet_status = "NOMINAL_WITH_30_DAY_MALFUNCTION_MDR"
        required_actions.append(
            f"FILE_FDA_30_DAY_MALFUNCTION_MDR: {malfunction_without_injury_events} non-injury malfunction event(s) logged for 30-day eMDR."
        )
        required_actions.append(
            "LOG_PSUR_TREND: Track minor drift events within FDA PCCP envelope."
        )
    else:
        recall_class = "NONE"
        fleet_status = "FLEET_HEALTHY_PSUR_ONLY"
        required_actions.append(
            f"ROUTINE_PSUR_UPDATE: {minor_impedance_drift_events} minor PCCP-handled drift events; zero MDRs required."
        )

    fleet_healthy = not mdr_5_day_required and serious_injury_or_explant_events == 0 and freedom_from_explant_5yr_pct >= 90.0

    payload: Dict[str, Any] = {
        "schema": "neuroforge-postmarket-vigilance.v1",
        "regulations": ["FDA 21 CFR Part 803 (eMDR)", "FDA 21 CFR 820.100 (CAPA)", "EU MDR Article 87", "ISO 14971"],
        "device_name": device_name,
        "modality": modality.strip().lower(),
        "fleet_status": fleet_status,
        "fleet_healthy": fleet_healthy,
        "recall_triage_class": recall_class,
        "fleet_exposure": {
            "active_implanted_patients": patients,
            "mean_followup_years": mean_followup_years,
            "cumulative_patient_years": patient_years,
        },
        "reliability_metrics": {
            "freedom_from_explant_5yr_pct": freedom_from_explant_5yr_pct,
            "mtbf_patient_years": mtbf_patient_years,
            "minor_drift_rate_per_patient_year": round(minor_impedance_drift_events / max(patient_years, 0.1), 3),
        },
        "mdr_triage": {
            "mdr_5_day_required": mdr_5_day_required,
            "mdr_5_day_events": thermal_or_unsafe_actuation_cluster,
            "mdr_30_day_events": mdr_30_day_count,
            "psur_minor_events": minor_impedance_drift_events,
        },
        "required_regulatory_actions": required_actions,
        "truth_in_evidence": (
            "In-silico post-market surveillance and 21 CFR Part 803 MDR triage simulation. "
            "Does NOT file actual FDA eMDR Form 3500A reports or replace Quality Assurance / Regulatory Affairs sign-off."
        ),
    }
    payload["vigilance_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
