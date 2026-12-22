"""Standalone Product #10: NeuroEthics & Neurorights Shield — EU AI Act Annex III, Policy JSON Upload, Neurorights & Explant Escrow SaaS."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_explant_decomm import plan_explant_and_eol_escrow
from packages.bci_neurorights_gov import audit_neurorights_and_ai_act
from packages.bci_storage import SQLiteProjectStore
from products._report_export import build_branded_pdf, build_signed_dossier_zip
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "ethics_pro",
        "name": "Compliance Pro",
        "price_usd_mo": 599,
        "seats": 8,
        "features": [
            "Real Neurorights & EU AI Act Policy JSON Upload",
            "Colorado HB24-1058, CA SB 1223 & Explant Escrow",
            "Branded PDF 1.4 & SHA-256 Signed DPO ZIP Exports",
        ],
    },
    {
        "id": "ethics_enterprise",
        "name": "Global Governance Enterprise",
        "price_usd_mo": 2199,
        "seats": 40,
        "features": [
            "Multi-Product IRB & DPO Governance Dossiers",
            "Dedicated PostgreSQL RLS & Audit Exports",
            "SHA-256 Signed Neurorights Compliance Receipts",
        ],
    },
]

CHARTER = "Untested prototype. A fixed checklist on the numbers given, using our own limits. Not legal advice. A lawyer, DPO and ethics board must still review."

# Number fields a policy file must contain: (field, plain name, min, max, whole number only)
_NUMBER_FIELDS = (
    ("human_override_kill_switch_ms", "the stop time", 0.0, 60000.0, False),
    ("patient_data_deletion_sla_hours", "the deletion time", 0.0, 8760.0, True),
    ("implanted_patients", "the number of patients", 0.0, 1_000_000.0, True),
    ("escrow_reserve_usd", "the amount set aside", 0.0, 1e13, False),
)
_BOOL_FIELDS = ("neural_data_sale_prohibited", "explicit_biometric_consent")
_UNCHECKED = ("whether raw brain signals stay on the device, whether the device is blocked from guessing moods without consent, "
              "and technical documents. Also not checked: a saved copy of the device software "
              "if the company closes, safe shutdown when the device is retired, and how many years of patient support are paid for")


def _parse_policy_json(raw: Any) -> Dict[str, Any]:
    """Strict parse: every number must be present and in range; yes/no fields must be real JSON true/false.

    Errors are short codes ("missing_number:<field>", "not_true_false:<field>", ...) that the UI turns into plain words.
    """
    doc = json.loads(raw) if isinstance(raw, str) else raw
    if not isinstance(doc, dict):
        raise ValueError("policy_json_must_be_object")
    flags: Dict[str, bool] = {}
    for key in _BOOL_FIELDS:
        val = doc.get(key, False)
        if not isinstance(val, bool):
            raise ValueError(f"not_true_false:{key}")
        flags[key] = val
    nums: Dict[str, float] = {}
    for key, _plain, lo, hi, whole in _NUMBER_FIELDS:
        if key not in doc or doc[key] is None:
            raise ValueError(f"missing_number:{key}")
        val = doc[key]
        if isinstance(val, bool) or not isinstance(val, (int, float)) or val != val or val in (float("inf"), float("-inf")):
            raise ValueError(f"not_a_number:{key}")
        if whole and float(val) != int(val):
            raise ValueError(f"not_whole_number:{key}")
        if val < lo or val > hi:
            raise ValueError(f"out_of_range:{key}")
        nums[key] = float(val)
    name = doc.get("product_name", "")
    if not isinstance(name, str) or not name.strip():
        name = "Unnamed product"
    no_sale = flags["neural_data_sale_prohibited"]
    consent = flags["explicit_biometric_consent"]
    kill_ms = nums["human_override_kill_switch_ms"]
    del_hrs = int(nums["patient_data_deletion_sla_hours"])
    patients = int(nums["implanted_patients"])
    escrow = nums["escrow_reserve_usd"]
    passed = no_sale and consent and kill_ms <= 100.0 and del_hrs <= 72
    return {
        "format": "NEURORIGHTS_POLICY_JSON",
        "product_name": name.strip()[:120],
        "neural_data_sale_prohibited": no_sale,
        "explicit_biometric_consent": consent,
        "human_override_kill_switch_ms": kill_ms,
        "patient_data_deletion_sla_hours": del_hrs,
        "implanted_patients": patients,
        "escrow_reserve_usd": escrow,
        "passed": passed,
    }


def _plain_checks(run_result: Dict[str, Any]) -> List[Tuple[str, str, bool, str]]:
    """The same rows the screen shows: (short label, your value, passed, fix)."""
    pol = run_result.get("policy_audit") or {}
    nr = run_result.get("neurorights_ai_act") or {}
    exp = run_result.get("explant_escrow") or {}
    ctr = nr.get("controls") or {}
    viol = [str(v) for v in (nr.get("violations") or [])]
    kill = pol.get("human_override_kill_switch_ms", ctr.get("human_override_kill_switch_ms"))
    dele = pol.get("patient_data_deletion_sla_hours", ctr.get("patient_data_deletion_sla_hours"))
    rows: List[Tuple[str, str, bool, str]] = []
    if pol:
        ns = bool(pol.get("neural_data_sale_prohibited"))
        co = bool(pol.get("explicit_biometric_consent"))
        rows.append(("Promise never to sell raw brain data", "Yes" if ns else "No", ns, "Add a clear promise that raw brain data is never sold."))
        rows.append(("Clear written consent (opt-in)", "Yes" if co else "No", co, "Add a written opt-in consent step for brain data."))
    else:
        co = not any(v.startswith("CO_HB24_1058") for v in viol)
        rows.append(("Clear written consent (opt-in)", "Yes" if co else "No", co, "Add a written opt-in consent step for brain data."))
    try:
        kill_ok = float(kill) <= 100.0
        kill_txt = f"{float(kill):g} ms"
    except (TypeError, ValueError):
        kill_ok = not any(v.startswith("EU_AI_ACT_ART14") for v in viol)
        kill_txt = "not given"
    rows.append(("Stop time (pass: 100 ms or less)", kill_txt, kill_ok, "Bring the stop time down to 100 ms or less."))
    del_ok = not any(v.startswith("DATA_ERASURE") for v in viol)
    rows.append(("Deletion time (pass: 72 hours or less)", f"{dele} hours", del_ok, "Shorten the deletion promise to 72 hours or less."))
    need = float(exp.get("required_escrow_usd") or 0)
    have = float(exp.get("escrow_reserve_usd") or 0)
    # Compare the amounts directly, so a fund that is a little short never reads as a pass.
    # Pass or fail on the amounts alone. With 0 patients the shared package still raises an
    # "underfunded" flag (it divides by at least $1), which would be a false failure.
    ex_ok = have >= need
    if need <= 0:
        rows.append(("Removal fund", "No patients yet, so no removal fund is needed", True, ""))
    else:
        rows.append((f"Removal fund (needed: ${need:,.0f})", f"${have:,.0f}", ex_ok, f"Add ${max(0.0, need - have):,.0f} to the removal fund."))
    return rows


def _only_false_fund_flag(run_result: Dict[str, Any]) -> bool:
    """True when the only failure is the package's underfunded flag on a fund that is in fact big enough."""
    pol = run_result.get("policy_audit") or {}
    nr = run_result.get("neurorights_ai_act") or {}
    exp = run_result.get("explant_escrow") or {}
    if pol and not pol.get("passed", True):
        return False
    if not nr.get("passed", False):
        return False
    other = [v for v in (exp.get("violations") or []) if not str(v).startswith("UNDERFUNDED")]
    need = float(exp.get("required_escrow_usd") or 0)
    have = float(exp.get("escrow_reserve_usd") or 0)
    return not other and have >= need


def _build_pdf_for_run(run: Dict[str, Any]) -> Tuple[bytes, str, str]:
    res = run["result"]
    pol = res.get("policy_audit") or {}
    nr = res.get("neurorights_ai_act") or {}
    product = str(pol.get("product_name") or nr.get("product_name") or "Neurotech device")
    rows = _plain_checks(res)
    n_fail = sum(1 for r in rows if not r[2])
    passed = (bool(run["passed"]) or _only_false_fund_flag(res)) and n_fail == 0
    if passed:
        verdict = f"Passes the {len(rows)} checks this prototype can run"
    else:
        verdict = f"Needs work: {max(n_fail, 1)} of {len(rows)} checks failed"

    kpis = [("Product", product)]
    for label, value, ok, _fix in rows:
        kpis.append((label, f"{value} - {'pass' if ok else 'FAIL'}"))
    findings: List[str] = []
    if passed:
        findings.append("Passes the checks this prototype can run. Not legal approval.")
    else:
        for label, value, ok, fix in rows:
            if not ok:
                findings.append(f"Failed: {label}. Yours: {value}. Fix: {fix}")
        findings.append("Not legal approval. Change the policy and run the check again.")
    findings.append(f"Not checked, so not known: {_UNCHECKED}.")
    findings.append("The SHA-256 code below helps you spot changes, if you keep a copy of it.")

    pdf = build_branded_pdf(
        title=f"Neuroethics Shield (prototype) report: {product}",
        subtitle="Our own checklist on brain-data privacy and patient-care promises. Not legal advice or legal approval.",
        verdict=verdict,
        receipt_sha256=run["receipt_sha256"],
        kpi_rows=kpis,
        findings=findings,
        charter_note=CHARTER,
    )
    return pdf, verdict, product


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])

    if method == "POST" and path == "/api/ethics/audit":
        product = str(body.get("product_name", "VoxStream Speech BCI"))
        patients = int(body.get("implanted_patients", 40))
        escrow_usd = float(body.get("escrow_reserve_usd", 2_400_000.0))

        neurorights = audit_neurorights_and_ai_act(
            product_name=product,
            human_override_kill_switch_ms=float(body.get("human_override_kill_switch_ms", 45.0)),
            patient_data_deletion_sla_hours=int(body.get("patient_data_deletion_sla_hours", 24)),
        )
        explant = plan_explant_and_eol_escrow(
            device_name=product,
            implanted_patients=patients,
            escrow_reserve_usd=escrow_usd,
        )
        governance_compliant = bool(neurorights["passed"] and explant["passed"])
        proj = store.create_project(tid, actor, product, "neurorights-gov", "EU AI Act / Neurorights / EOL", patients)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroethics_shield_audit",
            body,
            {"passed": governance_compliant, "governance_compliant": governance_compliant, "neurorights_ai_act": neurorights, "explant_escrow": explant},
        )
        store.record_usage(tid, actor, "neurorights_audit", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "governance_compliant": governance_compliant,
            "neurorights_ai_act": neurorights,
            "explant_escrow": explant,
        }

    if method == "POST" and path == "/api/ethics/upload-policy":
        fname = str(body.get("filename") or "neurorights_policy.json")
        if body.get("policy_json") is None:
            return 400, {"ok": False, "error": "provide_policy_json"}
        try:
            pol = _parse_policy_json(body["policy_json"])
        except Exception as exc:
            return 400, {"ok": False, "error": f"policy_parse_failed: {exc}"}

        neurorights = audit_neurorights_and_ai_act(
            product_name=pol["product_name"],
            human_override_kill_switch_ms=pol["human_override_kill_switch_ms"],
            patient_data_deletion_sla_hours=pol["patient_data_deletion_sla_hours"],
        )
        explant = plan_explant_and_eol_escrow(
            device_name=pol["product_name"],
            implanted_patients=pol["implanted_patients"],
            escrow_reserve_usd=pol["escrow_reserve_usd"],
        )
        governance_compliant = bool(pol["passed"] and neurorights["passed"] and explant["passed"])
        proj = store.create_project(tid, actor, pol["product_name"], "neurorights-upload", "Uploaded Governance Policy", pol["implanted_patients"])
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroethics_policy_upload",
            {"filename": fname, "product": pol["product_name"]},
            {"passed": governance_compliant, "governance_compliant": governance_compliant, "policy_audit": pol, "neurorights_ai_act": neurorights, "explant_escrow": explant},
        )
        store.record_usage(tid, actor, "neurorights_upload", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "governance_compliant": governance_compliant,
            "policy_audit": pol,
            "neurorights_ai_act": neurorights,
            "explant_escrow": explant,
        }

    if method == "GET" and path == "/api/ethics/export.pdf":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_ethics_runs_to_export"}
        pdf, _verdict, product = _build_pdf_for_run(run)
        fname = f"neuroethics_{product.lower().replace(' ', '_')}_dpo_report.pdf"
        return 200, {"_binary": pdf, "_content_type": "application/pdf", "_filename": fname}

    if method == "GET" and path == "/api/ethics/export.zip":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_ethics_runs_to_export"}
        pdf, verdict, product = _build_pdf_for_run(run)
        zbytes = build_signed_dossier_zip(
            product_slug="neuroethics-shield",
            title=f"NeuroEthics & Neurorights Shield Dossier — {product}",
            verdict=verdict,
            receipt_sha256=run["receipt_sha256"],
            audit_payload=run["result"],
            pdf_bytes=pdf,
            charter_note=CHARTER + " The audit_result.json file contains internal labels, such as COMPLIANT, that assume unchecked topics pass and use a looser stop-time limit. Ignore them and rely on the PDF.",
        )
        fname = f"neuroethics_{product.lower().replace(' ', '_')}_dossier.zip"
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8310, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neuroethics-shield",
        product_name="NeuroEthics & Neurorights Shield",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8310"))
    srv = build_server(port=p)
    print(f"NeuroEthics & Neurorights Shield live on http://127.0.0.1:{p}/")
    srv.serve_forever()
