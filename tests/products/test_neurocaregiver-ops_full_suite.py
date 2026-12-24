"""Comprehensive 6-Dimension QA, Security, Mutation, Load & Playwright HCI Suite for neurocaregiver-ops.

Run directly:
    python tests/products/test_neurocaregiver-ops_full_suite.py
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

SERVER_PATH = FACTORY_ROOT / "products" / "neurocaregiver-ops" / "server.py"
spec = importlib.util.spec_from_file_location("neurocaregiver_ops_server", SERVER_PATH)
assert spec and spec.loader
nc_server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nc_server)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, str], bytes]:
    url = base_url + path
    hdrs = dict(headers or {})
    data: bytes | None = raw_bytes
    if data is None and body is not None:
        data = json.dumps(body, allow_nan=True).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers.items()), err.read()


def http_json(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
) -> Tuple[int, Dict[str, Any]]:
    status, _, raw = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers)
    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else {}
    except Exception:
        parsed = {"_raw": raw.decode("utf-8", errors="replace")}
    return status, parsed


def start_ephemeral_server(tmp_dir: Path):
    srv = nc_server.build_server(host="127.0.0.1", port=0, data_dir=tmp_dir)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    return srv, f"http://127.0.0.1:{port}"


# ---------------------------------------------------------------------------
# 1. Backend API & Contract Tests
# ---------------------------------------------------------------------------
def run_backend_api_tests(base_url: str) -> Dict[str, Any]:
    checks = 0
    server_500s = 0

    def track(status: int) -> int:
        nonlocal checks, server_500s
        checks += 1
        if status >= 500:
            server_500s += 1
        assert status < 500, f"Unexpected HTTP 5xx: {status}"
        return status

    # Public routes
    st, hdrs, raw = http_req(base_url, "GET", "/")
    track(st)
    assert st == 200 and b"NeuroCaregiver Ops" in raw
    assert "X-Request-Id" in hdrs or "x-request-id" in {k.lower() for k in hdrs}

    st, _, raw = http_req(base_url, "GET", "/app")
    track(st)
    assert st == 200 and b"NeuroCaregiver Ops" in raw

    st, data = http_json(base_url, "GET", "/api/healthz")
    track(st)
    assert st == 200 and data["status"] == "ok" and data["product"] == "neurocaregiver-ops"

    st, data = http_json(base_url, "GET", "/api/pricing")
    track(st)
    assert st == 200 and data["ok"] is True and len(data["tiers"]) == 2

    # Auth: register, login, token
    st, reg = http_json(
        base_url,
        "POST",
        "/api/auth/register",
        {"email": "nurse@caregiver-test.io", "password": "StrongPassword!123"},
    )
    track(st)
    assert st == 201 and reg["ok"] is True and reg.get("token")

    st, login = http_json(
        base_url,
        "POST",
        "/api/auth/login",
        {"email": "nurse@caregiver-test.io", "password": "StrongPassword!123"},
    )
    track(st)
    assert st == 200 and login["ok"] is True and login.get("token")

    st, tok_res = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "t_contract", "actor": "coord@caregiver-test.io"},
    )
    track(st)
    assert st == 201 and tok_res["ok"] is True and tok_res.get("token")
    auth_hdr = {"Authorization": f"Bearer {tok_res['token']}"}

    # Billing checkout & webhook
    st, chk = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "neurocaregiver-ops_pro"})
    track(st)
    assert st == 201 and chk["ok"] is True and chk["checkout_session_id"].startswith("cs_live_")

    wh_payload = json.dumps({"type": "checkout.session.completed"}).encode("utf-8")
    st, wh_bad = http_json(
        base_url,
        "POST",
        "/api/billing/webhook",
        raw_bytes=wh_payload,
        headers={"Content-Type": "application/json", "X-Stripe-Signature": "bad_sig"},
    )
    track(st)
    assert st == 400 and wh_bad["ok"] is False

    wh_sig = hmac.new(b"whsec_dev_neurocaregiver-ops", wh_payload, hashlib.sha256).hexdigest()
    st, wh_ok = http_json(
        base_url,
        "POST",
        "/api/billing/webhook",
        raw_bytes=wh_payload,
        headers={"Content-Type": "application/json", "X-Stripe-Signature": wh_sig},
    )
    track(st)
    assert st == 200 and wh_ok["ok"] is True and wh_ok["received"] is True

    # Unauthenticated verify must be 401
    st, unauth = http_json(
        base_url,
        "POST",
        "/api/neurocaregiver-ops/verify",
        {"total_rows": 8, "passed_rows": 7, "blocked_rows": 1, "unclear_rows": 0},
    )
    track(st)
    assert st == 401 and unauth["ok"] is False

    # Passing week (87.5%)
    st, res = http_json(
        base_url,
        "POST",
        "/api/neurocaregiver-ops/verify",
        {"total_rows": 8, "passed_rows": 7, "blocked_rows": 1, "unclear_rows": 0},
        headers=auth_hdr,
    )
    track(st)
    assert st == 200 and res["ok"] is True and res["passed"] is True
    assert res["pass_pct"] == 87.5 and len(res["receipt_sha256"]) == 64

    # Exact 85.0% boundary
    st, res = http_json(
        base_url,
        "POST",
        "/api/neurocaregiver-ops/verify",
        {"total_rows": 100, "passed_rows": 85, "blocked_rows": 15, "unclear_rows": 0},
        headers=auth_hdr,
    )
    track(st)
    assert st == 200 and res["passed"] is True and res["pass_pct"] == 85.0

    # Below 85.0% boundary (84.0%)
    st, res = http_json(
        base_url,
        "POST",
        "/api/neurocaregiver-ops/verify",
        {"total_rows": 100, "passed_rows": 84, "blocked_rows": 16, "unclear_rows": 0},
        headers=auth_hdr,
    )
    track(st)
    assert st == 200 and res["passed"] is False and res["pass_pct"] == 84.0

    # Unclear row forces fail even at 90%
    st, res = http_json(
        base_url,
        "POST",
        "/api/neurocaregiver-ops/verify",
        {"total_rows": 10, "passed_rows": 9, "blocked_rows": 0, "unclear_rows": 1},
        headers=auth_hdr,
    )
    track(st)
    assert st == 200 and res["passed"] is False and res["pass_pct"] == 90.0

    # Empty week (0 rows) must NOT fail open
    st, res = http_json(
        base_url,
        "POST",
        "/api/neurocaregiver-ops/verify",
        {"total_rows": 0, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0},
        headers=auth_hdr,
    )
    track(st)
    assert st == 200 and res["passed"] is False and res["pass_pct"] == 0.0

    # Malformed & boundary inputs -> must return 400 (NEVER 500)
    bad_raw_payloads = [
        b"{not-valid-json",
        b"[1, 2, 3]",
        b'"just-a-string"',
        b"null",
        b'{"total_rows": NaN, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": Infinity, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": -Infinity, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
    ]
    for raw_b in bad_raw_payloads:
        st, err = http_json(
            base_url,
            "POST",
            "/api/neurocaregiver-ops/verify",
            raw_bytes=raw_b,
            headers={**auth_hdr, "Content-Type": "application/json"},
        )
        track(st)
        assert st == 400 and err.get("ok") is False, f"Expected 400 for {raw_b!r}, got {st} {err}"

    bad_json_payloads = [
        {"total_rows": True, "passed_rows": 1, "blocked_rows": 0, "unclear_rows": 0},
        {"total_rows": 1, "passed_rows": False, "blocked_rows": 1, "unclear_rows": 0},
        {"total_rows": -5, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0},
        {"total_rows": 8, "passed_rows": -1, "blocked_rows": 9, "unclear_rows": 0},
        {"total_rows": 8.5, "passed_rows": 8, "blocked_rows": 0, "unclear_rows": 0},
        {"total_rows": "8", "passed_rows": 8, "blocked_rows": 0, "unclear_rows": 0},
        {"total_rows": None, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0},
        {"total_rows": 8, "passed_rows": 9, "blocked_rows": 0, "unclear_rows": 0},
        {"total_rows": 8, "passed_rows": 5, "blocked_rows": 0, "unclear_rows": 0},
        {"total_rows": 1000001, "passed_rows": 1000001, "blocked_rows": 0, "unclear_rows": 0},
    ]
    for payload in bad_json_payloads:
        st, err = http_json(base_url, "POST", "/api/neurocaregiver-ops/verify", payload, headers=auth_hdr)
        track(st)
        assert st == 400 and err.get("ok") is False, f"Expected 400 for {payload!r}, got {st} {err}"

    # Enterprise routes
    st, usage = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    track(st)
    assert st == 200 and usage["ok"] is True

    st, key_res = http_json(base_url, "POST", "/api/keys", {"label": "CI Key"}, headers=auth_hdr)
    track(st)
    assert st == 201 and key_res["ok"] is True
    key_id = key_res["key"]["key_id"]

    st, keys_list = http_json(base_url, "GET", "/api/keys", headers=auth_hdr)
    track(st)
    assert st == 200 and any(k["key_id"] == key_id for k in keys_list["keys"])

    st, rev = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    track(st)
    assert st == 200 and rev["revoked"] is True

    st, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    track(st)
    assert st == 200 and hist["count"] >= 5
    run_id = hist["runs"][0]["run_id"]

    st, rv = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    track(st)
    assert st == 200 and rv["ok"] is True and rv["integrity_valid"] is True

    st, whc = http_json(base_url, "POST", "/api/webhooks", {"url": "https://hooks.example.org/caregiver"}, headers=auth_hdr)
    track(st)
    assert st == 201 and whc["ok"] is True
    wid = whc["webhook"]["webhook_id"]

    st, whl = http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    track(st)
    assert st == 200 and any(w["webhook_id"] == wid for w in whl["webhooks"])

    st, wht = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wid}, headers=auth_hdr)
    track(st)
    assert st == 200 and wht["ok"] is True

    st, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    track(st)
    assert st == 200 and sub["ok"] is True

    st, nf = http_json(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    track(st)
    assert st == 404 and nf["ok"] is False

    assert server_500s == 0
    return {"checks": checks, "server_500s": server_500s}


# ---------------------------------------------------------------------------
# 2. Property-Based Testing (80 deterministic seeded fuzz cases)
# ---------------------------------------------------------------------------
def run_property_based_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260405)
    st, tok = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t_prop", "actor": "fuzz@test.io"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok['token']}"}

    total_cases = 80
    valid_cases = 0
    invalid_cases = 0
    server_500s = 0

    for i in range(total_cases):
        mode = i % 4
        if mode in (0, 1):
            # Valid consistent row partition
            total = rng.randint(0, 500)
            if total == 0:
                passed = blocked = unclear = 0
            else:
                passed = rng.randint(0, total)
                rem = total - passed
                blocked = rng.randint(0, rem)
                unclear = rem - blocked
            payload = {
                "total_rows": total,
                "passed_rows": passed,
                "blocked_rows": blocked,
                "unclear_rows": unclear,
            }
            st, res = http_json(base_url, "POST", "/api/neurocaregiver-ops/verify", payload, headers=auth_hdr)
            if st >= 500:
                server_500s += 1
            assert st == 200, f"Expected 200 on valid case {payload}, got {st} {res}"
            pct = res["pass_pct"]
            assert isinstance(pct, (int, float)) and math.isfinite(pct)
            assert 0.0 <= pct <= 100.0
            # Gate invariants: never fail open
            if total == 0:
                assert res["passed"] is False
            if unclear > 0:
                assert res["passed"] is False
            if pct < 85.0:
                assert res["passed"] is False
            expected_ok = (total > 0) and (unclear == 0) and (pct >= 85.0)
            assert res["passed"] is expected_ok
            valid_cases += 1
        elif mode == 2:
            # Inconsistent sum (must reject 400, never fail open)
            total = rng.randint(1, 200)
            passed = rng.randint(0, total)
            blocked = rng.randint(0, total)
            unclear = rng.randint(0, total)
            if passed + blocked + unclear == total:
                passed += 1
            payload = {
                "total_rows": total,
                "passed_rows": passed,
                "blocked_rows": blocked,
                "unclear_rows": unclear,
            }
            st, res = http_json(base_url, "POST", "/api/neurocaregiver-ops/verify", payload, headers=auth_hdr)
            if st >= 500:
                server_500s += 1
            assert st == 400 and res.get("ok") is False
            invalid_cases += 1
        else:
            # Adversarial types (bool, negative, float, string, NaN/Inf)
            adversarial_vals = [
                True,
                False,
                -rng.randint(1, 50),
                rng.uniform(0.1, 9.9),
                "10",
                None,
                float("nan"),
                float("inf"),
                float("-inf"),
                100_005,
            ]
            bad_val = rng.choice(adversarial_vals)
            field = rng.choice(["total_rows", "passed_rows", "blocked_rows", "unclear_rows"])
            payload = {"total_rows": 10, "passed_rows": 9, "blocked_rows": 1, "unclear_rows": 0}
            payload[field] = bad_val
            st, res = http_json(base_url, "POST", "/api/neurocaregiver-ops/verify", payload, headers=auth_hdr)
            if st >= 500:
                server_500s += 1
            assert st == 400 and res.get("ok") is False, f"Adversarial {payload} returned {st} {res}"
            invalid_cases += 1

    assert server_500s == 0
    return {
        "total_cases": total_cases,
        "valid_cases": valid_cases,
        "invalid_cases": invalid_cases,
        "server_500s": server_500s,
    }


# ---------------------------------------------------------------------------
# 3. Mutation Testing (>= 5 targeted mutants, assert 100% kill score)
# ---------------------------------------------------------------------------
def _spec_check_evaluator(eval_fn: Callable[[Any], Dict[str, Any]]) -> None:
    # Exact 85.0% passes
    r_exact = eval_fn({"total_rows": 100, "passed_rows": 85, "blocked_rows": 15, "unclear_rows": 0})
    assert r_exact["passed"] is True and r_exact["pass_pct"] == 85.0

    # 82.0% MUST fail
    r_below = eval_fn({"total_rows": 100, "passed_rows": 82, "blocked_rows": 18, "unclear_rows": 0})
    assert r_below["passed"] is False

    # Unclear row MUST fail even at 90%
    r_unclear = eval_fn({"total_rows": 10, "passed_rows": 9, "blocked_rows": 0, "unclear_rows": 1})
    assert r_unclear["passed"] is False

    # Empty MUST fail
    r_empty = eval_fn({"total_rows": 0, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0})
    assert r_empty["passed"] is False and r_empty["pass_pct"] == 0.0

    # Booleans and NaN MUST raise ValueError
    for bad in (
        {"total_rows": True, "passed_rows": 1, "blocked_rows": 0, "unclear_rows": 0},
        {"total_rows": float("nan"), "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0},
        {"total_rows": 5, "passed_rows": 6, "blocked_rows": 0, "unclear_rows": 0},
    ):
        raised = False
        try:
            eval_fn(bad)
        except ValueError:
            raised = True
        assert raised, f"Expected ValueError for {bad}"


def run_mutation_tests() -> Dict[str, Any]:
    # Verify real implementation satisfies the spec
    _spec_check_evaluator(nc_server.evaluate_caregiver_week)

    def m1_threshold_relaxed(body: Any) -> Dict[str, Any]:
        return nc_server.evaluate_caregiver_week(body, threshold_pct=80.0)

    def m2_unclear_ignored(body: Any) -> Dict[str, Any]:
        res = nc_server.evaluate_caregiver_week(body)
        res["passed"] = bool(res["total_rows"] > 0 and res["pass_pct"] >= 85.0)
        return res

    def m3_empty_fails_open(body: Any) -> Dict[str, Any]:
        res = nc_server.evaluate_caregiver_week(body)
        if res["total_rows"] == 0:
            res["passed"] = True
        return res

    def m4_strict_gt_threshold(body: Any) -> Dict[str, Any]:
        res = nc_server.evaluate_caregiver_week(body)
        res["passed"] = bool(res["total_rows"] > 0 and res["unclear_rows"] == 0 and res["pass_pct"] > 85.0)
        return res

    def m5_bool_bypass(body: Any) -> Dict[str, Any]:
        if isinstance(body, dict) and isinstance(body.get("total_rows"), bool):
            return {"passed": True, "pass_pct": 100.0, "total_rows": 1, "passed_rows": 1, "blocked_rows": 0, "unclear_rows": 0}
        return nc_server.evaluate_caregiver_week(body)

    mutants = [
        ("M1_threshold_relaxed", m1_threshold_relaxed),
        ("M2_unclear_ignored", m2_unclear_ignored),
        ("M3_empty_fails_open", m3_empty_fails_open),
        ("M4_strict_gt_threshold", m4_strict_gt_threshold),
        ("M5_bool_bypass", m5_bool_bypass),
    ]

    killed = 0
    survived: List[str] = []
    for name, fn in mutants:
        try:
            _spec_check_evaluator(fn)
            survived.append(name)
        except AssertionError:
            killed += 1

    kill_rate = (killed / len(mutants)) * 100.0
    assert killed == len(mutants), f"Mutants survived: {survived}"
    return {"total_mutants": len(mutants), "killed": killed, "kill_rate_pct": kill_rate}


# ---------------------------------------------------------------------------
# 4. Load & Concurrency Testing (60 concurrent requests)
# ---------------------------------------------------------------------------
def run_load_concurrency_tests(base_url: str) -> Dict[str, Any]:
    st, tok = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t_load", "actor": "load@test.io"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok['token']}"}

    n_requests = 60
    max_workers = 12
    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(idx: int) -> Tuple[int, float, str]:
        payload = {"total_rows": 8, "passed_rows": 7, "blocked_rows": 1, "unclear_rows": 0}
        t0 = time.perf_counter()
        try:
            code, res = http_json(base_url, "POST", "/api/neurocaregiver-ops/verify", payload, headers=auth_hdr)
            dt = (time.perf_counter() - t0) * 1000.0
            if code != 200 or not res.get("receipt_sha256"):
                return code, dt, f"req {idx}: status={code} body={res}"
            return code, dt, ""
        except Exception as exc:
            dt = (time.perf_counter() - t0) * 1000.0
            return 0, dt, f"req {idx}: exc={exc}"

    t_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(worker, i) for i in range(n_requests)]
        for fut in concurrent.futures.as_completed(futs):
            _, dt, err = fut.result()
            latencies_ms.append(dt)
            if err:
                errors.append(err)
    total_sec = time.perf_counter() - t_start

    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95 = latencies_ms[min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)]
    rps = n_requests / total_sec if total_sec > 0 else 0.0
    error_rate = (len(errors) / n_requests) * 100.0

    assert len(errors) == 0, f"Load test had {len(errors)} errors: {errors[:5]}"
    return {
        "requests": n_requests,
        "workers": max_workers,
        "error_rate_pct": round(error_rate, 2),
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(rps, 2),
    }


# ---------------------------------------------------------------------------
# 5 & 6. Frontend E2E + UX/HCI Testing via Playwright (Desktop 1440 + Mobile 390)
# ---------------------------------------------------------------------------
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [
        ("desktop", {"width": 1440, "height": 900}),
        ("mobile", {"width": 390, "height": 844}),
    ]
    results: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for label, vp in viewports:
                context = browser.new_context(viewport=vp, accept_downloads=True)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []

                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url + "/", wait_until="networkidle")
                # Wait for async token + verify receipt to complete
                page.wait_for_function(
                    "() => document.getElementById('server-receipt').textContent.includes('Run receipt:')",
                    timeout=5000,
                )

                # Check overflow
                overflow = page.evaluate(
                    "() => ({ scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })"
                )
                assert overflow["scrollWidth"] <= overflow["innerWidth"] + 2, (
                    f"{label} horizontal overflow: scrollWidth={overflow['scrollWidth']} > innerWidth={overflow['innerWidth']}"
                )

                # Initial passing state check (no gauge-room contradiction!)
                verdict_title = page.locator("#verdict-title").text_content() or ""
                gauge_room = page.locator("#gauge-room").text_content() or ""
                assert "Meets the 85% line" in verdict_title, f"Unexpected initial verdict: {verdict_title}"
                assert "to spare" in gauge_room, f"Gauge room contradiction: {gauge_room}"
                assert page.locator("#row-strip button.tile").count() == 8

                # Interactive workflow: Flagged example -> Passing example -> Run check
                page.locator("#btn-ex-fail").click()
                assert "Hold / Flagged" in (page.locator("#verdict-title").text_content() or "")
                assert page.locator("#verdict-box").evaluate("el => el.classList.contains('fail')") is True

                page.locator("#btn-ex-pass").click()
                assert "Meets the 85% line" in (page.locator("#verdict-title").text_content() or "")

                page.locator("#btn-run").click()
                page.wait_for_timeout(150)

                # Interactive row strip tile click cycles status (done -> fail -> pending -> pass)
                first_tile = page.locator("#row-strip button.tile").first
                t0_text = first_tile.text_content() or ""
                assert "done" in t0_text
                first_tile.click()
                assert "fail" in (page.locator("#row-strip button.tile").first.text_content() or "")
                page.locator("#row-strip button.tile").first.click()
                assert "pending" in (page.locator("#row-strip button.tile").first.text_content() or "")
                page.locator("#row-strip button.tile").first.click()
                assert "pass" in (page.locator("#row-strip button.tile").first.text_content() or "")

                # SVG Burden Simulator presets & sliders
                page.locator("#cg-ex-fail").click()
                assert "ABANDONMENT RISK" in (page.locator("#cg-pill").text_content() or "")
                svg_fail_html = page.locator("#cg-svg").inner_html()
                page.locator("#cg-ex-safe").click()
                assert "RETENTION SAFE" in (page.locator("#cg-pill").text_content() or "")
                svg_safe_html = page.locator("#cg-svg").inner_html()
                assert svg_fail_html != svg_safe_html

                # Slider interaction
                page.locator("#cg-min").fill("20")
                page.locator("#cg-min").dispatch_event("input")
                assert "20 min / day" in (page.locator("#cg-min-lbl").text_content() or "")
                page.locator("#cg-ex-safe").click()

                # Theme toggle
                theme_btn = page.locator("#themeBtn")
                theme_btn.click()
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
                assert theme_btn.get_attribute("aria-pressed") == "true"
                theme_btn.click()
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"
                assert theme_btn.get_attribute("aria-pressed") == "false"

                # Download report & Print control check
                with page.expect_download(timeout=5000) as dl_info:
                    page.locator("#btn-dl").click()
                dl = dl_info.value
                assert dl.suggested_filename.endswith(".txt")
                assert page.locator("#btn-print").is_visible()

                # Accessibility & HCI checks
                hci = page.evaluate(
                    """() => {
                    const mains = document.querySelectorAll('main').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                    const h1Count = headings.filter(n => n === 1).length;
                    let skippedLevel = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skippedLevel = true;
                    }
                    const gaugeAria = !!document.getElementById('gauge-svg')?.getAttribute('aria-label');
                    const cgAria = !!document.getElementById('cg-svg')?.getAttribute('aria-label');
                    const stripAria = !!document.getElementById('row-strip')?.getAttribute('aria-label');
                    const minBtnH = Math.min(...Array.from(document.querySelectorAll('.btn, .bar-btn')).map(b => b.getBoundingClientRect().height));
                    const minTileH = Math.min(...Array.from(document.querySelectorAll('.tile')).map(b => b.getBoundingClientRect().height));
                    const bgColor = getComputedStyle(document.body).backgroundColor;
                    return { mains, h1Count, skippedLevel, gaugeAria, cgAria, stripAria, minBtnH, minTileH, bgColor };
                }"""
                )
                assert hci["mains"] == 1, f"{label}: expected 1 <main>, got {hci['mains']}"
                assert hci["h1Count"] == 1, f"{label}: expected 1 <h1>, got {hci['h1Count']}"
                assert hci["skippedLevel"] is False, f"{label}: skipped heading level"
                assert hci["gaugeAria"] and hci["cgAria"] and hci["stripAria"], f"{label}: missing aria-label on SVGs/strip"
                assert hci["minBtnH"] >= 36.0, f"{label}: primary button tap target too small: {hci['minBtnH']}"
                assert hci["minTileH"] >= 36.0, f"{label}: tile tap target too small: {hci['minTileH']}"
                # Warm paper background rgb(244, 237, 225) == #f4ede1
                assert hci["bgColor"] == "rgb(244, 237, 225)", f"{label}: unexpected light bg {hci['bgColor']}"

                # Keyboard Tab focusability
                page.keyboard.press("Tab")
                active_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert active_tag not in ("", "BODY", "HTML"), f"{label}: Tab did not focus interactive element ({active_tag})"

                assert len(console_errors) == 0, f"{label}: console errors: {console_errors}"
                assert len(page_errors) == 0, f"{label}: page errors: {page_errors}"

                results[label] = {
                    "viewport": f"{vp['width']}x{vp['height']}",
                    "overflow_px": max(0, overflow["scrollWidth"] - overflow["innerWidth"]),
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "min_btn_height_px": round(hci["minBtnH"], 1),
                    "min_tile_height_px": round(hci["minTileH"], 1),
                    "keyboard_focus_tag": active_tag,
                }
                context.close()
        finally:
            browser.close()

    return results


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="nc_ops_qa_") as td:
        srv, base_url = start_ephemeral_server(Path(td))
        try:
            print("=== 1. Backend API & Contract Tests ===")
            r_api = run_backend_api_tests(base_url)
            print(f"PASS | checks={r_api['checks']} server_500s={r_api['server_500s']}")

            print("=== 2. Property-Based Fuzz Testing ===")
            r_prop = run_property_based_tests(base_url)
            print(
                f"PASS | total={r_prop['total_cases']} valid={r_prop['valid_cases']} "
                f"invalid={r_prop['invalid_cases']} server_500s={r_prop['server_500s']}"
            )

            print("=== 3. Mutation Testing ===")
            r_mut = run_mutation_tests()
            print(f"PASS | killed={r_mut['killed']}/{r_mut['total_mutants']} ({r_mut['kill_rate_pct']:.1f}%)")

            print("=== 4. Load & Concurrency Testing ===")
            r_load = run_load_concurrency_tests(base_url)
            print(
                f"PASS | reqs={r_load['requests']} err_rate={r_load['error_rate_pct']}% "
                f"p50={r_load['p50_ms']}ms p95={r_load['p95_ms']}ms throughput={r_load['req_per_sec']} req/s"
            )

            print("=== 5 & 6. Playwright E2E + UX/HCI (Desktop 1440 + Mobile 390) ===")
            r_ui = run_playwright_e2e_and_hci(base_url)
            for k, v in r_ui.items():
                print(
                    f"PASS | {k} ({v['viewport']}) overflow={v['overflow_px']}px "
                    f"console_err={v['console_errors']} page_err={v['page_errors']} "
                    f"min_btn={v['min_btn_height_px']}px min_tile={v['min_tile_height_px']}px "
                    f"tab_focus={v['keyboard_focus_tag']}"
                )

            print("\nALL 6 DIMENSIONS PASSED (100%).")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
