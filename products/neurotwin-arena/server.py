"""Standalone Product #36: NeuroTwin Digital Twin & Arena Bench Cloud — Longitudinal Cohort Twin & Modality Arena SaaS."""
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

from packages.bci_arena import run_startup_arena_leaderboard
from packages.bci_digital_twin import simulate_cohort_digital_twin
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

PRICING = [
    {"id": "twin_pro", "name": "Twin Lab Pro", "price_usd_mo": 799, "seats": 10, "features": ["Longitudinal 12-36 Mo Virtual Patient Digital Twin", "Glial Impedance & Kaplan-Meier Survival Simulator", "Planned: side-by-side implant type comparison"]},
    {"id": "twin_enterprise", "name": "Enterprise Arena", "price_usd_mo": 2799, "seats": 50, "features": ["200-Patient Virtual Cohort Sweeps & PCCP Modeling", "Planned: dedicated database and model export files (not for regulator submission)", "Planned: signed run records (not reviewed against any regulation)"]},
]

VALID_MODALITIES = frozenset({
    "ecog",
    "intracortical",
    "endovascular",
    "tfus",
    "fnirs",
    "optogenetics",
    "retinal",
})

COHORT_MIN = 5
COHORT_MAX = 200
MONTHS_MIN = 6
MONTHS_MAX = 36
GLIAL_MIN = 0.3
GLIAL_MAX = 3.0
SEED_MIN = 0
SEED_MAX = 2_147_483_647
TWIN_READY_KM12_MIN = 80.0
SAFETY_CUTOFF_KM12_MIN = 85.0
SNR_CUTOFF_MIN = 68.0
MAX_BODY_BYTES = 1_048_576  # 1 MiB


def _reject_non_finite_json(token: str) -> Any:
    raise ValueError(f"non_finite_json_constant:{token}")


def _sanitize_header_filename(filename: str) -> str:
    cleaned = re.sub(r'[\r\n"\\/;\x00-\x1f\x7f]+', "_", str(filename or "export.bin")).strip(" ._")
    return (cleaned[:120] or "export.bin")


def _parse_modality(raw: Any) -> str:
    if not isinstance(raw, str):
        raise ValueError("invalid_modality")
    if len(raw) > 64:
        raise ValueError("invalid_modality")
    mod = raw.strip().lower()
    if mod not in VALID_MODALITIES:
        raise ValueError("invalid_modality")
    return mod


def _parse_strict_int(raw: Any, field: str, lo: int, hi: int) -> int:
    if isinstance(raw, bool) or raw is None:
        raise ValueError(f"invalid_{field}")
    if isinstance(raw, int):
        val = raw
    elif isinstance(raw, float):
        if not math.isfinite(raw) or not raw.is_integer():
            raise ValueError(f"invalid_{field}")
        val = int(raw)
    else:
        raise ValueError(f"invalid_{field}")
    if val < lo or val > hi:
        raise ValueError(f"{field}_out_of_range")
    return val


def _parse_strict_float(raw: Any, field: str, lo: float, hi: float) -> float:
    if isinstance(raw, bool) or raw is None:
        raise ValueError(f"invalid_{field}")
    if not isinstance(raw, (int, float)):
        raise ValueError(f"invalid_{field}")
    val = float(raw)
    if not math.isfinite(val):
        raise ValueError(f"invalid_{field}")
    if val < lo or val > hi:
        raise ValueError(f"{field}_out_of_range")
    return val


def _parse_strict_bool(raw: Any, field: str) -> bool:
    if not isinstance(raw, bool):
        raise ValueError(f"invalid_{field}")
    return raw


def validate_twin_payload(body: Any) -> Dict[str, Any]:
    """Strictly validate and normalize /api/twin/simulate request payload (fail-closed)."""
    if not isinstance(body, dict):
        raise ValueError("json_body_must_be_object")

    modality = _parse_modality(body["modality"]) if "modality" in body else "ecog"
    cohort_size = _parse_strict_int(body["cohort_size"], "cohort_size", COHORT_MIN, COHORT_MAX) if "cohort_size" in body else 40
    follow_up_months = _parse_strict_int(body["follow_up_months"], "follow_up_months", MONTHS_MIN, MONTHS_MAX) if "follow_up_months" in body else 12
    glial_rate_multiplier = (
        _parse_strict_float(body["glial_rate_multiplier"], "glial_rate_multiplier", GLIAL_MIN, GLIAL_MAX)
        if "glial_rate_multiplier" in body
        else 1.0
    )
    pccp_auto_recalibration = (
        _parse_strict_bool(body["pccp_auto_recalibration"], "pccp_auto_recalibration")
        if "pccp_auto_recalibration" in body
        else True
    )
    inject_sae_burst = (
        _parse_strict_bool(body["inject_sae_burst"], "inject_sae_burst")
        if "inject_sae_burst" in body
        else False
    )
    seed = _parse_strict_int(body["seed"], "seed", SEED_MIN, SEED_MAX) if "seed" in body else 2026

    return {
        "modality": modality,
        "cohort_size": cohort_size,
        "follow_up_months": follow_up_months,
        "glial_rate_multiplier": glial_rate_multiplier,
        "pccp_auto_recalibration": pccp_auto_recalibration,
        "inject_sae_burst": inject_sae_burst,
        "seed": seed,
    }


def evaluate_twin_gate(summary: Dict[str, Any], arena: Dict[str, Any]) -> Dict[str, Any]:
    """Fail-closed domain gate evaluator for digital twin simulation results."""
    km12 = float(summary.get("km_12m_sae_free_pct", float("nan")))
    km_end = float(summary.get("km_end_sae_free_pct", float("nan")))
    snr_ret = float(summary.get("snr_retention_pct", float("nan")))
    verdict = str(summary.get("verdict", ""))
    leaderboard = arena.get("leaderboard", [])
    has_arena = isinstance(leaderboard, list) and len(leaderboard) > 0

    finite_ok = math.isfinite(km12) and math.isfinite(km_end) and math.isfinite(snr_ret)
    bounds_ok = (0.0 <= km12 <= 100.0) and (0.0 <= km_end <= 100.0) and (0.0 <= snr_ret <= 100.0)

    twin_ready = bool(finite_ok and bounds_ok and km12 >= TWIN_READY_KM12_MIN and has_arena)
    safety_gate_passed = bool(
        finite_ok
        and bounds_ok
        and km12 >= SAFETY_CUTOFF_KM12_MIN
        and snr_ret >= SNR_CUTOFF_MIN
        and verdict == "COHORT_TWIN_STABLE"
        and has_arena
    )
    return {
        "twin_ready": twin_ready,
        "safety_gate_passed": safety_gate_passed,
    }


def evaluate_twin_simulation(body: Any) -> Tuple[int, Dict[str, Any]]:
    """Validate payload, run digital twin + arena leaderboard, and apply fail-closed gate."""
    try:
        params = validate_twin_payload(body)
    except ValueError as exc:
        return 400, {"ok": False, "error": str(exc)}

    twin = simulate_cohort_digital_twin(
        modality=params["modality"],
        cohort_size=params["cohort_size"],
        follow_up_months=params["follow_up_months"],
        glial_rate_multiplier=params["glial_rate_multiplier"],
        pccp_auto_recalibration=params["pccp_auto_recalibration"],
        inject_sae_burst=params["inject_sae_burst"],
        seed=params["seed"],
    )
    arena = run_startup_arena_leaderboard()
    gate = evaluate_twin_gate(twin["summary"], arena)
    return 200, {
        "params": params,
        "twin": twin,
        "arena": arena,
        "twin_ready": gate["twin_ready"],
        "safety_gate_passed": gate["safety_gate_passed"],
    }


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/twin/simulate":
        st, evaluated = evaluate_twin_simulation(body)
        if st != 200:
            return st, evaluated
        params = evaluated["params"]
        twin = evaluated["twin"]
        arena = evaluated["arena"]
        twin_ready = evaluated["twin_ready"]
        safety_gate_passed = evaluated["safety_gate_passed"]
        modality = params["modality"]
        cohort_size = params["cohort_size"]
        proj = store.create_project(tid, actor, f"DigitalTwin-{modality}", "digital-twin", "In-Silico Cohort / Arena", cohort_size)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurotwin_arena_suite",
            params,
            {
                "twin_ready": twin_ready,
                "safety_gate_passed": safety_gate_passed,
                "digital_twin": twin["summary"],
                "arena_count": len(arena.get("leaderboard", [])),
            },
        )
        store.record_usage(tid, actor, "digital_twin_sim", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "run_id": rec["run_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "twin_ready": twin_ready,
            "safety_gate_passed": safety_gate_passed,
            "digital_twin": twin["summary"],
            "arena_champion": arena.get("leaderboard", [{}])[0],
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8336, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        "neurotwin-arena",
        "NeuroTwin Digital Twin & Arena Cloud",
        PRICING,
        PRODUCT_DIR / "index.html",
        _handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )

    # Harden request parsing & binary header sanitization across all routes without mutating shared runtime
    handler_cls = srv.RequestHandlerClass
    orig_dispatch = handler_cls._dispatch
    orig_send_binary = handler_cls._send_binary

    def _hardened_send_binary(self: Any, status: int, data: bytes, content_type: str, filename: str, req_id: str) -> None:
        return orig_send_binary(self, status, data, content_type, _sanitize_header_filename(filename), req_id)

    def _hardened_dispatch(self: Any, method: str) -> None:
        req_id = make_request_id(self.headers.get("X-Request-Id", ""))
        if method == "POST":
            raw_clen = (self.headers.get("Content-Length") or "0").strip()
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
                    decoded = raw_body.decode("utf-8")
                    parsed = json.loads(decoded, parse_constant=_reject_non_finite_json)
                except Exception:
                    self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                    return
                if not isinstance(parsed, dict):
                    self._send_json(400, {"ok": False, "error": "json_body_must_be_object"}, req_id)
                    return
                self.rfile = io.BytesIO(raw_body)
        return orig_dispatch(self, method)

    handler_cls._send_binary = _hardened_send_binary
    handler_cls._dispatch = _hardened_dispatch

    # Upgrade socket listen backlog for high-concurrency bursts on Windows/Linux
    srv.request_queue_size = 128
    srv.socket.listen(128)
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8336"))
    srv = build_server(port=p)
    print(f"NeuroTwin Digital Twin & Arena Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
