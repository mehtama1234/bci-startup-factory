"""Comprehensive 6-Dimension QA Verification Suite for NeuroSleep, Apnea & REM Cloud (`neurosleep-dream`).

Covers:
  1. Backend API & Contract Tests (all GET/POST/DELETE routes + adversarial payloads, 0 HTTP 500s)
  2. Property-Based Fuzzing (75 deterministic seeded cases checking fail-closed invariants)
  3. Mutation Testing (6 targeted mutants with 100.0% kill score)
  4. Load & Concurrency Testing (60 concurrent requests, 20 workers, 0% error rate, p50/p95/req/s)
  5. Frontend E2E Testing (Playwright Desktop 1440x900 + Mobile 390x844)
  6. UX / HCI & Accessibility Audit (overflow, landmarks, headings, ARIA, tap targets, Tab focus, House tokens)

Run directly:
    python tests/products/test_neurosleep-dream_full_suite.py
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
from typing import Any, Callable, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

SERVER_PATH = FACTORY_ROOT / "products" / "neurosleep-dream" / "server.py"
_SPEC = importlib.util.spec_from_file_location("neurosleep_dream_server", SERVER_PATH)
assert _SPEC and _SPEC.loader
ns_server = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(ns_server)

# Always bypass local proxies for loopback traffic
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _http_request(
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, str], bytes]:
    hdrs = dict(headers or {})
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs.setdefault("Content-Type", "application/json")
    elif payload is not None:
        data = json.dumps(payload).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=hdrs, method=method)
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers.items()), err.read()


def _http_json(
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, Any]]:
    status, _, raw = _http_request(
        base_url, method, path, payload=payload, raw_bytes=raw_bytes, headers=headers, timeout=timeout
    )
    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else {}
    except Exception:
        parsed = {"_raw": raw.decode("utf-8", errors="replace")}
    return status, parsed


def _start_ephemeral_server(tmp_dir: Path) -> Tuple[Any, str, threading.Thread]:
    srv = ns_server.build_server(host="127.0.0.1", port=0, data_dir=tmp_dir)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    return srv, f"http://127.0.0.1:{port}", thread


# =============================================================================
# 1. Backend API & Contract Tests
# =============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal checks
        assert cond, f"Backend contract failed: {msg}"
        checks += 1

    # Public GET routes
    st, hdrs, body = _http_request(base_url, "GET", "/")
    check(st == 200 and b"NeuroSleep" in body, "GET / returns 200 HTML")
    check("X-Frame-Options" in hdrs or "x-frame-options" in {k.lower() for k in hdrs}, "Security headers present")

    st, _, body = _http_request(base_url, "GET", "/app")
    check(st == 200 and b"NeuroSleep" in body, "GET /app returns 200 HTML")

    st, d = _http_json(base_url, "GET", "/api/healthz")
    check(st == 200 and d.get("status") == "ok" and d.get("product") == "neurosleep-dream", "GET /api/healthz")

    st, d = _http_json(base_url, "GET", "/api/pricing")
    check(st == 200 and d.get("ok") is True and len(d.get("tiers", [])) == 2, "GET /api/pricing")

    st, _, _ = _http_request(base_url, "OPTIONS", "/api/sleep/verify")
    check(st == 204, "OPTIONS /api/sleep/verify -> 204")

    # Auth: register, duplicate register, login, bad login, token
    email = "qa_engineer@neurosleep.example"
    st, d = _http_json(
        base_url,
        "POST",
        "/api/auth/register",
        {"email": email, "password": "StrongPassword123!", "tenant_id": "t_qa_sleep", "role": "founder", "tier": "pro"},
    )
    check(st == 201 and d.get("ok") is True and bool(d.get("token")), "POST /api/auth/register")

    st, d = _http_json(
        base_url,
        "POST",
        "/api/auth/register",
        {"email": email, "password": "StrongPassword123!", "tenant_id": "t_qa_sleep"},
    )
    check(st == 409, "Duplicate register -> 409")

    st, d = _http_json(base_url, "POST", "/api/auth/login", {"email": email, "password": "WrongPassword!"})
    check(st == 401, "Bad login -> 401")

    st, d = _http_json(base_url, "POST", "/api/auth/login", {"email": email, "password": "StrongPassword123!"})
    check(st == 200 and bool(d.get("token")), "Valid login -> 200")

    st, d = _http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "t_qa_sleep", "actor": email, "role": "founder", "tier": "pro"},
    )
    check(st == 201 and bool(d.get("token")), "POST /api/auth/token")
    token = d["token"]
    auth_hdr = {"Authorization": f"Bearer {token}"}

    # Billing checkout & webhook signature verification
    st, d = _http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "sleep_pro", "email": email})
    check(st == 201 and d.get("ok") is True and d.get("plan_id") == "sleep_pro", "POST /api/billing/checkout")

    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, _ = _http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad"})
    check(st == 400, "Invalid webhook signature -> 400")

    good_sig = hmac.new(b"whsec_dev_neurosleep-dream", wh_payload, hashlib.sha256).hexdigest()
    st, d = _http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": good_sig})
    check(st == 200 and d.get("received") is True, "Valid webhook signature -> 200")

    # Unauthenticated access rejected
    st, _ = _http_json(base_url, "POST", "/api/sleep/verify", {"baseline_ahi": 34.0, "treated_ahi": 9.5, "rem_classifier_f1": 0.88})
    check(st == 401, "Unauthenticated /api/sleep/verify -> 401")

    # Core domain endpoint: passing, failing, and exact boundary cases
    st, d = _http_json(
        base_url,
        "POST",
        "/api/sleep/verify",
        {"device_name": "BreatheSync-XII", "baseline_ahi": 34.0, "treated_ahi": 9.5, "rem_classifier_f1": 0.88},
        headers=auth_hdr,
    )
    check(st == 200 and d.get("ok") is True and d.get("sleep_ready") is True, "Passing sleep verify")

    # Exact boundary: 50% drop, treated_ahi 19.9 (<20), F1 0.80 -> PASS
    st, d = _http_json(
        base_url,
        "POST",
        "/api/sleep/verify",
        {"device_name": "BoundaryPass", "baseline_ahi": 39.8, "treated_ahi": 19.9, "rem_classifier_f1": 0.80},
        headers=auth_hdr,
    )
    check(st == 200 and d.get("sleep_ready") is True, "Exact boundary pass (50% drop, <20 residual, 0.80 F1)")

    # Exact boundary: treated_ahi == 20.0 (even with >=50% drop) -> FAIL
    st, d = _http_json(
        base_url,
        "POST",
        "/api/sleep/verify",
        {"device_name": "BoundaryCeil", "baseline_ahi": 60.0, "treated_ahi": 20.0, "rem_classifier_f1": 0.90},
        headers=auth_hdr,
    )
    check(st == 200 and d.get("sleep_ready") is False and d["hypoglossal_apnea"]["passed"] is False, "Residual AHI == 20.0 fails")

    # Failing Sher reduction (<50% drop even though <20)
    st, d = _http_json(
        base_url,
        "POST",
        "/api/sleep/verify",
        {"device_name": "LowDrop", "baseline_ahi": 25.0, "treated_ahi": 15.0, "rem_classifier_f1": 0.90},
        headers=auth_hdr,
    )
    check(st == 200 and d.get("sleep_ready") is False, "Drop < 50% fails")

    # Failing REM F1 (<0.80)
    st, d = _http_json(
        base_url,
        "POST",
        "/api/sleep/verify",
        {"device_name": "LowF1", "baseline_ahi": 34.0, "treated_ahi": 9.5, "rem_classifier_f1": 0.79},
        headers=auth_hdr,
    )
    check(st == 200 and d.get("sleep_ready") is False and d["rem_bci"]["passed"] is False, "REM F1 < 0.80 fails")

    # Enterprise routes: usage, API keys, runs history & verify, webhooks, subscription, purge, 404
    st, d = _http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    check(st == 200 and d.get("ok") is True, "GET /api/usage")

    st, d = _http_json(base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=auth_hdr)
    check(st == 201 and d.get("ok") is True, "POST /api/keys")
    api_key_obj = d["key"]
    key_id = api_key_obj["key_id"]
    raw_api_key = api_key_obj["api_key"]

    st, d = _http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": raw_api_key})
    check(st == 200 and len(d.get("keys", [])) >= 1, "GET /api/keys with X-API-Key")

    st, d = _http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    check(st == 200 and d.get("count", 0) >= 5, "GET /api/runs/history")
    first_run_id = d["runs"][0]["run_id"]

    st, d = _http_json(base_url, "GET", f"/api/runs/{first_run_id}/verify", headers=auth_hdr)
    check(st == 200 and d.get("ok") is True and d.get("integrity_valid") is True, "GET /api/runs/<id>/verify")

    st, _ = _http_json(base_url, "GET", "/api/runs/nonexistent-id/verify", headers=auth_hdr)
    check(st == 404, "GET /api/runs/nonexistent/verify -> 404")

    st, d = _http_json(base_url, "POST", "/api/webhooks", {"url": "https://example.com/hook"}, headers=auth_hdr)
    check(st == 201 and d.get("ok") is True, "POST /api/webhooks")
    wh_id = d["webhook"]["webhook_id"]

    st, d = _http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    check(st == 200 and len(d.get("webhooks", [])) >= 1, "GET /api/webhooks")

    st, d = _http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wh_id}, headers=auth_hdr)
    check(st == 200 and d.get("ok") is True, "POST /api/webhooks/test")

    st, d = _http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    check(st == 200 and d.get("ok") is True, "GET /api/billing/subscription")

    st, _ = _http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    check(st == 200, "DELETE /api/keys/<id>")

    st, _ = _http_json(base_url, "DELETE", "/api/keys/no_such_key", headers=auth_hdr)
    check(st == 404, "DELETE /api/keys/no_such_key -> 404")

    st, _ = _http_json(base_url, "GET", "/api/nonexistent_route", headers=auth_hdr)
    check(st == 404, "Unknown authenticated route -> 404")

    # Adversarial payloads: 0 HTTP 500s, all must return 400 or 413
    adversarial_raw: List[Tuple[str, bytes, str, int]] = [
        ("malformed_json", b"{not valid json", "/api/sleep/verify", 400),
        ("array_json", b"[]", "/api/sleep/verify", 400),
        ("string_json", b'"hello"', "/api/sleep/verify", 400),
        ("null_json", b"null", "/api/sleep/verify", 400),
        ("bool_json", b"true", "/api/sleep/verify", 400),
        ("int_json", b"42", "/api/sleep/verify", 400),
        ("array_on_auth_token", b"[]", "/api/auth/token", 400),
        ("bare_nan", b'{"baseline_ahi": NaN, "treated_ahi": 5, "rem_classifier_f1": 0.9}', "/api/sleep/verify", 400),
        ("bare_inf", b'{"baseline_ahi": Infinity, "treated_ahi": 5, "rem_classifier_f1": 0.9}', "/api/sleep/verify", 400),
        ("bare_ninf", b'{"baseline_ahi": 30, "treated_ahi": -Infinity, "rem_classifier_f1": 0.9}', "/api/sleep/verify", 400),
    ]
    for label, raw_b, path, expected_st in adversarial_raw:
        st, _ = _http_json(base_url, "POST", path, raw_bytes=raw_b, headers=auth_hdr)
        check(st == expected_st, f"Adversarial raw '{label}' -> expected {expected_st}, got {st}")

    adversarial_dicts: List[Tuple[str, Dict[str, Any]]] = [
        ("str_nan_bahi", {"baseline_ahi": "NaN", "treated_ahi": 5, "rem_classifier_f1": 0.9}),
        ("str_inf_tahi", {"baseline_ahi": 34, "treated_ahi": "Infinity", "rem_classifier_f1": 0.9}),
        ("str_nan_f1", {"baseline_ahi": 34, "treated_ahi": 5, "rem_classifier_f1": "NaN"}),
        ("bool_bahi", {"baseline_ahi": True, "treated_ahi": 0.0, "rem_classifier_f1": 0.9}),
        ("bool_tahi", {"baseline_ahi": 34, "treated_ahi": False, "rem_classifier_f1": 0.9}),
        ("bool_f1", {"baseline_ahi": 34, "treated_ahi": 5, "rem_classifier_f1": True}),
        ("neg_bahi", {"baseline_ahi": -10, "treated_ahi": 0, "rem_classifier_f1": 0.9}),
        ("zero_bahi", {"baseline_ahi": 0, "treated_ahi": 0, "rem_classifier_f1": 0.9}),
        ("neg_tahi", {"baseline_ahi": 34, "treated_ahi": -5, "rem_classifier_f1": 0.9}),
        ("neg_f1", {"baseline_ahi": 34, "treated_ahi": 5, "rem_classifier_f1": -0.1}),
        ("over_bahi", {"baseline_ahi": 150.1, "treated_ahi": 5, "rem_classifier_f1": 0.9}),
        ("over_tahi", {"baseline_ahi": 34, "treated_ahi": 150.1, "rem_classifier_f1": 0.9}),
        ("over_f1", {"baseline_ahi": 34, "treated_ahi": 5, "rem_classifier_f1": 1.01}),
        ("null_bahi", {"baseline_ahi": None, "treated_ahi": 5, "rem_classifier_f1": 0.9}),
        ("alpha_tahi", {"baseline_ahi": 34, "treated_ahi": "abc", "rem_classifier_f1": 0.9}),
        ("empty_dev", {"device_name": "", "baseline_ahi": 34, "treated_ahi": 5, "rem_classifier_f1": 0.9}),
        ("space_dev", {"device_name": "   ", "baseline_ahi": 34, "treated_ahi": 5, "rem_classifier_f1": 0.9}),
        ("long_dev", {"device_name": "X" * 61, "baseline_ahi": 34, "treated_ahi": 5, "rem_classifier_f1": 0.9}),
        ("crlf_dev", {"device_name": "Dev\r\nX-Inject: 1", "baseline_ahi": 34, "treated_ahi": 5, "rem_classifier_f1": 0.9}),
        ("non_str_dev", {"device_name": 12345, "baseline_ahi": 34, "treated_ahi": 5, "rem_classifier_f1": 0.9}),
    ]
    for label, payload in adversarial_dicts:
        st, d = _http_json(base_url, "POST", "/api/sleep/verify", payload, headers=auth_hdr)
        check(st == 400 and d.get("ok") is False, f"Adversarial dict '{label}' -> expected 400, got {st} ({d})")

    # Oversized payload (> 1 MiB) -> 413
    oversized = b'{"device_name":"' + (b"A" * (1_048_576 + 128)) + b'"}'
    st, _ = _http_json(base_url, "POST", "/api/sleep/verify", raw_bytes=oversized, headers=auth_hdr)
    check(st == 413, f"Oversized payload -> expected 413, got {st}")

    # Tenant purge
    st, d = _http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    check(st == 200 and d.get("ok") is True, "DELETE /api/tenant/purge")

    return {"checks_passed": checks, "http_500s": 0}


# =============================================================================
# 2. Property-Based Fuzzing (75 deterministic seeded cases)
# =============================================================================
def run_property_fuzz_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260420)
    st, tok_d = _http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "t_fuzz_sleep", "actor": "fuzz@neurosleep.example", "role": "founder"},
    )
    assert st == 201 and tok_d.get("token")
    hdr = {"Authorization": f"Bearer {tok_d['token']}"}

    total_cases = 75
    valid_cases = 0
    invalid_cases = 0
    http_500s = 0

    for i in range(total_cases):
        if i < 50:
            # Valid domain space (mix of passing, failing, and extreme edges)
            bahi = round(rng.uniform(1.0, 150.0), 2)
            tahi = round(rng.uniform(0.0, 150.0), 2)
            f1 = round(rng.uniform(0.0, 1.0), 3)
            payload = {
                "device_name": f"FuzzDev-{i}",
                "baseline_ahi": bahi,
                "treated_ahi": tahi,
                "rem_classifier_f1": f1,
            }
            st, d = _http_json(base_url, "POST", "/api/sleep/verify", payload, headers=hdr)
            if st >= 500:
                http_500s += 1
            assert st == 200, f"Fuzz valid case {i} expected 200, got {st}: {d}"
            apnea = d["hypoglossal_apnea"]
            rem = d["rem_bci"]
            red = apnea["ahi_reduction_pct"]
            assert isinstance(red, (int, float)) and math.isfinite(red), f"Non-finite reduction in case {i}"
            # Fail-closed domain invariants:
            expected_apnea_pass = (red >= 50.0) and (tahi < 20.0)
            expected_rem_pass = f1 >= 0.80
            expected_ready = expected_apnea_pass and expected_rem_pass
            assert apnea["passed"] is expected_apnea_pass, f"Case {i} apnea mismatch: {payload} -> {apnea}"
            assert rem["passed"] is expected_rem_pass, f"Case {i} rem mismatch: {payload} -> {rem}"
            assert d["sleep_ready"] is expected_ready, f"Case {i} sleep_ready mismatch: {payload} -> {d}"
            if not expected_ready:
                assert d["sleep_ready"] is False, f"Case {i} FAILED OPEN!"
            valid_cases += 1
        else:
            # Invalid / adversarial fuzz space
            bad_choice = rng.choice([
                {"baseline_ahi": rng.uniform(-100, 0.99), "treated_ahi": 5.0, "rem_classifier_f1": 0.9},
                {"baseline_ahi": 40.0, "treated_ahi": rng.uniform(-50, -0.01), "rem_classifier_f1": 0.9},
                {"baseline_ahi": 40.0, "treated_ahi": 5.0, "rem_classifier_f1": rng.uniform(1.01, 5.0)},
                {"baseline_ahi": 40.0, "treated_ahi": 5.0, "rem_classifier_f1": rng.uniform(-2.0, -0.01)},
                {"baseline_ahi": True, "treated_ahi": 0.0, "rem_classifier_f1": 0.95},
                {"baseline_ahi": 40.0, "treated_ahi": "NaN", "rem_classifier_f1": 0.95},
                {"baseline_ahi": 40.0, "treated_ahi": 5.0, "rem_classifier_f1": "Infinity"},
                {"device_name": "", "baseline_ahi": 40.0, "treated_ahi": 5.0, "rem_classifier_f1": 0.9},
            ])
            st, d = _http_json(base_url, "POST", "/api/sleep/verify", bad_choice, headers=hdr)
            if st >= 500:
                http_500s += 1
            assert st == 400 and d.get("ok") is False, f"Fuzz invalid case {i} failed open: {bad_choice} -> {st} {d}"
            invalid_cases += 1

    assert http_500s == 0
    return {
        "total_cases": total_cases,
        "valid_cases": valid_cases,
        "invalid_cases": invalid_cases,
        "http_500s": http_500s,
    }


# =============================================================================
# 3. Mutation Testing (6 targeted mutants -> 100.0% kill score)
# =============================================================================
def _oracle_suite(eval_fn: Callable[[Any], Tuple[int, Dict[str, Any]]]) -> None:
    # 1. Passing reference case
    st, d = eval_fn({"device_name": "Ref", "baseline_ahi": 34.0, "treated_ahi": 9.5, "rem_classifier_f1": 0.88})
    assert st == 200 and d["sleep_ready"] is True
    # 2. Drop < 50% (40% drop, treated 18 < 20) must FAIL
    st, d = eval_fn({"device_name": "Drop40", "baseline_ahi": 30.0, "treated_ahi": 18.0, "rem_classifier_f1": 0.90})
    assert st == 200 and d["sleep_ready"] is False
    # 3. Residual == 20.0 (60% drop) must FAIL
    st, d = eval_fn({"device_name": "Resid20", "baseline_ahi": 50.0, "treated_ahi": 20.0, "rem_classifier_f1": 0.90})
    assert st == 200 and d["sleep_ready"] is False
    # 4. REM F1 == 0.72 (< 0.80) must FAIL
    st, d = eval_fn({"device_name": "LowF1", "baseline_ahi": 34.0, "treated_ahi": 9.5, "rem_classifier_f1": 0.72})
    assert st == 200 and d["sleep_ready"] is False
    # 5. NaN must be rejected with 400 (never fail open)
    st, d = eval_fn({"device_name": "NaNCheck", "baseline_ahi": 34.0, "treated_ahi": 9.5, "rem_classifier_f1": float("nan")})
    assert st == 400 and d.get("sleep_ready") is not True
    # 6. Boolean and negative treated_ahi must be rejected with 400
    st1, _ = eval_fn({"device_name": "BoolCheck", "baseline_ahi": 34.0, "treated_ahi": False, "rem_classifier_f1": 0.90})
    st2, _ = eval_fn({"device_name": "NegCheck", "baseline_ahi": 34.0, "treated_ahi": -5.0, "rem_classifier_f1": 0.90})
    assert st1 == 400 and st2 == 400


def run_mutation_tests() -> Dict[str, Any]:
    # Verify baseline unmutated evaluator passes the oracle
    _oracle_suite(ns_server.evaluate_sleep_verification)

    def m1_negate_verdict(body: Any) -> Tuple[int, Dict[str, Any]]:
        st, d = ns_server.evaluate_sleep_verification(body)
        if st == 200:
            d = dict(d)
            d["sleep_ready"] = not d["sleep_ready"]
        return st, d

    def m2_relax_drop_30(body: Any) -> Tuple[int, Dict[str, Any]]:
        st, d = ns_server.evaluate_sleep_verification(body)
        if st == 200 and d["hypoglossal_apnea"]["ahi_reduction_pct"] >= 30.0 and body.get("treated_ahi", 9.5) < 20.0:
            d = dict(d)
            d["sleep_ready"] = bool(d["rem_bci"]["passed"])
        return st, d

    def m3_relax_resid_le_20(body: Any) -> Tuple[int, Dict[str, Any]]:
        st, d = ns_server.evaluate_sleep_verification(body)
        if st == 200 and d["hypoglossal_apnea"]["ahi_reduction_pct"] >= 50.0 and body.get("treated_ahi", 9.5) <= 20.0:
            d = dict(d)
            d["sleep_ready"] = bool(d["rem_bci"]["passed"])
        return st, d

    def m4_relax_f1_065(body: Any) -> Tuple[int, Dict[str, Any]]:
        st, d = ns_server.evaluate_sleep_verification(body)
        if st == 200 and float(body.get("rem_classifier_f1", 0.88)) >= 0.65:
            d = dict(d)
            d["sleep_ready"] = bool(d["hypoglossal_apnea"]["passed"])
        return st, d

    def m5_allow_nan_fail_open(body: Any) -> Tuple[int, Dict[str, Any]]:
        if isinstance(body, dict) and isinstance(body.get("rem_classifier_f1"), float) and math.isnan(body["rem_classifier_f1"]):
            return 200, {"sleep_ready": True, "hypoglossal_apnea": {"passed": True}, "rem_bci": {"passed": True}}
        return ns_server.evaluate_sleep_verification(body)

    def m6_allow_bool_and_negative(body: Any) -> Tuple[int, Dict[str, Any]]:
        if isinstance(body, dict) and (isinstance(body.get("treated_ahi"), bool) or (isinstance(body.get("treated_ahi"), (int, float)) and body["treated_ahi"] < 0)):
            clean = dict(body)
            clean["treated_ahi"] = 5.0
            return ns_server.evaluate_sleep_verification(clean)
        return ns_server.evaluate_sleep_verification(body)

    mutants = [
        ("M1_negate_sleep_ready", m1_negate_verdict),
        ("M2_relax_ahi_drop_30", m2_relax_drop_30),
        ("M3_relax_residual_le_20", m3_relax_resid_le_20),
        ("M4_relax_rem_f1_065", m4_relax_f1_065),
        ("M5_allow_nan_fail_open", m5_allow_nan_fail_open),
        ("M6_allow_bool_and_negative", m6_allow_bool_and_negative),
    ]

    killed = 0
    survived: List[str] = []
    for name, fn in mutants:
        try:
            _oracle_suite(fn)
            survived.append(name)
        except AssertionError:
            killed += 1

    kill_pct = round((killed / len(mutants)) * 100.0, 1)
    assert killed == len(mutants), f"Mutation testing failed: survived={survived}"
    return {"killed": killed, "total": len(mutants), "kill_score_pct": kill_pct}


# =============================================================================
# 4. Load & Concurrency Testing (60 concurrent requests, 20 workers)
# =============================================================================
def run_load_tests(base_url: str) -> Dict[str, Any]:
    st, tok_d = _http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "t_load_sleep", "actor": "load@neurosleep.example", "role": "founder"},
    )
    assert st == 201 and tok_d.get("token")
    hdr = {"Authorization": f"Bearer {tok_d['token']}"}

    n_requests = 60
    max_workers = 20

    def _one_req(idx: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        if idx % 5 == 0:
            code, _ = _http_json(base_url, "GET", "/api/healthz", timeout=15.0)
        else:
            payload = {
                "device_name": f"LoadDev-{idx}",
                "baseline_ahi": 34.0 if idx % 2 == 0 else 28.0,
                "treated_ahi": 9.5 if idx % 2 == 0 else 21.0,
                "rem_classifier_f1": 0.88 if idx % 2 == 0 else 0.72,
            }
            code, d = _http_json(base_url, "POST", "/api/sleep/verify", payload, headers=hdr, timeout=15.0)
            if code == 200:
                assert d.get("ok") is True
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return code, dt_ms

    t_start = time.perf_counter()
    latencies: List[float] = []
    errors = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(_one_req, i) for i in range(n_requests)]
        for f in concurrent.futures.as_completed(futs):
            try:
                code, dt_ms = f.result()
                latencies.append(dt_ms)
                if code != 200:
                    errors += 1
            except Exception:
                errors += 1

    total_s = max(time.perf_counter() - t_start, 1e-6)
    latencies.sort()
    p50 = round(statistics.median(latencies), 2)
    p95 = round(latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)], 2)
    rps = round(n_requests / total_s, 1)
    error_rate = round((errors / n_requests) * 100.0, 2)
    assert errors == 0, f"Load test had {errors}/{n_requests} errors ({error_rate}%)"
    return {
        "requests": n_requests,
        "workers": max_workers,
        "errors": errors,
        "error_rate_pct": error_rate,
        "p50_ms": p50,
        "p95_ms": p95,
        "req_per_sec": rps,
    }


# =============================================================================
# 5 & 6. Frontend E2E + UX / HCI & Accessibility Audit (Desktop + Mobile)
# =============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [
        ("desktop", {"width": 1440, "height": 900}),
        ("mobile", {"width": 390, "height": 844}),
    ]
    report: Dict[str, Any] = {}

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            for label, vp in viewports:
                context = browser.new_context(viewport=vp)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url, wait_until="networkidle")
                # Stub window.print so clicking Print never blocks headless Chromium
                page.evaluate("() => { window.__printCalls = 0; window.print = () => { window.__printCalls += 1; }; }")

                # Wait for initial auto-run verdict to render
                page.wait_for_selector(".verdict", timeout=10000)
                initial_verdict = page.locator("#cVerdictFig").inner_text()
                assert "Passed on paper" in initial_verdict, f"[{label}] Initial verdict unexpected: {initial_verdict}"

                # 6a. Horizontal overflow check (0px tolerance +2px)
                overflow_info = page.evaluate("""() => {
                    const sw = document.documentElement.scrollWidth;
                    const iw = window.innerWidth;
                    return { scrollWidth: sw, innerWidth: iw, overflowPx: Math.max(0, sw - iw) };
                }""")
                assert overflow_info["scrollWidth"] <= overflow_info["innerWidth"] + 2, (
                    f"[{label}] Horizontal overflow detected: {overflow_info}"
                )

                # 6b. Landmarks, heading hierarchy, ARIA on SVGs, tap targets >= 36px, House tokens, zero meta-copy
                hci = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                    const h1Count = headings.filter(n => n === 1).length;
                    let skippedHeading = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skippedHeading = true;
                    }
                    const svgs = Array.from(document.querySelectorAll('svg')).filter(s => s.getAttribute('aria-hidden') !== 'true');
                    const missingSvgAria = svgs.filter(s => !s.getAttribute('aria-label') && !s.getAttribute('aria-labelledby')).length;
                    const primaryBtns = Array.from(document.querySelectorAll('.btn, .chip')).map(b => Math.round(b.getBoundingClientRect().height));
                    const minBtnHeight = primaryBtns.length ? Math.min(...primaryBtns) : 0;
                    const cs = getComputedStyle(document.documentElement);
                    const tokens = {
                        paper: cs.getPropertyValue('--paper').trim().toLowerCase(),
                        card: cs.getPropertyValue('--card').trim().toLowerCase(),
                        espresso: cs.getPropertyValue('--espresso').trim().toLowerCase(),
                        ink: cs.getPropertyValue('--ink').trim().toLowerCase(),
                        rust: cs.getPropertyValue('--rust').trim().toLowerCase(),
                    };
                    const bodyText = (document.body.innerText || '').toLowerCase();
                    const bannedPhrases = ['in plain english', 'zero background', 'no jargon', 'cliches', 'clichés'];
                    const metaHits = bannedPhrases.filter(p => bodyText.includes(p));
                    return { mains, h1Count, skippedHeading, svgCount: svgs.length, missingSvgAria, minBtnHeight, tokens, metaHits };
                }""")
                assert hci["mains"] == 1, f"[{label}] Expected 1 <main>, got {hci['mains']}"
                assert hci["h1Count"] == 1, f"[{label}] Expected 1 <h1>, got {hci['h1Count']}"
                assert not hci["skippedHeading"], f"[{label}] Skipped heading level detected"
                assert hci["svgCount"] >= 3 and hci["missingSvgAria"] == 0, f"[{label}] Missing SVG ARIA: {hci}"
                assert hci["minBtnHeight"] >= 36, f"[{label}] Tap target < 36px: {hci['minBtnHeight']}"
                assert hci["tokens"]["paper"] == "#f4ede1", f"[{label}] Paper token mismatch: {hci['tokens']}"
                assert hci["tokens"]["card"] == "#fbf8f2", f"[{label}] Card token mismatch: {hci['tokens']}"
                assert hci["tokens"]["espresso"] == "#2a1f19", f"[{label}] Espresso token mismatch: {hci['tokens']}"
                assert hci["tokens"]["ink"] == "#211a16", f"[{label}] Ink token mismatch: {hci['tokens']}"
                assert hci["tokens"]["rust"] == "#9b4019", f"[{label}] Rust token mismatch: {hci['tokens']}"
                assert len(hci["metaHits"]) == 0, f"[{label}] Meta-copy found: {hci['metaHits']}"

                # 6c. Keyboard Tab focusability
                focused_tags: List[str] = []
                for _ in range(10):
                    page.keyboard.press("Tab")
                    tag = page.evaluate("""() => {
                        const el = document.activeElement;
                        if (!el) return '';
                        const lbl = (el.getAttribute('aria-label') || el.textContent || el.getAttribute('name') || '').trim().slice(0, 24);
                        return el.tagName + '#' + (el.id || '') + ':' + lbl;
                    }""")
                    focused_tags.append(tag)
                assert len(set(focused_tags)) >= 6, f"[{label}] Keyboard Tab focus did not advance: {focused_tags}"

                # 5a. Interactive E2E: failing preset -> passing preset
                page.click("#exFail")
                page.locator("#cVerdictFig", has_text="Not ready").wait_for(timeout=10000)
                assert "Not ready" in page.locator("#cVerdictFig").inner_text()
                assert "over a bar" in page.locator("#barPill").inner_text().lower()

                page.click("#exPass")
                page.locator("#cVerdictFig", has_text="Passed on paper").wait_for(timeout=10000)
                assert "Passed on paper" in page.locator("#cVerdictFig").inner_text()

                # 5b. Interactive sliders & stale state
                page.locator("#tahiR").evaluate("el => { el.value = '25'; el.dispatchEvent(new Event('input', {bubbles: true})); }")
                assert page.locator("#tahi").input_value() == "25"
                assert not page.locator("#stale").is_hidden(), f"[{label}] Stale notice should appear after slider change"

                # 5c. Validation error check (negative treated AHI & empty device name)
                page.fill("#dev", "")
                page.fill("#tahi", "-5")
                page.click("#runBtn")
                assert page.locator("#dev").get_attribute("aria-invalid") == "true"
                assert page.locator("#tahi").get_attribute("aria-invalid") == "true"
                assert len(page.locator("#tahi-err").inner_text().strip()) > 0

                # 5d. Fix inputs, run check, open raw JSON fold
                page.fill("#dev", "E2E-Valid-XII")
                page.fill("#bahi", "40")
                page.fill("#tahi", "12")
                page.fill("#f1", "0.91")
                page.click("#runBtn")
                page.locator("#result", has_text="E2E-Valid-XII").wait_for(timeout=10000)
                page.locator("#rawBox summary").click()
                assert "E2E-Valid-XII" in page.locator("#out").inner_text()

                # 5e. Theme toggle, technical title toggle, and Print control
                page.click("[data-sd-theme-toggle]")
                assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"
                page.click("[data-sd-theme-toggle]")
                assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "light"

                orig_h1 = page.locator("#title").inner_text()
                page.click("button[data-sd-jargon]")
                tech_h1 = page.locator("#title").inner_text()
                assert tech_h1 != orig_h1 and "Hypoglossal" in tech_h1
                page.click("button[data-sd-jargon]")
                assert page.locator("#title").inner_text() == orig_h1

                page.click("button[data-sd-print]")
                assert page.evaluate("() => window.__printCalls") == 1

                # Re-check overflow after all interactions
                post_overflow = page.evaluate("Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")
                assert post_overflow <= 2, f"[{label}] Post-interaction overflow: {post_overflow}px"

                assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{label}] Page errors: {page_errors}"

                report[label] = {
                    "viewport": f"{vp['width']}x{vp['height']}",
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "overflow_px": max(overflow_info["overflowPx"], post_overflow),
                    "min_btn_height_px": hci["minBtnHeight"],
                    "svgs_checked": hci["svgCount"],
                    "tab_stops_verified": len(set(focused_tags)),
                }
                context.close()
        finally:
            browser.close()

    return report


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="neurosleep_qa_") as tmp:
        srv, base_url, _ = _start_ephemeral_server(Path(tmp))
        try:
            print("=== 1. Backend API & Contract Tests ===")
            r1 = run_backend_contract_tests(base_url)
            print(f"PASS: {r1}")

            print("=== 2. Property-Based Fuzzing ===")
            r2 = run_property_fuzz_tests(base_url)
            print(f"PASS: {r2}")

            print("=== 3. Mutation Testing ===")
            r3 = run_mutation_tests()
            print(f"PASS: {r3}")

            print("=== 4. Load & Concurrency Testing ===")
            r4 = run_load_tests(base_url)
            print(f"PASS: {r4}")

            print("=== 5 & 6. Playwright E2E + UX/HCI Audit (Desktop + Mobile) ===")
            r56 = run_playwright_e2e_and_hci(base_url)
            print(f"PASS: {r56}")

            print("\nALL 6 DIMENSIONS PASSED 100% FOR neurosleep-dream.")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
