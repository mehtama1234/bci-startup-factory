"""NeuroForge OS v4.0 1-Command Production Launch Preflight Checker (`neuroforge-preflight`).

Verifies all 5 production SaaS pillars (modular router/WSGI, storage/migrations, RBAC/JWT guard,
unified /workspace-v4 UI, K8s/Nginx ops pack) + Health Doctor + v4.0 platform certificate.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cli.bci_doctor import run_platform_doctor
from packages.bci_v4_prod_cert import audit_prod_saas_readiness, certify_v4_prod_platform


def main() -> int:
    prod = audit_prod_saas_readiness(str(ROOT))
    cert = certify_v4_prod_platform()
    doc = run_platform_doctor()
    ready = bool(prod["passed"] and cert["certified"] and doc["healthy"])
    out = {
        "schema": "neuroforge.prod_preflight.v4",
        "production_launch_ready": ready,
        "verdict": "NEUROFORGE_V4_PROD_PREFLIGHT_PASS" if ready else "V4_PREFLIGHT_HOLD",
        "prod_saas_pillars": prod["pillars"],
        "v4_cert_verdict": cert["verdict"],
        "doctor_verdict": doc["verdict"],
        "counts": doc["counts"],
    }
    print(json.dumps(out, indent=2))
    return 0 if ready else 1


if __name__ == "__main__":
    raise SystemExit(main())
