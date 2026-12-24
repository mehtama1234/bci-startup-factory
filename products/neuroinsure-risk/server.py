"""Standalone Product: NeuroInsure Risk Desk — House-Style Verification Server."""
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

PASS_THRESHOLD_PCT = 90.0
MAX_ROWS = 1_000_000
_DB_LOCK = threading.Lock()

PRICING = [
    {"id": "neuroinsure-risk_pro", "name": "NeuroInsure Risk Desk Team", "price_usd_mo": 999, "seats": 10, "features": ["Row-by-row CSV count against the 90% line", "Status tiles and 90% ruler", "Run number and tamper check (example price, not live)"]},
    {"id": "neuroinsure-risk_ent", "name": "NeuroInsure Risk Desk Enterprise", "price_usd_mo": 3499, "seats": 50, "features": ["Multi-site audit exports (planned)", "SSO & org isolation (planned)"]},
]


def _parse_nonneg_int(body: Dict[str, Any], field: str) -> int:
    if field not in body:
        return 0
    val = body[field]
    if val is None or isinstance(val, bool):
        raise ValueError(f"{field}_must_be_nonneg_int")
    if isinstance(val, int):
        out = val
    elif isinstance(val, float):
        if not math.isfinite(val) or not val.is_integer():
            raise ValueError(f"{field}_must_be_finite_int")
        out = int(val)
    else:
        raise ValueError(f"{field}_must_be_nonneg_int")
    if out < 0 or out > MAX_ROWS:
        raise ValueError(f"{field}_out_of_range")
    return out


def evaluate_gate(total: int, passed: int, blocked: int, unclear: int) -> Dict[str, Any]:
    """Fail-closed bench-test verification gate against the fixed 90% pass line."""
    for name, val in (("total_rows", total), ("passed_rows", passed), ("blocked_rows", blocked), ("unclear_rows", unclear)):
        if isinstance(val, bool) or not isinstance(val, int) or val < 0 or val > MAX_ROWS:
            raise ValueError(f"{name}_invalid")
    if passed + blocked + unclear != total:
        raise ValueError("row_counts_mismatch_total")
    pct = round((passed / total) * 100.0, 1) if total > 0 else 0.0
    pct = max(0.0, min(100.0, pct))
    ok = (total > 0) and (unclear == 0) and (passed * 100.0 >= total * PASS_THRESHOLD_PCT)
    return {
        "passed": ok,
        "pass_pct": pct,
        "total_rows": total,
        "passed_rows": passed,
        "blocked_rows": blocked,
        "unclear_rows": unclear,
    }


def evaluate_verify_payload(body: Any) -> Tuple[int, Dict[str, Any]]:
    """Validate incoming JSON payload and evaluate the risk verification gate."""
    if not isinstance(body, dict):
        return 400, {"ok": False, "error": "body_must_be_object"}
    try:
        total = _parse_nonneg_int(body, "total_rows")
        passed = _parse_nonneg_int(body, "passed_rows")
        blocked = _parse_nonneg_int(body, "blocked_rows")
        unclear = _parse_nonneg_int(body, "unclear_rows")
        result = evaluate_gate(total, passed, blocked, unclear)
    except ValueError as exc:
        return 400, {"ok": False, "error": str(exc)}
    return 200, result


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/neuroinsure-risk/verify":
        status, res = evaluate_verify_payload(body)
        if status != 200:
            return status, res
        with _DB_LOCK:
            proj = store.create_project(tid, actor, "NeuroInsure Risk Desk", "neuroinsure-risk", "csv-check", 1)
            rec = store.record_run(
                tid,
                proj["project_id"],
                actor,
                "neuroinsure-risk_verify",
                body,
                {"passed": res["passed"], "pass_pct": res["pass_pct"], "blocked": res["blocked_rows"], "unclear": res["unclear_rows"]},
            )
            store.record_usage(tid, actor, "neuroinsure-risk_verify", 1)
        return 200, {
            "ok": True,
            "passed": res["passed"],
            "pass_pct": res["pass_pct"],
            "total_rows": res["total_rows"],
            "passed_rows": res["passed_rows"],
            "blocked_rows": res["blocked_rows"],
            "unclear_rows": res["unclear_rows"],
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8344, data_dir: Path | None = None):
    srv = build_standalone_product_server("neuroinsure-risk", "NeuroInsure Risk Desk", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)
    srv.request_queue_size = 128
    try:
        srv.socket.listen(128)
    except OSError:
        pass
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8344"))
    srv = build_server(port=p)
    print(f"NeuroInsure Risk Desk live on http://127.0.0.1:{p}/")
    srv.serve_forever()
