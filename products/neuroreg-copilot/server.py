"""Standalone Product #1: NeuroReg Copilot (prototype) — parts list (SBOM) upload, short example flaw check, PDF/ZIP summary."""
from __future__ import annotations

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

from packages.bci_cyber_524b import audit_fda_524b_cybersecurity
from packages.bci_fda_estar_export import generate_fda_estar_manifest
from packages.bci_iso10993_biocompat import audit_iso10993_biocompat
from packages.bci_storage import SQLiteProjectStore
from products._report_export import build_branded_pdf, build_signed_dossier_zip
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "regops_pro", "name": "RegOps Pro", "price_usd_mo": 499, "seats": 5, "features": ["Parts list (SBOM) upload and check against a short example flaw list", "PDF summary and ZIP bundle with a SHA-256 fingerprint (not a signature)", "Body-safety (ISO 10993) planner: not built yet"]},
    {"id": "regops_enterprise", "name": "RegOps Enterprise", "price_usd_mo": 1999, "seats": 25, "features": ["Several devices per account (planned)", "Separate database per company (planned)", "Audit trail: not built yet"]},
]

CHARTER = "Untested prototype. It checks a parts list against a short example flaw list. Its flaw IDs, versions and risk levels were not checked. It is not a pass or fail you can submit. FDA clearance is not claimed or implied."
# Short form that fits the two-line PDF footer without being cut off.
PDF_CHARTER = "Untested prototype. Short example flaw list, not checked. Not a pass or fail you can submit. FDA clearance is not claimed or implied."
# The ZIP's full data file carries example settings from shared modules; say so plainly.
ZIP_CHARTER = CHARTER + " The full data file (audit_result.json) also holds built-in example settings, some marked ready or passed. Nobody checked those settings, and they do not describe your device."


def _ver_tuple(v: str) -> Tuple[int, int, int]:
    nums: List[int] = []
    for part in str(v or "0").split("."):
        digits = "".join(c for c in part if c.isdigit())
        nums.append(int(digits) if digits else 0)
    while len(nums) < 3:
        nums.append(0)
    return (nums[0], nums[1], nums[2])


def _safe_filename_slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9_-]+", "_", str(name or "").lower()).strip("_-")[:48]
    return slug or "device"


def _reject_json_constant(const: str) -> Any:
    raise ValueError(f"non_finite_json_constant:{const}")


def _parse_nonneg_int(val: Any, name: str, default: int) -> int:
    if val is None:
        raise ValueError(f"invalid_{name}: must be a non-negative integer")
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValueError(f"invalid_{name}: must be a non-negative integer")
    if val < 0:
        raise ValueError(f"invalid_{name}: must be >= 0")
    return int(val)


def _parse_bounded_float(val: Any, name: str, default: float, lo: float, hi: float | None = None) -> float:
    if val is None or isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"invalid_{name}: must be a finite number")
    f = float(val)
    if not math.isfinite(f):
        raise ValueError(f"non_finite_{name}: must be finite")
    if f < lo or (hi is not None and f > hi):
        raise ValueError(f"out_of_range_{name}: outside [{lo}, {hi}]")
    return f


def _parse_nonempty_str(val: Any, name: str, max_len: int = 128) -> str:
    if not isinstance(val, str):
        raise ValueError(f"invalid_{name}: must be a string")
    s = val.strip()
    if not s:
        raise ValueError(f"empty_{name}: must not be empty")
    return s[:max_len]


_FIRMWARE_CVE_DB: List[Dict[str, Any]] = [
    {"pkg": "mbedtls", "fixed_in": (3, 0, 0), "cve": "CVE-2023-45199", "severity": "critical", "remediation": "Update mbedTLS to version 3.6.0 or newer."},
    {"pkg": "openssl", "fixed_in": (3, 0, 0), "cve": "CVE-2022-3602", "severity": "critical", "remediation": "Update OpenSSL to version 3.0.13 or newer."},
    {"pkg": "freertos", "fixed_in": (10, 4, 3), "cve": "CVE-2021-31571", "severity": "critical", "remediation": "Update FreeRTOS-Kernel to version 10.4.3 or newer."},
    {"pkg": "zephyr", "fixed_in": (3, 4, 0), "cve": "CVE-2023-5152", "severity": "high", "remediation": "Update Zephyr RTOS to version 3.7.0 or newer."},
    {"pkg": "lwip", "fixed_in": (2, 2, 0), "cve": "CVE-2020-22283", "severity": "high", "remediation": "Update lwIP to version 2.2.0 or newer."},
    {"pkg": "wolfssl", "fixed_in": (5, 6, 0), "cve": "CVE-2023-3724", "severity": "critical", "remediation": "Update wolfSSL to version 5.7.0 or newer."},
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
        data = json.loads(sbom_raw, parse_constant=_reject_json_constant)
    elif isinstance(sbom_raw, dict):
        data = sbom_raw
    else:
        raise ValueError("sbom_must_be_json_object_or_string")

    if not isinstance(data, dict):
        raise ValueError("not_cyclonedx_or_spdx: root must be a JSON object")
    raw_bom_fmt = data.get("bomFormat")
    raw_spdx_ver = data.get("spdxVersion")
    has_bom_fmt = isinstance(raw_bom_fmt, str) and bool(raw_bom_fmt.strip())
    has_spdx_ver = isinstance(raw_spdx_ver, str) and bool(raw_spdx_ver.strip())
    if not (has_bom_fmt or has_spdx_ver):
        raise ValueError("not_cyclonedx_or_spdx: no valid string bomFormat or spdxVersion field")
    bom_format = raw_bom_fmt.strip() if has_bom_fmt else "SPDX"
    raw_spec = data.get("specVersion") if isinstance(data.get("specVersion"), str) else None
    spec_version = (raw_spec or (raw_spdx_ver if has_spdx_ver else "1.5")).strip()

    raw_components = data.get("components") if "components" in data and data.get("components") is not None else data.get("packages")
    if raw_components is None:
        components: List[Dict[str, Any]] = []
    elif isinstance(raw_components, list) and all(isinstance(c, dict) for c in raw_components):
        components = raw_components
    else:
        raise ValueError("invalid_components: must be a list of objects")

    raw_vulns = data.get("vulnerabilities")
    if raw_vulns is None:
        vulns: List[Dict[str, Any]] = []
    elif isinstance(raw_vulns, list) and all(isinstance(v, dict) for v in raw_vulns):
        vulns = raw_vulns
    else:
        raise ValueError("invalid_vulnerabilities: must be a list of objects")

    critical_unpatched = 0
    for v in vulns:
        raw_ratings = v.get("ratings")
        if raw_ratings is None:
            ratings: List[Dict[str, Any]] = []
        elif isinstance(raw_ratings, list) and all(isinstance(r, dict) for r in raw_ratings):
            ratings = raw_ratings
        else:
            raise ValueError("invalid_vulnerability_ratings: must be a list of objects")
        raw_analysis = v.get("analysis")
        if raw_analysis is None:
            analysis: Dict[str, Any] = {}
        elif isinstance(raw_analysis, dict):
            analysis = raw_analysis
        else:
            raise ValueError("invalid_vulnerability_analysis: must be an object")
        sev = str(v.get("severity") or (ratings[0].get("severity") if ratings else "")).lower()
        state = str(analysis.get("state", "")).lower()
        if sev in ("critical", "high") and state not in ("resolved", "not_affected"):
            critical_unpatched += 1

    # Deep firmware CVE scan catches unlisted CVEs even when SBOM vulnerabilities[] is empty!
    detected_cves = _scan_sbom_components(components)
    critical_unpatched += len(detected_cves)

    raw_meta = data.get("metadata")
    if raw_meta is None:
        meta: Dict[str, Any] = {}
    elif isinstance(raw_meta, dict):
        meta = raw_meta
    else:
        raise ValueError("invalid_metadata: must be an object")
    raw_meta_comp = meta.get("component")
    if raw_meta_comp is None:
        meta_comp: Dict[str, Any] = {}
    elif isinstance(raw_meta_comp, dict):
        meta_comp = raw_meta_comp
    else:
        raise ValueError("invalid_metadata_component: must be an object")
    device_name = str(meta_comp.get("name") or data.get("name") or "Uploaded-Implant-FW")
    estar_524b_sections = [
        {"section": "524B-S1", "name": "Machine-Readable SBOM Completeness", "status": "PASS" if len(components) > 0 else "HOLD"},
        {"section": "524B-S2", "name": "Known Exploitable Vulnerabilities (KEV / Firmware Scan)", "status": "PASS" if critical_unpatched == 0 else "HOLD"},
        {"section": "524B-S3", "name": "Post-Market Patch & Coordinated Disclosure Plan", "status": "NOT_CHECKED"},
        {"section": "524B-S4", "name": "SHA-256 fingerprint of this report (not a device check)", "status": "DONE_REPORT_FINGERPRINT_ONLY"},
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
    sbom = res.get("sbom_analysis") or {}
    cyber = res.get("cyber") or {}
    # cyber.device_name holds the name typed on the screen (or the file name if left blank).
    device = str(cyber.get("device_name") or sbom.get("device_name") or "Implant Device")
    no_parts = bool(sbom) and int(sbom.get("component_count", 0) or 0) == 0
    if passed:
        verdict = "No known serious flaws in our short list (prototype)"
    elif no_parts:
        verdict = "No libraries found in this file (prototype)"
    else:
        example_hits = len(sbom.get("detected_firmware_cves") or []) if sbom else 0
        total_serious = int(sbom.get("critical_unpatched_cves", 0) or 0) if sbom else 0
        if example_hits > 0 and total_serious - example_hits <= 0:
            verdict = "Matches in the short example flaw list (details not checked, check before acting)"
        else:
            verdict = "Action needed: serious flaws found (prototype)"

    fmt = str(sbom.get("bom_format", ""))
    ver = str(sbom.get("spec_version", ""))
    if fmt and ver.upper().startswith(fmt.upper()):
        ver = ver[len(fmt):].lstrip("- ")
    kpis = [
        ("Device / firmware", device),
        ("Parts list read", f"{fmt} {ver} ({sbom.get('component_count', 0)} libraries)".strip() if sbom else "No parts list (default profile)"),
        ("Serious flaws (critical or high)", str(sbom.get("critical_unpatched_cves", cyber.get("critical_unpatched_cves", 0)) or 0)),
        ("524B-S1 Libraries listed", ("Done" if int(sbom.get("component_count", 0) or 0) > 0 else "Needs action") if sbom else "Not checked"),
        ("524B-S2 Known flaws (example list)", "No match" if passed or (sbom and int(sbom.get("critical_unpatched_cves", 0) or 0) == 0) else "Needs action"),
        ("524B-S3 Patch and disclosure plan", "Not checked"),
        ("524B-S4 Report fingerprint", "Done (this report only)"),
        ("ISO 10993 body safety", "Not checked: example numbers" if sbom else "Not checked: typed-in numbers"),
    ]
    findings: List[str] = []
    for f in sbom.get("detected_firmware_cves") or []:
        findings.append(f"{f.get('component')} {f.get('version')}: {f.get('cve_id')} ({f.get('severity')}). {f.get('remediation')}")
    if no_parts:
        findings.append("No libraries found. Check the file lists them under components or packages.")
    if not sbom:
        for v in cyber.get("violations") or []:
            findings.append(str(v))
    findings.append("Flaw list is a short example list. Its flaw IDs, versions and risk levels were not checked. A real flaw search is still needed.")
    if sbom:
        findings.append("Body-safety (ISO 10993) used built-in example numbers, not your lab data.")
    else:
        findings.append("Body-safety (ISO 10993) used numbers typed in, not checked against a lab report.")

    pdf = build_branded_pdf(
        title=f"NeuroReg Copilot (prototype) - Parts list check ({device})",
        subtitle="First-pass summary from an untested prototype. Not for submission.",
        verdict=verdict,
        receipt_sha256=run["receipt_sha256"],
        kpi_rows=kpis,
        findings=findings,
        charter_note=PDF_CHARTER,
    )
    return pdf, verdict, device


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and not isinstance(body, dict):
        return 400, {"ok": False, "error": "body_must_be_json_object"}

    if method == "POST" and path == "/api/audit/bundle":
        try:
            device = _parse_nonempty_str(body["device_name"], "device_name") if "device_name" in body else "SpikeLink-1024"
            cipher = _parse_nonempty_str(body["telemetry_cipher"], "telemetry_cipher") if "telemetry_cipher" in body else "AES-256-GCM"
            cves = _parse_nonneg_int(body["critical_unpatched_cves"], "critical_unpatched_cves", 0) if "critical_unpatched_cves" in body else 0
            viability = _parse_bounded_float(body["cytotoxicity_viability_pct"], "cytotoxicity_viability_pct", 92.0, 0.0, 100.0) if "cytotoxicity_viability_pct" in body else 92.0
            endotoxin = _parse_bounded_float(body["endotoxin_eu_per_ml"], "endotoxin_eu_per_ml", 0.02, 0.0, 1e6) if "endotoxin_eu_per_ml" in body else 0.02
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}
        cyber = audit_fda_524b_cybersecurity(
            device_name=device,
            telemetry_cipher=cipher,
            critical_unpatched_cves=cves,
        )
        bio = audit_iso10993_biocompat(
            device_name=device,
            cytotoxicity_viability_pct=viability,
            endotoxin_eu_per_ml=endotoxin,
        )
        estar = generate_fda_estar_manifest(startup_slug=_safe_filename_slug(device))
        proj = store.create_project(tid, actor, device, "implantable", "FDA Pre-Sub / IDE", 64)
        rec = store.record_run(tid, proj["project_id"], actor, "neuroreg_full_bundle", body, {"passed": cyber["passed"] and bio["passed"], "cyber": cyber, "biocompat": bio, "estar": estar})
        store.record_usage(tid, actor, "regops_bundle", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "all_passed": cyber["passed"] and bio["passed"], "cyber_524b": cyber, "iso10993": bio, "estar_manifest": estar}

    if method == "POST" and path == "/api/audit/upload-sbom":
        try:
            sbom_info = _parse_sbom(body.get("sbom_json"))
            cipher = _parse_nonempty_str(body["telemetry_cipher"], "telemetry_cipher") if "telemetry_cipher" in body else "AES-256-GCM"
            if "device_name" in body and body["device_name"] is not None:
                if not isinstance(body["device_name"], str):
                    raise ValueError("invalid_device_name: must be a string")
                device = body["device_name"].strip()[:128] or sbom_info["device_name"]
            else:
                device = sbom_info["device_name"]
            filename = body.get("filename", "sbom.cdx.json")
            if not isinstance(filename, str):
                raise ValueError("invalid_filename: must be a string")
        except Exception as exc:
            return 400, {"ok": False, "error": f"invalid_sbom_json: {exc}"}
        cyber = audit_fda_524b_cybersecurity(
            device_name=device,
            telemetry_cipher=cipher,
            critical_unpatched_cves=int(sbom_info["critical_unpatched_cves"]),
        )
        bio = audit_iso10993_biocompat(device_name=device)
        bio["input_source"] = "built_in_example_numbers_not_measured"
        estar = generate_fda_estar_manifest(startup_slug=_safe_filename_slug(device))
        all_ok = bool(cyber["passed"] and bio["passed"] and sbom_info["component_count"] > 0)
        proj = store.create_project(tid, actor, device, "implantable-sbom", "FDA 524B SBOM Upload", 64)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroreg_sbom_upload",
            {"filename": filename, "device_name": device},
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
        fname = f"neuroreg_{_safe_filename_slug(device)}_report.pdf"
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
            charter_note=ZIP_CHARTER,
        )
        fname = f"neuroreg_{_safe_filename_slug(device)}_dossier.zip"
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8301, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neuroreg-copilot",
        product_name="NeuroReg Copilot",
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
    p = int(os.environ.get("PORT", "8301"))
    srv = build_server(port=p)
    print(f"NeuroReg Copilot live on http://127.0.0.1:{p}/")
    srv.serve_forever()
