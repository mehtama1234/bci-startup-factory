"""Pre-IDE Human Cadaver & Phantom Surgical Rehearsal Auditor (Package #153, MCP #162).

Audits human cadaveric implantation/explantation rehearsal gates required prior to FDA IDE FIH:
  - >= 3 independent neurosurgeons completed cadaver heads with 0 dural/vascular tears
  - Mean implantation time <= 90 min & clean explantation time <= 45 min with 0 lead fractures
  - Cranial flush-fit protrusion <= 1.5 mm above outer skull table (prevents scalp erosion)
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_cadaver_rehearsal(
    device_name: str = "SpikeLink-1024",
    independent_surgeons_n: int = 4,
    dural_or_vascular_tears: int = 0,
    mean_implant_minutes: float = 64.0,
    mean_explant_minutes: float = 28.0,
    explant_lead_fragmentation_events: int = 0,
    skull_protrusion_mm: float = 0.85,
) -> Dict[str, Any]:
    """Verify Pre-IDE cadaveric implantation, explantation, and cranial flush-fit ergonomics."""
    violations: List[str] = []
    if independent_surgeons_n < 3:
        violations.append(
            f"SURGEON_COHORT_SMALL: Only {independent_surgeons_n} independent neurosurgeon(s) tested (< 3 minimum)."
        )
    if dural_or_vascular_tears > 0:
        violations.append(
            f"DURAL_VASCULAR_INJURY: {dural_or_vascular_tears} dural/vascular tear(s) observed during cadaver rehearsal."
        )
    if mean_implant_minutes > 90.0:
        violations.append(
            f"IMPLANT_TIME_EXCESSIVE: Mean cadaver implant time ({mean_implant_minutes:.1f} min) > 90.0 min OR cap."
        )
    if mean_explant_minutes > 45.0 or explant_lead_fragmentation_events > 0:
        violations.append(
            f"EXPLANT_SAFETY_FAIL: Explant time ({mean_explant_minutes:.1f} min) > 45 min or {explant_lead_fragmentation_events} lead fracture(s)."
        )
    if skull_protrusion_mm > 1.5:
        violations.append(
            f"SCALP_EROSION_RISK: Cranial canister protrusion ({skull_protrusion_mm:.2f} mm) > 1.50 mm flush-fit limit."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.cadaver_rehearsal.v1",
        "device_name": device_name,
        "passed": passed,
        "verdict": "CADAVER_REHEARSAL_IDE_READY" if passed else "SURGICAL_REHEARSAL_HOLD",
        "rehearsal_metrics": {
            "independent_surgeons_n": independent_surgeons_n,
            "dural_or_vascular_tears": dural_or_vascular_tears,
            "mean_implant_minutes": round(mean_implant_minutes, 1),
            "mean_explant_minutes": round(mean_explant_minutes, 1),
            "explant_lead_fragmentation_events": explant_lead_fragmentation_events,
            "skull_protrusion_mm": round(skull_protrusion_mm, 2),
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico Pre-IDE cadaveric surgical rehearsal checklist; "
            "requires documented wet-lab cadaver reports signed by participating neurosurgeons."
        ),
    }
    payload["cadaver_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
