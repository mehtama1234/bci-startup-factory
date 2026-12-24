"""Standalone Product #19: NeuroForensics & Post-Market CAPA — Explant SEM/EIS Forensics & FDA Part 7 Recall SaaS."""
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

from packages.bci_explant_histology_forensics import audit_explant_forensics
from packages.bci_postmarket_capas import audit_qms_capa_and_recall
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "capa_pro",
        "name": "Post-Market QA Pro",
        "price_usd_mo": 799,
        "seats": 10,
        "features": [
            "Removed-implant (explant) EIS check against fixed limits (prototype)",
            "First-sort recall class and Part 806 report hint (prototype, not a legal decision)",
            "CAPA deadline tracking (planned, not built yet)",
        ],
    },
    {
        "id": "capa_enterprise",
        "name": "QMS Vigilance Enterprise",
        "price_usd_mo": 2899,
        "seats": 50,
        "features": [
            "Larger case limits (planned, not built yet)",
            "Separate database per company and FDA report exports (planned, not built yet)",
            "Signed audit records (planned, not built yet; not Part 11 validated)",
        ],
    },
]


ALLOWED_SEVERITIES = frozenset({"minor", "moderate", "life_threatening"})
ALLOWED_PROBABILITIES = frozenset({"remote", "low", "reasonable"})


def _parse_clean_str(body: Dict[str, Any], key: str, default: str, max_len: int) -> str:
    if key not in body:
        return default
    val = body[key]
    if not isinstance(val, str):
        raise ValueError(f"{key}_must_be_string")
    s = val.strip()
    if not s:
        raise ValueError(f"{key}_required")
    if len(s) > max_len:
        raise ValueError(f"{key}_too_long")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in s):
        raise ValueError(f"{key}_invalid_characters")
    return s


def _parse_finite_float(
    body: Dict[str, Any],
    key: str,
    default: float,
    min_val: float,
    max_val: float,
    *,
    exclusive_min: bool = False,
) -> float:
    if key not in body:
        return default
    val = body[key]
    if isinstance(val, bool) or val is None:
        raise ValueError(f"{key}_must_be_number")
    if isinstance(val, (int, float)):
        f = float(val)
    elif isinstance(val, str):
        raw = val.strip()
        if not raw:
            raise ValueError(f"{key}_must_be_number")
        try:
            f = float(raw)
        except ValueError as exc:
            raise ValueError(f"{key}_must_be_number") from exc
    else:
        raise ValueError(f"{key}_must_be_number")
    if not math.isfinite(f):
        raise ValueError(f"{key}_must_be_finite")
    if (exclusive_min and f <= min_val) or (not exclusive_min and f < min_val) or f > max_val:
        raise ValueError(f"{key}_out_of_range")
    return f


def _parse_int_range(body: Dict[str, Any], key: str, default: int, min_val: int, max_val: int) -> int:
    if key not in body:
        return default
    val = body[key]
    if isinstance(val, bool) or val is None:
        raise ValueError(f"{key}_must_be_integer")
    if isinstance(val, int):
        n = val
    elif isinstance(val, float):
        if not math.isfinite(val) or not val.is_integer():
            raise ValueError(f"{key}_must_be_integer")
        n = int(val)
    elif isinstance(val, str):
        raw = val.strip()
        if not raw:
            raise ValueError(f"{key}_must_be_integer")
        try:
            n = int(raw, 10)
        except ValueError as exc:
            raise ValueError(f"{key}_must_be_integer") from exc
    else:
        raise ValueError(f"{key}_must_be_integer")
    if n < min_val or n > max_val:
        raise ValueError(f"{key}_out_of_range")
    return n


def _parse_enum(body: Dict[str, Any], key: str, default: str, allowed: frozenset[str]) -> str:
    if key not in body:
        return default
    val = body[key]
    if not isinstance(val, str):
        raise ValueError(f"{key}_invalid")
    s = val.strip().lower()
    if s not in allowed:
        raise ValueError(f"{key}_invalid")
    return s


def evaluate_forensics_capa(body: Any) -> Dict[str, Any]:
    """Validate inputs fail-closed and evaluate explant forensics + post-market CAPA gates."""
    if not isinstance(body, dict):
        raise ValueError("request_body_must_be_object")

    case_id = _parse_clean_str(body, "case_id", "EXPLANT-2026-009", max_len=128)
    event_title = _parse_clean_str(body, "event_title", "BLE Telemetry Packet Drop Anomaly", max_len=256)
    eis_drift = _parse_finite_float(
        body,
        "eis_impedance_drift_ratio",
        1.45,
        min_val=0.0,
        max_val=1000.0,
        exclusive_min=True,
    )
    capa_rc_days = _parse_int_range(body, "capa_root_cause_days", 18, min_val=0, max_val=36500)
    affected_units = _parse_int_range(body, "affected_implanted_units", 120, min_val=0, max_val=100_000_000)
    severity = _parse_enum(body, "severity_level", "moderate", ALLOWED_SEVERITIES)
    probability = _parse_enum(body, "probability_of_harm", "low", ALLOWED_PROBABILITIES)
    capa_age = _parse_int_range(body, "capa_age_days", 22, min_val=0, max_val=36500)

    forensics = audit_explant_forensics(
        case_id=case_id,
        eis_impedance_drift_ratio=eis_drift,
        capa_root_cause_days=capa_rc_days,
    )
    capa = audit_qms_capa_and_recall(
        event_title=event_title,
        affected_implanted_units=affected_units,
        severity_level=severity,
        probability_of_harm=probability,
        capa_age_days=capa_age,
    )
    vigilance_clear = bool(forensics["passed"] and capa["passed"])
    sanitized = {
        "case_id": case_id,
        "event_title": event_title,
        "eis_impedance_drift_ratio": eis_drift,
        "capa_root_cause_days": capa_rc_days,
        "affected_implanted_units": affected_units,
        "severity_level": severity,
        "probability_of_harm": probability,
        "capa_age_days": capa_age,
    }
    return {
        "case_id": case_id,
        "sanitized": sanitized,
        "vigilance_clear": vigilance_clear,
        "explant_forensics": forensics,
        "qms_capa": capa,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/forensics/audit":
        try:
            result = evaluate_forensics_capa(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}

        case_id = result["case_id"]
        vigilance_clear = result["vigilance_clear"]
        forensics = result["explant_forensics"]
        capa = result["qms_capa"]

        proj = store.create_project(tid, actor, case_id, "postmarket-qms", "21 CFR 820 / Part 7 CAPA", 1)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroforensics_capa_suite",
            result["sanitized"],
            {"vigilance_clear": vigilance_clear, "explant_forensics": forensics, "qms_capa": capa},
        )
        store.record_usage(tid, actor, "forensics_capa_audit", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "vigilance_clear": vigilance_clear,
            "explant_forensics": forensics,
            "qms_capa": capa,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8319, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neuroforensics-capa",
        product_name="NeuroForensics & Post-Market CAPA",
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
    p = int(os.environ.get("PORT", "8319"))
    srv = build_server(port=p)
    print(f"NeuroForensics & Post-Market CAPA live on http://127.0.0.1:{p}/")
    srv.serve_forever()
