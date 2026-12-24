"""Standalone Product #23: NeuroSterile & Battery Verification Bench — ISO 11135 Sterilization & 10-Yr Battery Aging SaaS."""
from __future__ import annotations

import io
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_battery_thermal_aging import model_implant_battery_aging
from packages.bci_sterilization_val import verify_sterilization_and_packaging
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

ALLOWED_METHODS = ("EtO_ISO11135", "Gamma_ISO11137")
ALLOWED_CHEMISTRIES = ("medical_li_ion_lco", "solid_state")
MIN_SHELF_LIFE_MONTHS = 1.0
MAX_SHELF_LIFE_MONTHS = 120.0
MIN_TARGET_YEARS = 1
MAX_TARGET_YEARS = 15
MIN_RECHARGES_PER_WEEK = 0.5
MAX_RECHARGES_PER_WEEK = 14.0
MAX_DEVICE_NAME_LEN = 120
MAX_REQUEST_BODY_BYTES = 1_048_576

SHELF_LIFE_MIN_PASS_MONTHS = 12.0
BATTERY_MIN_SOH_PCT = 78.0
BATTERY_MAX_DELTA_T_C = 2.0
BATTERY_MAX_SWELLING_PCT = 8.0

PRICING = [
    {
        "id": "sterile_pro",
        "name": "Pre-clinical QA (planned, example price, not live)",
        "price_usd_mo": 899,
        "seats": 10,
        "features": [
            "Prototype sterilization desk check (method and shelf life; other values fixed examples)",
            "Packaging shelf-life rule (12 months or more)",
            "Simple battery wear and swelling model (prototype, not lab-checked)",
        ],
    },
    {
        "id": "sterile_enterprise",
        "name": "Larger teams (planned, example price, not live)",
        "price_usd_mo": 2999,
        "seats": 50,
        "features": [
            "Planned: checks for many devices at once (not built yet)",
            "Planned: separate database per team (not built yet)",
            "Planned: exportable reports (not built yet)",
        ],
    },
]


def _reject_non_finite(token: str) -> Any:
    raise ValueError(f"non_finite_json_constant:{token}")


def _sanitize_filename(filename: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", str(filename or "export.bin")).strip("._")
    return cleaned[:100] or "export.bin"


def _parse_device_name(val: Any) -> str:
    if not isinstance(val, str):
        raise ValueError("invalid_device_name")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in val):
        raise ValueError("invalid_device_name")
    s = val.strip()
    if not s or len(s) > MAX_DEVICE_NAME_LEN:
        raise ValueError("invalid_device_name")
    return s


def _parse_choice(val: Any, field: str, allowed: Tuple[str, ...]) -> str:
    if not isinstance(val, str) or val not in allowed:
        raise ValueError(f"invalid_{field}")
    return val


def _parse_finite_float(val: Any, field: str, min_val: float, max_val: float) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"invalid_{field}")
    f = float(val)
    if not math.isfinite(f):
        raise ValueError(f"{field}_must_be_finite")
    if f < min_val or f > max_val:
        raise ValueError(f"{field}_out_of_range")
    return f


def _parse_strict_int(val: Any, field: str, min_val: int, max_val: int) -> int:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"invalid_{field}")
    if isinstance(val, float):
        if not math.isfinite(val) or not val.is_integer():
            raise ValueError(f"{field}_must_be_integer")
        iv = int(val)
    else:
        iv = int(val)
    if iv < min_val or iv > max_val:
        raise ValueError(f"{field}_out_of_range")
    return iv


def evaluate_sterile_battery(body: Dict[str, Any]) -> Dict[str, Any]:
    """Validate inputs strictly (fail-closed) and evaluate sterilization + 10-yr battery aging."""
    if not isinstance(body, dict):
        raise ValueError("json_body_must_be_object")

    device = _parse_device_name(body["device_name"] if "device_name" in body else "VenoLink Stent-16")
    method = _parse_choice(
        body["method"] if "method" in body else "EtO_ISO11135",
        "method",
        ALLOWED_METHODS,
    )
    shelf_months = _parse_finite_float(
        body["astm_f1980_shelf_life_months"] if "astm_f1980_shelf_life_months" in body else 24.0,
        "astm_f1980_shelf_life_months",
        MIN_SHELF_LIFE_MONTHS,
        MAX_SHELF_LIFE_MONTHS,
    )
    chemistry = _parse_choice(
        body["cell_chemistry"] if "cell_chemistry" in body else "medical_li_ion_lco",
        "cell_chemistry",
        ALLOWED_CHEMISTRIES,
    )
    target_years = _parse_strict_int(
        body["target_years"] if "target_years" in body else 10,
        "target_years",
        MIN_TARGET_YEARS,
        MAX_TARGET_YEARS,
    )
    recharges_per_week = _parse_finite_float(
        body["recharges_per_week"] if "recharges_per_week" in body else 5.0,
        "recharges_per_week",
        MIN_RECHARGES_PER_WEEK,
        MAX_RECHARGES_PER_WEEK,
    )

    sterile = verify_sterilization_and_packaging(
        device_name=device,
        method=method,
        astm_f1980_shelf_life_months=shelf_months,
    )
    battery = model_implant_battery_aging(
        cell_chemistry=chemistry,
        target_years=target_years,
        recharges_per_week=recharges_per_week,
    )

    end_soh = float(battery["end_soh_pct"])
    delta_t = float(battery["charge_delta_t_c"])
    swelling = float(battery["estimated_swelling_pct"])
    if not (math.isfinite(end_soh) and math.isfinite(delta_t) and math.isfinite(swelling)):
        raise ValueError("non_finite_evaluation_output")

    shelf_ok = shelf_months >= SHELF_LIFE_MIN_PASS_MONTHS
    soh_ok = end_soh >= BATTERY_MIN_SOH_PCT
    thermal_ok = delta_t <= BATTERY_MAX_DELTA_T_C
    swelling_ok = swelling <= BATTERY_MAX_SWELLING_PCT
    preclin_ready = bool(
        bool(sterile.get("passed"))
        and bool(battery.get("passed"))
        and shelf_ok
        and soh_ok
        and thermal_ok
        and swelling_ok
    )

    return {
        "device_name": device,
        "preclin_ready": preclin_ready,
        "sterilization": sterile,
        "battery_aging": battery,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/sterile/verify":
        try:
            evaluated = evaluate_sterile_battery(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}

        device = evaluated["device_name"]
        preclin_ready = evaluated["preclin_ready"]
        sterile = evaluated["sterilization"]
        battery = evaluated["battery_aging"]

        proj = store.create_project(tid, actor, device, "sterile-battery-qa", "ISO 11135 / 10-Yr Battery", 1)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurosterile_battery_suite",
            body,
            {"preclin_ready": preclin_ready, "sterilization": sterile, "battery_aging": battery},
        )
        store.record_usage(tid, actor, "sterile_battery_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "preclin_ready": preclin_ready,
            "sterilization": sterile,
            "battery_aging": battery,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8323, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurosterile-hil",
        product_name="NeuroSterile & Battery Verification Bench",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    base_handler = srv.RequestHandlerClass

    class _HardenedProductHandler(base_handler):  # type: ignore[valid-type,misc]
        def _send_binary(self, status: int, data: bytes, content_type: str, filename: str, req_id: str) -> None:
            super()._send_binary(status, data, content_type, _sanitize_filename(filename), req_id)

        def do_POST(self) -> None:
            req_id = make_request_id(self.headers.get("X-Request-Id", ""))
            raw_clen = (self.headers.get("Content-Length") or "0").strip()
            try:
                clen = int(raw_clen)
            except ValueError:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
                return
            if clen < 0:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
                return
            if clen > MAX_REQUEST_BODY_BYTES:
                self._send_json(413, {"ok": False, "error": "payload_too_large"}, req_id)
                return
            raw_body = self.rfile.read(clen) if clen > 0 else b""
            if clen > 0:
                try:
                    parsed = json.loads(raw_body.decode("utf-8"), parse_constant=_reject_non_finite)
                except Exception:
                    self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                    return
                if not isinstance(parsed, dict):
                    self._send_json(400, {"ok": False, "error": "json_body_must_be_object"}, req_id)
                    return
            self.rfile = io.BytesIO(raw_body)
            super().do_POST()

    srv.RequestHandlerClass = _HardenedProductHandler
    srv.request_queue_size = 128
    srv.socket.listen(128)
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8323"))
    srv = build_server(port=p)
    print(f"NeuroSterile & Battery Verification Bench live on http://127.0.0.1:{p}/")
    srv.serve_forever()
