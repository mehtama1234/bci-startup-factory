"""Standalone Product #28: NeuroMicro (prototype). Compares four typed numbers for a brain micro-robot plan and a
directional DBS lead setting with fixed rule-of-thumb limits. It does not navigate, steer or simulate anything."""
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

from packages.bci_cns_microrobot import verify_cns_microrobot_delivery
from packages.bci_directional_dbs import verify_directional_dbs_steering
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

MAX_BODY_BYTES = 1_048_576
MAX_ROBOT_NAME_LEN = 60

# Prototype rule-of-thumb gate limits (must remain fail-closed)
MAX_SPEED_MM_S = 2.0
MAX_TRACKING_ERROR_MM = 0.5
MIN_TARGET_VTA_PCT = 70.0
MAX_CAPSULE_SPILLOVER_PCT = 10.0

PRICING = [
    {
        "id": "micro_pro",
        "name": "Precision Neuro Pro",
        "price_usd_mo": 1199,
        "seats": 10,
        "features": [
            "Micro-robot speed and tracking-error limit check (prototype)",
            "Directional DBS target coverage and spill limit check (prototype)",
            "Saved history of runs (planned, not built yet)",
        ],
    },
    {
        "id": "micro_enterprise",
        "name": "Deep-Brain Enterprise",
        "price_usd_mo": 3999,
        "seats": 50,
        "features": [
            "Shared records across several research sites (planned, not built yet)",
            "Separate database per customer (planned, not built yet)",
            "Export of results (planned, formats not decided yet)",
        ],
    },
]


def _reject_nonfinite_json_constant(token: str) -> Any:
    raise ValueError(f"non_finite_json_constant:{token}")


def _parse_bounded_number(
    body: Dict[str, Any],
    field: str,
    default: float,
    lo: float,
    hi: float,
) -> float:
    raw = body.get(field, default)
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError(f"invalid_number:{field}")
    val = float(raw)
    if not math.isfinite(val):
        raise ValueError(f"non_finite_number:{field}")
    if val < lo or val > hi:
        raise ValueError(f"out_of_range:{field}:{lo}..{hi}")
    return val


def _parse_robot_name(body: Dict[str, Any]) -> str:
    raw = body.get("robot_name", "Demo-Robot-1")
    if not isinstance(raw, str):
        raise ValueError("invalid_robot_name")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        raise ValueError("invalid_robot_name_control_chars")
    name = raw.strip()
    if not name or len(name) > MAX_ROBOT_NAME_LEN:
        raise ValueError(f"invalid_robot_name_length:1..{MAX_ROBOT_NAME_LEN}")
    return name


def evaluate_micro_dbs(body: Any) -> Tuple[int, Dict[str, Any]]:
    """Validate inputs and evaluate both CNS micro-robot and directional DBS gates (fail-closed)."""
    if not isinstance(body, dict):
        return 400, {"ok": False, "error": "body_must_be_json_object"}
    try:
        robot_name = _parse_robot_name(body)
        speed = _parse_bounded_number(body, "propulsion_speed_mm_s", 1.2, 0.0, 10.0)
        tracking = _parse_bounded_number(body, "tracking_error_mm", 0.32, 0.0, 10.0)
        vta = _parse_bounded_number(body, "target_vta_overlap_pct", 82.0, 0.0, 100.0)
        spill = _parse_bounded_number(body, "internal_capsule_spillover_pct", 4.5, 0.0, 100.0)
    except ValueError as exc:
        return 400, {"ok": False, "error": str(exc)}

    micro = verify_cns_microrobot_delivery(
        robot_name=robot_name,
        propulsion_speed_mm_s=speed,
        tracking_error_mm=tracking,
    )
    dbs = verify_directional_dbs_steering(
        device_name=f"{robot_name}-SteerDBS",
        target_vta_overlap_pct=vta,
        internal_capsule_spillover_pct=spill,
    )

    speed_ok = speed <= MAX_SPEED_MM_S
    tracking_ok = tracking <= MAX_TRACKING_ERROR_MM
    vta_ok = vta >= MIN_TARGET_VTA_PCT
    spill_ok = spill <= MAX_CAPSULE_SPILLOVER_PCT

    micro_passed = bool(micro.get("passed")) and speed_ok and tracking_ok
    dbs_passed = bool(dbs.get("passed")) and vta_ok and spill_ok
    precision_safe = bool(micro_passed and dbs_passed)

    micro = {**micro, "passed": micro_passed}
    dbs = {**dbs, "passed": dbs_passed}

    return 200, {
        "ok": True,
        "robot_name": robot_name,
        "precision_safe": precision_safe,
        "cns_microrobot": micro,
        "directional_dbs": dbs,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/micro/verify":
        status, evaluated = evaluate_micro_dbs(body)
        if status != 200:
            return status, evaluated
        robot_name = evaluated["robot_name"]
        micro = evaluated["cns_microrobot"]
        dbs = evaluated["directional_dbs"]
        precision_safe = evaluated["precision_safe"]
        proj = store.create_project(tid, actor, robot_name, "cns-microrobot-dbs", "Microrobot / Directional DBS", 8)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuromicro_dbs_suite",
            body,
            {"precision_safe": precision_safe, "cns_microrobot": micro, "directional_dbs": dbs},
        )
        store.record_usage(tid, actor, "micro_dbs_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "precision_safe": precision_safe,
            "cns_microrobot": micro,
            "directional_dbs": dbs,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8328, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neuromicro-robot",
        product_name="NeuroMicro (prototype): safety-limit check for brain micro-robots and directional DBS",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )

    base_handler = srv.RequestHandlerClass

    class HardenedNeuroMicroHandler(base_handler):  # type: ignore[valid-type, misc]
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
            if clen > 0:
                raw = self.rfile.read(clen)
                try:
                    parsed = json.loads(raw.decode("utf-8"), parse_constant=_reject_nonfinite_json_constant)
                except Exception:
                    self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                    return
                if not isinstance(parsed, dict):
                    self._send_json(400, {"ok": False, "error": "body_must_be_json_object"}, req_id)
                    return
                self.rfile = io.BytesIO(raw)
            super().do_POST()

    srv.RequestHandlerClass = HardenedNeuroMicroHandler
    srv.request_queue_size = 128
    srv.socket.listen(128)
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8328"))
    srv = build_server(port=p)
    print(f"NeuroMicro prototype (safety-limit check) running on http://127.0.0.1:{p}/")
    srv.serve_forever()
