"""Standalone Product #32: NeuroCochlear & Cranial REN Suite — Cochlear Insertion Force & Migraine/ADHD eTNS SaaS."""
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

from packages.bci_cochlear_neuro import verify_cochlear_neuroprosthetic
from packages.bci_cranial_ren import verify_cranial_etns_and_ren
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

PRICING = [
    {"id": "cochlear_pro", "name": "Auditory & REN Pro", "price_usd_mo": 799, "seats": 10, "features": ["Cochlear Scalar Translocation & CIS Latency Gate", "Class II Trigeminal eTNS & Migraine REN Dermal Cap", "SHA-256 Auditory/REN Verification Receipts"]},
    {"id": "cochlear_enterprise", "name": "Clinical Hearing Enterprise", "price_usd_mo": 2799, "seats": 50, "features": ["Multi-Device ENT & Neurology 510(k)/PMA Packs", "Dedicated PostgreSQL RLS & Audit Trail", "21 CFR Part 11 Compliance Ledger"]},
]

MAX_FORCE_MN = 30.0
MAX_DENSITY_MA_CM2 = 0.50


def _parse_positive_finite(body: Dict[str, Any], key: str, default: float) -> float:
    if key not in body:
        return default
    raw = body[key]
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError(f"invalid_{key}: must be a finite positive number")
    val = float(raw)
    if not math.isfinite(val) or val <= 0.0:
        raise ValueError(f"invalid_{key}: must be a finite positive number")
    return val


def _parse_device_name(body: Dict[str, Any], default: str = "AuriLink-CI24") -> str:
    if "device_name" not in body:
        return default
    raw = body["device_name"]
    if not isinstance(raw, str):
        raise ValueError("invalid_device_name: must be a non-empty string")
    cleaned = raw.strip()
    if not cleaned or len(cleaned) > 80:
        raise ValueError("invalid_device_name: length must be 1 to 80 characters")
    return cleaned


def evaluate_neurocochlear_check(body: Any) -> Dict[str, Any]:
    """Validate inputs strictly (fail-closed) and evaluate cochlear + cranial REN gates."""
    if not isinstance(body, dict):
        raise ValueError("payload_must_be_json_object")
    device = _parse_device_name(body)
    force_mn = _parse_positive_finite(body, "insertion_peak_force_mn", 18.5)
    current_ma = _parse_positive_finite(body, "peak_current_ma", 4.2)

    coch = verify_cochlear_neuroprosthetic(device_name=device, insertion_peak_force_mn=force_mn)
    ren = verify_cranial_etns_and_ren(device_name=f"{device}-REN", peak_current_ma=current_ma)

    density = float(ren["pulsed_current_density_ma_cm2"])
    if not math.isfinite(density):
        raise ValueError("non_finite_current_density")

    force_ok = force_mn <= MAX_FORCE_MN
    density_ok = density <= MAX_DENSITY_MA_CM2
    auditory_safe = bool(coch["passed"] and ren["passed"] and force_ok and density_ok)
    return {
        "device_name": device,
        "insertion_peak_force_mn": force_mn,
        "peak_current_ma": current_ma,
        "auditory_safe": auditory_safe,
        "cochlear": coch,
        "cranial_ren": ren,
    }


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/cochlear/verify":
        try:
            res = evaluate_neurocochlear_check(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}
        device = res["device_name"]
        auditory_safe = res["auditory_safe"]
        coch = res["cochlear"]
        ren = res["cranial_ren"]
        proj = store.create_project(tid, actor, device, "cochlear-ren", "Cochlear / eTNS REN", 22)
        rec = store.record_run(tid, proj["project_id"], actor, "neurocochlear_suite", body, {"auditory_safe": auditory_safe, "cochlear": coch, "cranial_ren": ren})
        store.record_usage(tid, actor, "cochlear_ren_verify", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "auditory_safe": auditory_safe, "cochlear": coch, "cranial_ren": ren}
    return None


def _reject_non_finite(token: str) -> None:
    raise ValueError(f"non_finite_json_constant:{token}")


def build_server(host: str = "0.0.0.0", port: int = 8332, data_dir: Path | None = None):
    srv = build_standalone_product_server("neurocochlear-hear", "NeuroCochlear & Cranial REN Suite", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)
    # Increase listen backlog for high-concurrency Windows workloads
    srv.request_queue_size = 128
    srv.socket.listen(128)

    # Harden POST JSON parsing across all routes (reject non-dict JSON & NaN/Infinity cleanly with 400)
    handler_cls = srv.RequestHandlerClass
    _orig_do_post = handler_cls.do_POST

    def _hardened_do_post(self) -> None:
        req_id = make_request_id(self.headers.get("X-Request-Id", ""))
        raw_clen = self.headers.get("Content-Length", "0") or "0"
        try:
            clen = int(raw_clen)
        except ValueError:
            self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
            return
        if clen < 0 or clen > 1_048_576:
            self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
            return
        if clen > 0:
            raw_body = self.rfile.read(clen)
            try:
                parsed = json.loads(raw_body.decode("utf-8"), parse_constant=_reject_non_finite)
            except Exception:
                self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                return
            if not isinstance(parsed, dict):
                self._send_json(400, {"ok": False, "error": "json_body_must_be_object"}, req_id)
                return
            self.rfile = io.BytesIO(raw_body)
        _orig_do_post(self)

    handler_cls.do_POST = _hardened_do_post  # type: ignore[method-assign]
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8332"))
    srv = build_server(port=p)
    print(f"NeuroCochlear & Cranial REN Suite live on http://127.0.0.1:{p}/")
    srv.serve_forever()
