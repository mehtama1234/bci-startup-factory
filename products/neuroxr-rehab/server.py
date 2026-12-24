"""Standalone Product #26: NeuroXR Spatial AAC & VR Rehab Cloud (prototype). Rough rule-of-thumb checks for AR speech boards and VR rehab setups. Not tested against IEEE 1789 or any other standard."""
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

from packages.bci_storage import SQLiteProjectStore
from packages.bci_vr_neurorehab import verify_vr_fes_clinic_fleet
from packages.bci_xr_aac import verify_xr_aac_bci_system
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

MAX_POST_BYTES = 1_048_576

PRICING = [
    {
        "id": "xr_pro",
        "name": "XR Rehab Pro",
        "price_usd_mo": 699,
        "seats": 10,
        "features": [
            "Flicker-rate and eye-plus-brain delay check (rough rules of thumb, not IEEE 1789 tested)",
            "Example device margin estimate (guessed figures, not a real Medicare rate)",
            "VR screen delay and patients-per-therapist check",
        ],
    },
    {
        "id": "xr_enterprise",
        "name": "Spatial Enterprise",
        "price_usd_mo": 2399,
        "seats": 40,
        "features": [
            "Several clinics in one account: not built yet",
            "Billing exports: not built yet",
            "Result codes (a fingerprint of each saved result); no regulatory compliance claimed",
        ],
    },
]


def _parse_finite_float(body: Dict[str, Any], key: str, default: float, lo: float, hi: float) -> float:
    if key not in body:
        return default
    val = body[key]
    if isinstance(val, bool) or val is None or isinstance(val, (list, dict)):
        raise ValueError(f"invalid_{key}")
    try:
        num = float(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid_{key}") from exc
    if not math.isfinite(num):
        raise ValueError(f"non_finite_{key}")
    if num < lo or num > hi:
        raise ValueError(f"out_of_range_{key}")
    return num


def _parse_strict_int(body: Dict[str, Any], key: str, default: int, lo: int, hi: int) -> int:
    if key not in body:
        return default
    val = body[key]
    if isinstance(val, bool) or val is None or isinstance(val, (list, dict)):
        raise ValueError(f"invalid_{key}")
    if isinstance(val, int):
        num = val
    elif isinstance(val, float):
        if not math.isfinite(val) or not val.is_integer():
            raise ValueError(f"invalid_{key}")
        num = int(val)
    elif isinstance(val, str):
        s = val.strip()
        if not s or not (s.isdigit() or (s.startswith("-") and s[1:].isdigit())):
            raise ValueError(f"invalid_{key}")
        num = int(s)
    else:
        raise ValueError(f"invalid_{key}")
    if num < lo or num > hi:
        raise ValueError(f"out_of_range_{key}")
    return num


def _parse_device_name(body: Dict[str, Any]) -> str:
    if "device_name" not in body:
        return "SpatialVox AR-BCI"
    val = body["device_name"]
    if not isinstance(val, str):
        raise ValueError("invalid_device_name")
    name = val.strip()
    if not name or len(name) > 120:
        raise ValueError("invalid_device_name")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in name):
        raise ValueError("invalid_device_name")
    return name


def evaluate_neuroxr_rehab(body: Any) -> Tuple[int, Dict[str, Any]]:
    """Fail-closed domain validator and evaluator for NeuroXR Spatial AAC & VR Rehab."""
    if not isinstance(body, dict):
        return 400, {"ok": False, "error": "json_body_must_be_object"}
    try:
        device = _parse_device_name(body)
        ssvep_flicker_hz = _parse_finite_float(body, "ssvep_flicker_hz", 34.0, 1.0, 100.0)
        flicker_modulation_pct = _parse_finite_float(body, "flicker_modulation_pct", 22.0, 0.0, 100.0)
        gaze_eeg_fusion_latency_ms = _parse_finite_float(body, "gaze_eeg_fusion_latency_ms", 85.0, 1.0, 2000.0)
        typing_speed_wpm = _parse_finite_float(body, "typing_speed_wpm", 24.0, 0.0, 60.0)
        medicare_e2510_reimbursement_usd = _parse_finite_float(
            body, "medicare_e2510_reimbursement_usd", 8400.0, 1.0, 1_000_000.0
        )
        unit_cogs_usd = _parse_finite_float(body, "unit_cogs_usd", 1950.0, 0.0, 1_000_000.0)
        vr_motion_to_photon_ms = _parse_finite_float(body, "vr_motion_to_photon_ms", 14.5, 1.0, 100.0)
        fes_artifact_rejection_db = _parse_finite_float(body, "fes_artifact_rejection_db", 26.0, 0.0, 120.0)
        patients_per_therapist = _parse_strict_int(body, "patients_per_therapist", 4, 1, 20)
    except ValueError as exc:
        return 400, {"ok": False, "error": str(exc)}

    xr = verify_xr_aac_bci_system(
        device_name=device,
        ssvep_flicker_hz=ssvep_flicker_hz,
        flicker_modulation_pct=flicker_modulation_pct,
        gaze_eeg_fusion_latency_ms=gaze_eeg_fusion_latency_ms,
        typing_speed_wpm=typing_speed_wpm,
        medicare_e2510_reimbursement_usd=medicare_e2510_reimbursement_usd,
        unit_cogs_usd=unit_cogs_usd,
    )
    vr = verify_vr_fes_clinic_fleet(
        system_name=f"{device}-VRFleet",
        vr_motion_to_photon_ms=vr_motion_to_photon_ms,
        fes_artifact_rejection_db=fes_artifact_rejection_db,
        patients_per_therapist=patients_per_therapist,
    )
    xr_ready = bool(xr["passed"] and vr["passed"])
    return 200, {
        "device_name": device,
        "xr_ready": xr_ready,
        "xr_aac": xr,
        "vr_fleet": vr,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/xr/verify":
        status, evaluated = evaluate_neuroxr_rehab(body)
        if status != 200:
            return status, evaluated
        device = evaluated["device_name"]
        xr_ready = evaluated["xr_ready"]
        xr = evaluated["xr_aac"]
        vr = evaluated["vr_fleet"]
        proj = store.create_project(tid, actor, device, "xr-vr-bci", "AR-AAC / VR-FES Clinic", 8)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroxr_rehab_suite",
            body,
            {"xr_ready": xr_ready, "xr_aac": xr, "vr_fleet": vr},
        )
        store.record_usage(tid, actor, "xr_rehab_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "xr_ready": xr_ready,
            "xr_aac": xr,
            "vr_fleet": vr,
        }
    return None


def _strict_parse_json_object(raw_body: bytes) -> Tuple[bool, str]:
    def _reject_constant(token: str) -> Any:
        raise ValueError(f"non_finite_json:{token}")

    try:
        parsed = json.loads(raw_body.decode("utf-8"), parse_constant=_reject_constant)
    except Exception:
        return False, "invalid_json"
    if not isinstance(parsed, dict):
        return False, "json_body_must_be_object"
    return True, ""


def build_server(host: str = "0.0.0.0", port: int = 8326, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neuroxr-rehab",
        product_name="NeuroXR Spatial AAC & VR Rehab Cloud",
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

    class _HardenedProductHandler(base_handler):  # type: ignore[valid-type,misc]
        def do_POST(self) -> None:
            req_id = make_request_id(self.headers.get("X-Request-Id", ""))
            raw_clen = self.headers.get("Content-Length", "0") or "0"
            try:
                clen = int(raw_clen)
            except ValueError:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
                return
            if clen < 0 or clen > MAX_POST_BYTES:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
                return
            raw_body = self.rfile.read(clen) if clen > 0 else b""
            if clen > 0:
                ok, err = _strict_parse_json_object(raw_body)
                if not ok:
                    self._send_json(400, {"ok": False, "error": err}, req_id)
                    return
            self.rfile = io.BytesIO(raw_body)
            super().do_POST()

    srv.RequestHandlerClass = _HardenedProductHandler
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8326"))
    srv = build_server(port=p)
    print(f"NeuroXR Spatial AAC & VR Rehab Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
