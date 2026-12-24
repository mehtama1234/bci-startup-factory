"""Standalone Product: NeuroVBC Outcomes — House-Style Verification Server."""
from __future__ import annotations

import math
import os
import sys
import threading
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PASS_THRESHOLD_PCT = 85.0
MAX_ROWS_LIMIT = 1_000_000
_STORE_LOCK = threading.RLock()

PRICING = [
    {"id": "neurovbc-outcomes_pro", "name": "NeuroVBC Outcomes Team", "price_usd_mo": 899, "seats": 10, "features": ["Row-by-row status check", "Tally bar against the 85% line", "Saved result with a SHA-256 fingerprint", "Example price, not live"]},
    {"id": "neurovbc-outcomes_ent", "name": "NeuroVBC Outcomes Enterprise", "price_usd_mo": 3199, "seats": 50, "features": ["Reports across several sites (planned, not built)", "Single sign-on and separate team spaces (planned, not built)", "Example price, not live"]},
]


def _parse_nonneg_int(body: Dict[str, Any], key: str, default: int = 0) -> int:
    if key not in body:
        return default
    val = body[key]
    if isinstance(val, bool) or val is None:
        raise ValueError(f"invalid_{key}")
    if isinstance(val, int):
        n = val
    elif isinstance(val, float):
        if not math.isfinite(val) or not val.is_integer():
            raise ValueError(f"invalid_{key}")
        n = int(val)
    else:
        raise ValueError(f"invalid_{key}")
    if n < 0 or n > MAX_ROWS_LIMIT:
        raise ValueError(f"out_of_range_{key}")
    return n


def evaluate_outcomes(
    total_rows: int,
    passed_rows: int,
    blocked_rows: int,
    unclear_rows: int,
    threshold_pct: float = PASS_THRESHOLD_PCT,
) -> Dict[str, Any]:
    """Pure, fail-closed VBC milestone batch evaluator."""
    for name, val in (
        ("total_rows", total_rows),
        ("passed_rows", passed_rows),
        ("blocked_rows", blocked_rows),
        ("unclear_rows", unclear_rows),
    ):
        if isinstance(val, bool) or not isinstance(val, int) or val < 0 or val > MAX_ROWS_LIMIT:
            raise ValueError(f"invalid_{name}")
    if isinstance(threshold_pct, bool) or not isinstance(threshold_pct, (int, float)) or not math.isfinite(threshold_pct):
        raise ValueError("invalid_threshold_pct")
    if threshold_pct <= 0.0 or threshold_pct > 100.0:
        raise ValueError("out_of_range_threshold_pct")

    accounted = passed_rows + blocked_rows + unclear_rows
    if accounted > total_rows:
        raise ValueError("row_counts_exceed_total")
    unaccounted = total_rows - accounted
    if unaccounted > 0:
        raise ValueError("unaccounted_rows")

    if total_rows == 0:
        return {
            "passed": False,
            "pass_pct": 0.0,
            "total_rows": 0,
            "passed_rows": 0,
            "blocked_rows": 0,
            "unclear_rows": 0,
            "threshold_pct": float(threshold_pct),
        }

    pct = round((passed_rows / total_rows) * 100.0, 1)
    meets_threshold = (passed_rows * 100.0) >= (threshold_pct * total_rows)
    ok = bool(total_rows > 0 and unclear_rows == 0 and unaccounted == 0 and meets_threshold)
    return {
        "passed": ok,
        "pass_pct": pct,
        "total_rows": total_rows,
        "passed_rows": passed_rows,
        "blocked_rows": blocked_rows,
        "unclear_rows": unclear_rows,
        "threshold_pct": float(threshold_pct),
    }


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/neurovbc-outcomes/verify":
        if not isinstance(body, dict):
            return 400, {"ok": False, "error": "body_must_be_object"}
        try:
            total = _parse_nonneg_int(body, "total_rows", 0)
            passed = _parse_nonneg_int(body, "passed_rows", 0)
            blocked = _parse_nonneg_int(body, "blocked_rows", 0)
            unclear = _parse_nonneg_int(body, "unclear_rows", 0)
            ev = evaluate_outcomes(total, passed, blocked, unclear)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}

        ok = ev["passed"]
        pct = ev["pass_pct"]
        with _STORE_LOCK:
            proj = store.create_project(tid, actor, "NeuroVBC Outcomes", "neurovbc-outcomes", "csv-check", 1)
            rec = store.record_run(
                tid,
                proj["project_id"],
                actor,
                "neurovbc-outcomes_verify",
                {"total_rows": total, "passed_rows": passed, "blocked_rows": blocked, "unclear_rows": unclear},
                {"passed": ok, "pass_pct": pct, "blocked": blocked, "unclear": unclear},
            )
            store.record_usage(tid, actor, "neurovbc-outcomes_verify", 1)
        return 200, {
            "ok": True,
            "passed": ok,
            "pass_pct": pct,
            "total_rows": total,
            "passed_rows": passed,
            "blocked_rows": blocked,
            "unclear_rows": unclear,
            "threshold_pct": PASS_THRESHOLD_PCT,
            "project_id": proj["project_id"],
            "run_id": rec["run_id"],
            "receipt_sha256": rec["receipt_sha256"],
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8345, data_dir: Path | None = None):
    srv = build_standalone_product_server("neurovbc-outcomes", "NeuroVBC Outcomes", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)
    srv.request_queue_size = 128
    try:
        srv.socket.listen(128)
    except OSError:
        pass
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8345"))
    srv = build_server(port=p)
    print(f"NeuroVBC Outcomes live on http://127.0.0.1:{p}/")
    srv.serve_forever()
