"""Standalone Product: NeuroData Co-Op — House-Style Verification Server."""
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

MAX_ROWS = 10_000_000
_WRITE_LOCK = threading.Lock()

PRICING = [
    {"id": "neurodata-coop_pro", "name": "NeuroData Co-Op Team", "price_usd_mo": 799, "seats": 10, "features": ["Row-by-row CSV verification", "Interactive status strip & threshold gauge", "SHA-256 run receipt (example price, not live)"]},
    {"id": "neurodata-coop_ent", "name": "NeuroData Co-Op Enterprise", "price_usd_mo": 2899, "seats": 50, "features": ["Multi-site audit exports (planned)", "SSO & org isolation (planned)"]},
]


def _parse_non_negative_int(body: Dict[str, Any], key: str, default: int = 0) -> int:
    if key not in body:
        return default
    val = body[key]
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValueError(f"invalid_{key}")
    if val < 0 or val > MAX_ROWS:
        raise ValueError(f"out_of_range_{key}")
    return val


def evaluate_consent_gate(body: Any) -> Dict[str, Any]:
    """Pure consent-log gate evaluator with strict fail-closed invariants."""
    if not isinstance(body, dict):
        raise ValueError("body_must_be_object")
    total = _parse_non_negative_int(body, "total_rows", 0)
    passed = _parse_non_negative_int(body, "passed_rows", 0)
    blocked = _parse_non_negative_int(body, "blocked_rows", 0)
    unclear = _parse_non_negative_int(body, "unclear_rows", 0)

    if passed + blocked + unclear != total:
        raise ValueError("row_counts_mismatch")

    pct = round((passed / total) * 100.0, 1) if total > 0 else 0.0
    if not math.isfinite(pct):
        raise ValueError("non_finite_pass_pct")
    pct = max(0.0, min(100.0, pct))

    ok = (total > 0) and (blocked == 0) and (unclear == 0) and (passed == total) and (pct >= 100.0)
    return {
        "passed": ok,
        "pass_pct": pct,
        "total_rows": total,
        "passed_rows": passed,
        "blocked_rows": blocked,
        "unclear_rows": unclear,
    }


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/neurodata-coop/verify":
        try:
            verdict = evaluate_consent_gate(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}
        with _WRITE_LOCK:
            proj = store.create_project(tid, actor, "NeuroData Co-Op", "neurodata-coop", "csv-check", 1)
            rec = store.record_run(
                tid,
                proj["project_id"],
                actor,
                "neurodata-coop_verify",
                {
                    "total_rows": verdict["total_rows"],
                    "passed_rows": verdict["passed_rows"],
                    "blocked_rows": verdict["blocked_rows"],
                    "unclear_rows": verdict["unclear_rows"],
                },
                {
                    "passed": verdict["passed"],
                    "pass_pct": verdict["pass_pct"],
                    "blocked": verdict["blocked_rows"],
                    "unclear": verdict["unclear_rows"],
                },
            )
            store.record_usage(tid, actor, "neurodata-coop_verify", 1)
        return 200, {
            "ok": True,
            "passed": verdict["passed"],
            "pass_pct": verdict["pass_pct"],
            "total_rows": verdict["total_rows"],
            "passed_rows": verdict["passed_rows"],
            "blocked_rows": verdict["blocked_rows"],
            "unclear_rows": verdict["unclear_rows"],
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8342, data_dir: Path | None = None):
    srv = build_standalone_product_server("neurodata-coop", "NeuroData Co-Op", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)
    srv.request_queue_size = 128
    _orig_handle_error = srv.handle_error

    def _clean_handle_error(request: Any, client_address: Any) -> None:
        exc = sys.exc_info()[1]
        if isinstance(exc, (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)):
            return
        _orig_handle_error(request, client_address)

    srv.handle_error = _clean_handle_error  # type: ignore[method-assign]
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8342"))
    srv = build_server(port=p)
    print(f"NeuroData Co-Op live on http://127.0.0.1:{p}/")
    srv.serve_forever()
