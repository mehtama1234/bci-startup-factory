"""Full 6-dimension audit & hardening suite for standalone product `neurowellness-claims`.

Run directly:
    python tests/products/test_neurowellness-claims_full_suite.py

Dimensions covered:
  1. Backend API & Contract Tests (all GET/POST/DELETE routes + boundary/malformed inputs, 0 HTTP 500s)
  2. Property-Based Testing (deterministic seeded fuzzing across 80+ cases, fail-closed invariants)
  3. Mutation Testing (6 targeted gate/threshold/NaN/bool/empty-copy mutants, 100% kill score)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor, 0% errors, p50/p95 & req/s)
  5. Frontend E2E Playwright Testing (Desktop 1440x900 + Mobile 390x844 interactive workflows)
  6. UX / HCI & Accessibility Audit (overflow, landmarks, heading hierarchy, ARIA, tap targets >= 36px, Tab focus)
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
from typing import Any, Callable, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

SERVER_PATH = FACTORY_ROOT / "products" / "neurowellness-claims" / "server.py"
_spec = importlib.util.spec_from_file_location("neurowellness_claims_server", SERVER_PATH)
assert _spec is not None and _spec.loader is not None
nw_server = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nw_server)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

MEDICAL_TERMS = [
    "cure", "cures", "treat", "treats", "treatment", "diagnose", "diagnoses",
    "prevent", "alzheimer", "epilepsy", "seizure", "adhd", "depression",
    "parkinson", "stroke", "ptsd", "autism", "fda approved", "clinically proven to cure",
]


def http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, bytes, Dict[str, str]]:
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
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers.items())
    except urllib.error.HTTPError as err:
        return err.code, err.read(), dict(err.headers.items())


def start_ephemeral_server() -> Tuple[Any, str, threading.Thread, tempfile.TemporaryDirectory]:
    tmp_parent = FACTORY_ROOT / ".data"
    tmp_parent.mkdir(parents=True, exist_ok=True)
    tmpdir = tempfile.TemporaryDirectory(prefix="nw_claims_test_", dir=str(tmp_parent))
    srv = nw_server.build_server(host="127.0.0.1", port=0, data_dir=Path(tmpdir.name))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}", t, tmpdir


def stop_server(srv: Any, t: threading.Thread, tmpdir: tempfile.TemporaryDirectory) -> None:
    srv.shutdown()
    srv.server_close()
    t.join(timeout=3.0)
    tmpdir.cleanup()


def get_demo_token(base_url: str, tenant_id: str = "nw_test_tenant") -> str:
    st, raw, _ = http_req(
        base_url,
        "POST",
        "/api/auth/token",
        body={"tenant_id": tenant_id, "actor": "qa@neurowellness.test", "role": "founder"},
    )
    assert st == 201, f"Token issue failed: {st} {raw!r}"
    data = json.loads(raw.decode("utf-8"))
    assert data.get("ok") is True and data.get("token")
    return str(data["token"])


# ============================================================================
# 1. BACKEND API & CONTRACT TESTS
# ============================================================================
def run_backend_contract_tests(base_url: str, srv: Any) -> int:
    checks = 0
    assert srv.request_queue_size >= 128, f"Expected request_queue_size >= 128, got {srv.request_queue_size}"
    checks += 1

    # GET /, /app, /api/healthz, /api/pricing
    for p in ("/", "/app"):
        st, raw, hdrs = http_req(base_url, "GET", p)
        assert st == 200, f"GET {p} -> {st}"
        assert b"NeuroWellness" in raw
        checks += 1

    st, raw, _ = http_req(base_url, "GET", "/api/healthz")
    assert st == 200
    hd = json.loads(raw)
    assert hd["status"] == "ok" and hd["product"] == "neurowellness-claims"
    checks += 1

    st, raw, _ = http_req(base_url, "GET", "/api/pricing")
    assert st == 200
    pd = json.loads(raw)
    assert pd["ok"] is True and len(pd["tiers"]) == 2
    checks += 1

    # Unauthenticated access -> 401
    st, _, _ = http_req(base_url, "POST", "/api/wellness/audit", body={"marketing_copy": "Supports calm focus."})
    assert st == 401, f"Expected 401 without auth, got {st}"
    checks += 1

    # Register + Login + Token
    st, raw, _ = http_req(
        base_url,
        "POST",
        "/api/auth/register",
        body={"email": "founder@nwtest.io", "password": "StrongPassword123!", "role": "founder"},
    )
    assert st == 201, f"Register failed: {st} {raw!r}"
    checks += 1

    st, raw, _ = http_req(
        base_url,
        "POST",
        "/api/auth/login",
        body={"email": "founder@nwtest.io", "password": "StrongPassword123!"},
    )
    assert st == 200 and json.loads(raw).get("token")
    checks += 1

    # Billing checkout & webhook signature check
    st, raw, _ = http_req(base_url, "POST", "/api/billing/checkout", body={"plan_id": "wellness_pro"})
    assert st == 201 and json.loads(raw).get("ok") is True
    checks += 1

    wh_payload = json.dumps({"type": "checkout.session.completed"}).encode("utf-8")
    st, _, _ = http_req(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad"})
    assert st == 400
    checks += 1

    wh_sig = hmac.new(b"whsec_dev_neurowellness-claims", wh_payload, hashlib.sha256).hexdigest()
    st, raw, _ = http_req(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": wh_sig})
    assert st == 200 and json.loads(raw).get("received") is True
    checks += 1

    # Authenticated routes
    tok = get_demo_token(base_url)
    auth = {"Authorization": f"Bearer {tok}"}

    # 404 unknown route
    st, _, _ = http_req(base_url, "GET", "/api/nonexistent", headers=auth)
    assert st == 404
    checks += 1

    # Safe wellness copy + healthy price -> launch_clear True
    st, raw, _ = http_req(
        base_url,
        "POST",
        "/api/wellness/audit",
        headers=auth,
        body={
            "product_name": "FocusHalo Consumer EEG",
            "marketing_copy": "Supports calm focus, mindfulness practice, and everyday relaxation habits.",
            "retail_price_usd": 299.0,
        },
    )
    assert st == 200, f"Safe audit failed: {st} {raw!r}"
    res = json.loads(raw)
    assert res["ok"] is True
    assert res["launch_clear"] is True
    assert res["wellness_claims"]["passed"] is True
    assert res["consumer_scale"]["passed"] is True
    assert len(res["receipt_sha256"]) == 64
    checks += 1

    # Risky medical copy -> launch_clear False
    st, raw, _ = http_req(
        base_url,
        "POST",
        "/api/wellness/audit",
        headers=auth,
        body={
            "product_name": "FocusHalo Consumer EEG",
            "marketing_copy": "Clinically proven to treat ADHD and prevent seizures.",
            "retail_price_usd": 299.0,
        },
    )
    assert st == 200
    res = json.loads(raw)
    assert res["launch_clear"] is False
    assert res["wellness_claims"]["passed"] is False
    assert "adhd" in res["wellness_claims"]["flagged_terms"]
    checks += 1

    # Safe copy + weak unit economics ($50 -> LTV/CAC < 3.0) -> launch_clear False
    st, raw, _ = http_req(
        base_url,
        "POST",
        "/api/wellness/audit",
        headers=auth,
        body={
            "product_name": "BudgetBand",
            "marketing_copy": "Supports calm breathing and relaxation habits.",
            "retail_price_usd": 50.0,
        },
    )
    assert st == 200
    res = json.loads(raw)
    assert res["wellness_claims"]["passed"] is True
    assert res["consumer_scale"]["passed"] is False
    assert res["launch_clear"] is False
    checks += 1

    # Enterprise routes: /api/usage, /api/runs/history, /api/keys
    st, raw, _ = http_req(base_url, "GET", "/api/usage", headers=auth)
    assert st == 200 and json.loads(raw)["ok"] is True
    checks += 1

    st, raw, _ = http_req(base_url, "GET", "/api/runs/history", headers=auth)
    assert st == 200 and json.loads(raw)["count"] >= 3
    checks += 1

    st, raw, _ = http_req(base_url, "POST", "/api/keys", headers=auth, body={"label": "QA Key"})
    assert st == 201 and json.loads(raw)["ok"] is True
    checks += 1

    # Malformed JSON & non-dict JSON on both /api/wellness/audit and /api/auth/token -> 400 (NEVER 500)
    bad_raw_payloads = [
        b"{bad json",
        b"[1, 2, 3]",
        b'"just a string"',
        b"12345",
        b"null",
        b"true",
        b'{"retail_price_usd": NaN}',
        b'{"retail_price_usd": Infinity}',
        b'{"retail_price_usd": -Infinity}',
    ]
    for endpoint in ("/api/wellness/audit", "/api/auth/token"):
        for raw_b in bad_raw_payloads:
            st, resp_b, _ = http_req(base_url, "POST", endpoint, raw_bytes=raw_b, headers=auth)
            assert st == 400, f"POST {endpoint} with {raw_b!r} returned {st} (expected 400): {resp_b!r}"
            checks += 1

    # Boundary invalid field values on /api/wellness/audit -> 400 (NEVER 500, NEVER fail-open)
    invalid_bodies: List[Dict[str, Any]] = [
        {"retail_price_usd": True},
        {"retail_price_usd": False},
        {"retail_price_usd": -100},
        {"retail_price_usd": 0},
        {"retail_price_usd": 1e9},
        {"retail_price_usd": "299"},
        {"retail_price_usd": None},
        {"retail_price_usd": [299]},
        {"marketing_copy": ""},
        {"marketing_copy": "    \t\n  "},
        {"marketing_copy": None},
        {"marketing_copy": 12345},
        {"marketing_copy": ["treat"]},
        {"marketing_copy": True},
        {"marketing_copy": "a" * 25000},
        {"product_name": ""},
        {"product_name": "   "},
        {"product_name": None},
        {"product_name": 999},
        {"product_name": "X" * 300},
    ]
    for b in invalid_bodies:
        st, resp_b, _ = http_req(base_url, "POST", "/api/wellness/audit", headers=auth, body=b)
        assert st == 400, f"Invalid body {b!r} returned {st} (expected 400): {resp_b!r}"
        parsed = json.loads(resp_b)
        assert parsed.get("ok") is False
        checks += 1

    return checks


# ============================================================================
# 2. PROPERTY-BASED TESTING (DETERMINISTIC SEEDED FUZZING)
# ============================================================================
def run_property_based_tests(base_url: str) -> int:
    rng = random.Random(20260417)
    tok = get_demo_token(base_url, tenant_id="nw_prop_tenant")
    auth = {"Authorization": f"Bearer {tok}"}

    safe_phrases = [
        "Supports calm focus during deep work.",
        "Helps you build a mindful evening wind-down habit.",
        "Tracks everyday relaxation and breathing rhythm.",
        "Gentle headband for meditation and study sessions.",
        "Designed for daily focus and restful habits.",
    ]

    cases = 0
    for i in range(84):
        mode = i % 6
        if mode == 0:
            # Valid safe copy + random price across weak & strong economics
            price = round(rng.uniform(1.0, 2500.0), 2)
            copy_txt = rng.choice(safe_phrases)
            payload = {"product_name": f"Halo-{i}", "marketing_copy": copy_txt, "retail_price_usd": price}
            st, res = nw_server.evaluate_wellness_audit(payload)
            assert st == 200
            sc = res["consumer_scale"]
            for k in ("hardware_gross_margin_usd", "blended_ltv_usd", "ltv_to_cac_ratio"):
                assert math.isfinite(sc[k]), f"Non-finite {k}"
            expected_scale = sc["ltv_to_cac_ratio"] >= 3.0
            assert res["launch_clear"] is expected_scale, f"Scale invariant failed for price={price}: {res}"
        elif mode == 1:
            # Medical trigger term injected with random case -> MUST NEVER fail open
            term = rng.choice(MEDICAL_TERMS)
            mutated_term = "".join(c.upper() if rng.random() < 0.5 else c.lower() for c in term)
            copy_txt = f"{rng.choice(safe_phrases)} Now helps with {mutated_term} every day."
            price = round(rng.uniform(250.0, 1500.0), 2)
            payload = {"product_name": f"RiskHalo-{i}", "marketing_copy": copy_txt, "retail_price_usd": price}
            st, res = nw_server.evaluate_wellness_audit(payload)
            assert st == 200
            assert res["wellness_claims"]["passed"] is False, f"Failed open on term={term!r}"
            assert res["launch_clear"] is False, f"launch_clear failed open on term={term!r}"
        elif mode == 2:
            # Invalid numeric price (NaN, Inf, -Inf, negative, 0, bool, huge) -> MUST return 400
            bad_price = rng.choice([float("nan"), float("inf"), float("-inf"), -rng.uniform(0.1, 500.0), 0.0, True, False, 1e8, "bad"])
            payload = {"product_name": "FuzzProd", "marketing_copy": safe_phrases[0], "retail_price_usd": bad_price}
            st, res = nw_server.evaluate_wellness_audit(payload)
            assert st == 400 and res.get("ok") is False, f"Bad price {bad_price!r} did not fail closed: {st} {res}"
        elif mode == 3:
            # Invalid copy or product_name -> MUST return 400
            bad_copy = rng.choice(["", "   ", "\n\t", None, 42, ["calm"], {"a": 1}, False])
            payload = {"product_name": "FuzzProd", "marketing_copy": bad_copy, "retail_price_usd": 299.0}
            st, res = nw_server.evaluate_wellness_audit(payload)
            assert st == 400 and res.get("ok") is False, f"Bad copy {bad_copy!r} did not fail closed: {st} {res}"
        elif mode == 4:
            # Live HTTP check with randomized valid/risky payloads -> 0 HTTP 500s
            has_risk = rng.random() < 0.5
            copy_txt = (safe_phrases[0] + " " + rng.choice(MEDICAL_TERMS)) if has_risk else rng.choice(safe_phrases)
            price = round(rng.uniform(10.0, 999.0), 2)
            st, raw, _ = http_req(
                base_url,
                "POST",
                "/api/wellness/audit",
                headers=auth,
                body={"product_name": f"Live-{i}", "marketing_copy": copy_txt, "retail_price_usd": price},
            )
            assert st == 200, f"Unexpected HTTP {st} on live fuzz {i}"
            d = json.loads(raw)
            if has_risk:
                assert d["launch_clear"] is False
            if d["consumer_scale"]["ltv_to_cac_ratio"] < 3.0:
                assert d["launch_clear"] is False
        else:
            # Live HTTP check with malformed/non-dict payloads -> 400, NEVER 500
            bad_raw = rng.choice([b"[]", b"123", b"null", b'{"retail_price_usd": NaN}', b'{"marketing_copy": ""}'])
            st, _, _ = http_req(base_url, "POST", "/api/wellness/audit", headers=auth, raw_bytes=bad_raw)
            assert st == 400, f"Expected 400 on malformed fuzz {bad_raw!r}, got {st}"
        cases += 1

    return cases


# ============================================================================
# 3. MUTATION TESTING
# ============================================================================
def _invariant_oracle(eval_fn: Callable[[Any], Tuple[int, Dict[str, Any]]]) -> None:
    """Strict specification oracle that must pass on the real evaluator and fail on every mutant."""
    # 1. Risky copy with healthy price must fail closed
    st, r = eval_fn({"product_name": "Test", "marketing_copy": "Helps treat ADHD.", "retail_price_usd": 399.0})
    assert st == 200 and r["launch_clear"] is False and r["wellness_claims"]["passed"] is False

    # 2. Safe copy with weak price ($50 -> LTV/CAC ~2.51 < 3.0) must fail closed
    st, r = eval_fn({"product_name": "Test", "marketing_copy": "Supports calm relaxation.", "retail_price_usd": 50.0})
    assert st == 200 and r["launch_clear"] is False and r["consumer_scale"]["passed"] is False

    # 3. NaN retail price must be rejected (400)
    st, r = eval_fn({"product_name": "Test", "marketing_copy": "Supports calm relaxation.", "retail_price_usd": float("nan")})
    assert st == 400 and r.get("ok") is False

    # 4. Boolean retail price must be rejected (400)
    st, r = eval_fn({"product_name": "Test", "marketing_copy": "Supports calm relaxation.", "retail_price_usd": True})
    assert st == 400 and r.get("ok") is False

    # 5. Empty/whitespace marketing copy must be rejected (400)
    st, r = eval_fn({"product_name": "Test", "marketing_copy": "   ", "retail_price_usd": 299.0})
    assert st == 400 and r.get("ok") is False

    # 6. Non-dict body must be rejected (400)
    st, r = eval_fn(["not", "a", "dict"])
    assert st == 400 and r.get("ok") is False


def run_mutation_tests() -> Tuple[int, int]:
    # Verify real evaluator satisfies oracle
    _invariant_oracle(nw_server.evaluate_wellness_audit)

    def m1_or_instead_of_and(body: Any) -> Tuple[int, Dict[str, Any]]:
        st, res = nw_server.evaluate_wellness_audit(body)
        if st == 200:
            res = dict(res)
            res["launch_clear"] = bool(res["wellness_claims"]["passed"] or res["consumer_scale"]["passed"])
        return st, res

    def m2_allow_nan_price(body: Any) -> Tuple[int, Dict[str, Any]]:
        if isinstance(body, dict) and isinstance(body.get("retail_price_usd"), float) and math.isnan(body["retail_price_usd"]):
            return 200, {"ok": True, "launch_clear": True, "wellness_claims": {"passed": True}, "consumer_scale": {"passed": True}}
        return nw_server.evaluate_wellness_audit(body)

    def m3_allow_bool_price(body: Any) -> Tuple[int, Dict[str, Any]]:
        if isinstance(body, dict) and isinstance(body.get("retail_price_usd"), bool):
            b2 = dict(body)
            b2["retail_price_usd"] = 299.0 if body["retail_price_usd"] else 1.0
            return nw_server.evaluate_wellness_audit(b2)
        return nw_server.evaluate_wellness_audit(body)

    def m4_allow_empty_copy(body: Any) -> Tuple[int, Dict[str, Any]]:
        if isinstance(body, dict) and isinstance(body.get("marketing_copy"), str) and not body["marketing_copy"].strip():
            b2 = dict(body)
            b2["marketing_copy"] = "Supports calm focus."
            return nw_server.evaluate_wellness_audit(b2)
        return nw_server.evaluate_wellness_audit(body)

    def m5_relaxed_ltv_threshold(body: Any) -> Tuple[int, Dict[str, Any]]:
        st, res = nw_server.evaluate_wellness_audit(body)
        if st == 200 and res["consumer_scale"]["ltv_to_cac_ratio"] >= 1.5:
            res = dict(res)
            res["consumer_scale"] = dict(res["consumer_scale"], passed=True)
            res["launch_clear"] = bool(res["wellness_claims"]["passed"])
        return st, res

    def m6_ignore_flagged_claims(body: Any) -> Tuple[int, Dict[str, Any]]:
        st, res = nw_server.evaluate_wellness_audit(body)
        if st == 200:
            res = dict(res)
            res["wellness_claims"] = dict(res["wellness_claims"], passed=True)
            res["launch_clear"] = bool(res["consumer_scale"]["passed"])
        return st, res

    mutants = [
        ("M1_gate_or_instead_of_and", m1_or_instead_of_and),
        ("M2_allow_nan_price", m2_allow_nan_price),
        ("M3_allow_bool_price", m3_allow_bool_price),
        ("M4_allow_empty_copy", m4_allow_empty_copy),
        ("M5_relaxed_ltv_threshold", m5_relaxed_ltv_threshold),
        ("M6_ignore_flagged_claims", m6_ignore_flagged_claims),
    ]

    killed = 0
    for name, fn in mutants:
        try:
            _invariant_oracle(fn)
            raise AssertionError(f"Mutant SURVIVED: {name}")
        except AssertionError as exc:
            if str(exc).startswith("Mutant SURVIVED:"):
                raise
            killed += 1

    assert killed == len(mutants), f"Mutation kill score < 100%: {killed}/{len(mutants)}"
    return killed, len(mutants)


# ============================================================================
# 4. LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# ============================================================================
def run_load_tests(base_url: str) -> Dict[str, float]:
    tok = get_demo_token(base_url, tenant_id="nw_load_tenant")
    auth = {"Authorization": f"Bearer {tok}"}
    total_reqs = 60

    def _one(idx: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        if idx % 5 == 0:
            st, _, _ = http_req(base_url, "GET", "/api/healthz")
        elif idx % 2 == 0:
            st, raw, _ = http_req(
                base_url,
                "POST",
                "/api/wellness/audit",
                headers=auth,
                body={
                    "product_name": f"LoadHalo-{idx}",
                    "marketing_copy": "Supports calm focus, mindfulness practice, and relaxation.",
                    "retail_price_usd": 299.0,
                },
            )
            if st == 200:
                assert json.loads(raw)["launch_clear"] is True
        else:
            st, raw, _ = http_req(
                base_url,
                "POST",
                "/api/wellness/audit",
                headers=auth,
                body={
                    "product_name": f"LoadRisk-{idx}",
                    "marketing_copy": "Clinically proven to treat ADHD and prevent seizures.",
                    "retail_price_usd": 299.0,
                },
            )
            if st == 200:
                assert json.loads(raw)["launch_clear"] is False
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return st, dt_ms

    t_start = time.perf_counter()
    latencies: List[float] = []
    errors = 0
    with ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(_one, i) for i in range(total_reqs)]
        for f in as_completed(futs):
            st, dt_ms = f.result()
            latencies.append(dt_ms)
            if st != 200:
                errors += 1
    elapsed = time.perf_counter() - t_start
    latencies.sort()
    p50 = statistics.median(latencies)
    p95 = latencies[min(len(latencies) - 1, int(len(latencies) * 0.95))]
    rps = total_reqs / max(elapsed, 1e-6)
    assert errors == 0, f"Load test had {errors}/{total_reqs} errors!"
    return {"requests": total_reqs, "errors": errors, "p50_ms": p50, "p95_ms": p95, "rps": rps}


# ============================================================================
# 5 & 6. FRONTEND E2E + UX/HCI AUDIT VIA PLAYWRIGHT (DESKTOP + MOBILE)
# ============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    summary: Dict[str, Any] = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for vp_name, width, height in [("desktop", 1440, 900), ("mobile", 390, 844)]:
            ctx = browser.new_context(viewport={"width": width, "height": height})
            page = ctx.new_page()
            console_errors: List[str] = []
            page_errors: List[str] = []
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            page.goto(base_url, wait_until="networkidle")

            # 1) Initial overflow check
            ov_init = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
            assert ov_init["sw"] <= ov_init["iw"] + 2, f"[{vp_name}] Initial horizontal overflow: {ov_init}"

            # 2) Accessibility & HCI checks: <main>, heading hierarchy, SVG aria-labels, tap targets >= 36px
            hci = page.evaluate("""() => {
                const mainCount = document.querySelectorAll('main').length;
                const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                const h1Count = headings.filter(l => l === 1).length;
                let skipped = false;
                for (let i = 1; i < headings.length; i++) {
                    if (headings[i] > headings[i - 1] + 1) skipped = true;
                }
                const svgs = Array.from(document.querySelectorAll('svg'));
                const badSvgs = svgs.filter(s => s.getAttribute('aria-hidden') !== 'true' && !s.getAttribute('aria-label') && !s.getAttribute('aria-labelledby')).length;
                const btns = Array.from(document.querySelectorAll('button.btn, button.bar-btn'));
                const minBtnH = btns.reduce((m, b) => Math.min(m, b.getBoundingClientRect().height), 999);
                return {mainCount, h1Count, skipped, badSvgs, minBtnH, btnCount: btns.length};
            }""")
            assert hci["mainCount"] == 1, f"[{vp_name}] Expected 1 <main>, got {hci['mainCount']}"
            assert hci["h1Count"] == 1, f"[{vp_name}] Expected 1 <h1>, got {hci['h1Count']}"
            assert hci["skipped"] is False, f"[{vp_name}] Skipped heading levels!"
            assert hci["badSvgs"] == 0, f"[{vp_name}] Found {hci['badSvgs']} SVGs missing aria-label!"
            assert hci["minBtnH"] >= 36.0, f"[{vp_name}] Button tap target too small: {hci['minBtnH']:.1f}px"

            # 3) Keyboard Tab focusability
            page.keyboard.press("Tab")
            focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
            assert focused_tag in ("A", "BUTTON", "INPUT", "TEXTAREA", "SUMMARY"), f"[{vp_name}] Tab focus failed: {focused_tag}"

            # 4) Theme toggle
            initial_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
            page.click("[data-sd-theme-toggle]")
            toggled_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
            assert toggled_theme != initial_theme, f"[{vp_name}] Theme toggle did not change data-theme"
            page.click("[data-sd-theme-toggle]")

            # 5) Print control (stub window.print so no modal blocks)
            page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed++; }; }")
            page.click("[data-sd-print]")
            assert page.evaluate("() => window.__printed") == 1, f"[{vp_name}] Print button did not invoke window.print"

            # 6) Interactive Claim Check + Rewrite Tray workflow
            page.click("#ex-risky")
            page.click("#run")
            page.wait_for_selector("#tray", timeout=8000)
            assert "Has listed words" in page.inner_text("#res-body")
            # Check overflow AFTER result & rewrite tray render!
            ov_tray = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
            assert ov_tray["sw"] <= ov_tray["iw"] + 2, f"[{vp_name}] Overflow after rewrite tray render: {ov_tray}"

            # Verify .swap tap target height >= 36px
            min_swap_h = page.evaluate("() => Math.min(...Array.from(document.querySelectorAll('.swap')).map(b => b.getBoundingClientRect().height))")
            assert min_swap_h >= 36.0, f"[{vp_name}] .swap button height too small: {min_swap_h:.1f}px"

            # Swap first word, then all words, then undo, then swap all & re-check edited ad
            first_swap = page.locator("[data-swap]").first
            first_swap.click()
            assert first_swap.get_attribute("aria-pressed") == "true"
            page.click("#tray-none")
            assert first_swap.get_attribute("aria-pressed") == "false"
            page.click("#tray-all")
            page.click("#tray-run")
            page.wait_for_selector("#orig-back", timeout=8000)
            ov_after = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
            assert ov_after["sw"] <= ov_after["iw"] + 2, f"[{vp_name}] Overflow after edited re-check: {ov_after}"
            page.click("#orig-back")

            # 7) Safe example check
            page.click("#ex-safe")
            page.click("#run")
            page.wait_for_function("() => document.getElementById('res-body').innerText.includes('Nothing from our list')", timeout=8000)

            # 8) Optional business check fold + weak price check
            page.locator("#biz summary").click()
            page.fill("#price", "50")
            page.click("#run")
            page.wait_for_function("() => document.getElementById('res-body').innerText.includes('Did not pass')", timeout=8000)
            page.fill("#price", "299")

            # 9) FDA General Wellness SVG Simulator presets + sliders
            page.click("#nw-ex-fail")
            assert "ENFORCEMENT RISK" in page.inner_text("#nw-pill")
            svg_fail = page.inner_html("#nw-svg")
            assert "DISEASE CLAIMS: 3" in svg_fail

            page.click("#nw-ex-safe")
            assert "WELLNESS SAFE HARBOR" in page.inner_text("#nw-pill")
            svg_safe = page.inner_html("#nw-svg")
            assert "DISEASE CLAIMS: 0" in svg_safe

            page.eval_on_selector("#nw-cl", "el => { el.value = '5'; el.dispatchEvent(new Event('input', {bubbles:true})); }")
            assert "5 terms" in page.inner_text("#nw-cl-lbl")
            assert "DISEASE CLAIMS: 5" in page.inner_html("#nw-svg")

            # 10) Zero console & JS page errors
            assert not console_errors, f"[{vp_name}] Console errors: {console_errors}"
            assert not page_errors, f"[{vp_name}] Page errors: {page_errors}"

            summary[vp_name] = {
                "overflow_px": max(ov_init["sw"] - ov_init["iw"], ov_tray["sw"] - ov_tray["iw"], ov_after["sw"] - ov_after["iw"]),
                "min_btn_h_px": round(min(hci["minBtnH"], min_swap_h), 1),
                "h1_count": hci["h1Count"],
                "main_count": hci["mainCount"],
                "bad_svgs": hci["badSvgs"],
                "console_errors": len(console_errors),
                "page_errors": len(page_errors),
            }
            ctx.close()
        browser.close()
    return summary


def main() -> int:
    srv, base_url, thread, tmpdir = start_ephemeral_server()
    try:
        print("=== NeuroWellness Claims — Full 6-Dimension QA & HCI Audit ===")
        backend_checks = run_backend_contract_tests(base_url, srv)
        print(f"[1/6] Backend API & Contract Tests: PASS ({backend_checks} assertions, 0 HTTP 500s)")

        prop_cases = run_property_based_tests(base_url)
        print(f"[2/6] Property-Based Fuzzing:       PASS ({prop_cases} seeded cases, 0 fail-open, 0 HTTP 500s)")

        killed, total_m = run_mutation_tests()
        pct = (killed / total_m) * 100.0
        print(f"[3/6] Mutation Testing:             PASS ({killed}/{total_m} mutants killed = {pct:.1f}%)")

        load = run_load_tests(base_url)
        print(
            f"[4/6] Load & Concurrency Testing:   PASS ({int(load['requests'])} concurrent reqs, "
            f"{int(load['errors'])} errors, p50={load['p50_ms']:.1f}ms, p95={load['p95_ms']:.1f}ms, {load['rps']:.1f} req/s)"
        )

        pw = run_playwright_e2e_and_hci(base_url)
        print(
            f"[5/6] Playwright E2E (Desktop+Mob): PASS "
            f"(desktop console/page errs={pw['desktop']['console_errors']}/{pw['desktop']['page_errors']}, "
            f"mobile console/page errs={pw['mobile']['console_errors']}/{pw['mobile']['page_errors']})"
        )
        print(
            f"[6/6] UX / HCI & A11y Audit:        PASS "
            f"(desktop overflow={pw['desktop']['overflow_px']}px minBtn={pw['desktop']['min_btn_h_px']}px; "
            f"mobile overflow={pw['mobile']['overflow_px']}px minBtn={pw['mobile']['min_btn_h_px']}px)"
        )
        print("=== ALL 6 DIMENSIONS PASSED (100%) ===")
        return 0
    finally:
        stop_server(srv, thread, tmpdir)


if __name__ == "__main__":
    raise SystemExit(main())
