"""21 CFR 820.30 Design History File (DHF) & FDA 21 CFR 812 IDE Readiness Engine."""
from __future__ import annotations

from typing import Dict, Any, List

REGULATORY_STANDARDS: Dict[str, Dict[str, Any]] = {
    "FDA_21CFR812_IDE": {
        "title": "FDA 21 CFR Part 812 Investigational Device Exemption (Implanted BCI Guidance)",
        "required_artifacts": [
            "q_sub_pre_sub_minutes",
            "report_of_prior_investigations_812_27",
            "investigational_plan_812_25",
            "irb_informed_consent_21cfr50",
            "clinical_sap_primary_endpoints",
        ],
    },
    "ISO_14708_3": {
        "title": "ISO 14708-3 Active Implantable Neurostimulators Safety",
        "required_artifacts": [
            "shannon_charge_injection_bench_trace",
            "pennes_bioheat_thermal_rise_under_2c",
            "hermeticity_accelerated_aging_report",
            "rf_emc_coexistence_report",
        ],
    },
    "ISO_10993_1": {
        "title": "ISO 10993-1 Biocompatibility Evaluation (Permanent CNS Contact >30d)",
        "required_artifacts": [
            "biological_evaluation_plan_bep",
            "cytotoxicity_sensitization_irritation",
            "chronic_cns_implantation_histology",
            "chemical_characterization_extractables",
        ],
    },
    "IEC_62304_CLASS_C": {
        "title": "IEC 62304 Class C Medical Device Software Lifecycle & PCCP",
        "required_artifacts": [
            "software_architecture_and_soup_bom",
            "hazard_analysis_iso_14971",
            "unit_integration_vv_traceability",
            "pccp_adaptive_decoder_envelope",
            "cybersecurity_sbom_threat_model",
        ],
    },
}


def build_dhf_readiness_report(
    device_name: str,
    modality: str,
    device_class: str,
    completed_artifacts: List[str],
    standards: List[str] | None = None,
) -> Dict[str, Any]:
    """Evaluate regulatory DHF completeness and traceability gaps across applicable standards."""
    selected = standards or list(REGULATORY_STANDARDS.keys())
    completed_set = {a.strip() for a in completed_artifacts}
    breakdown: List[Dict[str, Any]] = []
    total_req = 0
    total_done = 0

    for std_key in selected:
        if std_key not in REGULATORY_STANDARDS:
            continue
        spec = REGULATORY_STANDARDS[std_key]
        req = spec["required_artifacts"]
        done = [a for a in req if a in completed_set]
        missing = [a for a in req if a not in completed_set]
        total_req += len(req)
        total_done += len(done)
        breakdown.append(
            {
                "standard": std_key,
                "title": spec["title"],
                "completed_count": len(done),
                "required_count": len(req),
                "readiness_pct": round(100.0 * len(done) / max(len(req), 1), 1),
                "missing_artifacts": missing,
            }
        )

    overall_pct = round(100.0 * total_done / max(total_req, 1), 1)
    return {
        "device_name": device_name,
        "modality": modality,
        "device_class": device_class,
        "disclaimer": "Engineering DHF readiness draft aligned with FDA/ISO/IEC standards — not an FDA clearance or notified-body audit.",
        "overall_readiness_pct": overall_pct,
        "ide_submission_ready": overall_pct == 100.0,
        "completed_artifacts_count": total_done,
        "required_artifacts_count": total_req,
        "standards_breakdown": breakdown,
    }
