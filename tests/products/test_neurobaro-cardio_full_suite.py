"""Full 6-Dimension QA, Security, Load & HCI Test Suite for `neurobaro-cardio`.

Run directly via:
    python tests/products/test_neurobaro-cardio_full_suite.py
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

SERVER_PATH = FACTORY_ROOT / "products" / "neurobaro-cardio" / "server.py"
spec = importlib.util.spec_from_file_location("neurobaro_cardio_server", SERVER_PATH)
assert spec is not None and spec.loader is not None
nb_server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nb_server)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_req(
    base_url: str,
    method: str,
    path: str,
    *,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, str], bytes]:
    hdrs = dict(headers or {})
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=hdrs, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers.items()), err.read()


def get_jwt(base_url: str, tenant_id: str = "baro_qa_tenant", actor: str = "qa@neurobaro.example") -> str:
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/auth/token",
        body={"tenant_id": tenant_id, "actor": actor, "role": "founder", "tier": "pro"},
    )
    assert st == 201, f"Expected 201 for token, got {st}: {raw!r}"
    payload = json.loads(raw.decode("utf-8"))
    assert payload.get("ok") is True and payload.get("token")
    return str(payload["token"])


def run_backend_contract_tests(base_url: str) -> int:
    passed = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal passed
        assert cond, msg
        passed += 1

    # 1. HTML routes & security headers
    for html_path in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", html_path)
        check(st == 200, f"GET {html_path} returned {st}")
        check(b"NeuroBaro" in raw, f"GET {html_path} missing brand")
        lower_hdrs = {k.lower(): v for k, v in hdrs.items()}
        check("x-frame-options" in lower_hdrs and "x-request-id" in lower_hdrs, f"Missing security headers on {html_path}")

    # 2. Health & pricing
    st, _, raw = http_req(base_url, "GET", "/api/healthz")
    health = json.loads(raw.decode("utf-8"))
    check(st == 200 and health.get("status") == "ok" and health.get("product") == "neurobaro-cardio", f"Bad healthz: {health}")

    st, _, raw = http_req(base_url, "GET", "/api/pricing")
    pricing = json.loads(raw.decode("utf-8"))
    check(st == 200 and pricing.get("ok") is True and len(pricing.get("tiers", [])) == 2, f"Bad pricing: {pricing}")

    # 3. Auth register / login
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/auth/register",
        body={"email": "founder@baro.test", "password": "StrongPassword123!", "tenant_id": "t_reg"},
    )
    check(st == 201 and json.loads(raw.decode("utf-8")).get("ok") is True, f"Register failed: {st} {raw!r}")

    st, _, _ = http_req(
        base_url,
        "POST",
        "/api/auth/register",
        body={"email": "founder@baro.test", "password": "StrongPassword123!", "tenant_id": "t_reg"},
    )
    check(st == 409, f"Duplicate register expected 409, got {st}")

    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/auth/login",
        body={"email": "founder@baro.test", "password": "StrongPassword123!"},
    )
    check(st == 200 and json.loads(raw.decode("utf-8")).get("token"), f"Login failed: {st}")

    st, _, _ = http_req(
        base_url,
        "POST",
        "/api/auth/login",
        body={"email": "founder@baro.test", "password": "wrong"},
    )
    check(st == 401, f"Bad login expected 401, got {st}")

    # 4. Billing checkout & webhook signature
    st, _, raw = http_req(base_url, "POST", "/api/billing/checkout", body={"plan_id": "baro_pro", "email": "buyer@baro.test"})
    check(st == 201 and json.loads(raw.decode("utf-8")).get("checkout_session_id", "").startswith("cs_live_"), f"Checkout failed: {st}")

    wh_payload = json.dumps({"type": "checkout.session.completed"}).encode("utf-8")
    st, _, _ = http_req(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad_sig"})
    check(st == 400, f"Invalid webhook sig expected 400, got {st}")

    valid_sig = hmac.new(b"whsec_dev_neurobaro-cardio", wh_payload, hashlib.sha256).hexdigest()
    st, _, raw = http_req(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": valid_sig})
    check(st == 200 and json.loads(raw.decode("utf-8")).get("received") is True, f"Valid webhook failed: {st}")

    # 5. Unauthenticated verify -> 401
    st, _, _ = http_req(base_url, "POST", "/api/baro/verify", body={"device_name": "Test", "systolic_bp_drop_mmhg": 18, "min_heart_rate_bpm": 56})
    check(st == 401, f"Unauth verify expected 401, got {st}")

    tok = get_jwt(base_url)
    auth_hdr = {"Authorization": f"Bearer {tok}"}

    # 6. Safe, boundary, and failing verify cases
    st, _, raw = http_req(base_url, "POST", "/api/baro/verify", headers=auth_hdr, body={"device_name": "BaroSync-Safe", "systolic_bp_drop_mmhg": 18.0, "min_heart_rate_bpm": 56.0})
    d = json.loads(raw.decode("utf-8"))
    check(st == 200 and d["ok"] is True and d["cardio_safe"] is True and len(d["receipt_sha256"]) == 64, f"Safe verify failed: {d}")

    st, _, raw = http_req(base_url, "POST", "/api/baro/verify", headers=auth_hdr, body={"device_name": "BaroSync-Edge", "systolic_bp_drop_mmhg": 35.0, "min_heart_rate_bpm": 45.0})
    d = json.loads(raw.decode("utf-8"))
    check(st == 200 and d["cardio_safe"] is True, f"Exact boundary should pass: {d}")

    st, _, raw = http_req(base_url, "POST", "/api/baro/verify", headers=auth_hdr, body={"device_name": "BaroSync-HighBP", "systolic_bp_drop_mmhg": 35.1, "min_heart_rate_bpm": 56.0})
    d = json.loads(raw.decode("utf-8"))
    check(st == 200 and d["cardio_safe"] is False and any("ORTHOSTATIC_SYNCOPE_RISK" in v for v in d["baroreflex"]["violations"]), f"High BP should fail: {d}")

    st, _, raw = http_req(base_url, "POST", "/api/baro/verify", headers=auth_hdr, body={"device_name": "BaroSync-LowHR", "systolic_bp_drop_mmhg": 18.0, "min_heart_rate_bpm": 44.9})
    d = json.loads(raw.decode("utf-8"))
    check(st == 200 and d["cardio_safe"] is False and any("VAGAL_BRADYCARDIA_HALT" in v for v in d["vagus"]["violations"]), f"Low HR should fail: {d}")

    st, _, raw = http_req(base_url, "POST", "/api/baro/verify", headers=auth_hdr, body={"device_name": "BaroSync-BothFail", "systolic_bp_drop_mmhg": 42.0, "min_heart_rate_bpm": 40.0})
    d = json.loads(raw.decode("utf-8"))
    check(st == 200 and d["cardio_safe"] is False and len(d["baroreflex"]["violations"]) == 1 and len(d["vagus"]["violations"]) == 1, f"Both fail unexpected: {d}")

    # 7. Enterprise routes (usage, keys, history, 404)
    st, _, raw = http_req(base_url, "GET", "/api/usage", headers=auth_hdr)
    check(st == 200 and json.loads(raw.decode("utf-8")).get("ok") is True, f"Usage failed: {st}")

    st, _, raw = http_req(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    hist = json.loads(raw.decode("utf-8"))
    check(st == 200 and hist.get("count", 0) >= 5, f"Runs history failed: {hist}")

    st, _, raw = http_req(base_url, "POST", "/api/keys", headers=auth_hdr, body={"label": "QA Key"})
    kdata = json.loads(raw.decode("utf-8"))
    check(st == 201 and kdata.get("key", {}).get("api_key", "").startswith("nf_live_"), f"Create key failed: {kdata}")
    key_id = kdata["key"]["key_id"]
    st, _, _ = http_req(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    check(st == 200, f"Revoke key failed: {st}")

    st, _, _ = http_req(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    check(st == 404, f"Unknown route expected 404, got {st}")

    # 8. Adversarial / malformed / non-dict / NaN / Inf / bool / negative inputs -> 400 (0 HTTP 500s)
    raw_bad_payloads = [
        b"{bad json",
        b"[1, 2, 3]",
        b'"just a string"',
        b"12345",
        b"null",
        b"true",
        b'{"systolic_bp_drop_mmhg": NaN, "min_heart_rate_bpm": 56}',
        b'{"systolic_bp_drop_mmhg": Infinity, "min_heart_rate_bpm": 56}',
        b'{"systolic_bp_drop_mmhg": 18, "min_heart_rate_bpm": -Infinity}',
    ]
    for raw_b in raw_bad_payloads:
        st, _, resp_b = http_req(base_url, "POST", "/api/baro/verify", headers=auth_hdr, raw_bytes=raw_b)
        check(st == 400, f"Raw payload {raw_b!r} expected 400, got {st}: {resp_b!r}")

    # Non-dict JSON on /api/auth/token as well
    for raw_b in (b"[1,2]", b"null", b"42"):
        st, _, resp_b = http_req(base_url, "POST", "/api/auth/token", raw_bytes=raw_b)
        check(st == 400, f"Non-dict on /api/auth/token {raw_b!r} expected 400, got {st}: {resp_b!r}")

    dict_bad_payloads = [
        {"systolic_bp_drop_mmhg": "NaN", "min_heart_rate_bpm": 56},
        {"systolic_bp_drop_mmhg": "Infinity", "min_heart_rate_bpm": 56},
        {"systolic_bp_drop_mmhg": "-inf", "min_heart_rate_bpm": 56},
        {"systolic_bp_drop_mmhg": True, "min_heart_rate_bpm": 56},
        {"systolic_bp_drop_mmhg": 18, "min_heart_rate_bpm": False},
        {"systolic_bp_drop_mmhg": -0.1, "min_heart_rate_bpm": 56},
        {"systolic_bp_drop_mmhg": 18, "min_heart_rate_bpm": -1},
        {"systolic_bp_drop_mmhg": 301, "min_heart_rate_bpm": 56},
        {"systolic_bp_drop_mmhg": 18, "min_heart_rate_bpm": 301},
        {"systolic_bp_drop_mmhg": "abc", "min_heart_rate_bpm": 56},
        {"systolic_bp_drop_mmhg": None, "min_heart_rate_bpm": 56},
        {"systolic_bp_drop_mmhg": {}, "min_heart_rate_bpm": 56},
        {"systolic_bp_drop_mmhg": [], "min_heart_rate_bpm": 56},
        {"device_name": "", "systolic_bp_drop_mmhg": 18, "min_heart_rate_bpm": 56},
        {"device_name": "   ", "systolic_bp_drop_mmhg": 18, "min_heart_rate_bpm": 56},
        {"device_name": 123, "systolic_bp_drop_mmhg": 18, "min_heart_rate_bpm": 56},
        {"device_name": None, "systolic_bp_drop_mmhg": 18, "min_heart_rate_bpm": 56},
    ]
    for payload in dict_bad_payloads:
        st, _, resp_b = http_req(base_url, "POST", "/api/baro/verify", headers=auth_hdr, body=payload)
        check(st == 400, f"Bad dict payload {payload!r} expected 400, got {st}: {resp_b!r}")

    return passed


def run_property_based_fuzzing(base_url: str) -> int:
    rng = random.Random(20261224)
    tok = get_jwt(base_url, tenant_id="baro_fuzz_tenant")
    auth_hdr = {"Authorization": f"Bearer {tok}"}

    cases = 0
    # 60 randomized valid numeric domain cases
    for i in range(60):
        bp = round(rng.uniform(0.0, 120.0), 2)
        hr = round(rng.uniform(0.0, 220.0), 2)
        st, _, raw = http_req(
            base_url,
            "POST",
            "/api/baro/verify",
            headers=auth_hdr,
            body={"device_name": f"FuzzDev-{i}", "systolic_bp_drop_mmhg": bp, "min_heart_rate_bpm": hr},
        )
        assert st == 200, f"Fuzz valid case #{i} ({bp}, {hr}) returned {st}: {raw!r}"
        d = json.loads(raw.decode("utf-8"))
        expected_safe = (bp <= 35.0) and (hr >= 45.0)
        assert d["cardio_safe"] is expected_safe, f"Invariant violated at ({bp}, {hr}): expected {expected_safe}, got {d['cardio_safe']}"
        assert math.isfinite(float(d["baroreflex"]["systolic_bp_drop_mmhg"]))
        assert math.isfinite(float(d["vagus"]["min_heart_rate_bpm"]))
        if not expected_safe:
            total_v = len(d["baroreflex"]["violations"]) + len(d["vagus"]["violations"])
            assert total_v >= 1, f"Unsafe case ({bp}, {hr}) had 0 violations"
        cases += 1

    # 20 randomized invalid/adversarial cases -> must NEVER fail open or 500
    invalid_pool: List[Any] = ["NaN", "inf", "-inf", True, False, None, "", "bad", -1.0, -50.0, 500.0, [], {}]
    for i in range(20):
        bad_val = rng.choice(invalid_pool)
        if i % 2 == 0:
            payload = {"device_name": f"FuzzBad-{i}", "systolic_bp_drop_mmhg": bad_val, "min_heart_rate_bpm": 56.0}
        else:
            payload = {"device_name": f"FuzzBad-{i}", "systolic_bp_drop_mmhg": 18.0, "min_heart_rate_bpm": bad_val}
        st, _, raw = http_req(base_url, "POST", "/api/baro/verify", headers=auth_hdr, body=payload)
        assert st == 400, f"Fuzz invalid case #{i} {payload!r} expected 400, got {st}: {raw!r}"
        cases += 1

    return cases


def _mutation_oracle() -> None:
    # Safe baseline
    ok_res = nb_server.evaluate_neurobaro_cardio("M-Safe", 18.0, 56.0)
    assert ok_res["cardio_safe"] is True

    # Boundary safe
    edge_res = nb_server.evaluate_neurobaro_cardio("M-Edge", 35.0, 45.0)
    assert edge_res["cardio_safe"] is True

    # BP drop just past 35.0 must fail
    bp_fail = nb_server.evaluate_neurobaro_cardio("M-BPFail", 36.0, 56.0)
    assert bp_fail["cardio_safe"] is False

    # HR just below 45.0 must fail
    hr_fail = nb_server.evaluate_neurobaro_cardio("M-HRFail", 18.0, 44.0)
    assert hr_fail["cardio_safe"] is False

    # NaN must raise ValueError (never fail open)
    for bad_nan in (float("nan"), "NaN", float("inf")):
        try:
            nb_server.evaluate_neurobaro_cardio("M-NaN", bad_nan, 56.0)
        except ValueError:
            pass
        else:
            raise AssertionError(f"NaN/Inf {bad_nan!r} was not rejected")

    # Bool must raise ValueError
    for bad_bool in (True, False):
        try:
            nb_server.evaluate_neurobaro_cardio("M-Bool", bad_bool, 56.0)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Bool {bad_bool!r} was not rejected")


def run_mutation_testing() -> Tuple[int, int]:
    # Verify oracle passes on unmutated code first
    _mutation_oracle()

    orig_max_bp = nb_server.MAX_SYSTOLIC_BP_DROP_MMHG
    orig_min_hr = nb_server.MIN_HEART_RATE_BPM_FLOOR
    orig_baro = nb_server.verify_baroreflex_cardiac_pacing
    orig_vagus = nb_server.verify_vagus_bioelectronic_therapy
    orig_eval = nb_server.evaluate_neurobaro_cardio
    orig_parse = nb_server._parse_finite_number

    mutants: List[Tuple[str, Any, Any]] = []

    # Mutant 1: Relax BP threshold from 35.0 to 40.0
    def apply_m1() -> None:
        nb_server.MAX_SYSTOLIC_BP_DROP_MMHG = 40.0
        nb_server.verify_baroreflex_cardiac_pacing = lambda device_name="BaroSync-CPG", systolic_bp_drop_mmhg=18.0: {
            "passed": float(systolic_bp_drop_mmhg) <= 40.0,
            "violations": [] if float(systolic_bp_drop_mmhg) <= 40.0 else ["ORTHOSTATIC_SYNCOPE_RISK"],
        }

    def restore_m1() -> None:
        nb_server.MAX_SYSTOLIC_BP_DROP_MMHG = orig_max_bp
        nb_server.verify_baroreflex_cardiac_pacing = orig_baro

    mutants.append(("M1_bp_threshold_relaxed_to_40", apply_m1, restore_m1))

    # Mutant 2: Relax HR floor from 45.0 to 40.0
    def apply_m2() -> None:
        nb_server.MIN_HEART_RATE_BPM_FLOOR = 40.0
        nb_server.verify_vagus_bioelectronic_therapy = lambda device_name="VNS", min_heart_rate_bpm=56.0: {
            "passed": float(min_heart_rate_bpm) >= 40.0,
            "violations": [] if float(min_heart_rate_bpm) >= 40.0 else ["VAGAL_BRADYCARDIA_HALT"],
        }

    def restore_m2() -> None:
        nb_server.MIN_HEART_RATE_BPM_FLOOR = orig_min_hr
        nb_server.verify_vagus_bioelectronic_therapy = orig_vagus

    mutants.append(("M2_hr_floor_relaxed_to_40", apply_m2, restore_m2))

    # Mutant 3: Combine gate with OR instead of AND
    def apply_m3() -> None:
        def bad_eval(device_name: Any = "BaroSync-CPG", systolic_bp_drop_mmhg: Any = 18.0, min_heart_rate_bpm: Any = 56.0) -> Dict[str, Any]:
            res = orig_eval(device_name, systolic_bp_drop_mmhg, min_heart_rate_bpm)
            res["cardio_safe"] = bool(res["baroreflex"]["passed"] or res["vagus"]["passed"])
            return res

        nb_server.evaluate_neurobaro_cardio = bad_eval

    def restore_m3() -> None:
        nb_server.evaluate_neurobaro_cardio = orig_eval

    mutants.append(("M3_combined_gate_OR_instead_of_AND", apply_m3, restore_m3))

    # Mutant 4: Skip NaN/Inf finite guard
    def apply_m4() -> None:
        def bad_parse(raw: Any, field_name: str, *, min_val: float | None = None, max_val: float | None = None) -> float:
            if isinstance(raw, bool) or raw is None:
                raise ValueError(f"{field_name}_must_be_number")
            return float(raw)

        nb_server._parse_finite_number = bad_parse

    def restore_m4() -> None:
        nb_server._parse_finite_number = orig_parse

    mutants.append(("M4_skip_nan_inf_guard", apply_m4, restore_m4))

    # Mutant 5: Allow bool inputs
    def apply_m5() -> None:
        def bad_parse_bool(raw: Any, field_name: str, *, min_val: float | None = None, max_val: float | None = None) -> float:
            val = float(raw)
            if not math.isfinite(val):
                raise ValueError(f"{field_name}_must_be_finite")
            return val

        nb_server._parse_finite_number = bad_parse_bool

    def restore_m5() -> None:
        nb_server._parse_finite_number = orig_parse

    mutants.append(("M5_allow_bool_numeric_coercion", apply_m5, restore_m5))

    killed = 0
    for name, apply_fn, restore_fn in mutants:
        apply_fn()
        try:
            try:
                _mutation_oracle()
            except AssertionError:
                killed += 1
            else:
                raise AssertionError(f"Mutant SURVIVED: {name}")
        finally:
            restore_fn()

    assert killed == len(mutants), f"Expected 100% mutant kill rate, got {killed}/{len(mutants)}"
    return killed, len(mutants)


def run_load_concurrency_test(base_url: str, total_requests: int = 60, workers: int = 20) -> Dict[str, float]:
    tok = get_jwt(base_url, tenant_id="baro_load_tenant")
    auth_hdr = {"Authorization": f"Bearer {tok}"}

    def one_call(idx: int) -> Tuple[int, float, bool]:
        bp = 18.0 if idx % 2 == 0 else 42.0
        hr = 56.0 if idx % 2 == 0 else 40.0
        t0 = time.perf_counter()
        st, _, raw = http_req(
            base_url,
            "POST",
            "/api/baro/verify",
            headers=auth_hdr,
            body={"device_name": f"LoadDev-{idx}", "systolic_bp_drop_mmhg": bp, "min_heart_rate_bpm": hr},
            timeout=15.0,
        )
        dt_ms = (time.perf_counter() - t0) * 1000.0
        ok = False
        if st == 200:
            d = json.loads(raw.decode("utf-8"))
            ok = bool(d.get("ok") and d.get("cardio_safe") is (idx % 2 == 0) and len(d.get("receipt_sha256", "")) == 64)
        return st, dt_ms, ok

    t_start = time.perf_counter()
    results: List[Tuple[int, float, bool]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one_call, i) for i in range(total_requests)]
        for f in concurrent.futures.as_completed(futs):
            results.append(f.result())
    total_s = time.perf_counter() - t_start

    errors = [r for r in results if r[0] != 200 or not r[2]]
    assert len(errors) == 0, f"Load test had {len(errors)}/{total_requests} errors: {errors[:5]}"

    latencies = sorted(r[1] for r in results)
    p50 = statistics.median(latencies)
    p95 = latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)]
    rps = total_requests / max(total_s, 1e-6)
    return {"requests": float(total_requests), "error_rate": 0.0, "p50_ms": p50, "p95_ms": p95, "rps": rps}


def run_playwright_e2e_hci_tests(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    summary: Dict[str, Any] = {}
    viewports = [
        ("desktop", {"width": 1440, "height": 900}),
        ("mobile", {"width": 390, "height": 844}),
    ]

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

                # 2. Accessibility landmarks & heading hierarchy
                a11y = page.evaluate(
                    """() => {
                        const mains = document.querySelectorAll('main').length;
                        const h1s = document.querySelectorAll('h1').length;
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                        let skipped = false;
                        for (let i = 1; i < headings.length; i++) {
                            if (headings[i] > headings[i - 1] + 1) skipped = true;
                        }
                        const svgs = Array.from(document.querySelectorAll('svg')).filter(s => s.getAttribute('aria-hidden') !== 'true');
                        const missingSvgAria = svgs.filter(s => !s.getAttribute('aria-label') && !s.getAttribute('aria-labelledby')).length;
                        const btns = Array.from(document.querySelectorAll('button.btn, button.bar-btn'));
                        const smallBtns = btns.map(b => ({ id: b.id, h: Math.round(b.getBoundingClientRect().height) })).filter(b => b.h < 36);
                        return { mains, h1s, skipped, svgCount: svgs.length, missingSvgAria, smallBtns };
                    }"""
                )
                assert a11y["mains"] == 1, f"[{label}] Expected 1 <main>, got {a11y['mains']}"
                assert a11y["h1s"] == 1, f"[{label}] Expected 1 <h1>, got {a11y['h1s']}"
                assert a11y["skipped"] is False, f"[{label}] Skipped heading level detected"
                assert a11y["svgCount"] >= 3 and a11y["missingSvgAria"] == 0, f"[{label}] SVG aria-label issue: {a11y}"
                assert len(a11y["smallBtns"]) == 0, f"[{label}] Tap targets < 36px: {a11y['smallBtns']}"

                # 3. Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT", "SUMMARY"), f"[{label}] Tab focus failed: {focused_tag}"

                # 4. Initial SVG dip gauge drawn
                bp_trace_d = page.locator("#gBpTrace").get_attribute("d") or ""
                hr_trace_d = page.locator("#gHrTrace").get_attribute("d") or ""
                assert bp_trace_d.startswith("M") and hr_trace_d.startswith("M"), f"[{label}] Initial gauge traces empty"

                # 5. Failing preset -> gauge redraw -> Run check -> verify Hold verdict
                page.click("#exUnsafe")
                assert page.input_value("#bp") == "42" and page.input_value("#hr") == "40"
                assert "Past the example line" in (page.text_content("#gBpPill") or "")
                assert (page.locator("#gBpPast").get_attribute("d") or "").startswith("M")
                page.click("#runBtn")
                page.wait_for_selector(".verdict.fail", timeout=10000)
                assert "Hold. Outside the example limits" in (page.text_content("#result") or "")
                assert (page.text_content("#cCrossed .fig") or "").strip() == "2"
                assert not page.is_disabled("#printBtn")

                # Verify no horizontal overflow after fail result renders
                overflow_fail = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert overflow_fail["sw"] <= overflow_fail["iw"] + 2, f"[{label}] Overflow after fail result: {overflow_fail}"

                # 6. Slider interaction -> stale banner & gauge redraw
                page.locator("#bpRange").fill("22")
                page.locator("#bpRange").dispatch_event("input")
                assert page.input_value("#bp") == "22"
                assert not page.is_hidden("#stale")

                # 7. Passing preset -> Run check -> verify Pass verdict
                page.click("#exSafe")
                assert page.input_value("#bp") == "18" and page.input_value("#hr") == "56"
                page.click("#runBtn")
                page.wait_for_selector(".verdict:not(.fail)", timeout=10000)
                assert "Within the example limits" in (page.text_content("#result") or "")
                assert (page.text_content("#cWithin .fig") or "").strip() == "2 of 2"
                assert (page.text_content("#cCrossed .fig") or "").strip() == "0"

                # 8. Theme toggle
                page.click("#themeBtn")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
                assert page.locator("#themeBtn").get_attribute("aria-pressed") == "true"
                page.click("#themeBtn")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"
                assert page.locator("#themeBtn").get_attribute("aria-pressed") == "false"

                # 9. Print button invokes window.print()
                page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
                page.click("#printBtn")
                assert page.evaluate("() => window.__printed") is True, f"[{label}] Print button did not invoke window.print()"

                assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{label}] Page errors: {page_errors}"

                summary[label] = {
                    "viewport": f"{vp['width']}x{vp['height']}",
                    "scrollWidth": overflow["sw"],
                    "innerWidth": overflow["iw"],
                    "svgCount": a11y["svgCount"],
                    "consoleErrors": 0,
                    "pageErrors": 0,
                }
                context.close()
        finally:
            browser.close()
    return summary


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="neurobaro_qa_") as tmpdir:
        srv = nb_server.build_server(host="127.0.0.1", port=0, data_dir=Path(tmpdir))
        port = srv.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            print("=== [1/6] Backend API & Contract Tests ===")
            n_backend = run_backend_contract_tests(base_url)
            print(f"PASS: {n_backend} backend contract & boundary assertions (0 HTTP 500s)")

            print("=== [2/6] Property-Based Seeded Fuzzing ===")
            n_fuzz = run_property_based_fuzzing(base_url)
            print(f"PASS: {n_fuzz} seeded fuzz cases (0 fail-open, 0 HTTP 500s)")

            print("=== [3/6] Mutation Testing ===")
            killed, total_m = run_mutation_testing()
            print(f"PASS: Mutation kill score = {killed}/{total_m} ({(killed / total_m) * 100:.1f}%)")

            print("=== [4/6] Load & Concurrency Testing ===")
            load_stats = run_load_concurrency_test(base_url, total_requests=60, workers=20)
            print(
                f"PASS: {int(load_stats['requests'])} concurrent requests | "
                f"error_rate={load_stats['error_rate']:.1%} | "
                f"p50={load_stats['p50_ms']:.1f}ms | p95={load_stats['p95_ms']:.1f}ms | "
                f"throughput={load_stats['rps']:.1f} req/s"
            )

            print("=== [5/6 & 6/6] Frontend E2E + UX/HCI Playwright (Desktop 1440x900 + Mobile 390x844) ===")
            ui_stats = run_playwright_e2e_hci_tests(base_url)
            for k, v in ui_stats.items():
                print(f"PASS [{k} {v['viewport']}]: scrollWidth={v['scrollWidth']}<=innerWidth={v['innerWidth']}, SVGs={v['svgCount']}, consoleErrors=0, pageErrors=0")

            print("\nALL 6 DIMENSIONS PASSED 100%.")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
