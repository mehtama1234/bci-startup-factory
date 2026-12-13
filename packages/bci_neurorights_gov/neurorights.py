"""Global Neurorights, Mental Privacy & EU AI Act High-Risk Annex III Auditor (Package #135, MCP #143).

Audits BCI software/hardware deployments against 2026 statutory neural data & AI governance:
  - Colorado Neural Data Privacy Act (HB24-1058) & California SB 1223
  - EU AI Act High-Risk Annex III (medical device AI oversight, transparency & kill-switch)
  - UNESCO / Chile Neurorights Charter (cognitive liberty, covert-state non-inference, edge zero-retention)
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def audit_neurorights_and_ai_act(
    product_name: str = "VoxStream Speech BCI",
    explicit_neural_opt_in_consent: bool = True,
    raw_neural_data_sold_or_brokered: bool = False,
    on_device_edge_zero_retention: bool = True,
    covert_affect_inference_blocked: bool = True,
    human_override_kill_switch_ms: float = 45.0,
    eu_ai_act_annex_iii_dossier_ready: bool = True,
    patient_data_deletion_sla_hours: int = 24,
) -> Dict[str, Any]:
    """Audit neural data privacy, cognitive liberty, and EU AI Act High-Risk Annex III compliance."""
    violations: List[str] = []

    if not explicit_neural_opt_in_consent:
        violations.append("CO_HB24_1058_CA_SB1223_FAIL: Missing explicit opt-in consent for sensitive biological neural data.")
    if raw_neural_data_sold_or_brokered:
        violations.append("NEURORIGHTS_BROKERAGE_BAN: Commercial sale or third-party brokerage of raw neural data is prohibited.")
    if not on_device_edge_zero_retention:
        violations.append("MENTAL_PRIVACY_RETENTION_RISK: Raw neural waveforms must default to on-device edge zero-retention.")
    if not covert_affect_inference_blocked:
        violations.append("COGNITIVE_LIBERTY_FAIL: Unconsented covert emotion/intent inference is not architecturally blocked.")
    if human_override_kill_switch_ms > 250.0:
        violations.append(
            f"EU_AI_ACT_ART14_OVERSIGHT_FAIL: Human override kill-switch latency ({human_override_kill_switch_ms:.1f} ms) > 250 ms."
        )
    if not eu_ai_act_annex_iii_dossier_ready:
        violations.append("EU_AI_ACT_ANNEX_III_FAIL: High-Risk medical AI technical documentation dossier is incomplete.")
    if patient_data_deletion_sla_hours > 72:
        violations.append(
            f"DATA_ERASURE_SLA_FAIL: Patient neural data erasure SLA ({patient_data_deletion_sla_hours} h) exceeds 72-hour maximum."
        )

    passed = len(violations) == 0
    jurisdictions = {
        "colorado_hb24_1058_california_sb1223": explicit_neural_opt_in_consent and (not raw_neural_data_sold_or_brokered) and patient_data_deletion_sla_hours <= 72,
        "eu_ai_act_high_risk_annex_iii": eu_ai_act_annex_iii_dossier_ready and human_override_kill_switch_ms <= 250.0,
        "unesco_chile_neurorights_charter": on_device_edge_zero_retention and covert_affect_inference_blocked and (not raw_neural_data_sold_or_brokered),
    }

    payload: Dict[str, Any] = {
        "schema": "neuroforge.neurorights_ai_act.v1",
        "product_name": product_name,
        "passed": passed,
        "verdict": "NEURORIGHTS_AND_AI_ACT_COMPLIANT" if passed else "NEURORIGHTS_GOVERNANCE_BLOCKED",
        "jurisdictions_compliant": jurisdictions,
        "controls": {
            "explicit_neural_opt_in_consent": explicit_neural_opt_in_consent,
            "raw_neural_data_sold_or_brokered": raw_neural_data_sold_or_brokered,
            "on_device_edge_zero_retention": on_device_edge_zero_retention,
            "covert_affect_inference_blocked": covert_affect_inference_blocked,
            "human_override_kill_switch_ms": round(human_override_kill_switch_ms, 2),
            "eu_ai_act_annex_iii_dossier_ready": eu_ai_act_annex_iii_dossier_ready,
            "patient_data_deletion_sla_hours": patient_data_deletion_sla_hours,
        },
        "violations": violations,
        "truth_in_evidence": (
            "Deterministic in-silico neural data governance and EU AI Act Annex III checklist audit; "
            "does not constitute legal advice or formal Notified Body conformity assessment."
        ),
    }
    payload["governance_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
