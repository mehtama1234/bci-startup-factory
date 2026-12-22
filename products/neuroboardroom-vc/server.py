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
    {"id": "board_pro", "name": "Founder Boardroom (planned, example price, not live)", "price_usd_mo": 699, "seats": 10, "features": ["Planned: cash runway, grant share and founder ownership check", "Planned: investor memo summary drafted by a computer model (not an investor decision)", "Planned: saved records (not built yet)"]},
    {"id": "board_enterprise", "name": "Venture Partner (planned, example price, not live)", "price_usd_mo": 2499, "seats": 50, "features": ["Planned: summaries across many startups", "Planned: exports for fund investors (not built yet)", "Planned: separate data storage per fund (not built yet)"]},
]


# Optional number inputs from the page. Missing or invalid values fall back to the example defaults.
_RUNWAY_FIELDS = {
    "equity_raised_usd_m": (float, 0.0, 1000.0),
    "non_dilutive_grants_usd_m": (float, 0.0, 1000.0),
    "monthly_net_burn_usd_m": (float, 0.05, 100.0),
    "months_to_next_fda_milestone": (int, 1, 60),
    "founder_ownership_post_series_a_pct": (float, 0.0, 100.0),
    "burn_multiple": (float, 0.0, 10.0),
}


def _runway_inputs(body: Dict[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for key, (cast, lo, hi) in _RUNWAY_FIELDS.items():
        if key not in body or body[key] is None or body[key] == "":
            continue
        try:
            val = cast(float(body[key]))
        except (TypeError, ValueError):
            continue
        if val != val or val < lo or val > hi:
            continue
        out[key] = val
    return out


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/boardroom/memo":
        startup = str(body.get("startup_name", "VenoLink Stent-16"))
        runway = model_bci_venture_runway(startup_name=startup, **_runway_inputs(body))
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
