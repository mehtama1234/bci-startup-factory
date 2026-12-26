"""Standalone hardened server for CaregiverSetup Check (caregiver-setup-check) — generated from startup.json."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

APP_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = Path("C:\\Users\\mehta\\.gemini\\antigravity\\scratch\\bci-startup-factory")
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.kernel.validation import (
    GateRule,
    ValidationError,
    enforce_json_object,
    evaluate_gates,
    parse_clean_text,
    parse_finite_float,
)
from products._shared_saas import build_standalone_product_server

SPEC = json.loads((APP_DIR / "startup.json").read_text(encoding="utf-8"))
GATE_RULES: List[GateRule] = [
    GateRule(key=g["key"], label=g["label"], op=g["op"], limit=float(g["limit"]), unit=g.get("unit", ""))
    for g in SPEC["gates"]
]
PRICING_TIERS = [
    {"id": "pilot", "name": "60-Day Pilot", "price_usd_mo": 1500, "checks_mo": 500},
    {"id": "site", "name": "Site License", "price_usd_mo": 4500, "checks_mo": 5000},
]


def evaluate_payload(body: Any) -> Tuple[int, Dict[str, Any]]:
    if not isinstance(body, dict):
        return 400, {"ok": False, "error": "invalid_json_object"}
    try:
        device_name = parse_clean_text(body, "device_name", min_len=1, max_len=80, default="CaregiverSetup Check Unit-1")
        parsed_vals: Dict[str, Any] = {}
        for g in SPEC["gates"]:
            parsed_vals[g["key"]] = parse_finite_float(
                body,
                g["key"],
                min_val=float(g["min"]),
                max_val=float(g["max"]),
                default=float(g["pass_val"]),
                strict_positive=(float(g["min"]) > 0.0),
            )
    except ValidationError as exc:
        return 400, {"ok": False, "error": exc.code, "detail": exc.message}

    verdict = evaluate_gates(parsed_vals, GATE_RULES)
    receipt_src = json.dumps({"slug": SPEC["slug"], "device_name": device_name, "values": parsed_vals, "verdict": verdict}, sort_keys=True)
    receipt_sha256 = hashlib.sha256(receipt_src.encode("utf-8")).hexdigest()
    return 200, {
        "ok": True,
        "slug": SPEC["slug"],
        "device_name": device_name,
        "values": parsed_vals,
        **verdict,
        "receipt_sha256": receipt_sha256,
    }


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: Any) -> Optional[Tuple[int, Dict[str, Any]]]:
    if method == "POST" and path == SPEC["endpoint"]:
        status, res = evaluate_payload(body)
        if status == 200:
            tid, actor = str(claims["tenant_id"]), str(claims["sub"])
            proj = store.create_project(tid, actor, str(res["device_name"]), SPEC["slug"], SPEC["name"], 64)
            rec = store.record_run(tid, proj["project_id"], actor, SPEC["slug"], body, res)
            store.record_usage(tid, actor, SPEC["slug"], 1)
            res["project_id"] = proj["project_id"]
            res["run_id"] = rec["run_id"]
            res["receipt_sha256"] = rec["receipt_sha256"]
        return status, res
    return None


def build_server(host: str = "0.0.0.0", port: int = 8378, data_dir: Optional[Path] = None):
    srv = build_standalone_product_server(
        product_slug=SPEC["slug"],
        product_name=SPEC["name"],
        pricing_tiers=PRICING_TIERS,
        ui_html_path=APP_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    orig_cls = srv.RequestHandlerClass

    class _StrictHandler(orig_cls):
        def do_POST(self) -> None:  # type: ignore[override]
            clen_raw = self.headers.get("Content-Length", "0") or "0"
            try:
                clen = int(clen_raw)
                if clen < 0:
                    raise ValueError("negative")
            except ValueError:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, "req_bad_len")
                return
            if clen > 1_048_576:
                self._send_json(413, {"ok": False, "error": "payload_too_large"}, "req_too_big")
                return
            raw = self.rfile.read(clen) if clen > 0 else b""
            if raw:
                try:
                    enforce_json_object(raw)
                except ValidationError as exc:
                    self._send_json(400, {"ok": False, "error": exc.code}, "req_bad_json")
                    return
            import io
            self.rfile = io.BytesIO(raw)
            super().do_POST()

    srv.RequestHandlerClass = _StrictHandler
    srv.request_queue_size = 128
    srv.socket.listen(128)
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", str(8378)))
    server = build_server(port=p)
    print(f"{SPEC['name']} listening on http://127.0.0.1:{p}")
    server.serve_forever()
