"""Standalone Product #29: NeuroScale Animal-to-Human & Co-Design Studio — GLP Translation & 5-Domain Physics-to-P&L SaaS."""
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

from packages.bci_animal_to_human_scale import verify_preclinical_to_fih_translation
from packages.bci_coupled_codesign import run_coupled_physics_to_pnl
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server
from server.middleware import make_request_id

ALLOWED_SPECIES = ("ovine_sheep", "porcine_pig", "nhp_macaque")
ALLOWED_MODALITIES = ("intracortical", "ecog")

GLP_MIN_DAYS = 90
MAX_DELTA_T_C = 2.0
MIN_MEMS_YIELD_PCT = 55.0
MAX_WIRELESS_MBPS = 4.0
MIN_SAE_FREE_PCT = 85.0
MIN_GROSS_MARGIN_PCT = 65.0

MAX_BODY_BYTES = 1_048_576

PRICING = [
    {
        "id": "scale_pro",
        "name": "Team (example price, not live)",
        "price_usd_mo": 899,
        "seats": 10,
        "features": [
            "Prototype: study length rule-of-thumb check (90 days or more)",
            "Prototype: five simple design checks with a suggested fix",
            "Planned, not built yet: saved run history",
        ],
    },
    {
        "id": "scale_enterprise",
        "name": "Company (example price, not live)",
        "price_usd_mo": 2999,
        "seats": 50,
        "features": [
            "Planned, not built yet: batch runs",
            "Planned, not built yet: export packs for regulator meetings",
            "Planned, not built yet: record fingerprints for audits (not a validated compliance system)",
        ],
    },
]


def _parse_strict_int(
    body: Dict[str, Any],
    field: str,
    default: int,
    min_val: int,
    max_val: int,
) -> Tuple[int | None, str | None]:
    raw = body.get(field, default)
    if isinstance(raw, bool) or raw is None:
        return None, f"invalid_{field}: must be an integer between {min_val} and {max_val}"
    if isinstance(raw, int):
        val = raw
    elif isinstance(raw, float):
        if not math.isfinite(raw) or not raw.is_integer():
            return None, f"invalid_{field}: must be a finite integer"
        val = int(raw)
    elif isinstance(raw, str):
        s = raw.strip()
        if not s:
            return None, f"invalid_{field}: empty value"
        try:
            fval = float(s)
        except ValueError:
            return None, f"invalid_{field}: not a number"
        if not math.isfinite(fval) or not fval.is_integer():
            return None, f"invalid_{field}: must be a finite integer"
        val = int(fval)
    else:
        return None, f"invalid_{field}: unsupported type"
    if val < min_val or val > max_val:
        return None, f"invalid_{field}: {val} outside [{min_val}, {max_val}]"
    return val, None


def _parse_strict_float(
    body: Dict[str, Any],
    field: str,
    default: float,
    min_exclusive: float,
    max_val: float,
) -> Tuple[float | None, str | None]:
    raw = body.get(field, default)
    if isinstance(raw, bool) or raw is None:
        return None, f"invalid_{field}: must be a finite number"
    if isinstance(raw, (int, float)):
        val = float(raw)
    elif isinstance(raw, str):
        s = raw.strip()
        if not s:
            return None, f"invalid_{field}: empty value"
        try:
            val = float(s)
        except ValueError:
            return None, f"invalid_{field}: not a number"
    else:
        return None, f"invalid_{field}: unsupported type"
    if not math.isfinite(val):
        return None, f"invalid_{field}: must be finite"
    if val <= min_exclusive or val > max_val:
        return None, f"invalid_{field}: {val} outside ({min_exclusive}, {max_val}]"
    return val, None


def _reject_non_finite_constant(const: str) -> Any:
    raise ValueError(f"non_finite_json_constant:{const}")


def evaluate_scale_codesign(body: Any) -> Tuple[int, Dict[str, Any]]:
    """Validate inputs fail-closed and evaluate GLP translation + 5-domain coupled co-design."""
    if not isinstance(body, dict):
        return 400, {"ok": False, "error": "json_body_must_be_object"}

    species = body.get("species", "ovine_sheep")
    if not isinstance(species, str) or species not in ALLOWED_SPECIES:
        return 400, {"ok": False, "error": f"invalid_species: must be one of {list(ALLOWED_SPECIES)}"}

    modality = body.get("modality", "intracortical")
    if not isinstance(modality, str) or modality not in ALLOWED_MODALITIES:
        return 400, {"ok": False, "error": f"invalid_modality: must be one of {list(ALLOWED_MODALITIES)}"}

    glp_days, err = _parse_strict_int(body, "glp_duration_days", 180, 1, 10_000)
    if err or glp_days is None:
        return 400, {"ok": False, "error": err or "invalid_glp_duration_days"}

    channels, err = _parse_strict_int(body, "channel_count", 1024, 1, 1_000_000)
    if err or channels is None:
        return 400, {"ok": False, "error": err or "invalid_channel_count"}

    asic_power_mw, err = _parse_strict_float(body, "asic_power_mw", 12.0, 0.0, 10_000.0)
    if err or asic_power_mw is None:
        return 400, {"ok": False, "error": err or "invalid_asic_power_mw"}

    compression_ratio, err = _parse_strict_float(body, "compression_ratio", 120.0, 0.0, 100_000.0)
    if err or compression_ratio is None:
        return 400, {"ok": False, "error": err or "invalid_compression_ratio"}

    asp_usd, err = _parse_strict_float(body, "asp_usd", 32000.0, 0.0, 100_000_000.0)
    if err or asp_usd is None:
        return 400, {"ok": False, "error": err or "invalid_asp_usd"}

    trans = verify_preclinical_to_fih_translation(
        species=species,
        glp_duration_days=glp_days,
    )
    codesign = run_coupled_physics_to_pnl(
        modality=modality,
        channel_count=channels,
        asic_power_mw=asic_power_mw,
        compression_ratio=compression_ratio,
        asp_usd=asp_usd,
    )

    dom = codesign.get("domains", {})
    delta_t = float(dom.get("bioheat", {}).get("delta_t_c", float("nan")))
    yield_pct = float(dom.get("mems_yield", {}).get("yield_pct", float("nan")))
    mbps = float(dom.get("wireless_link", {}).get("compressed_mbps", float("nan")))
    sae_pct = float(dom.get("clinical_ide", {}).get("sae_free_12m_pct", float("nan")))
    margin_pct = float(dom.get("economics", {}).get("gross_margin_pct", float("nan")))

    glp_ok = bool(trans.get("passed")) and glp_days >= GLP_MIN_DAYS
    bioheat_ok = bool(dom.get("bioheat", {}).get("passed")) and math.isfinite(delta_t) and delta_t <= MAX_DELTA_T_C
    mems_ok = bool(dom.get("mems_yield", {}).get("passed")) and math.isfinite(yield_pct) and yield_pct >= MIN_MEMS_YIELD_PCT
    wireless_ok = bool(dom.get("wireless_link", {}).get("passed")) and math.isfinite(mbps) and mbps <= MAX_WIRELESS_MBPS
    clinical_ok = bool(dom.get("clinical_ide", {}).get("passed")) and math.isfinite(sae_pct) and sae_pct >= MIN_SAE_FREE_PCT
    econ_ok = bool(dom.get("economics", {}).get("passed")) and math.isfinite(margin_pct) and margin_pct >= MIN_GROSS_MARGIN_PCT

    codesign_ok = bool(codesign.get("all_passed")) and bioheat_ok and mems_ok and wireless_ok and clinical_ok and econ_ok
    scale_ready = bool(glp_ok and codesign_ok)

    return 200, {
        "ok": True,
        "scale_ready": scale_ready,
        "translation": trans,
        "coupled_codesign": codesign,
        "_normalized": {
            "species": species,
            "modality": modality,
            "glp_duration_days": glp_days,
            "channel_count": channels,
            "asic_power_mw": asic_power_mw,
            "compression_ratio": compression_ratio,
            "asp_usd": asp_usd,
        },
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/scale/codesign":
        status, result = evaluate_scale_codesign(body)
        if status != 200:
            return status, result
        norm = result.pop("_normalized")
        proj = store.create_project(
            tid,
            actor,
            f"{norm['modality']}-{norm['channel_count']}ch",
            "translational-codesign",
            "GLP to FIH Co-Design",
            norm["channel_count"],
        )
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroscale_codesign_suite",
            norm,
            {
                "scale_ready": result["scale_ready"],
                "translation": result["translation"],
                "coupled_codesign": result["coupled_codesign"],
            },
        )
        store.record_usage(tid, actor, "scale_codesign", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "scale_ready": result["scale_ready"],
            "translation": result["translation"],
            "coupled_codesign": result["coupled_codesign"],
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8329, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neuroscale-bench",
        product_name="NeuroScale Animal-to-Human & Co-Design Studio",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    srv.socket.listen(128)

    base_handler = srv.RequestHandlerClass

    class _HardenedHandler(base_handler):  # type: ignore[valid-type, misc]
        def do_POST(self) -> None:
            req_id = make_request_id(self.headers.get("X-Request-Id", ""))
            try:
                clen = int(self.headers.get("Content-Length", "0") or "0")
            except ValueError:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
                return
            if clen < 0 or clen > MAX_BODY_BYTES:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
                return
            raw_body = self.rfile.read(clen) if clen > 0 else b""
            if clen > 0:
                try:
                    parsed = json.loads(
                        raw_body.decode("utf-8"),
                        parse_constant=_reject_non_finite_constant,
                    )
                except Exception:
                    self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                    return
                if not isinstance(parsed, dict):
                    self._send_json(400, {"ok": False, "error": "json_body_must_be_object"}, req_id)
                    return
            self.rfile = io.BytesIO(raw_body)
            super().do_POST()

    srv.RequestHandlerClass = _HardenedHandler
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8329"))
    srv = build_server(port=p)
    print(f"NeuroScale Animal-to-Human & Co-Design Studio live on http://127.0.0.1:{p}/")
    srv.serve_forever()
