"""Full 6-Dimension QA, Security, Load & HCI Test Suite for NeuroInsure Risk Desk.

Dimensions:
  1. Backend API & Contract Tests (all endpoints + boundary/NaN/Inf/bool/negative/unaccounted)
  2. Property-Based Fuzzing (100 deterministic seeded cases)
  3. Mutation Testing (6 targeted gate/validation mutants, 100% kill score)
  4. Load & Concurrency Testing (60 concurrent requests, 0% errors, p50/p95 + req/s)
  5. Frontend E2E Testing via Playwright (desktop 1440x900 + mobile 390x844)
  6. UX/HCI Accessibility & Overflow Audit (landmarks, headings, aria, >=36px tap targets, Tab focus)
"""
from __future__ import annotations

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
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

SERVER_PATH = FACTORY_ROOT / "products" / "neuroinsure-risk" / "server.py"


def _load_server_module():
    spec = importlib.util.spec_from_file_location("neuroinsure_risk_server", SERVER_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MOD = _load_server_module()
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_req(
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, str], bytes]:
    hdrs = dict(headers or {})
    data = raw_bytes
    if data is None and payload is not None:
        data = json.dumps(payload, allow_nan=True).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=hdrs, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()), exc.read()


def http_json(
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
) -> Tuple[int, Dict[str, Any]]:
    status, _, raw = http_req(base_url, method, path, payload=payload, raw_bytes=raw_bytes, headers=headers)
    return status, json.loads(raw.decode("utf-8")) if raw else {}


class LiveServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="neuroinsure_qa_")
        self.srv = MOD.build_server(host="127.0.0.1", port=0, data_dir=Path(self._tmp.name))
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self._thread.start()

    def __enter__(self) -> "LiveServer":
        return self

    def __exit__(self, *args: Any) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=3)
        self._tmp.cleanup()


# ---------------------------------------------------------------------------
# 1. Backend API & Contract Tests
# ---------------------------------------------------------------------------
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0
    http_500s = 0

    def assert_no_500(st: int) -> None:
        nonlocal http_500s
        if st >= 500:
            http_500s += 1
        assert st < 500, f"Unexpected HTTP {st}"

    # Static UI & public GET endpoints
    for route in ("/", "/app"):
        st, hdrs, body = http_req(base_url, "GET", route)
        assert_no_500(st)
        assert st == 200 and b"NeuroInsure Risk Desk" in body
        assert "X-Request-Id" in hdrs
        checks += 1

    st, data = http_json(base_url, "GET", "/api/healthz")
    assert_no_500(st)
    assert st == 200 and data["status"] == "ok" and data["product"] == "neuroinsure-risk"
    checks += 1

    st, data = http_json(base_url, "GET", "/api/pricing")
    assert_no_500(st)
    assert st == 200 and data["ok"] is True and len(data["tiers"]) == 2
    checks += 1

    # Auth endpoints
    st, tok_data = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "qa_tenant", "actor": "qa@neuroinsure.io"})
    assert_no_500(st)
    assert st == 201 and tok_data["ok"] is True and tok_data.get("token")
    auth_hdr = {"Authorization": f"Bearer {tok_data['token']}"}
    checks += 1

    st, reg = http_json(base_url, "POST", "/api/auth/register", {"email": "actuary@test.io", "password": "StrongPassword123!"})
    assert_no_500(st)
    assert st == 201 and reg["ok"] is True
    checks += 1

    st, _ = http_json(base_url, "POST", "/api/auth/register", {"email": "actuary@test.io", "password": "StrongPassword123!"})
    assert_no_500(st)
    assert st == 409
    checks += 1

    st, login = http_json(base_url, "POST", "/api/auth/login", {"email": "actuary@test.io", "password": "StrongPassword123!"})
    assert_no_500(st)
    assert st == 200 and login.get("token")
    checks += 1

    st, _ = http_json(base_url, "POST", "/api/auth/login", {"email": "actuary@test.io", "password": "wrong"})
    assert_no_500(st)
    assert st == 401
    checks += 1

    # Billing checkout & webhook
    st, chk = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "neuroinsure-risk_pro", "email": "buyer@test.io"})
    assert_no_500(st)
    assert st == 201 and chk["ok"] is True
    checks += 1

    st, _ = http_json(base_url, "POST", "/api/billing/webhook", {"type": "checkout.session.completed"})
    assert_no_500(st)
    assert st == 400
    checks += 1

    wh_raw = json.dumps({"type": "checkout.session.completed"}).encode("utf-8")
    wh_sig = hmac.new(b"whsec_dev_neuroinsure-risk", wh_raw, hashlib.sha256).hexdigest()
    st, wh_ok = http_json(
        base_url,
        "POST",
        "/api/billing/webhook",
        raw_bytes=wh_raw,
        headers={"Content-Type": "application/json", "X-Stripe-Signature": wh_sig},
    )
    assert_no_500(st)
    assert st == 200 and wh_ok["received"] is True
    checks += 1

    # Unauthenticated verify MUST return 401
    st, _ = http_json(base_url, "POST", "/api/neuroinsure-risk/verify", {"total_rows": 10, "passed_rows": 10, "blocked_rows": 0, "unclear_rows": 0})
    assert_no_500(st)
    assert st == 401
    checks += 1

    # Authenticated valid verify cases
    valid_cases = [
        ({"total_rows": 10, "passed_rows": 9, "blocked_rows": 1, "unclear_rows": 0}, True, 90.0),
        ({"total_rows": 10, "passed_rows": 10, "blocked_rows": 0, "unclear_rows": 0}, True, 100.0),
        ({"total_rows": 10, "passed_rows": 8, "blocked_rows": 2, "unclear_rows": 0}, False, 80.0),
        ({"total_rows": 10, "passed_rows": 9, "blocked_rows": 0, "unclear_rows": 1}, False, 90.0),
        ({"total_rows": 10000, "passed_rows": 8996, "blocked_rows": 1004, "unclear_rows": 0}, False, 90.0),  # rounding trap!
        ({"total_rows": 0, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}, False, 0.0),
        ({}, False, 0.0),
    ]
    for payload, exp_pass, exp_pct in valid_cases:
        st, res = http_json(base_url, "POST", "/api/neuroinsure-risk/verify", payload, headers=auth_hdr)
        assert_no_500(st)
        assert st == 200, f"Expected 200 for {payload}, got {st}: {res}"
        assert res["ok"] is True
        assert res["passed"] is exp_pass, f"Gate mismatch for {payload}: got {res['passed']}, expected {exp_pass}"
        assert res["pass_pct"] == exp_pct, f"Pct mismatch for {payload}: got {res['pass_pct']}, expected {exp_pct}"
        assert len(res["receipt_sha256"]) == 64
        checks += 1

    # Boundary & malformed payloads MUST return 400 (NEVER 500 or fail-open 200)
    bad_raws = [
        b"{malformed json",
        b"[1, 2, 3]",
        b'"just a string"',
        b"null",
        b'{"total_rows": NaN, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": Infinity, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": -Infinity, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
    ]
    for raw in bad_raws:
        st, res = http_json(base_url, "POST", "/api/neuroinsure-risk/verify", raw_bytes=raw, headers={**auth_hdr, "Content-Type": "application/json"})
        assert_no_500(st)
        assert st == 400 and res.get("ok") is False, f"Expected 400 for {raw!r}, got {st}: {res}"
        checks += 1

    bad_payloads = [
        {"total_rows": 10, "passed_rows": 9, "blocked_rows": 0, "unclear_rows": 0},  # unaccounted row!
        {"total_rows": 10, "passed_rows": 12, "blocked_rows": 0, "unclear_rows": 0},  # >100%
        {"total_rows": 10, "passed_rows": 10, "blocked_rows": 5, "unclear_rows": 0},  # sum > total
        {"total_rows": True, "passed_rows": True, "blocked_rows": False, "unclear_rows": False},  # bools
        {"total_rows": -1, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0},  # negative
        {"total_rows": 10, "passed_rows": -1, "blocked_rows": 11, "unclear_rows": 0},  # negative passed
        {"total_rows": 10.5, "passed_rows": 10, "blocked_rows": 0, "unclear_rows": 0},  # non-int float
        {"total_rows": "10", "passed_rows": 10, "blocked_rows": 0, "unclear_rows": 0},  # string
        {"total_rows": None, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0},  # explicit None
        {"total_rows": MOD.MAX_ROWS + 1, "passed_rows": MOD.MAX_ROWS + 1, "blocked_rows": 0, "unclear_rows": 0},  # over max
    ]
    for payload in bad_payloads:
        st, res = http_json(base_url, "POST", "/api/neuroinsure-risk/verify", payload, headers=auth_hdr)
        assert_no_500(st)
        assert st == 400 and res.get("ok") is False, f"Expected 400 for {payload}, got {st}: {res}"
        checks += 1

    # Enterprise routes & 404
    st, usage = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    assert_no_500(st)
    assert st == 200 and usage["ok"] is True
    checks += 1

    st, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    assert_no_500(st)
    assert st == 200 and hist["count"] >= len(valid_cases)
    checks += 1

    st, key_res = http_json(base_url, "POST", "/api/keys", {"label": "qa-key"}, headers=auth_hdr)
    assert_no_500(st)
    assert st == 201 and key_res["ok"] is True
    key_id = key_res["key"]["key_id"]
    checks += 1

    st, keys_list = http_json(base_url, "GET", "/api/keys", headers=auth_hdr)
    assert_no_500(st)
    assert st == 200 and any(k["key_id"] == key_id for k in keys_list["keys"])
    checks += 1

    st, del_res = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    assert_no_500(st)
    assert st == 200 and del_res["revoked"] is True
    checks += 1

    st, _ = http_json(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    assert_no_500(st)
    assert st == 404
    checks += 1

    return {"checks_passed": checks, "http_500s": http_500s}


# ---------------------------------------------------------------------------
# 2. Property-Based Fuzzing (100 deterministic seeded inputs)
# ---------------------------------------------------------------------------
def run_property_fuzzing(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260401)
    _, tok_data = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "fuzz_tenant", "actor": "fuzz@neuroinsure.io"})
    auth_hdr = {"Authorization": f"Bearer {tok_data['token']}"}

    valid_cases = 70
    invalid_cases = 30
    http_500s = 0

    for i in range(valid_cases):
        if i == 0:
            total, passed, blocked, unclear = 0, 0, 0, 0
        else:
            total = rng.choice([1, 2, 5, 10, 11, 20, 99, 100, 1000, 10000, rng.randint(1, 50000)])
            # Bias some cases around 90% and unclear=0 vs unclear>0
            mode = i % 4
            if mode == 0:
                passed = int(total * rng.uniform(0.88, 1.0))
                unclear = 0
                blocked = total - passed
            elif mode == 1:
                passed = rng.randint(0, total)
                unclear = rng.randint(1, max(1, total - passed)) if total > passed else 0
                blocked = total - passed - unclear
            elif mode == 2:
                passed = total
                blocked = 0
                unclear = 0
            else:
                passed = rng.randint(0, total)
                rem = total - passed
                blocked = rng.randint(0, rem)
                unclear = rem - blocked

        payload = {"total_rows": total, "passed_rows": passed, "blocked_rows": blocked, "unclear_rows": unclear}
        st, res = http_json(base_url, "POST", "/api/neuroinsure-risk/verify", payload, headers=auth_hdr)
        if st >= 500:
            http_500s += 1
        assert st == 200, f"Fuzz valid case {i} failed: {payload} -> {st} {res}"
        pct = res["pass_pct"]
        assert isinstance(pct, (int, float)) and math.isfinite(pct) and 0.0 <= pct <= 100.0
        expected_ok = (total > 0) and (unclear == 0) and (passed * 100 >= total * 90)
        assert res["passed"] is expected_ok, f"Invariant violated on {payload}: got {res['passed']}, expected {expected_ok}"
        if unclear > 0 or total == 0 or (passed * 100 < total * 90):
            assert res["passed"] is False, f"FAIL-OPEN detected on {payload}"

    bad_vals: List[Any] = [float("nan"), float("inf"), float("-inf"), True, False, -1, -99, 1.5, "10", None, [], {}]
    for i in range(invalid_cases):
        if i % 2 == 0:
            # Mismatched sum
            total = rng.randint(1, 100)
            passed = rng.randint(0, total)
            blocked = rng.randint(0, total)
            unclear = rng.randint(0, total)
            if passed + blocked + unclear == total:
                blocked += 1
            payload = {"total_rows": total, "passed_rows": passed, "blocked_rows": blocked, "unclear_rows": unclear}
        else:
            payload = {
                "total_rows": rng.choice(bad_vals),
                "passed_rows": rng.choice(bad_vals),
                "blocked_rows": 0,
                "unclear_rows": 0,
            }
        st, res = http_json(base_url, "POST", "/api/neuroinsure-risk/verify", payload, headers=auth_hdr)
        if st >= 500:
            http_500s += 1
        assert st == 400 and res.get("ok") is False, f"Fuzz invalid case {i} did not reject cleanly: {payload} -> {st} {res}"

    return {"total_cases": valid_cases + invalid_cases, "valid_cases": valid_cases, "invalid_cases": invalid_cases, "http_500s": http_500s}


# ---------------------------------------------------------------------------
# 3. Mutation Testing (6 targeted mutants, assert 100% kill score)
# ---------------------------------------------------------------------------
def _contract_oracle(eval_payload_fn) -> None:
    """Minimal contract test suite run against live code and against each mutant."""
    st, r = eval_payload_fn({"total_rows": 10, "passed_rows": 9, "blocked_rows": 1, "unclear_rows": 0})
    assert st == 200 and r["passed"] is True
    st, r = eval_payload_fn({"total_rows": 10, "passed_rows": 8, "blocked_rows": 2, "unclear_rows": 0})
    assert st == 200 and r["passed"] is False
    st, r = eval_payload_fn({"total_rows": 10, "passed_rows": 9, "blocked_rows": 0, "unclear_rows": 1})
    assert st == 200 and r["passed"] is False
    st, r = eval_payload_fn({"total_rows": 0, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0})
    assert st == 200 and r["passed"] is False
    st, _ = eval_payload_fn({"total_rows": 10, "passed_rows": 9, "blocked_rows": 0, "unclear_rows": 0})
    assert st == 400
    st, _ = eval_payload_fn({"total_rows": True, "passed_rows": True, "blocked_rows": False, "unclear_rows": False})
    assert st == 400
    st, _ = eval_payload_fn({"total_rows": float("nan"), "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0})
    assert st == 400


def run_mutation_testing() -> Dict[str, Any]:
    # Sanity check: oracle MUST pass on unmutated implementation
    _contract_oracle(MOD.evaluate_verify_payload)

    mutants = []

    # Mutant 1: Threshold lowered from 90.0 to 80.0
    def m1_lower_threshold(body):
        orig = MOD.PASS_THRESHOLD_PCT
        try:
            MOD.PASS_THRESHOLD_PCT = 80.0
            return MOD.evaluate_verify_payload(body)
        finally:
            MOD.PASS_THRESHOLD_PCT = orig

    mutants.append(("M1_threshold_lowered_80", m1_lower_threshold))

    # Mutant 2: Strict > instead of >= on 90% boundary
    def m2_strict_gt(body):
        st, r = MOD.evaluate_verify_payload(body)
        if st == 200:
            r = dict(r)
            r["passed"] = (r["total_rows"] > 0) and (r["unclear_rows"] == 0) and (r["passed_rows"] * 100.0 > r["total_rows"] * MOD.PASS_THRESHOLD_PCT)
        return st, r

    mutants.append(("M2_boundary_strict_gt", m2_strict_gt))

    # Mutant 3: Drop unclear == 0 check (fail open on unclear rows)
    def m3_ignore_unclear(body):
        st, r = MOD.evaluate_verify_payload(body)
        if st == 200:
            r = dict(r)
            r["passed"] = (r["total_rows"] > 0) and (r["passed_rows"] * 100.0 >= r["total_rows"] * MOD.PASS_THRESHOLD_PCT)
        return st, r

    mutants.append(("M3_ignore_unclear_rows", m3_ignore_unclear))

    # Mutant 4: Drop total > 0 check (fail open on empty CSV)
    def m4_ignore_empty_total(body):
        st, r = MOD.evaluate_verify_payload(body)
        if st == 200:
            r = dict(r)
            r["passed"] = (r["unclear_rows"] == 0) and (r["passed_rows"] * 100.0 >= r["total_rows"] * MOD.PASS_THRESHOLD_PCT)
        return st, r

    mutants.append(("M4_empty_csv_fail_open", m4_ignore_empty_total))

    # Mutant 5: Drop row-sum conservation check (allow unaccounted rows)
    def m5_unaccounted_rows(body):
        if isinstance(body, dict) and all(isinstance(body.get(k, 0), int) and not isinstance(body.get(k, 0), bool) for k in ("total_rows", "passed_rows", "blocked_rows", "unclear_rows")):
            t, p, b, u = body.get("total_rows", 0), body.get("passed_rows", 0), body.get("blocked_rows", 0), body.get("unclear_rows", 0)
            pct = round((p / t) * 100.0, 1) if t > 0 else 0.0
            return 200, {"passed": (t > 0 and u == 0 and p * 100.0 >= t * 90.0), "pass_pct": pct, "total_rows": t, "passed_rows": p, "blocked_rows": b, "unclear_rows": u}
        return MOD.evaluate_verify_payload(body)

    mutants.append(("M5_unaccounted_rows_fail_open", m5_unaccounted_rows))

    # Mutant 6: Accept bools as ints
    def m6_accept_bools(body):
        if isinstance(body, dict) and any(isinstance(v, bool) for v in body.values()):
            coerced = {k: (int(v) if isinstance(v, bool) else v) for k, v in body.items()}
            return MOD.evaluate_verify_payload(coerced)
        return MOD.evaluate_verify_payload(body)

    mutants.append(("M6_accept_boolean_counts", m6_accept_bools))

    killed = 0
    survived = []
    for name, fn in mutants:
        try:
            _contract_oracle(fn)
            survived.append(name)
        except AssertionError:
            killed += 1

    kill_pct = round((killed / len(mutants)) * 100.0, 1)
    assert killed == len(mutants), f"Mutants survived: {survived}"
    return {"killed": killed, "total": len(mutants), "kill_score_pct": kill_pct}


# ---------------------------------------------------------------------------
# 4. Load & Concurrency Testing (60 concurrent requests)
# ---------------------------------------------------------------------------
def run_load_test(base_url: str, n_requests: int = 60) -> Dict[str, Any]:
    _, tok_data = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "load_tenant", "actor": "load@neuroinsure.io"})
    auth_hdr = {"Authorization": f"Bearer {tok_data['token']}"}

    def _one(idx: int) -> Tuple[int, float, str]:
        t0 = time.perf_counter()
        payload = {"total_rows": 10, "passed_rows": 9, "blocked_rows": 1, "unclear_rows": 0} if idx % 2 == 0 else {"total_rows": 10, "passed_rows": 7, "blocked_rows": 2, "unclear_rows": 1}
        st, res = http_json(base_url, "POST", "/api/neuroinsure-risk/verify", payload, headers=auth_hdr)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return st, dt_ms, str(res.get("receipt_sha256", ""))

    t_start = time.perf_counter()
    latencies: List[float] = []
    errors = 0
    with ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(_one, i) for i in range(n_requests)]
        for fut in as_completed(futs):
            st, dt_ms, receipt = fut.result()
            latencies.append(dt_ms)
            if st != 200 or len(receipt) != 64:
                errors += 1
    wall_s = time.perf_counter() - t_start

    latencies.sort()
    p50 = round(statistics.median(latencies), 2)
    p95_idx = min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)
    p95 = round(latencies[p95_idx], 2)
    rps = round(n_requests / max(wall_s, 1e-6), 1)

    assert errors == 0, f"Load test had {errors}/{n_requests} errors"
    return {"requests": n_requests, "errors": errors, "p50_ms": p50, "p95_ms": p95, "req_per_sec": rps}


# ---------------------------------------------------------------------------
# 5 & 6. Frontend E2E + UX/HCI Testing via Playwright (Desktop 1440 + Mobile 390)
# ---------------------------------------------------------------------------
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    results: Dict[str, Any] = {}
    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for label, vw, vh in viewports:
                ctx = browser.new_context(viewport={"width": vw, "height": vh})
                page = ctx.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                bad_responses: List[str] = []

                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))
                page.on("response", lambda resp: bad_responses.append(f"{resp.status} {resp.url}") if resp.status >= 400 else None)

                page.goto(base_url + "/", wait_until="networkidle")
                # Wait for authenticated server receipt to populate
                page.wait_for_function(
                    "() => document.getElementById('server-receipt').textContent.includes('Run receipt:')",
                    timeout=5000,
                )

                # 1. Zero horizontal overflow
                overflow = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert overflow["sw"] <= overflow["iw"] + 2, f"[{label}] Horizontal overflow: scrollWidth={overflow['sw']} > innerWidth={overflow['iw']}"

                # 2. Verdict-vs-gauge consistency on default passing example (9 pass, 1 fail, 0 unclear)
                v_title = page.locator("#verdict-title").inner_text()
                g_room = page.locator("#gauge-room").inner_text()
                assert "Meets the 90% line" in v_title, f"[{label}] Unexpected default verdict: {v_title}"
                assert "Short by" not in g_room, f"[{label}] Verdict-vs-gauge contradiction! room={g_room}"
                assert "Meets the exact 9 of 10" in g_room, f"[{label}] Unexpected gauge room: {g_room}"

                # 3. Interactive workflows: Flagged example -> Empty CSV -> Passing example -> Tile click
                page.click("#btn-ex-fail")
                assert "Hold / Flagged" in page.locator("#verdict-title").inner_text()
                assert page.locator("#c-unclear").inner_text() == "2"
                assert "Short by" in page.locator("#gauge-room").inner_text()

                # Empty CSV handling
                page.fill("#csv-in", "")
                page.click("#btn-run")
                assert page.locator("#verdict-title").inner_text() == "No CSV data rows to check"
                assert page.locator("#gauge-pill").inner_text() == "No rows"
                assert "Add at least 1 data row" in page.locator("#gauge-room").inner_text()
                assert "No data rows loaded." in page.locator("#row-table").inner_text()

                # Reload passing example & cycle tile status
                page.click("#btn-ex-pass")
                assert "Meets the 90% line" in page.locator("#verdict-title").inner_text()
                first_tile = page.locator("#row-strip button[data-ri='0']")
                first_tile.click()  # pass -> fail (now 8/10 -> flagged)
                assert "Hold / Flagged" in page.locator("#verdict-title").inner_text()
                first_tile.click()  # fail -> pending
                assert "pending" in first_tile.inner_text()
                first_tile.click()  # pending -> pass (back to 9/10 -> meets line)
                assert "Meets the 90% line" in page.locator("#verdict-title").inner_text()

                # 4. Actuarial SVG simulator presets & slider
                page.click("#ni-ex-fail")
                assert "SURCHARGE TIER · 11.5%" in page.locator("#ni-pill").inner_text()
                svg_fail_html = page.locator("#ni-svg").inner_html()
                assert "11.5%" in svg_fail_html
                page.click("#ni-ex-safe")
                assert "STANDARD TIER · 3.2%" in page.locator("#ni-pill").inner_text()
                page.locator("#ni-rev").fill("7.5")
                page.locator("#ni-rev").dispatch_event("input")
                assert "SURCHARGE TIER · 7.5%" in page.locator("#ni-pill").inner_text()

                # 5. Theme toggle
                page.click("#themeBtn")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
                assert page.locator("#themeBtn").get_attribute("aria-pressed") == "true"
                page.click("#themeBtn")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"
                assert page.locator("#themeBtn").get_attribute("aria-pressed") == "false"

                # 6. Download & print controls
                page.click("#btn-dl")
                assert page.locator("#steps li[data-st='4']").get_attribute("aria-current") == "step"
                assert page.locator("#btn-print").is_visible()

                # 7. Accessibility & HCI checks
                hci = page.evaluate(
                    """() => {
                        const mainCount = document.querySelectorAll('main').length;
                        const h1Count = document.querySelectorAll('h1').length;
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName.slice(1), 10));
                        let skipped = false;
                        for (let i = 1; i < headings.length; i++) {
                            if (headings[i] > headings[i - 1] + 1) skipped = true;
                        }
                        const svgs = Array.from(document.querySelectorAll('svg[role="img"]'));
                        const svgsHaveAria = svgs.length >= 2 && svgs.every(s => (s.getAttribute('aria-label') || '').trim().length > 0);
                        const primaryBtns = Array.from(document.querySelectorAll('.btn, .bar-btn, .tile'));
                        const minBtnH = primaryBtns.reduce((m, el) => Math.min(m, el.getBoundingClientRect().height), 999);
                        const under36 = primaryBtns.filter(el => el.getBoundingClientRect().height < 35.5).map(el => ({ text: el.textContent.trim(), h: el.getBoundingClientRect().height }));
                        return { mainCount, h1Count, skipped, svgsHaveAria, minBtnH: Math.round(minBtnH * 10) / 10, under36 };
                    }"""
                )
                assert hci["mainCount"] == 1, f"[{label}] Expected 1 <main>, got {hci['mainCount']}"
                assert hci["h1Count"] == 1, f"[{label}] Expected 1 <h1>, got {hci['h1Count']}"
                assert not hci["skipped"], f"[{label}] Skipped heading level!"
                assert hci["svgsHaveAria"], f"[{label}] SVGs missing aria-label!"
                assert len(hci["under36"]) == 0, f"[{label}] Tap targets < 36px: {hci['under36']}"

                # Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT", "TEXTAREA", "SUMMARY"), f"[{label}] Tab focus failed: {focused_tag}"

                # Zero console/page/HTTP errors
                assert not console_errors, f"[{label}] Console errors: {console_errors}"
                assert not page_errors, f"[{label}] Page errors: {page_errors}"
                assert not bad_responses, f"[{label}] HTTP >=400 responses: {bad_responses}"

                results[label] = {
                    "viewport": f"{vw}x{vh}",
                    "scrollWidth": overflow["sw"],
                    "innerWidth": overflow["iw"],
                    "min_tap_target_px": hci["minBtnH"],
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "http_4xx_5xx": len(bad_responses),
                }
                ctx.close()
        finally:
            browser.close()

    return results


def main() -> int:
    print("=== NeuroInsure Risk Desk — 6-Dimension Full QA Suite ===")
    with LiveServer() as srv:
        r1 = run_backend_contract_tests(srv.base_url)
        print(f"[1/6] Backend API & Contract: PASS ({r1['checks_passed']} checks, {r1['http_500s']} HTTP 500s)")

        r2 = run_property_fuzzing(srv.base_url)
        print(f"[2/6] Property-Based Fuzzing: PASS ({r2['total_cases']} cases: {r2['valid_cases']} valid + {r2['invalid_cases']} adversarial, {r2['http_500s']} HTTP 500s)")

        r3 = run_mutation_testing()
        print(f"[3/6] Mutation Testing:       PASS ({r3['killed']}/{r3['total']} mutants killed = {r3['kill_score_pct']}%)")

        r4 = run_load_test(srv.base_url, n_requests=60)
        print(f"[4/6] Load & Concurrency:     PASS ({r4['requests']} reqs, {r4['errors']} errors, p50={r4['p50_ms']}ms, p95={r4['p95_ms']}ms, {r4['req_per_sec']} req/s)")

        r5 = run_playwright_e2e_and_hci(srv.base_url)
        d, m = r5["desktop"], r5["mobile"]
        print(f"[5/6] Playwright E2E Desktop: PASS ({d['viewport']}, scrollW={d['scrollWidth']}/{d['innerWidth']}, minTap={d['min_tap_target_px']}px, 0 console/page/HTTP errs)")
        print(f"[6/6] Playwright E2E Mobile:  PASS ({m['viewport']}, scrollW={m['scrollWidth']}/{m['innerWidth']}, minTap={m['min_tap_target_px']}px, 0 console/page/HTTP errs)")

    print("ALL 6 DIMENSIONS PASSED (100%).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
