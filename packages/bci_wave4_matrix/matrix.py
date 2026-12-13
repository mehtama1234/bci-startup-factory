"""40-Company Cross-Wave Neurotech Ecosystem Matrix (Package #98, MCP #106).

Synthesizes all 40 real-world frontier neurotech leaders across Waves 1-4
(Brain, Vascular, Spinal, Retinal, V1 Cortical, BBB Drug-Delivery, Vagus,
Cochlear, ECAP SCS, Sacral, Baroreflex, SAINT TMS, Home tDCS, REM, Consumer EMG,
Wetware MEA, and XR-AAC).
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List

from packages.bci_century_certifier import ECOSYSTEM_32_COMPANIES


WAVE4_COMPANIES: List[str] = [
    "Carthera (SonoCloud-9 BBB)",
    "Insightec (Exablate Neuro)",
    "Second Sight / Cortigent (Orion V1)",
    "Pixium / Bionic Vision Tech",
    "Axonics / Neuspera (Sacral SNM)",
    "CVRx (Barostim)",
    "Ceryx Medical (RSA CPG)",
    "Prophetic (Halo REM)",
]


def get_40_company_neurotech_matrix() -> Dict[str, Any]:
    """Return the complete 40-company 4-wave NeuroForge OS neurotech coverage matrix."""
    all_40 = list(ECOSYSTEM_32_COMPANIES) + list(WAVE4_COMPANIES)
    return {
        "schema": "neuroforge.40_company_matrix.v1",
        "total_companies_covered": len(all_40),
        "waves": 4,
        "wave4_additions": WAVE4_COMPANIES,
        "all_companies": all_40,
        "verdict": "NEUROFORGE_40_COMPANY_ECOSYSTEM_COVERED",
    }
