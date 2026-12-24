"""Standalone Product #11: Neurosurgical Sim (prototype). Compares typed surgery-plan numbers with fixed prototype limits. Not a medical device."""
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
from packages.bci_surgical_cadaver_sim import verify_cadaver_rehearsal
from packages.bci_surgical_nav_robot import verify_robotic_neurosurgery
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "surg_pro",
        "name": "Team",
        "price_usd_mo": 1199,
        "seats": 10,
        "features": [
            "Example price, not live. Price not set yet.",
            "Compares typed robot accuracy numbers (position error, vessel gap) with fixed prototype limits",
            "Compares typed cadaver practice numbers (surgeons, time, implant height) with fixed prototype limits",
        ],
    },
    {
        "id": "surg_enterprise",
        "name": "Hospital",
        "price_usd_mo": 3999,
        "seats": 50,
        "features": [
            "Example price, not live. Price not set yet.",
            "Records across many surgeons (planned, not built yet)",
            "Audit trail of who checked what (planned, not built yet, not validated)",
        ],
    },
]


MAX_NAME_LEN = 120


def _parse_name(body: Dict[str, Any], key: str, default: str) -> str:
    if key not in body:
        return default
    raw = body[key]
    if not isinstance(raw, str):
        raise ValueError(f"{key} must be a string.")
    cleaned = raw.strip()
    if not cleaned:
        raise ValueError(f"{key} must not be empty.")
    if len(cleaned) > MAX_NAME_LEN:
        raise ValueError(f"{key} must be at most {MAX_NAME_LEN} characters.")
    if any(ord(ch) < 32 for ch in cleaned):
        raise ValueError(f"{key} must not contain control characters.")
    return cleaned


def _parse_finite_float(
    body: Dict[str, Any],
    key: str,
    default: float,
    min_val: float,
    max_val: float,
    *,
    strict_min: bool = False,
) -> float:
    if key not in body:
        return default
    raw = body[key]
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError(f"{key} must be a finite number.")
    val = float(raw)
    if not math.isfinite(val):
        raise ValueError(f"{key} must be finite (not NaN or Infinity).")
    if (strict_min and val <= min_val) or (not strict_min and val < min_val):
        op = ">" if strict_min else ">="
        raise ValueError(f"{key} must be {op} {min_val}.")
    if val > max_val:
        raise ValueError(f"{key} must be <= {max_val}.")
    return val


def _parse_int(
    body: Dict[str, Any],
    key: str,
    default: int,
    min_val: int,
    max_val: int,
) -> int:
    if key not in body:
        return default
    raw = body[key]
    if isinstance(raw, bool):
        raise ValueError(f"{key} must be an integer, not a boolean.")
    if isinstance(raw, int):
        val = raw
    elif isinstance(raw, float) and math.isfinite(raw) and raw.is_integer():
        val = int(raw)
    else:
        raise ValueError(f"{key} must be an integer.")
    if val < min_val or val > max_val:
        raise ValueError(f"{key} must be between {min_val} and {max_val}.")
    return val


def evaluate_surgical_rehearsal(body: Any) -> Dict[str, Any]:
    """Validate inputs strictly (fail-closed) and run robotic + cadaver rehearsal checks."""
    if not isinstance(body, dict):
        raise ValueError("Request body must be a JSON object.")

    robot_name = _parse_name(body, "robot_name", "NeuroForge-MicroThread-R3")
    device_name = _parse_name(body, "device_name", "SpikeLink-1024")
    threads = _parse_int(body, "threads_planned", 64, 1, 1024)
    registration_rmse_mm = _parse_finite_float(body, "registration_rmse_mm", 0.28, 0.0, 100.0)
    pial_vessel_clearance_mm = _parse_finite_float(body, "pial_vessel_clearance_mm", 0.42, 0.0, 100.0)
    independent_surgeons_n = _parse_int(body, "independent_surgeons_n", 4, 0, 1000)
    mean_implant_minutes = _parse_finite_float(body, "mean_implant_minutes", 64.0, 0.0, 1440.0, strict_min=True)
    skull_protrusion_mm = _parse_finite_float(body, "skull_protrusion_mm", 0.85, 0.0, 100.0)

    robot = verify_robotic_neurosurgery(
        robot_name=robot_name,
        registration_rmse_mm=registration_rmse_mm,
        pial_vessel_clearance_mm=pial_vessel_clearance_mm,
        threads_planned=threads,
    )
    cadaver = verify_cadaver_rehearsal(
        device_name=device_name,
        independent_surgeons_n=independent_surgeons_n,
        mean_implant_minutes=mean_implant_minutes,
        skull_protrusion_mm=skull_protrusion_mm,
    )
    gates_ok = (
        math.isfinite(registration_rmse_mm)
        and registration_rmse_mm <= 0.50
        and math.isfinite(pial_vessel_clearance_mm)
        and pial_vessel_clearance_mm >= 0.25
        and independent_surgeons_n >= 3
        and math.isfinite(mean_implant_minutes)
        and mean_implant_minutes <= 90.0
        and math.isfinite(skull_protrusion_mm)
        and skull_protrusion_mm <= 1.5
    )
    surgical_ready = bool(robot.get("passed") and cadaver.get("passed") and gates_ok)
    return {
        "robot_name": robot_name,
        "device_name": device_name,
        "threads_planned": threads,
        "surgical_ready": surgical_ready,
        "robotic_nav": robot,
        "cadaver_rehearsal": cadaver,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/surgical/rehearse":
        try:
            result = evaluate_surgical_rehearsal(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": "invalid_input", "detail": str(exc)}

        robot_name = result["robot_name"]
        device = result["device_name"]
        threads = result["threads_planned"]
        robot = result["robotic_nav"]
        cadaver = result["cadaver_rehearsal"]
        surgical_ready = result["surgical_ready"]

        proj = store.create_project(tid, actor, f"{robot_name} / {device}", "robotic-neurosurgery", "Pre-IDE Surgical Rehearsal", threads)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurosurgical_rehearsal_suite",
            body,
            {"surgical_ready": surgical_ready, "robotic_nav": robot, "cadaver_rehearsal": cadaver},
        )
        store.record_usage(tid, actor, "surgical_rehearsal", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "surgical_ready": surgical_ready,
            "robotic_nav": robot,
            "cadaver_rehearsal": cadaver,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8311, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurosurgical-sim",
        product_name="NeuroSurgical Robotics & Cadaver Sim",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    try:
        srv.socket.listen(128)
    except OSError:
        pass
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8311"))
    srv = build_server(port=p)
    print(f"NeuroSurgical Robotics & Cadaver Sim live on http://127.0.0.1:{p}/")
    srv.serve_forever()
