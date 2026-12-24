"""Standalone Product #12: NeuroStim Closed-Loop (prototype).

A learning prototype that compares a few brain stimulation design numbers with
fixed example limits for mood DBS, chronic pain and child epilepsy (RNS) designs.
It is threshold comparisons only. Not FDA-cleared, not a therapy system, not for patient care.
"""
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

from packages.bci_chronic_pain_closedloop import verify_pain_biomarker_bci
from packages.bci_pediatric_epilepsy_rns import verify_pediatric_rns_growth
from packages.bci_psych_biomarker_dbs import verify_psych_biomarker_dbs
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "neuromod_pro",
        "name": "Team (example price, not live)",
        "price_usd_mo": 899,
        "seats": 10,
        "features": [
            "Planned: mood DBS design pre-check against example limits",
            "Planned: chronic pain design pre-check against example limits",
            "Planned: child epilepsy implant design pre-check against example limits",
        ],
    },
    {
        "id": "neuromod_enterprise",
        "name": "Clinic group (example price, not live)",
        "price_usd_mo": 3299,
        "seats": 50,
        "features": [
            "Planned: reports that cover several therapies (not built yet)",
            "Planned: separate data space per team (not built yet)",
            "Planned: result fingerprints to spot later changes (not a regulatory compliance claim)",
        ],
    },
]


def _parse_program_name(body: Dict[str, Any]) -> str:
    if "program_name" not in body:
        return "NeuroStim-Adaptive-v4"
    raw = body["program_name"]
    if not isinstance(raw, str):
        raise ValueError("program_name must be a string")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        raise ValueError("program_name must not contain control characters")
    cleaned = raw.strip()
    if not cleaned or len(cleaned) > 80:
        raise ValueError("program_name must be between 1 and 80 characters")
    return cleaned


def _parse_finite_float(
    body: Dict[str, Any],
    key: str,
    default: float,
    min_val: float,
    max_val: float,
) -> float:
    if key not in body:
        return default
    raw = body[key]
    if raw is None or isinstance(raw, (bool, list, dict)):
        raise ValueError(f"{key} must be a finite number")
    try:
        val = float(raw)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{key} must be a finite number") from exc
    if not math.isfinite(val):
        raise ValueError(f"{key} must be finite (NaN/Infinity rejected)")
    if val < min_val or val > max_val:
        raise ValueError(f"{key} must be between {min_val} and {max_val}")
    return val


def _parse_strict_int(
    body: Dict[str, Any],
    key: str,
    default: int,
    min_val: int,
    max_val: int,
) -> int:
    if key not in body:
        return default
    raw = body[key]
    if raw is None or isinstance(raw, (bool, list, dict)):
        raise ValueError(f"{key} must be an integer")
    if isinstance(raw, int):
        val = raw
    elif isinstance(raw, float):
        if not math.isfinite(raw) or not raw.is_integer():
            raise ValueError(f"{key} must be a whole integer")
        val = int(raw)
    elif isinstance(raw, str):
        s = raw.strip()
        if not s:
            raise ValueError(f"{key} must be an integer")
        try:
            val = int(s)
        except ValueError as exc:
            raise ValueError(f"{key} must be a whole integer") from exc
    else:
        raise ValueError(f"{key} must be an integer")
    if val < min_val or val > max_val:
        raise ValueError(f"{key} must be between {min_val} and {max_val}")
    return val


def evaluate_stim_audit(body: Any) -> Dict[str, Any]:
    """Validate payload strictly and evaluate all three closed-loop therapy checks (fail-closed)."""
    if not isinstance(body, dict):
        raise ValueError("JSON body must be an object")

    program = _parse_program_name(body)
    biomarker_auc = _parse_finite_float(body, "biomarker_auc", 0.87, 0.0, 1.0)
    daily_charge_budget_mc = _parse_finite_float(body, "daily_charge_budget_mc", 8.4, 0.0, 100.0)
    pain_biomarker_auc = _parse_finite_float(body, "pain_biomarker_auc", 0.88, 0.0, 1.0)
    nrs_pain_reduction_pct = _parse_finite_float(body, "nrs_pain_reduction_pct", 46.0, 0.0, 100.0)
    patient_age_years = _parse_strict_int(body, "patient_age_years", 9, 1, 17)
    skull_thickness_mm = _parse_finite_float(body, "skull_thickness_mm", 5.2, 0.5, 15.0)

    psych = verify_psych_biomarker_dbs(
        program_name=f"{program}-PsychDBS",
        biomarker_auc=biomarker_auc,
        daily_charge_budget_mc=daily_charge_budget_mc,
    )
    pain = verify_pain_biomarker_bci(
        system_name=f"{program}-PainLoop",
        pain_biomarker_auc=pain_biomarker_auc,
        nrs_pain_reduction_pct=nrs_pain_reduction_pct,
    )
    peds = verify_pediatric_rns_growth(
        device_name=f"{program}-PediRNS",
        patient_age_years=patient_age_years,
        skull_thickness_mm=skull_thickness_mm,
    )
    therapy_safe = bool(psych["passed"] and pain["passed"] and peds["passed"])
    normalized_inputs = {
        "program_name": program,
        "biomarker_auc": biomarker_auc,
        "daily_charge_budget_mc": daily_charge_budget_mc,
        "pain_biomarker_auc": pain_biomarker_auc,
        "nrs_pain_reduction_pct": nrs_pain_reduction_pct,
        "patient_age_years": patient_age_years,
        "skull_thickness_mm": skull_thickness_mm,
    }
    return {
        "program_name": program,
        "normalized_inputs": normalized_inputs,
        "therapy_safe": therapy_safe,
        "psych_dbs": psych,
        "pain_bci": pain,
        "pediatric_rns": peds,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/stim/audit":
        try:
            evaluated = evaluate_stim_audit(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": "validation_error", "detail": str(exc)}

        program = evaluated["program_name"]
        therapy_safe = evaluated["therapy_safe"]
        psych = evaluated["psych_dbs"]
        pain = evaluated["pain_bci"]
        peds = evaluated["pediatric_rns"]

        proj = store.create_project(tid, actor, program, "closed-loop-neuromod", "DBS / Pain / Pediatric RNS", 16)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurostim_closedloop_suite",
            evaluated["normalized_inputs"],
            {"therapy_safe": therapy_safe, "psych_dbs": psych, "pain_bci": pain, "pediatric_rns": peds},
        )
        store.record_usage(tid, actor, "closedloop_stim_audit", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "therapy_safe": therapy_safe,
            "psych_dbs": psych,
            "pain_bci": pain,
            "pediatric_rns": peds,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8312, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurostim-closedloop",
        product_name="NeuroStim Closed-Loop (prototype)",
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
    p = int(os.environ.get("PORT", "8312"))
    srv = build_server(port=p)
    print(f"NeuroStim Closed-Loop prototype running on http://127.0.0.1:{p}/")
    srv.serve_forever()
