"""Living Human Brain Organoid / Wetware MEA Perfusion & ISSCR Ethics Auditor (Package #175, MCP #185).

Audits wetware biocomputing & neural organoid MEA platforms:
  - Microfluidic perfusion oxygenation pO2 >= 40 mmHg & necrotic core fraction <= 10.0%
  - Continuous viable firing duration >= 30 days & closed-loop plasticity latency <= 50 ms
  - ISSCR ethical oversight & donor iPSC informed consent verified
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def audit_organoid_wetware_mea(
    platform_name: str = "BioCompute-Organoid-MEA64",
    perfusion_po2_mmhg: float = 54.0,
    necrotic_core_pct: float = 4.2,
    viable_firing_days: int = 60,
    closed_loop_latency_ms: float = 22.0,
    isscr_ethics_and_ipsc_consent: bool = True,
) -> Dict[str, Any]:
    """Audit neural organoid MEA oxygenation, longevity, closed-loop latency, and ISSCR ethics."""
    violations: List[str] = []
    if perfusion_po2_mmhg < 40.0:
        violations.append(
            f"HYPOXIA_RISK: Perfusion oxygenation ({perfusion_po2_mmhg:.1f} mmHg) < 40.0 mmHg metabolic floor."
        )
    if necrotic_core_pct > 10.0:
        violations.append(
            f"NECROTIC_CORE_HIGH: Organoid necrotic core ({necrotic_core_pct:.1f}%) > 10.0% viability limit."
        )
    if viable_firing_days < 30:
        violations.append(
            f"LONGEVITY_SHORT: Spontaneous firing stability ({viable_firing_days} d) < 30-day platform minimum."
        )
    if closed_loop_latency_ms > 50.0:
        violations.append(
            f"PLASTICITY_LAG_HIGH: Closed-loop stimulus-feedback latency ({closed_loop_latency_ms:.1f} ms) > 50.0 ms."
        )
    if not isscr_ethics_and_ipsc_consent:
        violations.append("ISSCR_ETHICS_FAIL: Missing ISSCR neural organoid oversight or documented donor iPSC consent.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.organoid_wetware_mea.v1",
        "platform_name": platform_name,
        "passed": passed,
        "verdict": "ORGANOID_WETWARE_MEA_PASS" if passed else "WETWARE_VIABILITY_ETHICS_HOLD",
        "wetware_metrics": {
            "perfusion_po2_mmhg": round(perfusion_po2_mmhg, 1),
            "necrotic_core_pct": round(necrotic_core_pct, 2),
            "viable_firing_days": viable_firing_days,
            "closed_loop_latency_ms": round(closed_loop_latency_ms, 1),
            "isscr_ethics_and_ipsc_consent": isscr_ethics_and_ipsc_consent,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico neural organoid perfusion and ISSCR governance check; "
            "requires wet-lab bioreactor assays and institutional ESCRO/IRB oversight."
        ),
    }
    payload["organoid_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
