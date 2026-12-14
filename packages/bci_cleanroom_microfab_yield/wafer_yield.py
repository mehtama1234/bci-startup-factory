"""ISO Class 5 Cleanroom Thin-Film Wafer Yield & Lot Release Auditor (Package #164, MCP #174).

Audits microfabrication yield and chronic soak reliability for thin-film/silicon BCI electrode arrays:
  - Functional electrode site yield per die >= 95.0% & wafer die yield >= 70.0%
  - ISO Class 5 cleanroom particle count <= 3,520 particles/m^3 (>=0.5 um)
  - Accelerated ROS soak survival >= 5.0 equivalent years & 100% Lot DHR/CoA traceability
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_cleanroom_wafer_yield(
    lot_id: str = "WAFER-PI-2026-042",
    site_impedance_yield_pct: float = 97.6,
    wafer_die_yield_pct: float = 78.5,
    iso5_particles_per_m3: int = 1280,
    ros_soak_equiv_years: float = 6.2,
    dhr_coa_complete: bool = True,
) -> Dict[str, Any]:
    """Verify thin-film BCI wafer yield, ISO Class 5 cleanroom hygiene, and ROS soak longevity."""
    violations: List[str] = []
    if site_impedance_yield_pct < 95.0:
        violations.append(
            f"SITE_YIELD_LOW: Functional electrode site yield ({site_impedance_yield_pct:.1f}%) < 95.0% release spec."
        )
    if wafer_die_yield_pct < 70.0:
        violations.append(
            f"WAFER_YIELD_LOW: Good-die-per-wafer yield ({wafer_die_yield_pct:.1f}%) < 70.0% COGS sustainability floor."
        )
    if iso5_particles_per_m3 > 3520:
        violations.append(
            f"ISO5_CONTAMINATION: Cleanroom count ({iso5_particles_per_m3} /m3) exceeds ISO Class 5 limit (3,520 /m3)."
        )
    if ros_soak_equiv_years < 5.0:
        violations.append(
            f"ROS_SOAK_SHORT: Accelerated reactive-oxygen soak life ({ros_soak_equiv_years:.1f} yr) < 5.0 eq-yr minimum."
        )
    if not dhr_coa_complete:
        violations.append("DHR_TRACEABILITY_GAP: Incoming material CoA or Device History Record (21 CFR 820.184) incomplete.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.cleanroom_wafer_yield.v1",
        "lot_id": lot_id,
        "passed": passed,
        "verdict": "CLEANROOM_LOT_RELEASE_PASS" if passed else "CLEANROOM_LOT_QUARANTINE_HOLD",
        "fab_metrics": {
            "site_impedance_yield_pct": round(site_impedance_yield_pct, 2),
            "wafer_die_yield_pct": round(wafer_die_yield_pct, 2),
            "iso5_particles_per_m3": iso5_particles_per_m3,
            "ros_soak_equiv_years": round(ros_soak_equiv_years, 2),
            "dhr_coa_complete": dhr_coa_complete,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico cleanroom wafer lot-release and ROS soak gate; "
            "requires physical MEMS foundry inspection and QA lot-release sign-off."
        ),
    }
    payload["wafer_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
