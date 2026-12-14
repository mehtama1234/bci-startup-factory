"""Home-Use Patient & Caregiver Reliability, Donning/Doffing & Tele-BCI Auditor (Package #140, MCP #148).

Audits IEC 60601-1-11 home healthcare readiness and caregiver operational sustainability:
  - Caregiver setup / donning time <= 5.0 min & non-clinician setup success >= 95%
  - External coil/headpiece lateral misalignment tolerance >= 8.0 mm without link drop
  - 30-day home uptime >= 97.0% & remote tele-recalibration MTTR <= 15.0 min
  - IEC 60601-1-11 home electrical/IP22 ingress compliance
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def audit_home_caregiver_ops(
    system_name: str = "VenoLink Home Kit",
    caregiver_donning_minutes: float = 2.8,
    caregiver_first_try_success_pct: float = 97.5,
    coil_misalignment_tolerance_mm: float = 12.0,
    home_30day_uptime_pct: float = 98.4,
    remote_tele_mttr_minutes: float = 8.5,
    iec60601_1_11_ip22_compliant: bool = True,
) -> Dict[str, Any]:
    """Audit home-use caregiver ergonomics, link misalignment margin, and tele-BCI uptime."""
    violations: List[str] = []
    if caregiver_donning_minutes > 5.0:
        violations.append(
            f"DONNING_BURDEN_HIGH: Caregiver setup ({caregiver_donning_minutes:.1f} min) exceeds 5.0 min home-use threshold."
        )
    if caregiver_first_try_success_pct < 95.0:
        violations.append(
            f"CAREGIVER_USABILITY_LOW: Non-clinician setup success ({caregiver_first_try_success_pct:.1f}%) < 95.0%."
        )
    if coil_misalignment_tolerance_mm < 8.0:
        violations.append(
            f"COIL_ALIGNMENT_FRAGILE: External link misalignment tolerance ({coil_misalignment_tolerance_mm:.1f} mm) < 8.0 mm."
        )
    if home_30day_uptime_pct < 97.0:
        violations.append(
            f"HOME_UPTIME_LOW: 30-day home uptime ({home_30day_uptime_pct:.1f}%) below 97.0% assistive-tech floor."
        )
    if remote_tele_mttr_minutes > 15.0:
        violations.append(
            f"TELE_MTTR_SLOW: Remote tele-recalibration MTTR ({remote_tele_mttr_minutes:.1f} min) > 15.0 min SLA."
        )
    if not iec60601_1_11_ip22_compliant:
        violations.append("IEC60601_1_11_FAIL: External wearable controller fails Home Healthcare IP22/EMC standard.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.home_caregiver_ops.v1",
        "system_name": system_name,
        "passed": passed,
        "verdict": "HOME_CAREGIVER_OPS_PASS" if passed else "HOME_USE_BURDEN_HOLD",
        "metrics": {
            "caregiver_donning_minutes": round(caregiver_donning_minutes, 2),
            "caregiver_first_try_success_pct": round(caregiver_first_try_success_pct, 2),
            "coil_misalignment_tolerance_mm": round(coil_misalignment_tolerance_mm, 2),
            "home_30day_uptime_pct": round(home_30day_uptime_pct, 2),
            "remote_tele_mttr_minutes": round(remote_tele_mttr_minutes, 2),
            "iec60601_1_11_ip22_compliant": iec60601_1_11_ip22_compliant,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico home healthcare usability and tele-BCI reliability check; "
            "requires IEC 62366 summative human factors validation with real patients and caregivers."
        ),
    }
    payload["home_ops_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
