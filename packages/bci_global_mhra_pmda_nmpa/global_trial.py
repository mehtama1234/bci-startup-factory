"""Global Multi-Region Pivotal BCI Trial Harmonization Auditor (Package #154, MCP #163).

Audits single-protocol pivotal trial harmonization across US FDA IDE, EU MDR, UK MHRA, and Japan PMDA:
  - ISO 14155:2020 + ICH E6(R3) GCP unified eTMF compliance
  - Cross-language/cultural speech & cognitive endpoint parity >= 95%
  - Local demographic bridging cohort share >= 15% (for PMDA/regional acceptance)
  - Unified fatal/life-threatening SAE reporting SLA <= 24 hours across all 4 authorities
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def audit_global_multiregion_trial(
    trial_name: str = "NeuroForge Global Pivotal BCI-1",
    iso14155_ich_e6r3_compliant: bool = True,
    endpoint_semantic_parity_pct: float = 97.2,
    regional_bridging_cohort_pct: float = 18.5,
    unified_sae_reporting_hours: float = 18.0,
    regions_included: int = 4,
) -> Dict[str, Any]:
    """Audit simultaneous FDA/EU-MDR/MHRA/PMDA pivotal clinical trial harmonization."""
    violations: List[str] = []
    if not iso14155_ich_e6r3_compliant:
        violations.append("GCP_ISO14155_FAIL: Protocol lacks unified ISO 14155:2020 + ICH E6(R3) GCP compliance.")
    if endpoint_semantic_parity_pct < 95.0:
        violations.append(
            f"ENDPOINT_PARITY_LOW: Cross-language/cultural endpoint equivalence ({endpoint_semantic_parity_pct:.1f}%) < 95.0%."
        )
    if regional_bridging_cohort_pct < 15.0:
        violations.append(
            f"BRIDGING_COHORT_LOW: Regional demographic bridging share ({regional_bridging_cohort_pct:.1f}%) < 15.0% PMDA floor."
        )
    if unified_sae_reporting_hours > 24.0:
        violations.append(
            f"SAE_REPORTING_SLOW: Unified urgent SAE reporting SLA ({unified_sae_reporting_hours:.1f} h) > 24.0 h statutory limit."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.global_multiregion_trial.v1",
        "trial_name": trial_name,
        "regions_included": regions_included,
        "passed": passed,
        "verdict": "GLOBAL_MULTIREGION_TRIAL_READY" if passed else "GLOBAL_TRIAL_HARMONIZATION_HOLD",
        "harmonization": {
            "iso14155_ich_e6r3_compliant": iso14155_ich_e6r3_compliant,
            "endpoint_semantic_parity_pct": round(endpoint_semantic_parity_pct, 2),
            "regional_bridging_cohort_pct": round(regional_bridging_cohort_pct, 2),
            "unified_sae_reporting_hours": round(unified_sae_reporting_hours, 1),
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico multi-region clinical trial harmonization audit (FDA/EU-MDR/MHRA/PMDA); "
            "requires formal scientific advice meetings with each competent authority."
        ),
    }
    payload["global_trial_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
