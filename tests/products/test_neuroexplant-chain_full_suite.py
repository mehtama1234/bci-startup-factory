"""Comprehensive 6-Dimension QA, Security, Mutation, Load & HCI Suite for neuroexplant-chain.

Dimensions:
  1. Backend API & Contract Tests (all GET/POST/DELETE endpoints + boundary/malformed inputs, 0 HTTP 500s)
  2. Property-Based Testing (deterministic seeded fuzzing across 80 randomized inputs)
  3. Mutation Testing (6 targeted gate/threshold/validation mutants, asserts 100% kill score)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor, 0% error rate, p50/p95/req/s)
  5. Frontend E2E Testing via Playwright (desktop 1440x900 + mobile 390x844)
  6. UX/HCI & Accessibility Checks (overflow, landmarks, heading hierarchy, aria-labels, tap targets, Tab focus)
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

SERVER_PATH = FACTORY_ROOT / "products" / "neuroexplant-chain" / "server.py"
_SPEC = importlib.util.spec_from_file_location("neuroexplant_chain_server", SERVER_PATH)
assert _SPEC is not None and _SPEC.loader is not None
server_mod = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(server_mod)

NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, str], bytes]:
    hdrs = dict(headers or {})
    data: bytes | None = raw_bytes
    if data is None and body is not None:
        data = json.dumps(body, allow_nan=True).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=hdrs, method=method)
    try:
        with NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()), exc.read()


class EphemeralServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="neuroexplant_chain_test_")
        self.data_dir = Path(self._tmp.name)
        self.srv = server_mod.build_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def __enter__(self) -> "EphemeralServer":
        self._thread.start()
        return self

    def __exit__(self, *args: Any) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=5.0)
        self._tmp.cleanup()


def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0
    http_500s = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal checks
        assert cond, f"FAIL: {msg}"
        checks += 1

    # 1. HTML routes & security headers
    for p in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", p)
        if st >= 500:
            http_500s += 1
        check(st == 200, f"GET {p} expected 200, got {st}")
        check(b"NeuroSterile Explant Check" in raw, f"GET {p} missing brand title")
        check("X-Request-Id" in hdrs or "x-request-id" in {k.lower() for k in hdrs}, f"GET {p} missing X-Request-Id")

    # 2. Healthz & pricing
    st, _, raw = http_req(base_url, "GET", "/api/healthz")
    d = json.loads(raw)
    check(st == 200 and d["status"] == "ok" and d["product"] == "neuroexplant-chain", "healthz contract")

    st, _, raw = http_req(base_url, "GET", "/api/pricing")
    d = json.loads(raw)
    check(st == 200 and d["ok"] and len(d["tiers"]) == 2, "pricing contract")

    # 3. Auth register, login, token
    st, _, raw = http_req(base_url, "POST", "/api/auth/register", {"email": "qa@explant.test", "password": "StrongPassword123!"})
    d = json.loads(raw)
    check(st == 201 and d["ok"] and "token" in d, f"register expected 201, got {st}")

    st, _, raw = http_req(base_url, "POST", "/api/auth/login", {"email": "qa@explant.test", "password": "StrongPassword123!"})
    d = json.loads(raw)
    check(st == 200 and d["ok"] and "token" in d, "login contract")

    st, _, raw = http_req(base_url, "POST", "/api/auth/token", {"tenant_id": "t_explant", "actor": "eng@explant.test", "role": "engineer", "tier": "pro"})
    d = json.loads(raw)
    check(st == 201 and d["ok"] and "token" in d, "token issuance")
    token = d["token"]
    auth_hdr = {"Authorization": f"Bearer {token}"}

    # 4. Billing checkout & webhook signature verification
    st, _, raw = http_req(base_url, "POST", "/api/billing/checkout", {"plan_id": "neuroexplant-chain_pro", "email": "buyer@explant.test"})
    check(st == 201 and json.loads(raw)["ok"], "billing checkout")

    wh_payload = json.dumps({"type": "checkout.session.completed"}).encode("utf-8")
    st, _, _ = http_req(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"Content-Type": "application/json", "X-Stripe-Signature": "bad_sig"})
    check(st == 400, "webhook rejects bad signature")

    secret = "whsec_dev_neuroexplant-chain"
    good_sig = hmac.new(secret.encode("utf-8"), wh_payload, hashlib.sha256).hexdigest()
    st, _, raw = http_req(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"Content-Type": "application/json", "X-Stripe-Signature": good_sig})
    check(st == 200 and json.loads(raw)["received"] is True, "webhook accepts valid signature")

    # 5. Unauthenticated verify -> 401
    st, _, _ = http_req(base_url, "POST", "/api/neuroexplant-chain/verify", {"total_rows": 6, "passed_rows": 6, "blocked_rows": 0, "unclear_rows": 0})
    check(st == 401, "unauthenticated verify rejected with 401")

    # 6. Authenticated verify — core domain cases
    st, _, raw = http_req(base_url, "POST", "/api/neuroexplant-chain/verify", {"total_rows": 6, "passed_rows": 6, "blocked_rows": 0, "unclear_rows": 0}, headers=auth_hdr)
    d = json.loads(raw)
    check(st == 200 and d["ok"] and d["passed"] is True and d["pass_pct"] == 100.0 and len(d["receipt_sha256"]) == 64, "all passing rows")

    st, _, raw = http_req(base_url, "POST", "/api/neuroexplant-chain/verify", {"total_rows": 6, "passed_rows": 5, "blocked_rows": 1, "unclear_rows": 0}, headers=auth_hdr)
    d = json.loads(raw)
    check(st == 200 and d["passed"] is False and d["pass_pct"] == 83.3, "blocked row fails gate")

    st, _, raw = http_req(base_url, "POST", "/api/neuroexplant-chain/verify", {"total_rows": 6, "passed_rows": 5, "blocked_rows": 0, "unclear_rows": 1}, headers=auth_hdr)
    d = json.loads(raw)
    check(st == 200 and d["passed"] is False, "unclear row fails gate")

    # Unaccounted rows must NEVER fail open
    st, _, raw = http_req(base_url, "POST", "/api/neuroexplant-chain/verify", {"total_rows": 6, "passed_rows": 3, "blocked_rows": 0, "unclear_rows": 0}, headers=auth_hdr)
    d = json.loads(raw)
    check(st == 200 and d["passed"] is False and d["unclear_rows"] == 3, "unaccounted rows fail closed")

    # Empty dataset must fail closed
    st, _, raw = http_req(base_url, "POST", "/api/neuroexplant-chain/verify", {"total_rows": 0, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}, headers=auth_hdr)
    d = json.loads(raw)
    check(st == 200 and d["passed"] is False and d["pass_pct"] == 0.0, "empty dataset fails closed")

    # Optional cold-chain parameters
    st, _, raw = http_req(base_url, "POST", "/api/neuroexplant-chain/verify", {"total_rows": 6, "passed_rows": 6, "blocked_rows": 0, "unclear_rows": 0, "transit_hours": 18, "peak_temp_c": 6.0}, headers=auth_hdr)
    d = json.loads(raw)
    check(st == 200 and d["passed"] is True and d["cold_chain_ok"] is True, "cold-chain safe passes")

    st, _, raw = http_req(base_url, "POST", "/api/neuroexplant-chain/verify", {"total_rows": 6, "passed_rows": 6, "blocked_rows": 0, "unclear_rows": 0, "transit_hours": 72, "peak_temp_c": 6.0}, headers=auth_hdr)
    d = json.loads(raw)
    check(st == 200 and d["passed"] is False and d["cold_chain_ok"] is False, "cold-chain transit >48h fails")

    st, _, raw = http_req(base_url, "POST", "/api/neuroexplant-chain/verify", {"total_rows": 6, "passed_rows": 6, "blocked_rows": 0, "unclear_rows": 0, "transit_hours": 18, "peak_temp_c": 24.0}, headers=auth_hdr)
    d = json.loads(raw)
    check(st == 200 and d["passed"] is False and d["cold_chain_ok"] is False, "cold-chain temp >15C fails")

    # 7. Malformed JSON & invalid boundary inputs (must return 400, 0 HTTP 500s)
    bad_raw_payloads = [
        b"{invalid json",
        b"[1, 2, 3]",
        b'"just a string"',
        b"42",
        b'{"total_rows": NaN, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": Infinity, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": -Infinity, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": true, "passed_rows": 1, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": 6, "passed_rows": false, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": -5, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": 6, "passed_rows": -1, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": 6.5, "passed_rows": 6, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": null, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": "six", "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": 5, "passed_rows": 6, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": 5, "passed_rows": 3, "blocked_rows": 2, "unclear_rows": 1}',
        b'{"total_rows": 999999999999, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": 6, "passed_rows": 6, "blocked_rows": 0, "unclear_rows": 0, "transit_hours": NaN}',
        b'{"total_rows": 6, "passed_rows": 6, "blocked_rows": 0, "unclear_rows": 0, "peak_temp_c": true}',
    ]
    for idx, raw_p in enumerate(bad_raw_payloads):
        st, _, _ = http_req(base_url, "POST", "/api/neuroexplant-chain/verify", raw_bytes=raw_p, headers={**auth_hdr, "Content-Type": "application/json"})
        if st >= 500:
            http_500s += 1
        check(st == 400, f"bad payload #{idx} ({raw_p!r}) expected 400, got {st}")

    # 8. Enterprise endpoints & 404
    st, _, raw = http_req(base_url, "GET", "/api/usage", headers=auth_hdr)
    check(st == 200 and json.loads(raw)["ok"], "GET /api/usage")

    st, _, raw = http_req(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    d = json.loads(raw)
    check(st == 200 and d["ok"] and d["count"] >= 5, "GET /api/runs/history")

    st, _, raw = http_req(base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=auth_hdr)
    kd = json.loads(raw)
    check(st == 201 and kd["ok"], "POST /api/keys")
    key_id = kd["key"]["key_id"]

    st, _, raw = http_req(base_url, "GET", "/api/keys", headers=auth_hdr)
    check(st == 200 and len(json.loads(raw)["keys"]) >= 1, "GET /api/keys")

    st, _, _ = http_req(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    check(st == 200, "DELETE /api/keys/{id}")

    st, _, _ = http_req(base_url, "GET", "/api/neuroexplant-chain/nonexistent", headers=auth_hdr)
    check(st == 404, "unknown endpoint returns 404")

    check(http_500s == 0, f"expected 0 HTTP 500s, got {http_500s}")
    return {"checks": checks, "http_500s": http_500s, "token": token}


def run_property_based_tests(base_url: str, token: str) -> Dict[str, Any]:
    rng = random.Random(20261224)
    auth_hdr = {"Authorization": f"Bearer {token}"}
    cases = 80
    http_500s = 0

    for i in range(cases):
        kind = i % 5
        if kind == 0:
            # Valid consistent counts
            total = rng.randint(0, 500)
            blocked = rng.randint(0, total) if total else 0
            unclear = rng.randint(0, total - blocked) if total else 0
            passed = rng.randint(0, total - blocked - unclear) if total else 0
            payload: Any = {"total_rows": total, "passed_rows": passed, "blocked_rows": blocked, "unclear_rows": unclear}
            if rng.random() < 0.5:
                payload["transit_hours"] = round(rng.uniform(0.0, 96.0), 2)
                payload["peak_temp_c"] = round(rng.uniform(0.0, 35.0), 2)
        elif kind == 1:
            # All-clear valid case with randomized cold chain
            total = rng.randint(1, 200)
            payload = {
                "total_rows": total,
                "passed_rows": total,
                "blocked_rows": 0,
                "unclear_rows": 0,
                "transit_hours": round(rng.uniform(1.0, 90.0), 1),
                "peak_temp_c": round(rng.uniform(2.0, 30.0), 1),
            }
        elif kind == 2:
            # Inconsistent counts (sum > total)
            total = rng.randint(1, 50)
            payload = {
                "total_rows": total,
                "passed_rows": total,
                "blocked_rows": rng.randint(1, 10),
                "unclear_rows": rng.randint(0, 10),
            }
        elif kind == 3:
            # Adversarial types: negative, bool, NaN, Inf, float, str
            bad_vals: List[Any] = [-1, -100, True, False, float("nan"), float("inf"), float("-inf"), 3.14, "oops", None]
            payload = {
                "total_rows": rng.choice(bad_vals),
                "passed_rows": rng.choice(bad_vals),
                "blocked_rows": 0,
                "unclear_rows": 0,
            }
        else:
            # Non-dict or empty
            payload = rng.choice([[], "bad", 123, {}, {"total_rows": 10, "passed_rows": 0}])

        # Direct evaluator check
        eval_ok = False
        eval_res: Dict[str, Any] | None = None
        try:
            eval_res = server_mod.evaluate_explant_chain(payload)
            eval_ok = True
        except ValueError:
            eval_ok = False

        # HTTP check
        st, _, raw = http_req(base_url, "POST", "/api/neuroexplant-chain/verify", body=payload, headers=auth_hdr)
        if st >= 500:
            http_500s += 1
        assert st < 500, f"Fuzz case {i} caused HTTP {st}: {payload!r}"

        if not eval_ok:
            assert st == 400, f"Fuzz case {i} expected 400 for invalid payload {payload!r}, got {st}"
        else:
            assert st == 200 and eval_res is not None
            d = json.loads(raw)
            assert math.isfinite(d["pass_pct"]) and 0.0 <= d["pass_pct"] <= 100.0
            assert d["passed"] == eval_res["passed"]
            # Domain safety invariants: NEVER fail open
            t = int(payload.get("total_rows", 0))
            p = int(payload.get("passed_rows", 0))
            b = int(payload.get("blocked_rows", 0))
            u = int(payload.get("unclear_rows", 0))
            hr = payload.get("transit_hours")
            tp = payload.get("peak_temp_c")
            unsafe = (
                t == 0
                or b > 0
                or u > 0
                or p < t
                or (hr is not None and hr > 48.0)
                or (tp is not None and tp > 15.0)
            )
            if unsafe:
                assert d["passed"] is False, f"FAIL OPEN on fuzz case {i}: {payload!r} -> {d!r}"
            else:
                assert d["passed"] is True, f"FALSE NEGATIVE on fuzz case {i}: {payload!r} -> {d!r}"

    assert http_500s == 0
    return {"cases": cases, "http_500s": http_500s}


def _oracle_asserts_evaluator(fn: Callable[[Any], Dict[str, Any]]) -> None:
    """Contract oracle that must pass on the real evaluator and fail on every mutant."""
    # Safe pass
    r = fn({"total_rows": 6, "passed_rows": 6, "blocked_rows": 0, "unclear_rows": 0, "transit_hours": 18, "peak_temp_c": 6.0})
    assert r["passed"] is True and r["pass_pct"] == 100.0

    # Blocked row must fail
    r = fn({"total_rows": 6, "passed_rows": 5, "blocked_rows": 1, "unclear_rows": 0})
    assert r["passed"] is False

    # Unclear / unaccounted row must fail
    r = fn({"total_rows": 6, "passed_rows": 5, "blocked_rows": 0, "unclear_rows": 1})
    assert r["passed"] is False
    r = fn({"total_rows": 6, "passed_rows": 4, "blocked_rows": 0, "unclear_rows": 0})
    assert r["passed"] is False

    # Empty dataset must fail
    r = fn({"total_rows": 0, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0})
    assert r["passed"] is False

    # Cold-chain transit excursion (>48h) must fail
    r = fn({"total_rows": 6, "passed_rows": 6, "blocked_rows": 0, "unclear_rows": 0, "transit_hours": 50.0, "peak_temp_c": 6.0})
    assert r["passed"] is False

    # Cold-chain thermal excursion (>15C) must fail
    r = fn({"total_rows": 6, "passed_rows": 6, "blocked_rows": 0, "unclear_rows": 0, "transit_hours": 18.0, "peak_temp_c": 18.0})
    assert r["passed"] is False

    # NaN and bool must raise ValueError
    for bad in (
        {"total_rows": float("nan"), "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0},
        {"total_rows": True, "passed_rows": 1, "blocked_rows": 0, "unclear_rows": 0},
    ):
        raised = False
        try:
            fn(bad)
        except ValueError:
            raised = True
        assert raised, f"Expected ValueError for {bad!r}"


def run_mutation_tests() -> Dict[str, Any]:
    # Verify real evaluator passes oracle first
    _oracle_asserts_evaluator(server_mod.evaluate_explant_chain)

    def m1_ignore_blocked(body: Any) -> Dict[str, Any]:
        res = server_mod.evaluate_explant_chain(body)
        if res["blocked_rows"] > 0 and res["total_rows"] > 0:
            res["passed"] = True
        return res

    def m2_ignore_unclear(body: Any) -> Dict[str, Any]:
        res = server_mod.evaluate_explant_chain(body)
        if res["unclear_rows"] > 0 and res["blocked_rows"] == 0 and res["total_rows"] > 0:
            res["passed"] = True
        return res

    def m3_empty_fail_open(body: Any) -> Dict[str, Any]:
        res = server_mod.evaluate_explant_chain(body)
        if res["total_rows"] == 0:
            res["passed"] = True
        return res

    def m4_lax_transit_threshold(body: Any) -> Dict[str, Any]:
        orig = server_mod.MAX_TRANSIT_HOURS
        server_mod.MAX_TRANSIT_HOURS = 96.0
        try:
            return server_mod.evaluate_explant_chain(body)
        finally:
            server_mod.MAX_TRANSIT_HOURS = orig

    def m5_lax_thermal_threshold(body: Any) -> Dict[str, Any]:
        orig = server_mod.MAX_PEAK_TEMP_C
        server_mod.MAX_PEAK_TEMP_C = 30.0
        try:
            return server_mod.evaluate_explant_chain(body)
        finally:
            server_mod.MAX_PEAK_TEMP_C = orig

    def m6_allow_nan_and_bool(body: Any) -> Dict[str, Any]:
        if isinstance(body, dict) and (isinstance(body.get("total_rows"), bool) or (isinstance(body.get("total_rows"), float) and math.isnan(body["total_rows"]))):
            return {"passed": False, "pass_pct": 0.0, "total_rows": 0, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0, "cold_chain_ok": True}
        return server_mod.evaluate_explant_chain(body)

    mutants = [
        ("M1_ignore_blocked_gate", m1_ignore_blocked),
        ("M2_ignore_unclear_gate", m2_ignore_unclear),
        ("M3_empty_dataset_fail_open", m3_empty_fail_open),
        ("M4_transit_cap_96h_instead_of_48h", m4_lax_transit_threshold),
        ("M5_thermal_cap_30C_instead_of_15C", m5_lax_thermal_threshold),
        ("M6_bypass_nan_bool_validation", m6_allow_nan_and_bool),
    ]

    killed = 0
    survived: List[str] = []
    for name, mfn in mutants:
        try:
            _oracle_asserts_evaluator(mfn)
            survived.append(name)
        except AssertionError:
            killed += 1

    kill_pct = round((killed / len(mutants)) * 100.0, 1)
    assert killed == len(mutants), f"Mutants survived: {survived}"
    return {"total_mutants": len(mutants), "killed": killed, "kill_pct": kill_pct}


def run_load_concurrency_tests(base_url: str, token: str) -> Dict[str, Any]:
    auth_hdr = {"Authorization": f"Bearer {token}"}
    total_reqs = 60
    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(i: int) -> Tuple[float, str | None]:
        t0 = time.perf_counter()
        try:
            if i % 5 == 0:
                st, _, raw = http_req(base_url, "GET", "/api/healthz", timeout=15.0)
                ok = st == 200 and json.loads(raw).get("status") == "ok"
            else:
                payload = {
                    "total_rows": 6,
                    "passed_rows": 6 if i % 2 == 0 else 5,
                    "blocked_rows": 0 if i % 2 == 0 else 1,
                    "unclear_rows": 0,
                }
                st, _, raw = http_req(base_url, "POST", "/api/neuroexplant-chain/verify", body=payload, headers=auth_hdr, timeout=15.0)
                d = json.loads(raw)
                ok = st == 200 and d.get("ok") is True and len(d.get("receipt_sha256", "")) == 64
            dt_ms = (time.perf_counter() - t0) * 1000.0
            return dt_ms, None if ok else f"req {i} failed status={st}"
        except Exception as exc:
            dt_ms = (time.perf_counter() - t0) * 1000.0
            return dt_ms, f"req {i} exception={exc!r}"

    t_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        futs = [ex.submit(worker, i) for i in range(total_reqs)]
        for f in concurrent.futures.as_completed(futs):
            dt_ms, err = f.result()
            latencies_ms.append(dt_ms)
            if err:
                errors.append(err)
    wall_s = max(time.perf_counter() - t_start, 1e-6)

    latencies_ms.sort()
    p50 = round(statistics.median(latencies_ms), 2)
    p95 = round(latencies_ms[int(math.ceil(0.95 * len(latencies_ms))) - 1], 2)
    rps = round(total_reqs / wall_s, 1)
    assert len(errors) == 0, f"Load test errors ({len(errors)}/{total_reqs}): {errors[:5]}"
    return {"requests": total_reqs, "errors": len(errors), "p50_ms": p50, "p95_ms": p95, "req_per_s": rps}


def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    results: Dict[str, Any] = {}
    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            for label, vw, vh in viewports:
                context = browser.new_context(viewport={"width": vw, "height": vh})
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []

                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url, wait_until="networkidle")
                # Wait for authenticated receipt to populate
                page.wait_for_function(
                    "() => document.getElementById('server-receipt').textContent.includes('Run receipt:')",
                    timeout=5000,
                )

                # 1. Zero horizontal overflow
                overflow = page.evaluate(
                    "() => ({scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth})"
                )
                assert overflow["scrollW"] <= overflow["innerW"] + 2, (
                    f"[{label}] Horizontal overflow: scrollWidth={overflow['scrollW']} > innerWidth={overflow['innerW']}"
                )

                # 2. Initial state checks
                assert page.locator("#c-total").inner_text().strip() == "6"
                assert page.locator("#c-pct").inner_text().strip() == "100.0%"
                assert "Run receipt:" in page.locator("#server-receipt").inner_text()

                # 3. Preset fail & pass workflows
                page.click("#btn-ex-fail")
                assert "fail" in (page.locator("#verdict-box").get_attribute("class") or "")
                assert page.locator("#c-pct").inner_text().strip() == "50.0%"
                assert page.locator("#c-unclear").inner_text().strip() == "2"

                page.click("#btn-ex-pass")
                assert "fail" not in (page.locator("#verdict-box").get_attribute("class") or "")
                assert page.locator("#c-pct").inner_text().strip() == "100.0%"

                # 4. Interactive row strip tile cycling (pass -> fail -> pending -> pass)
                first_tile = page.locator("#row-strip button[data-ri='0']")
                first_tile.click()
                assert "fail" in first_tile.inner_text().lower()
                assert "fail" in (page.locator("#verdict-box").get_attribute("class") or "")
                first_tile.click()
                assert "pending" in first_tile.inner_text().lower()
                first_tile.click()
                assert "pass" in first_tile.inner_text().lower()
                assert "fail" not in (page.locator("#verdict-box").get_attribute("class") or "")

                # 5. Empty CSV fails closed
                page.fill("#csv-in", "")
                page.click("#btn-run")
                assert page.locator("#c-total").inner_text().strip() == "0"
                assert "No rows loaded" in page.locator("#verdict-title").inner_text()
                assert "fail" in (page.locator("#verdict-box").get_attribute("class") or "")
                page.click("#btn-ex-pass")

                # 6. Cold-chain SVG simulator presets & slider redraw
                page.click("#ex-ex-fail")
                assert "DELAY EXCURSION" in page.locator("#ex-pill").inner_text()
                assert "72 H" in page.locator("#ex-svg").inner_html()

                page.click("#ex-ex-safe")
                assert "EVIDENCE INTACT" in page.locator("#ex-pill").inner_text()
                assert "18 H" in page.locator("#ex-svg").inner_html()

                page.locator("#ex-tp").evaluate("el => { el.value = '22'; el.dispatchEvent(new Event('input', {bubbles: true})); }")
                assert "THERMAL EXCURSION" in page.locator("#ex-pill").inner_text()
                page.click("#ex-ex-safe")

                # 7. Theme toggle
                page.click("#themeBtn")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
                assert page.locator("#themeBtn").get_attribute("aria-pressed") == "true"
                page.click("#themeBtn")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"
                assert page.locator("#themeBtn").get_attribute("aria-pressed") == "false"

                # 8. Download control advances step 4
                page.click("#btn-dl")
                assert page.locator("#steps li[data-st='4']").get_attribute("aria-current") == "step"

                # 9. Accessibility & HCI checks
                hci = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const h1s = document.querySelectorAll('h1').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName.slice(1), 10));
                    let skipped = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skipped = true;
                    }
                    const visibleSvgs = Array.from(document.querySelectorAll('svg')).filter(s => s.getAttribute('aria-hidden') !== 'true');
                    const svgsMissingLabel = visibleSvgs.filter(s => !(s.getAttribute('aria-label') || '').trim()).length;
                    const primaryBtns = Array.from(document.querySelectorAll('.btn, .bar-btn, .tile'));
                    const minBtnH = primaryBtns.reduce((m, b) => Math.min(m, b.getBoundingClientRect().height), 999);
                    return { mains, h1s, skipped, visibleSvgs: visibleSvgs.length, svgsMissingLabel, btnCount: primaryBtns.length, minBtnH: Math.round(minBtnH * 10) / 10 };
                }""")
                assert hci["mains"] == 1, f"[{label}] expected 1 <main>, got {hci['mains']}"
                assert hci["h1s"] == 1, f"[{label}] expected 1 <h1>, got {hci['h1s']}"
                assert not hci["skipped"], f"[{label}] skipped heading level"
                assert hci["visibleSvgs"] >= 2 and hci["svgsMissingLabel"] == 0, f"[{label}] SVG aria-label check failed: {hci}"
                assert hci["minBtnH"] >= 36.0, f"[{label}] tap target height {hci['minBtnH']}px < 36px"

                # 10. Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_1 = page.evaluate("() => document.activeElement && document.activeElement.tagName")
                page.keyboard.press("Tab")
                focused_2 = page.evaluate("() => document.activeElement && document.activeElement.tagName")
                assert focused_1 not in (None, "BODY", "HTML"), f"[{label}] Tab #1 did not focus interactive element: {focused_1}"
                assert focused_2 not in (None, "BODY", "HTML"), f"[{label}] Tab #2 did not focus interactive element: {focused_2}"

                assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{label}] Page errors: {page_errors}"

                results[label] = {
                    "viewport": f"{vw}x{vh}",
                    "scroll_width": overflow["scrollW"],
                    "inner_width": overflow["innerW"],
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "hci": hci,
                }
                context.close()
        finally:
            browser.close()

    return results


def main() -> int:
    print("=== neuroexplant-chain 6-Dimension QA & HCI Suite ===")
    with EphemeralServer() as srv:
        b = run_backend_contract_tests(srv.base_url)
        print(f"[1/6] Backend API & Contract: PASS ({b['checks']} assertions, {b['http_500s']} HTTP 500s)")

        p = run_property_based_tests(srv.base_url, b["token"])
        print(f"[2/6] Property-Based Fuzzing: PASS ({p['cases']} seeded cases, {p['http_500s']} HTTP 500s)")

        m = run_mutation_tests()
        print(f"[3/6] Mutation Testing:       PASS ({m['killed']}/{m['total_mutants']} killed = {m['kill_pct']}%)")

        l = run_load_concurrency_tests(srv.base_url, b["token"])
        print(f"[4/6] Load & Concurrency:     PASS ({l['requests']} concurrent reqs, {l['errors']} errors, p50={l['p50_ms']}ms, p95={l['p95_ms']}ms, {l['req_per_s']} req/s)")

        e = run_playwright_e2e_and_hci(srv.base_url)
        for vp in ("desktop", "mobile"):
            r = e[vp]
            print(
                f"[5-6/6] Playwright {vp:7s} ({r['viewport']}): PASS "
                f"(overflow {r['scroll_width']}/{r['inner_width']}px, "
                f"console_err={r['console_errors']}, page_err={r['page_errors']}, "
                f"min_btn={r['hci']['minBtnH']}px, svgs_labeled={r['hci']['visibleSvgs']})"
            )

    print("=== ALL 6 DIMENSIONS PASSED (100%) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
