"""Standalone Product #39: NeuroFederate prototype. Simulated multi-site (federated) training and an example enrolment-diversity check. Not an FDA tool; no real hospitals take part."""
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

from packages.bci_diversity import verify_fda_depict_diversity
from packages.bci_federation import run_federated_nfm_simulation
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

PRICING = [
    {"id": "fed_pro", "name": "Consortium Pro", "price_usd_mo": 799, "seats": 10, "features": ["Zero-Raw-Data DP-FedAvg Multi-Hospital Federation (planned, not built)", "Example enrolment-diversity and skin-tone check, not an FDA rule (planned, not built)", "SHA-256 Site Replication Receipts (planned, not built)"]},
    {"id": "fed_enterprise", "name": "Hospital Network Enterprise", "price_usd_mo": 2899, "seats": 50, "features": ["Multi-Institution Federated NFM Training Orchestrator (planned, not built)", "Dedicated PostgreSQL RLS & FDA DAP Exports (planned, not built)", "21 CFR Part 11 Signed Privacy Ledger (planned, not built)"]},
]

VALID_MODALITIES = ("intracortical", "ecog", "eeg", "td-fnirs", "tfus")
MAX_BODY_BYTES = 1_048_576  # 1 MiB


def _reject_non_finite(token: str) -> None:
    raise ValueError(f"non_finite_json_constant:{token}")


def _validate_modality(val: Any) -> str:
    if not isinstance(val, str):
        raise ValueError("modality_must_be_string")
    mod = val.strip().lower()
    if mod not in VALID_MODALITIES:
        raise ValueError(f"invalid_modality:{mod[:40]}")
    return mod


def _validate_int_range(val: Any, name: str, lo: int, hi: int) -> int:
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValueError(f"{name}_must_be_integer")
    if val < lo or val > hi:
        raise ValueError(f"{name}_out_of_range_{lo}_to_{hi}")
    return val


def _validate_float_range(val: Any, name: str, lo: float, hi: float) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"{name}_must_be_number")
    f = float(val)
    if not math.isfinite(f):
        raise ValueError(f"{name}_must_be_finite")
    if f < lo or f > hi:
        raise ValueError(f"{name}_out_of_range_{lo}_to_{hi}")
    return f


def _validate_bool(val: Any, name: str) -> bool:
    if not isinstance(val, bool):
        raise ValueError(f"{name}_must_be_boolean")
    return val


def _validate_device_name(val: Any) -> str:
    if not isinstance(val, str):
        raise ValueError("device_name_must_be_string")
    cleaned = val.strip()
    if not cleaned or len(cleaned) > 120 or "\r" in cleaned or "\n" in cleaned:
        raise ValueError("invalid_device_name")
    return cleaned


def evaluate_federated_study(body: Any) -> Dict[str, Any]:
    """Validate inputs strictly (fail-closed) and run federated + DEPICT diversity simulation."""
    if not isinstance(body, dict):
        raise ValueError("body_must_be_json_object")

    modality = _validate_modality(body.get("modality", "intracortical"))
    num_sites = _validate_int_range(body.get("num_sites", 4), "num_sites", 2, 6)
    rounds = _validate_int_range(body.get("rounds", 8), "rounds", 3, 20)
    dp_epsilon = _validate_float_range(body.get("dp_epsilon", 2.0), "dp_epsilon", 0.2, 20.0)
    clip_norm = _validate_float_range(body.get("clip_norm", 1.0), "clip_norm", 0.1, 10.0)

    device_name = _validate_device_name(body.get("device_name", "OptiNeuro ICU"))
    dap_filed = _validate_bool(body.get("dap_filed_with_fda", True), "dap_filed_with_fda")
    snr_gap_db = _validate_float_range(body.get("fitzpatrick_i_vi_snr_gap_db", 1.8), "fitzpatrick_i_vi_snr_gap_db", 0.0, 20.0)
    female_pct = _validate_float_range(body.get("female_enrollment_target_pct", 48.0), "female_enrollment_target_pct", 0.0, 100.0)
    underrep_pct = _validate_float_range(body.get("underrepresented_enrollment_target_pct", 32.0), "underrepresented_enrollment_target_pct", 0.0, 100.0)
    home_visits = _validate_bool(body.get("decentralized_home_visit_support", True), "decentralized_home_visit_support")

    fed = run_federated_nfm_simulation(
        modality=modality,
        num_sites=num_sites,
        rounds=rounds,
        dp_epsilon=dp_epsilon,
        clip_norm=clip_norm,
    )
    div = verify_fda_depict_diversity(
        device_name=device_name,
        modality=modality,
        dap_filed_with_fda=dap_filed,
        fitzpatrick_i_vi_snr_gap_db=snr_gap_db,
        female_enrollment_target_pct=female_pct,
        underrepresented_enrollment_target_pct=underrep_pct,
        decentralized_home_visit_support=home_visits,
    )

    site_receipts = fed.get("site_replication_receipts", [])
    all_sites_zero_raw = bool(site_receipts) and all(
        s.get("raw_neural_bytes_exported") == 0 for s in site_receipts
    )
    consortium_ready = bool(
        fed.get("hipaa_neurorights_preserved") is True
        and fed.get("raw_neural_bytes_exported") == 0
        and all_sites_zero_raw
        and div.get("passed") is True
    )
    return {
        "num_sites": num_sites,
        "consortium_ready": consortium_ready,
        "federation": fed,
        "depict_diversity": div,
    }


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/federate/run":
        try:
            result = evaluate_federated_study(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}
        num_sites = result["num_sites"]
        consortium_ready = result["consortium_ready"]
        fed = result["federation"]
        div = result["depict_diversity"]
        proj = store.create_project(tid, actor, f"FedMesh-{num_sites}sites", "federated-diversity", "DP-FedAvg / FDA DEPICT", num_sites)
        rec = store.record_run(tid, proj["project_id"], actor, "neurofederate_suite", body, {"consortium_ready": consortium_ready, "federation": fed, "depict_diversity": div})
        store.record_usage(tid, actor, "federated_mesh_run", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "consortium_ready": consortium_ready, "federation": fed, "depict_diversity": div}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8339, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        "neurofederate-data",
        "NeuroFederate Privacy & Diversity Cloud",
        PRICING,
        PRODUCT_DIR / "index.html",
        _handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    srv.socket.listen(128)

    orig_handler = srv.RequestHandlerClass

    class HardenedProductHandler(orig_handler):  # type: ignore[misc,valid-type]
        def do_POST(self) -> None:
            req_id = make_request_id(self.headers.get("X-Request-Id", ""))
            raw_clen = (self.headers.get("Content-Length") or "0").strip()
            try:
                clen = int(raw_clen)
            except ValueError:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
                return
            if clen < 0:
                self._send_json(400, {"ok": False, "error": "negative_content_length"}, req_id)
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
            super().do_POST()

    srv.RequestHandlerClass = HardenedProductHandler
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8339"))
    srv = build_server(port=p)
    print(f"NeuroFederate Privacy & Diversity Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
