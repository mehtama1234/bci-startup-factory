"""Standalone Product #3: NeuroVAC & Diligence Desk — Medtech VC Monte Carlo, Cap-Table/Data-Room Upload & Hospital ROI SaaS."""
from __future__ import annotations

import csv
import io
import json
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

from packages.bci_clinical_reimburse_ops import model_hospital_reimburse_ops
from packages.bci_monte_carlo_risk import run_venture_monte_carlo
from packages.bci_storage import SQLiteProjectStore
from packages.bci_venture_cap_table_diligence import model_bci_venture_runway
from products._report_export import build_branded_pdf, build_signed_dossier_zip
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "diligence_founder", "name": "Founder Desk", "price_usd_mo": 399, "seats": 3, "features": ["Example price, not live: payment is not built yet", "Cap table (CSV) and cash summary checks", "Simulation of cash to a first study in people (500 trials, example model)", "PDF memo and ZIP bundle"]},
    {"id": "diligence_fund", "name": "Fund or hospital team", "price_usd_mo": 1499, "seats": 20, "features": ["Example price, not live: payment is not built yet", "Hospital cost and payment check (fixed example payment values)", "Many deals in one place (planned, not built yet)", "Comparison with other startups (not built yet)"]},
]

CHARTER = "Prototype, example models, not advice. Uses fixed example numbers, not real hospital or market data. Full legal, financial and clinical review is still needed."


MAX_UPLOAD_BYTES = 2_000_000
MAX_CAP_TABLE_ROWS = 5_000
CAP_TABLE_FOUNDER_MIN_PCT = 20.0
DATAROOM_RUNWAY_MIN_MONTHS = 18.0


def _safe_filename_slug(name: str) -> str:
    """Return a header-safe ASCII filename slug (prevents CRLF/quote/path injection)."""
    slug = re.sub(r"[^a-z0-9_-]+", "_", str(name or "").lower()).strip("_")[:64]
    return slug or "startup"


def _parse_finite_float(
    val: Any,
    field: str,
    *,
    min_val: float | None = None,
    max_val: float | None = None,
    strictly_positive: bool = False,
) -> float:
    if isinstance(val, bool) or val is None or isinstance(val, (dict, list, tuple, set)):
        raise ValueError(f"{field}_must_be_number")
    try:
        num = float(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field}_must_be_number") from exc
    if not math.isfinite(num):
        raise ValueError(f"{field}_must_be_finite")
    if strictly_positive and num <= 0.0:
        raise ValueError(f"{field}_must_be_positive")
    if min_val is not None and num < min_val:
        raise ValueError(f"{field}_below_minimum")
    if max_val is not None and num > max_val:
        raise ValueError(f"{field}_above_maximum")
    return num


def _parse_string(
    val: Any,
    field: str,
    *,
    default: str | None = None,
    max_len: int = 120,
    allow_empty: bool = False,
) -> str:
    if val is None:
        if default is not None:
            return default
        if allow_empty:
            return ""
        raise ValueError(f"{field}_required")
    if isinstance(val, (bool, dict, list, tuple, set)):
        raise ValueError(f"{field}_must_be_string")
    s = str(val).strip()
    if not s:
        if default is not None:
            return default
        if not allow_empty:
            raise ValueError(f"{field}_required")
    if len(s) > max_len:
        raise ValueError(f"{field}_too_long")
    return s


def _compute_investable(upload_passed: Any, coe: Dict[str, Any], vc: Dict[str, Any]) -> bool:
    """Fail-closed gate aggregator: every gate must explicitly pass with finite metrics."""
    if upload_passed is not True:
        return False
    if not isinstance(coe, dict) or coe.get("passed") is not True:
        return False
    if not isinstance(vc, dict) or vc.get("passed") is not True:
        return False
    ec = coe.get("economics") or {}
    cm = vc.get("capital_model") or {}
    for v in (
        ec.get("hospital_margin_per_case_usd"),
        ec.get("coe_breakeven_cases_per_yr"),
        ec.get("manufacturer_gross_margin_pct"),
        cm.get("runway_months"),
        cm.get("milestone_buffer_months"),
        cm.get("non_dilutive_share_pct"),
    ):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):
            return False
    return True


def _parse_cap_table_csv(csv_text: str) -> Dict[str, Any]:
    if not isinstance(csv_text, str):
        raise ValueError("cap_table_csv_must_be_string")
    if len(csv_text) > MAX_UPLOAD_BYTES:
        raise ValueError("cap_table_csv_too_large")
    stripped = csv_text.strip()
    if not stripped:
        raise ValueError("cap_table_requires_positive_shares")
    reader = csv.DictReader(io.StringIO(stripped))
    if not reader.fieldnames:
        raise ValueError("cap_table_missing_header")
    lower_headers = {str(h or "").strip().lower() for h in reader.fieldnames}
    if "shares" not in lower_headers:
        raise ValueError("cap_table_missing_shares_column")
    rows: List[Dict[str, Any]] = []
    total_shares = 0.0
    total_invested_usd = 0.0
    founder_shares = 0.0
    for r in reader:
        if not r:
            continue
        if len(rows) >= MAX_CAP_TABLE_ROWS:
            raise ValueError("cap_table_too_many_rows")
        norm = {str(k or "").strip().lower(): str(v or "").strip() for k, v in r.items()}
        holder = norm.get("shareholder") or norm.get("holder") or norm.get("name") or "Unknown"
        sclass = norm.get("class") or norm.get("share_class") or "Common"
        shares = _parse_finite_float(norm.get("shares") or "0", "shares", min_val=0.0, max_val=1e15)
        invested = _parse_finite_float(
            norm.get("investment_usd") or norm.get("invested_usd") or "0",
            "investment_usd",
            min_val=0.0,
            max_val=1e15,
        )
        total_shares += shares
        total_invested_usd += invested
        if "founder" in holder.lower() or "common" in sclass.lower():
            founder_shares += shares
        rows.append({"shareholder": holder, "class": sclass, "shares": shares, "investment_usd": invested})
    if not rows or not math.isfinite(total_shares) or total_shares <= 0:
        raise ValueError("cap_table_requires_positive_shares")
    founder_pct = round(100.0 * founder_shares / total_shares, 2)
    return {
        "format": "CAP_TABLE_CSV",
        "shareholder_count": len(rows),
        "total_shares": int(total_shares),
        "total_invested_usd": round(total_invested_usd, 2),
        "founder_common_pct": founder_pct,
        "passed": bool(math.isfinite(founder_pct) and founder_pct >= CAP_TABLE_FOUNDER_MIN_PCT),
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
    if isinstance(raw, str):
        if len(raw) > MAX_UPLOAD_BYTES:
            raise ValueError("dataroom_json_too_large")
        doc = json.loads(raw)
    else:
        doc = raw
    if not isinstance(doc, dict):
        raise ValueError("dataroom_json_must_be_object")
    cash_raw = doc["available_cash_usd_m"] if "available_cash_usd_m" in doc else doc.get("cash_usd_m", 28.0)
    burn_raw = doc.get("monthly_burn_usd_m", 1.2)
    grants_raw = doc["non_dilutive_grants_usd_m"] if "non_dilutive_grants_usd_m" in doc else doc.get("grants_usd_m", 7.5)
    asp_raw = doc.get("device_asp_usd", 38_000.0)

    cash_m = _parse_finite_float(cash_raw, "available_cash_usd_m", strictly_positive=True, max_val=1_000_000.0)
    burn_m = _parse_finite_float(burn_raw, "monthly_burn_usd_m", strictly_positive=True, max_val=100_000.0)
    grants_m = _parse_finite_float(grants_raw, "non_dilutive_grants_usd_m", min_val=0.0, max_val=1_000_000.0)
    asp = _parse_finite_float(asp_raw, "device_asp_usd", strictly_positive=True, max_val=100_000_000.0)
    startup_name = _parse_string(doc.get("startup_name"), "startup_name", default="VenoLink Stent-16", max_len=120)
    modality = _parse_string(doc.get("modality"), "modality", default="endovascular", max_len=64)

    runway_mo = round((cash_m + grants_m) / max(0.05, burn_m), 1)
    return {
        "format": "DATAROOM_JSON",
        "startup_name": startup_name,
        "modality": modality,
        "available_cash_usd_m": cash_m,
        "monthly_burn_usd_m": burn_m,
        "non_dilutive_grants_usd_m": grants_m,
        "device_asp_usd": asp,
        "implied_runway_months": runway_mo,
        "passed": bool(math.isfinite(runway_mo) and runway_mo >= DATAROOM_RUNWAY_MIN_MONTHS),
    }


_PLAIN_ISSUES = [
    ("HOSPITAL_UNDERWATER", "With the example hospital payment and costs, hospitals would lose money on each case, so a hospital buying committee would likely say no. Next: test a lower device price."),
    ("COE_BREAKEVEN_HIGH", "A hospital would need too many cases a year to cover its set-up cost. Next: test a lower device price."),
    ("PRIOR_AUTH_SLA_BREACH", "Insurer approval would take longer than the 14-day target (based on example insurer figures, not this startup's)."),
    ("APPEAL_OVERTURN_LOW", "Too few insurer refusals would be overturned on appeal (based on example insurer figures, not this startup's)."),
    ("MFG_MARGIN_LOW", "The startup keeps less than 65% of the device price after example making costs. Next: test a higher price or ask about costs."),
    ("GRANT_LEVERAGE_LOW", "Grants are under 20% of cash plus grants. Next: ask about public grant plans."),
    ("RUNWAY_SHORT", "Cash may run out before FDA permission to start a first study in people, with less than 3 months to spare. Next: ask about the next raise."),
    ("FOUNDER_DILUTION_SEVERE", "Founders would own under 40% after the next funding round. This is a fixed guess, not taken from the cap table."),
    ("BURN_MULTIPLE_HIGH", "Spending is high for the progress made (example assumption)."),
]


def _plain_issue(code: Any) -> str:
    s = str(code)
    for key, text in _PLAIN_ISSUES:
        if s.startswith(key):
            return text
    return s


def _build_pdf_for_run(run: Dict[str, Any]) -> Tuple[bytes, str, str]:
    res = run["result"]
    passed = bool(run["passed"])
    verdict = "Worth a closer look (not advice)" if passed else "Hold: issues to ask about"
    upload = res.get("upload_analysis") or {}
    coe = res.get("coe") or {}
    vc = res.get("vc") or {}
    mc = res.get("mc") or {}
    startup = str(upload.get("startup_name") or coe.get("program_name") or vc.get("startup_name") or "Brain-device startup")

    def _ok(flag: Any) -> str:
        return "Passes" if flag else "Hold"

    fmt = upload.get("format")
    file_label = {"CAP_TABLE_CSV": "Cap table (who owns shares)", "DATAROOM_JSON": "Cash summary"}.get(str(fmt), "Typed-in numbers")
    kpis = [
        ("Startup checked", startup),
        ("Workspace", "Shared demo workspace" if str(run["tenant_id"]) == "vac_demo" else str(run["actor"])),
        (file_label, _ok(upload.get("passed", True))),
        ("Hospital money check (example values)", _ok(coe.get("passed"))),
        ("Will the cash last to a first human study (FDA go-ahead)?", _ok(vc.get("passed"))),
        ("Possible futures tried (context only)", str(mc.get("trials", 500))),
    ]
    findings: List[str] = []
    if fmt == "CAP_TABLE_CSV":
        findings.append(f"Cap table: {upload.get('shareholder_count')} holders. Founders and ordinary (common) shareholders own {upload.get('founder_common_pct')}%. We look for at least 20%.")
    elif fmt == "DATAROOM_JSON":
        findings.append(f"Cash summary: cash plus grants last about {upload.get('implied_runway_months')} months. We look for at least 18.")
    for v in (coe.get("violations") or []) + (vc.get("violations") or []):
        findings.append(_plain_issue(v))
    if len(findings) <= 1:
        findings.append("No problems found in the file, hospital or runway checks. These use fixed example models. Next: full legal, financial and clinical review.")

    pdf = build_branded_pdf(
        title=f"First-pass check: {startup}",
        subtitle="Prototype · example models · not advice. NeuroVAC Diligence Desk memo.",
        verdict=verdict,
        receipt_sha256=run["receipt_sha256"],
        kpi_rows=kpis,
        findings=findings,
        charter_note=CHARTER,
    )
    return pdf, verdict, startup


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])

    if method == "POST" and not isinstance(body, dict):
        return 400, {"ok": False, "error": "request_body_must_be_json_object"}

    if method == "POST" and path == "/api/diligence/evaluate":
        try:
            name = _parse_string(body.get("startup_name"), "startup_name", default="VenoLink Stent-16", max_len=120)
            modality = _parse_string(body.get("modality"), "modality", default="endovascular", max_len=64)
            cash_m = _parse_finite_float(
                body.get("available_cash_usd_m", 28.0),
                "available_cash_usd_m",
                strictly_positive=True,
                max_val=1_000_000.0,
            )
            asp = _parse_finite_float(
                body.get("device_asp_usd", 38_000.0),
                "device_asp_usd",
                strictly_positive=True,
                max_val=100_000_000.0,
            )
            grants_m = _parse_finite_float(
                body.get("non_dilutive_grants_usd_m", 7.5),
                "non_dilutive_grants_usd_m",
                min_val=0.0,
                max_val=1_000_000.0,
            )
            burn_m = _parse_finite_float(
                body.get("monthly_burn_usd_m", 0.95),
                "monthly_burn_usd_m",
                strictly_positive=True,
                max_val=100_000.0,
            )
        except ValueError as exc:
            return 400, {"ok": False, "error": f"invalid_diligence_input: {exc}"}

        mc = run_venture_monte_carlo(
            modality=modality,
            available_cash_usd_m=cash_m,
            trials=500,
        )
        coe = model_hospital_reimburse_ops(
            program_name=name,
            device_asp_usd=asp,
        )
        vc = model_bci_venture_runway(
            startup_name=name,
            equity_raised_usd_m=cash_m,
            non_dilutive_grants_usd_m=grants_m,
            monthly_net_burn_usd_m=burn_m,
        )
        investable = _compute_investable(True, coe, vc)
        proj = store.create_project(tid, actor, name, modality, "VC & Hospital VAC Diligence", 16)
        rec = store.record_run(tid, proj["project_id"], actor, "diligence_eval", body, {"passed": investable, "mc": mc, "coe": coe, "vc": vc})
        store.record_usage(tid, actor, "diligence_eval", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "investable": investable, "monte_carlo": mc, "hospital_coe": coe, "venture_runway": vc}

    if method == "POST" and path == "/api/diligence/upload-dataroom":
        try:
            fname = _parse_string(body.get("filename"), "filename", default="dataroom_upload.json", max_len=200)
            has_csv = "cap_table_csv" in body and body["cap_table_csv"] is not None and body["cap_table_csv"] != ""
            has_json = "dataroom_json" in body and body["dataroom_json"] is not None
            if has_csv:
                upload = _parse_cap_table_csv(body["cap_table_csv"])
                name = _parse_string(body.get("startup_name"), "startup_name", default=Path(fname).stem or "Startup", max_len=120)
                modality = _parse_string(body.get("modality"), "modality", default="endovascular", max_len=64)
                default_cash = max(18.0, upload["total_invested_usd"] / 1_000_000.0)
                cash_m = _parse_finite_float(
                    body.get("available_cash_usd_m", default_cash),
                    "available_cash_usd_m",
                    strictly_positive=True,
                    max_val=1_000_000.0,
                )
                grants_m = _parse_finite_float(
                    body.get("non_dilutive_grants_usd_m", 7.5),
                    "non_dilutive_grants_usd_m",
                    min_val=0.0,
                    max_val=1_000_000.0,
                )
                asp = _parse_finite_float(
                    body.get("device_asp_usd", 38_000.0),
                    "device_asp_usd",
                    strictly_positive=True,
                    max_val=100_000_000.0,
                )
                burn_m = 0.95  # fixed example spending; the cap-table mode has no spending field
            elif has_json:
                upload = _parse_dataroom_json(body["dataroom_json"])
                name = upload["startup_name"]
                modality = upload["modality"]
                cash_m = upload["available_cash_usd_m"]
                grants_m = upload["non_dilutive_grants_usd_m"]
                asp = upload["device_asp_usd"]
                burn_m = upload["monthly_burn_usd_m"]
            else:
                return 400, {"ok": False, "error": "provide_dataroom_json_or_cap_table_csv"}
        except Exception as exc:
            return 400, {"ok": False, "error": f"dataroom_parse_failed: {exc}"}

        mc = run_venture_monte_carlo(modality=modality, available_cash_usd_m=cash_m, trials=500)
        coe = model_hospital_reimburse_ops(program_name=name, device_asp_usd=asp)
        # Runway uses the user's own cash and monthly spending, so it matches the file card.
        vc = model_bci_venture_runway(
            startup_name=name,
            equity_raised_usd_m=cash_m,
            non_dilutive_grants_usd_m=grants_m,
            monthly_net_burn_usd_m=burn_m,
        )
        investable = _compute_investable(upload["passed"], coe, vc)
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
        fname = f"neurovac_{_safe_filename_slug(startup)}_ic_memo.pdf"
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
        fname = f"neurovac_{_safe_filename_slug(startup)}_dossier.zip"
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8303, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurovac-diligence",
        product_name="NeuroVAC & Diligence Desk",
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
    p = int(os.environ.get("PORT", "8303"))
    srv = build_server(port=p)
    print(f"NeuroVAC & Diligence Desk live on http://127.0.0.1:{p}/")
    srv.serve_forever()
