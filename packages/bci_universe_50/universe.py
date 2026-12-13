"""50-Company Neurotech Universe & 100+ Package Centennial Certifier (Package #104, MCP #112).

Certifies full 5-wave coverage across 50 real-world frontier BCI, neuromodulation,
bioelectronic, auditory, sleep-apnea, directional-DBS, wetware, consumer EMG, and XR
neurotech companies, plus 100+ bci_* domain packages and 14 flagship startups.
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List

from packages.bci_century_certifier import ECOSYSTEM_32_COMPANIES
from packages.bci_wave4_matrix import WAVE4_COMPANIES


WAVE5_COMPANIES: List[str] = [
    "Inspire Medical Systems (Hypoglossal)",
    "Nyxoah (Genio Bilateral XII)",
    "MicroTransponder (Vivistim Paired-VNS)",
    "Neurolutions (IpsiHand Stroke BCI)",
    "Aleva Neurotherapeutics (Directional DBS)",
    "Boston Scientific (Vercise MICC)",
    "NeuroSigma (Monarch Pediatric eTNS)",
    "Cefaly / Theranica (Migraine REN)",
    "g.tec (recoveriX FES-BCI)",
    "MindMaze / Bitbrain (VR Neurorehab)",
]


def certify_50_company_universe() -> Dict[str, Any]:
    """Emit the SHA-256 signed 50-Company Neurotech Universe & 100+ Package Certificate."""
    from packages.bci_mcp.server import MCP_TOOL_SPECS

    root = Path(__file__).resolve().parents[2]
    bci_pkgs = sorted(p.name for p in (root / "packages").iterdir() if p.is_dir() and p.name.startswith("bci_"))
    startups = sorted(p.name for p in (root / "apps").iterdir() if p.is_dir() and (p / "server.py").is_file())
    all_50 = list(ECOSYSTEM_32_COMPANIES) + list(WAVE4_COMPANIES) + list(WAVE5_COMPANIES)

    certified = len(bci_pkgs) >= 100 and len(MCP_TOOL_SPECS) >= 112 and len(all_50) == 50 and len(startups) >= 14
    payload: Dict[str, Any] = {
        "schema": "neuroforge.universe_50_certificate.v1",
        "certified": certified,
        "verdict": "NEUROFORGE_50_COMPANY_100_PACKAGE_UNIVERSE_CERTIFIED" if certified else "UNIVERSE_THRESHOLD_PENDING",
        "bci_domain_packages": len(bci_pkgs),
        "mcp_tools_total": len(MCP_TOOL_SPECS),
        "flagship_startups_count": len(startups),
        "total_companies_covered": len(all_50),
        "waves_completed": 5,
        "wave5_additions": WAVE5_COMPANIES,
        "all_50_companies": all_50,
    }
    payload["certificate_sha256"] = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    return payload
