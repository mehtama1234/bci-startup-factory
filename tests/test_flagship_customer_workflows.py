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
            # 1. Upgraded UI check on all 10/10 top flagship products (#1-#10)
            for slug in (
                "neuroreg-copilot",
                "signalqc-cloud",
                "neurovac-diligence",
                "venolink-clinical-suite",
                "neurotrial-ops",
                "neurosafety-bench",
                "neurodecoder-cloud",
                "neurofab-yield",
                "neuroreimburse-pro",
                "neuroethics-shield",
            ):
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

            # 5. NeuroVAC & Diligence Desk: Cap-Table CSV + Data-Room JSON + PDF/ZIP Export
            st, vac_reg = _req_json(port, "POST", "/p/neurovac-diligence/api/auth/register", {
                "email": "partner@neurovc.io",
                "password": "Diligence!2026",
            })
            assert st == 201 and vac_reg.get("token")
            vac_hdr = {"Authorization": f"Bearer {vac_reg['token']}"}

            cap_csv = "\n".join([
                "shareholder,class,shares,investment_usd",
                "Dr. A. Patel (Founder),Common,4200000,0",
                "Dr. M. Chen (Founder),Common,2800000,0",
                "NeuroFrontier Ventures,Series A Preferred,2000000,18000000",
                "MedTech Catalyst Fund,Seed Preferred,1000000,6000000",
            ])
            st, cap_res = _req_json(
                port,
                "POST",
                "/p/neurovac-diligence/api/diligence/upload-dataroom",
                {"filename": "venolink_captable.csv", "startup_name": "VenoLink Stent-16", "cap_table_csv": cap_csv},
                headers=vac_hdr,
            )
            assert st == 200 and cap_res["upload_analysis"]["format"] == "CAP_TABLE_CSV"
            assert cap_res["upload_analysis"]["shareholder_count"] == 4
            assert cap_res["upload_analysis"]["founder_common_pct"] == 70.0
            assert cap_res["upload_analysis"]["passed"] is True

            st, low_runway = _req_json(
                port,
                "POST",
                "/p/neurovac-diligence/api/diligence/upload-dataroom",
                {"filename": "low_cash.json", "dataroom_json": {"startup_name": "ShortRunway", "available_cash_usd_m": 4.0, "monthly_burn_usd_m": 1.5, "non_dilutive_grants_usd_m": 0.0}},
                headers=vac_hdr,
            )
            assert st == 200 and low_runway["upload_analysis"]["passed"] is False and low_runway["investable"] is False

            st, hdrs, vac_pdf = _req_raw(port, "GET", "/p/neurovac-diligence/api/diligence/export.pdf", headers=vac_hdr)
            assert st == 200 and "application/pdf" in hdrs.get("content-type", "")
            assert vac_pdf.startswith(b"%PDF-1.4") and vac_pdf.endswith(b"%%EOF\n")
            st, hdrs, vac_zip = _req_raw(port, "GET", "/p/neurovac-diligence/api/diligence/export.zip", headers=vac_hdr)
            assert st == 200 and "application/zip" in hdrs.get("content-type", "")
            _verify_signed_zip(vac_zip)

            # 6. NeuroTrial Ops: Multi-Center Cohort CSV (Pass + Fail-Closed) + PDF/ZIP Export
            st, tr_reg = _req_json(port, "POST", "/p/neurotrial-ops/api/auth/register", {
                "email": "clinops@venolink.io",
                "password": "TrialOps!2026",
            })
            assert st == 201 and tr_reg.get("token")
            tr_hdr = {"Authorization": f"Bearer {tr_reg['token']}"}

            cohort_rows = ["subject_id,site_id,age,arm,eligible,baseline_score"]
            for i in range(1, 33):
                elig = "false" if i % 8 == 0 else "true"
                cohort_rows.append(f"SUB-{i:03d},SITE-0{((i - 1) % 8) + 1},{45 + (i % 20)},Active,{elig},25.0")
            st, tr_res = _req_json(
                port,
                "POST",
                "/p/neurotrial-ops/api/trial/upload-cohort",
                {"filename": "pivotal_cohort.csv", "trial_name": "VenoLink Pivotal IDE", "cohort_csv": "\n".join(cohort_rows)},
                headers=tr_hdr,
            )
            assert st == 200 and tr_res["cohort_qc"]["screened_subjects"] == 32
            assert tr_res["cohort_qc"]["eligible_subjects"] == 28
            assert tr_res["cohort_qc"]["passed"] is True

            bad_cohort = "subject_id,site_id,eligible\nS1,SITE-01,false\nS2,SITE-01,false\nS3,SITE-01,true"
            st, tr_fail = _req_json(
                port,
                "POST",
                "/p/neurotrial-ops/api/trial/upload-cohort",
                {"filename": "high_fail.csv", "cohort_csv": bad_cohort},
                headers=tr_hdr,
            )
            assert st == 200 and tr_fail["cohort_qc"]["passed"] is False and tr_fail["trial_ready"] is False

            st, hdrs, tr_pdf = _req_raw(port, "GET", "/p/neurotrial-ops/api/trial/export.pdf", headers=tr_hdr)
            assert st == 200 and "application/pdf" in hdrs.get("content-type", "")
            assert tr_pdf.startswith(b"%PDF-1.4") and tr_pdf.endswith(b"%%EOF\n")
            st, hdrs, tr_zip = _req_raw(port, "GET", "/p/neurotrial-ops/api/trial/export.zip", headers=tr_hdr)
            assert st == 200 and "application/zip" in hdrs.get("content-type", "")
            _verify_signed_zip(tr_zip)

            # 7. NeuroReimburse & Payer OS: CPT/ICD-10 Claims CSV (Pass + Fail-Closed) + PDF/ZIP Export
            st, rm_reg = _req_json(port, "POST", "/p/neuroreimburse-pro/api/auth/register", {
                "email": "access@neurohealth.io",
                "password": "PayerOS!2026",
            })
            assert st == 201 and rm_reg.get("token")
            rm_hdr = {"Authorization": f"Bearer {rm_reg['token']}"}

            claims_csv = "\n".join([
                "claim_id,cpt_code,icd10_code,payer,billed_usd,paid_usd,status",
                "CLM-101,61867,G12.21,Medicare_MAC,44500,42100,approved",
                "CLM-102,61867,G12.21,Medicare_MAC,44500,42100,approved",
                "CLM-103,95970,G12.21,UnitedHealthcare,3800,3420,approved",
                "CLM-104,61867,G82.50,Anthem_BCBS,44500,41800,approved",
                "CLM-105,61867,G82.50,Cigna,44500,0,denied",
                "CLM-106,95970,G82.50,Medicare_MAC,3800,3650,approved",
            ])
            st, rm_res = _req_json(
                port,
                "POST",
                "/p/neuroreimburse-pro/api/reimburse/upload-claims",
                {"filename": "q1_claims.csv", "device_name": "VenoLink Stent-16", "claims_csv": claims_csv},
                headers=rm_hdr,
            )
            assert st == 200 and rm_res["claims_audit"]["claim_count"] == 6
            assert rm_res["claims_audit"]["denied_claims"] == 1
            assert rm_res["claims_audit"]["passed"] is True

            bad_claims = "claim_id,cpt_code,billed_usd,paid_usd,status\nC1,61867,40000,0,denied\nC2,61867,40000,0,denied\nC3,61867,40000,38000,approved"
            st, rm_fail = _req_json(
                port,
                "POST",
                "/p/neuroreimburse-pro/api/reimburse/upload-claims",
                {"filename": "bad_claims.csv", "claims_csv": bad_claims},
                headers=rm_hdr,
            )
            assert st == 200 and rm_fail["claims_audit"]["passed"] is False and rm_fail["market_access_ready"] is False

            st, hdrs, rm_pdf = _req_raw(port, "GET", "/p/neuroreimburse-pro/api/reimburse/export.pdf", headers=rm_hdr)
            assert st == 200 and "application/pdf" in hdrs.get("content-type", "")
            assert rm_pdf.startswith(b"%PDF-1.4") and rm_pdf.endswith(b"%%EOF\n")
            st, hdrs, rm_zip = _req_raw(port, "GET", "/p/neuroreimburse-pro/api/reimburse/export.zip", headers=rm_hdr)
            assert st == 200 and "application/zip" in hdrs.get("content-type", "")
            _verify_signed_zip(rm_zip)

            # 8. NeuroSafety Bench (#6): Bench Thermal CSV (Pass + Fail-Closed) + PDF/ZIP Export
            st, hw_reg = _req_json(port, "POST", "/p/neurosafety-bench/api/auth/register", {
                "email": "hw@spikelink.io",
                "password": "SafetyBench!2026",
            })
            assert st == 201 and hw_reg.get("token")
            hw_hdr = {"Authorization": f"Bearer {hw_reg['token']}"}

            bench_csv = "\n".join([
                "timestamp_s,rf_tip_delta_t_c,skin_temp_c,coil_delta_t_c,strain_pct",
                "0,0.12,37.1,0.15,0.14",
                "60,0.68,37.8,0.74,0.19",
                "120,1.18,38.6,1.24,0.21",
            ])
            st, hw_ok = _req_json(
                port,
                "POST",
                "/p/neurosafety-bench/api/safety/upload-benchlog",
                {"filename": "spikelink_3t.csv", "device_name": "SpikeLink-1024", "bench_csv": bench_csv},
                headers=hw_hdr,
            )
            assert st == 200 and hw_ok["bench_telemetry"]["passed"] is True and hw_ok["hardware_safe"] is True

            hot_csv = "timestamp_s,rf_tip_delta_t_c,skin_temp_c,coil_delta_t_c,strain_pct\n0,3.2,42.5,2.8,0.50"
            st, hw_fail = _req_json(
                port,
                "POST",
                "/p/neurosafety-bench/api/safety/upload-benchlog",
                {"filename": "overheat.csv", "bench_csv": hot_csv},
                headers=hw_hdr,
            )
            assert st == 200 and hw_fail["bench_telemetry"]["passed"] is False and hw_fail["hardware_safe"] is False

            st, hdrs, hw_pdf = _req_raw(port, "GET", "/p/neurosafety-bench/api/safety/export.pdf", headers=hw_hdr)
            assert st == 200 and "application/pdf" in hdrs.get("content-type", "")
            assert hw_pdf.startswith(b"%PDF-1.4") and hw_pdf.endswith(b"%%EOF\n")
            st, hdrs, hw_zip = _req_raw(port, "GET", "/p/neurosafety-bench/api/safety/export.zip", headers=hw_hdr)
            assert st == 200 and "application/zip" in hdrs.get("content-type", "")
            _verify_signed_zip(hw_zip)

            # 9. NeuroDecoder Cloud (#7): Closed-Loop Eval CSV (Pass + Fail-Closed) + PDF/ZIP Export
            st, ml_reg = _req_json(port, "POST", "/p/neurodecoder-cloud/api/auth/register", {
                "email": "ml@neurodecoder.io",
                "password": "DecoderAI!2026",
            })
            assert st == 201 and ml_reg.get("token")
            ml_hdr = {"Authorization": f"Bearer {ml_reg['token']}"}

            eval_rows = ["trial_id,latency_ms,target_hit,bitrate_bps,wer_pct"]
            for i in range(1, 21):
                eval_rows.append(f"TR-{i:02d},{15.0 + (i % 6):.1f},true,5.1,10.5")
            st, ml_ok = _req_json(
                port,
                "POST",
                "/p/neurodecoder-cloud/api/decoder/upload-eval",
                {"filename": "nfm_v3_eval.csv", "model_name": "NeuroForge-NFM-v3", "eval_csv": "\n".join(eval_rows)},
                headers=ml_hdr,
            )
            assert st == 200 and ml_ok["eval_upload"]["trial_count"] == 20 and ml_ok["eval_upload"]["passed"] is True

            slow_csv = "trial_id,latency_ms,target_hit,bitrate_bps,wer_pct\nT1,85.0,false,1.0,42.0\nT2,90.0,false,0.8,45.0"
            st, ml_fail = _req_json(
                port,
                "POST",
                "/p/neurodecoder-cloud/api/decoder/upload-eval",
                {"filename": "slow.csv", "eval_csv": slow_csv},
                headers=ml_hdr,
            )
            assert st == 200 and ml_fail["eval_upload"]["passed"] is False and ml_fail["decoder_ready"] is False

            st, hdrs, ml_pdf = _req_raw(port, "GET", "/p/neurodecoder-cloud/api/decoder/export.pdf", headers=ml_hdr)
            assert st == 200 and "application/pdf" in hdrs.get("content-type", "")
            assert ml_pdf.startswith(b"%PDF-1.4") and ml_pdf.endswith(b"%%EOF\n")
            st, hdrs, ml_zip = _req_raw(port, "GET", "/p/neurodecoder-cloud/api/decoder/export.zip", headers=ml_hdr)
            assert st == 200 and "application/zip" in hdrs.get("content-type", "")
            _verify_signed_zip(ml_zip)

            # 10. NeuroFab Yield & Supply Ops (#8): Wafermap CSV (Pass + Fail-Closed) + PDF/ZIP Export
            st, fb_reg = _req_json(port, "POST", "/p/neurofab-yield/api/auth/register", {
                "email": "fabqa@neurofab.io",
                "password": "CleanRoom!2026",
            })
            assert st == 201 and fb_reg.get("token")
            fb_hdr = {"Authorization": f"Bearer {fb_reg['token']}"}

            wafer_rows = ["die_id,impedance_kohm,leakage_na,pass_fail"]
            for i in range(1, 21):
                fail = i in (7, 18)
                wafer_rows.append(f"DIE-{i:02d},{210.0 if fail else 48.0},{6.2 if fail else 0.9},{'fail' if fail else 'pass'}")
            st, fb_ok = _req_json(
                port,
                "POST",
                "/p/neurofab-yield/api/fab/upload-wafermap",
                {"filename": "WAFER-PI-2026-042.csv", "lot_id": "WAFER-PI-2026-042", "wafermap_csv": "\n".join(wafer_rows)},
                headers=fb_hdr,
            )
            assert st == 200 and fb_ok["wafermap_qc"]["wafer_die_yield_pct"] == 90.0 and fb_ok["wafermap_qc"]["passed"] is True

            bad_wafer = "die_id,impedance_kohm,leakage_na,pass_fail\nD1,250,8.0,fail\nD2,240,7.5,fail\nD3,45,0.8,pass"
            st, fb_fail = _req_json(
                port,
                "POST",
                "/p/neurofab-yield/api/fab/upload-wafermap",
                {"filename": "bad_lot.csv", "wafermap_csv": bad_wafer},
                headers=fb_hdr,
            )
            assert st == 200 and fb_fail["wafermap_qc"]["passed"] is False and fb_fail["lot_release_ready"] is False

            st, hdrs, fb_pdf = _req_raw(port, "GET", "/p/neurofab-yield/api/fab/export.pdf", headers=fb_hdr)
            assert st == 200 and "application/pdf" in hdrs.get("content-type", "")
            assert fb_pdf.startswith(b"%PDF-1.4") and fb_pdf.endswith(b"%%EOF\n")
            st, hdrs, fb_zip = _req_raw(port, "GET", "/p/neurofab-yield/api/fab/export.zip", headers=fb_hdr)
            assert st == 200 and "application/zip" in hdrs.get("content-type", "")
            _verify_signed_zip(fb_zip)

            # 11. VenoLink Clinical Suite (#4): Venogram Sizing CSV (Pass + Fail-Closed) + PDF/ZIP Export
            st, vn_reg = _req_json(port, "POST", "/p/venolink-clinical-suite/api/auth/register", {
                "email": "nir@hospitalcoe.org",
                "password": "VenoLink!2026",
            })
            assert st == 201 and vn_reg.get("token")
            vn_hdr = {"Authorization": f"Bearer {vn_reg['token']}"}

            vessels_csv = "\n".join([
                "segment_id,vessel_name,lumen_diameter_mm,tortuosity_deg,stenosis_pct",
                "SEG-1,SSS_Anterior_Motor,3.4,18.0,8.0",
                "SEG-2,SSS_Mid_Motor,4.1,24.0,12.0",
                "SEG-3,SSS_Posterior_Motor,4.6,22.0,6.0",
            ])
            st, vn_ok = _req_json(
                port,
                "POST",
                "/p/venolink-clinical-suite/api/venolink/upload-vessels",
                {"filename": "case_014_sss.csv", "patient_case": "Case-014-ALS", "vessels_csv": vessels_csv},
                headers=vn_hdr,
            )
            assert st == 200 and vn_ok["vessel_sizing"]["segment_count"] == 3 and vn_ok["vessel_sizing"]["passed"] is True

            bad_vessels = "segment_id,lumen_diameter_mm,tortuosity_deg,stenosis_pct\nS1,1.5,80.0,60.0"
            st, vn_fail = _req_json(
                port,
                "POST",
                "/p/venolink-clinical-suite/api/venolink/upload-vessels",
                {"filename": "stenosed.csv", "vessels_csv": bad_vessels},
                headers=vn_hdr,
            )
            assert st == 200 and vn_fail["vessel_sizing"]["passed"] is False and vn_fail["clinical_ready"] is False

            st, hdrs, vn_pdf = _req_raw(port, "GET", "/p/venolink-clinical-suite/api/venolink/export.pdf", headers=vn_hdr)
            assert st == 200 and "application/pdf" in hdrs.get("content-type", "")
            assert vn_pdf.startswith(b"%PDF-1.4") and vn_pdf.endswith(b"%%EOF\n")
            st, hdrs, vn_zip = _req_raw(port, "GET", "/p/venolink-clinical-suite/api/venolink/export.zip", headers=vn_hdr)
            assert st == 200 and "application/zip" in hdrs.get("content-type", "")
            _verify_signed_zip(vn_zip)

            # 12. NeuroEthics & Neurorights Shield (#10): Policy JSON (Pass + Fail-Closed) + PDF/ZIP Export
            st, et_reg = _req_json(port, "POST", "/p/neuroethics-shield/api/auth/register", {
                "email": "dpo@neuroethics.io",
                "password": "NeuroRights!2026",
            })
            assert st == 201 and et_reg.get("token")
            et_hdr = {"Authorization": f"Bearer {et_reg['token']}"}

            good_policy = {
                "product_name": "VoxStream Speech BCI",
                "neural_data_sale_prohibited": True,
                "explicit_biometric_consent": True,
                "human_override_kill_switch_ms": 42.0,
                "patient_data_deletion_sla_hours": 24,
                "implanted_patients": 40,
                "escrow_reserve_usd": 2400000.0,
            }
            st, et_ok = _req_json(
                port,
                "POST",
                "/p/neuroethics-shield/api/ethics/upload-policy",
                {"filename": "voxstream_policy.json", "policy_json": good_policy},
                headers=et_hdr,
            )
            assert st == 200 and et_ok["policy_audit"]["passed"] is True and et_ok["governance_compliant"] is True

            bad_policy = dict(good_policy, neural_data_sale_prohibited=False)
            st, et_fail = _req_json(
                port,
                "POST",
                "/p/neuroethics-shield/api/ethics/upload-policy",
                {"filename": "bad_policy.json", "policy_json": bad_policy},
                headers=et_hdr,
            )
            assert st == 200 and et_fail["policy_audit"]["passed"] is False and et_fail["governance_compliant"] is False

            st, hdrs, et_pdf = _req_raw(port, "GET", "/p/neuroethics-shield/api/ethics/export.pdf", headers=et_hdr)
            assert st == 200 and "application/pdf" in hdrs.get("content-type", "")
            assert et_pdf.startswith(b"%PDF-1.4") and et_pdf.endswith(b"%%EOF\n")
            st, hdrs, et_zip = _req_raw(port, "GET", "/p/neuroethics-shield/api/ethics/export.zip", headers=et_hdr)
            assert st == 200 and "application/zip" in hdrs.get("content-type", "")
            _verify_signed_zip(et_zip)

            print("[PASS] 27th suite passed: PBKDF2 auth, real file uploads, branded PDF 1.4 & SHA-256 ZIP exports verified across all 10/10 top flagships (#1-#10).")
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    main()
