"""Standalone Product #14: NeuroRehab & Mobility OS — Stroke BCI-FES, Epidural Spinal Gait & Shared-Autonomy Wheelchair SaaS."""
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

from packages.bci_epidural_spinal_gait import verify_ees_gait_bridge
from packages.bci_storage import SQLiteProjectStore
from packages.bci_stroke_neuroplasticity import model_stroke_neuroplasticity
from packages.bci_wheelchair_mobility_safety import verify_bci_wheelchair_safety
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "rehab_pro",
        "name": "Rehab Pro",
        "price_usd_mo": 799,
        "seats": 10,
        "features": [
            "Stroke arm therapy check (computer model, prototype)",
            "Assisted walking timing check (computer model, prototype)",
            "Brain-steered wheelchair with automatic braking check (model limits, not an ISO standard test)",
        ],
    },
    {
        "id": "rehab_enterprise",
        "name": "Rehab Network Enterprise",
        "price_usd_mo": 2799,
        "seats": 50,
        "features": [
            "Shared result history across clinics: not built yet",
            "Separate data storage per clinic and exports: not built yet",
            "Records for regulators: not built yet (no compliance claimed)",
        ],
    },
]


def _parse_system_name(body: Dict[str, Any]) -> str:
    raw = body["system_name"] if "system_name" in body else "NeuroRehab-Suite-v2"
    if not isinstance(raw, str):
        raise ValueError("system_name must be a string")
    if any(ord(ch) < 32 for ch in raw):
        raise ValueError("system_name must not contain control characters")
    name = raw.strip()
    if not name or len(name) > 120:
        raise ValueError("system_name must be 1 to 120 characters")
    return name


def _parse_finite_float(
    body: Dict[str, Any],
    key: str,
    default: float,
    *,
    min_val: float,
    max_val: float,
    strict_min: bool = False,
) -> float:
    raw = body[key] if key in body else default
    if isinstance(raw, bool) or raw is None or isinstance(raw, (list, dict)):
        raise ValueError(f"{key} must be a finite number")
    if isinstance(raw, str):
        s = raw.strip()
        if not s:
            raise ValueError(f"{key} must be a finite number")
        val = float(s)
    elif isinstance(raw, (int, float)):
        val = float(raw)
    else:
        raise ValueError(f"{key} must be a finite number")
    if not math.isfinite(val):
        raise ValueError(f"{key} must be finite")
    if (strict_min and val <= min_val) or (not strict_min and val < min_val) or val > max_val:
        raise ValueError(f"{key} out of allowed range")
    return val


def _parse_strict_int(
    body: Dict[str, Any],
    key: str,
    default: int,
    *,
    min_val: int,
    max_val: int,
) -> int:
    raw = body[key] if key in body else default
    if isinstance(raw, bool) or raw is None or isinstance(raw, (list, dict)):
        raise ValueError(f"{key} must be an integer")
    if isinstance(raw, int):
        val = raw
    elif isinstance(raw, float):
        if not math.isfinite(raw) or not raw.is_integer():
            raise ValueError(f"{key} must be a finite integer")
        val = int(raw)
    elif isinstance(raw, str):
        s = raw.strip()
        if not s:
            raise ValueError(f"{key} must be an integer")
        val = int(s)
    else:
        raise ValueError(f"{key} must be an integer")
    if val < min_val or val > max_val:
        raise ValueError(f"{key} out of allowed range")
    return val


def _run_models(system: str, body: Dict[str, Any]):
    intent_ms = _parse_finite_float(
        body, "intent_to_actuation_ms", 125.0, min_val=0.0, max_val=60000.0, strict_min=True
    )
    sessions_wk = _parse_strict_int(body, "sessions_per_week", 5, min_val=1, max_val=21)
    ees_ms = _parse_finite_float(
        body, "decode_to_ees_latency_ms", 48.0, min_val=0.0, max_val=60000.0, strict_min=True
    )
    walk_gain = _parse_finite_float(
        body, "walk_10m_speed_gain_m_s", 0.24, min_val=0.0, max_val=20.0, strict_min=False
    )
    estop_ms = _parse_finite_float(
        body, "emergency_stop_latency_ms", 140.0, min_val=0.0, max_val=60000.0, strict_min=True
    )
    clearance_m = _parse_finite_float(
        body, "min_obstacle_clearance_m", 0.45, min_val=0.0, max_val=100.0, strict_min=False
    )

    stroke = model_stroke_neuroplasticity(
        system_name=f"{system}-FES",
        intent_to_actuation_ms=intent_ms,
        sessions_per_week=sessions_wk,
    )
    gait = verify_ees_gait_bridge(
        system_name=f"{system}-EES",
        decode_to_ees_latency_ms=ees_ms,
        walk_10m_speed_gain_m_s=walk_gain,
    )
    wheelchair = verify_bci_wheelchair_safety(
        platform_name=f"{system}-Chair",
        emergency_stop_latency_ms=estop_ms,
        min_obstacle_clearance_m=clearance_m,
    )
    return stroke, gait, wheelchair


def evaluate_rehab_payload(body: Any) -> Dict[str, Any]:
    if not isinstance(body, dict):
        raise ValueError("request body must be a JSON object")
    system = _parse_system_name(body)
    stroke, gait, wheelchair = _run_models(system, body)
    rehab_ready = bool(stroke["passed"] and gait["passed"] and wheelchair["passed"])
    return {
        "system_name": system,
        "rehab_ready": rehab_ready,
        "stroke_plasticity": stroke,
        "ees_gait": gait,
        "wheelchair_safety": wheelchair,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/rehab/evaluate":
        if not isinstance(body, dict):
            return 400, {"ok": False, "error": "request_body_must_be_object"}
        try:
            evaluated = evaluate_rehab_payload(body)
        except (TypeError, ValueError) as exc:
            # Bad input should get a plain 400 reply, not a dropped connection.
            return 400, {"ok": False, "error": str(exc) or "one of the numbers could not be used"}
        system = evaluated["system_name"]
        rehab_ready = evaluated["rehab_ready"]
        stroke = evaluated["stroke_plasticity"]
        gait = evaluated["ees_gait"]
        wheelchair = evaluated["wheelchair_safety"]
        proj = store.create_project(tid, actor, system, "neurorehab-mobility", "Stroke / SCI Gait / Mobility", 32)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurorehab_mobility_suite",
            body,
            {"rehab_ready": rehab_ready, "stroke_plasticity": stroke, "ees_gait": gait, "wheelchair_safety": wheelchair},
        )
        store.record_usage(tid, actor, "neurorehab_eval", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "rehab_ready": rehab_ready,
            "stroke_plasticity": stroke,
            "ees_gait": gait,
            "wheelchair_safety": wheelchair,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8314, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurorehab-mobility",
        product_name="NeuroRehab & Mobility OS",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    srv.socket.listen(128)
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8314"))
    srv = build_server(port=p)
    print(f"NeuroRehab & Mobility OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
