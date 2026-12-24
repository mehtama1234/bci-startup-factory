"""Standalone Product #31: NeuroBaro & Cardio-Autonomic Pacing OS — Baroreflex & Vagus Bioelectronics SaaS."""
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

from packages.bci_baroreflex_pacing import verify_baroreflex_cardiac_pacing
from packages.bci_storage import SQLiteProjectStore
from packages.bci_vagus_bioelec import verify_vagus_bioelectronic_therapy
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

MAX_SYSTOLIC_BP_DROP_MMHG = 35.0
MIN_HEART_RATE_BPM_FLOOR = 45.0
MAX_INPUT_BP_DROP_MMHG = 300.0
MAX_INPUT_HR_BPM = 300.0

PRICING = [
    {"id": "baro_pro", "name": "Cardio-Neuro Pro", "price_usd_mo": 899, "seats": 10, "features": ["Carotid Baroreflex Syncope & Arrhythmia Guard", "Vagus Nerve Cuff Sizing & Bradycardia Watchdog", "SHA-256 reference code per saved check (checking a code is planned, not built)"]},
    {"id": "baro_enterprise", "name": "Vascular Enterprise", "price_usd_mo": 3199, "seats": 50, "features": ["Multi-Center HF & Hypertension IDE Packs (planned, not built)", "Dedicated PostgreSQL RLS & FDA PMA Exports (planned, not built)", "21 CFR Part 11 Signed Telemetry Ledger (planned, not built)"]},
]


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"non_finite_json_constant:{token}")


def _parse_finite_number(
    raw: Any,
    field_name: str,
    *,
    min_val: float | None = None,
    max_val: float | None = None,
) -> float:
    if isinstance(raw, bool) or raw is None or isinstance(raw, (dict, list, tuple, set)):
        raise ValueError(f"{field_name}_must_be_number")
    if isinstance(raw, str):
        stripped = raw.strip()
        if not stripped:
            raise ValueError(f"{field_name}_must_be_number")
        raw = stripped
    try:
        val = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name}_must_be_number") from exc
    if not math.isfinite(val):
        raise ValueError(f"{field_name}_must_be_finite")
    if min_val is not None and val < min_val:
        raise ValueError(f"{field_name}_below_minimum")
    if max_val is not None and val > max_val:
        raise ValueError(f"{field_name}_above_maximum")
    return val


def _parse_device_name(raw: Any) -> str:
    if not isinstance(raw, str):
        raise ValueError("device_name_must_be_string")
    cleaned = raw.strip()
    if not cleaned or len(cleaned) > 120:
        raise ValueError("invalid_device_name")
    return cleaned


def evaluate_neurobaro_cardio(
    device_name: Any = "BaroSync-CPG",
    systolic_bp_drop_mmhg: Any = 18.0,
    min_heart_rate_bpm: Any = 56.0,
) -> Dict[str, Any]:
    """Validate inputs and evaluate combined baroreflex + vagus autonomic pacing safety."""
    device = _parse_device_name(device_name)
    bp_drop = _parse_finite_number(
        systolic_bp_drop_mmhg,
        "systolic_bp_drop_mmhg",
        min_val=0.0,
        max_val=MAX_INPUT_BP_DROP_MMHG,
    )
    min_hr = _parse_finite_number(
        min_heart_rate_bpm,
        "min_heart_rate_bpm",
        min_val=0.0,
        max_val=MAX_INPUT_HR_BPM,
    )

    baro = verify_baroreflex_cardiac_pacing(device_name=device, systolic_bp_drop_mmhg=bp_drop)
    vagus = verify_vagus_bioelectronic_therapy(device_name=f"{device}-VNS", min_heart_rate_bpm=min_hr)

    bp_within_limit = bp_drop <= MAX_SYSTOLIC_BP_DROP_MMHG
    hr_above_floor = min_hr >= MIN_HEART_RATE_BPM_FLOOR
    cardio_safe = bool(baro["passed"] and vagus["passed"] and bp_within_limit and hr_above_floor)

    return {
        "device_name": device,
        "cardio_safe": cardio_safe,
        "baroreflex": baro,
        "vagus": vagus,
    }


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    if not isinstance(body, dict):
        return 400, {"ok": False, "error": "invalid_json_object"}
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/baro/verify":
        try:
            raw_device = body["device_name"] if "device_name" in body else "BaroSync-CPG"
            raw_bp = body["systolic_bp_drop_mmhg"] if "systolic_bp_drop_mmhg" in body else 18.0
            raw_hr = body["min_heart_rate_bpm"] if "min_heart_rate_bpm" in body else 56.0
            result = evaluate_neurobaro_cardio(
                device_name=raw_device,
                systolic_bp_drop_mmhg=raw_bp,
                min_heart_rate_bpm=raw_hr,
            )
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}

        device = result["device_name"]
        cardio_safe = result["cardio_safe"]
        baro = result["baroreflex"]
        vagus = result["vagus"]
        proj = store.create_project(tid, actor, device, "cardio-autonomic", "Baroreflex / VNS", 4)
        rec = store.record_run(tid, proj["project_id"], actor, "neurobaro_suite", body, {"cardio_safe": cardio_safe, "baroreflex": baro, "vagus": vagus})
        store.record_usage(tid, actor, "baro_cardio_verify", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "cardio_safe": cardio_safe, "baroreflex": baro, "vagus": vagus}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8331, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        "neurobaro-cardio",
        "NeuroBaro & Cardio-Autonomic OS",
        PRICING,
        PRODUCT_DIR / "index.html",
        _handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    srv.socket.listen(128)

    handler_cls = srv.RequestHandlerClass
    _orig_dispatch = handler_cls._dispatch

    def _hardened_dispatch(self: Any, method: str) -> None:
        if method == "POST":
            clen_raw = self.headers.get("Content-Length", "0") or "0"
            try:
                clen = int(clen_raw)
                if clen < 0 or clen > 2_000_000:
                    raise ValueError("content_length_out_of_range")
            except ValueError:
                req_id = make_request_id(self.headers.get("X-Request-Id", ""))
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
                return
            if clen > 0:
                raw_body = self.rfile.read(clen)
                try:
                    parsed = json.loads(raw_body.decode("utf-8"), parse_constant=_reject_json_constant)
                except Exception:
                    req_id = make_request_id(self.headers.get("X-Request-Id", ""))
                    self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                    return
                if not isinstance(parsed, dict):
                    req_id = make_request_id(self.headers.get("X-Request-Id", ""))
                    self._send_json(400, {"ok": False, "error": "invalid_json_object"}, req_id)
                    return
                self.rfile = io.BytesIO(raw_body)
        _orig_dispatch(self, method)

    handler_cls._dispatch = _hardened_dispatch  # type: ignore[method-assign]
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8331"))
    srv = build_server(port=p)
    print(f"NeuroBaro & Cardio-Autonomic OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
