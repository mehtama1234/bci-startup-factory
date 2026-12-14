"""Standalone Product #32: NeuroCochlear & Cranial REN Suite — Cochlear Insertion Force & Migraine/ADHD eTNS SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_cochlear_neuro import verify_cochlear_neuroprosthetic
from packages.bci_cranial_ren import verify_cranial_etns_and_ren
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "cochlear_pro", "name": "Auditory & REN Pro", "price_usd_mo": 799, "seats": 10, "features": ["Cochlear Scalar Translocation & CIS Latency Gate", "Class II Trigeminal eTNS & Migraine REN Dermal Cap", "SHA-256 Auditory/REN Verification Receipts"]},
    {"id": "cochlear_enterprise", "name": "Clinical Hearing Enterprise", "price_usd_mo": 2799, "seats": 50, "features": ["Multi-Device ENT & Neurology 510(k)/PMA Packs", "Dedicated PostgreSQL RLS & Audit Trail", "21 CFR Part 11 Compliance Ledger"]},
]


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/cochlear/verify":
        device = str(body.get("device_name", "AuriLink-CI24"))
        coch = verify_cochlear_neuroprosthetic(device_name=device, insertion_peak_force_mn=float(body.get("insertion_peak_force_mn", 18.5)))
        ren = verify_cranial_etns_and_ren(device_name=f"{device}-REN", peak_current_ma=float(body.get("peak_current_ma", 4.2)))
        auditory_safe = bool(coch["passed"] and ren["passed"])
        proj = store.create_project(tid, actor, device, "cochlear-ren", "Cochlear / eTNS REN", 22)
        rec = store.record_run(tid, proj["project_id"], actor, "neurocochlear_suite", body, {"auditory_safe": auditory_safe, "cochlear": coch, "cranial_ren": ren})
        store.record_usage(tid, actor, "cochlear_ren_verify", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "auditory_safe": auditory_safe, "cochlear": coch, "cranial_ren": ren}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8332, data_dir: Path | None = None):
    return build_standalone_product_server("neurocochlear-hear", "NeuroCochlear & Cranial REN Suite", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8332"))
    srv = build_server(port=p)
    print(f"NeuroCochlear & Cranial REN Suite live on http://127.0.0.1:{p}/")
    srv.serve_forever()
