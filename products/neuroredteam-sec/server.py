"""Standalone Product #38: NeuroRedTeam Adversarial & Neural Security Desk — 8-Attack Red-Team Gauntlet & 524B SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_redteam import run_adversarial_bci_redteam
from packages.bci_security import audit_fda_524b_cybersecurity
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "redteam_pro", "name": "RedTeam Pro", "price_usd_mo": 999, "seats": 10, "features": ["8-Attack Physical/ML/Crypto BCI Red-Team Gauntlet", "FDA Section 524B Threat Model & RF Link Auditor", "SHA-256 Adversarial Defense Receipts"]},
    {"id": "redteam_enterprise", "name": "Cyber Defense Enterprise", "price_usd_mo": 3499, "seats": 50, "features": ["Continuous CI/CD Implant Red-Team Automation", "Dedicated PostgreSQL RLS & FDA 524B Evidence Packs", "21 CFR Part 11 Signed Security Ledger"]},
]


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/redteam/run":
        modality = str(body.get("modality", "intracortical"))
        gauntlet = run_adversarial_bci_redteam()
        sec = audit_fda_524b_cybersecurity(device_name=f"RedTeam-{modality}", modality=modality)
        defense_passed = bool(gauntlet["gauntlet_passed"] and sec["fda_524b_rta_ready"])
        proj = store.create_project(tid, actor, f"RedTeam-{modality}", "cyber-redteam", "Adversarial BCI Defense", 8)
        rec = store.record_run(tid, proj["project_id"], actor, "neuroredteam_suite", body, {"defense_passed": defense_passed, "gauntlet": gauntlet, "fda_524b": sec})
        store.record_usage(tid, actor, "redteam_gauntlet", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "defense_passed": defense_passed, "gauntlet": gauntlet, "fda_524b": sec}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8338, data_dir: Path | None = None):
    return build_standalone_product_server("neuroredteam-sec", "NeuroRedTeam Adversarial Security Desk", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8338"))
    srv = build_server(port=p)
    print(f"NeuroRedTeam Adversarial Security Desk live on http://127.0.0.1:{p}/")
    srv.serve_forever()
