"""Comprehensive 6-Dimension QA, Security, Load & HCI Test Suite for neurocochlear-hear.

Dimensions:
  1. Backend API & Contract Tests (all GET/POST/DELETE routes + malformed/boundary inputs, 0 HTTP 500s)
  2. Property-Based Fuzzing (80 deterministic seeded cases checking fail-closed domain invariants)
  3. Mutation Testing (6 targeted gate/threshold/negation/NaN/bool mutants -> assert 100% kill score)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor -> 0% errors, p50/p95, req/s)
  5. Frontend E2E Testing via Playwright (Desktop 1440x900 + Mobile 390x844 live workflows)
  6. UX/HCI & Accessibility Checks (overflow, landmarks, heading hierarchy, ARIA, tap targets >= 36px, Tab focus)

Run directly:
    python tests/products/test_neurocochlear-hear_full_suite.py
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
PRODUCT_DIR = FACTORY_ROOT / "products" / "neurocochlear-hear"
SERVER_PATH = PRODUCT_DIR / "server.py"

if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

# Load products/neurocochlear-hear/server.py cleanly despite hyphen in directory name
_spec = importlib.util.spec_from_file_location("neurocochlear_hear_server", SERVER_PATH)
assert _spec is not None and _spec.loader is not None
nc_server = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nc_server)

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
    url = f"{base_url}{path}"
    req_headers: Dict[str, str] = {}
    if headers:
        req_headers.update(headers)
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        req_headers.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()), exc.read()


def start_ephemeral_server(tmp_dir: Path):
    srv = nc_server.build_server(host="127.0.0.1", port=0, data_dir=tmp_dir)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}", t


def get_token(base_url: str, tenant_id: str = "nc_test_tenant", actor: str = "qa@neurocochlear.io") -> str:
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/auth/token",
        body={"tenant_id": tenant_id, "actor": actor, "role": "founder"},
    )
    assert st == 201, f"Expected 201 from /api/auth/token, got {st}: {raw!r}"
    payload = json.loads(raw.decode("utf-8"))
    assert payload.get("ok") is True and payload.get("token"), f"Bad token response: {payload}"
    return str(payload["token"])


# =============================================================================
# DIMENSION 1: BACKEND API & CONTRACT TESTS
# =============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    # 1. HTML routes
    for route in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", route)
        assert st == 200, f"GET {route} -> {st}"
        html = raw.decode("utf-8")
        assert "NeuroCochlear" in html, f"GET {route} missing brand"
        hdrs_lower = {k.lower(): v for k, v in hdrs.items()}
        assert "x-request-id" in hdrs_lower, "Missing X-Request-Id"
        assert "x-frame-options" in hdrs_lower, "Missing X-Frame-Options"
        assert "content-security-policy" in hdrs_lower, "Missing CSP"
        checks += 1

    # 2. Healthz & pricing
    st, _, raw = http_req(base_url, "GET", "/api/healthz")
    assert st == 200
    hz = json.loads(raw.decode("utf-8"))
    assert hz["status"] == "ok" and hz["product"] == "neurocochlear-hear"
    checks += 1

    st, _, raw = http_req(base_url, "GET", "/api/pricing")
    assert st == 200
    pr = json.loads(raw.decode("utf-8"))
    assert pr["ok"] is True and len(pr["tiers"]) == 2
    checks += 1

    # 3. Auth register / duplicate / login
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/auth/register",
        body={"email": "ent@clinic.io", "password": "StrongPassword!123", "tenant_id": "t_clinic"},
    )
    assert st == 201, f"Register failed: {st} {raw!r}"
    checks += 1

    st, _, _ = http_req(
        base_url,
        "POST",
        "/api/auth/register",
        body={"email": "ent@clinic.io", "password": "StrongPassword!123", "tenant_id": "t_clinic"},
    )
    assert st == 409, f"Duplicate register should be 409, got {st}"
    checks += 1

    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/auth/login",
        body={"email": "ent@clinic.io", "password": "StrongPassword!123"},
    )
    assert st == 200 and json.loads(raw)["ok"] is True
    checks += 1

    st, _, _ = http_req(
        base_url,
        "POST",
        "/api/auth/login",
        body={"email": "ent@clinic.io", "password": "wrong"},
    )
    assert st == 401
    checks += 1

    # 4. Billing checkout & webhook
    st, _, raw = http_req(base_url, "POST", "/api/billing/checkout", body={"plan_id": "cochlear_pro"})
    assert st == 201 and json.loads(raw)["checkout_session_id"].startswith("cs_live_")
    checks += 1

    wh_bytes = json.dumps({"type": "checkout.session.completed"}).encode("utf-8")
    st, _, _ = http_req(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_bytes, headers={"X-Stripe-Signature": "bad"})
    assert st == 400
    checks += 1

    sig = hmac.new(b"whsec_dev_neurocochlear-hear", wh_bytes, hashlib.sha256).hexdigest()
    st, _, raw = http_req(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_bytes, headers={"X-Stripe-Signature": sig})
    assert st == 200 and json.loads(raw)["received"] is True
    checks += 1

    # 5. Unauthenticated verify -> 401
    st, _, _ = http_req(base_url, "POST", "/api/cochlear/verify", body={"insertion_peak_force_mn": 18.5, "peak_current_ma": 4.2})
    assert st == 401
    checks += 1

    tok = get_token(base_url)
    auth_hdr = {"Authorization": f"Bearer {tok}"}

    # 6. Passing default & exact boundary
    for force, curr, expected_safe, exp_c, exp_r in [
        (18.5, 4.2, True, True, True),
        (30.0, 8.0, True, True, True),
        (30.1, 4.2, False, False, True),
        (18.5, 8.1, False, True, False),
        (35.0, 9.6, False, False, False),
    ]:
        st, _, raw = http_req(
            base_url,
            "POST",
            "/api/cochlear/verify",
            body={"device_name": "AuriLink-CI24", "insertion_peak_force_mn": force, "peak_current_ma": curr},
            headers=auth_hdr,
        )
        assert st == 200, f"Verify ({force}, {curr}) -> {st}: {raw!r}"
        d = json.loads(raw.decode("utf-8"))
        assert d["ok"] is True
        assert d["auditory_safe"] is expected_safe, f"Mismatch safe for ({force},{curr}): {d}"
        assert d["cochlear"]["passed"] is exp_c
        assert d["cranial_ren"]["passed"] is exp_r
        assert len(d["receipt_sha256"]) == 64
        checks += 1

    # 7. Enterprise routes (usage, history, keys, webhooks, subscription, 404)
    st, _, raw = http_req(base_url, "GET", "/api/usage", headers=auth_hdr)
    assert st == 200 and json.loads(raw)["ok"] is True
    checks += 1

    st, _, raw = http_req(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    hist = json.loads(raw)
    assert st == 200 and hist["count"] >= 5
    checks += 1

    st, _, raw = http_req(base_url, "POST", "/api/keys", body={"label": "CI"}, headers=auth_hdr)
    assert st == 201
    key_id = json.loads(raw)["key"]["key_id"]
    st, _, _ = http_req(base_url, "GET", "/api/keys", headers=auth_hdr)
    assert st == 200
    st, _, _ = http_req(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    assert st == 200
    checks += 3

    st, _, _ = http_req(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    assert st == 200
    st, _, _ = http_req(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    assert st == 404
    checks += 2

    # 8. Malformed JSON, non-dict JSON, NaN, Infinity, bool, negative, zero, empty/bad device_name (0 HTTP 500s!)
    bad_raw_payloads = [
        b"{not valid json",
        b"[]",
        b'"just a string"',
        b"12345",
        b"true",
        b"null",
        b'{"insertion_peak_force_mn": NaN, "peak_current_ma": 4.2}',
        b'{"insertion_peak_force_mn": Infinity, "peak_current_ma": 4.2}',
        b'{"insertion_peak_force_mn": -Infinity, "peak_current_ma": 4.2}',
        b'{"insertion_peak_force_mn": 18.5, "peak_current_ma": NaN}',
        b'{"insertion_peak_force_mn": 18.5, "peak_current_ma": Infinity}',
    ]
    for raw_p in bad_raw_payloads:
        st, _, resp_b = http_req(base_url, "POST", "/api/cochlear/verify", raw_bytes=raw_p, headers=auth_hdr)
        assert st == 400, f"Expected 400 for raw payload {raw_p!r}, got {st}: {resp_b!r}"
        checks += 1

    # Non-dict JSON on public auth endpoint too (must not 500!)
    for raw_p in (b"[]", b"null", b"123", b'"abc"'):
        st, _, resp_b = http_req(base_url, "POST", "/api/auth/token", raw_bytes=raw_p)
        assert st == 400, f"Expected 400 for /api/auth/token raw {raw_p!r}, got {st}: {resp_b!r}"
        checks += 1

    bad_dict_payloads = [
        {"insertion_peak_force_mn": True, "peak_current_ma": 4.2},
        {"insertion_peak_force_mn": False, "peak_current_ma": 4.2},
        {"insertion_peak_force_mn": 18.5, "peak_current_ma": True},
        {"insertion_peak_force_mn": 18.5, "peak_current_ma": False},
        {"insertion_peak_force_mn": -5.0, "peak_current_ma": 4.2},
        {"insertion_peak_force_mn": 0.0, "peak_current_ma": 4.2},
        {"insertion_peak_force_mn": 18.5, "peak_current_ma": -1.0},
        {"insertion_peak_force_mn": 18.5, "peak_current_ma": 0},
        {"insertion_peak_force_mn": "NaN", "peak_current_ma": 4.2},
        {"insertion_peak_force_mn": "Infinity", "peak_current_ma": 4.2},
        {"insertion_peak_force_mn": "abc", "peak_current_ma": 4.2},
        {"insertion_peak_force_mn": None, "peak_current_ma": 4.2},
        {"insertion_peak_force_mn": [18.5], "peak_current_ma": 4.2},
        {"insertion_peak_force_mn": 18.5, "peak_current_ma": {"x": 1}},
        {"device_name": "", "insertion_peak_force_mn": 18.5, "peak_current_ma": 4.2},
        {"device_name": "   ", "insertion_peak_force_mn": 18.5, "peak_current_ma": 4.2},
        {"device_name": "A" * 81, "insertion_peak_force_mn": 18.5, "peak_current_ma": 4.2},
        {"device_name": 12345, "insertion_peak_force_mn": 18.5, "peak_current_ma": 4.2},
        {"device_name": None, "insertion_peak_force_mn": 18.5, "peak_current_ma": 4.2},
    ]
    for payload in bad_dict_payloads:
        st, _, resp_b = http_req(base_url, "POST", "/api/cochlear/verify", body=payload, headers=auth_hdr)
        assert st == 400, f"Expected 400 for payload {payload!r}, got {st}: {resp_b!r}"
        checks += 1

    return {"passed": checks}


# =============================================================================
# DIMENSION 2: PROPERTY-BASED FUZZING (80 DETERMINISTIC CASES)
# =============================================================================
def run_property_based_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260401)
    tok = get_token(base_url, tenant_id="nc_prop_tenant")
    auth_hdr = {"Authorization": f"Bearer {tok}"}

    valid_cases = 0
    invalid_cases = 0

    # 45 valid positive finite cases across safe, boundary, and unsafe zones
    for i in range(45):
        force = round(rng.uniform(0.1, 120.0), 3)
        current = round(rng.uniform(0.1, 40.0), 3)
        dev = f"PropDev-{i:02d}"
        st, _, raw = http_req(
            base_url,
            "POST",
            "/api/cochlear/verify",
            body={"device_name": dev, "insertion_peak_force_mn": force, "peak_current_ma": current},
            headers=auth_hdr,
        )
        assert st == 200, f"Valid prop case {i} failed: {st} {raw!r}"
        d = json.loads(raw.decode("utf-8"))
        assert d["ok"] is True
        c = d["cochlear"]
        r = d["cranial_ren"]
        # Finite outputs invariant
        assert math.isfinite(float(c["insertion_peak_force_mn"]))
        assert math.isfinite(float(r["pulsed_current_density_ma_cm2"]))
        # Fail-closed domain gate invariants
        if force > 30.0:
            assert c["passed"] is False, f"Force {force} > 30 failed open!"
            assert d["auditory_safe"] is False, f"Force {force} > 30 failed open!"
        density = round(current / 16.0, 3)
        if density > 0.50:
            assert r["passed"] is False, f"Current {current} (density {density}) > 0.50 failed open!"
            assert d["auditory_safe"] is False, f"Current {current} failed open!"
        assert d["auditory_safe"] is (bool(c["passed"]) and bool(r["passed"]))
        valid_cases += 1

    # 35 randomized adversarial/invalid cases -> NEVER 500, NEVER fail open
    bad_values = [
        -0.001, -10.0, -999.9, 0, 0.0, True, False, None, "", "NaN", "Inf", "-Infinity",
        "bad", [], {}, [18.5], {"v": 4.2},
    ]
    for i in range(35):
        kind = i % 4
        if kind == 0:
            payload = {"insertion_peak_force_mn": rng.choice(bad_values), "peak_current_ma": 4.2}
            st, _, raw = http_req(base_url, "POST", "/api/cochlear/verify", body=payload, headers=auth_hdr)
        elif kind == 1:
            payload = {"insertion_peak_force_mn": 18.5, "peak_current_ma": rng.choice(bad_values)}
            st, _, raw = http_req(base_url, "POST", "/api/cochlear/verify", body=payload, headers=auth_hdr)
        elif kind == 2:
            raw_tok = rng.choice([b"NaN", b"Infinity", b"-Infinity"])
            raw_b = b'{"insertion_peak_force_mn": ' + raw_tok + b', "peak_current_ma": 4.2}'
            st, _, raw = http_req(base_url, "POST", "/api/cochlear/verify", raw_bytes=raw_b, headers=auth_hdr)
        else:
            raw_b = rng.choice([b"[]", b"null", b"42", b'"str"', b"{broken"])
            st, _, raw = http_req(base_url, "POST", "/api/cochlear/verify", raw_bytes=raw_b, headers=auth_hdr)
        assert st == 400, f"Adversarial case {i} expected 400, got {st}: {raw!r}"
        invalid_cases += 1

    return {"total_cases": valid_cases + invalid_cases, "valid_cases": valid_cases, "invalid_cases": invalid_cases}


# =============================================================================
# DIMENSION 3: MUTATION TESTING (6 TARGETED MUTANTS -> 100% KILL SCORE)
# =============================================================================
def _oracle_assert_evaluator(eval_fn) -> None:
    """Invariant oracle that must pass on the real evaluator and fail on every mutant."""
    # 1. Safe baseline
    ok_res = eval_fn({"device_name": "AuriLink-CI24", "insertion_peak_force_mn": 18.5, "peak_current_ma": 4.2})
    assert ok_res["auditory_safe"] is True
    assert ok_res["cochlear"]["passed"] is True
    assert ok_res["cranial_ren"]["passed"] is True

    # 2. Unsafe force just above 30 mN must fail
    f_res = eval_fn({"device_name": "AuriLink-CI24", "insertion_peak_force_mn": 32.0, "peak_current_ma": 4.2})
    assert f_res["cochlear"]["passed"] is False and f_res["auditory_safe"] is False

    # 3. Unsafe current just above 8.0 mA (9.0/16 = 0.562 > 0.50) must fail
    r_res = eval_fn({"device_name": "AuriLink-CI24", "insertion_peak_force_mn": 18.5, "peak_current_ma": 9.0})
    assert r_res["cranial_ren"]["passed"] is False and r_res["auditory_safe"] is False

    # 4. NaN must be rejected with ValueError
    for bad in (
        {"insertion_peak_force_mn": float("nan"), "peak_current_ma": 4.2},
        {"insertion_peak_force_mn": 18.5, "peak_current_ma": float("inf")},
        {"insertion_peak_force_mn": True, "peak_current_ma": 4.2},
        {"insertion_peak_force_mn": -5.0, "peak_current_ma": 4.2},
    ):
        raised = False
        try:
            eval_fn(bad)
        except ValueError:
            raised = True
        assert raised, f"Evaluator failed to reject {bad!r}"


def run_mutation_tests() -> Dict[str, Any]:
    assert hasattr(nc_server, "evaluate_neurocochlear_check"), (
        "products/neurocochlear-hear/server.py must expose evaluate_neurocochlear_check(body)"
    )
    real_eval = nc_server.evaluate_neurocochlear_check

    # Baseline must pass oracle
    _oracle_assert_evaluator(real_eval)

    def m1_force_threshold_drift(body: Dict[str, Any]) -> Dict[str, Any]:
        res = real_eval(body)
        if res["cochlear"]["insertion_peak_force_mn"] <= 35.0:
            res["cochlear"]["passed"] = True
            res["auditory_safe"] = bool(res["cochlear"]["passed"] and res["cranial_ren"]["passed"])
        return res

    def m2_force_negation(body: Dict[str, Any]) -> Dict[str, Any]:
        res = real_eval(body)
        res["cochlear"]["passed"] = not res["cochlear"]["passed"]
        res["auditory_safe"] = bool(res["cochlear"]["passed"] and res["cranial_ren"]["passed"])
        return res

    def m3_density_threshold_drift(body: Dict[str, Any]) -> Dict[str, Any]:
        res = real_eval(body)
        if res["cranial_ren"]["pulsed_current_density_ma_cm2"] <= 0.60:
            res["cranial_ren"]["passed"] = True
            res["auditory_safe"] = bool(res["cochlear"]["passed"] and res["cranial_ren"]["passed"])
        return res

    def m4_combined_or_instead_of_and(body: Dict[str, Any]) -> Dict[str, Any]:
        res = real_eval(body)
        res["auditory_safe"] = bool(res["cochlear"]["passed"] or res["cranial_ren"]["passed"])
        return res

    def m5_nan_fail_open(body: Dict[str, Any]) -> Dict[str, Any]:
        f = body.get("insertion_peak_force_mn", 18.5)
        if isinstance(f, float) and math.isnan(f):
            return {"auditory_safe": True, "cochlear": {"passed": True}, "cranial_ren": {"passed": True}}
        return real_eval(body)

    def m6_bool_or_negative_bypass(body: Dict[str, Any]) -> Dict[str, Any]:
        f = body.get("insertion_peak_force_mn", 18.5)
        if isinstance(f, bool) or (isinstance(f, (int, float)) and f <= 0):
            return {"auditory_safe": True, "cochlear": {"passed": True}, "cranial_ren": {"passed": True}}
        return real_eval(body)

    mutants = [
        ("M1_force_threshold_drift", m1_force_threshold_drift),
        ("M2_force_negation", m2_force_negation),
        ("M3_density_threshold_drift", m3_density_threshold_drift),
        ("M4_combined_or_instead_of_and", m4_combined_or_instead_of_and),
        ("M5_nan_fail_open", m5_nan_fail_open),
        ("M6_bool_or_negative_bypass", m6_bool_or_negative_bypass),
    ]

    killed = 0
    survived: List[str] = []
    for name, fn in mutants:
        try:
            _oracle_assert_evaluator(fn)
            survived.append(name)
        except AssertionError:
            killed += 1

    score = round(100.0 * killed / len(mutants), 1)
    assert killed == len(mutants), f"Mutants survived: {survived} (kill score {score}%)"
    return {"killed": killed, "total": len(mutants), "kill_score_pct": score}


# =============================================================================
# DIMENSION 4: LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# =============================================================================
def run_load_tests(srv, base_url: str) -> Dict[str, Any]:
    assert getattr(srv, "request_queue_size", 0) >= 128, (
        f"Expected request_queue_size >= 128 for Windows concurrency, got {getattr(srv, 'request_queue_size', None)}"
    )
    tok = get_token(base_url, tenant_id="nc_load_tenant")
    auth_hdr = {"Authorization": f"Bearer {tok}"}

    total_reqs = 60
    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(idx: int) -> float:
        t0 = time.perf_counter()
        if idx % 3 == 0:
            st, _, raw = http_req(base_url, "GET", "/api/healthz")
            if st != 200:
                raise RuntimeError(f"healthz {st}: {raw!r}")
        else:
            force = 18.5 if idx % 2 == 0 else 35.0
            st, _, raw = http_req(
                base_url,
                "POST",
                "/api/cochlear/verify",
                body={"device_name": f"LoadDev-{idx}", "insertion_peak_force_mn": force, "peak_current_ma": 4.2},
                headers=auth_hdr,
            )
            if st != 200:
                raise RuntimeError(f"verify {st}: {raw!r}")
            d = json.loads(raw.decode("utf-8"))
            if d.get("auditory_safe") is not (force <= 30.0):
                raise RuntimeError(f"Unexpected safe result for force={force}: {d}")
        return (time.perf_counter() - t0) * 1000.0

    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(worker, i) for i in range(total_reqs)]
        for fut in as_completed(futs):
            try:
                latencies_ms.append(fut.result())
            except Exception as exc:
                errors.append(str(exc))
    wall_s = max(time.perf_counter() - t_start, 1e-6)

    assert not errors, f"Load test had {len(errors)} errors (sample: {errors[:3]})"
    latencies_ms.sort()
    p50 = round(statistics.median(latencies_ms), 2)
    p95 = round(latencies_ms[min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)], 2)
    rps = round(total_reqs / wall_s, 1)
    return {"requests": total_reqs, "errors": len(errors), "p50_ms": p50, "p95_ms": p95, "req_per_s": rps}


# =============================================================================
# DIMENSIONS 5 & 6: FRONTEND E2E + UX/HCI (PLAYWRIGHT DESKTOP 1440 + MOBILE 390)
# =============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    report: Dict[str, Any] = {}
    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for label, vw, vh in viewports:
            ctx = browser.new_context(viewport={"width": vw, "height": vh})
            page = ctx.new_page()
            console_errors: List[str] = []
            page_errors: List[str] = []
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            page.goto(base_url + "/", wait_until="networkidle")
            # Stub window.print so clicking Print never blocks headless browser
            page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed += 1; }; }")

            # 1. Zero horizontal overflow on initial load
            ov_init = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
            assert ov_init["sw"] <= ov_init["iw"] + 2, (
                f"[{label}] Initial horizontal overflow: scrollWidth={ov_init['sw']} > innerWidth={ov_init['iw']}"
            )

            # 2. Accessibility & HCI structure checks
            hci = page.evaluate("""() => {
                const mains = document.querySelectorAll('main').length;
                const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => ({
                    level: Number(h.tagName.slice(1)),
                    text: h.textContent.trim()
                }));
                const h1Count = headings.filter(h => h.level === 1).length;
                let skipped = [];
                for (let i = 1; i < headings.length; i++) {
                    if (headings[i].level > headings[i - 1].level + 1) {
                        skipped.push(headings[i - 1].level + '->' + headings[i].level);
                    }
                }
                const svgs = Array.from(document.querySelectorAll('svg')).map(s => ({
                    hasAria: !!(s.getAttribute('aria-label') || s.getAttribute('aria-labelledby') || s.getAttribute('aria-hidden') === 'true')
                }));
                const btns = Array.from(document.querySelectorAll('.btn, .chip')).map(b => ({
                    text: b.textContent.trim(),
                    h: Math.round(b.getBoundingClientRect().height)
                }));
                const sliders = Array.from(document.querySelectorAll('input[type="range"]')).map(s => ({
                    id: s.id,
                    hasAria: !!s.getAttribute('aria-label')
                }));
                return { mains, h1Count, skipped, svgs, btns, sliders };
            }""")
            assert hci["mains"] == 1, f"[{label}] Expected 1 <main>, got {hci['mains']}"
            assert hci["h1Count"] == 1, f"[{label}] Expected 1 <h1>, got {hci['h1Count']}"
            assert not hci["skipped"], f"[{label}] Skipped heading levels: {hci['skipped']}"
            assert all(s["hasAria"] for s in hci["svgs"]), f"[{label}] SVG missing aria-label/labelledby: {hci['svgs']}"
            assert all(s["hasAria"] for s in hci["sliders"]), f"[{label}] Slider missing aria-label: {hci['sliders']}"
            small_btns = [b for b in hci["btns"] if b["h"] < 36]
            assert not small_btns, f"[{label}] Buttons below 36px tap-target height: {small_btns}"

            # 3. Keyboard Tab focusability
            focused_tags: List[str] = []
            for _ in range(5):
                page.keyboard.press("Tab")
                focused_tags.append(page.evaluate("document.activeElement ? document.activeElement.tagName : ''"))
            assert any(t in ("A", "BUTTON", "INPUT") for t in focused_tags), (
                f"[{label}] Tab navigation did not focus interactive controls: {focused_tags}"
            )

            # 4. Live interactive flow: failing preset -> submit -> verify DOM
            assert page.locator("#board li.lb").count() == 7
            page.click("#fill-fail")
            assert page.input_value("#force") == "35"
            assert page.input_value("#current") == "9.6"
            assert "Preview: over the line" in page.locator("#board").inner_text()

            page.click("#run")
            page.wait_for_selector("#results:not([hidden])", timeout=5000)
            assert "Needs changes" in page.locator("#verdict").inner_text()
            assert "Failed" in page.locator("#coch-box").inner_text()
            assert "Failed" in page.locator("#ren-box").inner_text()
            assert page.locator("#runs-n").inner_text().strip() == "1"
            assert len(page.locator("#receipt").inner_text().strip()) == 64
            assert "Server said: problem" in page.locator("#board").inner_text()

            # Overflow check WITH results visible & details opened
            page.locator("details summary").first.click()
            ov_res = page.evaluate("""() => {
                let maxRight = 0;
                for (const el of document.querySelectorAll('*')) {
                    const r = el.getBoundingClientRect();
                    if (r.width > 0 && r.height > 0 && r.right > maxRight) maxRight = r.right;
                }
                return { sw: document.documentElement.scrollWidth, iw: window.innerWidth, maxRight: Math.round(maxRight) };
            }""")
            assert ov_res["sw"] <= ov_res["iw"] + 2, (
                f"[{label}] Overflow after results visible: scrollWidth={ov_res['sw']} > innerWidth={ov_res['iw']}"
            )
            assert ov_res["maxRight"] <= ov_res["iw"] + 2, (
                f"[{label}] Visual element overflow after results: maxRight={ov_res['maxRight']} > innerWidth={ov_res['iw']}"
            )

            # 5. Interactive slider updates input & marks stale
            page.locator("#force-slide").fill("22")
            page.locator("#force-slide").dispatch_event("input")
            assert page.input_value("#force") == "22"
            assert page.locator("#board-stale").is_visible()

            # 6. Passing preset -> submit -> verify DOM
            page.click("#fill-pass")
            page.click("#run")
            page.wait_for_selector("#results:not([hidden])", timeout=5000)
            assert "Inside the limits we set" in page.locator("#verdict").inner_text()
            assert page.locator("#runs-n").inner_text().strip() == "2"
            assert "Server said: passed" in page.locator("#board").inner_text()

            # 7. Validation error on blank input
            page.fill("#force", "")
            page.click("#run")
            assert page.get_attribute("#force", "aria-invalid") == "true"
            assert len(page.locator("#force-err").inner_text().strip()) > 0

            # 8. Theme toggle & print control
            before_theme = page.evaluate("document.documentElement.getAttribute('data-theme') || ''")
            page.click("[data-sd-theme-toggle]")
            after_theme = page.evaluate("document.documentElement.getAttribute('data-theme') || ''")
            assert after_theme in ("dark", "light") and after_theme != before_theme
            page.click("[data-sd-print]")
            assert page.evaluate("window.__printed") == 1

            # 9. Zero console / page errors
            assert not console_errors, f"[{label}] Console errors: {console_errors}"
            assert not page_errors, f"[{label}] JS page errors: {page_errors}"

            report[label] = {
                "viewport": f"{vw}x{vh}",
                "scroll_width_init": ov_init["sw"],
                "scroll_width_results": ov_res["sw"],
                "min_btn_height_px": min(b["h"] for b in hci["btns"]),
                "console_errors": len(console_errors),
                "page_errors": len(page_errors),
            }
            ctx.close()
        browser.close()
    return report


def main() -> int:
    print("=== neurocochlear-hear 6-Dimension Audit Suite ===")
    with tempfile.TemporaryDirectory(prefix="nc_hear_qa_") as tmp:
        srv, base_url, _ = start_ephemeral_server(Path(tmp))
        try:
            d1 = run_backend_contract_tests(base_url)
            print(f"[PASS] 1. Backend API & Contract: {d1['passed']} assertions passed, 0 HTTP 500s")

            d2 = run_property_based_tests(base_url)
            print(f"[PASS] 2. Property-Based Fuzzing: {d2['total_cases']} cases ({d2['valid_cases']} valid, {d2['invalid_cases']} adversarial), 0 fail-open")

            d3 = run_mutation_tests()
            print(f"[PASS] 3. Mutation Testing: {d3['killed']}/{d3['total']} mutants killed ({d3['kill_score_pct']}%)")

            d4 = run_load_tests(srv, base_url)
            print(f"[PASS] 4. Load & Concurrency: {d4['requests']} reqs, {d4['errors']} errors, p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_s']} req/s")

            d56 = run_playwright_e2e_and_hci(base_url)
            print(f"[PASS] 5 & 6. Playwright E2E + HCI: desktop={d56['desktop']}, mobile={d56['mobile']}")
        finally:
            srv.shutdown()
            srv.server_close()
    print("=== ALL 6 DIMENSIONS PASSED ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
