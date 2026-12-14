"""Hospital Neuro-OR Reimbursement, Prior-Auth & Center-of-Excellence Ops Engine (Package #138, MCP #146).

Models post-approval BCI commercial adoption bottlenecks:
  - Hospital per-case contribution margin (MS-DRG/APC + CMS NTAP - device ASP - OR cost)
  - CMS-0057-F electronic prior-authorization turnaround SLA (<= 14 days) & appeal overturn rate (>= 65%)
  - Field Clinical Engineer (FCE) staffing scalability & manufacturer gross margin (>= 65%)
  - Center-of-Excellence (CoE) annual breakeven volume (<= 12 cases/yr)
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def model_hospital_reimburse_ops(
    program_name: str = "NeuroForge CoE Launch",
    device_asp_usd: float = 38_000.0,
    device_cogs_usd: float = 9_500.0,
    hospital_drg_plus_ntap_usd: float = 64_500.0,
    hospital_or_and_stay_cost_usd: float = 19_500.0,
    prior_auth_turnaround_days: float = 9.0,
    appeal_overturn_rate_pct: float = 74.0,
    patients_per_fce: int = 20,
    coe_fixed_setup_usd: float = 48_000.0,
) -> Dict[str, Any]:
    """Model hospital CoE reimbursement margin, prior-auth SLA, and manufacturer commercial scalability."""
    hosp_margin_per_case = round(hospital_drg_plus_ntap_usd - device_asp_usd - hospital_or_and_stay_cost_usd, 2)
    fce_cost_per_patient = round(165_000.0 / max(1, patients_per_fce), 2)
    mfg_gross_margin_pct = round(
        ((device_asp_usd - device_cogs_usd - fce_cost_per_patient * 0.4) / max(1.0, device_asp_usd)) * 100.0, 2
    )
    coe_breakeven_cases = (
        round(coe_fixed_setup_usd / hosp_margin_per_case, 1) if hosp_margin_per_case > 0 else 999.0
    )

    violations: List[str] = []
    if hosp_margin_per_case <= 0.0:
        violations.append(
            f"HOSPITAL_UNDERWATER: Hospital loses ${abs(hosp_margin_per_case):,.0f}/case; VAC will reject device."
        )
    if coe_breakeven_cases > 12.0:
        violations.append(
            f"COE_BREAKEVEN_HIGH: Hospital needs {coe_breakeven_cases:.1f} cases/yr to break even (> 12.0 cap)."
        )
    if prior_auth_turnaround_days > 14.0:
        violations.append(
            f"PRIOR_AUTH_SLA_BREACH: Prior-auth turnaround ({prior_auth_turnaround_days:.1f} d) exceeds 14-day CMS-0057-F target."
        )
    if appeal_overturn_rate_pct < 65.0:
        violations.append(
            f"APPEAL_OVERTURN_LOW: Commercial denial appeal overturn rate ({appeal_overturn_rate_pct:.1f}%) < 65.0%."
        )
    if mfg_gross_margin_pct < 65.0:
        violations.append(
            f"MFG_MARGIN_LOW: Manufacturer gross margin after FCE support ({mfg_gross_margin_pct:.1f}%) < 65.0% medtech floor."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.hospital_reimburse_ops.v1",
        "program_name": program_name,
        "passed": passed,
        "verdict": "HOSPITAL_REIMBURSE_OPS_READY" if passed else "COMMERCIAL_ADOPTION_HOLD",
        "economics": {
            "hospital_margin_per_case_usd": hosp_margin_per_case,
            "coe_breakeven_cases_per_yr": coe_breakeven_cases,
            "manufacturer_gross_margin_pct": mfg_gross_margin_pct,
            "fce_annual_support_per_patient_usd": fce_cost_per_patient,
            "prior_auth_turnaround_days": round(prior_auth_turnaround_days, 1),
            "appeal_overturn_rate_pct": round(appeal_overturn_rate_pct, 1),
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico hospital VAC economics and CMS-0057-F prior-authorization operational model; "
            "actual reimbursement depends on payer LCDs, MAC jurisdiction, and hospital contract rates."
        ),
    }
    payload["reimburse_ops_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
