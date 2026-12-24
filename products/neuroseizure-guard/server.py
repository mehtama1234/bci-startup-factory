"""Standalone Product #33: NeuroSeizure Closed-Loop & Paired Plasticity OS — RNS Epilepsy & Paired-VNS Rehab SaaS."""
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

from packages.bci_paired_plasticity import verify_paired_stroke_plasticity
from packages.bci_seizure_closed_loop import verify_closed_loop_seizure_rns
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

PRICING = [
    {"id": "seizure_pro", "name": "Epilepsy & Plasticity Pro", "price_usd_mo": 899, "seats": 10, "features": ["Closed-Loop RNS Seizure Latency & 10-Yr Longevity", "Paired-VNS Stroke Plasticity Coupling & Pinch-Force Cap", "SHA-256 Closed-Loop Neurology Receipts"]},
    {"id": "seizure_enterprise", "name": "Neurology Center Enterprise", "price_usd_mo": 3199, "seats": 50, "features": ["Multi-Center Epilepsy & Rehab Dossiers", "Dedicated PostgreSQL RLS & Regulator Export Files (planned, not built)", "Signed Telemetry Records for Regulators (planned, not built)"]},
]

MAX_BODY_BYTES = 1_048_576
MAX_DEVICE_NAME_LEN = 120
MAX_LATENCY_MS = 60_000.0
MAX_PAIRING_MS = 60_000.0
DETECTION_LIMIT_MS = 100.0
PAIRING_LIMIT_MS = 500.0
SOCKET_BACKLOG = 128


def _reject_non_finite_constant(token: str) -> Any:
    raise ValueError(f"non_finite_json_constant:{token}")


def _require_device_name(body: Dict[str, Any], default: str = "NeuroShield RNS-4") -> str:
    if "device_name" not in body:
        return default
    raw = body["device_name"]
    if not isinstance(raw, str):
        raise ValueError("device_name_must_be_non_empty_string")
    name = raw.strip()
    if not name:
        raise ValueError("device_name_must_be_non_empty_string")
    if len(name) > MAX_DEVICE_NAME_LEN:
        raise ValueError("device_name_too_long")
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in name):
        raise ValueError("device_name_contains_control_chars")
    return name


def _require_finite_float(
    body: Dict[str, Any],
    key: str,
    default: float,
    min_val: float,
    max_val: float,
    *,
    strict_min: bool = False,
) -> float:
    if key not in body:
        return float(default)
    raw = body[key]
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError(f"{key}_must_be_finite_number")
    val = float(raw)
    if not math.isfinite(val):
        raise ValueError(f"{key}_must_be_finite_number")
    if strict_min:
        if val <= min_val:
            raise ValueError(f"{key}_must_be_positive")
    else:
        if val < min_val:
            raise ValueError(f"{key}_out_of_range")
    if val > max_val:
        raise ValueError(f"{key}_out_of_range")
    return val


def _require_bounded_int(
    body: Dict[str, Any],
    key: str,
    default: int,
    min_val: int,
    max_val: int,
) -> int:
    if key not in body:
        return int(default)
    raw = body[key]
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise ValueError(f"{key}_must_be_integer")
    if raw < min_val or raw > max_val:
        raise ValueError(f"{key}_out_of_range")
    return int(raw)


def evaluate_neuroseizure(body: Dict[str, Any]) -> Dict[str, Any]:
    """Strictly validate inputs and evaluate both closed-loop seizure RNS and paired-VNS plasticity gates."""
    if not isinstance(body, dict):
        raise ValueError("json_body_must_be_object")

    device = _require_device_name(body)
    detection_latency_ms = _require_finite_float(
        body, "detection_latency_ms", 62.0, 0.0, MAX_LATENCY_MS, strict_min=True
    )
    vns_movement_pairing_ms = _require_finite_float(
        body, "vns_movement_pairing_ms", 240.0, 0.0, MAX_PAIRING_MS, strict_min=True
    )
    seizure_sensitivity_pct = _require_finite_float(
        body, "seizure_sensitivity_pct", 95.4, 0.0, 100.0
    )
    false_stim_per_day = _require_finite_float(
        body, "false_stim_per_day", 0.8, 0.0, 1000.0
    )
    battery_capacity_mah = _require_finite_float(
        body, "battery_capacity_mah", 1200.0, 0.0, 100_000.0, strict_min=True
    )
    quiescent_current_ua = _require_finite_float(
        body, "quiescent_current_ua", 9.5, 0.0, 100_000.0, strict_min=True
    )
    stim_avg_current_ua = _require_finite_float(
        body, "stim_avg_current_ua", 4.2, 0.0, 100_000.0
    )
    exoskeleton_max_force_n = _require_finite_float(
        body, "exoskeleton_max_force_n", 16.0, 0.0, 500.0
    )
    rehab_repetitions_per_session = _require_bounded_int(
        body, "rehab_repetitions_per_session", 320, 0, 10_000
    )
    projected_fma_ue_gain_pts = _require_finite_float(
        body, "projected_fma_ue_gain_pts", 6.4, -66.0, 66.0
    )
    emergency_release_ms = _require_finite_float(
        body, "emergency_release_ms", 150.0, 0.0, MAX_LATENCY_MS, strict_min=True
    )

    rns = verify_closed_loop_seizure_rns(
        device_name=device,
        detection_latency_ms=detection_latency_ms,
        seizure_sensitivity_pct=seizure_sensitivity_pct,
        false_stim_per_day=false_stim_per_day,
        battery_capacity_mah=battery_capacity_mah,
        quiescent_current_ua=quiescent_current_ua,
        stim_avg_current_ua=stim_avg_current_ua,
    )
    plast = verify_paired_stroke_plasticity(
        system_name=f"{device}-Plasticity",
        vns_movement_pairing_ms=vns_movement_pairing_ms,
        exoskeleton_max_force_n=exoskeleton_max_force_n,
        rehab_repetitions_per_session=rehab_repetitions_per_session,
        projected_fma_ue_gain_pts=projected_fma_ue_gain_pts,
        emergency_release_ms=emergency_release_ms,
    )

    # Defensive fail-closed gate verification
    rns_passed = bool(
        rns.get("passed") is True
        and len(rns.get("violations", [])) == 0
        and math.isfinite(detection_latency_ms)
        and 0.0 < detection_latency_ms <= DETECTION_LIMIT_MS
    )
    plast_passed = bool(
        plast.get("passed") is True
        and len(plast.get("violations", [])) == 0
        and math.isfinite(vns_movement_pairing_ms)
        and 0.0 < vns_movement_pairing_ms <= PAIRING_LIMIT_MS
    )
    seizure_ready = bool(rns_passed and plast_passed)

    return {
        "device_name": device,
        "seizure_ready": seizure_ready,
        "seizure_rns": rns,
        "paired_plasticity": plast,
    }


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/seizure/verify":
        try:
            result = evaluate_neuroseizure(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}
        device = result["device_name"]
        seizure_ready = result["seizure_ready"]
        rns = result["seizure_rns"]
        plast = result["paired_plasticity"]
        proj = store.create_project(tid, actor, device, "rns-plasticity", "Seizure RNS / Paired VNS", 8)
        rec = store.record_run(tid, proj["project_id"], actor, "neuroseizure_suite", body, {"seizure_ready": seizure_ready, "seizure_rns": rns, "paired_plasticity": plast})
        store.record_usage(tid, actor, "seizure_rns_verify", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "seizure_ready": seizure_ready, "seizure_rns": rns, "paired_plasticity": plast}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8333, data_dir: Path | None = None):
    srv = build_standalone_product_server("neuroseizure-guard", "NeuroSeizure & Paired Plasticity OS", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)
    srv.request_queue_size = SOCKET_BACKLOG
    srv.socket.listen(SOCKET_BACKLOG)

    base_handler_cls = srv.RequestHandlerClass

    class HardenedProductHandler(base_handler_cls):  # type: ignore[valid-type, misc]
        def do_POST(self) -> None:
            req_id = make_request_id(self.headers.get("X-Request-Id", ""))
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

            raw_body = self.rfile.read(clen) if clen > 0 else b""
            if clen > 0:
                try:
                    parsed = json.loads(raw_body.decode("utf-8"), parse_constant=_reject_non_finite_constant)
                except ValueError as exc:
                    err_code = "invalid_json_non_finite" if "non_finite_json_constant" in str(exc) else "invalid_json"
                    self._send_json(400, {"ok": False, "error": err_code}, req_id)
                    return
                except Exception:
                    self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                    return
                if not isinstance(parsed, dict):
                    self._send_json(400, {"ok": False, "error": "json_body_must_be_object"}, req_id)
                    return

            self.rfile = io.BytesIO(raw_body)
            super().do_POST()

    srv.RequestHandlerClass = HardenedProductHandler
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8333"))
    srv = build_server(port=p)
    print(f"NeuroSeizure & Paired Plasticity OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
