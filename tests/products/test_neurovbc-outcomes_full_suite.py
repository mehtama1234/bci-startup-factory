"""Full 6-Dimension QA, Security, Mutation, Load & Playwright E2E/HCI Suite for neurovbc-outcomes.

Run directly:
    python tests/products/test_neurovbc-outcomes_full_suite.py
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

SERVER_PATH = FACTORY_ROOT / "products" / "neurovbc-outcomes" / "server.py"
spec = importlib.util.spec_from_file_location("neurovbc_outcomes_server", SERVER_PATH)
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def _opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 15.0,
) -> Tuple[int, Any, Dict[str, str]]:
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
        with _opener().open(req, timeout=timeout) as resp:
            raw = resp.read()
            ctype = resp.headers.get("Content-Type", "")
            parsed = json.loads(raw.decode("utf-8")) if "application/json" in ctype else raw.decode("utf-8", errors="replace")
            return resp.status, parsed, dict(resp.headers.items())
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except Exception:
            parsed = raw.decode("utf-8", errors="replace")
        return exc.code, parsed, dict(exc.headers.items())


class EphemeralServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="neurovbc_outcomes_test_")
        self.data_dir = Path(self._tmp.name)
        self.srv = mod.build_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def __enter__(self) -> "EphemeralServer":
        self._thread.start()
        return self

    def __exit__(self, *args: Any) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=5)
        self._tmp.cleanup()


def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0
    server_500s = 0

    def _call(method: str, path: str, body: Any = None, raw_bytes: bytes | None = None, headers: Dict[str, str] | None = None):
        nonlocal checks, server_500s
        checks += 1
        st, data, hdrs = _http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers)
        if st >= 500:
            server_500s += 1
        return st, data, hdrs

    # Public routes
    st, html, _ = _call("GET", "/")
    assert st == 200 and "NeuroVBC" in html, f"GET / failed: {st}"

    st, html2, _ = _call("GET", "/app")
    assert st == 200 and "NeuroVBC" in html2

    st, health, _ = _call("GET", "/api/healthz")
    assert st == 200 and health["status"] == "ok" and health["product"] == "neurovbc-outcomes"

    st, pricing, _ = _call("GET", "/api/pricing")
    assert st == 200 and pricing["ok"] is True and len(pricing["tiers"]) >= 2

    # Auth endpoints
    st, reg, _ = _call("POST", "/api/auth/register", {"email": "qa@neurovbc.io", "password": "StrongPassword123!"})
    assert st == 201 and reg["ok"] is True and reg["token"]

    st, login, _ = _call("POST", "/api/auth/login", {"email": "qa@neurovbc.io", "password": "StrongPassword123!"})
    assert st == 200 and login["ok"] is True and login["token"]

    st, tok, _ = _call("POST", "/api/auth/token", {"tenant_id": "t_qa", "actor": "qa@neurovbc.io"})
    assert st == 201 and tok["ok"] is True and tok["token"]
    auth_hdr = {"Authorization": f"Bearer {tok['token']}"}

    # Billing endpoints
    st, cs, _ = _call("POST", "/api/billing/checkout", {"plan_id": "neurovbc-outcomes_pro", "email": "buyer@neurovbc.io"})
    assert st == 201 and cs["ok"] is True and cs["checkout_session_id"].startswith("cs_live_")

    wh_payload = json.dumps({"type": "checkout.session.completed"}).encode("utf-8")
    st, _, _ = _call("POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad"})
    assert st == 400
    sig = hmac.new(b"whsec_dev_neurovbc-outcomes", wh_payload, hashlib.sha256).hexdigest()
    st, wh_ok, _ = _call("POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": sig})
    assert st == 200 and wh_ok["received"] is True

    # Unauthenticated verify must be 401
    st, unauth, _ = _call("POST", "/api/neurovbc-outcomes/verify", {"total_rows": 10, "passed_rows": 9, "blocked_rows": 1, "unclear_rows": 0})
    assert st == 401 and unauth["error"] == "unauthorized"

    # Valid passing batch (9/10 = 90% >= 85%, 0 unclear)
    st, res, _ = _call("POST", "/api/neurovbc-outcomes/verify", {"total_rows": 10, "passed_rows": 9, "blocked_rows": 1, "unclear_rows": 0}, headers=auth_hdr)
    assert st == 200 and res["ok"] is True and res["passed"] is True and res["pass_pct"] == 90.0
    assert isinstance(res["receipt_sha256"], str) and len(res["receipt_sha256"]) == 64
    run_id = res["run_id"]

    # Exact 85% boundary (17/20 = 85.0%)
    st, res, _ = _call("POST", "/api/neurovbc-outcomes/verify", {"total_rows": 20, "passed_rows": 17, "blocked_rows": 3, "unclear_rows": 0}, headers=auth_hdr)
    assert st == 200 and res["passed"] is True and res["pass_pct"] == 85.0

    # Rounding trap: 8496/10000 = 84.96% rounds to 85.0% display, MUST NOT pass!
    st, res, _ = _call("POST", "/api/neurovbc-outcomes/verify", {"total_rows": 10000, "passed_rows": 8496, "blocked_rows": 1504, "unclear_rows": 0}, headers=auth_hdr)
    assert st == 200 and res["passed"] is False, f"84.96% failed open: {res}"

    # Unclear row blocks even at 90%
    st, res, _ = _call("POST", "/api/neurovbc-outcomes/verify", {"total_rows": 10, "passed_rows": 9, "blocked_rows": 0, "unclear_rows": 1}, headers=auth_hdr)
    assert st == 200 and res["passed"] is False and res["pass_pct"] == 90.0

    # Empty batch (0 rows) must NOT fail open
    st, res, _ = _call("POST", "/api/neurovbc-outcomes/verify", {"total_rows": 0, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}, headers=auth_hdr)
    assert st == 200 and res["passed"] is False and res["pass_pct"] == 0.0

    # Empty object defaults to 0 rows -> passed False
    st, res, _ = _call("POST", "/api/neurovbc-outcomes/verify", {}, headers=auth_hdr)
    assert st == 200 and res["passed"] is False and res["pass_pct"] == 0.0

    # Boundary & malformed inputs -> MUST return 400 (0 HTTP 500s)
    bad_raw_payloads = [
        b"{malformed json",
        b"[]",
        b'"just a string"',
        b"123",
        b"null",
        b'{"total_rows": NaN, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": Infinity, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": -Infinity, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
    ]
    for raw in bad_raw_payloads:
        st, err, _ = _call("POST", "/api/neurovbc-outcomes/verify", raw_bytes=raw, headers=auth_hdr)
        assert st == 400, f"Expected 400 for {raw!r}, got {st} ({err})"

    bad_json_payloads = [
        # Unaccounted rows (fail-open attempt!)
        {"total_rows": 10, "passed_rows": 9, "blocked_rows": 0, "unclear_rows": 0},
        # Exceeds total (pct > 100% attempt!)
        {"total_rows": 10, "passed_rows": 11, "blocked_rows": 0, "unclear_rows": 0},
        {"total_rows": 5, "passed_rows": 4, "blocked_rows": 2, "unclear_rows": 0},
        # Booleans
        {"total_rows": True, "passed_rows": True, "blocked_rows": False, "unclear_rows": False},
        {"total_rows": 10, "passed_rows": 9, "blocked_rows": 1, "unclear_rows": False},
        # Negatives
        {"total_rows": -10, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0},
        {"total_rows": 10, "passed_rows": -1, "blocked_rows": 11, "unclear_rows": 0},
        {"total_rows": 10, "passed_rows": 10, "blocked_rows": -1, "unclear_rows": 1},
        # Non-integer floats & strings & nulls
        {"total_rows": 10.5, "passed_rows": 9, "blocked_rows": 1, "unclear_rows": 0},
        {"total_rows": "10", "passed_rows": 9, "blocked_rows": 1, "unclear_rows": 0},
        {"total_rows": None, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0},
        {"total_rows": 2_000_000, "passed_rows": 2_000_000, "blocked_rows": 0, "unclear_rows": 0},
    ]
    for payload in bad_json_payloads:
        st, err, _ = _call("POST", "/api/neurovbc-outcomes/verify", payload, headers=auth_hdr)
        assert st == 400, f"Expected 400 for {payload!r}, got {st} ({err})"

    # Enterprise routes
    st, usage, _ = _call("GET", "/api/usage", headers=auth_hdr)
    assert st == 200 and usage["ok"] is True

    st, hist, _ = _call("GET", "/api/runs/history", headers=auth_hdr)
    assert st == 200 and hist["count"] >= 1

    st, rver, _ = _call("GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    assert st == 200 and rver["ok"] is True and rver["integrity_valid"] is True, f"Unexpected verify payload: {rver}"

    st, key_res, _ = _call("POST", "/api/keys", {"label": "CI"}, headers=auth_hdr)
    assert st == 201 and key_res["key"]["api_key"].startswith("nf_live_")
    key_id = key_res["key"]["key_id"]
    st, keys_list, _ = _call("GET", "/api/keys", headers=auth_hdr)
    assert st == 200 and len(keys_list["keys"]) >= 1
    st, del_k, _ = _call("DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    assert st == 200 and del_k["revoked"] is True

    st, nf, _ = _call("GET", "/api/does-not-exist", headers=auth_hdr)
    assert st == 404

    assert server_500s == 0, f"Detected {server_500s} HTTP 500 errors"
    return {"checks": checks, "http_500s": server_500s}


def run_property_based_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20261224)
    st, tok, _ = _http_req(base_url, "POST", "/api/auth/token", {"tenant_id": "t_prop", "actor": "fuzz@neurovbc.io"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok['token']}"}

    cases = 0
    server_500s = 0

    # 60 valid randomized domain cases
    for _ in range(60):
        total = rng.choice([0, 1, 2, 5, 10, 20, 100, rng.randint(1, 5000)])
        if total == 0:
            passed = blocked = unclear = 0
        else:
            passed = rng.randint(0, total)
            rem = total - passed
            blocked = rng.randint(0, rem)
            unclear = rem - blocked
        st, res, _ = _http_req(
            base_url,
            "POST",
            "/api/neurovbc-outcomes/verify",
            {"total_rows": total, "passed_rows": passed, "blocked_rows": blocked, "unclear_rows": unclear},
            headers=auth_hdr,
        )
        cases += 1
        if st >= 500:
            server_500s += 1
        assert st == 200, f"Valid fuzz case failed: {st} {res}"
        assert isinstance(res["passed"], bool)
        assert isinstance(res["pass_pct"], (int, float)) and math.isfinite(res["pass_pct"])
        assert 0.0 <= res["pass_pct"] <= 100.0

        expected_ok = (total > 0) and (unclear == 0) and ((passed * 100.0) >= (85.0 * total))
        assert res["passed"] is expected_ok, f"Invariant violated for {(total, passed, blocked, unclear)}: got {res}"
        if total == 0 or unclear > 0 or (passed * 100.0 < 85.0 * total):
            assert res["passed"] is False, "Unsafe input failed open!"

    # 24 adversarial randomized invalid cases (unaccounted, overflow, negative, bool, NaN/Inf)
    for _ in range(24):
        kind = rng.choice(["unaccounted", "exceed", "negative", "bool", "float_nan", "non_int"])
        if kind == "unaccounted":
            total = rng.randint(2, 100)
            passed = rng.randint(0, total - 1)
            payload = {"total_rows": total, "passed_rows": passed, "blocked_rows": 0, "unclear_rows": 0}
        elif kind == "exceed":
            total = rng.randint(1, 50)
            payload = {"total_rows": total, "passed_rows": total + rng.randint(1, 10), "blocked_rows": 0, "unclear_rows": 0}
        elif kind == "negative":
            payload = {"total_rows": 10, "passed_rows": -rng.randint(1, 5), "blocked_rows": 0, "unclear_rows": 0}
        elif kind == "bool":
            payload = {"total_rows": True, "passed_rows": True, "blocked_rows": False, "unclear_rows": False}
        elif kind == "float_nan":
            payload = {"total_rows": float("nan"), "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}
        else:
            payload = {"total_rows": 10.25, "passed_rows": 9, "blocked_rows": 1, "unclear_rows": 0}

        st, res, _ = _http_req(base_url, "POST", "/api/neurovbc-outcomes/verify", payload, headers=auth_hdr)
        cases += 1
        if st >= 500:
            server_500s += 1
        assert st == 400, f"Adversarial case ({kind}) failed to return 400: {st} {res}"
        assert res.get("passed") is not True

    assert server_500s == 0
    return {"cases": cases, "http_500s": server_500s}


def _oracle_suite(fn: Callable[..., Dict[str, Any]]) -> None:
    """Strict specification oracle used to kill evaluator mutants."""
    # 1. Passing 90%
    r = fn(10, 9, 1, 0)
    assert r["passed"] is True and r["pass_pct"] == 90.0
    # 2. Failing 80% (kills threshold-lowered mutant)
    r = fn(10, 8, 2, 0)
    assert r["passed"] is False
    # 3. Unclear row blocks even at 90% (kills unclear-bypass mutant)
    r = fn(10, 9, 0, 1)
    assert r["passed"] is False
    # 4. Zero rows fails closed (kills zero-row fail-open mutant)
    r = fn(0, 0, 0, 0)
    assert r["passed"] is False
    # 5. Rounding trap 84.96% fails closed (kills rounded-pct comparison mutant)
    r = fn(10000, 8496, 1504, 0)
    assert r["passed"] is False
    # 6. Unaccounted rows rejected (kills unaccounted-rows mutant)
    try:
        fn(10, 9, 0, 0)
        raise AssertionError("Unaccounted rows must raise ValueError")
    except ValueError:
        pass
    # 7. NaN threshold & bool rejected (kills NaN/bool guard mutant)
    for bad_call in (
        lambda: fn(10, 9, 1, 0, threshold_pct=float("nan")),
        lambda: fn(True, True, False, False),
    ):
        try:
            bad_call()
            raise AssertionError("Invalid NaN/bool input must raise ValueError")
        except ValueError:
            pass


def run_mutation_tests() -> Dict[str, Any]:
    # Verify real implementation passes oracle
    _oracle_suite(mod.evaluate_outcomes)

    def m1_lower_threshold(t, p, b, u, threshold_pct=85.0):
        return mod.evaluate_outcomes(t, p, b, u, threshold_pct=80.0)

    def m2_bypass_unclear(t, p, b, u, threshold_pct=85.0):
        res = mod.evaluate_outcomes(t, p, b, u, threshold_pct=threshold_pct)
        if t > 0 and (p * 100.0) >= (threshold_pct * t):
            res["passed"] = True
        return res

    def m3_zero_fail_open(t, p, b, u, threshold_pct=85.0):
        res = mod.evaluate_outcomes(t, p, b, u, threshold_pct=threshold_pct)
        if t == 0:
            res["passed"] = True
        return res

    def m4_rounded_pct_gate(t, p, b, u, threshold_pct=85.0):
        res = mod.evaluate_outcomes(t, p, b, u, threshold_pct=threshold_pct)
        if t > 0 and u == 0 and res["pass_pct"] >= threshold_pct:
            res["passed"] = True
        return res

    def m5_allow_unaccounted(t, p, b, u, threshold_pct=85.0):
        if p + b + u < t:
            pct = round((p / t) * 100.0, 1) if t else 0.0
            return {"passed": pct >= threshold_pct and u == 0, "pass_pct": pct}
        return mod.evaluate_outcomes(t, p, b, u, threshold_pct=threshold_pct)

    def m6_accept_nan_bool(t, p, b, u, threshold_pct=85.0):
        if isinstance(t, bool) or (isinstance(threshold_pct, float) and math.isnan(threshold_pct)):
            return {"passed": False, "pass_pct": 0.0}
        return mod.evaluate_outcomes(t, p, b, u, threshold_pct=threshold_pct)

    mutants = [
        ("M1_lower_threshold_80", m1_lower_threshold),
        ("M2_bypass_unclear_gate", m2_bypass_unclear),
        ("M3_zero_rows_fail_open", m3_zero_fail_open),
        ("M4_rounded_pct_bypass", m4_rounded_pct_gate),
        ("M5_unaccounted_rows_bypass", m5_allow_unaccounted),
        ("M6_accept_nan_or_bool", m6_accept_nan_bool),
    ]

    killed = 0
    for name, mfn in mutants:
        try:
            _oracle_suite(mfn)
            raise RuntimeError(f"Mutant survived: {name}")
        except AssertionError:
            killed += 1

    score = (killed / len(mutants)) * 100.0
    assert killed == len(mutants)
    return {"killed": killed, "total": len(mutants), "score_pct": score}


def run_load_concurrency_tests(base_url: str, n_requests: int = 60) -> Dict[str, Any]:
    st, tok, _ = _http_req(base_url, "POST", "/api/auth/token", {"tenant_id": "t_load", "actor": "load@neurovbc.io"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok['token']}"}

    def _worker(i: int) -> Tuple[int, float, bool]:
        t0 = time.perf_counter()
        if i % 2 == 0:
            payload = {"total_rows": 10, "passed_rows": 9, "blocked_rows": 1, "unclear_rows": 0}
            exp = True
        else:
            payload = {"total_rows": 10, "passed_rows": 7, "blocked_rows": 2, "unclear_rows": 1}
            exp = False
        code, data, _ = _http_req(base_url, "POST", "/api/neurovbc-outcomes/verify", payload, headers=auth_hdr, timeout=20.0)
        ms = (time.perf_counter() - t0) * 1000.0
        ok = (code == 200) and isinstance(data, dict) and data.get("ok") is True and data.get("passed") is exp and bool(data.get("receipt_sha256"))
        return code, ms, ok

    t_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
        results = list(pool.map(_worker, range(n_requests)))
    elapsed = time.perf_counter() - t_start

    errors = sum(1 for _, _, ok in results if not ok)
    latencies = sorted(ms for _, ms, _ in results)
    p50 = statistics.median(latencies)
    p95 = latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)]
    rps = n_requests / max(elapsed, 1e-6)

    assert errors == 0, f"Load test had {errors}/{n_requests} errors"
    return {
        "requests": n_requests,
        "errors": errors,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(rps, 2),
    }


def run_playwright_e2e_hci_tests(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [
        ("desktop_1440x900", {"width": 1440, "height": 900}),
        ("mobile_390x844", {"width": 390, "height": 844}),
    ]
    report: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for label, vp in viewports:
                ctx = browser.new_context(viewport=vp, accept_downloads=True)
                page = ctx.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                bad_http: List[str] = []

                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))
                page.on("response", lambda resp: bad_http.append(f"{resp.status} {resp.url}") if resp.status >= 400 else None)

                page.goto(base_url + "/", wait_until="networkidle")

                # Wait for authenticated server receipt to render (proves no 401!)
                page.wait_for_function(
                    "() => (document.getElementById('server-receipt')?.textContent || '').includes('Run receipt:')",
                    timeout=8000,
                )

                # 1. Zero horizontal overflow
                overflow = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert overflow["sw"] <= overflow["iw"] + 2, f"[{label}] Horizontal overflow: {overflow}"

                # 2. Default SAMPLE_PASS verdict-vs-gauge consistency (9 pass, 1 fail = 90% >= 85%)
                v_title = page.locator("#verdict-title").inner_text()
                g_pill = page.locator("#gauge-pill").inner_text()
                g_room = page.locator("#gauge-room").inner_text()
                assert "Meets the 85% line" in v_title, f"[{label}] Unexpected verdict: {v_title}"
                assert g_pill == "Meets line", f"[{label}] Unexpected gauge pill: {g_pill}"
                assert "to spare" in g_room and "Short by" not in g_room, f"[{label}] Verdict-vs-gauge contradiction: {g_room}"

                # 3. Flagged example preset
                page.click("#btn-ex-fail")
                page.wait_for_timeout(150)
                assert "Hold / Flagged" in page.locator("#verdict-title").inner_text()
                assert "Short by" in page.locator("#gauge-room").inner_text()

                # 4. Empty CSV handling
                page.fill("#csv-in", "")
                page.click("#btn-run")
                page.wait_for_timeout(150)
                assert page.locator("#verdict-title").inner_text() == "No rows loaded"
                assert page.locator("#gauge-pill").inner_text() == "No data"
                assert "No data rows loaded" in page.locator("#gauge-room").inner_text()

                # 5. Passing example + interactive row strip tile cycling
                page.click("#btn-ex-pass")
                page.wait_for_timeout(150)
                first_tile = page.locator("#row-strip button.tile").first
                assert "pass" in first_tile.inner_text()
                first_tile.click()
                page.wait_for_timeout(120)
                assert "fail" in page.locator("#row-strip button.tile").first.inner_text()
                # Now 8/10 = 80% < 85% -> verdict must switch to fail!
                assert "Below 85% line" in page.locator("#verdict-title").inner_text()
                # Cycle again: fail -> pending -> pass
                page.locator("#row-strip button.tile").first.click()
                page.wait_for_timeout(100)
                assert "pending" in page.locator("#row-strip button.tile").first.inner_text()
                page.locator("#row-strip button.tile").first.click()
                page.wait_for_timeout(100)
                assert "pass" in page.locator("#row-strip button.tile").first.inner_text()
                assert "Meets the 85% line" in page.locator("#verdict-title").inner_text()

                # 6. SVG VBC Settlement Simulator presets & sliders
                page.click("#vb-ex-fail")
                page.wait_for_timeout(100)
                assert "CLAWBACK" in page.locator("#vb-pill").inner_text()
                assert "58%" in page.locator("#vb-svg").inner_html()
                page.click("#vb-ex-safe")
                page.wait_for_timeout(100)
                assert "FULL PAYOUT" in page.locator("#vb-pill").inner_text()
                page.evaluate("() => { const el = document.getElementById('vb-att'); el.value = '70'; el.dispatchEvent(new Event('input')); }")
                assert "CLAWBACK" in page.locator("#vb-pill").inner_text()

                # 7. Theme toggle
                page.click("#themeBtn")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
                assert page.locator("#themeBtn").get_attribute("aria-pressed") == "true"
                page.click("#themeBtn")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"
                assert page.locator("#themeBtn").get_attribute("aria-pressed") == "false"

                # 8. Download & Print controls
                with page.expect_download() as dl_info:
                    page.click("#btn-dl")
                assert dl_info.value.suggested_filename == "neurovbc-outcomes-check-report.txt"
                page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
                page.click("#btn-print")
                assert page.evaluate("() => window.__printed") is True

                # 9. Accessibility & HCI checks
                hci = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const hs = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName.slice(1), 10));
                    let skipped = false;
                    for (let i = 1; i < hs.length; i++) {
                        if (hs[i] > hs[i - 1] + 1) skipped = true;
                    }
                    const h1Count = hs.filter(n => n === 1).length;
                    const gaugeLabel = document.getElementById('gauge-svg')?.getAttribute('aria-label') || '';
                    const vbLabel = document.getElementById('vb-svg')?.getAttribute('aria-label') || '';
                    const brandLabel = document.querySelector('a.brand')?.getAttribute('aria-label') || '';
                    const btns = Array.from(document.querySelectorAll('.btn, .bar-btn, .tile'));
                    const minBtnH = Math.min(...btns.map(b => b.getBoundingClientRect().height));
                    return { mains, h1Count, skipped, gaugeLabel, vbLabel, brandLabel, minBtnH };
                }""")
                assert hci["mains"] == 1, f"[{label}] Expected 1 <main>, got {hci['mains']}"
                assert hci["h1Count"] == 1 and not hci["skipped"], f"[{label}] Heading hierarchy issue: {hci}"
                assert hci["gaugeLabel"] and hci["vbLabel"] and hci["brandLabel"], f"[{label}] Missing aria-labels: {hci}"
                assert hci["minBtnH"] >= 36.0, f"[{label}] Tap target < 36px: {hci['minBtnH']}"

                # 10. Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_1 = page.evaluate("() => document.activeElement?.tagName || ''")
                page.keyboard.press("Tab")
                focused_2 = page.evaluate("() => document.activeElement?.tagName || ''")
                assert focused_1 in ("A", "BUTTON", "INPUT", "TEXTAREA", "SUMMARY") and focused_2 in ("A", "BUTTON", "INPUT", "TEXTAREA", "SUMMARY")

                # Re-check horizontal overflow after all interactions
                overflow_after = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert overflow_after["sw"] <= overflow_after["iw"] + 2, f"[{label}] Overflow after interactions: {overflow_after}"

                assert not console_errors, f"[{label}] Console errors: {console_errors}"
                assert not page_errors, f"[{label}] Page errors: {page_errors}"
                assert not bad_http, f"[{label}] HTTP >= 400 responses: {bad_http}"

                report[label] = {
                    "overflow_px": overflow_after["sw"] - overflow_after["iw"],
                    "min_tap_target_px": round(hci["minBtnH"], 1),
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "http_4xx_5xx": len(bad_http),
                }
                ctx.close()
        finally:
            browser.close()

    return report


def main() -> int:
    print("=== neurovbc-outcomes 6-Dimension Full Verification Suite ===")
    with EphemeralServer() as srv:
        b_res = run_backend_contract_tests(srv.base_url)
        print(f"[1/6] Backend API & Contract: PASS ({b_res['checks']} checks, {b_res['http_500s']} HTTP 500s)")

        p_res = run_property_based_tests(srv.base_url)
        print(f"[2/6] Property-Based Fuzzing: PASS ({p_res['cases']} cases, {p_res['http_500s']} HTTP 500s)")

        m_res = run_mutation_tests()
        print(f"[3/6] Mutation Testing:       PASS ({m_res['killed']}/{m_res['total']} killed, {m_res['score_pct']:.1f}% kill score)")

        l_res = run_load_concurrency_tests(srv.base_url, n_requests=60)
        print(
            f"[4/6] Load & Concurrency:     PASS ({l_res['requests']} reqs, {l_res['errors']} errors, "
            f"p50={l_res['p50_ms']}ms, p95={l_res['p95_ms']}ms, {l_res['req_per_sec']} req/s)"
        )

        e_res = run_playwright_e2e_hci_tests(srv.base_url)
        print(f"[5/6] Playwright E2E + UX:    PASS (desktop 1440px & mobile 390px, 0 console/page/HTTP errors)")
        print(f"[6/6] Accessibility & HCI:    PASS ({json.dumps(e_res)})")

    print("=== ALL 6 DIMENSIONS PASSED (100%) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
