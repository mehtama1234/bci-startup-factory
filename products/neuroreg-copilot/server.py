"""Standalone Product #1: NeuroReg Copilot — FDA 524B Cyber, ISO 10993 & eSTAR RegOps SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_cyber_524b import audit_fda_524b_cybersecurity
from packages.bci_fda_estar_export import generate_fda_estar_manifest
from packages.bci_iso10993_biocompat import audit_iso10993_biocompat
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "regops_pro", "name": "RegOps Pro", "price_usd_mo": 499, "seats": 5, "features": ["Unlimited 524B Cyber Audits", "CycloneDX 1.5 SBOM Export", "ISO 10993 BEP Checker"]},
    {"id": "regops_enterprise", "name": "RegOps Enterprise", "price_usd_mo": 1999, "seats": 25, "features": ["Multi-Device FDA eSTAR Packs", "Dedicated PostgreSQL RLS", "21 CFR Part 11 Audit Trail"]},
]


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/audit/bundle":
        device = str(body.get("device_name", "SpikeLink-1024"))
        cyber = audit_fda_524b_cybersecurity(
            device_name=device,
            telemetry_cipher=str(body.get("telemetry_cipher", "AES-256-GCM")),
            critical_unpatched_cves=int(body.get("critical_unpatched_cves", 0)),
        )
        bio = audit_iso10993_biocompat(
            device_name=device,
            cytotoxicity_viability_pct=float(body.get("cytotoxicity_viability_pct", 92.0)),
            endotoxin_eu_per_ml=float(body.get("endotoxin_eu_per_ml", 0.02)),
        )
        estar = generate_fda_estar_manifest(startup_slug=device.lower().replace(" ", "-"))
        proj = store.create_project(tid, actor, device, "implantable", "FDA Pre-Sub / IDE", 64)
        rec = store.record_run(tid, proj["project_id"], actor, "neuroreg_full_bundle", body, {"passed": cyber["passed"] and bio["passed"], "cyber": cyber, "biocompat": bio, "estar": estar})
        store.record_usage(tid, actor, "regops_bundle", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "all_passed": cyber["passed"] and bio["passed"], "cyber_524b": cyber, "iso10993": bio, "estar_manifest": estar}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8301, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neuroreg-copilot",
        product_name="NeuroReg Copilot",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8301"))
    srv = build_server(port=p)
    print(f"NeuroReg Copilot live on http://127.0.0.1:{p}/")
    srv.serve_forever()
