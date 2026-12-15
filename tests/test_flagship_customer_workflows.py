"""27th Verification Suite: Flagship Customer Workflows (PBKDF2 Auth, Real SBOM & EEG CSV/EDF Uploads, Branded PDF 1.4 & SHA-256 Signed ZIP Exports)."""
from __future__ import annotations

import base64
import hashlib
import http.client
import io
import json
import math
import sys
import tempfile
import threading
import zipfile
from pathlib import Path
from typing import Any, Dict, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from products.unified_fleet_server import build_unified_fleet_server  # noqa: E402


def _req_raw(
    port: int,
    method: str,
    path: str,
    body: Dict[str, Any] | None = None,
    headers: Dict[str, str] | None = None,
) -> Tuple[int, Dict[str, str], bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    try:
        raw = json.dumps(body).encode("utf-8") if body is not None else None
        hdrs = dict(headers or {})
        if raw is not None:
            hdrs.setdefault("Content-Type", "application/json")
        conn.request(method, path, body=raw, headers=hdrs)
        resp = conn.getresponse()
        resp_hdrs = {k.lower(): v for k, v in resp.getheaders()}
        return resp.status, resp_hdrs, resp.read()
    finally:
        conn.close()


def _req_json(
    port: int,
    method: str,
    path: str,
    body: Dict[str, Any] | None = None,
    headers: Dict[str, str] | None = None,
) -> Tuple[int, Any]:
    status, _, raw = _req_raw(port, method, path, body=body, headers=headers)
    try:
        return status, json.loads(raw.decode("utf-8"))
    except Exception:
        return status, raw.decode("utf-8", errors="replace")


def _verify_signed_zip(raw_zip: bytes) -> None:
    zf = zipfile.ZipFile(io.BytesIO(raw_zip))
    names = set(zf.namelist())
    expected = {"report.pdf", "audit_result.json", "EXECUTIVE_SUMMARY.md", "MANIFEST_SHA256.json"}
    assert expected.issubset(names), f"Missing ZIP members: {expected - names}"
    manifest = json.loads(zf.read("MANIFEST_SHA256.json").decode("utf-8"))
    files_map = manifest.get("files_sha256") or {}
    assert len(manifest.get("manifest_sha256", "")) == 64
    for fname in ("report.pdf", "audit_result.json", "EXECUTIVE_SUMMARY.md"):
        actual_sha = hashlib.sha256(zf.read(fname)).hexdigest()
        assert files_map.get(fname) == actual_sha, f"SHA-256 mismatch for {fname}"
    pdf_bytes = zf.read("report.pdf")
    assert pdf_bytes.startswith(b"%PDF-1.4") and pdf_bytes.endswith(b"%%EOF\n")


def _build_minimal_edf_header(num_signals: int = 16) -> bytes:
    """Build a valid 256-byte EDF fixed header."""
    fields = [
        ("0", 8),                      # version
        ("SUB-01 M 01-JAN-1985", 80),  # patient id
        ("Startdate 01-JAN-2026", 80), # recording id
        ("01.01.26", 8),               # startdate
        ("12.00.00", 8),               # starttime
        (str(256 + 256 * num_signals), 8),  # header bytes
        ("EDF+C", 44),                 # reserved
        ("120", 8),                    # num data records
        ("1", 8),                      # duration of record (s)
        (str(num_signals), 4),         # num signals
    ]
    hdr = "".join(val.ljust(width)[:width] for val, width in fields).encode("ascii")
    assert len(hdr) == 256
    return hdr


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        srv = build_unified_fleet_server(host="127.0.0.1", port=0, data_dir=Path(tmp))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            # 1. Upgraded UI check on both flagship products
            for slug in ("neuroreg-copilot", "signalqc-cloud"):
                st, _, html_raw = _req_raw(port, "GET", f"/p/{slug}/")
                html = html_raw.decode("utf-8")
                assert st == 200, f"{slug} UI failed: {st}"
                assert "registerUser" in html and "downloadFile" in html
                assert 'window.location.pathname.startsWith("/p/")' in html

            # 2. Real PBKDF2-HMAC-SHA256 User Sign-Up & Sign-In
            st, bad = _req_json(port, "POST", "/p/neuroreg-copilot/api/auth/register", {
                "email": "qa@bci-startup.io",
                "password": "short",
            })
            assert st == 400, f"Weak password should fail 400, got {st}: {bad}"

            st, reg = _req_json(port, "POST", "/p/neuroreg-copilot/api/auth/register", {
                "email": "qa@bci-startup.io",
                "password": "StrongPassword!2026",
            })
            assert st == 201 and reg.get("token"), f"Register failed: {st} {reg}"
            assert reg["user"]["email"] == "qa@bci-startup.io"

            st, dup = _req_json(port, "POST", "/p/neuroreg-copilot/api/auth/register", {
                "email": "qa@bci-startup.io",
                "password": "StrongPassword!2026",
            })
            assert st == 409, f"Duplicate email should return 409, got {st}: {dup}"

            st, wrong = _req_json(port, "POST", "/p/neuroreg-copilot/api/auth/login", {
                "email": "qa@bci-startup.io",
                "password": "WrongPassword!999",
            })
            assert st == 401, f"Wrong password should return 401, got {st}: {wrong}"

            st, login = _req_json(port, "POST", "/p/neuroreg-copilot/api/auth/login", {
                "email": "qa@bci-startup.io",
                "password": "StrongPassword!2026",
            })
            assert st == 200 and login.get("token"), f"Valid login failed: {st} {login}"
            auth_hdr = {"Authorization": f"Bearer {login['token']}"}

            # 3. NeuroReg Copilot: Real CycloneDX 1.5 SBOM Upload (Clean vs Vulnerable) + PDF/ZIP Export
            clean_sbom = {
                "bomFormat": "CycloneDX",
                "specVersion": "1.5",
                "metadata": {"component": {"name": "SpikeLink-1024-FW", "version": "2.4.1"}},
                "components": [
                    {"name": "FreeRTOS-Kernel", "version": "11.1.0"},
                    {"name": "mbedTLS", "version": "3.6.0"},
                    {"name": "CMSIS-DSP", "version": "1.15.0"},
                ],
                "vulnerabilities": [],
            }
            st, sbom_ok = _req_json(
                port,
                "POST",
                "/p/neuroreg-copilot/api/audit/upload-sbom",
                {"filename": "spikelink_1024.cdx.json", "sbom_json": clean_sbom},
                headers=auth_hdr,
            )
            assert st == 200, f"Clean SBOM upload failed: {st} {sbom_ok}"
            assert sbom_ok["sbom_analysis"]["component_count"] == 3
            assert sbom_ok["sbom_analysis"]["critical_unpatched_cves"] == 0
            assert sbom_ok["all_passed"] is True
            assert len(sbom_ok["receipt_sha256"]) == 64

            vuln_sbom = dict(clean_sbom)
            vuln_sbom["vulnerabilities"] = [
                {"id": "CVE-2026-99999", "ratings": [{"severity": "critical"}], "analysis": {"state": "exploitable"}}
            ]
            st, sbom_fail = _req_json(
                port,
                "POST",
                "/p/neuroreg-copilot/api/audit/upload-sbom",
                {"filename": "vulnerable.cdx.json", "sbom_json": vuln_sbom},
                headers=auth_hdr,
            )
            assert st == 200, f"Vuln SBOM upload failed: {st} {sbom_fail}"
            assert sbom_fail["sbom_analysis"]["critical_unpatched_cves"] >= 1
            assert sbom_fail["all_passed"] is False, "Vulnerable SBOM must fail closed!"

            # Export PDF 1.4 & SHA-256 signed ZIP for NeuroReg Copilot
            st, hdrs, pdf_bytes = _req_raw(port, "GET", "/p/neuroreg-copilot/api/audit/export.pdf", headers=auth_hdr)
            assert st == 200 and "application/pdf" in hdrs.get("content-type", "")
            assert pdf_bytes.startswith(b"%PDF-1.4") and pdf_bytes.endswith(b"%%EOF\n")

            st, hdrs, zip_bytes = _req_raw(port, "GET", "/p/neuroreg-copilot/api/audit/export.zip", headers=auth_hdr)
            assert st == 200 and "application/zip" in hdrs.get("content-type", "")
            _verify_signed_zip(zip_bytes)

            # 4. SignalQC Cloud: Real 8-Ch EEG CSV Upload + Real EDF Binary Header Upload + PDF/ZIP Export
            st, qc_reg = _req_json(port, "POST", "/p/signalqc-cloud/api/auth/register", {
                "email": "neuro@clinical-trial.org",
                "password": "ClinicalQC!2026",
            })
            assert st == 201 and qc_reg.get("token")
            qc_hdr = {"Authorization": f"Bearer {qc_reg['token']}"}

            csv_lines = ["time_s,Fp1,Fp2,C3,C4,P3,P4,O1,O2"]
            for i in range(64):
                t_s = f"{i / 256.0:.4f}"
                vals = [f"{18.0 * math.sin(2.0 * math.pi * 10.0 * (i / 256.0) + c * 0.4) + 2.5 * math.cos(i * 0.7):.2f}" for c in range(8)]
                csv_lines.append(",".join([t_s] + vals))

            st, csv_res = _req_json(
                port,
                "POST",
                "/p/signalqc-cloud/api/qc/upload-recording",
                {"filename": "sub-01_ses-day90_8ch_eeg.csv", "csv_text": "\n".join(csv_lines)},
                headers=qc_hdr,
            )
            assert st == 200, f"EEG CSV upload failed: {st} {csv_res}"
            assert csv_res["recording_qc"]["format"] == "CSV_MULTICHANNEL_EEG"
            assert csv_res["recording_qc"]["channel_count"] == 8
            assert csv_res["recording_qc"]["samples_per_channel"] == 64
            assert csv_res["recording_qc"]["passed"] is True
            assert len(csv_res["receipt_sha256"]) == 64

            edf_b64 = base64.b64encode(_build_minimal_edf_header(16)).decode("ascii")
            st, edf_res = _req_json(
                port,
                "POST",
                "/p/signalqc-cloud/api/qc/upload-recording",
                {"filename": "sub-02_16ch.edf", "edf_base64": edf_b64},
                headers=qc_hdr,
            )
            assert st == 200, f"EDF upload failed: {st} {edf_res}"
            assert edf_res["recording_qc"]["format"] == "EDF_BINARY_HEADER"
            assert edf_res["recording_qc"]["channel_count"] == 16
            assert edf_res["recording_qc"]["passed"] is True

            # Export PDF 1.4 & SHA-256 signed ZIP for SignalQC Cloud
            st, hdrs, qc_pdf = _req_raw(port, "GET", "/p/signalqc-cloud/api/qc/export.pdf", headers=qc_hdr)
            assert st == 200 and "application/pdf" in hdrs.get("content-type", "")
            assert qc_pdf.startswith(b"%PDF-1.4") and qc_pdf.endswith(b"%%EOF\n")

            st, hdrs, qc_zip = _req_raw(port, "GET", "/p/signalqc-cloud/api/qc/export.zip", headers=qc_hdr)
            assert st == 200 and "application/zip" in hdrs.get("content-type", "")
            _verify_signed_zip(qc_zip)

            print("[PASS] 27th suite passed: PBKDF2 auth, real CycloneDX SBOM & EEG CSV/EDF uploads, branded PDF 1.4 & SHA-256 ZIP exports verified.")
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    main()
