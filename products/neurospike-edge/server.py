"""Standalone Product #37: NeuroSpike Sorting & Edge AI Runtime Cloud — HD Probe Spike Sorting & NFM Compiler SaaS."""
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

from packages.bci_edge_ai import compile_edge_nfm_budget
from packages.bci_spike_sorting import verify_hd_probe_spike_sorting
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

PRICING = [
    {"id": "edge_pro", "name": "Edge Pro (planned, example price, not live)", "price_usd_mo": 899, "seats": 10, "features": ["Spike sorting checks for large probes (planned)", "Chip memory, speed and power estimates (planned)", "A record code for each result (planned)"]},
    {"id": "edge_enterprise", "name": "Edge Team (planned, example price, not live)", "price_usd_mo": 2999, "seats": 50, "features": ["Compare several chips side by side (planned)", "Run checks from your build system (planned)", "Change log for firmware settings (planned)"]},
]

ALLOWED_SILICON = frozenset({"IMPLANT_22NM_FDSOI", "WEARABLE_NPU_5NM", "BEDSIDE_ICU_GPU"})
ALLOWED_QUANT = frozenset({"FP16", "INT8", "INT4", "INT2_TERNARY"})
MAX_BODY_BYTES = 1_048_576
MIN_CHANNELS = 1
MAX_CHANNELS = 1_000_000
_CTRL_RE = re.compile(r"[\x00-\x1f\x7f]")


def _reject_non_finite(token: str) -> Any:
    raise ValueError(f"non_finite_json_number:{token}")


def _validate_str(val: Any, field: str, min_len: int = 1, max_len: int = 80) -> str:
    if not isinstance(val, str):
        raise ValueError(f"invalid_{field}:must_be_string")
    cleaned = val.strip()
    if len(cleaned) < min_len or len(cleaned) > max_len:
        raise ValueError(f"invalid_{field}:length_out_of_range")
    if _CTRL_RE.search(cleaned):
        raise ValueError(f"invalid_{field}:control_characters_not_allowed")
    return cleaned


def _validate_int(val: Any, field: str, min_val: int, max_val: int) -> int:
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValueError(f"invalid_{field}:must_be_integer")
    if val < min_val or val > max_val:
        raise ValueError(f"invalid_{field}:out_of_range")
    return val


def _validate_float(val: Any, field: str, min_val: float, max_val: float) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"invalid_{field}:must_be_number")
    fval = float(val)
    if not math.isfinite(fval):
        raise ValueError(f"invalid_{field}:must_be_finite")
    if fval < min_val or fval > max_val:
        raise ValueError(f"invalid_{field}:out_of_range")
    return fval


def _all_finite(obj: Any) -> bool:
    if isinstance(obj, bool) or obj is None or isinstance(obj, str):
        return True
    if isinstance(obj, (int, float)):
        return math.isfinite(float(obj))
    if isinstance(obj, dict):
        return all(_all_finite(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return all(_all_finite(v) for v in obj)
    return True


def evaluate_neurospike_edge(body: Dict[str, Any]) -> Dict[str, Any]:
    """Validate inputs and evaluate HD probe spike sorting + edge NFM silicon budget (fail-closed)."""
    if not isinstance(body, dict):
        raise ValueError("body_must_be_json_object")

    probe = _validate_str(body.get("probe_name", "Example-probe-1536"), "probe_name", 1, 80)
    channels = _validate_int(body.get("channel_count", 1536), "channel_count", MIN_CHANNELS, MAX_CHANNELS)
    backbone = _validate_str(body.get("nfm_backbone", "NDT3"), "nfm_backbone", 1, 64)
    silicon_raw = _validate_str(body.get("target_silicon", "IMPLANT_22NM_FDSOI"), "target_silicon", 1, 64).upper()
    if silicon_raw not in ALLOWED_SILICON:
        raise ValueError(f"invalid_target_silicon:{silicon_raw}")

    quant_raw = _validate_str(body.get("quantization", "INT4"), "quantization", 1, 32).upper()
    if quant_raw not in ALLOWED_QUANT:
        raise ValueError(f"invalid_quantization:{quant_raw}")

    distilled_params_m = _validate_float(body.get("distilled_params_millions", 3.2), "distilled_params_millions", 0.01, 1000.0)
    frame_window_ms = _validate_float(body.get("frame_window_ms", 20.0), "frame_window_ms", 1.0, 1000.0)
    sample_rate_hz = _validate_int(body.get("sample_rate_hz", 30000), "sample_rate_hz", 1000, 100_000)
    isi_violation_pct = _validate_float(body.get("isi_violation_pct", 0.85), "isi_violation_pct", 0.0, 100.0)
    unit_presence_ratio = _validate_float(body.get("unit_presence_ratio", 0.94), "unit_presence_ratio", 0.0, 1.0)
    residual_drift_um = _validate_float(body.get("residual_drift_um", 6.5), "residual_drift_um", 0.0, 1000.0)
    dma_packet_drop_pct = _validate_float(body.get("dma_packet_drop_pct", 0.0), "dma_packet_drop_pct", 0.0, 100.0)

    sorting = verify_hd_probe_spike_sorting(
        probe_name=probe,
        channel_count=channels,
        sample_rate_hz=sample_rate_hz,
        isi_violation_pct=isi_violation_pct,
        unit_presence_ratio=unit_presence_ratio,
        residual_drift_um=residual_drift_um,
        dma_packet_drop_pct=dma_packet_drop_pct,
    )
    edge = compile_edge_nfm_budget(
        nfm_backbone=backbone,
        target_silicon=silicon_raw,
        distilled_params_millions=distilled_params_m,
        quantization=quant_raw,
        frame_window_ms=frame_window_ms,
        channel_count=channels,
    )
    finite_ok = _all_finite(sorting) and _all_finite(edge)
    edge_ready = bool(
        finite_ok
        and sorting.get("passed") is True
        and edge.get("passed") is True
        and edge.get("memory_budget", {}).get("passed") is True
        and edge.get("compute_and_power", {}).get("passed") is True
        and edge.get("accuracy_retention", {}).get("passed") is True
    )
    return {
        "probe_name": probe,
        "channel_count": channels,
        "edge_ready": edge_ready,
        "spike_sorting": sorting,
        "edge_nfm": edge,
    }


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/edge/compile":
        try:
            evaluated = evaluate_neurospike_edge(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}
        probe = evaluated["probe_name"]
        channels = evaluated["channel_count"]
        edge_ready = evaluated["edge_ready"]
        sorting = evaluated["spike_sorting"]
        edge = evaluated["edge_nfm"]
        proj = store.create_project(tid, actor, probe, "edge-ai-spikes", "Spike Sorting / Edge NFM", channels)
        rec = store.record_run(tid, proj["project_id"], actor, "neurospike_edge_suite", body, {"edge_ready": edge_ready, "spike_sorting": sorting, "edge_nfm": edge})
        store.record_usage(tid, actor, "edge_ai_compile", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "edge_ready": edge_ready, "spike_sorting": sorting, "edge_nfm": edge}
    return None


def _sanitize_filename(filename: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", str(filename or "export.bin"))
    return safe[:120] or "export.bin"


def build_server(host: str = "0.0.0.0", port: int = 8337, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        "neurospike-edge",
        "NeuroSpike Sorting & Edge AI Cloud",
        PRICING,
        PRODUCT_DIR / "index.html",
        _handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    base_handler_cls = srv.RequestHandlerClass

    class _HardenedProductHandler(base_handler_cls):  # type: ignore[valid-type,misc]
        def _send_binary(self, status: int, data: bytes, content_type: str, filename: str, req_id: str) -> None:
            super()._send_binary(status, data, content_type, _sanitize_filename(filename), req_id)

        def _dispatch(self, method: str) -> None:
            req_id = make_request_id(self.headers.get("X-Request-Id", ""))
            if method == "POST":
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
                        parsed = json.loads(raw_body.decode("utf-8"), parse_constant=_reject_non_finite)
                    except Exception:
                        self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                        return
                    if not isinstance(parsed, dict):
                        self._send_json(400, {"ok": False, "error": "body_must_be_json_object"}, req_id)
                        return
                    self.rfile = io.BytesIO(raw_body)
            super()._dispatch(method)

    srv.RequestHandlerClass = _HardenedProductHandler
    srv.request_queue_size = 128
    srv.socket.listen(128)
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8337"))
    srv = build_server(port=p)
    print(f"NeuroSpike Sorting & Edge AI Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
