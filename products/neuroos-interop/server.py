"""Standalone Product #20: NeuroOS Universal Interop Hub — IEEE P2731, OS HID Bridge & Zero-Trust Sandbox SaaS."""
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

from packages.bci_neural_os_sdk_interop import audit_neural_os_interop
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

MAX_BODY_BYTES = 1_048_576
MAX_BRIDGE_NAME_LEN = 120
MAX_JITTER_MS = 10_000.0
MAX_LATENCY_MS = 100_000.0
MIN_OS_TARGETS = 1
MAX_OS_TARGETS = 20

PRICING = [
    {
        "id": "os_interop_pro",
        "name": "Neural OS SDK Pro",
        "price_usd_mo": 599,
        "seats": 10,
        "features": [
            "LSL clock jitter check against a working limit (prototype)",
            "HID input delay check against a working limit (prototype)",
            "Saved run history (planned, not built yet)",
        ],
    },
    {
        "id": "os_interop_enterprise",
        "name": "Platform Ecosystem Enterprise",
        "price_usd_mo": 2299,
        "seats": 50,
        "features": [
            "Shareable partner reports, not a certification (planned, not built yet)",
            "Checks in your build pipeline (planned, not built yet)",
            "SHA-256 result fingerprints (prototype, not a compliance record)",
        ],
    },
]


def _reject_non_finite_constant(token: str) -> Any:
    raise ValueError(f"non_finite_json_number:{token}")


def _parse_bridge_name(body: Dict[str, Any]) -> str:
    if "os_bridge_name" not in body:
        return "NeuroForge-HID-P2731-Bridge"
    raw = body["os_bridge_name"]
    if not isinstance(raw, str):
        raise ValueError("invalid_os_bridge_name_type")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        raise ValueError("invalid_os_bridge_name_control_chars")
    cleaned = raw.strip()
    if not cleaned or len(cleaned) > MAX_BRIDGE_NAME_LEN:
        raise ValueError("invalid_os_bridge_name_length")
    return cleaned


def _parse_finite_nonneg_float(
    body: Dict[str, Any],
    key: str,
    default: float,
    max_val: float,
) -> float:
    if key not in body:
        return default
    raw = body[key]
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError(f"invalid_{key}_type")
    val = float(raw)
    if not math.isfinite(val):
        raise ValueError(f"non_finite_{key}")
    if val < 0.0 or val > max_val:
        raise ValueError(f"out_of_range_{key}")
    return val


def _parse_int_in_range(
    body: Dict[str, Any],
    key: str,
    default: int,
    min_val: int,
    max_val: int,
) -> int:
    if key not in body:
        return default
    raw = body[key]
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise ValueError(f"invalid_{key}_type")
    if raw < min_val or raw > max_val:
        raise ValueError(f"out_of_range_{key}")
    return raw


def _parse_optional_bool(body: Dict[str, Any], key: str, default: bool = True) -> bool:
    if key not in body:
        return default
    raw = body[key]
    if not isinstance(raw, bool):
        raise ValueError(f"invalid_{key}_type")
    return raw


def evaluate_interop_payload(body: Any) -> Tuple[int, Dict[str, Any]]:
    """Strictly validate request payload and run fail-closed Neural OS interop audit."""
    if not isinstance(body, dict):
        return 400, {"ok": False, "error": "json_object_required"}
    try:
        bridge = _parse_bridge_name(body)
        jitter = _parse_finite_nonneg_float(body, "lsl_clock_jitter_ms", 0.35, MAX_JITTER_MS)
        latency = _parse_finite_nonneg_float(body, "hid_bridge_latency_ms", 8.2, MAX_LATENCY_MS)
        os_targets = _parse_int_in_range(
            body, "supported_os_targets", 4, MIN_OS_TARGETS, MAX_OS_TARGETS
        )
        ieee_ok = _parse_optional_bool(body, "ieee_p2731_compliant", True)
        sandbox_ok = _parse_optional_bool(body, "raw_stream_sandbox_blocked", True)
        offline_ok = _parse_optional_bool(body, "offline_fallback_verified", True)
    except ValueError as exc:
        return 400, {"ok": False, "error": str(exc)}

    interop = audit_neural_os_interop(
        os_bridge_name=bridge,
        ieee_p2731_compliant=ieee_ok,
        lsl_clock_jitter_ms=jitter,
        hid_bridge_latency_ms=latency,
        raw_stream_sandbox_blocked=sandbox_ok,
        offline_fallback_verified=offline_ok,
        supported_os_targets=os_targets,
    )
    interop_certified = bool(interop.get("passed", False))
    return 200, {
        "bridge": bridge,
        "supported_os_targets": os_targets,
        "interop_certified": interop_certified,
        "neural_os_interop": interop,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/interop/certify":
        st, evaluated = evaluate_interop_payload(body)
        if st != 200:
            return st, evaluated
        bridge = evaluated["bridge"]
        interop = evaluated["neural_os_interop"]
        interop_certified = evaluated["interop_certified"]
        os_targets = evaluated["supported_os_targets"]
        proj = store.create_project(
            tid, actor, bridge, "neural-os-sdk", "IEEE P2731 / Zero-Trust HID", os_targets
        )
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroos_interop_cert",
            body,
            {"interop_certified": interop_certified, "neural_os_interop": interop},
        )
        store.record_usage(tid, actor, "os_interop_cert", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "interop_certified": interop_certified,
            "neural_os_interop": interop,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8320, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neuroos-interop",
        product_name="NeuroOS Universal Interop Hub",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    base_handler = srv.RequestHandlerClass

    class _HardenedProductHandler(base_handler):  # type: ignore[misc,valid-type]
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
                    parsed = json.loads(
                        raw_body.decode("utf-8"),
                        parse_constant=_reject_non_finite_constant,
                    )
                except ValueError as exc:
                    err = str(exc)
                    if err.startswith("non_finite_json_number:"):
                        self._send_json(400, {"ok": False, "error": "non_finite_json_number"}, req_id)
                    else:
                        self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                    return
                except Exception:
                    self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                    return
                if not isinstance(parsed, dict):
                    self._send_json(400, {"ok": False, "error": "json_object_required"}, req_id)
                    return
            self.rfile = io.BytesIO(raw_body)
            super().do_POST()

    srv.RequestHandlerClass = _HardenedProductHandler
    srv.request_queue_size = 128
    srv.socket.listen(128)
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8320"))
    srv = build_server(port=p)
    print(f"NeuroOS Universal Interop Hub live on http://127.0.0.1:{p}/")
    srv.serve_forever()
