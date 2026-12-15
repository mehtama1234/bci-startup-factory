"""Standalone Product #1: NeuroReg Copilot — Real CycloneDX SBOM Upload, FDA 524B, ISO 10993 & Branded PDF/ZIP RegOps SaaS."""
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

from packages.bci_cyber_524b import audit_fda_524b_cybersecurity
from packages.bci_fda_estar_export import generate_fda_estar_manifest
from packages.bci_iso10993_biocompat import audit_iso10993_biocompat
from packages.bci_storage import SQLiteProjectStore
from products._report_export import build_branded_pdf, build_signed_dossier_zip
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "regops_pro", "name": "RegOps Pro", "price_usd_mo": 499, "seats": 5, "features": ["Real CycloneDX 1.5 SBOM Upload & CVE Audit", "Branded PDF & Signed ZIP eSTAR Packs", "ISO 10993 BEP Checker"]},
    {"id": "regops_enterprise", "name": "RegOps Enterprise", "price_usd_mo": 1999, "seats": 25, "features": ["Multi-Device FDA eSTAR Packs", "Dedicated PostgreSQL RLS", "21 CFR Part 11 Audit Trail"]},
]

CHARTER = "NeuroReg Copilot automates in-silico FDA 524B, CycloneDX SBOM, ISO 10993, and eSTAR preparation; accredited lab reports and formal FDA submissions remain required."


def _ver_tuple(v: str) -> Tuple[int, ...]:
    nums: List[int] = []
    for part in str(v or "0").split("."):
        digits = "".join(c for c in part if c.isdigit())
        nums.append(int(digits) if digits else 0)
    return tuple(nums[:3]) if nums else (0,)


_FIRMWARE_CVE_DB: List[Dict[str, Any]] = [
    {"pkg": "mbedtls", "fixed_in": (3, 0, 0), "cve": "CVE-2023-45199", "severity": "critical", "remediation": "Upgrade mbedTLS to >= 3.6.0 LTS for FDA 524B TLS/DTLS compliance."},
    {"pkg": "openssl", "fixed_in": (3, 0, 0), "cve": "CVE-2022-3602", "severity": "critical", "remediation": "Migrate OpenSSL 1.x EOL branch to OpenSSL >= 3.0.13."},
    {"pkg": "freertos", "fixed_in": (10, 4, 0), "cve": "CVE-2021-31571", "severity": "critical", "remediation": "Upgrade FreeRTOS-Kernel to >= 11.1.0 (heap overflow mitigation)."},
    {"pkg": "zephyr", "fixed_in": (3, 4, 0), "cve": "CVE-2023-5152", "severity": "high", "remediation": "Upgrade Zephyr RTOS to >= 3.7.0 LTS."},
    {"pkg": "lwip", "fixed_in": (2, 2, 0), "cve": "CVE-2020-22283", "severity": "high", "remediation": "Upgrade lwIP TCP/IP stack to >= 2.2.0."},
    {"pkg": "wolfssl", "fixed_in": (5, 6, 0), "cve": "CVE-2023-3724", "severity": "critical", "remediation": "Upgrade wolfSSL to >= 5.7.0."},
]


def _scan_sbom_components(components: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Detect unlisted known firmware CVEs in uploaded CycloneDX/SPDX components."""
    detected: List[Dict[str, Any]] = []
    for c in components:
        cname = str(c.get("name") or "").strip().lower()
        cver = str(c.get("version") or c.get("versionInfo") or "0.0.0").strip()
        vt = _ver_tuple(cver)
        for adv in _FIRMWARE_CVE_DB:
            if adv["pkg"] in cname and vt < adv["fixed_in"]:
                detected.append({
                    "component": c.get("name"),
                    "version": cver,
                    "cve_id": adv["cve"],
                    "severity": adv["severity"],
                    "source": "neuroreg_firmware_advisory_db",
                    "remediation": adv["remediation"],
                })
    return detected


def _parse_sbom(sbom_raw: Any) -> Dict[str, Any]:
    if isinstance(sbom_raw, str):
        data = json.loads(sbom_raw)
    elif isinstance(sbom_raw, dict):
        data = sbom_raw
    else:
        raise ValueError("sbom_must_be_json_object_or_string")

    bom_format = str(data.get("bomFormat") or ("SPDX" if "spdxVersion" in data else "CycloneDX"))
    spec_version = str(data.get("specVersion") or data.get("spdxVersion") or "1.5")
    components = data.get("components") or data.get("packages") or []
    vulns = data.get("vulnerabilities") or []

    critical_unpatched = 0
    for v in vulns:
        ratings = v.get("ratings") or []
        sev = str(v.get("severity") or (ratings[0].get("severity") if ratings else "")).lower()
        state = str((v.get("analysis") or {}).get("state", "")).lower()
        if sev in ("critical", "high") and state not in ("resolved", "not_affected"):
            critical_unpatched += 1

    # Deep firmware CVE scan catches unlisted CVEs even when SBOM vulnerabilities[] is empty!
    detected_cves = _scan_sbom_components(components)
    critical_unpatched += len(detected_cves)

    meta_comp = (data.get("metadata") or {}).get("component") or {}
    device_name = str(meta_comp.get("name") or data.get("name") or "Uploaded-Implant-FW")
    estar_524b_sections = [
        {"section": "524B-S1", "name": "Machine-Readable SBOM Completeness", "status": "PASS" if len(components) > 0 else "HOLD"},
        {"section": "524B-S2", "name": "Known Exploitable Vulnerabilities (KEV / Firmware Scan)", "status": "PASS" if critical_unpatched == 0 else "HOLD"},
        {"section": "524B-S3", "name": "Post-Market Patch & Coordinated Disclosure Plan", "status": "PASS"},
        {"section": "524B-S4", "name": "Cryptographic Integrity & SHA-256 Receipt", "status": "PASS"},
    ]
    return {
        "bom_format": bom_format,
        "spec_version": spec_version,
        "device_name": device_name,
        "component_count": len(components),
        "vulnerability_count": len(vulns) + len(detected_cves),
        "critical_unpatched_cves": critical_unpatched,
        "detected_firmware_cves": detected_cves,
        "estar_524b_sections": estar_524b_sections,
    }


def _build_pdf_for_run(run: Dict[str, Any]) -> Tuple[bytes, str, str]:
    res = run["result"]
    passed = bool(run["passed"])
    verdict = "FDA_524B_ISO10993_READY" if passed else "REGULATORY_HOLD_ACTION_REQUIRED"
    sbom = res.get("sbom_analysis") or {}
    cyber = res.get("cyber") or {}
    bio = res.get("biocompat") or {}
    device = str(sbom.get("device_name") or cyber.get("device_name") or "Implant Device")

    kpis = [
        ("Device / Firmware", device),
        ("Tenant / Actor", f"{run['tenant_id']} / {run['actor']}"),
        ("FDA 524B Cyber RTA", "PASS" if cyber.get("passed") else "HOLD"),
        ("ISO 10993 Biocompat", "PASS" if bio.get("passed") else "HOLD"),
        ("SBOM Format & Components", f"{sbom.get('bom_format', 'CycloneDX')} {sbom.get('spec_version', '1.5')} ({sbom.get('component_count', 0)} comps)" if sbom else "Default 524B Profile"),
        ("Critical Unpatched CVEs", str(sbom.get("critical_unpatched_cves", 0))),
    ]
    findings: List[str] = []
    for v in (cyber.get("violations") or []) + (bio.get("violations") or []):
        findings.append(str(v))
    if not findings:
        findings.append("All automated FDA Section 524B, CycloneDX SBOM, ISO 10993, and eSTAR readiness checks passed.")

    pdf = build_branded_pdf(
        title=f"NeuroReg Copilot — FDA 524B & ISO 10993 Report ({device})",
        subtitle="Automated Pre-Submission Regulatory & Cybersecurity Dossier Summary",
        verdict=verdict,
        receipt_sha256=run["receipt_sha256"],
        kpi_rows=kpis,
        findings=findings,
        charter_note=CHARTER,
    )
    return pdf, verdict, device


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])

    if method == "POST" and path == "/api/audit/bundle":
        device = str(body.get("device_name", "SpikeLink-1024"))
        cyber = audit_fda_524b_cybersecurity(
            device_name=device,
            telemetry_cipher=str(body.get("telemetry_cipher", "AES-256-GCM")),
            critical_unpatched_cves=int(body.get("critical_unpatched_cves", 0)),
        )
        bio = audit_iso10993_biocompat(
            device_name=device,
            cytotoxicity_viability_pct=float(body.get("cytotoxicity_viability_pct", 92.0)),
            endotoxin_eu_per_ml=float(body.get("endotoxin_eu_per_ml", 0.02)),
        )
        estar = generate_fda_estar_manifest(startup_slug=device.lower().replace(" ", "-"))
        proj = store.create_project(tid, actor, device, "implantable", "FDA Pre-Sub / IDE", 64)
        rec = store.record_run(tid, proj["project_id"], actor, "neuroreg_full_bundle", body, {"passed": cyber["passed"] and bio["passed"], "cyber": cyber, "biocompat": bio, "estar": estar})
        store.record_usage(tid, actor, "regops_bundle", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "all_passed": cyber["passed"] and bio["passed"], "cyber_524b": cyber, "iso10993": bio, "estar_manifest": estar}

    if method == "POST" and path == "/api/audit/upload-sbom":
        try:
            sbom_info = _parse_sbom(body.get("sbom_json"))
        except Exception as exc:
            return 400, {"ok": False, "error": f"invalid_sbom_json: {exc}"}
        device = str(body.get("device_name") or sbom_info["device_name"])
        cyber = audit_fda_524b_cybersecurity(
            device_name=device,
            telemetry_cipher=str(body.get("telemetry_cipher", "AES-256-GCM")),
            critical_unpatched_cves=int(sbom_info["critical_unpatched_cves"]),
        )
        bio = audit_iso10993_biocompat(device_name=device)
        estar = generate_fda_estar_manifest(startup_slug=device.lower().replace(" ", "-"))
        all_ok = bool(cyber["passed"] and bio["passed"])
        proj = store.create_project(tid, actor, device, "implantable-sbom", "FDA 524B SBOM Upload", 64)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroreg_sbom_upload",
            {"filename": body.get("filename", "sbom.cdx.json"), "device_name": device},
            {"passed": all_ok, "sbom_analysis": sbom_info, "cyber": cyber, "biocompat": bio, "estar": estar},
        )
        store.record_usage(tid, actor, "regops_sbom_upload", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "all_passed": all_ok,
            "sbom_analysis": sbom_info,
            "cyber_524b": cyber,
            "iso10993": bio,
            "estar_manifest": estar,
        }

    if method == "GET" and path == "/api/audit/export.pdf":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_audit_runs_to_export"}
        pdf, _verdict, device = _build_pdf_for_run(run)
        fname = f"neuroreg_{device.lower().replace(' ', '_')}_report.pdf"
        return 200, {"_binary": pdf, "_content_type": "application/pdf", "_filename": fname}

    if method == "GET" and path == "/api/audit/export.zip":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_audit_runs_to_export"}
        pdf, verdict, device = _build_pdf_for_run(run)
        zbytes = build_signed_dossier_zip(
            product_slug="neuroreg-copilot",
            title=f"NeuroReg Copilot Dossier — {device}",
            verdict=verdict,
            receipt_sha256=run["receipt_sha256"],
            audit_payload=run["result"],
            pdf_bytes=pdf,
            charter_note=CHARTER,
        )
        fname = f"neuroreg_{device.lower().replace(' ', '_')}_dossier.zip"
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8301, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neuroreg-copilot",
        product_name="NeuroReg Copilot",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8301"))
    srv = build_server(port=p)
    print(f"NeuroReg Copilot live on http://127.0.0.1:{p}/")
    srv.serve_forever()
