"""Standalone Product #5: NeuroTrial Ops prototype. Screening list check, enrollment forecast, registry listing and after-sale follow-up models."""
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

from packages.bci_clinical_trials_gov_export import generate_ctgov_prs_pack
from packages.bci_site_enrollment_ops import simulate_multicenter_enrollment
from packages.bci_storage import SQLiteProjectStore
from packages.bci_surgical_registry_rwe import audit_postapproval_rwe_registry
from products._report_export import build_branded_pdf, build_signed_dossier_zip
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "trialops_pro",
        "name": "Trial Ops Pro",
        "price_usd_mo": 799,
        "seats": 10,
        "features": [
            "Example price, not live. Payments are not built yet.",
            "Screening list check from a CSV file (prototype)",
            "Trial registry listing check (prototype model)",
            "PDF report and ZIP of report plus raw data (not a signed or official record)",
        ],
    },
    {
        "id": "trialops_enterprise",
        "name": "Multi-Center Enterprise",
        "price_usd_mo": 2999,
        "seats": 50,
        "features": [
            "Example price, not live. Payments are not built yet.",
            "Everything in Pro",
            "Private database per customer: planned, not built yet",
            "Signed audit records: planned, not built yet",
        ],
    },
]

CHARTER = "Prototype. Computer model only, not checked against real trials. This is not an approval. Ethics board (IRB), safety board (DSMB) and FDA device trial (IDE) approvals are still needed."


MAX_COHORT_CSV_BYTES = 2 * 1024 * 1024
MAX_COHORT_ROWS = 25000
_CTRL_CHARS_RE = re.compile(r"[\r\n\x00]")


def _safe_export_slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9_-]+", "_", str(name or "").lower()).strip("_-")[:60]
    return slug or "trial"


def _parse_str_field(
    body: Dict[str, Any],
    key: str,
    default: str,
    *,
    min_len: int = 1,
    max_len: int = 200,
) -> str:
    if key not in body:
        return default
    raw = body[key]
    if not isinstance(raw, str):
        raise ValueError(f"invalid_{key}")
    if _CTRL_CHARS_RE.search(raw):
        raise ValueError(f"invalid_{key}_control_chars")
    val = raw.strip()
    if len(val) < min_len or len(val) > max_len:
        raise ValueError(f"invalid_{key}_length")
    return val


def _parse_int_field(
    body: Dict[str, Any],
    key: str,
    default: int,
    *,
    lo: int,
    hi: int,
) -> int:
    if key not in body:
        return default
    raw = body[key]
    if isinstance(raw, bool) or raw is None or isinstance(raw, (list, dict)):
        raise ValueError(f"invalid_{key}")
    if isinstance(raw, int):
        val = raw
    elif isinstance(raw, float):
        if not math.isfinite(raw) or not raw.is_integer():
            raise ValueError(f"invalid_{key}")
        val = int(raw)
    elif isinstance(raw, str):
        s = raw.strip()
        if not s:
            raise ValueError(f"invalid_{key}")
        try:
            f = float(s)
        except ValueError as exc:
            raise ValueError(f"invalid_{key}") from exc
        if not math.isfinite(f) or not f.is_integer():
            raise ValueError(f"invalid_{key}")
        val = int(f)
    else:
        raise ValueError(f"invalid_{key}")
    if val < lo or val > hi:
        raise ValueError(f"invalid_{key}_range")
    return val


def _parse_float_field(
    body: Dict[str, Any],
    key: str,
    default: float,
    *,
    lo: float,
    hi: float,
) -> float:
    if key not in body:
        return default
    raw = body[key]
    if isinstance(raw, bool) or raw is None or isinstance(raw, (list, dict)):
        raise ValueError(f"invalid_{key}")
    if isinstance(raw, (int, float)):
        val = float(raw)
    elif isinstance(raw, str):
        s = raw.strip()
        if not s:
            raise ValueError(f"invalid_{key}")
        try:
            val = float(s)
        except ValueError as exc:
            raise ValueError(f"invalid_{key}") from exc
    else:
        raise ValueError(f"invalid_{key}")
    if not math.isfinite(val):
        raise ValueError(f"invalid_{key}_nonfinite")
    if val < lo or val > hi:
        raise ValueError(f"invalid_{key}_range")
    return val


def _parse_cohort_csv(csv_text: str) -> Dict[str, Any]:
    if not isinstance(csv_text, str):
        raise ValueError("cohort_csv_must_be_string")
    if "\x00" in csv_text:
        raise ValueError("cohort_csv_contains_nul")
    if len(csv_text.encode("utf-8")) > MAX_COHORT_CSV_BYTES:
        raise ValueError("cohort_csv_too_large")
    cleaned = csv_text.lstrip("\ufeff").strip()
    if not cleaned:
        raise ValueError("cohort_csv_has_no_rows")
    reader = csv.DictReader(io.StringIO(cleaned))
    screened = 0
    eligible = 0
    sites: Dict[str, int] = {}
    arms: Dict[str, int] = {}
    for r in reader:
        if not r:
            continue
        norm = {str(k or "").strip().lower(): str(v or "").strip() for k, v in r.items()}
        screened += 1
        if screened > MAX_COHORT_ROWS:
            raise ValueError("cohort_csv_too_many_rows")
        site = norm.get("site_id") or norm.get("site") or "SITE-01"
        arm = norm.get("arm") or norm.get("implant_arm") or "Active"
        elig_raw = norm.get("eligible") or norm.get("included") or "true"
        is_elig = elig_raw.lower() in {"1", "true", "yes", "y", "pass", "eligible"}
        if is_elig:
            eligible += 1
            sites[site] = sites.get(site, 0) + 1
            arms[arm] = arms.get(arm, 0) + 1
    if screened == 0:
        raise ValueError("cohort_csv_has_no_rows")
    screen_fail_pct = round(100.0 * (screened - eligible) / screened, 2)
    return {
        "format": "CLINICAL_COHORT_CSV",
        "screened_subjects": screened,
        "eligible_subjects": eligible,
        "screen_fail_rate_pct": screen_fail_pct,
        "active_sites": len(sites),
        "site_counts": sites,
        "arm_counts": arms,
        "passed": eligible > 0 and screen_fail_pct <= 45.0,
    }


def evaluate_trial_orchestration(body: Dict[str, Any]) -> Dict[str, Any]:
    """Validate inputs and evaluate enrollment, ClinicalTrials.gov PRS, and FDA 522 RWE gates."""
    if not isinstance(body, dict):
        raise ValueError("body_must_be_json_object")
    trial_name = _parse_str_field(body, "trial_name", "Example trial (made-up)", min_len=1, max_len=200)
    target_n = _parse_int_field(body, "target_enrollment", 40, lo=5, hi=500)
    sites = _parse_int_field(body, "clinical_sites", 8, lo=1, hi=60)
    target_lpi = _parse_int_field(body, "target_lpi_months", 18, lo=1, hi=48)
    days_fpi = _parse_int_field(body, "days_from_fpi_to_registration", 7, lo=0, hi=365)
    lay_fk = _parse_float_field(body, "lay_summary_fk_grade", 7.8, lo=1.0, hi=20.0)
    comm_patients = _parse_int_field(body, "enrolled_commercial_patients", 240, lo=0, hi=100000)
    ret_5yr = _parse_float_field(body, "followup_retention_5yr_pct", 89.5, lo=0.0, hi=100.0)
    exp_5yr = _parse_float_field(body, "explant_free_survival_5yr_pct", 94.2, lo=0.0, hi=100.0)

    enrollment = simulate_multicenter_enrollment(
        trial_name=trial_name,
        target_enrollment=target_n,
        clinical_sites=sites,
        target_lpi_months=target_lpi,
    )
    ctgov = generate_ctgov_prs_pack(
        study_title=f"{trial_name} Study",
        days_from_fpi_to_registration=days_fpi,
        lay_summary_fk_grade=lay_fk,
    )
    rwe = audit_postapproval_rwe_registry(
        registry_name=f"{trial_name} FDA 522 Registry",
        enrolled_commercial_patients=comm_patients,
        followup_retention_5yr_pct=ret_5yr,
        explant_free_survival_5yr_pct=exp_5yr,
    )
    trial_ready = bool(enrollment["passed"] and ctgov["passed"] and rwe["passed"])
    return {
        "trial_name": trial_name,
        "clinical_sites": sites,
        "trial_ready": trial_ready,
        "enrollment": enrollment,
        "ctgov_prs": ctgov,
        "rwe_522": rwe,
    }


def evaluate_cohort_upload(body: Dict[str, Any]) -> Dict[str, Any]:
    """Validate uploaded CSV screening cohort and evaluate all trial readiness gates."""
    if not isinstance(body, dict):
        raise ValueError("body_must_be_json_object")
    fname = _parse_str_field(body, "filename", "screening_cohort.csv", min_len=1, max_len=200)
    default_trial = Path(fname).stem or "Example trial"
    if "trial_name" in body and body["trial_name"] not in (None, ""):
        trial_name = _parse_str_field(body, "trial_name", default_trial, min_len=1, max_len=200)
    else:
        trial_name = default_trial[:200]
    raw_csv = body.get("cohort_csv")
    if raw_csv is None or (isinstance(raw_csv, str) and not raw_csv.strip()):
        raise ValueError("provide_cohort_csv")
    if not isinstance(raw_csv, str):
        raise ValueError("cohort_csv_must_be_string")
    cohort = _parse_cohort_csv(raw_csv)

    sites = max(6, min(60, int(cohort["active_sites"])))
    target_n = max(20, min(500, int(cohort["eligible_subjects"])))
    enrollment = simulate_multicenter_enrollment(
        trial_name=trial_name,
        target_enrollment=target_n,
        clinical_sites=sites,
        target_lpi_months=18,
    )
    ctgov = generate_ctgov_prs_pack(
        study_title=f"{trial_name} Study",
        days_from_fpi_to_registration=7,
        lay_summary_fk_grade=7.8,
    )
    rwe = audit_postapproval_rwe_registry(
        registry_name=f"{trial_name} FDA 522 Registry",
        enrolled_commercial_patients=240,
        followup_retention_5yr_pct=89.5,
        explant_free_survival_5yr_pct=94.2,
    )
    trial_ready = bool(cohort["passed"] and enrollment["passed"] and ctgov["passed"] and rwe["passed"])
    return {
        "filename": fname,
        "trial_name": trial_name,
        "clinical_sites": sites,
        "trial_ready": trial_ready,
        "cohort_qc": cohort,
        "enrollment": enrollment,
        "ctgov_prs": ctgov,
        "rwe_522": rwe,
    }


PLAIN_FIXES = {
    "FDAAA_801_LATE_REG": "List the trial on ClinicalTrials.gov within 21 days of the first person joining. US law (FDAAA 801) sets this deadline; source not checked here.",
    "PRS_OUTCOMES_INCOMPLETE": "Write down the main safety and benefit measures, and when each is measured.",
    "DSMB_INDEPENDENCE_FAIL": "Most voting members of the safety board must be independent of the sponsor.",
    "FDAAA_801_LATE_RESULTS": "Plan to post results within 12 months of the end of main data collection. US law (FDAAA 801) sets this; source not checked here.",
    "LAY_SUMMARY_COMPLEX": "Rewrite the plain-language summary so a US grade 9 reader can follow it. Use shorter words and sentences.",
    "PAS_RETENTION_LOW": "Keep at least 85% of patients in follow-up for 5 years. Plan reminders and visit support.",
    "EXPLANT_SURVIVAL_LOW": "Fewer than 90% of implants stay in place after 5 years. Look into why implants are removed.",
    "RWE_SAFETY_SIGNAL": "Serious problems after sale are higher than in the trial. Review them with your safety team.",
    "UDI_TRACEABILITY_GAP": "Link at least 99% of implants to their device ID record (UDI).",
    "PAS_REPORT_OVERDUE": "A follow-up study report is more than 30 days past its due date. Send it to the FDA now.",
}


def _plain_fix(v: Any) -> str:
    code = str(v).split(":")[0]
    return PLAIN_FIXES.get(code, "Review this item with your team: " + code.replace("_", " ").lower() + ".")


def _limits_word(ok: Any) -> str:
    return "Within limits" if ok else "Needs attention"


def _build_pdf_for_run(run: Dict[str, Any]) -> Tuple[bytes, str, str]:
    res = run["result"]
    cohort = res.get("cohort_qc") or {}
    enroll = res.get("enrollment") or {}
    ctgov = res.get("ctgov_prs") or {}
    rwe = res.get("rwe_522") or {}
    trial_name = str(enroll.get("trial_name") or ctgov.get("study_title") or "Example trial")
    # For an uploaded file, checks 3 and 4 run on fixed example answers, so they do not count.
    # The page's built-in example lists send a filename starting with "example_cohort".
    fname = str((run.get("arguments") or {}).get("filename") or "")
    if cohort and fname.startswith("example_cohort"):
        cohort_is_file = False
    else:
        cohort_is_file = bool(cohort)
    if cohort_is_file:
        passed = bool(cohort.get("passed") and enroll.get("passed"))
    else:
        passed = bool(run["passed"])
    verdict = "Within limits (model result, not an approval)" if passed else "Needs attention: a check is outside the limits (model result)"
    example_only = "Example only, not from your file"

    kpis = [
        ("Trial name", trial_name),
        ("Run by", str(run["actor"])),
    ]
    if cohort:
        kpis.append(("1. Screening list", f"{cohort.get('eligible_subjects', 0)} of {cohort.get('screened_subjects', 0)} qualified: {_limits_word(cohort.get('passed'))}"))
    n = 2 if cohort else 1
    kpis += [
        (f"{n}. Enrollment forecast", f"Month {enroll.get('projected_lpi_month', '?')} (target {enroll.get('target_lpi_months', '?')}): {_limits_word(enroll.get('passed'))}"),
        (f"{n + 1}. Trial registry listing", example_only if cohort_is_file else _limits_word(ctgov.get("passed"))),
        (f"{n + 2}. After-sale follow-up study", example_only if cohort_is_file else _limits_word(rwe.get("passed"))),
    ]
    findings: List[str] = []
    if cohort and not cohort.get("passed", True):
        if int(cohort.get("eligible_subjects") or 0) == 0:
            findings.append("Screening list: no one qualified. Check the eligible column uses yes/no or true/false.")
        else:
            findings.append(f"Screening list: {cohort.get('screen_fail_rate_pct')}% did not qualify (limit 45%, a working number we chose). Review your entry rules or how sites pick people to screen.")
    if enroll and not enroll.get("passed", True):
        findings.append(f"Enrollment forecast: {enroll.get('months_slip', 0)} months late. Add hospitals or allow more time.")
    extra = list(ctgov.get("violations") or []) + list(rwe.get("violations") or [])
    if not cohort_is_file:
        for v in extra:
            findings.append(_plain_fix(v))
    if not findings:
        if cohort and not cohort_is_file:
            findings.append("Every check is within the limits this prototype uses. This used made-up example data, so upload your own file for a report worth sharing.")
        else:
            findings.append("Every check is within the limits this prototype uses. Share this report with your trial manager.")
        findings.append("Confirm the 21-day registry listing deadline with your regulatory lead.")
    if cohort_is_file:
        findings.append("Checks 3 and 4 use fixed example answers, not your file, so they are left out of the result.")
    findings.append("This is a model result from a prototype, not a regulatory approval.")

    pdf = build_branded_pdf(
        title=f"NeuroTrial Ops prototype report: {trial_name}",
        subtitle="Screening list, enrollment forecast, registry listing and after-sale follow-up. Model result only.",
        verdict=verdict,
        receipt_sha256=run["receipt_sha256"],
        kpi_rows=kpis,
        findings=findings,
        charter_note=CHARTER,
    )
    return pdf, verdict, trial_name


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])

    if method == "POST" and not isinstance(body, dict):
        return 400, {"ok": False, "error": "body_must_be_json_object"}

    if method == "POST" and path == "/api/trial/orchestrate":
        try:
            ev = evaluate_trial_orchestration(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}
        trial_name = ev["trial_name"]
        sites = ev["clinical_sites"]
        trial_ready = ev["trial_ready"]
        enrollment = ev["enrollment"]
        ctgov = ev["ctgov_prs"]
        rwe = ev["rwe_522"]
        proj = store.create_project(tid, actor, trial_name, "clinical-trial", "Pivotal IDE / FDA 522", sites)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurotrial_full_orchestration",
            body,
            {"passed": trial_ready, "trial_ready": trial_ready, "enrollment": enrollment, "ctgov_prs": ctgov, "rwe_522": rwe},
        )
        store.record_usage(tid, actor, "trialops_orchestration", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "trial_ready": trial_ready,
            "enrollment": enrollment,
            "ctgov_prs": ctgov,
            "rwe_522": rwe,
        }

    if method == "POST" and path == "/api/trial/upload-cohort":
        try:
            ev = evaluate_cohort_upload(body)
        except ValueError as exc:
            err_msg = str(exc)
            if err_msg in ("body_must_be_json_object", "provide_cohort_csv", "cohort_csv_must_be_string", "cohort_csv_too_large"):
                return 400, {"ok": False, "error": err_msg}
            if err_msg.startswith("invalid_"):
                return 400, {"ok": False, "error": err_msg}
            return 400, {"ok": False, "error": f"cohort_parse_failed: {err_msg}"}
        except csv.Error as exc:
            return 400, {"ok": False, "error": f"cohort_parse_failed: {exc}"}

        fname = ev["filename"]
        trial_name = ev["trial_name"]
        sites = ev["clinical_sites"]
        trial_ready = ev["trial_ready"]
        cohort = ev["cohort_qc"]
        enrollment = ev["enrollment"]
        ctgov = ev["ctgov_prs"]
        rwe = ev["rwe_522"]
        proj = store.create_project(tid, actor, trial_name, "clinical-trial-upload", "Uploaded Screening Cohort", sites)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurotrial_cohort_upload",
            {"filename": fname, "screened": cohort["screened_subjects"]},
            {"passed": trial_ready, "trial_ready": trial_ready, "cohort_qc": cohort, "enrollment": enrollment, "ctgov_prs": ctgov, "rwe_522": rwe},
        )
        store.record_usage(tid, actor, "trialops_upload", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "trial_ready": trial_ready,
            "cohort_qc": cohort,
            "enrollment": enrollment,
            "ctgov_prs": ctgov,
            "rwe_522": rwe,
        }

    if method == "GET" and path == "/api/trial/export.pdf":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_trial_runs_to_export"}
        pdf, _verdict, trial_name = _build_pdf_for_run(run)
        fname = f"neurotrial_{_safe_export_slug(trial_name)}_readiness.pdf"
        return 200, {"_binary": pdf, "_content_type": "application/pdf", "_filename": fname}

    if method == "GET" and path == "/api/trial/export.zip":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_trial_runs_to_export"}
        pdf, verdict, trial_name = _build_pdf_for_run(run)
        zbytes = build_signed_dossier_zip(
            product_slug="neurotrial-ops",
            title=f"NeuroTrial Ops report plus raw data (prototype, not a signed or official record): {trial_name}",
            verdict=verdict,
            receipt_sha256=run["receipt_sha256"],
            audit_payload=run["result"],
            pdf_bytes=pdf,
            charter_note=CHARTER,
        )
        fname = f"neurotrial_{_safe_export_slug(trial_name)}_report_and_data.zip"
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8305, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurotrial-ops",
        product_name="NeuroTrial Ops",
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
    p = int(os.environ.get("PORT", "8305"))
    srv = build_server(port=p)
    print(f"NeuroTrial Ops live on http://127.0.0.1:{p}/")
    srv.serve_forever()
