"""Optogenetic & Sonogenetic Viral Vector (AAV) Biodistribution & Phototoxicity Auditor (Package #144, MCP #152).

Audits biological & optical/thermal safety for gene-therapy-assisted BCIs (optogenetics / sonogenetics):
  - AAV vector dose <= 1.0e13 vg/hemisphere & off-target DRG/systemic biodistribution <= 1.0%
  - Baseline neutralizing antibody (NAb) screening <= 1:5 titer & immunosuppression protocol active
  - Duty-cycled optical irradiance <= 10.0 mW/mm^2 & cortical/retinal thermal delta_T <= 1.5 C
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def audit_opto_sono_gene_safety(
    program_name: str = "OptoSight-ChrimsonR",
    vector_serotype: str = "AAV9-PHP.eB-CellSpecific",
    vector_dose_vg_per_hemisphere: float = 2.5e12,
    off_target_biodistribution_pct: float = 0.35,
    nab_exclusion_titer_ratio: int = 5,
    optical_irradiance_mw_mm2: float = 4.2,
    tissue_delta_t_c: float = 0.75,
    immunosuppression_taper_defined: bool = True,
) -> Dict[str, Any]:
    """Audit AAV biodistribution, NAb exclusion, and photothermal safety for optogenetic/sonogenetic BCIs."""
    violations: List[str] = []
    if vector_dose_vg_per_hemisphere > 1.0e13:
        violations.append(
            f"AAV_DOSE_EXCESSIVE: Dose ({vector_dose_vg_per_hemisphere:.2e} vg/hemi) exceeds 1.00e+13 toxicity ceiling."
        )
    if off_target_biodistribution_pct > 1.0:
        violations.append(
            f"OFF_TARGET_BIODIST_HIGH: Off-target systemic/DRG expression ({off_target_biodistribution_pct:.2f}%) > 1.00%."
        )
    if nab_exclusion_titer_ratio > 5:
        violations.append(
            f"NAB_EXCLUSION_LAX: Neutralizing antibody cutoff (1:{nab_exclusion_titer_ratio}) exceeds 1:5 immune-safety cap."
        )
    if optical_irradiance_mw_mm2 > 10.0:
        violations.append(
            f"PHOTOTOXICITY_RISK: Optical irradiance ({optical_irradiance_mw_mm2:.2f} mW/mm2) exceeds 10.0 mW/mm2 safe limit."
        )
    if tissue_delta_t_c > 1.5:
        violations.append(
            f"OPTICAL_THERMAL_HIGH: Opsin illumination heating ({tissue_delta_t_c:.2f} C) exceeds 1.50 C conservative limit."
        )
    if not immunosuppression_taper_defined:
        violations.append("IMMUNOSUPPRESSION_MISSING: Transient steroid/immunosuppression taper protocol not defined.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.opto_sono_gene_safety.v1",
        "program_name": program_name,
        "vector_serotype": vector_serotype,
        "passed": passed,
        "verdict": "OPTO_SONO_GENE_SAFETY_PASS" if passed else "GENE_VECTOR_SAFETY_HOLD",
        "safety_gates": {
            "vector_dose_vg_per_hemisphere": vector_dose_vg_per_hemisphere,
            "off_target_biodistribution_pct": round(off_target_biodistribution_pct, 3),
            "nab_exclusion_titer": f"1:{nab_exclusion_titer_ratio}",
            "optical_irradiance_mw_mm2": round(optical_irradiance_mw_mm2, 2),
            "tissue_delta_t_c": round(tissue_delta_t_c, 2),
            "immunosuppression_taper_defined": immunosuppression_taper_defined,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico CBER/CDRH combination-product gene-vector & photothermal screening gate; "
            "requires GLP NHP biodistribution/toxicology studies and FDA IND/IDE review."
        ),
    }
    payload["gene_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
