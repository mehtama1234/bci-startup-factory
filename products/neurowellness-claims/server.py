"""Standalone Product #34 (prototype): NeuroWellness Claims Check. Flags words from a short list in wearable ad copy. Not legal advice."""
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

from packages.bci_consumer_emg import verify_consumer_neuromotor_scale
from packages.bci_storage import SQLiteProjectStore
from packages.bci_wellness_claims import audit_wellness_vs_device_claims
from products._shared_saas import build_standalone_product_server

DEFAULT_PRODUCT_NAME = "FocusHalo Consumer EEG"
DEFAULT_MARKETING_COPY = "Supports calm focus, mindfulness practice, and everyday relaxation habits."
DEFAULT_RETAIL_PRICE_USD = 299.0
MIN_RETAIL_PRICE_USD = 0.01
MAX_RETAIL_PRICE_USD = 100000.0
MAX_PRODUCT_NAME_LEN = 200
MAX_MARKETING_COPY_LEN = 20000
MAX_BODY_BYTES = 1024 * 1024

PRICING = [
    {"id": "wellness_pro", "name": "Consumer Neuro Pro (planned, example price, not live)", "price_usd_mo": 499, "seats": 10, "features": ["Wellness copy word check against a short 19-word list (prototype)", "Rough per-device profit estimate with fixed example numbers (prototype)", "SHA-256 fingerprint on each saved check (prototype; viewing past checks not built yet)"]},
    {"id": "wellness_enterprise", "name": "Brand Compliance Enterprise (planned, example price, not live)", "price_usd_mo": 1799, "seats": 40, "features": ["Many products at once (planned, not built yet)", "Exports for your lawyer (planned, not built yet)", "Audit trail for marketing changes (planned, not built yet)"]},
]


def _parse_nonempty_str(body: Dict[str, Any], key: str, default: str, max_len: int) -> Tuple[str | None, str | None]:
    if key not in body:
        return default, None
    val = body[key]
    if not isinstance(val, str):
        return None, f"{key}_must_be_string"
    cleaned = val.strip()
    if not cleaned:
        return None, f"{key}_must_be_nonempty"
    if len(val) > max_len:
        return None, f"{key}_too_long"
    return cleaned, None


def _parse_finite_float(
    body: Dict[str, Any],
    key: str,
    default: float,
    min_val: float,
    max_val: float,
) -> Tuple[float | None, str | None]:
    if key not in body:
        return default, None
    val = body[key]
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return None, f"{key}_must_be_number"
    fval = float(val)
    if not math.isfinite(fval):
        return None, f"{key}_must_be_finite"
    if fval < min_val or fval > max_val:
        return None, f"{key}_out_of_range"
    return fval, None


def evaluate_wellness_audit(body: Any) -> Tuple[int, Dict[str, Any]]:
    """Validate inputs and evaluate FDA General Wellness claim boundary + consumer sEMG scale economics."""
    if not isinstance(body, dict):
        return 400, {"ok": False, "error": "body_must_be_json_object"}

    product, err = _parse_nonempty_str(body, "product_name", DEFAULT_PRODUCT_NAME, MAX_PRODUCT_NAME_LEN)
    if err or product is None:
        return 400, {"ok": False, "error": err or "invalid_product_name"}

    copy_txt, err = _parse_nonempty_str(body, "marketing_copy", DEFAULT_MARKETING_COPY, MAX_MARKETING_COPY_LEN)
    if err or copy_txt is None:
        return 400, {"ok": False, "error": err or "invalid_marketing_copy"}

    retail_price, err = _parse_finite_float(
        body,
        "retail_price_usd",
        DEFAULT_RETAIL_PRICE_USD,
        MIN_RETAIL_PRICE_USD,
        MAX_RETAIL_PRICE_USD,
    )
    if err or retail_price is None:
        return 400, {"ok": False, "error": err or "invalid_retail_price_usd"}

    claim_res = audit_wellness_vs_device_claims(product_name=product, marketing_copy=copy_txt)
    scale_res = verify_consumer_neuromotor_scale(product_name=product, retail_price_usd=retail_price)

    for num_key in ("hardware_gross_margin_usd", "blended_ltv_usd", "ltv_to_cac_ratio", "bom_cogs_100k_usd"):
        if not math.isfinite(float(scale_res.get(num_key, float("nan")))):
            return 400, {"ok": False, "error": f"non_finite_{num_key}"}

    claims_passed = bool(claim_res.get("passed")) and len(claim_res.get("flagged_terms", [])) == 0
    scale_passed = bool(scale_res.get("passed")) and float(scale_res.get("ltv_to_cac_ratio", 0.0)) >= 3.0
    launch_clear = bool(claims_passed and scale_passed)

    return 200, {
        "ok": True,
        "product_name": product,
        "retail_price_usd": retail_price,
        "launch_clear": launch_clear,
        "wellness_claims": claim_res,
        "consumer_scale": scale_res,
    }


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/wellness/audit":
        status, eval_res = evaluate_wellness_audit(body)
        if status != 200:
            return status, eval_res
        product = str(eval_res["product_name"])
        launch_clear = bool(eval_res["launch_clear"])
        claim_res = eval_res["wellness_claims"]
        scale_res = eval_res["consumer_scale"]
        proj = store.create_project(tid, actor, product, "consumer-wellness", "FDA Wellness / sEMG Scale", 16)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurowellness_suite",
            body,
            {"launch_clear": launch_clear, "wellness_claims": claim_res, "consumer_scale": scale_res},
        )
        store.record_usage(tid, actor, "wellness_claims_audit", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "launch_clear": launch_clear,
            "wellness_claims": claim_res,
            "consumer_scale": scale_res,
        }
    return None


def _reject_non_finite_json(token: str) -> None:
    raise ValueError(f"non_finite_json_constant:{token}")


def build_server(host: str = "0.0.0.0", port: int = 8334, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        "neurowellness-claims",
        "NeuroWellness Claims & Consumer EMG Desk",
        PRICING,
        PRODUCT_DIR / "index.html",
        _handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    srv.socket.listen(128)

    handler_cls = srv.RequestHandlerClass
    orig_do_post = handler_cls.do_POST

    def _hardened_do_post(self: Any) -> None:
        raw_clen = self.headers.get("Content-Length", "0") or "0"
        try:
            clen = int(raw_clen)
        except ValueError:
            self._send_json(400, {"ok": False, "error": "invalid_content_length"}, "req_invalid_clen")
            return
        if clen < 0:
            self._send_json(400, {"ok": False, "error": "invalid_content_length"}, "req_neg_clen")
            return
        if clen > MAX_BODY_BYTES:
            self._send_json(413, {"ok": False, "error": "payload_too_large"}, "req_too_large")
            return
        if clen > 0:
            raw_body = self.rfile.read(clen)
            try:
                parsed = json.loads(raw_body.decode("utf-8"), parse_constant=_reject_non_finite_json)
            except Exception:
                self._send_json(400, {"ok": False, "error": "invalid_json"}, "req_bad_json")
                return
            if not isinstance(parsed, dict):
                self._send_json(400, {"ok": False, "error": "body_must_be_json_object"}, "req_non_dict")
                return
            self.rfile = io.BytesIO(raw_body)
        orig_do_post(self)

    handler_cls.do_POST = _hardened_do_post  # type: ignore[method-assign]
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8334"))
    srv = build_server(port=p)
    print(f"NeuroWellness Claims & Consumer EMG Desk live on http://127.0.0.1:{p}/")
    srv.serve_forever()
