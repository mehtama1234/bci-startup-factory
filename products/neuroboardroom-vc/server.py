"""Standalone Product #40: NeuroBoardroom PitchRoom & Cap-Table OS — Venture Runway, Non-Dilutive Grants & IC Memo SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_boardroom_diligence import generate_boardroom_ic_memo
from packages.bci_storage import SQLiteProjectStore
from packages.bci_venture_cap_table_diligence import model_bci_venture_runway
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "board_pro", "name": "Founder Boardroom Pro", "price_usd_mo": 699, "seats": 10, "features": ["Series A/B Cap-Table, Burn-Multiple & NIH/ARPA-H Runway", "Automated Investment Committee (IC) Diligence Memo", "SHA-256 Signed Boardroom Data Room Receipts"]},
    {"id": "board_enterprise", "name": "Venture Partner Enterprise", "price_usd_mo": 2499, "seats": 50, "features": ["Multi-Portfolio Medtech VC IC Memo & Runway Desk", "Dedicated PostgreSQL RLS & LP Reporting Exports", "21 CFR Part 11 Signed Diligence Ledger"]},
]


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/boardroom/memo":
        startup = str(body.get("startup_name", "VenoLink Stent-16"))
        runway = model_bci_venture_runway(startup_name=startup)
        memo = generate_boardroom_ic_memo(startup_name=startup)
        ic_ready = bool(runway["passed"] and len(memo.get("ic_memo_sha256", "")) == 64)
        proj = store.create_project(tid, actor, startup, "venture-boardroom", "Series A/B IC & Runway", 1)
        rec = store.record_run(tid, proj["project_id"], actor, "neuroboardroom_suite", body, {"ic_ready": ic_ready, "venture_runway": runway, "ic_memo_sha256": memo.get("ic_memo_sha256")})
        store.record_usage(tid, actor, "boardroom_ic_memo", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "ic_ready": ic_ready, "venture_runway": runway, "ic_memo": memo}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8340, data_dir: Path | None = None):
    return build_standalone_product_server("neuroboardroom-vc", "NeuroBoardroom PitchRoom & Cap-Table OS", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8340"))
    srv = build_server(port=p)
    print(f"NeuroBoardroom PitchRoom & Cap-Table OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
