"""Standalone Product: NeuroSterile Explant Check — House-Style Verification Server."""
from __future__ import annotations

import math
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

MAX_ROW_COUNT = 10_000_000
MAX_TRANSIT_HOURS = 48.0
MAX_PEAK_TEMP_C = 15.0

PRICING = [
    {"id": "neuroexplant-chain_pro", "name": "NeuroSterile Explant Check Team", "price_usd_mo": 899, "seats": 10, "features": ["Row-by-row CSV status check", "Interactive status strip & threshold gauge", "SHA-256 run receipt (example price, not live)"]},
    {"id": "neuroexplant-chain_ent", "name": "NeuroSterile Explant Check Enterprise", "price_usd_mo": 3199, "seats": 50, "features": ["Multi-site audit exports (planned)", "SSO & org isolation (planned)"]},
]


def _parse_nonneg_int(body: Dict[str, Any], key: str) -> int:
    if key not in body:
        return 0
    val = body[key]
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"invalid_{key}")
    if not math.isfinite(val) or val < 0 or not float(val).is_integer():
        raise ValueError(f"invalid_{key}")
    ival = int(val)
    if ival > MAX_ROW_COUNT:
        raise ValueError(f"{key}_out_of_range")
    return ival


def _parse_optional_finite(body: Dict[str, Any], key: str, lo: float, hi: float) -> float | None:
    if key not in body or body[key] is None:
        return None
    val = body[key]
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"invalid_{key}")
    fval = float(val)
    if not math.isfinite(fval) or fval < lo or fval > hi:
        raise ValueError(f"invalid_{key}")
    return fval


def evaluate_explant_chain(body: Any) -> Dict[str, Any]:
    """Fail-closed evaluator for explant chain-of-custody verification."""
    if not isinstance(body, dict):
        raise ValueError("invalid_payload")
    total = _parse_nonneg_int(body, "total_rows")
    passed = _parse_nonneg_int(body, "passed_rows")
    blocked = _parse_nonneg_int(body, "blocked_rows")
    unclear = _parse_nonneg_int(body, "unclear_rows")
    if passed + blocked + unclear > total:
        raise ValueError("row_counts_exceed_total")

    transit_hours = _parse_optional_finite(body, "transit_hours", 0.0, 10_000.0)
    peak_temp_c = _parse_optional_finite(body, "peak_temp_c", -100.0, 200.0)

    unaccounted = total - (passed + blocked + unclear)
    effective_unclear = unclear + unaccounted
    pct = round((passed / total) * 100.0, 1) if total > 0 else 0.0

    cold_chain_ok = True
    if transit_hours is not None and transit_hours > MAX_TRANSIT_HOURS:
        cold_chain_ok = False
    if peak_temp_c is not None and peak_temp_c > MAX_PEAK_TEMP_C:
        cold_chain_ok = False

    ok = (
        total > 0
        and blocked == 0
        and effective_unclear == 0
        and passed == total
        and cold_chain_ok
    )
    return {
        "passed": ok,
        "pass_pct": pct,
        "total_rows": total,
        "passed_rows": passed,
        "blocked_rows": blocked,
        "unclear_rows": effective_unclear,
        "cold_chain_ok": cold_chain_ok,
    }


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/neuroexplant-chain/verify":
        try:
            res = evaluate_explant_chain(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}
        proj = store.create_project(tid, actor, "NeuroSterile Explant Check", "neuroexplant-chain", "csv-check", 1)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroexplant-chain_verify",
            body,
            {
                "passed": res["passed"],
                "pass_pct": res["pass_pct"],
                "blocked": res["blocked_rows"],
                "unclear": res["unclear_rows"],
                "cold_chain_ok": res["cold_chain_ok"],
            },
        )
        store.record_usage(tid, actor, "neuroexplant-chain_verify", 1)
        return 200, {
            "ok": True,
            "passed": res["passed"],
            "pass_pct": res["pass_pct"],
            "blocked_rows": res["blocked_rows"],
            "unclear_rows": res["unclear_rows"],
            "cold_chain_ok": res["cold_chain_ok"],
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8343, data_dir: Path | None = None):
    return build_standalone_product_server("neuroexplant-chain", "NeuroSterile Explant Check", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8343"))
    srv = build_server(port=p)
    print(f"NeuroSterile Explant Check live on http://127.0.0.1:{p}/")
    srv.serve_forever()
