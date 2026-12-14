"""Post-Explant Device Failure Analysis (SEM/EIS) & Tissue Forensics CAPA Auditor (Package #165, MCP #175).

Audits 21 CFR 820.198 / 803 chronic explant return-device failure analysis:
  - Biohazard chain-of-custody & non-destructive micro-CT completed
  - Post-explant EIS impedance drift ratio <= 2.5x vs pre-implant baseline
  - SEM dielectric crack/delamination incidence <= 1.0% of sites & CAPA turnaround <= 30 days
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def audit_explant_forensics(
    case_id: str = "EXPLANT-2026-009",
    chain_of_custody_and_microct_done: bool = True,
    eis_impedance_drift_ratio: float = 1.45,
    sem_delamination_site_pct: float = 0.4,
    capa_root_cause_days: int = 18,
) -> Dict[str, Any]:
    """Audit post-explant SEM/EIS failure analysis, chain-of-custody, and CAPA closure SLA."""
    violations: List[str] = []
    if not chain_of_custody_and_microct_done:
        violations.append("FORENSICS_CUSTODY_GAP: Explant biohazard chain-of-custody or non-destructive micro-CT missing.")
    if eis_impedance_drift_ratio > 2.5:
        violations.append(
            f"EIS_DRIFT_EXCESSIVE: Post-explant impedance drift ({eis_impedance_drift_ratio:.2f}x) > 2.50x chronic spec."
        )
    if sem_delamination_site_pct > 1.0:
        violations.append(
            f"SEM_DELAMINATION_FAIL: Dielectric cracking/delamination ({sem_delamination_site_pct:.2f}%) > 1.00% threshold."
        )
    if capa_root_cause_days > 30:
        violations.append(
            f"CAPA_SLA_OVERDUE: Root-cause forensics CAPA ({capa_root_cause_days} d) exceeds 30-day QMS closure target."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.explant_forensics.v1",
        "case_id": case_id,
        "passed": passed,
        "verdict": "EXPLANT_FORENSICS_CLOSED_PASS" if passed else "EXPLANT_FORENSICS_CAPA_HOLD",
        "forensics": {
            "chain_of_custody_and_microct_done": chain_of_custody_and_microct_done,
            "eis_impedance_drift_ratio": round(eis_impedance_drift_ratio, 2),
            "sem_delamination_site_pct": round(sem_delamination_site_pct, 2),
            "capa_root_cause_days": capa_root_cause_days,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico post-explant SEM/EIS forensics and CAPA checklist; "
            "requires accredited failure-analysis lab microscopy and QA complaint-file review."
        ),
    }
    payload["forensics_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
