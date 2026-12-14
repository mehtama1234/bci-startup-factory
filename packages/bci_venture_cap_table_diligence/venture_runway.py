"""BCI Venture Cap-Table, Non-Dilutive NIH BRAIN/ARPA-H Grant & FIH Runway Simulator (Package #157, MCP #166).

Models BCI startup capital efficiency across the 5-year pre-IDE valley of death:
  - Non-dilutive NIH BRAIN / SBIR / ARPA-H funding share >= 20% of pre-IDE R&D
  - Post-financing cash runway >= 18 months to next FDA milestone (Q-Sub / IDE / FIH)
  - Combined founder ownership post-Series A >= 40% & burn multiple <= 1.6x
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def model_bci_venture_runway(
    startup_name: str = "VenoLink Stent-16",
    equity_raised_usd_m: float = 22.0,
    non_dilutive_grants_usd_m: float = 7.5,
    monthly_net_burn_usd_m: float = 0.95,
    months_to_next_fda_milestone: int = 20,
    founder_ownership_post_series_a_pct: float = 46.5,
    burn_multiple: float = 1.25,
) -> Dict[str, Any]:
    """Model BCI venture non-dilutive grant leverage, runway to FDA milestone, and founder dilution."""
    total_capital = equity_raised_usd_m + non_dilutive_grants_usd_m
    non_dilutive_share_pct = round((non_dilutive_grants_usd_m / max(0.1, total_capital)) * 100.0, 2)
    runway_months = round(total_capital / max(0.05, monthly_net_burn_usd_m), 1)
    milestone_buffer_months = round(runway_months - months_to_next_fda_milestone, 1)

    violations: List[str] = []
    if non_dilutive_share_pct < 20.0:
        violations.append(
            f"GRANT_LEVERAGE_LOW: Non-dilutive NIH/ARPA-H share ({non_dilutive_share_pct:.1f}%) < 20.0% capital-efficiency target."
        )
    if runway_months < 18.0 or milestone_buffer_months < 3.0:
        violations.append(
            f"RUNWAY_SHORT: Runway ({runway_months:.1f} mo) leaves only {milestone_buffer_months:.1f} mo buffer past FDA milestone."
        )
    if founder_ownership_post_series_a_pct < 40.0:
        violations.append(
            f"FOUNDER_DILUTION_SEVERE: Founder ownership post-Series A ({founder_ownership_post_series_a_pct:.1f}%) < 40.0%."
        )
    if burn_multiple > 1.6:
        violations.append(
            f"BURN_MULTIPLE_HIGH: R&D burn multiple ({burn_multiple:.2f}x) exceeds 1.60x disciplined medtech ceiling."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.bci_venture_runway.v1",
        "startup_name": startup_name,
        "passed": passed,
        "verdict": "BCI_VENTURE_RUNWAY_INVESTABLE" if passed else "VENTURE_RUNWAY_DILUTION_HOLD",
        "capital_model": {
            "total_capital_usd_m": round(total_capital, 2),
            "non_dilutive_share_pct": non_dilutive_share_pct,
            "runway_months": runway_months,
            "milestone_buffer_months": milestone_buffer_months,
            "founder_ownership_post_series_a_pct": round(founder_ownership_post_series_a_pct, 2),
            "burn_multiple": round(burn_multiple, 2),
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico BCI venture capital efficiency and non-dilutive grant runway model; "
            "not financial, tax, or investment advice."
        ),
    }
    payload["venture_runway_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
