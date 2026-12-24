"""Standalone Product #18: NeuroICU & Home Care Desk — Rapid ICU EEG Triage, Cognitive Pacing & Tele-BCI SaaS."""
from __future__ import annotations

import io
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_cognitive_fatigue_load import verify_cognitive_load_pacing
from packages.bci_home_caregiver_ux import audit_home_caregiver_ops
from packages.bci_rapid_icu_eeg import verify_rapid_icu_eeg_triage
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

MAX_BODY_BYTES = 1_048_576
MAX_DEVICE_NAME_LEN = 120
_CONTROL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f]")

# Domain planning limits (fail-closed gates)
MAX_SETUP_MINUTES = 6.0
MIN_NCSE_SENSITIVITY_PCT = 90.0
MAX_NASA_TLX = 65.0
MAX_DONNING_MINUTES = 5.0

PRICING = [
    {
        "id": "icu_pro",
        "name": "Care Team (planned, example price, not live)",
        "price_usd_mo": 699,
        "seats": 10,
        "features": [
            "ICU brain-monitor setup check (prototype)",
            "Staff workload check (prototype)",
            "Home caregiver fitting check (prototype)",
        ],
    },
    {
        "id": "icu_enterprise",
        "name": "Hospital System (planned, example price, not live)",
        "price_usd_mo": 2599,
        "seats": 50,
        "features": [
            "Checks across several units (planned, not built yet)",
            "Saved history of checks (planned, not built yet)",
            "Up to 50 staff (planned)",
        ],
    },
]


def _parse_finite_float(
    body: Dict[str, Any],
    key: str,
    default: float,
    lo: float,
    hi: float,
    errors: List[str],
) -> float:
    if key not in body:
        return default
    raw = body[key]
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        errors.append(f"{key} must be a finite number.")
        return default
    val = float(raw)
    if not math.isfinite(val):
        errors.append(f"{key} must be finite (no NaN or Infinity).")
        return default
    if val < lo or val > hi:
        errors.append(f"{key} must be between {lo} and {hi}.")
        return default
    return val


def _parse_device_name(body: Dict[str, Any], errors: List[str]) -> str:
    if "device_name" not in body:
        return "RapidEEG-ICU10"
    raw = body["device_name"]
    if not isinstance(raw, str):
        errors.append("device_name must be a string.")
        return "RapidEEG-ICU10"
    if _CONTROL_CHAR_RE.search(raw):
        errors.append("device_name must not contain control characters.")
        return "RapidEEG-ICU10"
    cleaned = raw.strip()
    if not cleaned:
        errors.append("device_name must not be empty.")
        return "RapidEEG-ICU10"
    if len(cleaned) > MAX_DEVICE_NAME_LEN:
        errors.append(f"device_name must be at most {MAX_DEVICE_NAME_LEN} characters.")
        return "RapidEEG-ICU10"
    return cleaned


def evaluate_care_audit(body: Any) -> Tuple[int, Dict[str, Any]]:
    """Validate inputs fail-closed and evaluate all three NeuroICU / Home Care gates."""
    if not isinstance(body, dict):
        return 400, {"ok": False, "error": "json_body_must_be_object"}

    errors: List[str] = []
    device = _parse_device_name(body, errors)
    setup_min = _parse_finite_float(body, "setup_to_signal_minutes", 4.2, 0.5, 60.0, errors)
    ncse_sens = _parse_finite_float(body, "ncse_sensitivity_pct", 94.0, 0.0, 100.0, errors)
    nasa_tlx = _parse_finite_float(body, "nasa_tlx_score_0_100", 42.0, 0.0, 100.0, errors)
    donning_min = _parse_finite_float(body, "caregiver_donning_minutes", 2.8, 0.5, 60.0, errors)

    if errors:
        return 400, {"ok": False, "error": "validation_error", "details": errors}

    icu = verify_rapid_icu_eeg_triage(
        device_name=device,
        setup_to_signal_minutes=setup_min,
        ncse_sensitivity_pct=ncse_sens,
    )
    cog = verify_cognitive_load_pacing(
        interface_name=f"{device}-UI",
        nasa_tlx_score_0_100=nasa_tlx,
    )
    home = audit_home_caregiver_ops(
        system_name=f"{device}-HomeKit",
        caregiver_donning_minutes=donning_min,
    )

    icu_ok = bool(icu.get("passed")) and (setup_min <= MAX_SETUP_MINUTES) and (ncse_sens >= MIN_NCSE_SENSITIVITY_PCT)
    cog_ok = bool(cog.get("passed")) and (nasa_tlx <= MAX_NASA_TLX)
    home_ok = bool(home.get("passed")) and (donning_min <= MAX_DONNING_MINUTES)
    care_ready = bool(icu_ok and cog_ok and home_ok)

    return 200, {
        "ok": True,
        "device_name": device,
        "care_ready": care_ready,
        "icu_eeg": icu,
        "cognitive_load": cog,
        "home_caregiver": home,
        "_normalized_input": {
            "device_name": device,
            "setup_to_signal_minutes": setup_min,
            "ncse_sensitivity_pct": ncse_sens,
            "nasa_tlx_score_0_100": nasa_tlx,
            "caregiver_donning_minutes": donning_min,
        },
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/care/audit":
        status, res = evaluate_care_audit(body)
        if status != 200:
            return status, res
        norm = res.pop("_normalized_input")
        device = res.pop("device_name")
        care_ready = res["care_ready"]
        icu = res["icu_eeg"]
        cog = res["cognitive_load"]
        home = res["home_caregiver"]
        proj = store.create_project(tid, actor, device, "icu-home-care", "ICU EEG / Cognitive / Home", 10)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroicu_care_suite",
            norm,
            {"care_ready": care_ready, "icu_eeg": icu, "cognitive_load": cog, "home_caregiver": home},
        )
        store.record_usage(tid, actor, "care_ops_audit", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "care_ready": care_ready,
            "icu_eeg": icu,
            "cognitive_load": cog,
            "home_caregiver": home,
        }
    return None


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"Non-standard JSON constant not allowed: {token}")


def build_server(host: str = "0.0.0.0", port: int = 8318, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neuroicu-critical",
        product_name="NeuroICU & Home Care Desk",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    # Upgrade socket listen backlog for high-concurrency load on Windows
    srv.request_queue_size = 128
    try:
        srv.socket.listen(128)
    except OSError:
        pass

    # Harden request dispatch: enforce Content-Length cap, reject NaN/Infinity and non-dict JSON bodies
    handler_cls = srv.RequestHandlerClass
    orig_dispatch = handler_cls._dispatch

    def _hardened_dispatch(self: Any, method: str) -> None:
        req_id = make_request_id(self.headers.get("X-Request-Id", ""))
        if method == "POST":
            raw_clen = self.headers.get("Content-Length", "0") or "0"
            try:
                clen = int(raw_clen)
            except ValueError:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
                return
            if clen < 0:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
                return
            if clen > MAX_BODY_BYTES:
                self._send_json(413, {"ok": False, "error": "payload_too_large"}, req_id)
                return
            if clen > 0:
                raw_body = self.rfile.read(clen)
                try:
                    parsed = json.loads(raw_body.decode("utf-8"), parse_constant=_reject_json_constant)
                except Exception:
                    self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                    return
                if not isinstance(parsed, dict):
                    self._send_json(400, {"ok": False, "error": "json_body_must_be_object"}, req_id)
                    return
                self.rfile = io.BytesIO(raw_body)
        orig_dispatch(self, method)

    handler_cls._dispatch = _hardened_dispatch
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8318"))
    srv = build_server(port=p)
    print(f"NeuroICU & Home Care Desk live on http://127.0.0.1:{p}/")
    srv.serve_forever()
