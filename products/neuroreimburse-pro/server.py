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
            "Real CPT/ICD-10 Payer Claims Batch CSV Upload",
            "CMS CPT Cat I/III, NTAP & TCET Reimbursement Modeler",
            "Branded PDF 1.4 & SHA-256 Signed Payer ZIP Dossiers",
        ],
    },
    {
        "id": "reimburse_enterprise",
        "name": "Payer Enterprise",
        "price_usd_mo": 2999,
        "seats": 40,
        "features": [
            "Multi-Region Commercial Launch Packs",
            "Dedicated PostgreSQL RLS & Payer Dossier Exports",
            "SHA-256 Signed Health-Economics Audit Trail",
        ],
    },
]

CHARTER = "NeuroReimburse & Payer OS runs deterministic in-silico CPT/ICD-10 claims batch audits, CMS NTAP/TCET modeling, and global harmonization checks; certified medical coding and payer contract verification remain required."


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


def _build_pdf_for_run(run: Dict[str, Any]) -> Tuple[bytes, str, str]:
    res = run["result"]
    passed = bool(run["passed"])
    verdict = "MARKET_ACCESS_READY" if passed else "MARKET_ACCESS_HOLD"
    claims_qc = res.get("claims_audit") or {}
    payer = res.get("payer_coding") or {}
    global_harm = res.get("global_harmonization") or {}
    device = str(payer.get("device_name") or "Neurotech Implant")

    kpis = [
        ("Device / Therapy", device),
        ("Tenant / Access Lead", f"{run['tenant_id']} / {run['actor']}"),
        ("Claims Batch Audit", f"{claims_qc.get('claim_count', 0)} claims · {claims_qc.get('denial_rate_pct', 0.0)}% denial · {claims_qc.get('net_realization_pct', 0.0)}% realization" if claims_qc else "Standard CMS NTAP/TCET Model"),
        ("CMS CPT / LCD / NTAP", "PASS" if payer.get("passed") else "HOLD"),
        ("Global Multi-Region", "PASS" if global_harm.get("passed") else "HOLD"),
    ]
    findings: List[str] = []
    if claims_qc and not claims_qc.get("passed", True):
        findings.append(f"Claims batch denial rate ({claims_qc.get('denial_rate_pct')}%) exceeded 25% ceiling or zero paid claims.")
    for v in (payer.get("violations") or []) + (global_harm.get("violations") or []):
        findings.append(str(v))
    if not findings:
        findings.append("All CPT/ICD-10 claims batch audits, CMS NTAP/TCET coding checks, and global harmonization gates passed.")

    pdf = build_branded_pdf(
        title=f"NeuroReimburse & Payer OS — Market Access & Claims Dossier ({device})",
        subtitle="CPT/ICD-10 Claims Audit, CMS NTAP/TCET Modeling & Global Payer Harmonization",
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
        fname = f"neuroreimburse_{device.lower().replace(' ', '_')}_dossier.pdf"
        return 200, {"_binary": pdf, "_content_type": "application/pdf", "_filename": fname}

    if method == "GET" and path == "/api/reimburse/export.zip":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_reimbursement_runs_to_export"}
        pdf, verdict, device = _build_pdf_for_run(run)
        zbytes = build_signed_dossier_zip(
            product_slug="neuroreimburse-pro",
            title=f"NeuroReimburse & Payer OS Dossier — {device}",
            verdict=verdict,
            receipt_sha256=run["receipt_sha256"],
            audit_payload=run["result"],
            pdf_bytes=pdf,
            charter_note=CHARTER,
        )
        fname = f"neuroreimburse_{device.lower().replace(' ', '_')}_dossier.zip"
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
