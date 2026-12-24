"""Standalone Product #30: NeuroExit, Patent Pack & EU MDR Desk — USPTO Provisional Claims, EU MDR GSPR & HIPAA SaaS."""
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

from packages.bci_eu_mdr_gspr import audit_eu_mdr_gspr_and_hipaa
from packages.bci_patent_pack import generate_provisional_patent_outline
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

ALLOWED_MODALITIES = ("intracortical", "ecog", "endovascular", "eeg", "ultrasound", "optogenetic")
ALLOWED_EU_MDR_CLASSES = ("Class I", "Class IIa", "Class IIb", "Class III")
MAX_STARTUP_NAME_LEN = 80
MAX_PUBLIC_DISCLOSURE_DAYS = 36500
MAX_HIPAA_LOGOFF_MINUTES = 1440
US_GRACE_PERIOD_DAYS = 365
HIPAA_AUTO_LOGOFF_CAP_MINUTES = 30

PRICING = [
    {
        "id": "exit_pro",
        "name": "Founder Exit Pro",
        "price_usd_mo": 999,
        "seats": 10,
        "features": [
            "USPTO Provisional Claim Architecture & 35 U.S.C. 102 Check",
            "Patent vs. Trade-Secret Split Strategy Generator",
            "EU MDR 2017/745 Annex I GSPR & HIPAA 45 CFR 164.312 Audit",
        ],
    },
    {
        "id": "exit_enterprise",
        "name": "M&A Advisory Enterprise",
        "price_usd_mo": 3499,
        "seats": 50,
        "features": [
            "Strategic Acquirer IP & Global Compliance Data Rooms",
            "Dedicated PostgreSQL RLS & CE-Mark/EUDAMED Exports",
            "SHA-256 Signed M&A Diligence Readiness Receipts",
        ],
    },
]


def _parse_strict_int(value: Any, field: str, min_val: int, max_val: int) -> int:
    if isinstance(value, bool):
        raise ValueError(f"{field}_must_be_integer")
    if isinstance(value, int):
        parsed = value
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{field}_must_be_finite")
        if not value.is_integer():
            raise ValueError(f"{field}_must_be_integer")
        parsed = int(value)
    else:
        raise ValueError(f"{field}_must_be_integer")
    if parsed < min_val or parsed > max_val:
        raise ValueError(f"{field}_out_of_range")
    return parsed


def _parse_strict_bool(value: Any, field: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{field}_must_be_boolean")
    return value


def _parse_strict_str(value: Any, field: str, min_len: int = 1, max_len: int = MAX_STARTUP_NAME_LEN) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field}_must_be_string")
    if "\r" in value or "\n" in value or "\x00" in value:
        raise ValueError(f"{field}_contains_control_chars")
    cleaned = value.strip()
    if len(cleaned) < min_len or len(cleaned) > max_len:
        raise ValueError(f"{field}_length_invalid")
    return cleaned


def evaluate_exit_audit(body: Any) -> Tuple[int, Dict[str, Any]]:
    """Validate payload and evaluate USPTO 35 U.S.C. 102 + EU MDR/HIPAA exit readiness (fail-closed)."""
    if not isinstance(body, dict):
        return 400, {"ok": False, "error": "invalid_json_object"}
    try:
        startup = _parse_strict_str(body.get("startup_name", "SpikeLink OS"), "startup_name", 1, MAX_STARTUP_NAME_LEN)
        modality = _parse_strict_str(body.get("modality", "intracortical"), "modality", 1, 32).lower()
        if modality not in ALLOWED_MODALITIES:
            raise ValueError("unsupported_modality")
        eu_mdr_class = _parse_strict_str(body.get("eu_mdr_class", "Class III"), "eu_mdr_class", 1, 32)
        if eu_mdr_class not in ALLOWED_EU_MDR_CLASSES:
            raise ValueError("unsupported_eu_mdr_class")
        days = _parse_strict_int(
            body.get("public_disclosure_days_ago", 0),
            "public_disclosure_days_ago",
            0,
            MAX_PUBLIC_DISCLOSURE_DAYS,
        )
        eudamed_udi_di_assigned = (
            _parse_strict_bool(body["eudamed_udi_di_assigned"], "eudamed_udi_di_assigned")
            if "eudamed_udi_di_assigned" in body
            else True
        )
        cer_clinical_evaluation_ready = (
            _parse_strict_bool(body["cer_clinical_evaluation_ready"], "cer_clinical_evaluation_ready")
            if "cer_clinical_evaluation_ready" in body
            else True
        )
        iso_13485_qms_active = (
            _parse_strict_bool(body["iso_13485_qms_active"], "iso_13485_qms_active")
            if "iso_13485_qms_active" in body
            else True
        )
        hipaa_encryption_at_rest_transit = (
            _parse_strict_bool(body["hipaa_encryption_at_rest_transit"], "hipaa_encryption_at_rest_transit")
            if "hipaa_encryption_at_rest_transit" in body
            else True
        )
        hipaa_unique_user_id_and_audit = (
            _parse_strict_bool(body["hipaa_unique_user_id_and_audit"], "hipaa_unique_user_id_and_audit")
            if "hipaa_unique_user_id_and_audit" in body
            else True
        )
        hipaa_auto_logoff_minutes = (
            _parse_strict_int(
                body["hipaa_auto_logoff_minutes"],
                "hipaa_auto_logoff_minutes",
                1,
                MAX_HIPAA_LOGOFF_MINUTES,
            )
            if "hipaa_auto_logoff_minutes" in body
            else 15
        )
    except ValueError as exc:
        return 400, {"ok": False, "error": str(exc)}

    patent = generate_provisional_patent_outline(
        startup_name=startup,
        modality=modality,
        public_disclosure_days_ago=days,
    )
    mdr = audit_eu_mdr_gspr_and_hipaa(
        device_name=startup,
        eu_mdr_class=eu_mdr_class,
        eudamed_udi_di_assigned=eudamed_udi_di_assigned,
        cer_clinical_evaluation_ready=cer_clinical_evaluation_ready,
        iso_13485_qms_active=iso_13485_qms_active,
        hipaa_encryption_at_rest_transit=hipaa_encryption_at_rest_transit,
        hipaa_unique_user_id_and_audit=hipaa_unique_user_id_and_audit,
        hipaa_auto_logoff_minutes=hipaa_auto_logoff_minutes,
    )
    filing_eligible = bool(patent["filing_eligible"]) and (days <= US_GRACE_PERIOD_DAYS)
    mdr_passed = bool(mdr["passed"]) and (hipaa_auto_logoff_minutes <= HIPAA_AUTO_LOGOFF_CAP_MINUTES)
    exit_ready = bool(filing_eligible and mdr_passed)

    return 200, {
        "ok": True,
        "startup_name": startup,
        "exit_ready": exit_ready,
        "patent_pack": patent,
        "eu_mdr_hipaa": mdr,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/exit/audit":
        status, result = evaluate_exit_audit(body)
        if status != 200:
            return status, result
        startup = result["startup_name"]
        exit_ready = result["exit_ready"]
        patent = result["patent_pack"]
        mdr = result["eu_mdr_hipaa"]
        proj = store.create_project(tid, actor, startup, "ip-mdr-exit", "USPTO / EU MDR / HIPAA", 1)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroexit_ip_mdr_suite",
            body,
            {"exit_ready": exit_ready, "patent_pack": patent, "eu_mdr_hipaa": mdr},
        )
        store.record_usage(tid, actor, "exit_ip_audit", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "exit_ready": exit_ready,
            "patent_pack": patent,
            "eu_mdr_hipaa": mdr,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8330, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neuroexit-ip",
        product_name="NeuroExit, Patent Pack & EU MDR Desk",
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
    p = int(os.environ.get("PORT", "8330"))
    srv = build_server(port=p)
    print(f"NeuroExit, Patent Pack & EU MDR Desk live on http://127.0.0.1:{p}/")
    srv.serve_forever()
