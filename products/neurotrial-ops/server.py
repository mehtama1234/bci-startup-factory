"""Standalone Product #5: NeuroTrial Ops — Multi-Center BCI Enrollment, Cohort CSV Upload, CT.gov PRS & FDA 522 RWE SaaS."""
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
            "Real Multi-Center Screening Cohort CSV Upload",
            "ClinicalTrials.gov PRS & FDAAA 801 Pack",
            "Branded PDF 1.4 & SHA-256 Signed DSMB ZIP Exports",
        ],
    },
    {
        "id": "trialops_enterprise",
        "name": "Multi-Center Enterprise",
        "price_usd_mo": 2999,
        "seats": 50,
        "features": [
            "Unlimited Pivotal IDE & FDA 522 PAS Registries",
            "Dedicated PostgreSQL RLS & DSMB Exports",
            "21 CFR Part 11 Signed Audit Receipts",
        ],
    },
]

CHARTER = "NeuroTrial Ops runs deterministic in-silico multi-center screening, CT.gov PRS, and FDA Section 522 RWE audits; IRB approval, DSMB charter sign-off, and FDA IDE clearance remain required."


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


def _build_pdf_for_run(run: Dict[str, Any]) -> Tuple[bytes, str, str]:
    res = run["result"]
    passed = bool(run["passed"])
    verdict = "TRIAL_OPS_READY" if passed else "TRIAL_OPS_HOLD"
    cohort = res.get("cohort_qc") or {}
    enroll = res.get("enrollment") or {}
    ctgov = res.get("ctgov_prs") or {}
    rwe = res.get("rwe_522") or {}
    trial_name = str(enroll.get("trial_name") or ctgov.get("study_title") or "Pivotal IDE Trial")

    kpis = [
        ("Clinical Study", trial_name),
        ("Tenant / Ops Lead", f"{run['tenant_id']} / {run['actor']}"),
        ("Cohort Screening QC", f"{cohort.get('eligible_subjects', 0)}/{cohort.get('screened_subjects', 0)} eligible ({cohort.get('screen_fail_rate_pct', 0.0)}% fail)" if cohort else "Standard Multi-Center Model"),
        ("Enrollment LPI Forecast", "PASS" if enroll.get("passed") else "HOLD"),
        ("CT.gov PRS / FDAAA 801", "PASS" if ctgov.get("passed") else "HOLD"),
        ("FDA Section 522 RWE", "PASS" if rwe.get("passed") else "HOLD"),
    ]
    findings: List[str] = []
    if cohort and not cohort.get("passed", True):
        findings.append(f"Cohort screen-fail rate ({cohort.get('screen_fail_rate_pct')}%) exceeded 45% threshold or zero eligible subjects.")
    for v in (enroll.get("violations") or []) + (ctgov.get("violations") or []) + (rwe.get("violations") or []):
        findings.append(str(v))
    if not findings:
        findings.append("All multi-center cohort screening, LPI enrollment, CT.gov PRS, and FDA 522 RWE checks passed.")

    pdf = build_branded_pdf(
        title=f"NeuroTrial Ops — Pivotal IDE & RWE Readiness Report ({trial_name})",
        subtitle="Multi-Center Screening Cohort QC, ClinicalTrials.gov PRS & FDA 522 Registry Audit",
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
        trial_name = str(body.get("trial_name", "VenoLink Pivotal IDE"))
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
            title=f"NeuroTrial Ops Dossier — {trial_name}",
            verdict=verdict,
            receipt_sha256=run["receipt_sha256"],
            audit_payload=run["result"],
            pdf_bytes=pdf,
            charter_note=CHARTER,
        )
        fname = f"neurotrial_{trial_name.lower().replace(' ', '_')}_dossier.zip"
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
