"""Standalone Product #15: NeuroSonic & Non-Invasive Frontier Suite — Phased tFUS, OPM MEG & SWS Memory SaaS."""
from __future__ import annotations

import io
import json
import math
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_focused_us_neuromod import verify_phased_tfus_aberration
from packages.bci_sleep_memory_reactivation import verify_sws_memory_bci
from packages.bci_spintronics_meg_opm import verify_opm_spintronic_meg
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

MAX_BODY_BYTES = 1_048_576  # 1 MiB

# Physical and UI-aligned input bounds (min_val, max_val, default_val)
NUMERIC_SPECS: Dict[str, Tuple[float, float, float]] = {
    "mechanical_index": (0.0, 5.0, 0.95),
    "ispta_mw_cm2": (0.0, 5000.0, 420.0),
    "sensor_noise_ft_rthz": (0.0, 200.0, 9.5),
    "head_motion_tolerance_deg": (0.0, 180.0, 42.0),
    "upstate_phase_lock_pct": (0.0, 100.0, 86.5),
    "rem_preservation_pct": (0.0, 100.0, 96.0),
}

PRICING = [
    {
        "id": "noninvasive_pro",
        "name": "Team (example price, not live)",
        "price_usd_mo": 799,
        "seats": 10,
        "features": [
            "Planned for up to 10 people",
            "Focused ultrasound (tFUS) design-number check",
            "Wearable brain scanner (OPM-MEG) design-number check",
            "Deep-sleep sound cue (SWS) design-number check",
        ],
    },
    {
        "id": "noninvasive_enterprise",
        "name": "Lab (example price, not live)",
        "price_usd_mo": 2699,
        "seats": 40,
        "features": [
            "Planned for up to 40 people",
            "Everything in Team",
            "Report exports for regulator paperwork (not built yet)",
        ],
    },
]


def _parse_system_name(body: Dict[str, Any]) -> Tuple[str | None, str | None]:
    if "system_name" not in body:
        return "SonoQuant-Frontier-v3", None
    raw = body["system_name"]
    if not isinstance(raw, str):
        return None, "system_name must be a string"
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        return None, "system_name must not contain control characters"
    cleaned = raw.strip()
    if not cleaned or len(cleaned) > 80:
        return None, "system_name must be 1 to 80 characters"
    return cleaned, None


def _parse_finite_float(
    body: Dict[str, Any],
    key: str,
    min_val: float,
    max_val: float,
    default: float,
) -> Tuple[float | None, str | None]:
    if key not in body:
        return default, None
    raw = body[key]
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        return None, f"{key} must be a finite number"
    val = float(raw)
    if not math.isfinite(val):
        return None, f"{key} must be finite (NaN/Infinity not allowed)"
    if val < min_val or val > max_val:
        return None, f"{key} must be between {min_val} and {max_val}"
    return val, None


def evaluate_noninvasive_suite(body: Any) -> Tuple[int, Dict[str, Any]]:
    """Validate inputs fail-closed and evaluate all three non-invasive BCI gates."""
    if not isinstance(body, dict):
        return 400, {"ok": False, "error": "body_must_be_json_object"}

    errors: List[str] = []
    system, sys_err = _parse_system_name(body)
    if sys_err:
        errors.append(sys_err)

    parsed: Dict[str, float] = {}
    for key, (lo, hi, default) in NUMERIC_SPECS.items():
        val, err = _parse_finite_float(body, key, lo, hi, default)
        if err:
            errors.append(err)
        elif val is not None:
            parsed[key] = val

    if errors or system is None:
        return 400, {"ok": False, "error": "validation_error", "details": errors}

    tfus = verify_phased_tfus_aberration(
        system_name=f"{system}-tFUS",
        mechanical_index=parsed["mechanical_index"],
        ispta_mw_cm2=parsed["ispta_mw_cm2"],
    )
    opm = verify_opm_spintronic_meg(
        system_name=f"{system}-OPM",
        sensor_noise_ft_rthz=parsed["sensor_noise_ft_rthz"],
        head_motion_tolerance_deg=parsed["head_motion_tolerance_deg"],
    )
    sws = verify_sws_memory_bci(
        system_name=f"{system}-SWS",
        upstate_phase_lock_pct=parsed["upstate_phase_lock_pct"],
        rem_preservation_pct=parsed["rem_preservation_pct"],
    )
    noninvasive_ready = bool(tfus["passed"] and opm["passed"] and sws["passed"])
    return 200, {
        "system_name": system,
        "noninvasive_ready": noninvasive_ready,
        "phased_tfus": tfus,
        "opm_meg": opm,
        "sws_memory": sws,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/noninvasive/verify":
        status, result = evaluate_noninvasive_suite(body)
        if status != 200:
            return status, result
        system = result["system_name"]
        noninvasive_ready = result["noninvasive_ready"]
        tfus = result["phased_tfus"]
        opm = result["opm_meg"]
        sws = result["sws_memory"]
        proj = store.create_project(tid, actor, system, "non-invasive-frontier", "tFUS / OPM-MEG / SWS", 192)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurosonic_noninvasive_suite",
            body,
            {"noninvasive_ready": noninvasive_ready, "phased_tfus": tfus, "opm_meg": opm, "sws_memory": sws},
        )
        store.record_usage(tid, actor, "noninvasive_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "noninvasive_ready": noninvasive_ready,
            "phased_tfus": tfus,
            "opm_meg": opm,
            "sws_memory": sws,
        }
    return None


def _reject_non_finite_constant(token: str) -> Any:
    raise ValueError(f"non_finite_json_constant:{token}")


def build_server(host: str = "0.0.0.0", port: int = 8315, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurosonic-noninvasive",
        product_name="NeuroSonic & Non-Invasive Frontier Suite",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )

    base_handler = srv.RequestHandlerClass

    class _HardenedProductHandler(base_handler):  # type: ignore[valid-type,misc]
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
                except Exception:
                    self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                    return
                if not isinstance(parsed, dict):
                    self._send_json(400, {"ok": False, "error": "body_must_be_json_object"}, req_id)
                    return

            self.rfile = io.BytesIO(raw_body)
            super().do_POST()

    srv.RequestHandlerClass = _HardenedProductHandler
    srv.request_queue_size = 128
    srv.socket.listen(128)
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8315"))
    srv = build_server(port=p)
    print(f"NeuroSonic & Non-Invasive Frontier Suite live on http://127.0.0.1:{p}/")
    srv.serve_forever()
