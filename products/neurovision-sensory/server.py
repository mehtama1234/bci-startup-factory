"""Standalone Product #13: NeuroVision & Sensory Restoration Suite — V1 Cortical Vision, S1 Tactile ICMS & Auditory BCI SaaS."""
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

from packages.bci_somatosensory_icms import verify_s1_tactile_icms
from packages.bci_storage import SQLiteProjectStore
from packages.bci_tinnitus_auditory_bci import verify_auditory_tinnitus_bci
from packages.bci_v1_cortical_vision_safety import verify_v1_cortical_vision
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

MAX_BODY_BYTES = 1_048_576

PRICING = [
    {
        "id": "sensory_pro",
        "name": "Sensory BCI Pro",
        "price_usd_mo": 899,
        "seats": 10,
        "features": [
            "Planned: sight implant rule checks (dots of light, channels pulsed at once)",
            "Planned: touch implant rule checks (charge per pulse, touch delay)",
            "Planned: hearing implant rule checks (sound delay)",
        ],
    },
    {
        "id": "sensory_enterprise",
        "name": "Clinical Restoration Enterprise",
        "price_usd_mo": 2999,
        "seats": 40,
        "features": [
            "Planned: sight, touch and hearing rule checks for larger teams",
            "Planned: exports for design records (formats not decided yet, not built yet)",
            "Planned: a fingerprint code on each saved result (not a regulatory compliance claim)",
        ],
    },
]


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"non_finite_json_constant:{token}")


def _parse_device_name(body: Dict[str, Any]) -> str:
    if "device_name" not in body:
        return "CortiSight-V1-256"
    raw = body["device_name"]
    if not isinstance(raw, str):
        raise ValueError("invalid_device_name")
    cleaned = raw.strip()
    if not cleaned or len(cleaned) > 120:
        raise ValueError("invalid_device_name_length")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in cleaned):
        raise ValueError("invalid_device_name_characters")
    return cleaned


def _parse_int(body: Dict[str, Any], key: str, default: int, min_val: int, max_val: int) -> int:
    if key not in body:
        return default
    raw = body[key]
    if isinstance(raw, bool) or raw is None:
        raise ValueError(f"invalid_{key}")
    if isinstance(raw, int):
        val = raw
    elif isinstance(raw, float):
        if not math.isfinite(raw) or not raw.is_integer():
            raise ValueError(f"invalid_{key}")
        val = int(raw)
    else:
        raise ValueError(f"invalid_{key}")
    if val < min_val or val > max_val:
        raise ValueError(f"{key}_out_of_range")
    return val


def _parse_float(body: Dict[str, Any], key: str, default: float, min_val: float, max_val: float) -> float:
    if key not in body:
        return default
    raw = body[key]
    if isinstance(raw, bool) or raw is None or not isinstance(raw, (int, float)):
        raise ValueError(f"invalid_{key}")
    val = float(raw)
    if not math.isfinite(val):
        raise ValueError(f"non_finite_{key}")
    if val < min_val or val > max_val:
        raise ValueError(f"{key}_out_of_range")
    return val


def evaluate_sensory_suite(body: Any) -> Dict[str, Any]:
    """Validate inputs fail-closed and evaluate V1 Vision, S1 Tactile, and Auditory BCI gates."""
    if not isinstance(body, dict):
        raise ValueError("json_body_must_be_object")

    device = _parse_device_name(body)
    phosphenes = _parse_int(body, "discriminable_phosphenes", 96, 0, 10000)
    sync_channels = _parse_int(body, "simultaneous_stim_channels", 12, 1, 1024)
    s1_charge_nc = _parse_float(body, "charge_per_phase_nc", 16.0, 0.0, 1000.0)
    tactile_latency_ms = _parse_float(body, "contact_to_s1_latency_ms", 18.5, 0.0, 5000.0)
    auditory_latency_ms = _parse_float(body, "phase_lock_latency_ms", 4.5, 0.0, 1000.0)
    sin_gain_db = _parse_float(body, "speech_in_noise_gain_db", 6.2, -100.0, 100.0)

    vision = verify_v1_cortical_vision(
        device_name=device,
        discriminable_phosphenes=phosphenes,
        simultaneous_stim_channels=sync_channels,
    )
    tactile = verify_s1_tactile_icms(
        device_name=f"{device}-S1Touch",
        charge_per_phase_nc=s1_charge_nc,
        contact_to_s1_latency_ms=tactile_latency_ms,
    )
    auditory = verify_auditory_tinnitus_bci(
        device_name=f"{device}-Auditory",
        phase_lock_latency_ms=auditory_latency_ms,
        speech_in_noise_gain_db=sin_gain_db,
    )
    sensory_safe = bool(vision["passed"] and tactile["passed"] and auditory["passed"])
    return {
        "device_name": device,
        "discriminable_phosphenes": phosphenes,
        "sensory_safe": sensory_safe,
        "v1_vision": vision,
        "s1_tactile": tactile,
        "auditory_bci": auditory,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/sensory/verify":
        try:
            result = evaluate_sensory_suite(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}

        device = result["device_name"]
        phosphenes = result["discriminable_phosphenes"]
        sensory_safe = result["sensory_safe"]
        vision = result["v1_vision"]
        tactile = result["s1_tactile"]
        auditory = result["auditory_bci"]

        proj = store.create_project(tid, actor, device, "sensory-bci", "V1 Vision / S1 Tactile / Auditory", phosphenes)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurovision_sensory_suite",
            body,
            {"sensory_safe": sensory_safe, "v1_vision": vision, "s1_tactile": tactile, "auditory_bci": auditory},
        )
        store.record_usage(tid, actor, "sensory_bci_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "sensory_safe": sensory_safe,
            "v1_vision": vision,
            "s1_tactile": tactile,
            "auditory_bci": auditory,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8313, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurovision-sensory",
        product_name="NeuroVision & Sensory Restoration Suite",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    srv.socket.listen(128)

    base_handler = srv.RequestHandlerClass
    orig_dispatch = base_handler._dispatch

    def _hardened_dispatch(self: Any, method: str) -> None:
        req_id = make_request_id(self.headers.get("X-Request-Id", ""))
        if method == "POST":
            raw_clen = (self.headers.get("Content-Length") or "0").strip()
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

    base_handler._dispatch = _hardened_dispatch  # type: ignore[method-assign]
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8313"))
    srv = build_server(port=p)
    print(f"NeuroVision & Sensory Restoration Suite live on http://127.0.0.1:{p}/")
    srv.serve_forever()
