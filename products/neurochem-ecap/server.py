"""Standalone Product #24: NeuroChem FSCV & Opto-Gene Safety OS — Dopamine Sensing & AAV Opto/Sonogenetic SaaS."""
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

from packages.bci_neurometabolic_implant import verify_neurochemical_fscv
from packages.bci_opto_gene_safety import audit_opto_sono_gene_safety
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "neurochem_pro",
        "name": "Research team",
        "price_usd_mo": 999,
        "seats": 10,
        "features": [
            "Dopamine sensor checks: signal kept over 90 days and smallest level detected (prototype)",
            "Gene therapy checks: gene outside the target and virus dose (prototype)",
            "Light checks: light strength and tissue heating (prototype)",
        ],
    },
    {
        "id": "neurochem_enterprise",
        "name": "Larger program",
        "price_usd_mo": 3499,
        "seats": 40,
        "features": [
            "Up to 40 people and several programs (planned)",
            "Export packs to help prepare regulator submissions (not built yet)",
            "Tamper-evident audit records for each check (not built yet)",
        ],
    },
]


# Input bounds. Each entry: body key, label, unit, min, max, default.
_NUMERIC_FIELDS = (
    ("sensitivity_retention_90d_pct", "Signal kept after 90 days", "%", 0.0, 100.0, 78.5),
    ("limit_of_detection_nm", "Smallest dopamine level it can detect", "nM", 0.1, 1000.0, 12.0),
    ("off_target_biodistribution_pct", "Gene showing up outside the target", "%", 0.0, 100.0, 0.35),
    ("optical_irradiance_mw_mm2", "Light strength", "mW/mm²", 0.0, 100.0, 4.2),
)


def _read_inputs(body: Dict[str, Any]) -> Tuple[Dict[str, float] | None, str]:
    """Return (values, "") or (None, error message)."""
    if not isinstance(body, dict):
        return None, "Request body must be a JSON object."
    out: Dict[str, float] = {}
    for key, label, unit, lo, hi, default in _NUMERIC_FIELDS:
        raw = body.get(key, default)
        msg = f"{label} must be a number from {lo:g} to {hi:g} {unit}."
        if isinstance(raw, bool):
            return None, msg
        try:
            val = float(raw)
        except (TypeError, ValueError):
            return None, msg
        if not math.isfinite(val) or val < lo or val > hi:
            return None, msg
        out[key] = val
    return out, ""


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/neurochem/verify":
        if not isinstance(body, dict):
            return 400, {"ok": False, "error": "Request body must be a JSON object."}
        raw_program = body.get("program_name", "DopaOpto-v2")
        if not isinstance(raw_program, str):
            return 400, {"ok": False, "error": "Program name must be 1 to 60 characters."}
        program = raw_program.strip()
        if not program or len(program) > 60:
            return 400, {"ok": False, "error": "Program name must be 1 to 60 characters."}
        vals, err = _read_inputs(body)
        if vals is None:
            return 400, {"ok": False, "error": err}
        fscv = verify_neurochemical_fscv(
            sensor_name=f"{program}-FSCV",
            sensitivity_retention_90d_pct=vals["sensitivity_retention_90d_pct"],
            limit_of_detection_nm=vals["limit_of_detection_nm"],
        )
        gene = audit_opto_sono_gene_safety(
            program_name=f"{program}-AAV",
            off_target_biodistribution_pct=vals["off_target_biodistribution_pct"],
            optical_irradiance_mw_mm2=vals["optical_irradiance_mw_mm2"],
        )
        translational_safe = bool(fscv["passed"] and gene["passed"])
        proj = store.create_project(tid, actor, program, "neurochem-optogene", "FSCV / AAV Optogenetics", 16)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurochem_optogene_suite",
            body,
            {"translational_safe": translational_safe, "fscv_sensor": fscv, "opto_gene_safety": gene},
        )
        store.record_usage(tid, actor, "neurochem_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "translational_safe": translational_safe,
            "fscv_sensor": fscv,
            "opto_gene_safety": gene,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8324, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurochem-ecap",
        product_name="NeuroChem FSCV & Opto-Gene Safety OS",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    srv.socket.listen(128)
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8324"))
    srv = build_server(port=p)
    print(f"NeuroChem FSCV & Opto-Gene Safety OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
