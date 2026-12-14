"""CNS Pharma Clinical Trial EEG/MEG/fNIRS Companion-Diagnostic Biomarker Auditor (Package #173, MCP #183).

Audits non-invasive neuro-biomarker platforms used for Phase II/III CNS pharma patient stratification:
  - Multi-site test-retest ICC >= 0.80 & cross-site harmonization CV <= 8.0%
  - Blinded central-reader usable epoch QC >= 95.0% & 21 CFR Part 11 audit trail active
  - Drug-response stratification effect-size enrichment lift >= 1.5x
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def audit_pharma_biomarker_cdx(
    assay_name: str = "NeuroStrat-EEG-Phase2-CDx",
    test_retest_icc: float = 0.88,
    cross_site_cv_pct: float = 4.6,
    usable_epoch_qc_pct: float = 97.2,
    effect_size_enrichment_lift_x: float = 1.85,
    part11_blinded_central_qc: bool = True,
) -> Dict[str, Any]:
    """Audit CNS pharma neuro-biomarker reliability, harmonization, 21 CFR Part 11 QC, and enrichment lift."""
    violations: List[str] = []
    if test_retest_icc < 0.80:
        violations.append(
            f"BIOMARKER_ICC_LOW: Longitudinal test-retest ICC ({test_retest_icc:.2f}) < 0.80 FDA BQP floor."
        )
    if cross_site_cv_pct > 8.0:
        violations.append(
            f"SITE_VARIANCE_HIGH: Cross-site headset harmonization CV ({cross_site_cv_pct:.1f}%) > 8.0% limit."
        )
    if usable_epoch_qc_pct < 95.0:
        violations.append(
            f"EPOCH_QC_LOW: Blinded central-reader usable recording yield ({usable_epoch_qc_pct:.1f}%) < 95.0%."
        )
    if effect_size_enrichment_lift_x < 1.5:
        violations.append(
            f"STRATIFICATION_LIFT_WEAK: Responder effect-size lift ({effect_size_enrichment_lift_x:.2f}x) < 1.50x target."
        )
    if not part11_blinded_central_qc:
        violations.append("PART11_QC_MISSING: 21 CFR Part 11 audit trail or blinded central QC is not enabled.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.pharma_biomarker_cdx.v1",
        "assay_name": assay_name,
        "passed": passed,
        "verdict": "PHARMA_BIOMARKER_CDX_READY" if passed else "BIOMARKER_QUALIFICATION_HOLD",
        "cdx_metrics": {
            "test_retest_icc": round(test_retest_icc, 3),
            "cross_site_cv_pct": round(cross_site_cv_pct, 2),
            "usable_epoch_qc_pct": round(usable_epoch_qc_pct, 2),
            "effect_size_enrichment_lift_x": round(effect_size_enrichment_lift_x, 2),
            "part11_blinded_central_qc": part11_blinded_central_qc,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico CNS pharma neuro-biomarker qualification audit; "
            "requires prospective clinical validation and FDA Biomarker Qualification Program / CDx review."
        ),
    }
    payload["cdx_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
