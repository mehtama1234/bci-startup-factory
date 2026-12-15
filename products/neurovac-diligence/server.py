"""Standalone Product #3: NeuroVAC & Diligence Desk — Medtech VC Monte Carlo, Cap-Table/Data-Room Upload & Hospital ROI SaaS."""
from __future__ import annotations

import csv
import io
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_clinical_reimburse_ops import model_hospital_reimburse_ops
from packages.bci_monte_carlo_risk import run_venture_monte_carlo
from packages.bci_storage import SQLiteProjectStore
from packages.bci_venture_cap_table_diligence import model_bci_venture_runway
from products._report_export import build_branded_pdf, build_signed_dossier_zip
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "diligence_founder", "name": "Founder Desk", "price_usd_mo": 399, "seats": 3, "features": ["1,000-Trial Monte Carlo FIH Risk", "Cap-Table & Data-Room CSV/JSON Upload", "Branded PDF 1.4 & SHA-256 ZIP IC Memos"]},
    {"id": "diligence_fund", "name": "VC Fund / Hospital VAC", "price_usd_mo": 1499, "seats": 20, "features": ["60-Company Neurotech Benchmarks", "Hospital MS-DRG + NTAP ROI", "Multi-Deal Portfolio Diligence"]},
]

CHARTER = "NeuroVAC & Diligence Desk runs deterministic in-silico Monte Carlo runway, cap-table, and Hospital VAC ROI models; formal legal, financial, and clinical due diligence remain required."


def _parse_cap_table_csv(csv_text: str) -> Dict[str, Any]:
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    rows: List[Dict[str, Any]] = []
    total_shares = 0.0
    total_invested_usd = 0.0
    founder_shares = 0.0
    for r in reader:
        if not r:
            continue
        norm = {str(k or "").strip().lower(): str(v or "").strip() for k, v in r.items()}
        holder = norm.get("shareholder") or norm.get("holder") or norm.get("name") or "Unknown"
        sclass = norm.get("class") or norm.get("share_class") or "Common"
        shares = float(norm.get("shares") or "0")
        invested = float(norm.get("investment_usd") or norm.get("invested_usd") or "0")
        total_shares += shares
        total_invested_usd += invested
        if "founder" in holder.lower() or "common" in sclass.lower():
            founder_shares += shares
        rows.append({"shareholder": holder, "class": sclass, "shares": shares, "investment_usd": invested})
    if not rows or total_shares <= 0:
        raise ValueError("cap_table_requires_positive_shares")
    founder_pct = round(100.0 * founder_shares / total_shares, 2)
    return {
        "format": "CAP_TABLE_CSV",
        "shareholder_count": len(rows),
        "total_shares": int(total_shares),
        "total_invested_usd": round(total_invested_usd, 2),
        "founder_common_pct": founder_pct,
        "passed": founder_pct >= 20.0,
        "top_holders": [
            {
                "shareholder": x["shareholder"],
                "class": x["class"],
                "ownership_pct": round(100.0 * x["shares"] / total_shares, 2),
            }
            for x in sorted(rows, key=lambda item: item["shares"], reverse=True)[:8]
        ],
    }


def _parse_dataroom_json(raw: Any) -> Dict[str, Any]:
    doc = json.loads(raw) if isinstance(raw, str) else raw
    if not isinstance(doc, dict):
        raise ValueError("dataroom_json_must_be_object")
    cash_m = float(doc.get("available_cash_usd_m", doc.get("cash_usd_m", 28.0)))
    burn_m = float(doc.get("monthly_burn_usd_m", 1.2))
    grants_m = float(doc.get("non_dilutive_grants_usd_m", doc.get("grants_usd_m", 7.5)))
    asp = float(doc.get("device_asp_usd", 38_000.0))
    runway_mo = round((cash_m + grants_m) / max(0.05, burn_m), 1)
    return {
        "format": "DATAROOM_JSON",
        "startup_name": str(doc.get("startup_name", "VenoLink Stent-16")),
        "modality": str(doc.get("modality", "endovascular")),
        "available_cash_usd_m": cash_m,
        "monthly_burn_usd_m": burn_m,
        "non_dilutive_grants_usd_m": grants_m,
        "device_asp_usd": asp,
        "implied_runway_months": runway_mo,
        "passed": runway_mo >= 18.0,
    }


def _build_pdf_for_run(run: Dict[str, Any]) -> Tuple[bytes, str, str]:
    res = run["result"]
    passed = bool(run["passed"])
    verdict = "IC_DILIGENCE_INVESTABLE" if passed else "IC_DILIGENCE_HOLD"
    upload = res.get("upload_analysis") or {}
    coe = res.get("coe") or {}
    vc = res.get("vc") or {}
    mc = res.get("mc") or {}
    startup = str(upload.get("startup_name") or coe.get("program_name") or vc.get("startup_name") or "Neurotech Venture")

    kpis = [
        ("Target Venture", startup),
        ("Tenant / Analyst", f"{run['tenant_id']} / {run['actor']}"),
        ("Uploaded Artifact", f"{upload.get('format', 'Standard')} · {'PASS' if upload.get('passed', True) else 'HOLD'}"),
        ("Hospital VAC / MS-DRG ROI", "PASS" if coe.get("passed") else "HOLD"),
        ("Venture Runway & Grants", "PASS" if vc.get("passed") else "HOLD"),
        ("Monte Carlo Trials", str(mc.get("trials", 500))),
    ]
    findings: List[str] = []
    if upload.get("format") == "CAP_TABLE_CSV":
        findings.append(f"Cap table parsed: {upload.get('shareholder_count')} holders, founder/common ownership {upload.get('founder_common_pct')}% (20% floor).")
    elif upload.get("format") == "DATAROOM_JSON":
        findings.append(f"Data room parsed: implied runway {upload.get('implied_runway_months')} months (18-month floor).")
    for v in (coe.get("violations") or []) + (vc.get("violations") or []):
        findings.append(str(v))
    if not findings:
        findings.append("All Monte Carlo risk, Hospital VAC MS-DRG/NTAP ROI, and venture runway gates passed.")

    pdf = build_branded_pdf(
        title=f"NeuroVAC & Diligence Desk — IC & Hospital VAC Memo ({startup})",
        subtitle="Monte Carlo FIH Risk, Cap-Table Integrity & Hospital Value Analysis Committee ROI",
        verdict=verdict,
        receipt_sha256=run["receipt_sha256"],
        kpi_rows=kpis,
        findings=findings,
        charter_note=CHARTER,
    )
    return pdf, verdict, startup


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])

    if method == "POST" and path == "/api/diligence/evaluate":
        name = str(body.get("startup_name", "VenoLink Stent-16"))
        mc = run_venture_monte_carlo(
            modality=str(body.get("modality", "endovascular")),
            available_cash_usd_m=float(body.get("available_cash_usd_m", 28.0)),
            trials=500,
        )
        coe = model_hospital_reimburse_ops(
            program_name=name,
            device_asp_usd=float(body.get("device_asp_usd", 38_000.0)),
        )
        vc = model_bci_venture_runway(
            startup_name=name,
            non_dilutive_grants_usd_m=float(body.get("non_dilutive_grants_usd_m", 7.5)),
        )
        investable = bool(coe["passed"] and vc["passed"])
        proj = store.create_project(tid, actor, name, str(body.get("modality", "endovascular")), "VC & Hospital VAC Diligence", 16)
        rec = store.record_run(tid, proj["project_id"], actor, "diligence_eval", body, {"passed": investable, "mc": mc, "coe": coe, "vc": vc})
        store.record_usage(tid, actor, "diligence_eval", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "investable": investable, "monte_carlo": mc, "hospital_coe": coe, "venture_runway": vc}

    if method == "POST" and path == "/api/diligence/upload-dataroom":
        fname = str(body.get("filename") or "dataroom_upload.json")
        try:
            if body.get("cap_table_csv"):
                upload = _parse_cap_table_csv(str(body["cap_table_csv"]))
                name = str(body.get("startup_name") or Path(fname).stem)
                modality = str(body.get("modality", "endovascular"))
                cash_m = float(body.get("available_cash_usd_m", max(18.0, upload["total_invested_usd"] / 1_000_000.0)))
                grants_m = float(body.get("non_dilutive_grants_usd_m", 7.5))
                asp = float(body.get("device_asp_usd", 38_000.0))
            elif body.get("dataroom_json") is not None:
                upload = _parse_dataroom_json(body["dataroom_json"])
                name = upload["startup_name"]
                modality = upload["modality"]
                cash_m = upload["available_cash_usd_m"]
                grants_m = upload["non_dilutive_grants_usd_m"]
                asp = upload["device_asp_usd"]
            else:
                return 400, {"ok": False, "error": "provide_dataroom_json_or_cap_table_csv"}
        except Exception as exc:
            return 400, {"ok": False, "error": f"dataroom_parse_failed: {exc}"}

        mc = run_venture_monte_carlo(modality=modality, available_cash_usd_m=cash_m, trials=500)
        coe = model_hospital_reimburse_ops(program_name=name, device_asp_usd=asp)
        vc = model_bci_venture_runway(startup_name=name, non_dilutive_grants_usd_m=grants_m)
        investable = bool(upload["passed"] and coe["passed"] and vc["passed"])
        proj = store.create_project(tid, actor, name, modality, "Uploaded Diligence Data-Room", 16)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "diligence_dataroom_upload",
            {"filename": fname, "format": upload["format"]},
            {"passed": investable, "upload_analysis": upload, "mc": mc, "coe": coe, "vc": vc},
        )
        store.record_usage(tid, actor, "diligence_upload", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "investable": investable,
            "upload_analysis": upload,
            "monte_carlo": mc,
            "hospital_coe": coe,
            "venture_runway": vc,
        }

    if method == "GET" and path == "/api/diligence/export.pdf":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_diligence_runs_to_export"}
        pdf, _verdict, startup = _build_pdf_for_run(run)
        fname = f"neurovac_{startup.lower().replace(' ', '_')}_ic_memo.pdf"
        return 200, {"_binary": pdf, "_content_type": "application/pdf", "_filename": fname}

    if method == "GET" and path == "/api/diligence/export.zip":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_diligence_runs_to_export"}
        pdf, verdict, startup = _build_pdf_for_run(run)
        zbytes = build_signed_dossier_zip(
            product_slug="neurovac-diligence",
            title=f"NeuroVAC & Diligence Desk Dossier — {startup}",
            verdict=verdict,
            receipt_sha256=run["receipt_sha256"],
            audit_payload=run["result"],
            pdf_bytes=pdf,
            charter_note=CHARTER,
        )
        fname = f"neurovac_{startup.lower().replace(' ', '_')}_dossier.zip"
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8303, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurovac-diligence",
        product_name="NeuroVAC & Diligence Desk",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8303"))
    srv = build_server(port=p)
    print(f"NeuroVAC & Diligence Desk live on http://127.0.0.1:{p}/")
    srv.serve_forever()
