"""Standalone Product #25: NeuroTMS Clinic (prototype by NeuroForge OS) — rule checks for a TMS and home tDCS plan. Not a medical device."""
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

from packages.bci_home_tdcs import verify_home_tdcs_and_acoustic
from packages.bci_saint_tms import verify_saint_tms_protocol
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

MAX_BODY_BYTES = 1_048_576  # 1 MiB
_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")

PRICING = [
    {
        "id": "tms_pro",
        "name": "Clinic Pro",
        "price_usd_mo": 799,
        "seats": 10,
        "features": [
            "Planned: TMS strength (IFCN guidance) and coil temperature checks",
            "Planned: neuronavigation targeting error check",
            "Planned: home tDCS current and device noise checks",
        ],
    },
    {
        "id": "tms_enterprise",
        "name": "Multi-Clinic Enterprise",
        "price_usd_mo": 2799,
        "seats": 50,
        "features": [
            "Planned, not built yet: one view across several clinics",
            "Planned, not built yet: separate data store per clinic and result exports",
            "Planned: tamper-evident result receipt codes (no regulatory compliance claimed)",
        ],
    },
]


def _reject_non_finite_constant(token: str) -> Any:
    raise ValueError(f"non_finite_json_constant:{token}")


def _parse_finite_float(
    body: Dict[str, Any],
    key: str,
    default: float,
    *,
    min_val: float,
    max_val: float,
) -> float:
    if key not in body:
        return default
    raw = body[key]
    if isinstance(raw, bool) or raw is None or isinstance(raw, (list, dict)):
        raise ValueError(f"{key} must be a finite number")
    try:
        val = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{key} must be a finite number") from exc
    if not math.isfinite(val):
        raise ValueError(f"{key} must be finite")
    if val < min_val or val > max_val:
        raise ValueError(f"{key} must be between {min_val} and {max_val}")
    return val


def _parse_int(
    body: Dict[str, Any],
    key: str,
    default: int,
    *,
    min_val: int,
    max_val: int,
) -> int:
    if key not in body:
        return default
    raw = body[key]
    if isinstance(raw, bool) or raw is None or isinstance(raw, (list, dict)):
        raise ValueError(f"{key} must be an integer")
    if isinstance(raw, float):
        if not math.isfinite(raw) or not raw.is_integer():
            raise ValueError(f"{key} must be an integer")
        val = int(raw)
    elif isinstance(raw, int):
        val = raw
    elif isinstance(raw, str):
        try:
            fval = float(raw.strip())
        except ValueError as exc:
            raise ValueError(f"{key} must be an integer") from exc
        if not math.isfinite(fval) or not fval.is_integer():
            raise ValueError(f"{key} must be an integer")
        val = int(fval)
    else:
        raise ValueError(f"{key} must be an integer")
    if val < min_val or val > max_val:
        raise ValueError(f"{key} must be between {min_val} and {max_val}")
    return val


def _parse_bool(body: Dict[str, Any], key: str, default: bool) -> bool:
    if key not in body:
        return default
    raw = body[key]
    if not isinstance(raw, bool):
        raise ValueError(f"{key} must be a boolean")
    return raw


def _parse_system_name(body: Dict[str, Any], key: str = "system_name", default: str = "RapidNav-iTBS") -> str:
    if key not in body:
        return default
    raw = body[key]
    if not isinstance(raw, str):
        raise ValueError(f"{key} must be a string")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        raise ValueError(f"{key} must not contain control characters")
    cleaned = raw.strip()
    if not cleaned:
        raise ValueError(f"{key} must not be empty")
    if len(cleaned) > 120:
        raise ValueError(f"{key} must be 120 characters or fewer")
    return cleaned


def sanitize_export_filename(name: str, suffix: str = ".json") -> str:
    """Strip CR/LF, path separators, quotes, and unsafe characters for Content-Disposition."""
    base = _SAFE_FILENAME_RE.sub("_", str(name or "")).strip("._-")
    if not base:
        base = "neurotms-plan"
    base = base[:64]
    if not base.lower().endswith(suffix.lower()):
        base = f"{base}{suffix}"
    return base


def evaluate_clinic_plan(body: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and evaluate a combined clinic TMS + home tDCS plan. Fails closed on invalid input."""
    if not isinstance(body, dict):
        raise ValueError("request body must be a JSON object")

    system = _parse_system_name(body, "system_name", "RapidNav-iTBS")
    intensity_pct_rmt = _parse_finite_float(body, "intensity_pct_rmt", 90.0, min_val=1.0, max_val=300.0)
    fmri_nav_error_mm = _parse_finite_float(body, "fmri_nav_error_mm", 1.2, min_val=0.0, max_val=100.0)
    current_ma = _parse_finite_float(body, "current_ma", 2.0, min_val=0.0, max_val=50.0)

    pulses_per_session = _parse_int(body, "pulses_per_session", 1800, min_val=1, max_val=10000)
    sessions_per_day = _parse_int(body, "sessions_per_day", 10, min_val=1, max_val=50)
    inter_session_minutes = _parse_finite_float(body, "inter_session_minutes", 50.0, min_val=0.0, max_val=1440.0)
    coil_surface_temp_c = _parse_finite_float(body, "coil_surface_temp_c", 38.5, min_val=0.0, max_val=100.0)
    sponge_area_cm2 = _parse_finite_float(body, "sponge_area_cm2", 35.0, min_val=1.0, max_val=500.0)
    contact_impedance_kohm = _parse_finite_float(body, "contact_impedance_kohm", 8.5, min_val=0.0, max_val=200.0)
    auto_ramp_down_enabled = _parse_bool(body, "auto_ramp_down_enabled", True)
    acoustic_spl_dba = _parse_finite_float(body, "acoustic_spl_dba", 52.0, min_val=0.0, max_val=150.0)

    tms = verify_saint_tms_protocol(
        system_name=system,
        intensity_pct_rmt=intensity_pct_rmt,
        pulses_per_session=pulses_per_session,
        sessions_per_day=sessions_per_day,
        inter_session_minutes=inter_session_minutes,
        fmri_nav_error_mm=fmri_nav_error_mm,
        coil_surface_temp_c=coil_surface_temp_c,
    )
    tdcs = verify_home_tdcs_and_acoustic(
        device_name=f"{system}-HomeTDCS",
        current_ma=current_ma,
        sponge_area_cm2=sponge_area_cm2,
        contact_impedance_kohm=contact_impedance_kohm,
        auto_ramp_down_enabled=auto_ramp_down_enabled,
        acoustic_spl_dba=acoustic_spl_dba,
    )
    clinic_ready = bool(tms["passed"] and tdcs["passed"])
    return {
        "system_name": system,
        "clinic_ready": clinic_ready,
        "saint_tms": tms,
        "home_tdcs": tdcs,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/tms/verify":
        try:
            result = evaluate_clinic_plan(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": "invalid_input", "detail": str(exc)}

        system = result["system_name"]
        clinic_ready = result["clinic_ready"]
        tms = result["saint_tms"]
        tdcs = result["home_tdcs"]

        proj = store.create_project(tid, actor, system, "tms-tdcs", "SAINT iTBS / Home tDCS", 10)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurotms_clinic_suite",
            body,
            {"clinic_ready": clinic_ready, "saint_tms": tms, "home_tdcs": tdcs},
        )
        store.record_usage(tid, actor, "tms_clinic_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "clinic_ready": clinic_ready,
            "saint_tms": tms,
            "home_tdcs": tdcs,
        }

    if method == "POST" and path == "/api/tms/export":
        try:
            result = evaluate_clinic_plan(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": "invalid_input", "detail": str(exc)}

        raw_fname = body.get("filename", result["system_name"])
        if not isinstance(raw_fname, str):
            raw_fname = result["system_name"]
        safe_fname = sanitize_export_filename(raw_fname, suffix=".json")
        payload_bytes = json.dumps(
            {
                "ok": True,
                "product": "neurotms-clinic",
                "system_name": result["system_name"],
                "clinic_ready": result["clinic_ready"],
                "saint_tms": result["saint_tms"],
                "home_tdcs": result["home_tdcs"],
            },
            indent=2,
            allow_nan=False,
        ).encode("utf-8")
        return 200, {
            "_binary": payload_bytes,
            "_content_type": "application/json; charset=utf-8",
            "_filename": safe_fname,
        }

    return None


def build_server(host: str = "0.0.0.0", port: int = 8325, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurotms-clinic",
        product_name="NeuroTMS Clinic (prototype)",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    srv.socket.listen(128)

    orig_handler_cls = srv.RequestHandlerClass

    class HardenedNeuroTMSHandler(orig_handler_cls):
        def _dispatch(self, method: str) -> None:
            req_id = self.headers.get("X-Request-Id", "") or "req"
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
                raw = self.rfile.read(clen) if clen > 0 else b""
                if clen > 0:
                    try:
                        parsed = json.loads(raw.decode("utf-8"), parse_constant=_reject_non_finite_constant)
                    except Exception:
                        self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                        return
                    if not isinstance(parsed, dict):
                        self._send_json(400, {"ok": False, "error": "json_body_must_be_object"}, req_id)
                        return
                self.rfile = io.BytesIO(raw)
            try:
                super()._dispatch(method)
            except Exception:
                self._send_json(400, {"ok": False, "error": "bad_request"}, req_id)

    srv.RequestHandlerClass = HardenedNeuroTMSHandler
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8325"))
    srv = build_server(port=p)
    print(f"NeuroTMS Clinic (prototype) live on http://127.0.0.1:{p}/")
    srv.serve_forever()
