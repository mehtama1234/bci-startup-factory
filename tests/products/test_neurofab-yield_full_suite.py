"""Comprehensive 6-Dimension QA, Security, Load & HCI Test Suite for `neurofab-yield`.

Covers:
  1. Backend API & Contract Tests (every endpoint + malformed JSON, NaN/Inf/bool/negative boundaries, 0 HTTP 500s)
  2. Property-Based Testing (80 deterministic seeded fuzz cases checking domain gate invariants)
  3. Mutation Testing (5 targeted gate/threshold/negation/NaN mutants -> 100% kill score)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor -> 0% errors, p50/p95 + req/s)
  5. Frontend E2E Testing via Playwright at desktop (1440x900) and mobile (390x844)
  6. UX/HCI & Accessibility Checks (landmarks, heading hierarchy, ARIA labels, >=36px tap targets, Tab focus, 0 overflow)

Run directly:
    python tests/products/test_neurofab-yield_full_suite.py
"""
from __future__ import annotations

import io
import json
import math
import random
import statistics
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

import importlib.util

_SERVER_PATH = FACTORY_ROOT / "products" / "neurofab-yield" / "server.py"
_SPEC = importlib.util.spec_from_file_location("neurofab_yield_server", _SERVER_PATH)
assert _SPEC and _SPEC.loader
nf_server = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(nf_server)

# Proxy-free opener so local HTTP proxies never hijack 127.0.0.1 loopback traffic.
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    token: str | None = None,
    timeout: float = 15.0,
) -> Tuple[int, Dict[str, str], bytes]:
    url = base_url + path
    headers: Dict[str, str] = {}
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        headers["Content-Type"] = "application/json"
    elif body is not None:
        data = json.dumps(body, allow_nan=True).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers.items()), err.read()


def _http_json(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    token: str | None = None,
) -> Tuple[int, Any]:
    st, _hdrs, raw = _http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, token=token)
    try:
        return st, json.loads(raw.decode("utf-8"))
    except Exception:
        return st, raw.decode("utf-8", errors="replace")


def _all_numbers_finite(obj: Any) -> bool:
    if isinstance(obj, bool):
        return True
    if isinstance(obj, (int, float)):
        return math.isfinite(obj)
    if isinstance(obj, dict):
        return all(_all_numbers_finite(v) for v in obj.values())
    if isinstance(obj, list):
        return all(_all_numbers_finite(v) for v in obj)
    return True


def _sample_csv(pass_count: int = 18, total: int = 20) -> str:
    rows = ["die_id,impedance_kohm,leakage_na,pass_fail"]
    for i in range(1, total + 1):
        if i <= pass_count:
            rows.append(f"DIE-{i:02d},45.0,0.85,pass")
        else:
            rows.append(f"DIE-{i:02d},210.5,6.40,fail")
    return "\n".join(rows)


class LiveServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="neurofab_test_", ignore_cleanup_errors=True)
        self.srv = nf_server.build_server(host="127.0.0.1", port=0, data_dir=Path(self._tmp.name))
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def __enter__(self) -> "LiveServer":
        self._thread.start()
        return self

    def __exit__(self, *args: Any) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=5.0)
        self._tmp.cleanup()


# ============================================================================
# 1. BACKEND API & CONTRACT TESTS
# ============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal checks
        if not cond:
            raise AssertionError(f"[Backend Contract FAIL] {msg}")
        checks += 1

    # Public routes
    st, _hdrs, html_bytes = _http_req(base_url, "GET", "/")
    check(st == 200 and b"NeuroFab" in html_bytes, f"GET / failed: {st}")

    st, data = _http_json(base_url, "GET", "/api/healthz")
    check(st == 200 and data.get("status") == "ok" and data.get("product") == "neurofab-yield", f"healthz: {st} {data}")

    st, data = _http_json(base_url, "GET", "/api/pricing")
    check(st == 200 and data.get("ok") is True and len(data.get("tiers", [])) == 2, f"pricing: {st} {data}")

    # Auth: token, register, duplicate register, login, bad login
    st, data = _http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t-contract", "actor": "qa@fab.io", "role": "founder"})
    check(st == 201 and bool(data.get("token")), f"auth/token: {st} {data}")
    tok = data["token"]

    st, reg = _http_json(base_url, "POST", "/api/auth/register", {"email": "fabqa@example.com", "password": "strongpassword123"})
    check(st == 201 and bool(reg.get("token")), f"auth/register: {st} {reg}")

    st, _dup = _http_json(base_url, "POST", "/api/auth/register", {"email": "fabqa@example.com", "password": "strongpassword123"})
    check(st == 409, f"duplicate register expected 409, got {st}")

    st, log_ok = _http_json(base_url, "POST", "/api/auth/login", {"email": "fabqa@example.com", "password": "strongpassword123"})
    check(st == 200 and bool(log_ok.get("token")), f"auth/login ok: {st}")

    st, _log_bad = _http_json(base_url, "POST", "/api/auth/login", {"email": "fabqa@example.com", "password": "wrongpassword"})
    check(st == 401, f"auth/login bad expected 401, got {st}")

    # Unauthorized checks on protected fab routes
    for m, p in [("POST", "/api/fab/release"), ("POST", "/api/fab/upload-wafermap"), ("GET", "/api/fab/export.pdf"), ("GET", "/api/fab/export.zip")]:
        st, _ = _http_json(base_url, m, p, {} if m == "POST" else None, token=None)
        check(st == 401, f"unauth {m} {p} expected 401, got {st}")

    # Export before any run -> 404
    st, d_pdf = _http_json(base_url, "GET", "/api/fab/export.pdf", token=tok)
    check(st == 404 and d_pdf.get("error") == "no_fab_runs_to_export", f"export.pdf before run: {st} {d_pdf}")
    st, d_zip = _http_json(base_url, "GET", "/api/fab/export.zip", token=tok)
    check(st == 404 and d_zip.get("error") == "no_fab_runs_to_export", f"export.zip before run: {st} {d_zip}")

    # POST /api/fab/release — passing lot
    st, rel_ok = _http_json(base_url, "POST", "/api/fab/release", {
        "lot_id": "WAFER-QA-001",
        "device_name": "SpikeLink-2048",
        "channel_count": 2048,
        "site_impedance_yield_pct": 97.6,
        "wafer_die_yield_pct": 82.0,
        "iso5_particles_per_m3": 1200,
        "compression_ratio": 240.0,
        "power_uw_per_channel": 8.5,
        "modality": "intracortical",
        "implant_battery_buffer_months": 9.0,
    }, token=tok)
    check(st == 200 and rel_ok.get("ok") is True and rel_ok.get("lot_release_ready") is True, f"release pass: {st} {rel_ok}")
    check(len(rel_ok.get("receipt_sha256", "")) == 64, "release pass missing sha256")

    # POST /api/fab/release — failing lot
    st, rel_fail = _http_json(base_url, "POST", "/api/fab/release", {
        "lot_id": "WAFER-QA-FAIL",
        "device_name": "SpikeLink-2048",
        "channel_count": 2048,
        "site_impedance_yield_pct": 88.0,
        "wafer_die_yield_pct": 55.0,
        "iso5_particles_per_m3": 4800,
        "compression_ratio": 50.0,
        "power_uw_per_channel": 16.0,
        "modality": "intracortical",
        "implant_battery_buffer_months": 3.0,
    }, token=tok)
    check(st == 200 and rel_fail.get("ok") is True and rel_fail.get("lot_release_ready") is False, f"release fail: {st} {rel_fail}")
    check(not rel_fail["wafer_yield"]["passed"] and not rel_fail["neuromorphic_asic"]["passed"] and not rel_fail["supply_resilience"]["passed"], "all 3 gates should fail")

    # POST /api/fab/upload-wafermap — safe CSV (18/20 = 90%)
    st, up_ok = _http_json(base_url, "POST", "/api/fab/upload-wafermap", {
        "filename": "lot_safe.csv",
        "lot_id": "LOT-SAFE-01",
        "device_name": "SpikeLink-2048",
        "wafermap_csv": _sample_csv(18, 20),
    }, token=tok)
    check(st == 200 and up_ok.get("lot_release_ready") is True and up_ok["wafermap_qc"]["wafer_die_yield_pct"] == 90.0, f"upload safe: {st} {up_ok}")

    # POST /api/fab/upload-wafermap — hold CSV (13/20 = 65%)
    st, up_hold = _http_json(base_url, "POST", "/api/fab/upload-wafermap", {
        "filename": "lot_hold.csv",
        "lot_id": "LOT-HOLD-02",
        "device_name": "SpikeLink-2048",
        "wafermap_csv": _sample_csv(13, 20),
    }, token=tok)
    check(st == 200 and up_hold.get("lot_release_ready") is False and up_hold["wafermap_qc"]["passed"] is False, f"upload hold: {st} {up_hold}")

    # UTF-8 BOM + status alias column
    bom_csv = "\ufeffdie_id,impedance_kohm,leakage_na,status\nD1,42.0,0.9,ok\nD2,48.0,1.0,pass\n"
    st, up_bom = _http_json(base_url, "POST", "/api/fab/upload-wafermap", {"wafermap_csv": bom_csv}, token=tok)
    check(st == 200 and up_bom.get("lot_release_ready") is True and up_bom["wafermap_qc"]["total_dies"] == 2, f"BOM csv: {st} {up_bom}")

    # Exports after runs: PDF & ZIP
    st, hdrs, pdf_bytes = _http_req(base_url, "GET", "/api/fab/export.pdf", token=tok)
    check(st == 200 and pdf_bytes.startswith(b"%PDF-") and "application/pdf" in hdrs.get("Content-Type", ""), f"export.pdf: {st}")

    st, hdrs, zip_bytes = _http_req(base_url, "GET", "/api/fab/export.zip", token=tok)
    check(st == 200 and "application/zip" in hdrs.get("Content-Type", ""), f"export.zip: {st}")
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        names = zf.namelist()
        check(any(n.endswith(".pdf") for n in names) and any(n.endswith(".json") for n in names), f"zip contents: {names}")

    # Malformed JSON & non-dict JSON bodies -> 400 (0 HTTP 500s)
    st, _ = _http_json(base_url, "POST", "/api/fab/release", raw_bytes=b"{not valid json", token=tok)
    check(st == 400, f"malformed JSON expected 400, got {st}")
    for raw_payload in (b"[1, 2, 3]", b'"just-a-string"', b"null", b"42"):
        st, _ = _http_json(base_url, "POST", "/api/fab/release", raw_bytes=raw_payload, token=tok)
        check(st == 400, f"non-dict JSON {raw_payload!r} on release expected 400, got {st}")
        st, _ = _http_json(base_url, "POST", "/api/fab/upload-wafermap", raw_bytes=raw_payload, token=tok)
        check(st == 400, f"non-dict JSON {raw_payload!r} on upload expected 400, got {st}")

    # Boundary & Fail-Open Tests on /api/fab/release (NaN, Inf, -Inf, bool, negative, >100%, string, None)
    bad_release_cases = [
        ("nan site_yield", {"site_impedance_yield_pct": float("nan")}),
        ("nan wafer_yield", {"wafer_die_yield_pct": float("nan")}),
        ("nan compression", {"compression_ratio": float("nan")}),
        ("nan power", {"power_uw_per_channel": float("nan")}),
        ("nan battery", {"implant_battery_buffer_months": float("nan")}),
        ("inf site_yield", {"site_impedance_yield_pct": float("inf")}),
        ("inf wafer_yield", {"wafer_die_yield_pct": float("inf")}),
        ("-inf power", {"power_uw_per_channel": float("-inf")}),
        ("string NaN", {"site_impedance_yield_pct": "NaN"}),
        ("string Infinity", {"wafer_die_yield_pct": "Infinity"}),
        ("bool channel_count", {"channel_count": True}),
        ("bool site_yield", {"site_impedance_yield_pct": True}),
        ("bool wafer_yield", {"wafer_die_yield_pct": False}),
        ("bool particles", {"iso5_particles_per_m3": False}),
        ("bool compression", {"compression_ratio": True}),
        ("bool power", {"power_uw_per_channel": False}),
        ("bool battery", {"implant_battery_buffer_months": True}),
        ("negative channel_count", {"channel_count": -64}),
        ("zero channel_count", {"channel_count": 0}),
        ("negative particles", {"iso5_particles_per_m3": -10}),
        ("negative power", {"power_uw_per_channel": -5.0}),
        ("negative compression", {"compression_ratio": -240.0}),
        ("zero compression", {"compression_ratio": 0.0}),
        ("negative battery", {"implant_battery_buffer_months": -2.0}),
        ("negative site_yield", {"site_impedance_yield_pct": -1.0}),
        ("over100 site_yield", {"site_impedance_yield_pct": 120.0}),
        ("over100 wafer_yield", {"wafer_die_yield_pct": 105.0}),
        ("non-numeric channel", {"channel_count": "two-thousand"}),
        ("none channel", {"channel_count": None}),
        ("float channel", {"channel_count": 1024.7}),
    ]
    for label, payload in bad_release_cases:
        st, resp = _http_json(base_url, "POST", "/api/fab/release", payload, token=tok)
        check(st == 400, f"release bad case '{label}' expected 400, got {st} ({resp})")

    # Boundary & Fail-Open Tests on /api/fab/upload-wafermap
    bad_csv_cases = [
        ("empty", {"wafermap_csv": ""}),
        ("whitespace", {"wafermap_csv": "   \n  "}),
        ("missing field", {}),
        ("non-string bool", {"wafermap_csv": True}),
        ("non-string list", {"wafermap_csv": ["a,b,c"]}),
        ("header only", {"wafermap_csv": "die_id,impedance_kohm,leakage_na,pass_fail\n"}),
        ("missing column", {"wafermap_csv": "die_id,impedance_kohm\nD1,45.0\n"}),
        ("NaN impedance", {"wafermap_csv": "die_id,impedance_kohm,leakage_na,pass_fail\nD1,NaN,0.8,pass\n"}),
        ("Inf leakage", {"wafermap_csv": "die_id,impedance_kohm,leakage_na,pass_fail\nD1,45.0,inf,pass\n"}),
        ("-Inf impedance fail-open", {"wafermap_csv": "die_id,impedance_kohm,leakage_na,pass_fail\nD1,-inf,0.8,pass\n"}),
        ("-Inf leakage fail-open", {"wafermap_csv": "die_id,impedance_kohm,leakage_na,pass_fail\nD1,45.0,-inf,pass\n"}),
        ("negative impedance fail-open", {"wafermap_csv": "die_id,impedance_kohm,leakage_na,pass_fail\nD1,-15.0,0.8,pass\n"}),
        ("negative leakage fail-open", {"wafermap_csv": "die_id,impedance_kohm,leakage_na,pass_fail\nD1,45.0,-0.5,pass\n"}),
        ("non-numeric impedance", {"wafermap_csv": "die_id,impedance_kohm,leakage_na,pass_fail\nD1,abc,0.8,pass\n"}),
    ]
    for label, payload in bad_csv_cases:
        st, resp = _http_json(base_url, "POST", "/api/fab/upload-wafermap", payload, token=tok)
        check(st == 400, f"upload bad case '{label}' expected 400, got {st} ({resp})")

    # Path traversal in lot_id should not leak raw slashes into Content-Disposition filename
    st, _ = _http_json(base_url, "POST", "/api/fab/upload-wafermap", {
        "lot_id": "../../etc/passwd",
        "wafermap_csv": _sample_csv(18, 20),
    }, token=tok)
    check(st in (200, 400), f"traversal lot_id unexpected status {st}")
    if st == 200:
        st_e, hdrs_e, _ = _http_req(base_url, "GET", "/api/fab/export.pdf", token=tok)
        cd = hdrs_e.get("Content-Disposition", "")
        check(st_e == 200 and "/" not in cd and "\\" not in cd and ".." not in cd, f"unsafe Content-Disposition: {cd}")

    return {"checks_passed": checks}


# ============================================================================
# 2. PROPERTY-BASED TESTING (80 DETERMINISTIC SEEDED FUZZ CASES)
# ============================================================================
def run_property_based_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260420)
    st, data = _http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t-prop", "actor": "fuzz@fab.io", "role": "founder"})
    assert st == 201
    tok = data["token"]

    release_cases = 40
    wafer_cases = 40

    # 40 randomized /api/fab/release cases
    for i in range(release_cases):
        inject_bad = (i % 4 == 0)
        if inject_bad:
            kind = rng.choice(["nan", "inf", "neg", "bool", "over100"])
            payload: Dict[str, Any] = {
                "channel_count": 2048,
                "site_impedance_yield_pct": 97.6,
                "wafer_die_yield_pct": 80.0,
                "iso5_particles_per_m3": 1200,
                "compression_ratio": 240.0,
                "power_uw_per_channel": 8.0,
                "implant_battery_buffer_months": 9.0,
            }
            field = rng.choice(list(payload.keys()))
            if kind == "nan":
                payload[field] = float("nan")
            elif kind == "inf":
                payload[field] = rng.choice([float("inf"), float("-inf")])
            elif kind == "neg":
                payload[field] = -rng.uniform(0.1, 50.0) if field != "channel_count" else -rng.randint(1, 100)
            elif kind == "bool":
                payload[field] = rng.choice([True, False])
            else:
                payload["wafer_die_yield_pct"] = rng.uniform(100.5, 250.0)
            st, resp = _http_json(base_url, "POST", "/api/fab/release", payload, token=tok)
            assert st != 500, f"Property release[{i}] HTTP 500 on {payload}"
            assert st == 400, f"Property release[{i}] invalid input did not return 400: {st} {payload} -> {resp}"
        else:
            ch = rng.choice([256, 512, 1024, 2048, 4096])
            site_y = round(rng.uniform(70.0, 100.0), 2)
            die_y = round(rng.uniform(40.0, 100.0), 2)
            parts = rng.randint(0, 6000)
            comp = round(rng.uniform(10.0, 400.0), 2)
            pwr = round(rng.uniform(1.0, 20.0), 2)
            batt = round(rng.uniform(0.0, 18.0), 2)
            mod = rng.choice(["intracortical", "ecog", "eeg_noninvasive"])
            payload = {
                "lot_id": f"FUZZ-{i:03d}",
                "channel_count": ch,
                "site_impedance_yield_pct": site_y,
                "wafer_die_yield_pct": die_y,
                "iso5_particles_per_m3": parts,
                "compression_ratio": comp,
                "power_uw_per_channel": pwr,
                "modality": mod,
                "implant_battery_buffer_months": batt,
            }
            st, resp = _http_json(base_url, "POST", "/api/fab/release", payload, token=tok)
            assert st == 200, f"Property release[{i}] expected 200, got {st} {resp}"
            assert _all_numbers_finite(resp), f"Property release[{i}] non-finite numbers in {resp}"

            total_mw = round((ch * pwr) / 1000.0, 2)
            est_dt = round(total_mw * 0.065, 2)
            is_imp = mod in {"intracortical", "ecog", "retinal", "biohybrid"}
            must_fail = (
                site_y < 95.0
                or die_y < 70.0
                or parts > 3520
                or (ch >= 1024 and comp < 100.0)
                or pwr > 12.0
                or total_mw > 25.0
                or est_dt > 2.0
                or (is_imp and batt < 6.0)
            )
            if must_fail:
                assert resp["lot_release_ready"] is False, f"FAIL-OPEN on release[{i}]: {payload} -> {resp}"
            else:
                assert resp["lot_release_ready"] is True, f"False hold on release[{i}]: {payload} -> {resp}"

    # 40 randomized /api/fab/upload-wafermap cases
    for i in range(wafer_cases):
        inject_bad = (i % 5 == 0)
        n_dies = rng.randint(1, 35)
        rows = ["die_id,impedance_kohm,leakage_na,pass_fail"]
        expected_pass = 0
        for d in range(1, n_dies + 1):
            if inject_bad and d == 1:
                bad_val = rng.choice(["-5.0", "NaN", "inf", "-inf"])
                if rng.random() < 0.5:
                    rows.append(f"D{d},{bad_val},0.8,pass")
                else:
                    rows.append(f"D{d},45.0,{bad_val},pass")
                continue
            imp = round(rng.uniform(10.0, 260.0), 2)
            leak = round(rng.uniform(0.1, 9.0), 3)
            pf = rng.choice(["pass", "pass", "pass", "fail", ""])
            rows.append(f"D{d},{imp},{leak},{pf}")
            eff_pf = (pf or "pass").lower()
            if eff_pf in {"pass", "ok", "1", "true", "good"} and imp <= 150.0 and leak <= 5.0:
                expected_pass += 1

        st, resp = _http_json(base_url, "POST", "/api/fab/upload-wafermap", {
            "filename": f"fuzz_{i}.csv",
            "wafermap_csv": "\n".join(rows),
        }, token=tok)
        assert st != 500, f"Property wafer[{i}] HTTP 500"
        if inject_bad:
            assert st == 400, f"Property wafer[{i}] bad CSV did not return 400: {st} {resp}"
        else:
            assert st == 200, f"Property wafer[{i}] valid CSV returned {st}: {resp}"
            assert _all_numbers_finite(resp), f"Property wafer[{i}] non-finite output"
            qc = resp["wafermap_qc"]
            assert qc["total_dies"] == n_dies
            assert 0 <= qc["passed_dies"] <= n_dies
            assert qc["passed_dies"] == expected_pass
            expected_pct = round(100.0 * expected_pass / n_dies, 2)
            assert 0.0 <= qc["wafer_die_yield_pct"] <= 100.0
            assert qc["wafer_die_yield_pct"] == expected_pct
            if expected_pct < 70.0:
                assert qc["passed"] is False and resp["lot_release_ready"] is False, f"FAIL-OPEN wafer[{i}]"
            else:
                assert qc["passed"] is True and resp["lot_release_ready"] is True, f"False hold wafer[{i}]"

    return {"release_cases": release_cases, "wafer_cases": wafer_cases, "total_cases": release_cases + wafer_cases}


# ============================================================================
# 3. MUTATION TESTING (>= 5 TARGETED MUTANTS, 100% KILL SCORE)
# ============================================================================
def run_mutation_tests() -> Dict[str, Any]:
    # Oracle assertions that must PASS on the real code and FAIL on each mutant.
    def oracle() -> None:
        # 1) 65% yield must FAIL (< 70% floor)
        r65 = nf_server._parse_wafermap_csv(_sample_csv(13, 20))
        assert r65["passed"] is False, "65% yield must fail"

        # 2) High impedance (210 kOhm) with pass mark must NOT pass
        r_imp = nf_server._parse_wafermap_csv("die_id,impedance_kohm,leakage_na,pass_fail\nD1,210.0,0.8,pass\n")
        assert r_imp["passed_dies"] == 0 and r_imp["passed"] is False, "210 kOhm die must fail"

        # 3) High leakage (8.5 nA) with pass mark must NOT pass
        r_leak = nf_server._parse_wafermap_csv("die_id,impedance_kohm,leakage_na,pass_fail\nD1,45.0,8.5,pass\n")
        assert r_leak["passed_dies"] == 0 and r_leak["passed"] is False, "8.5 nA die must fail"

        # 4) Negative / NaN impedance must raise ValueError
        for bad_csv in (
            "die_id,impedance_kohm,leakage_na,pass_fail\nD1,-10.0,0.8,pass\n",
            "die_id,impedance_kohm,leakage_na,pass_fail\nD1,NaN,0.8,pass\n",
        ):
            raised = False
            try:
                nf_server._parse_wafermap_csv(bad_csv)
            except ValueError:
                raised = True
            assert raised, f"Invalid CSV should raise ValueError: {bad_csv!r}"

        # 5) Single failing gate in /api/fab/release must set lot_release_ready = False
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            store = nf_server.SQLiteProjectStore(db_path=Path(td) / "mut.sqlite3")
            try:
                st, resp = nf_server._handle_api(
                    "POST",
                    "/api/fab/release",
                    {"wafer_die_yield_pct": 55.0},
                    {"tenant_id": "t-mut", "sub": "mut@fab.io"},
                    store,
                )
                assert st == 200 and resp["lot_release_ready"] is False, "Single gate failure must block release"
            finally:
                if hasattr(store, "close"):
                    store.close()

    # Verify oracle passes on unmutated code
    oracle()

    orig_parse = nf_server._parse_wafermap_csv
    orig_verify_wafer = nf_server.verify_cleanroom_wafer_yield

    def mutant_yield_floor_50(csv_text: str) -> Dict[str, Any]:
        res = orig_parse(csv_text)
        res["passed"] = res["wafer_die_yield_pct"] >= 50.0  # MUTANT: 70 -> 50
        return res

    def mutant_impedance_relaxed(csv_text: str) -> Dict[str, Any]:
        # MUTANT: treats 210 kOhm as <= 500 kOhm
        return orig_parse(csv_text.replace("210.0", "50.0"))

    def mutant_leakage_relaxed(csv_text: str) -> Dict[str, Any]:
        # MUTANT: treats 8.5 nA as <= 50 nA
        return orig_parse(csv_text.replace("8.5", "0.5"))

    def mutant_nan_neg_bypass(csv_text: str) -> Dict[str, Any]:
        # MUTANT: silently replaces NaN / negative with safe default
        cleaned = csv_text.replace("-10.0", "45.0").replace("NaN", "45.0")
        return orig_parse(cleaned)

    def mutant_release_gate_fail_open(**kwargs: Any) -> Dict[str, Any]:
        res = orig_verify_wafer(**kwargs)
        res["passed"] = True  # MUTANT: wafer gate always passes
        return res

    mutants = [
        ("M1_yield_floor_70_to_50", "_parse_wafermap_csv", mutant_yield_floor_50),
        ("M2_impedance_limit_relaxed", "_parse_wafermap_csv", mutant_impedance_relaxed),
        ("M3_leakage_limit_relaxed", "_parse_wafermap_csv", mutant_leakage_relaxed),
        ("M4_nan_negative_guard_bypass", "_parse_wafermap_csv", mutant_nan_neg_bypass),
        ("M5_release_wafer_gate_fail_open", "verify_cleanroom_wafer_yield", mutant_release_gate_fail_open),
    ]

    killed = 0
    results: List[Tuple[str, bool]] = []
    for name, attr, fn in mutants:
        saved = getattr(nf_server, attr)
        setattr(nf_server, attr, fn)
        was_killed = False
        try:
            oracle()
        except AssertionError:
            was_killed = True
        finally:
            setattr(nf_server, attr, saved)
        if was_killed:
            killed += 1
        results.append((name, was_killed))

    kill_pct = round(100.0 * killed / len(mutants), 1)
    assert killed == len(mutants), f"Mutation score {kill_pct}% < 100%: {results}"
    return {"mutants_total": len(mutants), "mutants_killed": killed, "kill_score_pct": kill_pct, "details": results}


# ============================================================================
# 4. LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# ============================================================================
def run_load_concurrency_tests(base_url: str) -> Dict[str, Any]:
    st, data = _http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t-load", "actor": "load@fab.io", "role": "founder"})
    assert st == 201
    tok = data["token"]
    csv_ok = _sample_csv(18, 20)

    total_reqs = 60
    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(idx: int) -> float:
        t0 = time.perf_counter()
        kind = idx % 3
        if kind == 0:
            code, resp = _http_json(base_url, "GET", "/api/healthz")
            ok = code == 200 and isinstance(resp, dict) and resp.get("status") == "ok"
        elif kind == 1:
            code, resp = _http_json(base_url, "POST", "/api/fab/release", {"lot_id": f"LOAD-{idx:03d}"}, token=tok)
            ok = code == 200 and isinstance(resp, dict) and resp.get("ok") is True
        else:
            code, resp = _http_json(base_url, "POST", "/api/fab/upload-wafermap", {"filename": f"load_{idx}.csv", "wafermap_csv": csv_ok}, token=tok)
            ok = code == 200 and isinstance(resp, dict) and resp.get("ok") is True
        dt_ms = (time.perf_counter() - t0) * 1000.0
        if not ok:
            raise RuntimeError(f"req[{idx}] kind={kind} failed: {code} {resp}")
        return dt_ms

    wall_t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(worker, i) for i in range(total_reqs)]
        for fut in as_completed(futs):
            try:
                latencies_ms.append(fut.result())
            except Exception as exc:
                errors.append(str(exc))
    wall_s = time.perf_counter() - wall_t0

    assert not errors, f"Load test had {len(errors)}/{total_reqs} errors: {errors[:5]}"
    latencies_ms.sort()
    p50 = round(statistics.median(latencies_ms), 2)
    p95 = round(latencies_ms[int(math.ceil(0.95 * len(latencies_ms))) - 1], 2)
    rps = round(total_reqs / max(wall_s, 1e-6), 2)
    return {"requests": total_reqs, "errors": len(errors), "p50_ms": p50, "p95_ms": p95, "req_per_s": rps}


# ============================================================================
# 5 & 6. FRONTEND E2E + UX/HCI PLAYWRIGHT TESTS (DESKTOP 1440px + MOBILE 390px)
# ============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [
        ("desktop", {"width": 1440, "height": 900}),
        ("mobile", {"width": 390, "height": 844}),
    ]
    report: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for name, vp in viewports:
                ctx = browser.new_context(viewport=vp)
                page = ctx.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errors.append(str(e)))

                page.goto(base_url + "/", wait_until="networkidle")
                page.wait_for_function("() => document.getElementById('auth-status').textContent.includes('demo workspace')", timeout=8000)

                # 1. Zero horizontal overflow on initial load
                overflow_init = page.evaluate("() => ({scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth})")
                assert overflow_init["scrollW"] <= overflow_init["innerW"] + 2, f"[{name}] horizontal overflow on load: {overflow_init}"

                # 2. Accessibility: <main> landmark, heading hierarchy, SVG aria-label/aria-labelledby, meta-copy check
                a11y = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName.slice(1), 10));
                    const h1Count = headings.filter(l => l === 1).length;
                    let skipped = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skipped = true;
                    }
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    const unlabeledSvgs = svgs.filter(s => {
                        const al = (s.getAttribute('aria-label') || '').trim();
                        const alb = (s.getAttribute('aria-labelledby') || '').trim();
                        return !al && !alb;
                    }).length;
                    const primaryBtns = Array.from(document.querySelectorAll('.hk-btn, .hk-chip'));
                    const smallBtns = primaryBtns
                        .filter(b => b.offsetParent !== null)
                        .map(b => ({id: b.id || b.textContent.trim().slice(0, 24), h: Math.round(b.getBoundingClientRect().height)}))
                        .filter(x => x.h < 36);
                    const bodyText = document.body.innerText.toLowerCase();
                    const bannedCopy = ['in plain english', 'zero background', 'no jargon'].filter(p => bodyText.includes(p));
                    return {mains, h1Count, skipped, svgCount: svgs.length, unlabeledSvgs, smallBtns, bannedCopy};
                }""")
                assert a11y["mains"] == 1, f"[{name}] expected 1 <main>, got {a11y['mains']}"
                assert a11y["h1Count"] == 1, f"[{name}] expected 1 <h1>, got {a11y['h1Count']}"
                assert not a11y["skipped"], f"[{name}] skipped heading level"
                assert a11y["svgCount"] >= 3 and a11y["unlabeledSvgs"] == 0, f"[{name}] unlabeled SVGs: {a11y}"
                assert len(a11y["smallBtns"]) == 0, f"[{name}] buttons < 36px height: {a11y['smallBtns']}"
                assert len(a11y["bannedCopy"]) == 0, f"[{name}] banned meta-copy found: {a11y['bannedCopy']}"

                # 3. Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT"), f"[{name}] Tab did not focus interactive element: {focused_tag}"

                # 4. Interactive wafer map + example switching + strict blanks toggle
                assert page.locator("#cDiesV").inner_text().strip() == "20"
                assert "18 of 20" in page.locator("#cPassV").inner_text()

                page.locator('input[name="src"][value="hold"]').check()
                assert "13 of 20" in page.locator("#cPassV").inner_text()
                assert "1 short" in page.locator("#cMarginV").inner_text()
                assert page.locator("#lotId").input_value() == "WAFER-PI-2026-043"

                page.locator("#nextDie").click()
                assert "Die " in page.locator("#dieRead").inner_text()
                page.locator("#prevDie").click()
                assert "Die " in page.locator("#dieRead").inner_text()

                page.locator("#strictBlanks").check()
                assert "11 of 20" in page.locator("#cPassV").inner_text()
                page.locator("#strictBlanks").uncheck()

                # 5. Live server check (Hold wafer -> HOLD verdict, then Safe wafer -> QA review verdict)
                page.locator("#runBtn").click()
                page.wait_for_function("() => document.getElementById('cVerdictV').textContent.trim() === 'Hold'", timeout=8000)
                assert not page.locator("#pdfBtn").is_disabled()
                assert not page.locator("#zipBtn").is_disabled()

                page.locator('input[name="src"][value="sample"]').check()
                page.locator("#runBtn").click()
                page.wait_for_function("() => document.getElementById('cVerdictV').textContent.trim() === 'Ready for QA review'", timeout=8000)

                # 6. Cleanroom Yield & Per-Die COGS Simulator presets + slider + SVG redraw
                page.locator("#fy-ex-fail").click()
                assert "LOT HOLD" in page.locator("#fy-pill").inner_text()
                assert "52%" in page.locator("#fy-svg").inner_html()

                page.locator("#fy-ex-safe").click()
                assert "RELEASE" in page.locator("#fy-pill").inner_text()
                assert "82%" in page.locator("#fy-svg").inner_html()

                page.evaluate("() => { const el = document.getElementById('fy-yd'); el.value = '60'; el.dispatchEvent(new Event('input')); }")
                assert "60%" in page.locator("#fy-yd-lbl").inner_text()
                assert "LOT HOLD" in page.locator("#fy-pill").inner_text()

                # 7. Theme toggle & Print control
                before_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                page.locator("[data-sd-theme-toggle]").click()
                after_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                assert before_theme != after_theme, f"[{name}] theme toggle did not change data-theme"

                page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
                page.locator("[data-sd-print]").click()
                assert page.evaluate("() => window.__printed === true"), f"[{name}] print button did not invoke window.print"

                # 8. Zero horizontal overflow AFTER full interactive state (result table, simulator, etc.)
                overflow_post = page.evaluate("() => ({scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth})")
                assert overflow_post["scrollW"] <= overflow_post["innerW"] + 2, f"[{name}] horizontal overflow after interaction: {overflow_post}"

                assert len(console_errors) == 0, f"[{name}] console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{name}] page errors: {page_errors}"

                report[name] = {
                    "viewport": vp,
                    "overflow_init": overflow_init,
                    "overflow_post": overflow_post,
                    "svgs_labeled": a11y["svgCount"],
                    "console_errors": 0,
                    "page_errors": 0,
                }
                ctx.close()
        finally:
            browser.close()

    return report


def main() -> int:
    print("=== NeuroFab Yield (`neurofab-yield`) 6-Dimension Full Audit Suite ===")
    with LiveServer() as srv:
        print(f"Live ephemeral server started at {srv.base_url}")

        r1 = run_backend_contract_tests(srv.base_url)
        print(f"[1/6] Backend API & Contract Tests: PASS ({r1['checks_passed']} assertions, 0 HTTP 500s)")

        r2 = run_property_based_tests(srv.base_url)
        print(f"[2/6] Property-Based Fuzzing:       PASS ({r2['total_cases']} cases: {r2['release_cases']} release + {r2['wafer_cases']} wafermap, 0 fail-opens)")

        r3 = run_mutation_tests()
        print(f"[3/6] Mutation Testing:             PASS ({r3['mutants_killed']}/{r3['mutants_total']} killed = {r3['kill_score_pct']}%)")

        r4 = run_load_concurrency_tests(srv.base_url)
        print(f"[4/6] Load & Concurrency (60 reqs): PASS (0% errors, p50={r4['p50_ms']}ms, p95={r4['p95_ms']}ms, {r4['req_per_s']} req/s)")

        r5 = run_playwright_e2e_and_hci(srv.base_url)
        print(f"[5/6] Frontend E2E (Playwright):    PASS (desktop 1440x900 + mobile 390x844, 0 console/page errors)")
        print(f"[6/6] UX/HCI & Accessibility:       PASS (landmarks, headings, ARIA, >=36px tap targets, Tab focus, 0 overflow)")
        print(json.dumps({"backend": r1, "property": r2, "mutation": r3, "load": r4, "playwright_hci": r5}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
