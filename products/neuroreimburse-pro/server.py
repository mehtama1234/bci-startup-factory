"""Standalone Product #9: NeuroReimburse & Payer OS — CMS CPT/NTAP/TCET Coding, Payer Claims CSV Upload & Global Market Access SaaS."""
from __future__ import annotations

import csv
import io
import os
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


def _parse_claims_csv(csv_text: str) -> Dict[str, Any]:
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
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
        billed = float(norm.get("billed_usd") or "0")
        paid = float(norm.get("paid_usd") or "0")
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
        "passed": denial_pct <= 25.0 and total_paid > 0,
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

    if method == "POST" and path == "/api/reimburse/model":
        device = str(body.get("device_name", "VenoLink Stent-16"))
        asp = float(body.get("device_asp_usd", 34000.0))
        drg = float(body.get("ms_drg_base_payment_usd", 42000.0))

        payer = model_payer_coding_and_lcd(
            device_name=device,
            fda_breakthrough_designated=bool(body.get("fda_breakthrough_designated", True)),
            existing_cpt_category_i=bool(body.get("existing_cpt_category_i", True)),
            device_asp_usd=asp,
            ms_drg_base_payment_usd=drg,
            prior_auth_denial_rate_pct=float(body.get("prior_auth_denial_rate_pct", 18.0)),
        )
        global_harm = audit_global_multiregion_trial(
            trial_name=f"{device} Global Access Protocol",
            regions_included=int(body.get("regions_included", 4)),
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
        fname = str(body.get("filename") or "payer_claims_batch.csv")
        device = str(body.get("device_name") or Path(fname).stem)
        if not body.get("claims_csv"):
            return 400, {"ok": False, "error": "provide_claims_csv"}
        try:
            claims_audit = _parse_claims_csv(str(body["claims_csv"]))
        except Exception as exc:
            return 400, {"ok": False, "error": f"claims_parse_failed: {exc}"}

        payer = model_payer_coding_and_lcd(
            device_name=device,
            fda_breakthrough_designated=True,
            existing_cpt_category_i=True,
            device_asp_usd=float(body.get("device_asp_usd", 34000.0)),
            ms_drg_base_payment_usd=float(body.get("ms_drg_base_payment_usd", 42000.0)),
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
        fname = f"neuroreimburse_{device.lower().replace(' ', '_')}_report.pdf"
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
        fname = f"neuroreimburse_{device.lower().replace(' ', '_')}_report.zip"
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8309, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neuroreimburse-pro",
        product_name="NeuroReimburse & Payer OS",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8309"))
    srv = build_server(port=p)
    print(f"NeuroReimburse & Payer OS live on http://127.0.0.1:{p}/")
    srv.serve_forever()
