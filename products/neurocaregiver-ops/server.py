"""Standalone Product: NeuroCaregiver Ops — House-Style Verification Server."""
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

PASS_THRESHOLD_PCT: float = 85.0
MAX_ROWS: int = 100_000

PRICING = [
    {"id": "neurocaregiver-ops_pro", "name": "NeuroCaregiver Ops Team", "price_usd_mo": 599, "seats": 10, "features": ["Row-by-row CSV verification", "Interactive status strip & threshold gauge", "SHA-256 run receipt (example price, not live)"]},
    {"id": "neurocaregiver-ops_ent", "name": "NeuroCaregiver Ops Enterprise", "price_usd_mo": 2199, "seats": 50, "features": ["Multi-site audit exports (planned)", "SSO & org isolation (planned)"]},
]


def _parse_non_negative_int(payload: Dict[str, Any], field: str) -> int:
    if field not in payload:
        return 0
    val = payload[field]
    if val is None or isinstance(val, bool):
        raise ValueError(f"invalid_{field}")
    if isinstance(val, int):
        n = val
    elif isinstance(val, float):
        if not math.isfinite(val) or not val.is_integer():
            raise ValueError(f"invalid_{field}")
        n = int(val)
    else:
        raise ValueError(f"invalid_{field}")
    if n < 0 or n > MAX_ROWS:
        raise ValueError(f"out_of_range_{field}")
    return n


def evaluate_caregiver_week(body: Any, threshold_pct: float = PASS_THRESHOLD_PCT) -> Dict[str, Any]:
    """Validate and evaluate weekly caregiver task counts against the 85% retention gate."""
    if not isinstance(body, dict):
        raise ValueError("payload_must_be_object")
    if isinstance(threshold_pct, bool) or not isinstance(threshold_pct, (int, float)) or not math.isfinite(threshold_pct) or not (0.0 < threshold_pct <= 100.0):
        raise ValueError("invalid_threshold_pct")

    total = _parse_non_negative_int(body, "total_rows")
    passed = _parse_non_negative_int(body, "passed_rows")
    blocked = _parse_non_negative_int(body, "blocked_rows")
    unclear = _parse_non_negative_int(body, "unclear_rows")

    row_sum = passed + blocked + unclear
    if row_sum != total:
        raise ValueError("row_counts_must_sum_to_total")

    pct = round((passed / total) * 100.0, 1) if total > 0 else 0.0
    if not math.isfinite(pct) or pct < 0.0 or pct > 100.0:
        raise ValueError("invalid_pass_pct")

    passed_gate = bool(total > 0 and unclear == 0 and pct >= threshold_pct)
    required_rows = math.ceil((threshold_pct / 100.0) * total) if total > 0 else 0
    headroom_rows = passed - required_rows

    return {
        "passed": passed_gate,
        "pass_pct": pct,
        "threshold_pct": float(threshold_pct),
        "total_rows": total,
        "passed_rows": passed,
        "blocked_rows": blocked,
        "unclear_rows": unclear,
        "required_rows": required_rows,
        "headroom_rows": headroom_rows,
    }


def _handle_api(method: str, path: str, body: Any, claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/neurocaregiver-ops/verify":
        try:
            result = evaluate_caregiver_week(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}
        proj = store.create_project(tid, actor, "NeuroCaregiver Ops", "neurocaregiver-ops", "csv-check", 1)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurocaregiver-ops_verify",
            body,
            {
                "passed": result["passed"],
                "pass_pct": result["pass_pct"],
                "blocked": result["blocked_rows"],
                "unclear": result["unclear_rows"],
            },
        )
        store.record_usage(tid, actor, "neurocaregiver-ops_verify", 1)
        return 200, {
            "ok": True,
            **result,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8341, data_dir: Path | None = None):
    srv = build_standalone_product_server("neurocaregiver-ops", "NeuroCaregiver Ops", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)
    try:
        srv.socket.listen(128)
    except OSError:
        pass
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8341"))
    srv = build_server(port=p)
    print(f"NeuroCaregiver Ops live on http://127.0.0.1:{p}/")
    srv.serve_forever()
