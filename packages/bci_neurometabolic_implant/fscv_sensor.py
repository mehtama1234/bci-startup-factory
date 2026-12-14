"""Chronic Implantable Neurochemical (FSCV Dopamine/Serotonin) Sensor Drift & Fouling Auditor (Package #148, MCP #156).

Verifies real-time electrochemical neurochemical sensors for closed-loop Parkinson's/epilepsy BCIs:
  - 90-day biofouling sensitivity retention >= 65%
  - Selectivity ratio over interferents (ascorbate/DOPAC/pH) >= 10.0x
  - Limit of Detection (LOD) <= 25.0 nM for physiological phasic transients
  - Anodic switching potential <= 1.30 V (prevents chronic carbon-fiber etching/dissolution)
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_neurochemical_fscv(
    sensor_name: str = "DopaSense-Diamond-FSCV",
    target_analyte: str = "dopamine",
    sensitivity_retention_90d_pct: float = 78.5,
    interferent_selectivity_ratio: float = 16.5,
    limit_of_detection_nm: float = 12.0,
    anodic_switching_potential_v: float = 1.25,
    scan_rate_v_per_s: float = 400.0,
) -> Dict[str, Any]:
    """Verify chronic FSCV neurochemical sensor biofouling retention, selectivity, LOD, and etch safety."""
    violations: List[str] = []
    if sensitivity_retention_90d_pct < 65.0:
        violations.append(
            f"BIOFOULING_DRIFT_HIGH: 90-day sensitivity retention ({sensitivity_retention_90d_pct:.1f}%) < 65.0% chronic floor."
        )
    if interferent_selectivity_ratio < 10.0:
        violations.append(
            f"SELECTIVITY_LOW: Interferent selectivity ratio ({interferent_selectivity_ratio:.1f}x) < 10.0x minimum."
        )
    if limit_of_detection_nm > 25.0:
        violations.append(
            f"LOD_INSUFFICIENT: Limit of Detection ({limit_of_detection_nm:.1f} nM) > 25.0 nM physiological transient cap."
        )
    if anodic_switching_potential_v > 1.30:
        violations.append(
            f"ELECTRODE_ETCH_RISK: Anodic switching potential ({anodic_switching_potential_v:.2f} V) > 1.30 V carbon-etch limit."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.neurochemical_fscv.v1",
        "sensor_name": sensor_name,
        "target_analyte": target_analyte,
        "passed": passed,
        "verdict": "NEUROCHEMICAL_FSCV_PASS" if passed else "FSCV_FOULING_SELECTIVITY_HOLD",
        "sensor_metrics": {
            "sensitivity_retention_90d_pct": round(sensitivity_retention_90d_pct, 2),
            "interferent_selectivity_ratio": round(interferent_selectivity_ratio, 2),
            "limit_of_detection_nm": round(limit_of_detection_nm, 2),
            "anodic_switching_potential_v": round(anodic_switching_potential_v, 3),
            "scan_rate_v_per_s": round(scan_rate_v_per_s, 1),
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico FSCV electrochemical stability and selectivity verification; "
            "requires chronic in-vivo voltammetry calibration and histological validation."
        ),
    }
    payload["fscv_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
