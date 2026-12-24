"""Standalone Product #40: NeuroBoardroom PitchRoom & Cap-Table OS — Venture Runway, Non-Dilutive Grants & IC Memo SaaS."""
from __future__ import annotations

import io
import json
import math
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
from server.middleware import make_request_id

PRICING = [
    {"id": "board_pro", "name": "Founder Boardroom (planned, example price, not live)", "price_usd_mo": 699, "seats": 10, "features": ["Planned: cash runway, grant share and founder ownership check", "Planned: investor memo summary drafted by a computer model (not an investor decision)", "Planned: saved records (not built yet)"]},
    {"id": "board_enterprise", "name": "Venture Partner (planned, example price, not live)", "price_usd_mo": 2499, "seats": 50, "features": ["Planned: summaries across many startups", "Planned: exports for fund investors (not built yet)", "Planned: separate data storage per fund (not built yet)"]},
]

# Gate thresholds (single source of truth for validation & defense-in-depth checks).
MIN_NON_DILUTIVE_SHARE_PCT = 20.0
MIN_RUNWAY_MONTHS = 18.0
MIN_MILESTONE_BUFFER_MONTHS = 3.0
MIN_FOUNDER_OWNERSHIP_PCT = 40.0
MAX_BURN_MULTIPLE = 1.6
MAX_BODY_BYTES = 1_048_576
DEFAULT_STARTUP_NAME = "VenoLink Stent-16"

# Numeric fields accepted by /api/boardroom/memo. Omitted fields use model defaults;
# explicitly provided invalid, boolean, non-finite, negative, or out-of-range values return HTTP 400.
_RUNWAY_FIELDS = {
    "equity_raised_usd_m": (float, 0.0, 1000.0),
    "non_dilutive_grants_usd_m": (float, 0.0, 1000.0),
    "monthly_net_burn_usd_m": (float, 0.05, 100.0),
    "months_to_next_fda_milestone": (int, 1, 60),
    "founder_ownership_post_series_a_pct": (float, 0.0, 100.0),
    "burn_multiple": (float, 0.0, 10.0),
}


def _reject_non_finite(token: str) -> Any:
    raise ValueError(f"non_finite_json_token:{token}")


def validate_runway_inputs(body: Any) -> Tuple[str, Dict[str, Any]]:
    """Strictly validate request payload for /api/boardroom/memo. Never fail open on bad values."""
    if not isinstance(body, dict):
        raise ValueError("request_body_must_be_json_object")

    if "startup_name" in body:
        raw_name = body["startup_name"]
        if not isinstance(raw_name, str):
            raise ValueError("invalid_startup_name: must be a non-empty string")
        startup_name = raw_name.strip()
        if not startup_name or len(startup_name) > 200:
            raise ValueError("invalid_startup_name: must be 1 to 200 characters")
    else:
        startup_name = DEFAULT_STARTUP_NAME

    out: Dict[str, Any] = {}
    for key, (cast, lo, hi) in _RUNWAY_FIELDS.items():
        if key not in body:
            continue
        raw = body[key]
        if raw is None or isinstance(raw, bool):
            raise ValueError(f"invalid_{key}: must be a finite number between {lo} and {hi}")
        if isinstance(raw, str):
            raw = raw.strip()
            if not raw:
                raise ValueError(f"invalid_{key}: empty value is not allowed")
        elif not isinstance(raw, (int, float)):
            raise ValueError(f"invalid_{key}: must be a finite number between {lo} and {hi}")
        try:
            fval = float(raw)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f"invalid_{key}: must be a finite number between {lo} and {hi}") from exc
        if not math.isfinite(fval):
            raise ValueError(f"invalid_{key}: non-finite values are not allowed")
        if fval < lo or fval > hi:
            raise ValueError(f"invalid_{key}: must be between {lo} and {hi}")
        if cast is int:
            if fval != math.floor(fval):
                raise ValueError(f"invalid_{key}: must be a whole integer between {lo} and {hi}")
            out[key] = int(fval)
        else:
            out[key] = float(fval)

    return startup_name, out


def evaluate_boardroom_gate(startup_name: str, runway_kwargs: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate venture runway and IC memo gates with defense-in-depth invariant checks."""
    runway = model_bci_venture_runway(startup_name=startup_name, **runway_kwargs)
    memo = generate_boardroom_ic_memo(startup_name=startup_name)

    cm = runway.get("capital_model") or {}
    numeric_keys = (
        "total_capital_usd_m",
        "non_dilutive_share_pct",
        "runway_months",
        "milestone_buffer_months",
        "founder_ownership_post_series_a_pct",
        "burn_multiple",
    )
    finite_ok = all(
        isinstance(cm.get(k), (int, float))
        and not isinstance(cm.get(k), bool)
        and math.isfinite(float(cm[k]))
        for k in numeric_keys
    )
    if not finite_ok:
        gate_ok = False
    else:
        gate_ok = (
            float(cm["non_dilutive_share_pct"]) >= MIN_NON_DILUTIVE_SHARE_PCT
            and float(cm["runway_months"]) >= MIN_RUNWAY_MONTHS
            and float(cm["milestone_buffer_months"]) >= MIN_MILESTONE_BUFFER_MONTHS
            and float(cm["founder_ownership_post_series_a_pct"]) >= MIN_FOUNDER_OWNERSHIP_PCT
            and float(cm["burn_multiple"]) <= MAX_BURN_MULTIPLE
        )

    passed = bool(runway.get("passed")) and gate_ok
    runway["passed"] = passed
    if not passed:
        runway["verdict"] = "VENTURE_RUNWAY_DILUTION_HOLD"
    ic_ready = bool(passed and len(str(memo.get("ic_memo_sha256", ""))) == 64)
    return {"ic_ready": ic_ready, "venture_runway": runway, "ic_memo": memo}


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/boardroom/memo":
        try:
            startup, validated = validate_runway_inputs(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}
        res = evaluate_boardroom_gate(startup, validated)
        runway = res["venture_runway"]
        memo = res["ic_memo"]
        ic_ready = res["ic_ready"]
        proj = store.create_project(tid, actor, startup, "venture-boardroom", "Series A/B IC & Runway", 1)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroboardroom_suite",
            body,
            {"ic_ready": ic_ready, "venture_runway": runway, "ic_memo_sha256": memo.get("ic_memo_sha256")},
        )
        store.record_usage(tid, actor, "boardroom_ic_memo", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "ic_ready": ic_ready,
            "venture_runway": runway,
            "ic_memo": memo,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8340, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        "neuroboardroom-vc",
        "NeuroBoardroom PitchRoom & Cap-Table OS",
        PRICING,
        PRODUCT_DIR / "index.html",
        _handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    # Increase OS listen backlog for concurrent Windows/Linux bursts.
    srv.request_queue_size = 128
    try:
        srv.socket.listen(128)
    except OSError:
        pass

    handler_cls = srv.RequestHandlerClass
    orig_dispatch = handler_cls._dispatch

    def _hardened_dispatch(self: Any, method: str) -> None:
        req_id = make_request_id(self.headers.get("X-Request-Id", ""))
        if method == "POST":
            raw_clen = (self.headers.get("Content-Length") or "0").strip()
            try:
                clen = int(raw_clen)
            except ValueError:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
                return
            if clen < 0 or clen > MAX_BODY_BYTES:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
                return
            if clen > 0:
                raw_body = self.rfile.read(clen)
                try:
                    parsed = json.loads(raw_body.decode("utf-8"), parse_constant=_reject_non_finite)
                except Exception:
                    self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                    return
                if not isinstance(parsed, dict):
                    self._send_json(400, {"ok": False, "error": "json_body_must_be_object"}, req_id)
                    return
                # Re-wrap rfile so _shared_saas reads the exact original bytes (preserving HMAC checks).
                self.rfile = io.BytesIO(raw_body)
        try:
            orig_dispatch(self, method)
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception:
            self._send_json(400, {"ok": False, "error": "bad_request"}, req_id)

    handler_cls._dispatch = _hardened_dispatch  # type: ignore[attr-defined]
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8340"))
    srv = build_server(port=p)
    print(f"NeuroBoardroom PitchRoom & Cap-Table OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
