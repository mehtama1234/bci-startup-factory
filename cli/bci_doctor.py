"""NeuroForge OS 1-Command Platform Health Doctor (CLI + HTTP /api/doctor).

Verifies Python runtime, 140 MCP tools, 132 bci_* packages, 15 flagship startups,
30-probe live safety bench, zero-drift portal QA, cloud deploy pack, and signed
v2.0 Capstone Certificate in one deterministic check. Zero third-party dependencies.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from packages.bci_mcp.server import MCP_TOOL_SPECS
from packages.bci_fleet_bench import run_15_startup_live_bench
from packages.bci_prod_auth import audit_production_readiness
from packages.bci_qa import audit_portal_and_routes
from packages.bci_v2_capstone_cert import certify_v2_140_tool_platform
from packages.bci_150_sesqui_cert import certify_150_tool_platform
from packages.bci_v3_northstar_cert import certify_v3_160_tool_northstar
from packages.bci_v33_170_milestone import certify_170_tool_platform
from packages.bci_v36_180_milestone import certify_180_tool_platform
from packages.bci_v4_prod_cert import certify_v4_prod_platform


def run_platform_doctor() -> Dict[str, Any]:
    """Execute full NeuroForge OS platform health & release readiness check."""
    bci_pkgs = sorted(p.name for p in (ROOT / "packages").iterdir() if p.is_dir() and p.name.startswith("bci_"))
    startups = sorted(p.name for p in (ROOT / "apps").iterdir() if p.is_dir() and (p / "server.py").is_file())

    bench = run_15_startup_live_bench(ROOT)
    prod = audit_production_readiness(ROOT)
    qa = audit_portal_and_routes()
    cap = certify_v2_140_tool_platform()
    cap150 = certify_150_tool_platform()
    cap160 = certify_v3_160_tool_northstar()
    cap170 = certify_170_tool_platform()
    cap180 = certify_180_tool_platform()
    cap_v4 = certify_v4_prod_platform()
    has_pyproject = (ROOT / "pyproject.toml").is_file()

    checks = {
        "python_3_11_plus": sys.version_info >= (3, 11),
        "mcp_tools_ge_188": len(MCP_TOOL_SPECS) >= 188,
        "bci_packages_ge_179": len(bci_pkgs) >= 179,
        "flagship_startups_ge_15": len(startups) >= 15,
        "fleet_30_probe_bench_pass": bench["all_gates_verified"],
        "portal_zero_drift_qa_pass": qa["passed"],
        "cloud_prod_pack_ready": prod["passed"] and has_pyproject,
        "v2_capstone_certified": cap["certified"],
        "v23_150_sesqui_certified": cap150["certified"],
        "v3_northstar_160_certified": cap160["certified"],
        "v33_170_milestone_certified": cap170["certified"],
        "v36_180_milestone_certified": cap180["certified"],
        "v4_prod_saas_certified": cap_v4["certified"],
    }
    healthy = all(checks.values())
    return {
        "schema": "neuroforge.platform_doctor.v2",
        "healthy": healthy,
        "verdict": "NEUROFORGE_OS_DOCTOR_ALL_GREEN" if healthy else "NEUROFORGE_OS_DOCTOR_ATTENTION_NEEDED",
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "counts": {
            "bci_domain_packages": len(bci_pkgs),
            "mcp_tools_total": len(MCP_TOOL_SPECS),
            "flagship_startups": len(startups),
            "frontier_companies_mapped": 60,
        },
        "checks": checks,
        "bench_sha256": bench["certificate_sha256"],
        "capstone_sha256": cap["certificate_sha256"],
        "sesqui_150_sha256": cap150["certificate_sha256"],
        "v3_northstar_160_sha256": cap160["certificate_sha256"],
        "v33_170_sha256": cap170["certificate_sha256"],
        "v36_180_sha256": cap180["certificate_sha256"],
        "v4_prod_sha256": cap_v4["certificate_sha256"],
    }


def main() -> int:
    report = run_platform_doctor()
    print(json.dumps(report, indent=2))
    return 0 if report["healthy"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
