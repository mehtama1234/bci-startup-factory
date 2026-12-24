"""Standalone Product #22: NeuroSleep, Apnea & REM Cloud — Hypoglossal Apnea Neurostim & REM Sleep BCI SaaS."""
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

from packages.bci_hypoglossal_apnea import verify_hypoglossal_apnea_stim
from packages.bci_rem_dream_bci import verify_rem_sleep_bci_protocol
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "sleep_pro",
        "name": "Sleep Neuro Pro",
        "price_usd_mo": 699,
        "seats": 10,
        "features": [
            "Hypoglossal Nerve (XII) AHI Reduction & Sher Criteria Audit",
            "REM-Sleep Staging F1 & Architecture Preservation Verifier",
            "Tachycardia/Parasomnia Abort & Submental Thermal Guard",
        ],
    },
    {
        "id": "sleep_enterprise",
        "name": "Sleep Clinic Enterprise",
        "price_usd_mo": 2499,
        "seats": 50,
        "features": [
            "Multi-Lab Polysomnography & Neurostim QA Suite",
            "Planned, not built: shared run history and exports",
            "Planned, not built: tamper-evident run records (no regulatory compliance claimed)",
        ],
    },
]


MAX_BODY_BYTES = 1_048_576  # 1 MiB cap against oversized payloads


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"non_finite_json_constant:{token}")


def _parse_device_name(body: Dict[str, Any], default: str = "BreatheSync-XII") -> str:
    if "device_name" not in body:
        return default
    raw = body["device_name"]
    if not isinstance(raw, str):
        raise ValueError("invalid_device_name")
    name = raw.strip()
    if not name or len(name) > 60:
        raise ValueError("invalid_device_name")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in name):
        raise ValueError("invalid_device_name")
    return name


def _parse_finite_float(
    body: Dict[str, Any],
    key: str,
    default: float,
    lo: float,
    hi: float,
) -> float:
    if key not in body:
        return default
    raw = body[key]
    if raw is None or isinstance(raw, bool):
        raise ValueError(f"invalid_{key}")
    if isinstance(raw, str):
        raw = raw.strip()
        if not raw:
            raise ValueError(f"invalid_{key}")
    elif not isinstance(raw, (int, float)):
        raise ValueError(f"invalid_{key}")
    try:
        val = float(raw)
    except (TypeError, ValueError):
        raise ValueError(f"invalid_{key}") from None
    if not math.isfinite(val) or val < lo or val > hi:
        raise ValueError(f"invalid_{key}")
    return val


def evaluate_sleep_verification(body: Any) -> Tuple[int, Dict[str, Any]]:
    """Validate inputs strictly (fail-closed) and run Hypoglossal Apnea + REM BCI gates."""
    if not isinstance(body, dict):
        return 400, {"ok": False, "error": "invalid_json_object"}
    try:
        device = _parse_device_name(body, default="BreatheSync-XII")
        baseline_ahi = _parse_finite_float(body, "baseline_ahi", 34.0, 1.0, 150.0)
        treated_ahi = _parse_finite_float(body, "treated_ahi", 9.5, 0.0, 150.0)
        rem_f1 = _parse_finite_float(body, "rem_classifier_f1", 0.88, 0.0, 1.0)
    except ValueError as exc:
        return 400, {"ok": False, "error": str(exc)}

    apnea = verify_hypoglossal_apnea_stim(
        device_name=device,
        baseline_ahi=baseline_ahi,
        treated_ahi=treated_ahi,
    )
    rem = verify_rem_sleep_bci_protocol(
        device_name=f"{device}-REM",
        rem_classifier_f1=rem_f1,
    )
    # Fail-closed guard: both gates must pass with finite metrics meeting thresholds
    ahi_red = apnea.get("ahi_reduction_pct")
    apnea_ok = (
        bool(apnea.get("passed"))
        and isinstance(ahi_red, (int, float))
        and math.isfinite(ahi_red)
        and ahi_red >= 50.0
        and treated_ahi < 20.0
    )
    rem_ok = bool(rem.get("passed")) and rem_f1 >= 0.80
    sleep_ready = bool(apnea_ok and rem_ok)
    return 200, {
        "device_name": device,
        "sleep_ready": sleep_ready,
        "hypoglossal_apnea": apnea,
        "rem_bci": rem,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/sleep/verify":
        status, eval_res = evaluate_sleep_verification(body)
        if status != 200:
            return status, eval_res
        device = eval_res["device_name"]
        sleep_ready = eval_res["sleep_ready"]
        apnea = eval_res["hypoglossal_apnea"]
        rem = eval_res["rem_bci"]
        proj = store.create_project(tid, actor, device, "sleep-neurostim", "Hypoglossal Apnea / REM", 4)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurosleep_suite",
            body,
            {"sleep_ready": sleep_ready, "hypoglossal_apnea": apnea, "rem_bci": rem},
        )
        store.record_usage(tid, actor, "sleep_neuro_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "sleep_ready": sleep_ready,
            "hypoglossal_apnea": apnea,
            "rem_bci": rem,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8322, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurosleep-dream",
        product_name="NeuroSleep, Apnea & REM Cloud",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    # Upgrade socket backlog for high-concurrency Windows/Linux burst stability
    srv.request_queue_size = 128
    srv.socket.listen(128)

    # Harden POST body parsing across all routes (reject non-dict JSON, NaN/Inf, oversized payloads)
    base_handler_cls = srv.RequestHandlerClass

    class _HardenedProductHandler(base_handler_cls):
        def _dispatch(self, method: str) -> None:
            if method == "POST":
                raw_clen = self.headers.get("Content-Length", "0") or "0"
                try:
                    clen = int(raw_clen)
                except ValueError:
                    self._send_json(400, {"ok": False, "error": "invalid_content_length"}, "req_invalid_clen")
                    return
                if clen < 0:
                    self._send_json(400, {"ok": False, "error": "invalid_content_length"}, "req_invalid_clen")
                    return
                if clen > MAX_BODY_BYTES:
                    # Drain up to 2x cap in small chunks so Windows TCP doesn't send RST before client reads 413
                    remaining = min(clen, MAX_BODY_BYTES * 2)
                    while remaining > 0:
                        chunk = self.rfile.read(min(remaining, 65536))
                        if not chunk:
                            break
                        remaining -= len(chunk)
                    self.close_connection = True
                    self._send_json(413, {"ok": False, "error": "payload_too_large"}, "req_too_large")
                    return
                if clen > 0:
                    raw_body = self.rfile.read(clen)
                    try:
                        parsed = json.loads(raw_body.decode("utf-8"), parse_constant=_reject_json_constant)
                    except Exception:
                        self._send_json(400, {"ok": False, "error": "invalid_json"}, "req_invalid_json")
                        return
                    if not isinstance(parsed, dict):
                        self._send_json(400, {"ok": False, "error": "invalid_json_object"}, "req_invalid_obj")
                        return
                    self.rfile = io.BytesIO(raw_body)
            try:
                super()._dispatch(method)
            except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
                return

    srv.RequestHandlerClass = _HardenedProductHandler
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8322"))
    srv = build_server(port=p)
    print(f"NeuroSleep, Apnea & REM Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
