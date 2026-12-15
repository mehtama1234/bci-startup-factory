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

CHARTER = "NeuroEthics & Neurorights Shield runs deterministic in-silico EU AI Act Annex III, neurorights privacy, and explant escrow audits; formal legal counsel, DPO sign-off, and IRB review remain required."


def _parse_policy_json(raw: Any) -> Dict[str, Any]:
    doc = json.loads(raw) if isinstance(raw, str) else raw
    if not isinstance(doc, dict):
        raise ValueError("policy_json_must_be_object")
    no_sale = bool(doc.get("neural_data_sale_prohibited", False))
    consent = bool(doc.get("explicit_biometric_consent", False))
    kill_ms = float(doc.get("human_override_kill_switch_ms", 45.0))
    del_hrs = int(doc.get("patient_data_deletion_sla_hours", 24))
    patients = int(doc.get("implanted_patients", 40))
    escrow = float(doc.get("escrow_reserve_usd", 2_400_000.0))
    passed = no_sale and consent and kill_ms <= 100.0 and del_hrs <= 72
    return {
        "format": "NEURORIGHTS_POLICY_JSON",
        "product_name": str(doc.get("product_name", "VoxStream Speech BCI")),
        "neural_data_sale_prohibited": no_sale,
        "explicit_biometric_consent": consent,
        "human_override_kill_switch_ms": kill_ms,
        "patient_data_deletion_sla_hours": del_hrs,
        "implanted_patients": patients,
        "escrow_reserve_usd": escrow,
        "passed": passed,
    }


def _build_pdf_for_run(run: Dict[str, Any]) -> Tuple[bytes, str, str]:
    res = run["result"]
    passed = bool(run["passed"])
    verdict = "NEURORIGHTS_GOVERNANCE_PASS" if passed else "NEURORIGHTS_COMPLIANCE_HOLD"
    pol = res.get("policy_audit") or {}
    nr = res.get("neurorights_ai_act") or {}
    exp = res.get("explant_escrow") or {}
    product = str(pol.get("product_name") or nr.get("product_name") or "Neurotech Device")

    kpis = [
        ("Governed Product", product),
        ("Tenant / DPO", f"{run['tenant_id']} / {run['actor']}"),
        ("Policy JSON Upload", f"No-Sale={pol.get('neural_data_sale_prohibited')} · Consent={pol.get('explicit_biometric_consent')} · Kill={pol.get('human_override_kill_switch_ms')} ms" if pol else "Standard Policy Profile"),
        ("EU AI Act & Neurorights", "PASS" if nr.get("passed") else "HOLD"),
        ("Explant & EOL Escrow", "PASS" if exp.get("passed") else "HOLD"),
    ]
    findings: List[str] = []
    if pol and not pol.get("passed", True):
        findings.append("Uploaded neurorights policy failed mandatory neural-data-sale prohibition, biometric consent, or kill-switch/deletion SLA.")
    for v in (nr.get("violations") or []) + (exp.get("violations") or []):
        findings.append(str(v))
    if not findings:
        findings.append("All EU AI Act Annex III, Colorado HB24-1058 / CA SB 1223 neurorights, and explant escrow checks passed.")

    pdf = build_branded_pdf(
        title=f"NeuroEthics & Neurorights Shield — DPO Governance Report ({product})",
        subtitle="EU AI Act Annex III, Neural Privacy Statutes & Patient Explant Escrow Audit",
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
            charter_note=CHARTER,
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
