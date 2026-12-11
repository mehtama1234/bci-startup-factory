"""Pre-Deploy Readiness Checker for GitHub Pages, Render, and Docker deployments."""
from __future__ import annotations

import json
import sys
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_certifier import certify_foundry_release
from packages.bci_qa import audit_portal_and_routes


def main() -> int:
    required_files = [
        "gateway.py",
        "render.yaml",
        "deploy/Dockerfile",
        "deploy/docker-compose.prod.yml",
        "deploy/init-rls.sql",
        ".github/workflows/bci-factory-ci.yml",
        ".github/workflows/deploy-pages.yml",
        "site/index.html",
        "site/whitepaper.html",
        "site/deck.html",
        "site/one-pager.html",
    ]
    missing = [f for f in required_files if not (FACTORY_ROOT / f).is_file()]
    cert = certify_foundry_release()
    qa = audit_portal_and_routes()
    ready = (len(missing) == 0) and cert["certified"] and qa["passed"]
    print(
        json.dumps(
            {
                "deploy_ready": ready,
                "missing_files": missing,
                "release_verdict": cert["verdict"],
                "portal_qa_verdict": qa["verdict"],
                "mcp_tools_total": cert["counts"]["mcp_tools_total"],
            },
            indent=2,
        )
    )
    return 0 if ready else 1


if __name__ == "__main__":
    raise SystemExit(main())
