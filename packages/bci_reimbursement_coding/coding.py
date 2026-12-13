"""CMS CPT/HCPCS/MS-DRG, NTAP, TCET & MAC LCD Payer Coding Engine (Package #125, MCP #133).

Models commercial BCI reimbursement viability: existing CPT Category I vs. Category III
code path, CMS NTAP add-on payment eligibility, CMS TCET Breakthrough coverage pathway,
and commercial prior-authorization denial risk. Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def model_payer_coding_and_lcd(
    device_name: str = "VenoLink Stent-16",
    fda_breakthrough_designated: bool = True,
    existing_cpt_category_i: bool = True,
    device_asp_usd: float = 34_000.0,
    ms_drg_base_payment_usd: float = 42_000.0,
    peer_reviewed_clinical_pubs: int = 3,
    prior_auth_denial_rate_pct: float = 18.0,
) -> Dict[str, Any]:
    """Model CMS NTAP/TCET reimbursement, CPT coding status, and payer adoption risk."""
    ntap_max_addon_usd = round(min(device_asp_usd * 0.65, 28_000.0), 2) if fda_breakthrough_designated else 0.0
    total_hospital_reimb_usd = round(float(ms_drg_base_payment_usd) + ntap_max_addon_usd, 2)
    hospital_headroom_usd = round(total_hospital_reimb_usd - float(device_asp_usd), 2)
    tcet_eligible = bool(fda_breakthrough_designated and int(peer_reviewed_clinical_pubs) >= 2)

    violations: List[str] = []
    if not existing_cpt_category_i and not tcet_eligible:
        violations.append("REIMBURSEMENT_VALLEY_OF_DEATH: No Category I CPT and not CMS TCET eligible.")
    if hospital_headroom_usd < 5_000.0:
        violations.append(f"UNDERWATER_DRG: Hospital headroom ${hospital_headroom_usd:,.0f} < $5,000 minimum OR/ICU margin.")
    if float(prior_auth_denial_rate_pct) > 35.0:
        violations.append(f"PRIOR_AUTH_BOTTLENECK: {prior_auth_denial_rate_pct}% denial rate > 35% commercial viability cap.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.payer_coding_lcd.v2",
        "device_name": device_name,
        "cpt_pathway": "Category I (Active)" if existing_cpt_category_i else "Category III (Tracking -> 3-5 yr Cat I)",
        "cms_tcet_eligible": tcet_eligible,
        "cms_ntap_max_addon_usd": ntap_max_addon_usd,
        "total_hospital_reimb_usd": total_hospital_reimb_usd,
        "hospital_headroom_usd": hospital_headroom_usd,
        "prior_auth_denial_rate_pct": prior_auth_denial_rate_pct,
        "passed": passed,
        "verdict": "PAYER_CODING_AND_NTAP_VIABLE" if passed else "REIMBURSEMENT_VALLEY_OF_DEATH_BLOCK",
        "violations": violations,
    }
