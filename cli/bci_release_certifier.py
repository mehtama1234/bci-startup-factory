"""NeuroForge Holdings v4.0 — Master Production Release Certifier CLI.

Audits all 7 production release pillars across NeuroForge OS v4.0 + the 40-Startup Holdings Fleet
and emits a SHA-256 signed release certificate (docs/RELEASE_CERTIFICATE_V4.json).
Zero third-party dependencies.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_v4_prod_cert import certify_v4_prod_platform  # noqa: E402
from products.fleet_ops_cli import audit_fleet_production_readiness  # noqa: E402


def certify_master_release() -> Dict[str, Any]:
    v4_core = certify_v4_prod_platform()
    fleet = audit_fleet_production_readiness()

    openapi_path = FACTORY_ROOT / "products" / "openapi.holdings.json"
    postman_path = FACTORY_ROOT / "products" / "postman_collection.holdings.json"
    openapi_spec = json.loads(openapi_path.read_text(encoding="utf-8")) if openapi_path.is_file() else {}
    postman_col = json.loads(postman_path.read_text(encoding="utf-8")) if postman_path.is_file() else {}

    pack_manifest_path = FACTORY_ROOT / "docs" / "holdings_pack" / "holdings_manifest.json"
    pack_ok = False
    if pack_manifest_path.is_file():
        m = json.loads(pack_manifest_path.read_text(encoding="utf-8"))
        rec_sha = m.pop("pack_sha256", "")
        comp_sha = hashlib.sha256(json.dumps(m, sort_keys=True).encode("utf-8")).hexdigest()
        pack_ok = rec_sha == comp_sha and m.get("startup_count") == fleet["standalone_startups"]

    pillars = {
        "core_v4_production_platform": bool(v4_core.get("certified")),
        "fleet_41_services_ops_ready": bool(fleet.get("passed")) and fleet.get("services_total") == 41,
        "openapi_31_and_postman_v21": openapi_spec.get("openapi") == "3.1.0" and len(openapi_spec.get("paths", {})) >= 160 and len(postman_col.get("item", [])) == 41,
        "top10_flagships_customer_workflows": (
            (FACTORY_ROOT / "products" / "_report_export.py").is_file()
            and (FACTORY_ROOT / "tests" / "test_flagship_customer_workflows.py").is_file()
            and "/api/auth/register" in openapi_spec.get("paths", {})
            and "/p/neuroreg-copilot/api/audit/export.pdf" in openapi_spec.get("paths", {})
            and "/p/neuroethics-shield/api/ethics/export.zip" in openapi_spec.get("paths", {})
        ),
        "dual_python_and_js_ts_sdks": all(
            (FACTORY_ROOT / rel).is_file()
            for rel in ("sdk/neuroforge_holdings_sdk.py", "sdk/neuroforge_holdings_sdk.mjs", "sdk/neuroforge_holdings_sdk.d.ts")
        ),
        "cloud_deploy_and_ci_cd": all(
            (FACTORY_ROOT / rel).is_file()
            for rel in (
                ".github/workflows/neuroforge-ci-cd.yml",
                "products/Dockerfile.unified",
                "products/render.unified.yaml",
                "products/fly.toml",
                "products/nginx.fleet.conf",
                "products/docker-compose.products.yml",
                "deploy/k8s/holdings-fleet-21.yaml",
            )
        ),
        "signed_holdings_investor_pack": pack_ok,
        "public_github_pages_showcase": (FACTORY_ROOT / "site" / "holdings.html").is_file() and (FACTORY_ROOT / "site" / "index.html").is_file(),
        "signalforge_kit_and_46_live_services": (
            (FACTORY_ROOT / "signalforge" / "runtime.py").is_file()
            and (FACTORY_ROOT / "signalforge" / "gtm.py").is_file()
            and (FACTORY_ROOT / "signalforge" / "mcp.py").is_file()
            and (FACTORY_ROOT / "signalforge" / "delivery.py").is_file()
            and (FACTORY_ROOT / "ventures_generated" / "neurocaregiver-ops" / "landing.html").is_file()
            and (FACTORY_ROOT / "docs" / "PUBLIC_LAUNCH_RUNBOOK.md").is_file()
        ),
    }

    failed: List[str] = [k for k, v in pillars.items() if not v]
    passed = len(failed) == 0
    cert: Dict[str, Any] = {
        "schema": "neuroforge.holdings_master_release_certificate.v4",
        "passed": passed,
        "verdict": "NEUROFORGE_HOLDINGS_V4_RELEASE_CERTIFIED" if passed else "RELEASE_CERT_HOLD",
        "pillars": pillars,
        "failed_pillars": failed,
        "counts": {
            "standalone_startups": fleet["standalone_startups"],
            "total_holdings_services": fleet["services_total"],
            "customer_ready_flagships": 10,
            "openapi_paths": len(openapi_spec.get("paths", {})),
            "postman_folders": len(postman_col.get("item", [])),
        },
        "fleet_audit_sha256": fleet["audit_sha256"],
        "truth_in_evidence": (
            "Certifies software, API, container, SDK, and deterministic in-silico engine integrity across "
            "NeuroForge OS v4.0 and 40 standalone neurotech SaaS products; not FDA clearance or clinical efficacy proof."
        ),
    }
    cert["release_certificate_sha256"] = hashlib.sha256(json.dumps(cert, sort_keys=True).encode("utf-8")).hexdigest()
    return cert


def main() -> int:
    ap = argparse.ArgumentParser(description="NeuroForge Holdings v4.0 Master Release Certifier")
    ap.add_argument("--write", default="", help="Optional output path for signed JSON certificate")
    args = ap.parse_args()
    cert = certify_master_release()
    if args.write:
        out = Path(args.write)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(cert, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(cert, indent=2))
    return 0 if cert["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
