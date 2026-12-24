"""Standalone Product #16: NeuroWear sEMG, Optrode & Wetware Lab Cloud — Wrist sEMG, SiN Optrode & Organoid MEA SaaS."""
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

from packages.bci_brain_organoid_biocompute import audit_organoid_wetware_mea
from packages.bci_emg_wrist_wearable import verify_semg_wrist_bci
from packages.bci_optrode_photonics import verify_optrode_photonics
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

_PLATFORM_NAME_RE = re.compile(r"^[A-Za-z0-9 ._-]{1,60}$")
_MAX_BODY_BYTES = 1_048_576

PRICING = [
    {
        "id": "frontier_pro",
        "name": "Frontier Dev Pro",
        "price_usd_mo": 699,
        "seats": 10,
        "features": [
            "Wristband desk check: gesture accuracy and delay (prototype)",
            "Light probe desk check: light loss and tissue warming (prototype)",
            "Organoid chip desk check: oxygen and lifespan (prototype)",
        ],
    },
    {
        "id": "frontier_enterprise",
        "name": "BioCompute Enterprise",
        "price_usd_mo": 2499,
        "seats": 40,
        "features": [
            "Batch checks for all three designs (planned)",
            "Separate database and data exports (planned)",
            "Run receipt codes (SHA-256 fingerprint, planned, not a compliance feature)",
        ],
    },
]


def _parse_finite_float(
    body: Dict[str, Any],
    key: str,
    default: float,
    min_val: float,
    max_val: float,
) -> Tuple[float | None, str | None]:
    if key not in body:
        return default, None
    raw = body[key]
    if isinstance(raw, bool) or raw is None or isinstance(raw, (list, dict)):
        return None, f"{key} must be a finite number"
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return None, f"{key} must be a finite number"
    if not math.isfinite(val):
        return None, f"{key} must be finite (NaN/Infinity rejected)"
    if val < min_val or val > max_val:
        return None, f"{key} must be between {min_val} and {max_val}"
    return val, None


def _parse_finite_int(
    body: Dict[str, Any],
    key: str,
    default: int,
    min_val: int,
    max_val: int,
) -> Tuple[int | None, str | None]:
    if key not in body:
        return default, None
    raw = body[key]
    if isinstance(raw, bool) or raw is None or isinstance(raw, (list, dict)):
        return None, f"{key} must be a whole integer"
    if isinstance(raw, str):
        s = raw.strip()
        if not s:
            return None, f"{key} must be a whole integer"
        try:
            fval = float(s)
        except ValueError:
            return None, f"{key} must be a whole integer"
    elif isinstance(raw, (int, float)):
        fval = float(raw)
    else:
        return None, f"{key} must be a whole integer"
    if not math.isfinite(fval) or not fval.is_integer():
        return None, f"{key} must be a finite whole integer"
    ival = int(fval)
    if ival < min_val or ival > max_val:
        return None, f"{key} must be between {min_val} and {max_val}"
    return ival, None


def validate_frontier_payload(body: Any) -> Tuple[Dict[str, Any] | None, Tuple[int, Dict[str, Any]] | None]:
    if not isinstance(body, dict):
        return None, (400, {"ok": False, "error": "json_body_must_be_object"})

    raw_platform = body.get("platform_name", "FrontierLab-v4")
    if not isinstance(raw_platform, str):
        return None, (400, {"ok": False, "error": "invalid_platform_name", "field": "platform_name"})
    platform = raw_platform.strip()
    if not platform or not _PLATFORM_NAME_RE.match(platform):
        return None, (
            400,
            {
                "ok": False,
                "error": "invalid_platform_name",
                "field": "platform_name",
                "detail": "platform_name must be 1-60 chars of letters, numbers, spaces, dots, dashes, underscores",
            },
        )

    float_specs = [
        ("gesture_accuracy_pct", 96.4, 0.0, 100.0),
        ("gesture_to_os_latency_ms", 18.0, 0.0, 1000.0),
        ("waveguide_loss_db_per_cm", 1.8, 0.0, 50.0),
        ("peak_tissue_delta_t_c", 0.82, 0.0, 10.0),
        ("perfusion_po2_mmhg", 54.0, 0.0, 200.0),
    ]
    cleaned: Dict[str, Any] = {"platform_name": platform}
    for key, default, lo, hi in float_specs:
        val, err = _parse_finite_float(body, key, default, lo, hi)
        if err is not None:
            return None, (400, {"ok": False, "error": "invalid_parameter", "field": key, "detail": err})
        cleaned[key] = val

    days, err = _parse_finite_int(body, "viable_firing_days", 60, 0, 3650)
    if err is not None:
        return None, (400, {"ok": False, "error": "invalid_parameter", "field": "viable_firing_days", "detail": err})
    cleaned["viable_firing_days"] = days
    return cleaned, None


def evaluate_frontier_suite(body: Any) -> Tuple[int, Dict[str, Any]]:
    """Validate inputs fail-closed and run all three NeuroWear / Optrode / Wetware evaluators."""
    cleaned, err_resp = validate_frontier_payload(body)
    if err_resp is not None or cleaned is None:
        return err_resp or (400, {"ok": False, "error": "invalid_payload"})

    platform = cleaned["platform_name"]
    semg = verify_semg_wrist_bci(
        band_name=f"{platform}-sEMG",
        gesture_accuracy_pct=cleaned["gesture_accuracy_pct"],
        gesture_to_os_latency_ms=cleaned["gesture_to_os_latency_ms"],
    )
    optrode = verify_optrode_photonics(
        probe_name=f"{platform}-Optrode",
        waveguide_loss_db_per_cm=cleaned["waveguide_loss_db_per_cm"],
        peak_tissue_delta_t_c=cleaned["peak_tissue_delta_t_c"],
    )
    wetware = audit_organoid_wetware_mea(
        platform_name=f"{platform}-MEA64",
        perfusion_po2_mmhg=cleaned["perfusion_po2_mmhg"],
        viable_firing_days=cleaned["viable_firing_days"],
    )
    frontier_ready = bool(semg["passed"] and optrode["passed"] and wetware["passed"])
    return 200, {
        "ok": True,
        "platform_name": platform,
        "frontier_ready": frontier_ready,
        "semg_wrist": semg,
        "optrode_photonics": optrode,
        "organoid_wetware": wetware,
        "_cleaned": cleaned,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/frontier/verify":
        status, result = evaluate_frontier_suite(body)
        if status != 200:
            return status, result
        cleaned = result.pop("_cleaned")
        platform = result["platform_name"]
        frontier_ready = result["frontier_ready"]
        semg = result["semg_wrist"]
        optrode = result["optrode_photonics"]
        wetware = result["organoid_wetware"]
        proj = store.create_project(tid, actor, platform, "wearable-photonics-wetware", "sEMG / Optrode / Organoid", 64)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurowear_wetware_suite",
            cleaned,
            {"frontier_ready": frontier_ready, "semg_wrist": semg, "optrode_photonics": optrode, "organoid_wetware": wetware},
        )
        store.record_usage(tid, actor, "frontier_lab_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "frontier_ready": frontier_ready,
            "semg_wrist": semg,
            "optrode_photonics": optrode,
            "organoid_wetware": wetware,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8316, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurowear-wetware",
        product_name="NeuroWear sEMG, Optrode & Wetware Lab Cloud",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    srv.socket.listen(128)

    orig_handler = srv.RequestHandlerClass

    class _HardenedHandler(orig_handler):  # type: ignore[valid-type, misc]
        def do_POST(self) -> None:
            req_id = make_request_id(self.headers.get("X-Request-Id", ""))
            try:
                clen = int(self.headers.get("Content-Length", "0") or "0")
            except ValueError:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
                return
            if clen < 0 or clen > _MAX_BODY_BYTES:
                self._send_json(400, {"ok": False, "error": "payload_too_large_or_invalid"}, req_id)
                return
            if clen > 0:
                raw = self.rfile.read(clen)
                try:
                    parsed = json.loads(raw.decode("utf-8"))
                except Exception:
                    self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                    return
                if not isinstance(parsed, dict):
                    self._send_json(400, {"ok": False, "error": "json_body_must_be_object"}, req_id)
                    return
                self.rfile = io.BytesIO(raw)
            super().do_POST()

    srv.RequestHandlerClass = _HardenedHandler
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8316"))
    srv = build_server(port=p)
    print(f"NeuroWear sEMG, Optrode & Wetware Lab Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
