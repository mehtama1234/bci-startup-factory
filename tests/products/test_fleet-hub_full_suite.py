"""Comprehensive 6-Dimension QA, Security, Mutation, Concurrency & Playwright HCI Suite for fleet-hub.

Run directly:
    python tests/products/test_fleet-hub_full_suite.py
"""
from __future__ import annotations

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

import importlib.util

_SERVER_PATH = FACTORY_ROOT / "products" / "fleet-hub" / "server.py"
_SPEC = importlib.util.spec_from_file_location("fleet_hub_server", _SERVER_PATH)
assert _SPEC and _SPEC.loader
fleet_srv = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(fleet_srv)


def _make_opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, Any] | str]:
    opener = _make_opener()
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
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                return resp.status, json.loads(raw)
            except Exception:
                return resp.status, raw
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            return exc.code, json.loads(raw)
        except Exception:
            return exc.code, raw


class EphemeralFleetServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="fleet_hub_test_")
        self.data_dir = Path(self._tmp.name)
        self.srv = fleet_srv.build_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def __enter__(self) -> "EphemeralFleetServer":
        self._thread.start()
        return self

    def __exit__(self, *_: Any) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=5.0)
        self._tmp.cleanup()


def _get_token(base_url: str, tenant: str = "qa_tenant", actor: str = "qa@neuroforge.vc") -> str:
    st, data = _http_req(
        base_url,
        "POST",
        "/api/auth/token",
        body={"tenant_id": tenant, "actor": actor, "role": "founder", "tier": "enterprise"},
    )
    assert st == 201 and isinstance(data, dict) and data.get("token"), f"token failed: {st} {data}"
    return str(data["token"])


# =============================================================================
# 1. BACKEND API & CONTRACT TESTS
# =============================================================================
def run_backend_contract_tests(base_url: str, srv_obj: Any) -> int:
    passed = 0

    # Check hardened listen queue size
    assert srv_obj.request_queue_size >= 128, f"Expected request_queue_size >= 128, got {srv_obj.request_queue_size}"
    passed += 1

    # Public HTML & health/pricing endpoints
    st, html = _http_req(base_url, "GET", "/")
    assert st == 200 and isinstance(html, str) and "Truth-in-Evidence Charter" in html
    passed += 1

    st, html2 = _http_req(base_url, "GET", "/app")
    assert st == 200 and isinstance(html2, str) and "Fleet Hub" in html2
    passed += 1

    st, health = _http_req(base_url, "GET", "/api/healthz")
    assert st == 200 and isinstance(health, dict) and health["status"] == "ok" and health["product"] == "fleet-hub"
    passed += 1

    st, pricing = _http_req(base_url, "GET", "/api/pricing")
    assert st == 200 and isinstance(pricing, dict) and pricing["ok"] is True and len(pricing["tiers"]) == 2
    passed += 1

    # Auth required on protected routes
    st, _ = _http_req(base_url, "GET", "/api/fleet/catalog")
    assert st == 401
    passed += 1

    st, _ = _http_req(base_url, "GET", "/api/fleet/ops-audit")
    assert st == 401
    passed += 1

    st, _ = _http_req(base_url, "POST", "/api/fleet/simulate-arr", body={})
    assert st == 401
    passed += 1

    # Register & Login flow
    st, reg = _http_req(
        base_url,
        "POST",
        "/api/auth/register",
        body={"email": "founder@fleethub.test", "password": "StrongPassword!123", "tenant_id": "t_reg"},
    )
    assert st == 201 and isinstance(reg, dict) and reg["ok"] is True and reg.get("token")
    passed += 1

    st, login = _http_req(
        base_url,
        "POST",
        "/api/auth/login",
        body={"email": "founder@fleethub.test", "password": "StrongPassword!123"},
    )
    assert st == 200 and isinstance(login, dict) and login["ok"] is True and login.get("token")
    passed += 1

    # Billing checkout
    st, chk = _http_req(base_url, "POST", "/api/billing/checkout", body={"plan_id": "holdings_suite_pass"})
    assert st == 201 and isinstance(chk, dict) and chk["ok"] is True and "checkout_session_id" in chk
    passed += 1

    token = _get_token(base_url)
    auth = {"Authorization": f"Bearer {token}"}

    # GET /api/fleet/catalog
    st, cat = _http_req(base_url, "GET", "/api/fleet/catalog", headers=auth)
    assert st == 200 and isinstance(cat, dict) and cat["ok"] is True
    assert cat["fleet_count"] == len(fleet_srv.FLEET_CATALOG) == 40
    assert len(cat["products"]) == 40
    passed += 1

    # GET /api/fleet/ops-audit
    st, audit = _http_req(base_url, "GET", "/api/fleet/ops-audit", headers=auth)
    assert st == 200 and isinstance(audit, dict) and audit["ok"] is True
    assert "verdict" in audit and len(str(audit.get("audit_sha256", ""))) == 64
    assert audit["services_total"] >= 41
    passed += 1

    # POST /api/fleet/simulate-arr (valid default)
    st, sim = _http_req(
        base_url,
        "POST",
        "/api/fleet/simulate-arr",
        body={
            "pro_customers_per_product": 8,
            "ent_customers_per_product": 2,
            "gross_margin_pct": 84.0,
            "arr_multiple": 10.0,
        },
        headers=auth,
    )
    assert st == 200 and isinstance(sim, dict) and sim["ok"] is True
    assert sim["fleet_ready"] is True
    assert sim["fleet_count"] == 40
    assert len(sim["breakdown"]) == 40
    assert len(str(sim.get("receipt_sha256", ""))) == 64
    s = sim["summary"]
    assert s["total_paying_accounts"] == 400
    assert s["arr_total_usd"] == round(s["mrr_total_usd"] * 12.0, 2)
    assert s["gross_profit_arr_usd"] == round(s["arr_total_usd"] * 0.84, 2)
    assert s["implied_valuation_usd"] == round(s["arr_total_usd"] * 10.0, 2)
    passed += 1

    # Verify audit history & usage recorded
    st, hist = _http_req(base_url, "GET", "/api/runs/history", headers=auth)
    assert st == 200 and isinstance(hist, dict) and hist["count"] >= 1
    passed += 1

    st, usage = _http_req(base_url, "GET", "/api/usage", headers=auth)
    assert st == 200 and isinstance(usage, dict) and usage["ok"] is True
    passed += 1

    # Zero-revenue boundary -> 200, fleet_ready MUST be False
    st, sim0 = _http_req(
        base_url,
        "POST",
        "/api/fleet/simulate-arr",
        body={"pro_customers_per_product": 0, "ent_customers_per_product": 0},
        headers=auth,
    )
    assert st == 200 and isinstance(sim0, dict) and sim0["fleet_ready"] is False
    assert sim0["summary"]["arr_total_usd"] == 0.0
    passed += 1

    # Zero-margin boundary -> 200, fleet_ready MUST be False
    st, sim_gm0 = _http_req(
        base_url,
        "POST",
        "/api/fleet/simulate-arr",
        body={"pro_customers_per_product": 5, "ent_customers_per_product": 1, "gross_margin_pct": 0.0},
        headers=auth,
    )
    assert st == 200 and isinstance(sim_gm0, dict) and sim_gm0["fleet_ready"] is False
    assert sim_gm0["summary"]["gross_profit_arr_usd"] == 0.0
    passed += 1

    # Unknown route -> 404
    st, nf = _http_req(base_url, "GET", "/api/fleet/does-not-exist", headers=auth)
    assert st == 404 and isinstance(nf, dict) and nf["ok"] is False
    passed += 1

    # Adversarial / Malformed / Non-dict / NaN / Infinity / Bool / Negative / OOB tests (ALL must be 400, 0 HTTP 500s)
    bad_raw_payloads = [
        b"{not valid json",
        b"[]",
        b"[1, 2, 3]",
        b'"just a string"',
        b"12345",
        b"true",
        b"null",
        b'{"pro_customers_per_product": NaN}',
        b'{"gross_margin_pct": NaN}',
        b'{"gross_margin_pct": Infinity}',
        b'{"arr_multiple": -Infinity}',
        b'{"arr_multiple": Infinity}',
    ]
    for raw in bad_raw_payloads:
        st, resp = _http_req(base_url, "POST", "/api/fleet/simulate-arr", raw_bytes=raw, headers=auth)
        assert st == 400, f"Expected 400 for raw={raw!r}, got {st}: {resp}"
        passed += 1

    # Non-dict JSON on /api/auth/token must also return 400, never 500
    for raw in [b"[]", b'"str"', b"42", b"null"]:
        st, resp = _http_req(base_url, "POST", "/api/auth/token", raw_bytes=raw)
        assert st == 400, f"Expected 400 on /api/auth/token for raw={raw!r}, got {st}: {resp}"
        passed += 1

    bad_dict_payloads = [
        {"pro_customers_per_product": True},
        {"pro_customers_per_product": False},
        {"ent_customers_per_product": True},
        {"gross_margin_pct": True},
        {"arr_multiple": False},
        {"pro_customers_per_product": -1},
        {"ent_customers_per_product": -10},
        {"pro_customers_per_product": 2.5},
        {"pro_customers_per_product": 1_000_000},
        {"pro_customers_per_product": "abc"},
        {"pro_customers_per_product": ""},
        {"pro_customers_per_product": None},
        {"gross_margin_pct": -0.1},
        {"gross_margin_pct": 100.1},
        {"gross_margin_pct": "NaN"},
        {"gross_margin_pct": "Infinity"},
        {"arr_multiple": 0.0},
        {"arr_multiple": -5.0},
        {"arr_multiple": 150.0},
        {"arr_multiple": "inf"},
        {"arr_multiple": None},
    ]
    for payload in bad_dict_payloads:
        st, resp = _http_req(base_url, "POST", "/api/fleet/simulate-arr", body=payload, headers=auth)
        assert st == 400, f"Expected 400 for payload={payload!r}, got {st}: {resp}"
        passed += 1

    return passed


# =============================================================================
# 2. PROPERTY-BASED FUZZING (80+ DETERMINISTIC SEEDED CASES)
# =============================================================================
def run_property_based_tests(base_url: str) -> int:
    rng = random.Random(20260401)
    token = _get_token(base_url, tenant="prop_tenant")
    auth = {"Authorization": f"Bearer {token}"}
    cases = 0

    # 45 valid randomized cases
    for _ in range(45):
        pro = rng.randint(0, 500)
        ent = rng.randint(0, 200)
        gm = round(rng.uniform(0.0, 100.0), 3)
        mult = round(rng.uniform(0.1, 50.0), 3)
        payload = {
            "pro_customers_per_product": pro,
            "ent_customers_per_product": ent,
            "gross_margin_pct": gm,
            "arr_multiple": mult,
        }
        res = fleet_srv.simulate_fleet_arr(payload)
        s = res["summary"]
        assert math.isfinite(s["mrr_total_usd"]) and s["mrr_total_usd"] >= 0.0
        assert math.isfinite(s["arr_total_usd"]) and s["arr_total_usd"] == round(s["mrr_total_usd"] * 12.0, 2)
        assert math.isfinite(s["gross_profit_arr_usd"]) and 0.0 <= s["gross_profit_arr_usd"] <= s["arr_total_usd"] + 0.01
        assert math.isfinite(s["implied_valuation_usd"]) and s["implied_valuation_usd"] >= 0.0
        if (pro == 0 and ent == 0) or gm == 0.0:
            assert res["fleet_ready"] is False
        else:
            assert res["fleet_ready"] is True

        # Also verify via live HTTP on a subset
        if cases % 3 == 0:
            st, http_res = _http_req(base_url, "POST", "/api/fleet/simulate-arr", body=payload, headers=auth)
            assert st == 200 and isinstance(http_res, dict) and http_res["summary"]["arr_total_usd"] == s["arr_total_usd"]
        cases += 1

    # 35 invalid/adversarial randomized cases (must NEVER fail open, 0 HTTP 500s)
    invalid_generators = [
        lambda r: {"pro_customers_per_product": -r.randint(1, 1000)},
        lambda r: {"ent_customers_per_product": -r.randint(1, 1000)},
        lambda r: {"gross_margin_pct": -r.uniform(0.01, 500.0)},
        lambda r: {"gross_margin_pct": r.uniform(100.01, 999.0)},
        lambda r: {"arr_multiple": -r.uniform(0.01, 100.0)},
        lambda r: {"arr_multiple": r.uniform(100.01, 999.0)},
        lambda r: {"pro_customers_per_product": r.choice([True, False])},
        lambda r: {"gross_margin_pct": r.choice([float("nan"), float("inf"), float("-inf")])},
        lambda r: {"arr_multiple": r.choice([float("nan"), float("inf"), float("-inf")])},
        lambda r: {"pro_customers_per_product": r.uniform(0.1, 9.9)},
        lambda r: {"ent_customers_per_product": r.choice(["bad", "", None, [], {}])},
    ]
    for i in range(35):
        payload = invalid_generators[i % len(invalid_generators)](rng)
        failed_closed = False
        try:
            fleet_srv.simulate_fleet_arr(payload)
        except ValueError:
            failed_closed = True
        assert failed_closed, f"Property invariant violated: invalid payload failed open: {payload!r}"

        # Send over HTTP (note: raw json.dumps for nan/inf sends NaN/Infinity tokens which handler rejects with 400)
        raw = json.dumps(payload, allow_nan=True).encode("utf-8")
        st, _ = _http_req(base_url, "POST", "/api/fleet/simulate-arr", raw_bytes=raw, headers=auth)
        assert st == 400, f"Expected HTTP 400 (never 500/200) for {payload!r}, got {st}"
        cases += 1

    return cases


# =============================================================================
# 3. MUTATION TESTING (6 TARGETED MUTANTS, MUST KILL 100%)
# =============================================================================
def _oracle_checks(eval_fn: Any) -> None:
    """Domain safety & contract oracle that must pass on the real evaluator and fail on every mutant."""
    # 1. Valid baseline passes
    ok = eval_fn({"pro_customers_per_product": 8, "ent_customers_per_product": 2, "gross_margin_pct": 84.0, "arr_multiple": 10.0})
    assert ok["fleet_ready"] is True and ok["summary"]["arr_total_usd"] > 0

    # 2. Small catalog (< 40 products) must NOT be fleet_ready
    small = eval_fn({"pro_customers_per_product": 8, "ent_customers_per_product": 2}, catalog=fleet_srv.FLEET_CATALOG[:5])
    assert small["fleet_ready"] is False, "Small catalog wrongly passed fleet_ready"

    # 3. Zero paying accounts must NOT be fleet_ready
    zero = eval_fn({"pro_customers_per_product": 0, "ent_customers_per_product": 0})
    assert zero["fleet_ready"] is False, "Zero ARR wrongly passed fleet_ready"

    # 4. NaN / Inf must raise ValueError
    for bad_f in [float("nan"), float("inf"), float("-inf")]:
        try:
            eval_fn({"gross_margin_pct": bad_f})
            raise AssertionError(f"NaN/Inf gross_margin_pct={bad_f} failed open")
        except ValueError:
            pass

    # 5. Negative accounts must raise ValueError (not clamp to 0)
    try:
        eval_fn({"pro_customers_per_product": -5})
        raise AssertionError("Negative accounts failed open")
    except ValueError:
        pass

    # 6. Boolean inputs must raise ValueError
    try:
        eval_fn({"pro_customers_per_product": True})
        raise AssertionError("Boolean accounts failed open")
    except ValueError:
        pass

    # 7. Gross margin > 100% must raise ValueError
    try:
        eval_fn({"gross_margin_pct": 120.0})
        raise AssertionError("Gross margin > 100% failed open")
    except ValueError:
        pass


def run_mutation_tests() -> Tuple[int, int]:
    # Verify real implementation passes oracle
    _oracle_checks(fleet_srv.simulate_fleet_arr)

    def m1_lower_fleet_threshold(payload: Any, catalog: Any = None) -> Dict[str, Any]:
        orig = fleet_srv.MIN_FLEET_READY_COUNT
        fleet_srv.MIN_FLEET_READY_COUNT = 1
        try:
            return fleet_srv.simulate_fleet_arr(payload, catalog=catalog)
        finally:
            fleet_srv.MIN_FLEET_READY_COUNT = orig

    def m2_negate_zero_arr_gate(payload: Any, catalog: Any = None) -> Dict[str, Any]:
        res = fleet_srv.simulate_fleet_arr(payload, catalog=catalog)
        res["fleet_ready"] = True  # Mutant: fail-open readiness gate
        return res

    def m3_clamp_nan_margin(payload: Any, catalog: Any = None) -> Dict[str, Any]:
        p = dict(payload) if isinstance(payload, dict) else payload
        if isinstance(p, dict) and isinstance(p.get("gross_margin_pct"), float) and not math.isfinite(p["gross_margin_pct"]):
            p["gross_margin_pct"] = 84.0
        return fleet_srv.simulate_fleet_arr(p, catalog=catalog)

    def m4_clamp_negative_accounts(payload: Any, catalog: Any = None) -> Dict[str, Any]:
        p = dict(payload) if isinstance(payload, dict) else payload
        if isinstance(p, dict) and isinstance(p.get("pro_customers_per_product"), int) and not isinstance(p.get("pro_customers_per_product"), bool) and p["pro_customers_per_product"] < 0:
            p["pro_customers_per_product"] = 0
        return fleet_srv.simulate_fleet_arr(p, catalog=catalog)

    def m5_allow_bool_coercion(payload: Any, catalog: Any = None) -> Dict[str, Any]:
        p = dict(payload) if isinstance(payload, dict) else payload
        if isinstance(p, dict) and isinstance(p.get("pro_customers_per_product"), bool):
            p["pro_customers_per_product"] = int(p["pro_customers_per_product"])
        return fleet_srv.simulate_fleet_arr(p, catalog=catalog)

    def m6_raise_margin_cap(payload: Any, catalog: Any = None) -> Dict[str, Any]:
        orig = fleet_srv.MAX_GROSS_MARGIN_PCT
        fleet_srv.MAX_GROSS_MARGIN_PCT = 200.0
        try:
            return fleet_srv.simulate_fleet_arr(payload, catalog=catalog)
        finally:
            fleet_srv.MAX_GROSS_MARGIN_PCT = orig

    mutants = [
        ("M1_fleet_threshold_bypass", m1_lower_fleet_threshold),
        ("M2_zero_arr_gate_fail_open", m2_negate_zero_arr_gate),
        ("M3_nan_margin_clamping", m3_clamp_nan_margin),
        ("M4_negative_accounts_clamping", m4_clamp_negative_accounts),
        ("M5_bool_coercion_bypass", m5_allow_bool_coercion),
        ("M6_margin_upper_bound_bypass", m6_raise_margin_cap),
    ]

    killed = 0
    for name, fn in mutants:
        try:
            _oracle_checks(fn)
            raise AssertionError(f"Mutant SURVIVED: {name}")
        except AssertionError as exc:
            if f"Mutant SURVIVED: {name}" in str(exc):
                raise
            killed += 1

    assert killed == len(mutants)
    return killed, len(mutants)


# =============================================================================
# 4. LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# =============================================================================
def run_load_tests(base_url: str, total_requests: int = 60, max_workers: int = 20) -> Dict[str, float]:
    token = _get_token(base_url, tenant="load_tenant")
    auth = {"Authorization": f"Bearer {token}"}

    def _worker(idx: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        if idx % 3 == 0:
            st, _ = _http_req(
                base_url,
                "POST",
                "/api/fleet/simulate-arr",
                body={
                    "pro_customers_per_product": 4 + (idx % 10),
                    "ent_customers_per_product": 1 + (idx % 4),
                    "gross_margin_pct": 84.0,
                    "arr_multiple": 10.0,
                },
                headers=auth,
            )
        elif idx % 3 == 1:
            st, _ = _http_req(base_url, "GET", "/api/fleet/catalog", headers=auth)
        else:
            st, _ = _http_req(base_url, "GET", "/api/healthz")
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return st, dt_ms

    latencies: List[float] = []
    errors = 0
    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(_worker, i) for i in range(total_requests)]
        for f in as_completed(futs):
            st, dt_ms = f.result()
            latencies.append(dt_ms)
            if st != 200:
                errors += 1
    total_s = max(0.001, time.perf_counter() - t_start)

    latencies.sort()
    p50 = statistics.median(latencies)
    p95 = latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)]
    rps = total_requests / total_s
    assert errors == 0, f"Load test had {errors}/{total_requests} failed requests"
    return {"requests": total_requests, "errors": errors, "p50_ms": p50, "p95_ms": p95, "rps": rps}


# =============================================================================
# 5 & 6. FRONTEND E2E + UX/HCI PLAYWRIGHT TESTS (DESKTOP 1440px + MOBILE 390px)
# =============================================================================
def run_playwright_hci_tests(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    results: Dict[str, Any] = {}
    viewports = [
        ("desktop", {"width": 1440, "height": 900}),
        ("mobile", {"width": 390, "height": 844}),
    ]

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

                page.goto(base_url, wait_until="networkidle")
                page.wait_for_function("document.getElementById('k-arr').textContent.startsWith('$')", timeout=10000)

                # Initial overflow check
                overflow_initial = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_initial <= 2, f"[{label}] Initial horizontal overflow: {overflow_initial}px"

                # Semantic landmark & heading hierarchy checks
                a11y = page.evaluate(
                    """() => {
                        const mains = document.querySelectorAll('main').length;
                        const h1s = document.querySelectorAll('h1').length;
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName.slice(1), 10));
                        let skipped = false;
                        for (let i = 1; i < headings.length; i++) {
                            if (headings[i] > headings[i - 1] + 1) skipped = true;
                        }
                        const svg = document.getElementById('fh-svg');
                        const svgAria = svg ? (svg.getAttribute('aria-label') || '') : '';
                        const nav = document.querySelector('nav.sd-nav');
                        const navAria = nav ? (nav.getAttribute('aria-label') || '') : '';
                        const inputsWithoutLabel = ['pro', 'ent', 'gm', 'mult'].filter(id => !document.querySelector(`label[for="${id}"]`));
                        const primaryBtns = Array.from(document.querySelectorAll('.btn, .sd-btn, .sd-chip, .pill'));
                        const smallBtns = primaryBtns
                            .filter(el => el.offsetParent !== null)
                            .map(el => ({ text: el.textContent.trim().slice(0, 30), h: Math.round(el.getBoundingClientRect().height) }))
                            .filter(b => b.h < 36);
                        return { mains, h1s, skipped, headingCount: headings.length, svgAria, navAria, inputsWithoutLabel, smallBtns };
                    }"""
                )
                assert a11y["mains"] == 1, f"[{label}] Expected 1 <main>, got {a11y['mains']}"
                assert a11y["h1s"] == 1, f"[{label}] Expected 1 <h1>, got {a11y['h1s']}"
                assert not a11y["skipped"], f"[{label}] Skipped heading level detected!"
                assert len(a11y["svgAria"]) > 5, f"[{label}] Missing aria-label on #fh-svg"
                assert len(a11y["navAria"]) > 3, f"[{label}] Missing aria-label on nav"
                assert len(a11y["inputsWithoutLabel"]) == 0, f"[{label}] Unlabeled inputs: {a11y['inputsWithoutLabel']}"
                assert len(a11y["smallBtns"]) == 0, f"[{label}] Buttons below 36px height: {a11y['smallBtns']}"

                # Interactive workflow 1: Portfolio ARR Simulator (valid update + invalid rejection)
                initial_arr = page.locator("#k-arr").inner_text()
                page.fill("#pro", "12")
                page.fill("#ent", "4")
                page.click("#btn-run-sim")
                page.wait_for_function(
                    "(prev) => document.getElementById('k-arr').textContent !== prev",
                    arg=initial_arr,
                    timeout=5000,
                )
                updated_arr = page.locator("#k-arr").inner_text()
                assert updated_arr != initial_arr and updated_arr.startswith("$")

                # Invalid negative input -> displays #sim-error alert (fail-closed UI)
                page.fill("#pro", "-5")
                page.click("#btn-run-sim")
                page.wait_for_selector("#sim-error", state="visible", timeout=5000)
                assert "Simulation rejected" in page.locator("#sim-error").inner_text()

                # Restore valid input & clear error
                page.fill("#pro", "8")
                page.fill("#ent", "2")
                page.click("#btn-run-sim")
                page.wait_for_function("document.getElementById('sim-error').style.display === 'none'", timeout=5000)

                # Interactive workflow 2: Category filter pills
                total_cards = page.locator("#fleet .pcard").count()
                assert total_cards == 40, f"[{label}] Expected 40 fleet cards, got {total_cards}"
                second_pill = page.locator("#pills .pill").nth(1)
                second_pill.click()
                filtered_cards = page.locator("#fleet .pcard").count()
                assert 0 < filtered_cards < 40, f"[{label}] Category filter failed: {filtered_cards}"
                assert second_pill.get_attribute("aria-pressed") == "true"
                page.locator("#pills .pill").first.click()
                assert page.locator("#fleet .pcard").count() == 40

                # Interactive workflow 3: Ops Audit & post-audit overflow check
                page.click("#btn-ops-audit")
                page.wait_for_selector("#audit-banner", state="visible", timeout=10000)
                audit_text = page.locator("#audit-banner").inner_text()
                assert "OPS AUDIT:" in audit_text and "SHA-256" in audit_text
                overflow_post_audit = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_post_audit <= 2, f"[{label}] Overflow after Ops Audit banner: {overflow_post_audit}px"

                # Interactive workflow 4: Download ARR JSON
                with page.expect_download() as dl_info:
                    page.click("#btn-download-arr")
                dl = dl_info.value
                assert dl.suggested_filename == "fleet-hub-arr-simulation.json"

                # Interactive workflow 5: Net-Burn Coverage SVG Simulator presets & slider
                page.click("#fh-ex-fail")
                assert "BURN DEFICIT" in page.locator("#fh-pill").inner_text()
                svg_fail = page.locator("#fh-svg").inner_html()
                assert "var(--hold)" in svg_fail

                page.click("#fh-ex-safe")
                assert "SELF-SUSTAINING" in page.locator("#fh-pill").inner_text()
                svg_safe = page.locator("#fh-svg").inner_html()
                assert svg_safe != svg_fail

                page.locator("#fh-ac").fill("10")
                page.locator("#fh-ac").dispatch_event("input")
                assert "10 accounts" in page.locator("#fh-ac-lbl").inner_text()

                # Interactive workflow 6: Theme toggle, jargon toggle, print button
                theme_before = page.evaluate("document.documentElement.getAttribute('data-theme')")
                page.click("[data-sd-theme-toggle]")
                theme_after = page.evaluate("document.documentElement.getAttribute('data-theme')")
                assert theme_after != theme_before
                page.click("[data-sd-theme-toggle]")
                assert page.evaluate("document.documentElement.getAttribute('data-theme')") == theme_before

                h1_before = page.locator("h1").inner_text()
                page.click("[data-sd-jargon]")
                h1_after = page.locator("h1").inner_text()
                assert h1_after != h1_before
                page.click("[data-sd-jargon]")

                page.evaluate("window.__printed = false; window.print = () => { window.__printed = true; };")
                page.click("[data-sd-print]")
                assert page.evaluate("window.__printed === true")

                # Interactive workflow 7: Keyboard Tab focusability
                page.keyboard.press("Tab")
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT"), f"[{label}] Keyboard Tab did not focus interactive element: {focused_tag}"

                assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{label}] Page errors: {page_errors}"

                results[label] = {
                    "overflow_px": max(overflow_initial, overflow_post_audit),
                    "headings": a11y["headingCount"],
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                }
                context.close()
        finally:
            browser.close()

    return results


def main() -> int:
    print("=== fleet-hub 6-Dimension QA, Security, Mutation, Concurrency & HCI Suite ===")
    with EphemeralFleetServer() as server:
        print(f"[Server] Ephemeral fleet-hub live on {server.base_url} (queue={server.srv.request_queue_size})")

        # 1. Backend API & Contract
        n_backend = run_backend_contract_tests(server.base_url, server.srv)
        print(f"[1/6 PASS] Backend API & Contract Tests: {n_backend} assertions passed (0 HTTP 500s)")

        # 2. Property-Based Fuzzing
        n_prop = run_property_based_tests(server.base_url)
        print(f"[2/6 PASS] Property-Based Seeded Fuzzing: {n_prop} cases passed (0 fail-open, 0 HTTP 500s)")

        # 3. Mutation Testing
        killed, total_m = run_mutation_tests()
        pct = (killed / total_m) * 100.0
        print(f"[3/6 PASS] Mutation Testing: {killed}/{total_m} mutants killed ({pct:.1f}%)")

        # 4. Load & Concurrency Testing
        load = run_load_tests(server.base_url, total_requests=60, max_workers=20)
        print(
            f"[4/6 PASS] Load & Concurrency (60 reqs, 20 workers): "
            f"errors={load['errors']}, p50={load['p50_ms']:.1f}ms, p95={load['p95_ms']:.1f}ms, throughput={load['rps']:.1f} req/s"
        )

        # 5 & 6. Playwright E2E + UX/HCI (Desktop 1440px + Mobile 390px)
        hci = run_playwright_hci_tests(server.base_url)
        print(
            f"[5-6/6 PASS] Playwright E2E + UX/HCI: "
            f"desktop(1440x900) overflow={hci['desktop']['overflow_px']}px errors=0 | "
            f"mobile(390x844) overflow={hci['mobile']['overflow_px']}px errors=0"
        )

    print("=== ALL 6 DIMENSIONS PASSED 100% ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
