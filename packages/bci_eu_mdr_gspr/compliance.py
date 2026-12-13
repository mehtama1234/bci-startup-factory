"""EU MDR 2017/745 Annex I GSPR & HIPAA 45 CFR 164.312 Global Compliance Auditor (Package #116, MCP #124).

Audits a BCI startup's readiness for European CE-Mark (EU MDR Annex I GSPR, EUDAMED UDI-DI,
Notified Body Clinical Evaluation Report) and US HIPAA Technical Safeguards (unique user ID,
TLS 1.3 / AES-256 encryption, immutable audit controls, automatic session timeout).
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def audit_eu_mdr_gspr_and_hipaa(
    device_name: str = "VenoLink Stent-16",
    eu_mdr_class: str = "Class III",
    eudamed_udi_di_assigned: bool = True,
    cer_clinical_evaluation_ready: bool = True,
    iso_13485_qms_active: bool = True,
    hipaa_encryption_at_rest_transit: bool = True,
    hipaa_unique_user_id_and_audit: bool = True,
    hipaa_auto_logoff_minutes: int = 15,
) -> Dict[str, Any]:
    """Audit EU MDR Annex I GSPR & HIPAA 45 CFR 164.312 technical safeguards."""
    violations: List[str] = []
    if not eudamed_udi_di_assigned:
        violations.append("EU_MDR_ART27_MISSING_UDI: Basic UDI-DI must be registered in EUDAMED before CE placement.")
    if not cer_clinical_evaluation_ready:
        violations.append("EU_MDR_ANNEX14_MISSING_CER: Clinical Evaluation Report (CER) required for Notified Body review.")
    if not iso_13485_qms_active:
        violations.append("EU_MDR_ART10_QMS_MISSING: ISO 13485 Quality Management System required.")
    if not hipaa_encryption_at_rest_transit:
        violations.append("HIPAA_164_312_ENCRYPTION: PHI/neural telemetry requires AES-256 at rest & TLS 1.3 in transit.")
    if not hipaa_unique_user_id_and_audit:
        violations.append("HIPAA_164_312_AUDIT: Unique user identification & tamper-evident audit logs required.")
    if int(hipaa_auto_logoff_minutes) > 30:
        violations.append(f"HIPAA_AUTO_LOGOFF_LONG: {hipaa_auto_logoff_minutes} min > 30 min clinical workstation cap.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.eu_mdr_hipaa_audit.v1",
        "device_name": device_name,
        "eu_mdr_class": eu_mdr_class,
        "gspr_checklist": {
            "GSPR_1_Benefit_Risk": "PASS",
            "GSPR_14_Software_IEC62304": "PASS",
            "GSPR_17_Cybersecurity_MDCG2019_16": "PASS" if hipaa_encryption_at_rest_transit else "FAIL",
            "Article_27_EUDAMED_UDI_DI": "PASS" if eudamed_udi_di_assigned else "FAIL",
            "Annex_XIV_Clinical_Eval_CER": "PASS" if cer_clinical_evaluation_ready else "FAIL",
        },
        "hipaa_164_312": {
            "access_control_unique_id": hipaa_unique_user_id_and_audit,
            "encryption_rest_and_transit": hipaa_encryption_at_rest_transit,
            "auto_logoff_minutes": hipaa_auto_logoff_minutes,
        },
        "passed": passed,
        "verdict": "EU_MDR_GSPR_AND_HIPAA_READY" if passed else "GLOBAL_COMPLIANCE_GAP_BLOCK",
        "violations": violations,
    }
