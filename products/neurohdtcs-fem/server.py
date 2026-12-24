"""Standalone Product #35: NeuroHD-tDCS FEM & OR Workflow Cloud (prototype).

Compares two typed numbers (target field strength, added operating-room minutes)
against fixed rules. It does not run an MRI-based head model (MRI-FEM is planned, not built).
"""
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

from packages.bci_hdtcs_fem import verify_hdtcs_efield_montage
from packages.bci_or_human_factors import verify_or_surgical_workflow
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

MAX_BODY_BYTES = 1_048_576  # 1 MiB
MAX_SYSTEM_NAME_LEN = 80
MAX_EFIELD_V_M = 100.0
MAX_OR_MINUTES = 10_000.0

PRICING = [
    {"id": "hdtcs_pro", "name": "NeuroMod Plan Check Pro", "price_usd_mo": 799, "seats": 10, "features": ["HD-tCS field strength and focus rule check (MRI-FEM head model: not built yet)", "Added operating-room time check (sterile-field and learning-curve checks: not built yet)", "SHA-256 Montage & Workflow Receipts"]},
    {"id": "hdtcs_enterprise", "name": "Academic & Clinical Enterprise", "price_usd_mo": 2699, "seats": 40, "features": ["Multi-site HD-tCS and operating-room reports (not built yet)", "Dedicated PostgreSQL RLS (not built yet) & FDA 510(k)/IDE exports (not built yet)", "21 CFR Part 11 signed modeling ledger (not built yet)"]},
]


def _reject_non_finite(token: str) -> Any:
    raise ValueError(f"non_finite_json_constant:{token}")


def _parse_finite_non_negative_float(body: Dict[str, Any], key: str, default: float, upper_bound: float) -> Tuple[float | None, str | None]:
    if key not in body:
        return default, None
    val = body[key]
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return None, f"invalid_{key}_type"
    fval = float(val)
    if not math.isfinite(fval):
        return None, f"non_finite_{key}"
    if fval < 0.0:
        return None, f"negative_{key}"
    if fval > upper_bound:
        return None, f"{key}_exceeds_max"
    return fval, None


def _parse_system_name(body: Dict[str, Any]) -> Tuple[str | None, str | None]:
    if "system_name" not in body:
        return "Example-Montage-32", None
    raw = body["system_name"]
    if not isinstance(raw, str):
        return None, "invalid_system_name_type"
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        return None, "invalid_system_name_control_chars"
    cleaned = raw.strip()
    if not cleaned:
        return None, "empty_system_name"
    if len(cleaned) > MAX_SYSTEM_NAME_LEN:
        return None, "system_name_too_long"
    return cleaned, None


def evaluate_hdtcs_plan(body: Any) -> Tuple[int, Dict[str, Any]]:
    """Validate and evaluate an HD-tDCS montage & OR workflow plan (fail-closed)."""
    if not isinstance(body, dict):
        return 400, {"ok": False, "error": "body_must_be_json_object"}

    system, err = _parse_system_name(body)
    if err is not None or system is None:
        return 400, {"ok": False, "error": err or "invalid_system_name"}

    efield, err = _parse_finite_non_negative_float(body, "target_efield_v_m", 0.48, MAX_EFIELD_V_M)
    if err is not None or efield is None:
        return 400, {"ok": False, "error": err or "invalid_target_efield_v_m"}

    added_min, err = _parse_finite_non_negative_float(body, "added_or_minutes", 34.0, MAX_OR_MINUTES)
    if err is not None or added_min is None:
        return 400, {"ok": False, "error": err or "invalid_added_or_minutes"}

    fem = verify_hdtcs_efield_montage(system_name=system, target_efield_v_m=efield)
    or_wf = verify_or_surgical_workflow(procedure_name=f"{system} Deployment", added_or_minutes=added_min)

    # Fail-closed verification of outputs and combined gate
    fem_finite = math.isfinite(float(fem["focality_ratio"])) and math.isfinite(float(fem["target_efield_v_m"]))
    or_finite = math.isfinite(float(or_wf["added_or_cost_usd"])) and math.isfinite(float(or_wf["added_or_minutes"]))
    modeling_ready = bool(fem_finite and or_finite and fem["passed"] and or_wf["passed"])

    return 200, {
        "system_name": system,
        "target_efield_v_m": efield,
        "added_or_minutes": added_min,
        "modeling_ready": modeling_ready,
        "hdtcs_fem": fem,
        "or_workflow": or_wf,
    }


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/hdtcs/verify":
        status, res = evaluate_hdtcs_plan(body)
        if status != 200:
            return status, res
        system = res["system_name"]
        modeling_ready = res["modeling_ready"]
        fem = res["hdtcs_fem"]
        or_wf = res["or_workflow"]
        proj = store.create_project(tid, actor, system, "hdtcs-or-wf", "HD-tCS FEM / OR Workflow", 32)
        rec = store.record_run(tid, proj["project_id"], actor, "neurohdtcs_suite", body, {"modeling_ready": modeling_ready, "hdtcs_fem": fem, "or_workflow": or_wf})
        store.record_usage(tid, actor, "hdtcs_fem_verify", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "modeling_ready": modeling_ready, "hdtcs_fem": fem, "or_workflow": or_wf}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8335, data_dir: Path | None = None):
    srv = build_standalone_product_server("neurohdtcs-fem", "NeuroHD-tDCS FEM & OR Workflow Cloud", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)
    srv.request_queue_size = 128
    srv.socket.listen(128)

    # Harden POST body parsing across all routes for this product instance:
    # reject non-dict JSON, NaN/Infinity constants, bad Content-Length, and oversized payloads.
    handler_cls = srv.RequestHandlerClass
    orig_do_post = handler_cls.do_POST

    def _hardened_do_post(self: Any) -> None:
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
                parsed = json.loads(raw_body.decode("utf-8"), parse_constant=_reject_non_finite)
            except Exception:
                self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                return
            if not isinstance(parsed, dict):
                self._send_json(400, {"ok": False, "error": "body_must_be_json_object"}, req_id)
                return
        self.rfile = io.BytesIO(raw_body)
        orig_do_post(self)

    handler_cls.do_POST = _hardened_do_post
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8335"))
    srv = build_server(port=p)
    print(f"NeuroHD-tDCS FEM & OR Workflow Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
