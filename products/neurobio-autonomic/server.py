"""Standalone Product #17: NeuroBio Autonomic — prototype desk check for nerve-stimulation implant designs (not a medical device, not an IEC test)."""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_autonomic_organ_bci import verify_autonomic_organ_bci
from packages.bci_emc_iec60601 import verify_iec60601_emc_esd
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "bioelec_pro",
        "name": "Bioelectronic Pro",
        "price_usd_mo": 799,
        "seats": 10,
        "features": [
            "Planned (prototype): desk check of nerve stimulation duty cycle and cuff pressure",
            "Planned (prototype): heart-rate drop and side-effect rules of thumb, not a clinical test",
            "Planned (prototype): compares static and radio test levels you enter with common test levels; not an IEC test or certificate",
        ],
    },
    {
        "id": "bioelec_enterprise",
        "name": "Bioelectronic Enterprise",
        "price_usd_mo": 2899,
        "seats": 40,
        "features": [
            "Planned, not built yet: checks for more than one organ or nerve",
            "Planned, not built yet: separate database per team and export of results",
            "Prototype run codes (SHA-256 hash) to identify a run; not a compliance or tamper-proof record",
        ],
    },
]


def _parse_finite_nonneg_float(
    body: Dict[str, Any],
    key: str,
    default: float,
    max_val: float | None = 1e6,
) -> float:
    if key not in body:
        return default
    raw = body[key]
    if isinstance(raw, bool) or raw is None or isinstance(raw, (list, dict)):
        raise ValueError(f"invalid_{key}")
    if isinstance(raw, str) and not raw.strip():
        raise ValueError(f"invalid_{key}")
    try:
        val = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid_{key}") from exc
    if not math.isfinite(val):
        raise ValueError(f"non_finite_{key}")
    if val < 0.0:
        raise ValueError(f"negative_{key}")
    if max_val is not None and val > max_val:
        raise ValueError(f"out_of_range_{key}")
    return val


def evaluate_autonomic_design(body: Any) -> Tuple[int, Dict[str, Any]]:
    """Validate inputs strictly (fail-closed on NaN/Inf/bool/negative/non-dict) and run dual-gate checks."""
    if not isinstance(body, dict):
        return 400, {"ok": False, "error": "body_must_be_json_object"}

    if "system_name" in body:
        raw_name = body["system_name"]
        if not isinstance(raw_name, str) or not raw_name.strip() or len(raw_name.strip()) > 120:
            return 400, {"ok": False, "error": "invalid_system_name"}
        system = raw_name.strip()
    else:
        system = "VagoLoop-Bioelectronic"

    try:
        dc = _parse_finite_nonneg_float(body, "stim_duty_cycle_pct", 12.0, max_val=100.0)
        cp = _parse_finite_nonneg_float(body, "nerve_cuff_pressure_mmhg", 8.5, max_val=1e6)
        esd = _parse_finite_nonneg_float(body, "air_esd_kv", 15.0, max_val=1e6)
        rf = _parse_finite_nonneg_float(body, "rf_immunity_v_per_m", 10.0, max_val=1e6)
    except ValueError as exc:
        return 400, {"ok": False, "error": str(exc)}

    autonomic = verify_autonomic_organ_bci(
        system_name=system,
        stim_duty_cycle_pct=dc,
        nerve_cuff_pressure_mmhg=cp,
    )
    emc = verify_iec60601_emc_esd(
        device_name=system,
        air_esd_kv=esd,
        rf_immunity_v_per_m=rf,
    )
    # Fail-closed dual-gate invariant: BOTH nerve and EMC sides must pass with finite bounded metrics.
    bioelec_safe = bool(
        autonomic.get("passed") is True
        and emc.get("passed") is True
        and dc <= 25.0
        and cp <= 15.0
        and esd >= 15.0
        and rf >= 10.0
    )
    return 200, {
        "ok": True,
        "system_name": system,
        "bioelec_safe": bioelec_safe,
        "autonomic_bci": autonomic,
        "emc_iec60601": emc,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/autonomic/verify":
        st, eval_res = evaluate_autonomic_design(body)
        if st != 200:
            return st, eval_res
        system = eval_res["system_name"]
        bioelec_safe = eval_res["bioelec_safe"]
        autonomic = eval_res["autonomic_bci"]
        emc = eval_res["emc_iec60601"]
        proj = store.create_project(tid, actor, system, "bioelectronic-vns", "Autonomic / VNS / EMC", 8)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurobio_autonomic_suite",
            body,
            {"bioelec_safe": bioelec_safe, "autonomic_bci": autonomic, "emc_iec60601": emc},
        )
        store.record_usage(tid, actor, "bioelec_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "bioelec_safe": bioelec_safe,
            "autonomic_bci": autonomic,
            "emc_iec60601": emc,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8317, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurobio-autonomic",
        product_name="NeuroBio Autonomic OS",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    try:
        srv.socket.listen(128)
    except OSError:
        pass
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8317"))
    srv = build_server(port=p)
    print(f"NeuroBio Autonomic OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
