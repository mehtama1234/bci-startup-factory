"""Endovascular Stent-Electrode (Stentrode-Class) Hemodynamics & Venous Safety Gate.

Evaluates no-craniotomy endovascular BCI safety in the superior sagittal sinus or
cortical veins (pure Python stdlib, zero PyPI deps):
  1. Venous Lumen Obstruction / Stenosis Ratio <= 25.0% (preserves cerebral venous outflow).
  2. Dual Antiplatelet Therapy (DAPT) Endothelialization Window >= 90 days.
  3. Radial Outward Force Wall-Rupture Safety Factor >= 2.0x.
  4. Cath-Lab Fluoroscopy Cumulative Skin Radiation Dose <= 2.0 Gy.

TRUTH-IN-EVIDENCE: Analytical endovascular hemodynamic & procedural safety gate;
does NOT replace angiography, GLP ovine venous-sinus histopathology, or FDA IDE clearance.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_endovascular_bci(
    device_name: str = "VenoLink Stent-16",
    target_vessel: str = "superior_sagittal_sinus",
    vessel_diameter_mm: float = 4.2,
    stent_strut_obstruction_pct: float = 11.5,
    dapt_protocol_days: int = 180,
    radial_force_safety_factor: float = 2.8,
    fluoroscopy_skin_dose_gy: float = 0.85,
) -> Dict[str, Any]:
    """Verify endovascular stent-electrode venous patency, DAPT coverage, radial force, and cath-lab dose."""
    violations: List[str] = []

    if vessel_diameter_mm < 2.2:
        violations.append(
            f"VESSEL_DIAMETER_TOO_SMALL: {vessel_diameter_mm:.1f} mm < 2.2 mm minimum cortical vein lumen for safe stent deployment."
        )
    if stent_strut_obstruction_pct > 25.0:
        violations.append(
            f"VENOUS_STENOSIS_RISK: {stent_strut_obstruction_pct:.1f}% lumen obstruction > 25.0% cerebral venous outflow limit."
        )
    if dapt_protocol_days < 90:
        violations.append(
            f"DAPT_THROMBOSIS_WINDOW_SHORT: {dapt_protocol_days} days < 90 days minimum dual antiplatelet endothelialization window."
        )
    if radial_force_safety_factor < 2.0:
        violations.append(
            f"VENOUS_WALL_PERFORATION_RISK: Radial force safety factor {radial_force_safety_factor:.2f}x < 2.0x minimum."
        )
    if fluoroscopy_skin_dose_gy > 2.0:
        violations.append(
            f"FLUOROSCOPY_DOSE_EXCEEDED: {fluoroscopy_skin_dose_gy:.2f} Gy > 2.0 Gy deterministic skin radiation threshold."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-endovascular-bci.v1",
        "device_name": device_name,
        "target_vessel": target_vessel,
        "verdict": "PASS_ENDOVASCULAR_SAFE" if passed else "BLOCKED_VASCULAR_HAZARD",
        "passed": passed,
        "violations": violations,
        "hemodynamics_gate": {
            "vessel_diameter_mm": vessel_diameter_mm,
            "stent_strut_obstruction_pct": stent_strut_obstruction_pct,
            "max_obstruction_pct": 25.0,
            "radial_force_safety_factor": radial_force_safety_factor,
            "min_safety_factor": 2.0,
        },
        "procedural_and_dapt_gate": {
            "dapt_protocol_days": dapt_protocol_days,
            "min_dapt_days": 90,
            "fluoroscopy_skin_dose_gy": fluoroscopy_skin_dose_gy,
            "max_dose_gy": 2.0,
            "craniotomy_required": False,
        },
        "truth_in_evidence": (
            "In-silico endovascular stent-electrode hemodynamic and cath-lab procedural gate. "
            "Does NOT replace angiography, GLP animal venous patency trials, or FDA IDE clearance."
        ),
    }
    payload["endovascular_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
