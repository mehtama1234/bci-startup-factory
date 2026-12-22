"""Standalone Product #35: NeuroHD-tDCS FEM & OR Workflow Cloud (prototype).

Compares two typed numbers (target field strength, added operating-room minutes)
against fixed rules. It does not run an MRI-based head model (MRI-FEM is planned, not built).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_hdtcs_fem import verify_hdtcs_efield_montage
from packages.bci_or_human_factors import verify_or_surgical_workflow
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "hdtcs_pro", "name": "NeuroMod Plan Check Pro", "price_usd_mo": 799, "seats": 10, "features": ["HD-tCS field strength and focus rule check (MRI-FEM head model: not built yet)", "Added operating-room time check (sterile-field and learning-curve checks: not built yet)", "SHA-256 Montage & Workflow Receipts"]},
    {"id": "hdtcs_enterprise", "name": "Academic & Clinical Enterprise", "price_usd_mo": 2699, "seats": 40, "features": ["Multi-site HD-tCS and operating-room reports (not built yet)", "Dedicated PostgreSQL RLS (not built yet) & FDA 510(k)/IDE exports (not built yet)", "21 CFR Part 11 signed modeling ledger (not built yet)"]},
]


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/hdtcs/verify":
        system = str(body.get("system_name", "Example-Montage-32"))
        fem = verify_hdtcs_efield_montage(system_name=system, target_efield_v_m=float(body.get("target_efield_v_m", 0.48)))
        or_wf = verify_or_surgical_workflow(procedure_name=f"{system} Deployment", added_or_minutes=float(body.get("added_or_minutes", 34.0)))
        modeling_ready = bool(fem["passed"] and or_wf["passed"])
        proj = store.create_project(tid, actor, system, "hdtcs-or-wf", "HD-tCS FEM / OR Workflow", 32)
        rec = store.record_run(tid, proj["project_id"], actor, "neurohdtcs_suite", body, {"modeling_ready": modeling_ready, "hdtcs_fem": fem, "or_workflow": or_wf})
        store.record_usage(tid, actor, "hdtcs_fem_verify", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "modeling_ready": modeling_ready, "hdtcs_fem": fem, "or_workflow": or_wf}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8335, data_dir: Path | None = None):
    return build_standalone_product_server("neurohdtcs-fem", "NeuroHD-tDCS FEM & OR Workflow Cloud", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8335"))
    srv = build_server(port=p)
    print(f"NeuroHD-tDCS FEM & OR Workflow Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
