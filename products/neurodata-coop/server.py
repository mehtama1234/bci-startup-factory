"""Standalone Product: NeuroData Co-Op — House-Style Verification Server."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "neurodata-coop_pro", "name": "NeuroData Co-Op Team", "price_usd_mo": 799, "seats": 10, "features": ["Row-by-row CSV verification", "Interactive status strip & threshold gauge", "SHA-256 run receipt (example price, not live)"]},
    {"id": "neurodata-coop_ent", "name": "NeuroData Co-Op Enterprise", "price_usd_mo": 2899, "seats": 50, "features": ["Multi-site audit exports (planned)", "SSO & org isolation (planned)"]},
]


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/neurodata-coop/verify":
        total = max(0, int(body.get("total_rows", 0)))
        passed = max(0, int(body.get("passed_rows", 0)))
        blocked = max(0, int(body.get("blocked_rows", 0)))
        unclear = max(0, int(body.get("unclear_rows", 0)))
        pct = round((passed / total) * 100.0, 1) if total else 0.0
        ok = (blocked == 0 and unclear == 0 and total > 0) if True else (pct >= 100.0 and unclear == 0 and total > 0)
        proj = store.create_project(tid, actor, "NeuroData Co-Op", "neurodata-coop", "csv-check", 1)
        rec = store.record_run(tid, proj["project_id"], actor, "neurodata-coop_verify", body, {"passed": ok, "pass_pct": pct, "blocked": blocked, "unclear": unclear})
        store.record_usage(tid, actor, "neurodata-coop_verify", 1)
        return 200, {"ok": True, "passed": ok, "pass_pct": pct, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"]}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8342, data_dir: Path | None = None):
    return build_standalone_product_server("neurodata-coop", "NeuroData Co-Op", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8342"))
    srv = build_server(port=p)
    print(f"NeuroData Co-Op live on http://127.0.0.1:{p}/")
    srv.serve_forever()
