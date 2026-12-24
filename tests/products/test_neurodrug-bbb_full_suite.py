"""Full 6-Dimension QA, Security, Property, Mutation, Load & HCI Suite for Product #21: neurodrug-bbb.

Runnable directly:
    python tests/products/test_neurodrug-bbb_full_suite.py
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import hmac
import importlib.util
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
from pathlib import Path
from typing import Any, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

SERVER_PATH = FACTORY_ROOT / "products" / "neurodrug-bbb" / "server.py"
INDEX_PATH = FACTORY_ROOT / "products" / "neurodrug-bbb" / "index.html"


def _load_product_module():
    spec = importlib.util.spec_from_file_location("neurodrug_bbb_server", SERVER_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MOD = _load_product_module()
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _http_request(
    url: str,
    method: str = "GET",
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, Any], bytes]:
    hdrs = dict(headers or {})
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            raw = resp.read()
            parsed = _try_json(raw)
            return resp.status, parsed, raw
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        parsed = _try_json(raw)
        return exc.code, parsed, raw


def _try_json(raw: bytes) -> Dict[str, Any]:
    try:
        val = json.loads(raw.decode("utf-8"))
        return val if isinstance(val, dict) else {"_raw": val}
    except Exception:
        return {}


class EphemeralServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="neurodrug_bbb_test_")
        self.data_dir = Path(self._tmp.name)
        self.srv = MOD.build_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=5.0)
        self._tmp.cleanup()


# =====================================================================
# DIMENSION A: Backend API & Contract Tests
# =====================================================================
def run_backend_contract_tests(base_url: str) -> int:
    checks = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal checks
        if not cond:
            raise AssertionError(f"[Backend Contract] {msg}")
        checks += 1

    # 1. Static / Health / Pricing / 404
    st, _, raw = _http_request(f"{base_url}/")
    check(st == 200 and b"NeuroDrug" in raw, f"GET / failed: {st}")

    st, _, raw = _http_request(f"{base_url}/app")
    check(st == 200 and b"NeuroDrug" in raw, f"GET /app failed: {st}")

    st, data, _ = _http_request(f"{base_url}/api/healthz")
    check(st == 200 and data.get("status") == "ok" and data.get("product") == "neurodrug-bbb", f"healthz failed: {st} {data}")

    st, data, _ = _http_request(f"{base_url}/api/pricing")
    check(st == 200 and data.get("ok") is True and len(data.get("tiers", [])) == 2, f"pricing failed: {st} {data}")

    # 2. Auth endpoints
    st, tok_data, _ = _http_request(
        f"{base_url}/api/auth/token",
        method="POST",
        body={"tenant_id": "bbb_qa", "actor": "qa@neurodrug.io", "role": "founder"},
    )
    check(st == 201 and tok_data.get("ok") is True and bool(tok_data.get("token")), f"token failed: {st} {tok_data}")
    token = tok_data["token"]
    auth_hdr = {"Authorization": f"Bearer {token}"}

    st, reg_data, _ = _http_request(
        f"{base_url}/api/auth/register",
        method="POST",
        body={"email": "nurse@trial.org", "password": "StrongPassword!123", "tenant_id": "bbb_reg"},
    )
    check(st == 201 and reg_data.get("ok") is True and bool(reg_data.get("token")), f"register failed: {st} {reg_data}")

    st, login_data, _ = _http_request(
        f"{base_url}/api/auth/login",
        method="POST",
        body={"email": "nurse@trial.org", "password": "StrongPassword!123"},
    )
    check(st == 200 and login_data.get("ok") is True and bool(login_data.get("token")), f"login failed: {st} {login_data}")

    # 3. Billing checkout & webhook signature verification
    st, chk_data, _ = _http_request(
        f"{base_url}/api/billing/checkout",
        method="POST",
        body={"plan_id": "bbb_pro", "email": "buyer@trial.org"},
    )
    check(st == 201 and chk_data.get("ok") is True and chk_data.get("plan_id") == "bbb_pro", f"checkout failed: {st}")

    wh_payload = json.dumps({"type": "checkout.session.completed"}).encode("utf-8")
    good_sig = hmac.new(b"whsec_dev_neurodrug-bbb", wh_payload, hashlib.sha256).hexdigest()
    st, _, _ = _http_request(
        f"{base_url}/api/billing/webhook",
        method="POST",
        raw_bytes=wh_payload,
        headers={"X-Stripe-Signature": "bad_sig"},
    )
    check(st == 400, f"bad webhook sig should be 400, got {st}")

    st, wh_ok, _ = _http_request(
        f"{base_url}/api/billing/webhook",
        method="POST",
        raw_bytes=wh_payload,
        headers={"X-Stripe-Signature": good_sig},
    )
    check(st == 200 and wh_ok.get("received") is True, f"good webhook failed: {st} {wh_ok}")

    # 4. Unauthorized verify & unknown route
    st, _, _ = _http_request(f"{base_url}/api/bbb/verify", method="POST", body={"mechanical_index_mi": 0.55})
    check(st == 401, f"unauth verify should be 401, got {st}")

    st, _, _ = _http_request(f"{base_url}/api/unknown", method="GET", headers=auth_hdr)
    check(st == 404, f"unknown route should be 404, got {st}")

    # 5. Core domain endpoint: safe, boundary, fail, skip_eeg
    st, safe_res, _ = _http_request(
        f"{base_url}/api/bbb/verify",
        method="POST",
        headers=auth_hdr,
        body={
            "device_name": "BarrierSonix-9",
            "mechanical_index_mi": 0.55,
            "pcd_broadband_emission_db": 1.8,
            "test_retest_icc": 0.88,
        },
    )
    check(
        st == 200
        and safe_res.get("ok") is True
        and safe_res.get("bbb_ready") is True
        and len(str(safe_res.get("receipt_sha256", ""))) == 64
        and bool(safe_res.get("run_id")),
        f"safe verify failed: {st} {safe_res}",
    )
    run_id = safe_res["run_id"]

    # Exact lower/upper pass boundaries
    for mi_val, pcd_val, icc_val, exp in [
        (0.30, 3.5, 0.80, True),
        (0.80, 0.0, 1.00, True),
        (0.2999, 1.0, 0.90, False),
        (0.8001, 1.0, 0.90, False),
        (0.55, 3.5001, 0.90, False),
        (0.55, 1.8, 0.7999, False),
    ]:
        st, res, _ = _http_request(
            f"{base_url}/api/bbb/verify",
            method="POST",
            headers=auth_hdr,
            body={
                "device_name": "BoundaryRig",
                "mechanical_index_mi": mi_val,
                "pcd_broadband_emission_db": pcd_val,
                "test_retest_icc": icc_val,
            },
        )
        check(st == 200 and res.get("bbb_ready") is exp, f"boundary ({mi_val},{pcd_val},{icc_val}) expected {exp}, got {st} {res}")

    # skip_eeg=True should allow bbb_ready=True when BBB passes even if ICC is below 0.80
    st, skip_res, _ = _http_request(
        f"{base_url}/api/bbb/verify",
        method="POST",
        headers=auth_hdr,
        body={
            "device_name": "SkipEEGRig",
            "mechanical_index_mi": 0.55,
            "pcd_broadband_emission_db": 1.8,
            "test_retest_icc": 0.50,
            "skip_eeg": True,
        },
    )
    check(st == 200 and skip_res.get("bbb_ready") is True and skip_res.get("skip_eeg") is True, f"skip_eeg failed: {st} {skip_res}")

    # 6. Enterprise routes (usage, history, verify receipt, API keys)
    st, usage_res, _ = _http_request(f"{base_url}/api/usage", headers=auth_hdr)
    check(st == 200 and usage_res.get("ok") is True, f"usage failed: {st}")

    st, hist_res, _ = _http_request(f"{base_url}/api/runs/history", headers=auth_hdr)
    check(st == 200 and hist_res.get("count", 0) >= 1, f"history failed: {st} {hist_res}")

    st, ver_res, _ = _http_request(f"{base_url}/api/runs/{run_id}/verify", headers=auth_hdr)
    check(st == 200 and ver_res.get("integrity_valid") is True, f"receipt verify failed: {st} {ver_res}")

    st, key_res, _ = _http_request(f"{base_url}/api/keys", method="POST", headers=auth_hdr, body={"label": "QA Key"})
    check(st == 201 and key_res.get("ok") is True, f"key create failed: {st}")
    key_id = key_res["key"]["key_id"]
    st, del_res, _ = _http_request(f"{base_url}/api/keys/{key_id}", method="DELETE", headers=auth_hdr)
    check(st == 200 and del_res.get("revoked") is True, f"key revoke failed: {st}")

    # 7. Malformed / Non-dict / Non-finite / Bool / Negative / Empty boundary inputs -> MUST be 400 (0 HTTP 500s)
    bad_raw_payloads = [
        b"{not valid json",
        b"[1, 2, 3]",
        b'"just a string"',
        b"12345",
        b"true",
        b"null",
        b'{"mechanical_index_mi": NaN, "pcd_broadband_emission_db": 1.8, "test_retest_icc": 0.88}',
        b'{"mechanical_index_mi": Infinity, "pcd_broadband_emission_db": 1.8, "test_retest_icc": 0.88}',
        b'{"mechanical_index_mi": 0.55, "pcd_broadband_emission_db": -Infinity, "test_retest_icc": 0.88}',
        b'{"mechanical_index_mi": 0.55, "pcd_broadband_emission_db": 1.8, "test_retest_icc": NaN}',
    ]
    for raw_bad in bad_raw_payloads:
        st, _, _ = _http_request(f"{base_url}/api/bbb/verify", method="POST", headers=auth_hdr, raw_bytes=raw_bad)
        check(st == 400, f"raw bad payload {raw_bad!r} returned {st}, expected 400")

    # Non-dict JSON on /api/auth/token must also return 400, never 500
    for raw_bad in [b"[1,2]", b"null", b'{"tenant_id": NaN}']:
        st, _, _ = _http_request(f"{base_url}/api/auth/token", method="POST", raw_bytes=raw_bad)
        check(st == 400, f"auth/token raw bad {raw_bad!r} returned {st}, expected 400")

    bad_dict_payloads = [
        {"mechanical_index_mi": True},
        {"pcd_broadband_emission_db": False},
        {"test_retest_icc": True},
        {"mechanical_index_mi": -0.01},
        {"pcd_broadband_emission_db": -0.5},
        {"test_retest_icc": -0.1},
        {"test_retest_icc": 1.01},
        {"mechanical_index_mi": "abc"},
        {"pcd_broadband_emission_db": ""},
        {"test_retest_icc": None},
        {"mechanical_index_mi": [0.55]},
        {"device_name": ""},
        {"device_name": "   "},
        {"device_name": 123},
        {"device_name": "X" * 121},
        {"skip_eeg": "yes"},
        {"microbubble_dose_ul_kg": -1.0},
        {"expected_reclosure_hours": -2.0},
    ]
    for bad_obj in bad_dict_payloads:
        st, data, _ = _http_request(f"{base_url}/api/bbb/verify", method="POST", headers=auth_hdr, body=bad_obj)
        check(st == 400 and data.get("ok") is False, f"bad dict {bad_obj!r} returned {st} {data}, expected 400")

    return checks


# =====================================================================
# DIMENSION B: Property-Based Testing (Seeded Fuzzing)
# =====================================================================
def run_property_tests(base_url: str, num_cases: int = 80) -> int:
    rng = random.Random(20261224)
    st, tok_data, _ = _http_request(
        f"{base_url}/api/auth/token",
        method="POST",
        body={"tenant_id": "bbb_prop", "actor": "prop@neurodrug.io"},
    )
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_data['token']}"}

    cases_run = 0
    for i in range(num_cases):
        kind = i % 4
        if kind == 0:
            # Valid finite numeric inputs across safe and unsafe regions
            mi = round(rng.uniform(0.0, 2.5), 4)
            pcd = round(rng.uniform(0.0, 12.0), 4)
            icc = round(rng.uniform(0.0, 1.0), 4)
            dose = round(rng.uniform(0.0, 35.0), 3)
            reclosure = round(rng.uniform(0.0, 36.0), 3)
            skip_eeg = rng.choice([False, True])
            payload = {
                "device_name": f"FuzzRig-{i}",
                "mechanical_index_mi": mi,
                "pcd_broadband_emission_db": pcd,
                "test_retest_icc": icc,
                "microbubble_dose_ul_kg": dose,
                "expected_reclosure_hours": reclosure,
                "skip_eeg": skip_eeg,
            }
            st, res, _ = _http_request(f"{base_url}/api/bbb/verify", method="POST", headers=auth_hdr, body=payload)
            assert st == 200, f"Property valid case {i} got HTTP {st}: {res}"
            exp_bbb = (0.30 <= mi <= 0.80) and (0.0 <= pcd <= 3.5) and (0.0 <= dose <= 20.0) and (0.0 <= reclosure <= 24.0)
            exp_cdx = 0.80 <= icc <= 1.0
            exp_ready = exp_bbb if skip_eeg else (exp_bbb and exp_cdx)
            assert res["bbb_fus"]["passed"] is exp_bbb, f"Case {i} bbb mismatch: {payload} -> {res}"
            assert res["pharma_cdx"]["passed"] is exp_cdx, f"Case {i} cdx mismatch: {payload} -> {res}"
            assert res["bbb_ready"] is exp_ready, f"Case {i} ready mismatch: {payload} -> {res}"
            # Finite output check
            assert math.isfinite(float(res["bbb_fus"]["mechanical_index_mi"]))
            assert math.isfinite(float(res["bbb_fus"]["pcd_broadband_emission_db"]))
            assert math.isfinite(float(res["pharma_cdx"]["cdx_metrics"]["test_retest_icc"]))
        elif kind == 1:
            # Adversarial invalid numeric values (negative, >max, bool, None, string)
            bad_val = rng.choice([-0.01, -99.0, 1000.0, True, False, None, "nan", "inf", "bad"])
            field = rng.choice(["mechanical_index_mi", "pcd_broadband_emission_db", "test_retest_icc"])
            payload = {"device_name": f"BadFuzz-{i}", field: bad_val}
            st, res, _ = _http_request(f"{base_url}/api/bbb/verify", method="POST", headers=auth_hdr, body=payload)
            assert st == 400, f"Invalid property case {i} ({payload}) must return 400, got {st}"
            assert not res.get("bbb_ready"), f"Invalid case {i} failed open!"
        elif kind == 2:
            # Direct evaluator NaN / Inf / bool fail-closed check
            bad_f = rng.choice([float("nan"), float("inf"), float("-inf"), -1.0, True, False])
            kw: Dict[str, Any] = {
                "device_name": f"DirectFuzz-{i}",
                "mechanical_index_mi": 0.55,
                "pcd_broadband_emission_db": 1.8,
                "test_retest_icc": 0.88,
            }
            kw[rng.choice(["mechanical_index_mi", "pcd_broadband_emission_db", "test_retest_icc"])] = bad_f
            raised = False
            try:
                MOD.evaluate_bbb_session(**kw)
            except ValueError:
                raised = True
            assert raised, f"Direct evaluator failed open on {kw}"
        else:
            # Boundary neighborhood fuzzing around thresholds
            mi = rng.choice([0.299, 0.30, 0.301, 0.799, 0.80, 0.801])
            pcd = rng.choice([3.499, 3.5, 3.501])
            icc = rng.choice([0.799, 0.80, 0.801])
            out = MOD.evaluate_bbb_session(
                device_name=f"Edge-{i}",
                mechanical_index_mi=mi,
                pcd_broadband_emission_db=pcd,
                test_retest_icc=icc,
            )
            exp = (0.30 <= mi <= 0.80) and (pcd <= 3.5) and (icc >= 0.80)
            assert out["bbb_ready"] is exp, f"Boundary fuzz failed for ({mi},{pcd},{icc}): {out}"
        cases_run += 1

    return cases_run


# =====================================================================
# DIMENSION C: Mutation Testing
# =====================================================================
def _mutation_oracle() -> None:
    """Invariant suite that MUST pass on unmutated evaluator and fail on every mutant."""
    # 1. Valid safe case passes
    r_ok = MOD.evaluate_bbb_session(mechanical_index_mi=0.55, pcd_broadband_emission_db=1.8, test_retest_icc=0.88)
    assert r_ok["bbb_ready"] is True

    # 2. Too-weak MI (<0.30) must fail
    r_lo = MOD.evaluate_bbb_session(mechanical_index_mi=0.20, pcd_broadband_emission_db=1.8, test_retest_icc=0.88)
    assert r_lo["bbb_ready"] is False and r_lo["bbb_fus"]["passed"] is False

    # 3. Too-strong MI (>0.80) must fail
    r_hi = MOD.evaluate_bbb_session(mechanical_index_mi=0.95, pcd_broadband_emission_db=1.8, test_retest_icc=0.88)
    assert r_hi["bbb_ready"] is False and r_hi["bbb_fus"]["passed"] is False

    # 4. High PCD (>3.5) must fail
    r_pcd = MOD.evaluate_bbb_session(mechanical_index_mi=0.55, pcd_broadband_emission_db=4.2, test_retest_icc=0.88)
    assert r_pcd["bbb_ready"] is False and r_pcd["bbb_fus"]["passed"] is False

    # 5. Low ICC (<0.80) must fail
    r_icc = MOD.evaluate_bbb_session(mechanical_index_mi=0.55, pcd_broadband_emission_db=1.8, test_retest_icc=0.70)
    assert r_icc["bbb_ready"] is False and r_icc["pharma_cdx"]["passed"] is False

    # 6. NaN must NEVER fail open
    nan_rejected = False
    try:
        r_nan = MOD.evaluate_bbb_session(mechanical_index_mi=float("nan"), pcd_broadband_emission_db=1.8, test_retest_icc=0.88)
        assert r_nan["bbb_ready"] is False
    except ValueError:
        nan_rejected = True
    assert nan_rejected, "NaN was not rejected"


def run_mutation_tests() -> Tuple[int, int]:
    # Verify baseline passes oracle
    _mutation_oracle()

    orig_eval = MOD.evaluate_bbb_session
    orig_verify = MOD.verify_bbb_fus_delivery
    orig_audit = MOD.audit_pharma_biomarker_cdx

    mutants = []

    def m1_mi_min():
        MOD.MI_MIN_WINDOW = 0.10
        MOD.verify_bbb_fus_delivery = lambda **kw: {**orig_verify(**kw), "passed": True}

    def m2_mi_max():
        MOD.MI_MAX_WINDOW = 1.10
        MOD.verify_bbb_fus_delivery = lambda **kw: {**orig_verify(**kw), "passed": True}

    def m3_pcd_ceil():
        MOD.PCD_MAX_DB = 6.0
        MOD.verify_bbb_fus_delivery = lambda **kw: {**orig_verify(**kw), "passed": True}

    def m4_icc_floor():
        MOD.ICC_MIN_FLOOR = 0.50
        MOD.audit_pharma_biomarker_cdx = lambda **kw: {**orig_audit(**kw), "passed": True}

    def m5_negate_ready():
        def flipped(**kw):
            out = orig_eval(**kw)
            out["bbb_ready"] = not out["bbb_ready"]
            return out
        MOD.evaluate_bbb_session = flipped

    def m6_nan_fail_open():
        def nan_open(**kw):
            mi = kw.get("mechanical_index_mi", 0.55)
            if isinstance(mi, float) and math.isnan(mi):
                return {"bbb_ready": True, "bbb_fus": {"passed": True}, "pharma_cdx": {"passed": True}}
            return orig_eval(**kw)
        MOD.evaluate_bbb_session = nan_open

    mutants = [
        ("M1_MI_MIN_THRESHOLD", m1_mi_min),
        ("M2_MI_MAX_THRESHOLD", m2_mi_max),
        ("M3_PCD_CEILING_THRESHOLD", m3_pcd_ceil),
        ("M4_ICC_FLOOR_THRESHOLD", m4_icc_floor),
        ("M5_NEGATE_BBB_READY", m5_negate_ready),
        ("M6_NAN_FAIL_OPEN", m6_nan_fail_open),
    ]

    killed = 0
    for name, inject in mutants:
        orig_mi_min, orig_mi_max, orig_pcd, orig_icc = MOD.MI_MIN_WINDOW, MOD.MI_MAX_WINDOW, MOD.PCD_MAX_DB, MOD.ICC_MIN_FLOOR
        try:
            inject()
            survived = False
            try:
                _mutation_oracle()
                survived = True
            except AssertionError:
                killed += 1
            if survived:
                raise AssertionError(f"Mutant {name} SURVIVED!")
        finally:
            MOD.MI_MIN_WINDOW = orig_mi_min
            MOD.MI_MAX_WINDOW = orig_mi_max
            MOD.PCD_MAX_DB = orig_pcd
            MOD.ICC_MIN_FLOOR = orig_icc
            MOD.evaluate_bbb_session = orig_eval
            MOD.verify_bbb_fus_delivery = orig_verify
            MOD.audit_pharma_biomarker_cdx = orig_audit

    return killed, len(mutants)


# =====================================================================
# DIMENSION D: Load & Concurrency Testing
# =====================================================================
def run_load_tests(srv_wrapper: EphemeralServer, total_requests: int = 60) -> Dict[str, float]:
    assert srv_wrapper.srv.request_queue_size >= 128, f"request_queue_size={srv_wrapper.srv.request_queue_size} < 128"
    base_url = srv_wrapper.base_url
    st, tok_data, _ = _http_request(
        f"{base_url}/api/auth/token",
        method="POST",
        body={"tenant_id": "bbb_load", "actor": "load@neurodrug.io"},
    )
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_data['token']}"}

    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(idx: int) -> float:
        t0 = time.perf_counter()
        st_code, data, _ = _http_request(
            f"{base_url}/api/bbb/verify",
            method="POST",
            headers=auth_hdr,
            body={
                "device_name": f"LoadRig-{idx}",
                "mechanical_index_mi": 0.55 if idx % 2 == 0 else 0.92,
                "pcd_broadband_emission_db": 1.8,
                "test_retest_icc": 0.88,
            },
            timeout=15.0,
        )
        dt_ms = (time.perf_counter() - t0) * 1000.0
        if st_code != 200 or data.get("ok") is not True:
            errors.append(f"req {idx}: status={st_code} data={data}")
        return dt_ms

    t_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(worker, i) for i in range(total_requests)]
        for f in concurrent.futures.as_completed(futs):
            latencies_ms.append(f.result())
    elapsed = max(time.perf_counter() - t_start, 1e-6)

    assert not errors, f"Load test errors ({len(errors)}/{total_requests}): {errors[:5]}"
    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95 = latencies_ms[min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)]
    rps = total_requests / elapsed
    return {"requests": total_requests, "p50_ms": p50, "p95_ms": p95, "max_ms": latencies_ms[-1], "req_per_s": rps}


# =====================================================================
# DIMENSIONS E & F: Frontend E2E + UX/HCI Testing (Desktop + Mobile)
# =====================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    # Static copy check: zero self-referential meta-copy
    html_lower = INDEX_PATH.read_text(encoding="utf-8").lower()
    for banned in ("in plain english", "zero background", "no jargon"):
        assert banned not in html_lower, f"Banned meta-copy found in index.html: {banned!r}"

    viewports = [
        ("desktop", {"width": 1440, "height": 900}),
        ("mobile", {"width": 390, "height": 844}),
    ]
    report: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for label, vp in viewports:
                context = browser.new_context(viewport=vp)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url, wait_until="networkidle")

                # 1. Zero horizontal overflow
                overflow = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert overflow["sw"] <= overflow["iw"] + 2, f"[{label}] Horizontal overflow: {overflow}"

                # 2. Landmarks, heading hierarchy, ARIA, tap targets
                hci = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => Number(h.tagName[1]));
                    const h1Count = headings.filter(n => n === 1).length;
                    let skipped = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] - headings[i - 1] > 1) skipped = true;
                    }
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    const svgMissingAria = svgs.filter(s => !s.getAttribute('aria-label') && s.getAttribute('aria-hidden') !== 'true').length;
                    const btns = ['#run', '#ex-safe', '#ex-bad', '[data-sd-theme-toggle]'].map(sel => {
                        const el = document.querySelector(sel);
                        const r = el ? el.getBoundingClientRect() : { height: 0 };
                        return { sel, height: Math.round(r.height) };
                    });
                    const bg = getComputedStyle(document.body).backgroundColor;
                    return { mains, h1Count, skipped, headings, svgMissingAria, btns, bg };
                }""")
                assert hci["mains"] == 1, f"[{label}] Expected 1 <main>, got {hci['mains']}"
                assert hci["h1Count"] == 1, f"[{label}] Expected 1 <h1>, got {hci['h1Count']}"
                assert not hci["skipped"], f"[{label}] Skipped heading level: {hci['headings']}"
                assert hci["svgMissingAria"] == 0, f"[{label}] SVG missing aria-label"
                for b in hci["btns"]:
                    assert b["height"] >= 36, f"[{label}] Button {b['sel']} height {b['height']}px < 36px"

                # 3. Keyboard Tab focusability
                page.keyboard.press("Tab")
                active_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert active_tag in ("A", "BUTTON", "INPUT"), f"[{label}] First Tab focus failed: {active_tag}"

                # 4. Safe example workflow -> live API call + receipt + print button
                page.click("#ex-safe")
                page.wait_for_selector("#receipt", timeout=5000)
                receipt_text = page.locator("#receipt").inner_text().strip()
                assert len(receipt_text) == 64, f"[{label}] Expected 64-hex receipt, got {receipt_text!r}"
                assert page.locator("#copy-receipt").is_visible(), f"[{label}] Copy receipt button missing"
                assert page.locator("#print-receipt").is_visible(), f"[{label}] Print summary button missing"
                assert "inside" in page.locator("#result").inner_text().lower()

                # 5. Outside-limits example workflow -> Not ready
                page.click("#ex-bad")
                page.wait_for_function("() => document.getElementById('result').innerText.includes('Not ready')", timeout=5000)

                # 6. Live ruler reactivity & stale banner
                page.fill("#mi", "0.55")
                page.fill("#pcd", "1.8")
                page.wait_for_selector("#stale", timeout=3000)
                assert page.locator("#r-mi").get_attribute("data-state") == "in"
                assert page.locator("#r-pcd").get_attribute("data-state") == "in"

                # 7. Skip EEG checkbox workflow
                page.check("#skip-eeg")
                assert page.locator("#icc").is_disabled()
                assert page.locator("#r-icc").get_attribute("data-state") == "skip"
                page.click("#run")
                page.wait_for_function("() => document.getElementById('result').innerText.includes('skipped')", timeout=5000)
                page.uncheck("#skip-eeg")

                # 8. Validation error UX (no "red messages" copy)
                page.fill("#dev", "")
                page.click("#run")
                assert page.locator("#form-summary").is_visible()
                assert page.locator("#dev").get_attribute("aria-invalid") == "true"
                assert "red messages" not in page.locator("#result").inner_text().lower()
                page.fill("#dev", "Test rig A")

                # 9. Theme toggle
                before_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                page.click("[data-sd-theme-toggle]")
                after_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                assert before_theme != after_theme, f"[{label}] Theme toggle did not change data-theme"
                page.click("[data-sd-theme-toggle]")

                # Re-check overflow after all dynamic content rendered
                overflow_after = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert overflow_after["sw"] <= overflow_after["iw"] + 2, f"[{label}] Post-interaction overflow: {overflow_after}"

                assert not console_errors, f"[{label}] Console errors: {console_errors}"
                assert not page_errors, f"[{label}] JS page errors: {page_errors}"

                report[label] = {
                    "viewport": f"{vp['width']}x{vp['height']}",
                    "overflow_px": max(0, overflow_after["sw"] - overflow_after["iw"]),
                    "min_btn_height_px": min(b["height"] for b in hci["btns"]),
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                }
                context.close()
        finally:
            browser.close()

    return report


def main() -> None:
    srv = EphemeralServer()
    try:
        backend_checks = run_backend_contract_tests(srv.base_url)
        print(f"[PASS] Dimension A (Backend API & Contract): {backend_checks} assertions passed, 0 HTTP 500s")

        prop_cases = run_property_tests(srv.base_url, num_cases=80)
        print(f"[PASS] Dimension B (Property-Based Fuzzing): {prop_cases} randomized cases passed")

        killed, total_m = run_mutation_tests()
        pct = 100.0 * killed / total_m
        print(f"[PASS] Dimension C (Mutation Testing): {killed}/{total_m} mutants killed ({pct:.1f}%)")

        load = run_load_tests(srv, total_requests=60)
        print(
            f"[PASS] Dimension D (Load & Concurrency): {load['requests']} concurrent reqs, "
            f"0% errors, p50={load['p50_ms']:.1f}ms, p95={load['p95_ms']:.1f}ms, {load['req_per_s']:.1f} req/s"
        )

        hci = run_playwright_e2e_and_hci(srv.base_url)
        print(f"[PASS] Dimensions E & F (Playwright E2E + UX/HCI): {json.dumps(hci)}")
        print("ALL 6 DIMENSIONS PASSED 100%.")
    finally:
        srv.close()


if __name__ == "__main__":
    main()
