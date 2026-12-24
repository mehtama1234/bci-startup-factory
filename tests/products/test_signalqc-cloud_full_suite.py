"""Full 6-Dimension QA, Security, Load & HCI Test Suite for SignalQC Cloud.

Covers:
  1. Backend API & Contract Tests (every endpoint, malformed JSON, non-dict JSON, NaN/Inf/bool/negative, filename sanitization, 0 HTTP 500s)
  2. Property-Based Testing (70 deterministic seeded fuzz cases across CSV, EDF, and /api/qc/analyze invariants)
  3. Mutation Testing (5 targeted gate/threshold/NaN mutants -> assert 100% kill score)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor, request_queue_size >= 128, p50/p95 & req/s)
  5. Frontend E2E Playwright Workflows (Desktop 1440x900 + Mobile 390x844)
  6. UX / HCI & Accessibility Checks (0 console/page errors, 0 horizontal overflow, <main>, heading hierarchy, SVG aria-labels, >=36px tap targets, keyboard Tab focus)

Run directly:
    python tests/products/test_signalqc-cloud_full_suite.py
"""
from __future__ import annotations

import base64
import importlib.util
import io
import json
import math
import random
import re
import statistics
import struct
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

SERVER_PATH = FACTORY_ROOT / "products" / "signalqc-cloud" / "server.py"

_spec = importlib.util.spec_from_file_location("signalqc_cloud_server", SERVER_PATH)
assert _spec is not None and _spec.loader is not None
sq_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sq_mod)

# Always bypass local HTTP proxies for 127.0.0.1 loopback traffic
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 15.0,
) -> Tuple[int, Dict[str, str], bytes]:
    hdrs = dict(headers or {})
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = json.dumps(body, allow_nan=True).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=hdrs, method=method)
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()


def make_csv(channel_data: Dict[str, List[Any]], include_time: bool = True) -> str:
    ch_names = list(channel_data.keys())
    n_rows = max((len(v) for v in channel_data.values()), default=0)
    header = (["time_s"] if include_time else []) + ch_names
    lines = [",".join(header)]
    for i in range(n_rows):
        row = [f"{i / 256.0:.4f}"] if include_time else []
        for ch in ch_names:
            vals = channel_data[ch]
            row.append(str(vals[i]) if i < len(vals) else "")
        lines.append(",".join(row))
    return "\n".join(lines)


def make_clean_csv(n_ch: int = 8, n_samples: int = 64) -> str:
    data: Dict[str, List[Any]] = {}
    for c in range(n_ch):
        data[f"CH{c+1}"] = [
            round(18.0 * math.sin(2.0 * math.pi * 10.0 * (i / 256.0) + c * 0.4) + 2.5 * math.cos(i * 0.7), 2)
            for i in range(n_samples)
        ]
    return make_csv(data)


def make_edf_b64(
    channels_uv: List[Tuple[str, List[float]]] | None = None,
    *,
    version: str = "0",
    patient: str = "SUBJ-001",
    num_records: int = 1,
    rec_duration_s: float = 1.0,
    header_only: bool = False,
    phys_min_val: str = "-6000",
    phys_max_val: str = "6000",
    dig_min_val: str = "-32768",
    dig_max_val: str = "32767",
    override_num_signals: int | None = None,
    override_header_bytes: int | None = None,
) -> str:
    if channels_uv is None:
        channels_uv = [
            (f"CH{c+1}", [20.0 * math.sin(2.0 * math.pi * 10.0 * (i / 256.0) + c) for i in range(256)])
            for c in range(8)
        ]
    ns = override_num_signals if override_num_signals is not None else len(channels_uv)
    hdr_bytes = override_header_bytes if override_header_bytes is not None else (256 + 256 * max(0, ns))

    def pad(s: Any, width: int) -> bytes:
        return str(s)[:width].ljust(width).encode("ascii", "replace")

    hdr = bytearray()
    hdr += pad(version, 8)
    hdr += pad(patient, 80)
    hdr += pad("REC-TEST", 80)
    hdr += pad("01.01.26", 8)
    hdr += pad("00.00.00", 8)
    hdr += pad(hdr_bytes, 8)
    hdr += pad("", 44)
    hdr += pad(num_records, 8)
    hdr += pad(rec_duration_s, 8)
    hdr += pad(ns, 4)
    assert len(hdr) == 256

    if header_only:
        return base64.b64encode(bytes(hdr)).decode("ascii")

    labels = [c[0] for c in channels_uv]
    nsamps = [len(c[1]) for c in channels_uv]
    sig_hdr = bytearray()
    for lbl in labels:
        sig_hdr += pad(lbl, 16)
    for _ in labels:
        sig_hdr += pad("AgAgCl", 80)
    for _ in labels:
        sig_hdr += pad("uV", 8)
    for _ in labels:
        sig_hdr += pad(phys_min_val, 8)
    for _ in labels:
        sig_hdr += pad(phys_max_val, 8)
    for _ in labels:
        sig_hdr += pad(dig_min_val, 8)
    for _ in labels:
        sig_hdr += pad(dig_max_val, 8)
    for _ in labels:
        sig_hdr += pad("HP:0.1Hz", 80)
    for n in nsamps:
        sig_hdr += pad(n, 8)
    for _ in labels:
        sig_hdr += pad("", 32)

    pmin = float(phys_min_val) if phys_min_val not in ("NaN", "Inf", "-Inf") else -6000.0
    pmax = float(phys_max_val) if phys_max_val not in ("NaN", "Inf", "-Inf") else 6000.0
    dmin = float(dig_min_val) if dig_min_val not in ("NaN", "Inf", "-Inf") else -32768.0
    dmax = float(dig_max_val) if dig_max_val not in ("NaN", "Inf", "-Inf") else 32767.0
    pspan = pmax - pmin if pmax != pmin else 1.0
    dspan = dmax - dmin if dmax != dmin else 1.0

    data = bytearray()
    for _ in range(max(1, num_records)):
        for _lbl, vals in channels_uv:
            for v in vals:
                d = int(round((v - pmin) * dspan / pspan + dmin))
                d = max(-32768, min(32767, d))
                data += struct.pack("<h", d)

    return base64.b64encode(bytes(hdr) + bytes(sig_hdr) + bytes(data)).decode("ascii")


class LiveServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="signalqc_test_")
        self.data_dir = Path(self._tmp.name)
        self.srv = sq_mod.build_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)

    def __enter__(self) -> "LiveServer":
        self._thread.start()
        return self

    def __exit__(self, *args: Any) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=5.0)
        self._tmp.cleanup()


def get_auth_headers(base_url: str, tenant_id: str = "t_contract") -> Dict[str, str]:
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/auth/token",
        body={"tenant_id": tenant_id, "actor": "qa@signalqc.example", "role": "founder"},
    )
    assert st == 201, f"Token issuance failed: {st} {raw!r}"
    tok = json.loads(raw)["token"]
    return {"Authorization": f"Bearer {tok}"}


# ============================================================================
# 1. BACKEND API & CONTRACT TESTS
# ============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0
    http_500s = 0

    def record(st: int) -> None:
        nonlocal checks, http_500s
        checks += 1
        if st >= 500:
            http_500s += 1

    # Public routes
    st, _, body = http_req(base_url, "GET", "/")
    record(st)
    assert st == 200 and b"SignalQC Cloud" in body

    st, _, body = http_req(base_url, "GET", "/app")
    record(st)
    assert st == 200 and b"SignalQC Cloud" in body

    st, _, body = http_req(base_url, "GET", "/api/healthz")
    record(st)
    assert st == 200
    hz = json.loads(body)
    assert hz["status"] == "ok" and hz["product"] == "signalqc-cloud"

    st, _, body = http_req(base_url, "GET", "/api/pricing")
    record(st)
    assert st == 200 and len(json.loads(body)["tiers"]) >= 2

    # Unauthenticated rejection
    for m, p in [("POST", "/api/qc/analyze"), ("POST", "/api/qc/upload-recording"), ("GET", "/api/qc/export.pdf"), ("GET", "/api/qc/export.zip")]:
        st, _, _ = http_req(base_url, m, p, body={} if m == "POST" else None)
        record(st)
        assert st == 401, f"Expected 401 on {m} {p}, got {st}"

    # Auth register & login
    st, _, body = http_req(base_url, "POST", "/api/auth/register", body={"email": "lab1@signalqc.example", "password": "strongpassword123"})
    record(st)
    assert st == 201 and json.loads(body).get("token")

    st, _, body = http_req(base_url, "POST", "/api/auth/login", body={"email": "lab1@signalqc.example", "password": "strongpassword123"})
    record(st)
    assert st == 200 and json.loads(body).get("token")

    hdrs = get_auth_headers(base_url, "t_fresh_empty")

    # Export before any run -> 404
    for exp_path in ("/api/qc/export.pdf", "/api/qc/export.zip"):
        st, _, body = http_req(base_url, "GET", exp_path, headers=hdrs)
        record(st)
        assert st == 404 and json.loads(body)["error"] == "no_qc_runs_to_export"

    # Malformed JSON & non-dict JSON on POST endpoints (MUST return 400, NEVER 500)
    for ep in ("/api/qc/analyze", "/api/qc/upload-recording"):
        for raw_payload in (b"{bad json", b"[1, 2, 3]", b'"just a string"', b"12345", b"true", b"null"):
            st, _, _ = http_req(base_url, "POST", ep, raw_bytes=raw_payload, headers=hdrs)
            record(st)
            assert st == 400, f"Expected 400 on {ep} with {raw_payload!r}, got {st}"

    # /api/qc/analyze valid pass & fail
    st, _, body = http_req(base_url, "POST", "/api/qc/analyze", body={"dataset_name": "ds_ok"}, headers=hdrs)
    record(st)
    assert st == 200 and json.loads(body)["all_passed"] is True

    st, _, body = http_req(base_url, "POST", "/api/qc/analyze", body={"dataset_name": "ds_bad_icc", "test_retest_icc": 0.55}, headers=hdrs)
    record(st)
    assert st == 200 and json.loads(body)["all_passed"] is False

    st, _, body = http_req(base_url, "POST", "/api/qc/analyze", body={"dataset_name": "ds_bad_cv", "cross_site_cv_pct": 12.5}, headers=hdrs)
    record(st)
    assert st == 200 and json.loads(body)["all_passed"] is False

    st, _, body = http_req(base_url, "POST", "/api/qc/analyze", body={"dataset_name": "ds_bad_recal", "recalibration_minutes": 4.5}, headers=hdrs)
    record(st)
    assert st == 200 and json.loads(body)["all_passed"] is False

    # /api/qc/analyze boundary invalid inputs (NaN, Inf, bool, negative, >1 ICC, non-numeric) -> MUST 400, NEVER 500 or fail open
    bad_analyze_payloads = [
        {"test_retest_icc": "NaN"},
        {"test_retest_icc": "Infinity"},
        {"test_retest_icc": -0.1},
        {"test_retest_icc": 1.2},
        {"test_retest_icc": True},
        {"cross_site_cv_pct": "NaN"},
        {"cross_site_cv_pct": -5.0},
        {"cross_site_cv_pct": False},
        {"manifold_rotation_deg": "NaN"},
        {"manifold_rotation_deg": "Infinity"},
        {"manifold_rotation_deg": -10.0},
        {"manifold_rotation_deg": True},
        {"recalibration_minutes": "NaN"},
        {"recalibration_minutes": -1.0},
        {"recalibration_minutes": "not_a_number"},
    ]
    for payload in bad_analyze_payloads:
        st, _, raw = http_req(base_url, "POST", "/api/qc/analyze", body=payload, headers=hdrs)
        record(st)
        assert st == 400, f"Expected 400 on /api/qc/analyze with {payload!r}, got {st} ({raw!r})"

    # /api/qc/upload-recording: clean CSV
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/qc/upload-recording",
        body={"filename": "clean8.csv", "csv_text": make_clean_csv(8, 64)},
        headers=hdrs,
    )
    record(st)
    assert st == 200
    d = json.loads(raw)
    assert d["all_passed"] is True and d["recording_qc"]["usable_channels_pct"] == 100.0

    # /api/qc/upload-recording: CSV with NaN/Inf MUST NOT fail open and MUST NOT emit non-finite JSON
    nan_csv = make_csv(
        {
            "Fp1": ["NaN"] * 16,
            "Fp2": ["Infinity"] * 16,
            "C3": ["-Infinity"] * 16,
            "C4": [15.0 * math.sin(i * 0.5) for i in range(16)],
        }
    )
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/qc/upload-recording",
        body={"filename": "nan_inf.csv", "csv_text": nan_csv},
        headers=hdrs,
    )
    record(st)
    assert st == 200
    # Strict JSON check: allow_nan=False rejects NaN/Infinity tokens
    d_nan = json.loads(raw.decode("utf-8"), parse_constant=lambda x: (_ for _ in ()).throw(ValueError(f"Non-finite JSON: {x}")))
    assert d_nan["recording_qc"]["passed"] is False, f"NaN/Inf CSV failed open! {d_nan['recording_qc']}"
    assert d_nan["recording_qc"]["usable_channels_pct"] <= 25.0

    # /api/qc/upload-recording: empty / malformed / wrong types
    for bad_up in (
        {},
        {"csv_text": ""},
        {"csv_text": "Fp1,Fp2\n1,2"},
        {"csv_text": 12345},
        {"csv_text": True},
        {"edf_base64": "not-valid-base64!!!"},
        {"edf_base64": base64.b64encode(b"short").decode("ascii")},
        {"edf_base64": 999},
    ):
        st, _, _ = http_req(base_url, "POST", "/api/qc/upload-recording", body=bad_up, headers=hdrs)
        record(st)
        assert st == 400, f"Expected 400 on upload with {bad_up!r}, got {st}"

    # /api/qc/upload-recording: Full 16-bit EDF (clean, 60Hz mains hum, non-zero version, header-only, NaN calibration)
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/qc/upload-recording",
        body={"filename": "clean_full.edf", "edf_base64": make_edf_b64()},
        headers=hdrs,
    )
    record(st)
    assert st == 200
    d_edf = json.loads(raw)
    assert d_edf["recording_qc"]["format"] == "EDF_FULL_16BIT_ADC" and d_edf["recording_qc"]["passed"] is True

    # 60Hz pure mains hum on 2 of 8 channels -> 75% usable -> FAIL
    hum_chs = []
    for c in range(8):
        if c in (1, 5):
            vals = [80.0 * math.sin(2.0 * math.pi * 60.0 * (i / 256.0)) for i in range(256)]
        else:
            vals = [20.0 * math.sin(2.0 * math.pi * 10.0 * (i / 256.0) + c) for i in range(256)]
        hum_chs.append((f"CH{c+1}", vals))
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/qc/upload-recording",
        body={"filename": "hum60.edf", "edf_base64": make_edf_b64(hum_chs)},
        headers=hdrs,
    )
    record(st)
    assert st == 200
    d_hum = json.loads(raw)
    assert d_hum["recording_qc"]["passed"] is False
    assert sum(1 for c in d_hum["recording_qc"]["channels"] if c["line_noise_flag"]) == 2

    # Non-zero EDF version -> FAIL
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/qc/upload-recording",
        body={"filename": "ver1.edf", "edf_base64": make_edf_b64(version="1")},
        headers=hdrs,
    )
    record(st)
    assert st == 200 and json.loads(raw)["recording_qc"]["passed"] is False

    # Header-only EDF
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/qc/upload-recording",
        body={"filename": "hdr_only.edf", "edf_base64": make_edf_b64(header_only=True)},
        headers=hdrs,
    )
    record(st)
    assert st == 200
    d_ho = json.loads(raw)
    assert d_ho["recording_qc"]["format"] == "EDF_BINARY_HEADER" and d_ho["recording_qc"]["signals_checked"] is False

    # EDF with NaN calibration or negative fields -> 400 (never 500 or fail open)
    for bad_edf in (
        make_edf_b64(phys_min_val="NaN"),
        make_edf_b64(rec_duration_s=-1.0),
        make_edf_b64(override_num_signals=-2, header_only=True),
        make_edf_b64(override_header_bytes=64, header_only=True),
    ):
        st, _, raw = http_req(
            base_url,
            "POST",
            "/api/qc/upload-recording",
            body={"filename": "bad_cal.edf", "edf_base64": bad_edf},
            headers=hdrs,
        )
        record(st)
        assert st == 400, f"Expected 400 on bad EDF, got {st} ({raw!r})"

    # Export filename sanitization (Content-Disposition header injection / path traversal)
    hdrs_exp = get_auth_headers(base_url, "t_export_sanitize")
    evil_name = 'evil"\r\nX-Injected: 1; ../../etc/passwd.csv'
    st, _, _ = http_req(
        base_url,
        "POST",
        "/api/qc/upload-recording",
        body={"filename": evil_name, "csv_text": make_clean_csv(8, 32)},
        headers=hdrs_exp,
    )
    record(st)
    assert st == 200

    st, h_pdf, b_pdf = http_req(base_url, "GET", "/api/qc/export.pdf", headers=hdrs_exp)
    record(st)
    assert st == 200 and b_pdf.startswith(b"%PDF-")
    cd_pdf = h_pdf.get("content-disposition", "")
    assert "x-injected" not in h_pdf, "CRLF header injection occurred in PDF export!"
    assert re.fullmatch(r'attachment; filename="signalqc_[a-z0-9_-]+_report\.pdf"', cd_pdf), f"Unsafe PDF Content-Disposition: {cd_pdf!r}"

    st, h_zip, b_zip = http_req(base_url, "GET", "/api/qc/export.zip", headers=hdrs_exp)
    record(st)
    assert st == 200 and b_zip.startswith(b"PK\x03\x04")
    cd_zip = h_zip.get("content-disposition", "")
    assert "x-injected" not in h_zip, "CRLF header injection occurred in ZIP export!"
    assert re.fullmatch(r'attachment; filename="signalqc_[a-z0-9_-]+_dossier\.zip"', cd_zip), f"Unsafe ZIP Content-Disposition: {cd_zip!r}"
    with zipfile.ZipFile(io.BytesIO(b_zip), "r") as zf:
        assert len(zf.namelist()) >= 2

    # 404 on unknown route
    st, _, _ = http_req(base_url, "GET", "/api/qc/does-not-exist", headers=hdrs)
    record(st)
    assert st == 404

    assert http_500s == 0, f"Observed {http_500s} HTTP 500s in contract tests!"
    return {"checks": checks, "http_500s": http_500s}


# ============================================================================
# 2. PROPERTY-BASED TESTING (70 DETERMINISTIC SEEDED FUZZ CASES)
# ============================================================================
def run_property_based_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260420)
    hdrs = get_auth_headers(base_url, "t_prop")
    cases = 0
    http_500s = 0

    # 35 randomized multi-channel CSVs
    for i in range(35):
        cases += 1
        n_ch = rng.randint(2, 18)
        n_rows = rng.randint(12, 48)
        ch_data: Dict[str, List[Any]] = {}
        expected_bad = 0
        for c in range(n_ch):
            mode = rng.choices(["clean", "flat", "sat", "nan"], weights=[0.65, 0.15, 0.12, 0.08])[0]
            if mode == "clean":
                amp = rng.uniform(5.0, 120.0)
                ch_data[f"E{c+1}"] = [round(amp * math.sin(0.35 * r + c), 3) for r in range(n_rows)]
            elif mode == "flat":
                expected_bad += 1
                dc = rng.uniform(-50.0, 50.0)
                ch_data[f"E{c+1}"] = [round(dc + rng.uniform(-0.005, 0.005), 5) for _ in range(n_rows)]
            elif mode == "sat":
                expected_bad += 1
                vals = [round(20.0 * math.sin(0.3 * r), 2) for r in range(n_rows)]
                vals[rng.randrange(n_rows)] = rng.choice([-1, 1]) * rng.uniform(5500.0, 25000.0)
                ch_data[f"E{c+1}"] = vals
            else:
                expected_bad += 1
                ch_data[f"E{c+1}"] = [rng.choice(["NaN", "Infinity", "-Infinity", "N/A"]) for _ in range(n_rows)]

        st, _, raw = http_req(
            base_url,
            "POST",
            "/api/qc/upload-recording",
            body={"filename": f"fuzz_{i}.csv", "csv_text": make_csv(ch_data)},
            headers=hdrs,
        )
        if st >= 500:
            http_500s += 1
        assert st == 200, f"Fuzz CSV #{i} failed with {st}"
        d = json.loads(raw.decode("utf-8"), parse_constant=lambda x: (_ for _ in ()).throw(ValueError(f"Non-finite: {x}")))
        qc = d["recording_qc"]
        pct = qc["usable_channels_pct"]
        assert math.isfinite(pct) and 0.0 <= pct <= 100.0
        assert qc["passed"] == (pct >= 85.0)
        # Invariant: injected bad channels must NEVER fail open
        expected_max_pct = round(100.0 * (n_ch - expected_bad) / n_ch, 1)
        assert pct <= expected_max_pct + 0.1, f"CSV #{i} failed open: got {pct}% > expected max {expected_max_pct}%"
        for ch in qc["channels"]:
            assert math.isfinite(ch["rms_uv"]) and math.isfinite(ch["dc_offset_uv"])

    # 20 randomized /api/qc/analyze cases (valid + adversarial)
    for i in range(20):
        cases += 1
        if i % 4 == 0:
            # Adversarial invalid input
            bad_val = rng.choice(["NaN", "Infinity", -3.0, True, False, "bad"])
            key = rng.choice(["manifold_rotation_deg", "recalibration_minutes", "test_retest_icc", "cross_site_cv_pct"])
            st, _, _ = http_req(base_url, "POST", "/api/qc/analyze", body={key: bad_val}, headers=hdrs)
            if st >= 500:
                http_500s += 1
            assert st == 400, f"Adversarial analyze #{i} ({key}={bad_val!r}) returned {st}"
        else:
            rot = round(rng.uniform(0.0, 90.0), 2)
            recal = round(rng.uniform(0.0, 5.0), 2)
            icc = round(rng.uniform(0.3, 1.0), 3)
            cv = round(rng.uniform(0.5, 18.0), 2)
            st, _, raw = http_req(
                base_url,
                "POST",
                "/api/qc/analyze",
                body={
                    "dataset_name": f"fuzz_an_{i}",
                    "manifold_rotation_deg": rot,
                    "recalibration_minutes": recal,
                    "test_retest_icc": icc,
                    "cross_site_cv_pct": cv,
                },
                headers=hdrs,
            )
            if st >= 500:
                http_500s += 1
            assert st == 200
            d = json.loads(raw.decode("utf-8"), parse_constant=lambda x: (_ for _ in ()).throw(ValueError(f"Non-finite: {x}")))
            # Unsafe domain gate invariants: MUST NEVER fail open
            if icc < 0.80 or cv > 8.0 or recal > 3.0:
                assert d["all_passed"] is False, f"Analyze #{i} failed open for icc={icc}, cv={cv}, recal={recal}"

    # 15 randomized full 16-bit EDF binaries
    for i in range(15):
        cases += 1
        n_ch = rng.randint(4, 12)
        ver = "0" if i % 5 != 0 else "1"
        chs: List[Tuple[str, List[float]]] = []
        expected_bad = 0
        for c in range(n_ch):
            mode = rng.choices(["clean", "flat", "sat", "hum"], weights=[0.65, 0.12, 0.11, 0.12])[0]
            if mode == "clean":
                chs.append((f"S{c+1}", [25.0 * math.sin(2.0 * math.pi * 10.0 * (k / 256.0) + c) for k in range(256)]))
            elif mode == "flat":
                expected_bad += 1
                chs.append((f"S{c+1}", [0.0] * 256))
            elif mode == "sat":
                expected_bad += 1
                vals = [20.0 * math.sin(2.0 * math.pi * 10.0 * (k / 256.0)) for k in range(256)]
                vals[10] = 5800.0
                chs.append((f"S{c+1}", vals))
            else:
                expected_bad += 1
                chs.append((f"S{c+1}", [90.0 * math.sin(2.0 * math.pi * 60.0 * (k / 256.0)) for k in range(256)]))

        st, _, raw = http_req(
            base_url,
            "POST",
            "/api/qc/upload-recording",
            body={"filename": f"fuzz_{i}.edf", "edf_base64": make_edf_b64(chs, version=ver)},
            headers=hdrs,
        )
        if st >= 500:
            http_500s += 1
        assert st == 200
        d = json.loads(raw.decode("utf-8"), parse_constant=lambda x: (_ for _ in ()).throw(ValueError(f"Non-finite: {x}")))
        qc = d["recording_qc"]
        pct = qc["usable_channels_pct"]
        assert math.isfinite(pct) and 0.0 <= pct <= 100.0
        assert qc["passed"] == (ver == "0" and pct >= 85.0)
        expected_max_pct = round(100.0 * (n_ch - expected_bad) / n_ch, 1)
        assert pct <= expected_max_pct + 0.1, f"EDF #{i} failed open: got {pct}% > {expected_max_pct}%"

    assert http_500s == 0
    return {"cases": cases, "http_500s": http_500s}


# ============================================================================
# 3. MUTATION TESTING (>= 5 TARGETED MUTANTS, ASSERT 100% KILL SCORE)
# ============================================================================
def _mutation_oracle() -> None:
    """Fast deterministic domain-gate oracle that MUST pass on unmutated code and fail on every mutant."""
    # 1. Flatline channel must be caught
    flat_csv = make_csv(
        {
            "Fp1": [0.0] * 32,
            "Fp2": [0.0] * 32,
            "C3": [20.0 * math.sin(i * 0.4) for i in range(32)],
            "C4": [20.0 * math.cos(i * 0.4) for i in range(32)],
        }
    )
    r_flat = sq_mod._analyze_recording_csv(flat_csv)
    assert r_flat["flatline_channels"] == 2 and r_flat["passed"] is False

    # 2. Saturated channel must be caught
    sat_csv = make_csv(
        {
            "Fp1": [20.0 * math.sin(i * 0.4) for i in range(31)] + [6000.0],
            "Fp2": [20.0 * math.cos(i * 0.4) for i in range(32)],
            "C3": [20.0 * math.sin(i * 0.5) for i in range(32)],
            "C4": [20.0 * math.cos(i * 0.5) for i in range(32)],
        }
    )
    r_sat = sq_mod._analyze_recording_csv(sat_csv)
    assert r_sat["saturated_channels"] == 1 and r_sat["passed"] is False

    # 3. 75% usable (< 85% floor) must NOT pass
    assert r_sat["usable_channels_pct"] == 75.0 and r_sat["passed"] is False

    # 4. NaN channel must NOT fail open
    nan_csv = make_csv(
        {
            "Fp1": ["NaN"] * 16,
            "Fp2": [20.0 * math.sin(i * 0.4) for i in range(16)],
        }
    )
    r_nan = sq_mod._analyze_recording_csv(nan_csv)
    assert r_nan["passed"] is False and math.isfinite(r_nan["channels"][0]["rms_uv"])

    # 5. 60Hz mains hum in EDF must be caught
    hum_edf = make_edf_b64(
        [
            ("CH1", [90.0 * math.sin(2.0 * math.pi * 60.0 * (i / 256.0)) for i in range(256)]),
            ("CH2", [20.0 * math.sin(2.0 * math.pi * 10.0 * (i / 256.0)) for i in range(256)]),
        ]
    )
    r_hum = sq_mod._analyze_edf_header_b64(hum_edf)
    assert r_hum["channels"][0]["line_noise_flag"] is True and r_hum["passed"] is False


def run_mutation_tests() -> Dict[str, Any]:
    # Sanity: unmutated code passes oracle
    _mutation_oracle()

    mutants: List[Tuple[str, Any, Any]] = []

    # Mutant 1: FLAT_RMS_UV = 0.0 (disables flatline gate)
    def m1_apply():
        orig = sq_mod.FLAT_RMS_UV
        sq_mod.FLAT_RMS_UV = 0.0
        return orig

    def m1_revert(orig):
        sq_mod.FLAT_RMS_UV = orig

    mutants.append(("M1_flatline_threshold_zeroed", m1_apply, m1_revert))

    # Mutant 2: SATURATED_UV = 1e9 (disables saturation gate)
    def m2_apply():
        orig = sq_mod.SATURATED_UV
        sq_mod.SATURATED_UV = 1e9
        return orig

    def m2_revert(orig):
        sq_mod.SATURATED_UV = orig

    mutants.append(("M2_saturated_threshold_raised", m2_apply, m2_revert))

    # Mutant 3: LINE_NOISE_RATIO = 99.0 (disables 50/60Hz mains hum gate)
    def m3_apply():
        orig = sq_mod.LINE_NOISE_RATIO
        sq_mod.LINE_NOISE_RATIO = 99.0
        return orig

    def m3_revert(orig):
        sq_mod.LINE_NOISE_RATIO = orig

    mutants.append(("M3_line_noise_ratio_bypassed", m3_apply, m3_revert))

    # Mutant 4: Pass mark lowered from 85.0% to 50.0%
    def m4_apply():
        orig = sq_mod._analyze_recording_csv

        def mutated(csv_text: str) -> Dict[str, Any]:
            res = orig(csv_text)
            res["passed"] = res["usable_channels_pct"] >= 50.0
            return res

        sq_mod._analyze_recording_csv = mutated
        return orig

    def m4_revert(orig):
        sq_mod._analyze_recording_csv = orig

    mutants.append(("M4_pass_threshold_lowered_50pct", m4_apply, m4_revert))

    # Mutant 5: NaN fail-open (accept non-finite floats in CSV as usable)
    def m5_apply():
        orig = sq_mod._analyze_recording_csv

        def mutated(csv_text: str) -> Dict[str, Any]:
            res = orig(csv_text)
            if "NaN" in csv_text:
                res["passed"] = True
                res["usable_channels_pct"] = 100.0
            return res

        sq_mod._analyze_recording_csv = mutated
        return orig

    def m5_revert(orig):
        sq_mod._analyze_recording_csv = orig

    mutants.append(("M5_nan_fail_open_bypass", m5_apply, m5_revert))

    killed = 0
    survived: List[str] = []
    for name, apply_fn, revert_fn in mutants:
        state = apply_fn()
        try:
            _mutation_oracle()
            survived.append(name)
        except AssertionError:
            killed += 1
        finally:
            revert_fn(state)

    total = len(mutants)
    kill_pct = round(100.0 * killed / total, 1)
    assert killed == total, f"Mutation testing failed: {killed}/{total} killed; survived={survived}"
    return {"killed": killed, "total": total, "kill_pct": kill_pct}


# ============================================================================
# 4. LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# ============================================================================
def run_load_tests(live: LiveServer) -> Dict[str, Any]:
    assert live.srv.request_queue_size >= 128, f"Expected request_queue_size >= 128, got {live.srv.request_queue_size}"
    hdrs = get_auth_headers(live.base_url, "t_load")
    csv_payload = {"filename": "load_8ch.csv", "csv_text": make_clean_csv(8, 32)}
    # Seed 1 run so export.pdf is ready
    st0, _, _ = http_req(live.base_url, "POST", "/api/qc/upload-recording", body=csv_payload, headers=hdrs)
    assert st0 == 200

    n_requests = 60
    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(idx: int) -> float:
        t0 = time.perf_counter()
        kind = idx % 4
        if kind == 0:
            st, _, _ = http_req(live.base_url, "GET", "/api/healthz")
        elif kind == 1:
            st, _, _ = http_req(live.base_url, "POST", "/api/qc/upload-recording", body=csv_payload, headers=hdrs)
        elif kind == 2:
            st, _, _ = http_req(live.base_url, "POST", "/api/qc/analyze", body={"dataset_name": f"load_{idx}"}, headers=hdrs)
        else:
            st, _, _ = http_req(live.base_url, "GET", "/api/qc/export.pdf", headers=hdrs)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        if st != 200:
            errors.append(f"req#{idx} kind={kind} status={st}")
        return dt_ms

    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(worker, i) for i in range(n_requests)]
        for f in as_completed(futs):
            latencies_ms.append(f.result())
    total_s = max(1e-6, time.perf_counter() - t_start)

    assert not errors, f"Load test had {len(errors)} errors: {errors[:5]}"
    latencies_ms.sort()
    p50 = round(statistics.median(latencies_ms), 2)
    p95 = round(latencies_ms[int(0.95 * (len(latencies_ms) - 1))], 2)
    rps = round(n_requests / total_s, 1)
    return {"requests": n_requests, "errors": len(errors), "p50_ms": p50, "p95_ms": p95, "req_per_s": rps, "queue_size": live.srv.request_queue_size}


# ============================================================================
# 5 & 6. FRONTEND E2E + UX/HCI TESTS VIA PLAYWRIGHT (DESKTOP 1440 + MOBILE 390)
# ============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]
    summary: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for label, vw, vh in viewports:
                ctx = browser.new_context(viewport={"width": vw, "height": vh}, accept_downloads=True)
                page = ctx.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errors.append(str(e)))

                page.goto(base_url + "/", wait_until="networkidle")
                # Wait for auto-init demo token
                page.wait_for_function("() => !document.getElementById('runBtn').disabled", timeout=10000)

                # Initial horizontal overflow & header button visibility check (catches clipped buttons even under overflow-x: clip)
                ov1 = page.evaluate("() => ({scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth})")
                assert ov1["scrollW"] <= ov1["innerW"] + 2, f"[{label}] Initial horizontal overflow: {ov1}"
                for btn_id in ("#themeBtn", "#printBtn"):
                    bb = page.locator(btn_id).bounding_box()
                    assert bb is not None and bb["x"] >= 0 and (bb["x"] + bb["width"]) <= vw + 1, f"[{label}] {btn_id} clipped off-screen: {bb} vs vw={vw}"

                # Accessibility & HCI structural audit
                hci = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                    const h1Count = headings.filter(l => l === 1).length;
                    let skipped = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skipped = true;
                    }
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    const svgsMissingLabel = svgs.filter(s => !(s.getAttribute('aria-label') || '').trim() && s.getAttribute('aria-hidden') !== 'true').length;
                    const primaryBtns = Array.from(document.querySelectorAll('button.btn, button.chip')).filter(b => b.offsetParent !== null);
                    const smallBtns = primaryBtns.filter(b => b.getBoundingClientRect().height < 36).map(b => ({id: b.id, h: b.getBoundingClientRect().height}));
                    return {mains, h1Count, skipped, svgCount: svgs.length, svgsMissingLabel, btnCount: primaryBtns.length, smallBtns};
                }""")
                assert hci["mains"] == 1, f"[{label}] Expected 1 <main>, got {hci['mains']}"
                assert hci["h1Count"] == 1, f"[{label}] Expected 1 <h1>, got {hci['h1Count']}"
                assert not hci["skipped"], f"[{label}] Heading hierarchy skipped a level!"
                assert hci["svgsMissingLabel"] == 0, f"[{label}] SVGs missing aria-label: {hci['svgsMissingLabel']}"
                assert not hci["smallBtns"], f"[{label}] Tap targets < 36px: {hci['smallBtns']}"

                # Workflow 1: Run check on default "Sample with problems"
                page.click("#runBtn")
                page.wait_for_selector("#verdict", timeout=10000)
                verdict_txt = page.inner_text("#verdict")
                assert "Needs review" in verdict_txt and "75%" in verdict_txt, f"[{label}] Unexpected verdict: {verdict_txt}"
                assert not page.is_disabled("#pdfBtn") and not page.is_disabled("#zipBtn")

                # Workflow 2: Interactive Fix List
                fix_btns = page.locator("button[data-fix]")
                assert fix_btns.count() == 2, f"[{label}] Expected 2 flagged fix tiles, got {fix_btns.count()}"
                # Check tap target height on fix tiles too
                tile_h = fix_btns.first.bounding_box()["height"]
                assert tile_h >= 36, f"[{label}] Fix tile height {tile_h} < 36px"
                fix_btns.first.click()
                assert fix_btns.first.get_attribute("aria-pressed") == "true"
                fix_say = page.inner_text("#fixSay")
                assert "87.5%" in fix_say and "clears the 85% line" in fix_say, f"[{label}] Unexpected fixSay: {fix_say}"
                page.click("#fixReset")
                assert fix_btns.first.get_attribute("aria-pressed") == "false"

                # Workflow 3: Clean sample check
                page.check('input[name="src"][value="clean"]')
                page.click("#runBtn")
                page.wait_for_function("() => (document.getElementById('verdict') || {}).innerText.includes('Passed')", timeout=10000)
                assert "100%" in page.inner_text("#verdict")

                # Workflow 4: Trial Data-Quality / Re-Book Cost Simulator
                page.click("#sq-ex-fail")
                assert "RE-BOOK NEEDED" in page.inner_text("#sq-pill")
                assert page.inner_text("#sq-ch-lbl").strip() == "68%"
                assert "var(--rust)" in page.inner_html("#sq-svg")

                page.click("#sq-ex-safe")
                assert "SESSION PASS" in page.inner_text("#sq-pill")
                assert page.inner_text("#sq-ch-lbl").strip() == "92%"
                assert "$0" in page.inner_text("#sq-room")

                # Slider interaction
                page.locator("#sq-ch").evaluate("el => { el.value = '70'; el.dispatchEvent(new Event('input', {bubbles:true})); }")
                assert page.inner_text("#sq-ch-lbl").strip() == "70%"
                assert "RE-BOOK NEEDED" in page.inner_text("#sq-pill")

                # Workflow 5: Theme toggle & Print control
                before_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                page.click("#themeBtn")
                after_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                assert before_theme != after_theme
                page.click("#themeBtn")

                page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
                page.click("#printBtn")
                assert page.evaluate("() => window.__printed") is True

                # Workflow 6: Download PDF & ZIP controls
                with page.expect_download(timeout=10000) as dl_pdf:
                    page.click("#pdfBtn")
                assert dl_pdf.value.suggested_filename.endswith(".pdf")

                with page.expect_download(timeout=10000) as dl_zip:
                    page.click("#zipBtn")
                assert dl_zip.value.suggested_filename.endswith(".zip")

                # Post-interaction horizontal overflow check
                ov2 = page.evaluate("() => ({scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth})")
                assert ov2["scrollW"] <= ov2["innerW"] + 2, f"[{label}] Post-interaction horizontal overflow: {ov2}"

                # Keyboard Tab focusability check
                page.keyboard.press("Tab")
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT", "SUMMARY", "DIV"), f"[{label}] Keyboard Tab did not focus interactive element: {focused_tag}"

                assert not console_errors, f"[{label}] Console errors: {console_errors}"
                assert not page_errors, f"[{label}] Page errors: {page_errors}"

                summary[label] = {
                    "viewport": f"{vw}x{vh}",
                    "scrollWidth": ov2["scrollW"],
                    "innerWidth": ov2["innerW"],
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "h1_count": hci["h1Count"],
                    "svg_count": hci["svgCount"],
                    "min_tap_ok": True,
                }
                ctx.close()
        finally:
            browser.close()
    return summary


def main() -> int:
    print("=== SignalQC Cloud Full 6-Dimension Audit Suite ===")
    with LiveServer() as live:
        print(f"Live ephemeral server: {live.base_url}")

        r1 = run_backend_contract_tests(live.base_url)
        print(f"[PASS] 1. Backend API & Contract: {r1['checks']} assertions, {r1['http_500s']} HTTP 500s")

        r2 = run_property_based_tests(live.base_url)
        print(f"[PASS] 2. Property-Based Fuzzing: {r2['cases']} randomized cases, {r2['http_500s']} HTTP 500s")

        r3 = run_mutation_tests()
        print(f"[PASS] 3. Mutation Testing: {r3['killed']}/{r3['total']} mutants killed ({r3['kill_pct']}%)")

        r4 = run_load_tests(live)
        print(f"[PASS] 4. Load & Concurrency: {r4['requests']} concurrent reqs, {r4['errors']} errors, queue={r4['queue_size']}, p50={r4['p50_ms']}ms, p95={r4['p95_ms']}ms, {r4['req_per_s']} req/s")

        r5 = run_playwright_e2e_and_hci(live.base_url)
        print(f"[PASS] 5&6. Playwright E2E + UX/HCI: desktop={r5['desktop']}, mobile={r5['mobile']}")

    print("=== ALL 6 DIMENSIONS PASSED 100% ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
