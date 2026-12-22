"""Standalone Product #5: NeuroTrial Ops prototype. Screening list check, enrollment forecast, registry listing and after-sale follow-up models."""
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


def _parse_cohort_csv(csv_text: str) -> Dict[str, Any]:
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    screened = 0
    eligible = 0
    sites: Dict[str, int] = {}
    arms: Dict[str, int] = {}
    for r in reader:
        if not r:
            continue
        norm = {str(k or "").strip().lower(): str(v or "").strip() for k, v in r.items()}
        screened += 1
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

    if method == "POST" and path == "/api/trial/orchestrate":
        trial_name = str(body.get("trial_name", "Example trial (made-up)"))
        target_n = int(body.get("target_enrollment", 40))
        sites = int(body.get("clinical_sites", 8))
        target_lpi = int(body.get("target_lpi_months", 18))

        enrollment = simulate_multicenter_enrollment(
            trial_name=trial_name,
            target_enrollment=target_n,
            clinical_sites=sites,
            target_lpi_months=target_lpi,
        )
        ctgov = generate_ctgov_prs_pack(
            study_title=f"{trial_name} Study",
            days_from_fpi_to_registration=int(body.get("days_from_fpi_to_registration", 7)),
            lay_summary_fk_grade=float(body.get("lay_summary_fk_grade", 7.8)),
        )
        rwe = audit_postapproval_rwe_registry(
            registry_name=f"{trial_name} FDA 522 Registry",
            enrolled_commercial_patients=int(body.get("enrolled_commercial_patients", 240)),
            followup_retention_5yr_pct=float(body.get("followup_retention_5yr_pct", 89.5)),
            explant_free_survival_5yr_pct=float(body.get("explant_free_survival_5yr_pct", 94.2)),
        )
        trial_ready = bool(enrollment["passed"] and ctgov["passed"] and rwe["passed"])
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
        fname = str(body.get("filename") or "screening_cohort.csv")
        trial_name = str(body.get("trial_name") or Path(fname).stem)
        if not body.get("cohort_csv"):
            return 400, {"ok": False, "error": "provide_cohort_csv"}
        try:
            cohort = _parse_cohort_csv(str(body["cohort_csv"]))
        except Exception as exc:
            return 400, {"ok": False, "error": f"cohort_parse_failed: {exc}"}

        sites = max(6, int(cohort["active_sites"]))
        target_n = max(20, int(cohort["eligible_subjects"]))
        enrollment = simulate_multicenter_enrollment(trial_name=trial_name, target_enrollment=target_n, clinical_sites=sites, target_lpi_months=18)
        ctgov = generate_ctgov_prs_pack(study_title=f"{trial_name} Study", days_from_fpi_to_registration=7, lay_summary_fk_grade=7.8)
        rwe = audit_postapproval_rwe_registry(registry_name=f"{trial_name} FDA 522 Registry", enrolled_commercial_patients=240, followup_retention_5yr_pct=89.5, explant_free_survival_5yr_pct=94.2)
        trial_ready = bool(cohort["passed"] and enrollment["passed"] and ctgov["passed"] and rwe["passed"])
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
        fname = f"neurotrial_{trial_name.lower().replace(' ', '_')}_readiness.pdf"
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
        fname = f"neurotrial_{trial_name.lower().replace(' ', '_')}_report_and_data.zip"
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8305, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurotrial-ops",
        product_name="NeuroTrial Ops",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8305"))
    srv = build_server(port=p)
    print(f"NeuroTrial Ops live on http://127.0.0.1:{p}/")
    srv.serve_forever()
