"""Standalone Product #21: NeuroDrug BBB (prototype). Rule checks for a planned focused-ultrasound brain drug-delivery session."""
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

from packages.bci_bbb_delivery import verify_bbb_fus_delivery
from packages.bci_pharma_companion_biomarker import audit_pharma_biomarker_cdx
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

MAX_POST_BYTES = 1_048_576  # 1 MiB safety cap
MI_MIN_WINDOW = 0.30
MI_MAX_WINDOW = 0.80
PCD_MAX_DB = 3.5
ICC_MIN_FLOOR = 0.80
DOSE_MAX_UL_KG = 20.0
RECLOSURE_MAX_HOURS = 24.0

PRICING = [
    {
        "id": "bbb_pro",
        "name": "CNS Delivery Pro",
        "price_usd_mo": 1099,
        "seats": 10,
        "features": [
            "Example price, not live. Payments are not built yet.",
            "Ultrasound strength (MI) and bubble noise rule checks (prototype)",
            "Brain-signal (EEG) repeat-test score check (prototype)",
        ],
    },
    {
        "id": "bbb_enterprise",
        "name": "Pharma BBB Enterprise",
        "price_usd_mo": 3799,
        "seats": 50,
        "features": [
            "Example price, not live. Payments are not built yet.",
            "Shared checks across trial sites: planned, not built yet",
            "Audit logs and exports: planned, not built yet",
        ],
    },
]


def _reject_non_finite_json(token: str) -> Any:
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
    if raw is None or isinstance(raw, bool):
        raise ValueError(f"invalid_{key}: must be a finite number")
    if isinstance(raw, (int, float)):
        val = float(raw)
    elif isinstance(raw, str):
        stripped = raw.strip()
        if not stripped:
            raise ValueError(f"invalid_{key}: empty string")
        try:
            val = float(stripped)
        except ValueError as exc:
            raise ValueError(f"invalid_{key}: not a number") from exc
    else:
        raise ValueError(f"invalid_{key}: unsupported type")
    if not math.isfinite(val):
        raise ValueError(f"invalid_{key}: non-finite value")
    if val < min_val or val > max_val:
        raise ValueError(f"invalid_{key}: must be between {min_val} and {max_val}")
    return val


def _parse_device_name(body: Dict[str, Any], default: str = "BarrierSonix-9") -> str:
    if "device_name" not in body:
        return default
    raw = body["device_name"]
    if not isinstance(raw, str):
        raise ValueError("invalid_device_name: must be a string")
    cleaned = raw.strip()
    if not cleaned:
        raise ValueError("invalid_device_name: cannot be empty")
    if len(cleaned) > 120:
        raise ValueError("invalid_device_name: exceeds 120 characters")
    return cleaned


def _parse_skip_eeg(body: Dict[str, Any]) -> bool:
    if "skip_eeg" not in body:
        return False
    raw = body["skip_eeg"]
    if not isinstance(raw, bool):
        raise ValueError("invalid_skip_eeg: must be a boolean")
    return raw


def evaluate_bbb_session(
    *,
    device_name: str = "BarrierSonix-9",
    mechanical_index_mi: float = 0.55,
    pcd_broadband_emission_db: float = 1.8,
    test_retest_icc: float = 0.88,
    microbubble_dose_ul_kg: float = 10.0,
    expected_reclosure_hours: float = 12.0,
    sonication_duration_s: float = 120.0,
    skip_eeg: bool = False,
) -> Dict[str, Any]:
    """Fail-closed evaluator for focused-ultrasound BBB delivery and companion EEG CDx."""
    if not isinstance(device_name, str) or not device_name.strip() or len(device_name.strip()) > 120:
        raise ValueError("invalid_device_name")
    if isinstance(skip_eeg, bool) is False:
        raise ValueError("invalid_skip_eeg")

    numeric_checks = (
        ("mechanical_index_mi", mechanical_index_mi, 0.0, 10.0),
        ("pcd_broadband_emission_db", pcd_broadband_emission_db, 0.0, 100.0),
        ("test_retest_icc", test_retest_icc, 0.0, 1.0),
        ("microbubble_dose_ul_kg", microbubble_dose_ul_kg, 0.0, 1000.0),
        ("expected_reclosure_hours", expected_reclosure_hours, 0.0, 720.0),
        ("sonication_duration_s", sonication_duration_s, 0.0, 3600.0),
    )
    for field_name, raw_val, lo, hi in numeric_checks:
        if isinstance(raw_val, bool) or not isinstance(raw_val, (int, float)):
            raise ValueError(f"invalid_{field_name}")
        fval = float(raw_val)
        if not math.isfinite(fval) or fval < lo or fval > hi:
            raise ValueError(f"invalid_{field_name}")

    mi = float(mechanical_index_mi)
    pcd = float(pcd_broadband_emission_db)
    icc = float(test_retest_icc)
    dose = float(microbubble_dose_ul_kg)
    reclosure = float(expected_reclosure_hours)
    duration = float(sonication_duration_s)
    clean_device = device_name.strip()

    bbb = verify_bbb_fus_delivery(
        device_name=clean_device,
        mechanical_index_mi=mi,
        microbubble_dose_ul_kg=dose,
        pcd_broadband_emission_db=pcd,
        sonication_duration_s=duration,
        expected_reclosure_hours=reclosure,
    )
    cdx = audit_pharma_biomarker_cdx(
        assay_name=f"{clean_device}-CDx",
        test_retest_icc=icc,
    )

    # Explicit fail-closed gate verification (guards against upstream fail-open regressions)
    bbb_gate_ok = (
        math.isfinite(mi)
        and (MI_MIN_WINDOW <= mi <= MI_MAX_WINDOW)
        and math.isfinite(pcd)
        and (0.0 <= pcd <= PCD_MAX_DB)
        and math.isfinite(dose)
        and (0.0 <= dose <= DOSE_MAX_UL_KG)
        and math.isfinite(reclosure)
        and (0.0 <= reclosure <= RECLOSURE_MAX_HOURS)
        and bool(bbb.get("passed"))
    )
    cdx_gate_ok = (
        math.isfinite(icc)
        and (ICC_MIN_FLOOR <= icc <= 1.0)
        and bool(cdx.get("passed"))
    )
    bbb["passed"] = bool(bbb_gate_ok)
    cdx["passed"] = bool(cdx_gate_ok)
    bbb_ready = bool(bbb_gate_ok) if skip_eeg else bool(bbb_gate_ok and cdx_gate_ok)

    return {
        "bbb_ready": bbb_ready,
        "skip_eeg": skip_eeg,
        "bbb_fus": bbb,
        "pharma_cdx": cdx,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/bbb/verify":
        if not isinstance(body, dict):
            return 400, {"ok": False, "error": "invalid_json_object"}
        try:
            device = _parse_device_name(body, default="BarrierSonix-9")
            mi = _parse_finite_float(body, "mechanical_index_mi", 0.55, min_val=0.0, max_val=10.0)
            pcd = _parse_finite_float(body, "pcd_broadband_emission_db", 1.8, min_val=0.0, max_val=100.0)
            icc = _parse_finite_float(body, "test_retest_icc", 0.88, min_val=0.0, max_val=1.0)
            dose = _parse_finite_float(body, "microbubble_dose_ul_kg", 10.0, min_val=0.0, max_val=1000.0)
            reclosure = _parse_finite_float(body, "expected_reclosure_hours", 12.0, min_val=0.0, max_val=720.0)
            duration = _parse_finite_float(body, "sonication_duration_s", 120.0, min_val=0.0, max_val=3600.0)
            skip_eeg = _parse_skip_eeg(body)
            result = evaluate_bbb_session(
                device_name=device,
                mechanical_index_mi=mi,
                pcd_broadband_emission_db=pcd,
                test_retest_icc=icc,
                microbubble_dose_ul_kg=dose,
                expected_reclosure_hours=reclosure,
                sonication_duration_s=duration,
                skip_eeg=skip_eeg,
            )
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}

        bbb_ready = result["bbb_ready"]
        bbb = result["bbb_fus"]
        cdx = result["pharma_cdx"]
        proj = store.create_project(tid, actor, device, "fus-bbb-pharma", "BBB Drug Delivery / CDx", 9)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurodrug_bbb_suite",
            body,
            {"bbb_ready": bbb_ready, "bbb_fus": bbb, "pharma_cdx": cdx},
        )
        store.record_usage(tid, actor, "bbb_delivery_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "run_id": rec["run_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "bbb_ready": bbb_ready,
            "skip_eeg": skip_eeg,
            "bbb_fus": bbb,
            "pharma_cdx": cdx,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8321, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurodrug-bbb",
        product_name="NeuroDrug BBB & CNS Delivery OS",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    # Increase OS socket backlog for high-concurrency bursts on Windows
    srv.request_queue_size = 128
    srv.socket.listen(128)

    BaseHandler = srv.RequestHandlerClass

    class HardenedProductHandler(BaseHandler):
        def do_POST(self) -> None:
            raw_clen = self.headers.get("Content-Length", "0") or "0"
            try:
                clen = int(raw_clen)
            except ValueError:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, "req-bad-clen")
                return
            if clen < 0 or clen > MAX_POST_BYTES:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, "req-bad-clen")
                return
            raw_body = self.rfile.read(clen) if clen > 0 else b""
            if clen > 0:
                try:
                    parsed = json.loads(
                        raw_body.decode("utf-8"),
                        parse_constant=_reject_non_finite_json,
                    )
                except Exception:
                    self._send_json(400, {"ok": False, "error": "invalid_json"}, "req-bad-json")
                    return
                if not isinstance(parsed, dict):
                    self._send_json(400, {"ok": False, "error": "invalid_json_object"}, "req-bad-json")
                    return
            self.rfile = io.BytesIO(raw_body)
            super().do_POST()

    srv.RequestHandlerClass = HardenedProductHandler
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8321"))
    srv = build_server(port=p)
    print(f"NeuroDrug BBB & CNS Delivery OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
