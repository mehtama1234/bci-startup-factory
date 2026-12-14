"""ISO 10993 Biocompatibility & Chronic CNS Tissue Response Auditor (Package #136, MCP #144).

Evaluates biological safety endpoints for permanent (>30 day) CNS implants vs surface BCIs:
  - ISO 10993-5 Cytotoxicity (cell viability >= 70%)
  - ISO 10993-10 / 10993-23 Sensitization & Intracutaneous Reactivity
  - ISO 10993-11 / USP <85> Endotoxin (CSF-contacting <= 0.06 EU/mL & <= 2.15 EU/device)
  - ISO 10993-6 Chronic CNS Implantation (GFAP astrogliosis rim <= 100 um, NeuN >= 80%)
  - ISO 10993-18 Extractables/Leachables Toxicological Margin of Safety (MoS >= 1.0)
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def audit_iso10993_biocompat(
    device_name: str = "SpikeLink-1024",
    contact_category: str = "permanent_cns_implant",
    cytotoxicity_viability_pct: float = 92.0,
    sensitization_irritation_pass: bool = True,
    endotoxin_eu_per_ml: float = 0.02,
    endotoxin_eu_per_device: float = 0.45,
    gfap_glial_rim_um: float = 52.0,
    neun_survival_pct: float = 88.5,
    extractables_mos: float = 3.4,
    genotoxicity_pass: bool = True,
) -> Dict[str, Any]:
    """Audit ISO 10993 biological safety matrix for CNS/wearable BCI devices."""
    violations: List[str] = []
    is_cns = "cns" in contact_category.lower() or "implant" in contact_category.lower()

    if cytotoxicity_viability_pct < 70.0:
        violations.append(
            f"ISO10993_5_CYTOTOX_FAIL: L929 cell viability ({cytotoxicity_viability_pct:.1f}%) below 70.0% pass floor."
        )
    if not sensitization_irritation_pass:
        violations.append("ISO10993_10_23_FAIL: Sensitization or intracutaneous reactivity grade exceeded threshold.")
    if is_cns and endotoxin_eu_per_ml > 0.06:
        violations.append(
            f"USP85_CSF_ENDOTOXIN_FAIL: Endotoxin ({endotoxin_eu_per_ml:.3f} EU/mL) exceeds 0.06 EU/mL CSF-contact limit."
        )
    if is_cns and endotoxin_eu_per_device > 2.15:
        violations.append(
            f"USP85_DEVICE_ENDOTOXIN_FAIL: Endotoxin ({endotoxin_eu_per_device:.2f} EU/device) exceeds 2.15 EU/device CNS limit."
        )
    if is_cns and gfap_glial_rim_um > 100.0:
        violations.append(
            f"ISO10993_6_GLIOSIS_FAIL: Chronic GFAP astrogliosis encapsulation ({gfap_glial_rim_um:.1f} um) > 100.0 um limit."
        )
    if is_cns and neun_survival_pct < 80.0:
        violations.append(
            f"ISO10993_6_NEUN_FAIL: Peri-electrode NeuN neuronal density ({neun_survival_pct:.1f}%) < 80.0% preservation floor."
        )
    if extractables_mos < 1.0:
        violations.append(
            f"ISO10993_18_TRA_FAIL: Extractables/leachables Toxicological Margin of Safety ({extractables_mos:.2f}) < 1.0."
        )
    if is_cns and not genotoxicity_pass:
        violations.append("ISO10993_3_GENOTOX_FAIL: Bacterial reverse mutation / mouse lymphoma genotoxicity assay failed.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.iso10993_biocompat.v1",
        "device_name": device_name,
        "contact_category": contact_category,
        "passed": passed,
        "verdict": "ISO10993_BIOCOMPAT_PASS" if passed else "ISO10993_BIOCOMPAT_HOLD",
        "endpoints": {
            "iso10993_5_viability_pct": round(cytotoxicity_viability_pct, 2),
            "iso10993_10_23_pass": sensitization_irritation_pass,
            "usp85_endotoxin_eu_per_ml": round(endotoxin_eu_per_ml, 4),
            "usp85_endotoxin_eu_per_device": round(endotoxin_eu_per_device, 3),
            "iso10993_6_gfap_rim_um": round(gfap_glial_rim_um, 2),
            "iso10993_6_neun_survival_pct": round(neun_survival_pct, 2),
            "iso10993_18_extractables_mos": round(extractables_mos, 2),
            "iso10993_3_genotoxicity_pass": genotoxicity_pass,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico ISO 10993 Biological Evaluation Plan (BEP) endpoint checker; "
            "requires GLP-accredited ISO 17025 biocompatibility lab reports prior to FDA IDE submission."
        ),
    }
    payload["biocompat_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
