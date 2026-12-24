"""Standalone Product #9: NeuroReimburse & Payer OS — CMS CPT/NTAP/TCET Coding, Payer Claims CSV Upload & Global Market Access SaaS."""
from __future__ import annotations

import csv
import io
import math
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_global_mhra_pmda_nmpa import audit_global_multiregion_trial
from packages.bci_reimbursement_coding import model_payer_coding_and_lcd
from packages.bci_storage import SQLiteProjectStore
from products._report_export import build_branded_pdf, build_signed_dossier_zip
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "reimburse_pro",
        "name": "Market Access Pro",
        "price_usd_mo": 799,
        "seats": 8,
        "features": [
            "Prototype: claims CSV check (denial rate and amount paid)",
            "Prototype: rough hospital payment estimate (example inputs)",
            "Prototype: PDF summary and ZIP pack with a checksum",
        ],
    },
    {
        "id": "reimburse_enterprise",
        "name": "Payer Enterprise",
        "price_usd_mo": 2999,
        "seats": 40,
        "features": [
            "Planned, not built yet: reports for more than one country",
            "Planned, not built yet: a separate database per customer",
            "Planned, not built yet: a full history of every check",
        ],
    },
]

CHARTER = "This prototype runs simple fixed rules on the data you give it. It is not tested with real hospitals or insurers. A certified medical coder must confirm any result."


MAX_CLAIMS_CSV_BYTES = 5 * 1024 * 1024


def _parse_finite_float(
    val: Any,
    name: str,
    *,
    default: float | None = None,
    min_val: float | None = None,
    max_val: float | None = None,
    strict_positive: bool = False,
) -> float:
    if val is None:
        if default is not None:
            return default
        raise ValueError(f"{name}_required")
    if isinstance(val, bool) or not isinstance(val, (int, float, str)):
        raise ValueError(f"{name}_must_be_number")
    try:
        num = float(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name}_must_be_number") from exc
    if not math.isfinite(num):
        raise ValueError(f"{name}_must_be_finite")
    if strict_positive and num <= 0.0:
        raise ValueError(f"{name}_must_be_positive")
    if min_val is not None and num < min_val:
        raise ValueError(f"{name}_below_minimum")
    if max_val is not None and num > max_val:
        raise ValueError(f"{name}_above_maximum")
    return num


def _parse_strict_int(
    val: Any,
    name: str,
    *,
    default: int | None = None,
    min_val: int | None = None,
    max_val: int | None = None,
) -> int:
    if val is None:
        if default is not None:
            return default
        raise ValueError(f"{name}_required")
    if isinstance(val, bool):
        raise ValueError(f"{name}_must_be_integer")
    if isinstance(val, int):
        num = val
    elif isinstance(val, str) and re.fullmatch(r"[+-]?\d+", val.strip()):
        num = int(val.strip())
    else:
        raise ValueError(f"{name}_must_be_integer")
    if min_val is not None and num < min_val:
        raise ValueError(f"{name}_below_minimum")
    if max_val is not None and num > max_val:
        raise ValueError(f"{name}_above_maximum")
    return num


def _parse_strict_bool(val: Any, name: str, *, default: bool) -> bool:
    if val is None:
        return default
    if not isinstance(val, bool):
        raise ValueError(f"{name}_must_be_boolean")
    return val


def _sanitize_filename_slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9_-]+", "_", str(name or "").lower()).strip("_-")
    return (slug[:48] if slug else "device")


def _parse_claims_csv(csv_text: str) -> Dict[str, Any]:
    if not isinstance(csv_text, str):
        raise ValueError("claims_csv_must_be_string")
    if len(csv_text.encode("utf-8", errors="ignore")) > MAX_CLAIMS_CSV_BYTES:
        raise ValueError("claims_csv_too_large")
    stripped = csv_text.strip()
    if not stripped:
        raise ValueError("claims_csv_has_no_rows")
    reader = csv.DictReader(io.StringIO(stripped))
    total_claims = 0
    denied_claims = 0
    total_billed = 0.0
    total_paid = 0.0
    cpt_counts: Dict[str, int] = {}
    payers: Dict[str, int] = {}
    for r in reader:
        if not r:
            continue
        norm = {str(k or "").strip().lower(): str(v or "").strip() for k, v in r.items()}
        total_claims += 1
        cpt = norm.get("cpt_code") or norm.get("cpt") or "61867"
        payer = norm.get("payer") or "Medicare_MAC"
        billed_raw = norm.get("billed_usd") or "0"
        paid_raw = norm.get("paid_usd") or "0"
        billed = _parse_finite_float(billed_raw, "billed_usd", min_val=0.0, max_val=100_000_000.0)
        paid = _parse_finite_float(paid_raw, "paid_usd", min_val=0.0, max_val=100_000_000.0)
        status = (norm.get("status") or "approved").lower()
        total_billed += billed
        total_paid += paid
        cpt_counts[cpt] = cpt_counts.get(cpt, 0) + 1
        payers[payer] = payers.get(payer, 0) + 1
        if "den" in status or "reject" in status:
            denied_claims += 1
    if total_claims == 0:
        raise ValueError("claims_csv_has_no_rows")
    denial_pct = round(100.0 * denied_claims / total_claims, 2)
    realization_pct = round(100.0 * total_paid / max(1.0, total_billed), 2)
    passed = (
        math.isfinite(denial_pct)
        and math.isfinite(total_paid)
        and denial_pct <= 25.0
        and total_paid > 0.0
    )
    return {
        "format": "PAYER_CLAIMS_CSV",
        "claim_count": total_claims,
        "denied_claims": denied_claims,
        "denial_rate_pct": denial_pct,
        "total_billed_usd": round(total_billed, 2),
        "total_paid_usd": round(total_paid, 2),
        "net_realization_pct": realization_pct,
        "cpt_breakdown": cpt_counts,
        "payer_breakdown": payers,
        "passed": passed,
    }


OVER_35_TEXT = "It is also above 35%, a second example limit this prototype uses to flag that insurers may not pay for the device at all."


def _build_pdf_for_run(run: Dict[str, Any]) -> Tuple[bytes, str, str]:
    """Plain-English one-page summary. Uses the same wording as the on-screen result."""
    res = run["result"]
    claims_qc = res.get("claims_audit") or {}
    payer = res.get("payer_coding") or {}
    device = str(payer.get("device_name") or "Neurotech Implant")
    # The multi-country trial check runs on fixed example values, so it does not decide the result.
    passed = bool(claims_qc.get("passed", True)) and bool(payer.get("passed", True))
    if claims_qc:
        # Same heading text as the on-screen result, in the same order of reasons.
        if passed:
            # The PDF verdict line holds 64 characters, so keep it short. The rows below give the detail.
            verdict = "Passed the prototype's example checks"
        elif not claims_qc.get("passed", True):
            verdict = "Hold: denial rate above the 25% example limit" if float(claims_qc.get("total_paid_usd") or 0) > 0 else "Hold: insurers paid nothing"
        else:
            verdict = "Hold: the hospital money check found a problem"
    else:
        verdict = "Passed the prototype's example checks" if passed else "Hold: needs work before sharing"

    # The money check used the made-up defaults (34,000 device price, 42,000 payment) if these match.
    total = float(payer.get("total_hospital_reimb_usd") or 0)
    used_defaults = round(total - float(payer.get("hospital_headroom_usd") or 0)) == 34000 and round(
        total - float(payer.get("cms_ntap_max_addon_usd") or 0)
    ) == 42000
    if passed and used_defaults:
        verdict = "Passed example checks, using example device price and payment"
    # The money row looks only at money issues. High denials (PRIOR_AUTH_BOTTLENECK) are reported with the claims.
    money_issue = any(
        str(v).split(":")[0] in ("UNDERWATER_DRG", "REIMBURSEMENT_VALLEY_OF_DEATH") for v in (payer.get("violations") or [])
    )
    kpis = [
        ("Report title", device),
    ]
    if claims_qc:
        kpis += [
            ("Claims checked", str(claims_qc.get("claim_count", 0))),
            ("Denied", f"{claims_qc.get('denied_claims', 0)} ({claims_qc.get('denial_rate_pct', 0.0)}%)"),
            ("Example limit for denials", "25% or less (prototype choice, not a rule)"),
            ("Billed / paid (US dollars)", f"${claims_qc.get('total_billed_usd', 0):,.0f} / ${claims_qc.get('total_paid_usd', 0):,.0f}"),
            ("Paid as share of billed", f"{claims_qc.get('net_realization_pct', 0.0)}%"),
        ]
    kpis += [
        ("Hospital money check", ("Needs work" if money_issue else "No problems found")
            + (" (example inputs, not yours)" if used_defaults else "")),
        ("Assumed, not checked", "FDA Breakthrough status, permanent CPT code"),
    ]

    issue_text = {
        "REIMBURSEMENT_VALLEY_OF_DEATH": "There is no permanent procedure code and no Medicare fast-track coverage. Insurers may have no clear way to pay.",
        "UNDERWATER_DRG": "The hospital keeps less than $5,000 after buying the device. The $5,000 is an example threshold chosen for this prototype. Hospitals may avoid using it.",
    }
    findings: List[str] = []
    denial_over_limit = bool(claims_qc) and not claims_qc.get("passed", True)
    if denial_over_limit:
        if float(claims_qc.get("total_paid_usd") or 0) > 0:
            over35 = any(str(v).split(":")[0] == "PRIOR_AUTH_BOTTLENECK" for v in (payer.get("violations") or []))
            findings.append(f"{claims_qc.get('denial_rate_pct')}% of claims were denied. That is above the 25% example limit.")
            if over35:
                findings.append(OVER_35_TEXT)
        else:
            findings.append("Insurers paid nothing on these claims.")
    for v in payer.get("violations") or []:
        code = str(v).split(":")[0]
        if code == "PRIOR_AUTH_BOTTLENECK":
            if not denial_over_limit:
                findings.append("More than 35% of claims were denied. " + OVER_35_TEXT)
            continue
        findings.append(issue_text.get(code, str(v)))
    if not findings:
        findings.append("No problems found by the simple rules in this prototype.")
    if used_defaults:
        findings.append(
            "The hospital money check used the made-up example device price ($34,000) and payment ($42,000), not yours."
        )
    if claims_qc:
        findings.append("Any claim with a blank or missing status was counted as approved. If your file had some, the denial rate may be too low.")
    findings.append("Ask a certified medical coder to confirm the codes before any real use.")

    pdf = build_branded_pdf(
        title=f"Prototype - not for real billing decisions: {device}",
        subtitle="NeuroReimburse claims check summary. Simple example rules on your data. Not cleared by the FDA.",
        verdict=verdict,
        receipt_sha256=run["receipt_sha256"],
        kpi_rows=kpis,
        findings=findings,
        charter_note=CHARTER,
    )
    return pdf, verdict, device


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])

    if method == "POST" and not isinstance(body, dict):
        return 400, {"ok": False, "error": "json_body_must_be_object"}

    if method == "POST" and path == "/api/reimburse/model":
        try:
            device = str(body.get("device_name") or "VenoLink Stent-16").strip()[:120] or "VenoLink Stent-16"
            asp = _parse_finite_float(
                body.get("device_asp_usd"),
                "device_asp_usd",
                default=34000.0,
                strict_positive=True,
                max_val=10_000_000.0,
            )
            drg = _parse_finite_float(
                body.get("ms_drg_base_payment_usd"),
                "ms_drg_base_payment_usd",
                default=42000.0,
                min_val=0.0,
                max_val=10_000_000.0,
            )
            denial_rate = _parse_finite_float(
                body.get("prior_auth_denial_rate_pct"),
                "prior_auth_denial_rate_pct",
                default=18.0,
                min_val=0.0,
                max_val=100.0,
            )
            breakthrough = _parse_strict_bool(
                body.get("fda_breakthrough_designated"),
                "fda_breakthrough_designated",
                default=True,
            )
            cpt_cat_i = _parse_strict_bool(
                body.get("existing_cpt_category_i"),
                "existing_cpt_category_i",
                default=True,
            )
            regions = _parse_strict_int(
                body.get("regions_included"),
                "regions_included",
                default=4,
                min_val=1,
                max_val=50,
            )
        except ValueError as exc:
            return 400, {"ok": False, "error": f"invalid_input: {exc}"}

        payer = model_payer_coding_and_lcd(
            device_name=device,
            fda_breakthrough_designated=breakthrough,
            existing_cpt_category_i=cpt_cat_i,
            device_asp_usd=asp,
            ms_drg_base_payment_usd=drg,
            prior_auth_denial_rate_pct=denial_rate,
        )
        global_harm = audit_global_multiregion_trial(
            trial_name=f"{device} Global Access Protocol",
            regions_included=regions,
        )
        market_access_ready = bool(payer["passed"] and global_harm["passed"])
        proj = store.create_project(tid, actor, device, "market-access", "CMS NTAP / TCET / Global", 16)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroreimburse_payer_model",
            body,
            {"passed": market_access_ready, "market_access_ready": market_access_ready, "payer_coding": payer, "global_harmonization": global_harm},
        )
        store.record_usage(tid, actor, "reimbursement_model", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "market_access_ready": market_access_ready,
            "payer_coding": payer,
            "global_harmonization": global_harm,
        }

    if method == "POST" and path == "/api/reimburse/upload-claims":
        fname = str(body.get("filename") or "payer_claims_batch.csv").strip()[:120] or "payer_claims_batch.csv"
        device = str(body.get("device_name") or Path(fname).stem).strip()[:120] or "Unnamed device"
        raw_csv = body.get("claims_csv")
        if not isinstance(raw_csv, str) or not raw_csv.strip():
            return 400, {"ok": False, "error": "provide_claims_csv"}
        try:
            asp = _parse_finite_float(
                body.get("device_asp_usd"),
                "device_asp_usd",
                default=34000.0,
                strict_positive=True,
                max_val=10_000_000.0,
            )
            drg = _parse_finite_float(
                body.get("ms_drg_base_payment_usd"),
                "ms_drg_base_payment_usd",
                default=42000.0,
                min_val=0.0,
                max_val=10_000_000.0,
            )
        except ValueError as exc:
            return 400, {"ok": False, "error": f"invalid_input: {exc}"}
        try:
            claims_audit = _parse_claims_csv(raw_csv)
        except Exception as exc:
            return 400, {"ok": False, "error": f"claims_parse_failed: {exc}"}

        payer = model_payer_coding_and_lcd(
            device_name=device,
            fda_breakthrough_designated=True,
            existing_cpt_category_i=True,
            device_asp_usd=asp,
            ms_drg_base_payment_usd=drg,
            prior_auth_denial_rate_pct=float(claims_audit["denial_rate_pct"]),
        )
        global_harm = audit_global_multiregion_trial(trial_name=f"{device} Global Access Protocol", regions_included=4)
        market_access_ready = bool(claims_audit["passed"] and payer["passed"] and global_harm["passed"])
        proj = store.create_project(tid, actor, device, "claims-batch-upload", "Uploaded Payer Claims Audit", 16)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroreimburse_claims_upload",
            {"filename": fname, "claims": claims_audit["claim_count"]},
            {"passed": market_access_ready, "market_access_ready": market_access_ready, "claims_audit": claims_audit, "payer_coding": payer, "global_harmonization": global_harm},
        )
        store.record_usage(tid, actor, "reimbursement_upload", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "market_access_ready": market_access_ready,
            "claims_audit": claims_audit,
            "payer_coding": payer,
            "global_harmonization": global_harm,
        }

    if method == "GET" and path == "/api/reimburse/export.pdf":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_reimbursement_runs_to_export"}
        pdf, _verdict, device = _build_pdf_for_run(run)
        fname = f"neuroreimburse_{_sanitize_filename_slug(device)}_report.pdf"
        return 200, {"_binary": pdf, "_content_type": "application/pdf", "_filename": fname}

    if method == "GET" and path == "/api/reimburse/export.zip":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_reimbursement_runs_to_export"}
        pdf, verdict, device = _build_pdf_for_run(run)
        zbytes = build_signed_dossier_zip(
            product_slug="neuroreimburse-pro",
            title=f"Prototype - not for real billing decisions: NeuroReimburse report for {device}",
            verdict=verdict,
            receipt_sha256=run["receipt_sha256"],
            audit_payload=run["result"],
            pdf_bytes=pdf,
            charter_note=CHARTER,
        )
        fname = f"neuroreimburse_{_sanitize_filename_slug(device)}_report.zip"
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8309, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neuroreimburse-pro",
        product_name="NeuroReimburse & Payer OS",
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
    p = int(os.environ.get("PORT", "8309"))
    srv = build_server(port=p)
    print(f"NeuroReimburse & Payer OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
