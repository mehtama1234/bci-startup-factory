"""Standalone Product #38: NeuroRedTeam (prototype). Runs 8 fixed sample attacks on sample safety rules, plus a basic security checklist based on FDA Section 524B topics. Not reviewed by the FDA."""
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

from packages.bci_redteam import run_adversarial_bci_redteam
from packages.bci_security import MODALITY_SECURITY_PROFILES, audit_fda_524b_cybersecurity
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

ALLOWED_MODALITIES = frozenset(MODALITY_SECURITY_PROFILES.keys())
MAX_BODY_BYTES = 1_048_576  # 1 MiB

PRICING = [
    {"id": "redteam_pro", "name": "RedTeam Pro", "price_usd_mo": 999, "seats": 10, "features": ["Prototype: 8 fixed sample attacks on sample safety rules", "Planned, not built yet: downloadable security checklist report based on FDA Section 524B topics (not an FDA review)", "Prototype: SHA-256 receipt code for each run"]},
    {"id": "redteam_enterprise", "name": "Cyber Defense Enterprise", "price_usd_mo": 3499, "seats": 50, "features": ["Planned, not built yet: checks that run on every code change", "Planned, not built yet: separate database per company", "Planned, not built yet: signed logs (not checked against 21 CFR Part 11)"]},
]


def _reject_non_finite_constant(token: str) -> Any:
    raise ValueError(f"non_finite_json_constant:{token}")


def _contains_non_finite(obj: Any) -> bool:
    if isinstance(obj, float):
        return not math.isfinite(obj)
    if isinstance(obj, dict):
        return any(_contains_non_finite(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return any(_contains_non_finite(v) for v in obj)
    return False


def _parse_bool(value: Any, field: str) -> bool:
    """Strictly parse a yes/no security control answer. Never fails open on unclear/invalid values."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("yes", "true", "y", "1"):
            return True
        if v in ("no", "false", "n", "0"):
            return False
    raise ValueError(f"invalid_boolean:{field}")


def _parse_modality(body: Dict[str, Any]) -> str:
    if "modality" not in body:
        return "intracortical"
    raw = body["modality"]
    if not isinstance(raw, str):
        raise ValueError("invalid_modality")
    mod = raw.strip().lower()
    if not mod or len(mod) > 64 or mod not in ALLOWED_MODALITIES:
        raise ValueError("invalid_modality")
    return mod


def evaluate_redteam_request(body: Any) -> Dict[str, Any]:
    """Validate input and run the 8-attack red-team gauntlet + FDA 524B security checklist (fail-closed)."""
    if not isinstance(body, dict):
        raise ValueError("body_must_be_json_object")
    if _contains_non_finite(body):
        raise ValueError("non_finite_numeric_value")

    modality = _parse_modality(body)
    # Fail-closed: omitted security attestations default to False (not verified present).
    encrypted_telemetry = _parse_bool(body["encrypted_telemetry"], "encrypted_telemetry") if "encrypted_telemetry" in body else False
    hardware_kill_switch = _parse_bool(body["hardware_kill_switch"], "hardware_kill_switch") if "hardware_kill_switch" in body else False
    signed_ota = _parse_bool(body["signed_ota"], "signed_ota") if "signed_ota" in body else False

    gauntlet = run_adversarial_bci_redteam()
    sec = audit_fda_524b_cybersecurity(
        device_name=f"RedTeam-{modality}",
        modality=modality,
        encrypted_telemetry=encrypted_telemetry,
        hardware_kill_switch=hardware_kill_switch,
        signed_ota=signed_ota,
    )
    defense_passed = bool(
        gauntlet.get("gauntlet_passed") is True
        and gauntlet.get("bypasses") == 0
        and sec.get("fda_524b_rta_ready") is True
        and len(sec.get("blocking_findings", [])) == 0
    )
    return {
        "modality": modality,
        "encrypted_telemetry": encrypted_telemetry,
        "hardware_kill_switch": hardware_kill_switch,
        "signed_ota": signed_ota,
        "defense_passed": defense_passed,
        "gauntlet": gauntlet,
        "fda_524b": sec,
    }


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/redteam/run":
        try:
            ev = evaluate_redteam_request(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}
        modality = ev["modality"]
        gauntlet = ev["gauntlet"]
        sec = ev["fda_524b"]
        defense_passed = ev["defense_passed"]
        proj = store.create_project(tid, actor, f"RedTeam-{modality}", "cyber-redteam", "Adversarial BCI Defense", 8)
        rec = store.record_run(tid, proj["project_id"], actor, "neuroredteam_suite", body, {"defense_passed": defense_passed, "gauntlet": gauntlet, "fda_524b": sec})
        store.record_usage(tid, actor, "redteam_gauntlet", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "defense_passed": defense_passed, "gauntlet": gauntlet, "fda_524b": sec}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8338, data_dir: Path | None = None):
    srv = build_standalone_product_server("neuroredteam-sec", "NeuroRedTeam Adversarial Security Desk", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)
    srv.request_queue_size = 128
    srv.socket.listen(128)

    handler_cls = srv.RequestHandlerClass
    orig_dispatch = handler_cls._dispatch

    def _hardened_dispatch(self, method: str) -> None:
        if method == "POST":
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
            if clen > 0:
                raw_body = self.rfile.read(clen)
                try:
                    parsed = json.loads(raw_body.decode("utf-8"), parse_constant=_reject_non_finite_constant)
                except ValueError as exc:
                    err = str(exc) if str(exc).startswith("non_finite_json_constant:") else "invalid_json"
                    self._send_json(400, {"ok": False, "error": err}, req_id)
                    return
                except Exception:
                    self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                    return
                if not isinstance(parsed, dict):
                    self._send_json(400, {"ok": False, "error": "body_must_be_json_object"}, req_id)
                    return
                self.rfile = io.BytesIO(raw_body)
        orig_dispatch(self, method)

    handler_cls._dispatch = _hardened_dispatch
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8338"))
    srv = build_server(port=p)
    print(f"NeuroRedTeam Adversarial Security Desk live on http://127.0.0.1:{p}/")
    srv.serve_forever()
