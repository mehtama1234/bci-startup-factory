"""Full 6-Dimension QA, Security, Load & HCI Test Suite for NeuroScale Bench (Product #29).

Dimensions covered:
  1. Backend API & Contract Tests (all GET/POST/DELETE endpoints + malformed/boundary/NaN/Inf/bool/negative)
  2. Property-Based Testing (80 deterministic seeded fuzz cases checking fail-closed invariants)
  3. Mutation Testing (6 targeted gate/threshold/negation/NaN/bool/repair-fail-open mutants; 100% kill target)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor; 0% error rate, p50/p95 + req/s)
  5. Frontend E2E Playwright Testing (Desktop 1440x900 + Mobile 390x844; live workflows, simulator, theme, print)
  6. UX/HCI & Accessibility Audit (0 console/page errors, 0 horizontal overflow, landmarks, headings, ARIA, tap targets >= 36px, Tab focus)

Run directly:
    python tests/products/test_neuroscale-bench_full_suite.py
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

SERVER_PATH = FACTORY_ROOT / "products" / "neuroscale-bench" / "server.py"
_spec = importlib.util.spec_from_file_location("neuroscale_bench_server", SERVER_PATH)
assert _spec and _spec.loader
ns_server = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ns_server)

NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_request(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Any, Dict[str, str]]:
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
        with NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
            raw = resp.read()
            ctype = resp.headers.get("Content-Type", "")
            parsed = json.loads(raw.decode("utf-8")) if "application/json" in ctype else raw.decode("utf-8", errors="replace")
            return resp.status, parsed, dict(resp.headers.items())
    except urllib.error.HTTPError as err:
        raw = err.read()
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except Exception:
            parsed = raw.decode("utf-8", errors="replace")
        return err.code, parsed, dict(err.headers.items())


def start_ephemeral_server(data_dir: Path) -> Tuple[Any, str, threading.Thread]:
    srv = ns_server.build_server(host="127.0.0.1", port=0, data_dir=data_dir)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}", t


def get_demo_token(base_url: str, tenant_id: str = "ns_test_tenant") -> str:
    st, data, _ = http_request(
        base_url,
        "POST",
        "/api/auth/token",
        body={"tenant_id": tenant_id, "actor": "qa@neuroscale.test", "role": "founder"},
    )
    assert st == 201 and data.get("ok") and data.get("token"), f"token failed: {st} {data}"
    return str(data["token"])


def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    # 1. GET UI & health & pricing
    for p in ("/", "/app"):
        st, html, _ = http_request(base_url, "GET", p)
        assert st == 200 and "NeuroScale" in html, f"GET {p} failed: {st}"
        checks += 1

    st, health, _ = http_request(base_url, "GET", "/api/healthz")
    assert st == 200 and health.get("status") == "ok" and health.get("product") == "neuroscale-bench"
    checks += 1

    st, pricing, _ = http_request(base_url, "GET", "/api/pricing")
    assert st == 200 and pricing.get("ok") and len(pricing.get("tiers", [])) == 2
    checks += 1

    # 2. Auth register + login + token
    st, reg, _ = http_request(
        base_url,
        "POST",
        "/api/auth/register",
        body={"email": "eng@neuroscale.test", "password": "StrongPassword123!", "tenant_id": "t_reg"},
    )
    assert st == 201 and reg.get("ok") and reg.get("token")
    checks += 1

    st, login, _ = http_request(
        base_url,
        "POST",
        "/api/auth/login",
        body={"email": "eng@neuroscale.test", "password": "StrongPassword123!"},
    )
    assert st == 200 and login.get("ok") and login.get("token")
    checks += 1

    st, bad_login, _ = http_request(
        base_url,
        "POST",
        "/api/auth/login",
        body={"email": "eng@neuroscale.test", "password": "wrong"},
    )
    assert st == 401
    checks += 1

    # 3. Unauthorized access rejected
    st, unauth, _ = http_request(base_url, "POST", "/api/scale/codesign", body={})
    assert st == 401
    checks += 1

    tok = get_demo_token(base_url)
    auth = {"Authorization": f"Bearer {tok}"}

    # 4. Safe default design -> scale_ready True
    st, ok_res, _ = http_request(
        base_url,
        "POST",
        "/api/scale/codesign",
        headers=auth,
        body={
            "species": "ovine_sheep",
            "glp_duration_days": 180,
            "modality": "intracortical",
            "channel_count": 1024,
            "asic_power_mw": 12.0,
            "compression_ratio": 120.0,
            "asp_usd": 32000.0,
        },
    )
    assert st == 200 and ok_res["ok"] is True and ok_res["scale_ready"] is True
    assert ok_res["translation"]["passed"] is True
    assert ok_res["coupled_codesign"]["all_passed"] is True
    assert ok_res["project_id"] and len(ok_res["receipt_sha256"]) == 64
    checks += 1

    # 5. Short GLP duration (60 days < 90) -> scale_ready False
    st, short_glp, _ = http_request(
        base_url,
        "POST",
        "/api/scale/codesign",
        headers=auth,
        body={"species": "porcine_pig", "glp_duration_days": 60, "modality": "intracortical", "channel_count": 1024, "asic_power_mw": 12.0, "compression_ratio": 120.0, "asp_usd": 32000.0},
    )
    assert st == 200 and short_glp["scale_ready"] is False and short_glp["translation"]["passed"] is False
    checks += 1

    # 6. High power / thermal & wireless & margin fail -> scale_ready MUST be False even when repair clears all gates
    st, fail_res, _ = http_request(
        base_url,
        "POST",
        "/api/scale/codesign",
        headers=auth,
        body={"species": "nhp_macaque", "glp_duration_days": 180, "modality": "intracortical", "channel_count": 4096, "asic_power_mw": 220.0, "compression_ratio": 50.0, "asp_usd": 5000.0},
    )
    assert st == 200 and fail_res["scale_ready"] is False
    assert fail_res["coupled_codesign"]["all_passed"] is False
    assert fail_res["coupled_codesign"]["domains"]["bioheat"]["passed"] is False
    assert fail_res["coupled_codesign"]["domains"]["wireless_link"]["passed"] is False
    assert fail_res["coupled_codesign"]["domains"]["economics"]["passed"] is False
    assert fail_res["coupled_codesign"]["autonomous_repair"] is not None
    checks += 1

    # 7. ECoG modality works
    st, ecog_res, _ = http_request(
        base_url,
        "POST",
        "/api/scale/codesign",
        headers=auth,
        body={"species": "ovine_sheep", "glp_duration_days": 120, "modality": "ecog", "channel_count": 256, "asic_power_mw": 10.0, "compression_ratio": 10.0, "asp_usd": 30000.0},
    )
    assert st == 200 and ecog_res["ok"] is True
    checks += 1

    # 8. Enterprise endpoints: usage, runs history, keys CRUD, billing checkout/webhook, 404
    st, usage, _ = http_request(base_url, "GET", "/api/usage", headers=auth)
    assert st == 200 and usage["ok"] is True
    checks += 1

    st, hist, _ = http_request(base_url, "GET", "/api/runs/history", headers=auth)
    assert st == 200 and hist["ok"] is True and hist["count"] >= 4
    checks += 1

    st, key_res, _ = http_request(base_url, "POST", "/api/keys", headers=auth, body={"label": "CI Key"})
    assert st == 201 and key_res["ok"] is True
    key_id = key_res["key"]["key_id"]
    st, keys_list, _ = http_request(base_url, "GET", "/api/keys", headers=auth)
    assert st == 200 and any(k["key_id"] == key_id for k in keys_list["keys"])
    st, del_res, _ = http_request(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth)
    assert st == 200 and del_res["revoked"] is True
    checks += 3

    st, co_res, _ = http_request(base_url, "POST", "/api/billing/checkout", body={"plan_id": "scale_pro", "email": "buyer@test.io"})
    assert st == 201 and co_res["ok"] is True
    checks += 1

    wh_payload = json.dumps({"type": "checkout.session.completed"}).encode("utf-8")
    st, wh_bad, _ = http_request(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad"})
    assert st == 400
    sig = hmac.new(b"whsec_dev_neuroscale-bench", wh_payload, hashlib.sha256).hexdigest()
    st, wh_ok, _ = http_request(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": sig})
    assert st == 200 and wh_ok["received"] is True
    checks += 2

    st, not_found, _ = http_request(base_url, "GET", "/api/does-not-exist", headers=auth)
    assert st == 404
    checks += 1

    # 9. Malformed JSON & non-dict JSON & NaN/Inf/bool/negative/empty boundary checks (0 HTTP 500s)
    raw_bad_payloads = [
        b"{not valid json",
        b"[]",
        b"[1, 2, 3]",
        b'"just a string"',
        b"42",
        b"true",
        b"null",
        b'{"asic_power_mw": NaN}',
        b'{"asic_power_mw": Infinity}',
        b'{"asic_power_mw": -Infinity}',
        b'{"glp_duration_days": NaN}',
    ]
    for raw in raw_bad_payloads:
        st, resp, _ = http_request(base_url, "POST", "/api/scale/codesign", raw_bytes=raw, headers=auth)
        assert st == 400, f"Expected 400 for raw {raw!r}, got {st}: {resp}"
        st2, resp2, _ = http_request(base_url, "POST", "/api/auth/token", raw_bytes=raw)
        assert st2 == 400, f"Expected 400 on /api/auth/token for raw {raw!r}, got {st2}: {resp2}"
        checks += 2

    invalid_bodies = [
        {"glp_duration_days": True},
        {"glp_duration_days": False},
        {"glp_duration_days": 0},
        {"glp_duration_days": -30},
        {"glp_duration_days": 90.5},
        {"glp_duration_days": "NaN"},
        {"glp_duration_days": "Infinity"},
        {"glp_duration_days": ""},
        {"glp_duration_days": "abc"},
        {"glp_duration_days": 999999},
        {"channel_count": True},
        {"channel_count": 0},
        {"channel_count": -64},
        {"channel_count": 1024.5},
        {"channel_count": 10_000_000},
        {"asic_power_mw": True},
        {"asic_power_mw": False},
        {"asic_power_mw": 0},
        {"asic_power_mw": -12.0},
        {"asic_power_mw": "NaN"},
        {"asic_power_mw": "Infinity"},
        {"asic_power_mw": "-Infinity"},
        {"asic_power_mw": 999999.0},
        {"compression_ratio": 0},
        {"compression_ratio": -50},
        {"compression_ratio": True},
        {"compression_ratio": "inf"},
        {"asp_usd": 0},
        {"asp_usd": -1000},
        {"asp_usd": False},
        {"asp_usd": "nan"},
        {"species": ""},
        {"species": "mouse"},
        {"species": 123},
        {"modality": ""},
        {"modality": "unknown_probe"},
        {"modality": None},
    ]
    for payload in invalid_bodies:
        st, resp, _ = http_request(base_url, "POST", "/api/scale/codesign", headers=auth, body=payload)
        assert st == 400 and resp.get("ok") is False, f"Expected 400 for {payload!r}, got {st}: {resp}"
        checks += 1

    return {"passed": True, "checks": checks}


def run_property_based_tests(base_url: str, num_cases: int = 80) -> Dict[str, Any]:
    rng = random.Random(20260417)
    tok = get_demo_token(base_url, tenant_id="ns_prop_tenant")
    auth = {"Authorization": f"Bearer {tok}"}

    valid_cases = 0
    invalid_cases = 0
    server_500s = 0

    for i in range(num_cases):
        if i % 4 == 0:
            # Generate adversarial invalid input
            bad_choice = rng.choice([
                {"glp_duration_days": rng.choice([-100, -1, 0, True, False, "NaN", "inf", 45.5])},
                {"channel_count": rng.choice([-512, 0, True, "abc", 128.25])},
                {"asic_power_mw": rng.choice([-25.0, 0.0, False, "NaN", "Infinity", "-Infinity"])},
                {"compression_ratio": rng.choice([-10.0, 0.0, True, "nan"])},
                {"asp_usd": rng.choice([-5000, 0, False, "inf"])},
                {"species": rng.choice(["", "rat", 42, None])},
                {"modality": rng.choice(["", "endovascular", 99, None])},
            ])
            st, resp, _ = http_request(base_url, "POST", "/api/scale/codesign", headers=auth, body=bad_choice)
            if st >= 500:
                server_500s += 1
            assert st == 400, f"Property invalid case {i} ({bad_choice}) failed open with {st}: {resp}"
            invalid_cases += 1
        else:
            # Generate randomized valid-domain input across safe and unsafe regimes
            sp = rng.choice(ns_server.ALLOWED_SPECIES)
            mod = rng.choice(ns_server.ALLOWED_MODALITIES)
            days = rng.choice([1, 30, 60, 89, 90, 91, 180, 365, rng.randint(1, 2000)])
            ch = rng.choice([1, 64, 512, 1024, 4096, rng.randint(1, 10000)])
            pw = round(rng.uniform(0.1, 300.0), 2)
            cr = round(rng.uniform(1.0, 500.0), 2)
            asp = round(rng.uniform(500.0, 120000.0), 2)
            payload = {
                "species": sp,
                "modality": mod,
                "glp_duration_days": days,
                "channel_count": ch,
                "asic_power_mw": pw,
                "compression_ratio": cr,
                "asp_usd": asp,
            }
            st, resp, _ = http_request(base_url, "POST", "/api/scale/codesign", headers=auth, body=payload)
            if st >= 500:
                server_500s += 1
            assert st == 200 and resp.get("ok") is True, f"Property valid case {i} failed: {st} {resp}"

            t = resp["translation"]
            c = resp["coupled_codesign"]
            dom = c["domains"]

            # Finite output invariant
            for v in (
                t["human_to_animal_skull_ratio"],
                t["human_to_animal_csf_ratio"],
                dom["bioheat"]["delta_t_c"],
                dom["mems_yield"]["yield_pct"],
                dom["wireless_link"]["compressed_mbps"],
                dom["clinical_ide"]["sae_free_12m_pct"],
                dom["economics"]["gross_margin_pct"],
                dom["economics"]["unit_cogs_usd"],
            ):
                assert isinstance(v, (int, float)) and math.isfinite(v), f"Non-finite output {v} in case {i}"

            # Fail-closed domain gate invariants
            if days < 90:
                assert t["passed"] is False and resp["scale_ready"] is False, f"Short GLP {days}d failed open!"
            if dom["bioheat"]["delta_t_c"] > 2.0:
                assert dom["bioheat"]["passed"] is False and c["all_passed"] is False and resp["scale_ready"] is False
            if dom["wireless_link"]["compressed_mbps"] > 4.0:
                assert dom["wireless_link"]["passed"] is False and c["all_passed"] is False and resp["scale_ready"] is False
            if dom["economics"]["gross_margin_pct"] < 65.0:
                assert dom["economics"]["passed"] is False and c["all_passed"] is False and resp["scale_ready"] is False
            if dom["mems_yield"]["yield_pct"] < 55.0:
                assert dom["mems_yield"]["passed"] is False and c["all_passed"] is False and resp["scale_ready"] is False
            if dom["clinical_ide"]["sae_free_12m_pct"] < 85.0:
                assert dom["clinical_ide"]["passed"] is False and c["all_passed"] is False and resp["scale_ready"] is False

            assert resp["scale_ready"] == bool(t["passed"] and c["all_passed"])
            valid_cases += 1

    assert server_500s == 0
    return {"passed": True, "total_cases": num_cases, "valid_cases": valid_cases, "invalid_cases": invalid_cases, "server_500s": server_500s}


def _oracle_suite_for_mutations() -> None:
    """Assertion oracle that must pass on the real evaluator and fail on every mutant."""
    safe = {
        "species": "ovine_sheep",
        "glp_duration_days": 180,
        "modality": "intracortical",
        "channel_count": 1024,
        "asic_power_mw": 12.0,
        "compression_ratio": 120.0,
        "asp_usd": 32000.0,
    }
    st, r = ns_server.evaluate_scale_codesign(safe)
    assert st == 200 and r["scale_ready"] is True

    short_glp = dict(safe, glp_duration_days=60)
    st, r = ns_server.evaluate_scale_codesign(short_glp)
    assert st == 200 and r["scale_ready"] is False and r["translation"]["passed"] is False

    hot = dict(safe, asic_power_mw=220.0)
    st, r = ns_server.evaluate_scale_codesign(hot)
    assert st == 200 and r["scale_ready"] is False and r["coupled_codesign"]["all_passed"] is False and r["coupled_codesign"]["domains"]["bioheat"]["passed"] is False

    st, r = ns_server.evaluate_scale_codesign(dict(safe, asic_power_mw=float("nan")))
    assert st == 400

    st, r = ns_server.evaluate_scale_codesign(dict(safe, channel_count=True))
    assert st == 400


def run_mutation_tests() -> Dict[str, Any]:
    # First confirm oracle passes on unmutated code
    _oracle_suite_for_mutations()

    killed = 0
    details: List[Tuple[str, bool]] = []

    # Mutant 1: GLP threshold lowered / bypassed
    orig_trans = ns_server.verify_preclinical_to_fih_translation
    orig_glp_min = ns_server.GLP_MIN_DAYS
    try:
        ns_server.GLP_MIN_DAYS = 30
        ns_server.verify_preclinical_to_fih_translation = lambda species="ovine_sheep", glp_duration_days=180: {
            **orig_trans(species=species, glp_duration_days=glp_duration_days),
            "passed": glp_duration_days >= 30,
        }
        try:
            _oracle_suite_for_mutations()
            details.append(("M1_GLP_MIN_DAYS_LOWERED", False))
        except AssertionError:
            killed += 1
            details.append(("M1_GLP_MIN_DAYS_LOWERED", True))
    finally:
        ns_server.GLP_MIN_DAYS = orig_glp_min
        ns_server.verify_preclinical_to_fih_translation = orig_trans

    # Mutant 2: Bioheat thermal cap raised to 20.0 C
    orig_codesign = ns_server.run_coupled_physics_to_pnl
    orig_max_dt = ns_server.MAX_DELTA_T_C
    try:
        ns_server.MAX_DELTA_T_C = 20.0
        def _mut_codesign(**kw: Any) -> Dict[str, Any]:
            res = orig_codesign(**kw)
            res["domains"]["bioheat"]["passed"] = True
            res["all_passed"] = all(d["passed"] for d in res["domains"].values())
            return res
        ns_server.run_coupled_physics_to_pnl = _mut_codesign
        try:
            _oracle_suite_for_mutations()
            details.append(("M2_BIOHEAT_CAP_BYPASS", False))
        except AssertionError:
            killed += 1
            details.append(("M2_BIOHEAT_CAP_BYPASS", True))
    finally:
        ns_server.MAX_DELTA_T_C = orig_max_dt
        ns_server.run_coupled_physics_to_pnl = orig_codesign

    # Mutant 3: Negation of scale_ready
    orig_eval = ns_server.evaluate_scale_codesign
    try:
        def _mut_negate(body: Any) -> Tuple[int, Dict[str, Any]]:
            st, res = orig_eval(body)
            if st == 200:
                res["scale_ready"] = not res["scale_ready"]
            return st, res
        ns_server.evaluate_scale_codesign = _mut_negate
        try:
            _oracle_suite_for_mutations()
            details.append(("M3_NEGATE_SCALE_READY", False))
        except AssertionError:
            killed += 1
            details.append(("M3_NEGATE_SCALE_READY", True))
    finally:
        ns_server.evaluate_scale_codesign = orig_eval

    # Mutant 4: NaN bypass in float parser
    orig_parse_float = ns_server._parse_strict_float
    try:
        def _mut_nan_float(body: Dict[str, Any], field: str, default: float, min_exclusive: float, max_val: float):
            raw = body.get(field, default)
            if isinstance(raw, float) and math.isnan(raw):
                return 12.0, None  # Fail-open fallback instead of 400
            return orig_parse_float(body, field, default, min_exclusive, max_val)
        ns_server._parse_strict_float = _mut_nan_float
        try:
            _oracle_suite_for_mutations()
            details.append(("M4_NAN_FAIL_OPEN", False))
        except AssertionError:
            killed += 1
            details.append(("M4_NAN_FAIL_OPEN", True))
    finally:
        ns_server._parse_strict_float = orig_parse_float

    # Mutant 5: Bool bypass in int parser
    orig_parse_int = ns_server._parse_strict_int
    try:
        def _mut_bool_int(body: Dict[str, Any], field: str, default: int, min_val: int, max_val: int):
            raw = body.get(field, default)
            if isinstance(raw, bool):
                return int(raw), None
            return orig_parse_int(body, field, default, min_val, max_val)
        ns_server._parse_strict_int = _mut_bool_int
        try:
            _oracle_suite_for_mutations()
            details.append(("M5_BOOL_INT_BYPASS", False))
        except AssertionError:
            killed += 1
            details.append(("M5_BOOL_INT_BYPASS", True))
    finally:
        ns_server._parse_strict_int = orig_parse_int

    # Mutant 6: Restore buggy repair fail-open OR-clause
    try:
        def _mut_repair_fail_open(body: Any) -> Tuple[int, Dict[str, Any]]:
            st, res = orig_eval(body)
            if st == 200:
                rep = res["coupled_codesign"].get("autonomous_repair")
                if rep and rep.get("repair_clears_all_gates") and res["translation"]["passed"]:
                    res["scale_ready"] = True
            return st, res
        ns_server.evaluate_scale_codesign = _mut_repair_fail_open
        try:
            _oracle_suite_for_mutations()
            details.append(("M6_REPAIR_FAIL_OPEN", False))
        except AssertionError:
            killed += 1
            details.append(("M6_REPAIR_FAIL_OPEN", True))
    finally:
        ns_server.evaluate_scale_codesign = orig_eval

    total = len(details)
    kill_pct = round((killed / total) * 100.0, 1)
    assert killed == total, f"Mutation score {killed}/{total} < 100%: {details}"
    return {"passed": True, "killed": killed, "total": total, "kill_pct": kill_pct, "details": details}


def run_load_concurrency_tests(base_url: str, total_requests: int = 60, workers: int = 20) -> Dict[str, Any]:
    tok = get_demo_token(base_url, tenant_id="ns_load_tenant")
    auth = {"Authorization": f"Bearer {tok}"}

    def _one_req(idx: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        if idx % 5 == 0:
            st, _, _ = http_request(base_url, "GET", "/api/healthz")
        else:
            body = {
                "species": "ovine_sheep",
                "glp_duration_days": 180 if idx % 2 == 0 else 60,
                "modality": "intracortical",
                "channel_count": 1024,
                "asic_power_mw": 12.0 if idx % 2 == 0 else 55.0,
                "compression_ratio": 120.0,
                "asp_usd": 32000.0,
            }
            st, _, _ = http_request(base_url, "POST", "/api/scale/codesign", headers=auth, body=body)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return st, dt_ms

    t_start = time.perf_counter()
    latencies: List[float] = []
    errors = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_one_req, i) for i in range(total_requests)]
        for f in as_completed(futs):
            try:
                st, dt_ms = f.result()
                latencies.append(dt_ms)
                if st != 200:
                    errors += 1
            except Exception:
                errors += 1
    elapsed_s = max(time.perf_counter() - t_start, 1e-6)
    latencies.sort()
    p50 = round(statistics.median(latencies), 2) if latencies else 0.0
    p95_idx = min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)
    p95 = round(latencies[p95_idx], 2) if latencies else 0.0
    rps = round(total_requests / elapsed_s, 2)

    assert errors == 0, f"Load test had {errors}/{total_requests} errors"
    return {
        "passed": True,
        "total_requests": total_requests,
        "workers": workers,
        "errors": errors,
        "p50_ms": p50,
        "p95_ms": p95,
        "req_per_s": rps,
    }


def run_playwright_e2e_and_hci_tests(base_url: str) -> Dict[str, Any]:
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
                context = browser.new_context(viewport=vp)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url, wait_until="networkidle")

                # 1. Zero horizontal overflow
                overflow = page.evaluate(
                    "() => ({ scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth })"
                )
                assert overflow["scrollW"] <= overflow["innerW"] + 2, f"{label} horizontal overflow: {overflow}"

                # 2. Landmarks, heading hierarchy, ARIA labels, tap targets >= 36px
                a11y = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                    const h1Count = headings.filter(n => n === 1).length;
                    let skipped = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skipped = true;
                    }
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    const unlabeledSvgs = svgs.filter(s => !s.getAttribute('aria-label') && s.getAttribute('aria-hidden') !== 'true').length;
                    const buttons = Array.from(document.querySelectorAll('button.btn, button.bar-btn, button.knob, .seg button'));
                    const smallButtons = buttons
                        .filter(b => b.offsetParent !== null)
                        .map(b => ({ text: b.textContent.trim().slice(0, 30), h: b.getBoundingClientRect().height }))
                        .filter(b => b.h < 36);
                    return { mains, h1Count, skipped, headings, svgCount: svgs.length, unlabeledSvgs, smallButtons };
                }""")
                assert a11y["mains"] == 1, f"{label} missing <main>: {a11y}"
                assert a11y["h1Count"] == 1 and not a11y["skipped"], f"{label} bad heading hierarchy: {a11y}"
                assert a11y["svgCount"] >= 2 and a11y["unlabeledSvgs"] == 0, f"{label} unlabeled SVGs: {a11y}"
                assert len(a11y["smallButtons"]) == 0, f"{label} buttons < 36px: {a11y['smallButtons']}"

                # 3. Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT", "SELECT"), f"{label} Tab did not focus interactive element: {focused_tag}"

                # 4. Initial state: printBtn disabled, counts Not run
                assert page.locator("#printBtn").is_disabled()
                assert "Not run" in page.locator("#cRuns .fig").inner_text()

                # 5. Live readiness check on default safe example
                page.locator("#runBtn").click()
                page.locator("#resBody .verdict").wait_for(state="visible", timeout=10000)
                assert "Passes all 6" in page.locator("#resBody .verdict").inner_text()
                assert page.locator("#cRuns .fig").inner_text().strip() == "1"
                assert "6 of 6" in page.locator("#cPass .fig").inner_text()
                assert not page.locator("#printBtn").is_disabled()

                # 6. Interactive knob strip highlights linked checks
                page.locator('[data-knob="ch"]').click()
                assert page.locator('[data-knob="ch"]').get_attribute("aria-pressed") == "true"
                assert "Channels" in page.locator("#knobSay").inner_text()
                linked_count = page.locator('#checks li[data-linked="true"]').count()
                assert linked_count == 3, f"Expected 3 checks linked to Channels, got {linked_count}"

                # 7. Failing preset -> suggested fix view -> apply fix
                page.locator("#failBtn").click()
                page.wait_for_function(
                    "() => document.querySelector('#resBody .verdict') && document.querySelector('#resBody .verdict').textContent.includes('Not ready yet')",
                    timeout=10000,
                )
                assert not page.locator("#viewFix").is_disabled()
                page.locator("#viewFix").click()
                assert page.locator("#viewFix").get_attribute("aria-pressed") == "true"
                assert page.locator("#fixSay").is_visible()

                # Apply suggested fix button
                page.locator("#applyBtn").click()
                page.wait_for_function(
                    "() => document.querySelector('#cRuns .fig') && document.querySelector('#cRuns .fig').textContent.trim() === '3'",
                    timeout=10000,
                )

                # Reset to working example
                page.locator("#resetBtn").click()
                page.wait_for_function(
                    "() => document.querySelector('#resBody .verdict') && document.querySelector('#resBody .verdict').textContent.includes('Passes all 6')",
                    timeout=10000,
                )

                # Check post-render heading hierarchy & overflow again
                post_check = page.evaluate("""() => {
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                    let skipped = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skipped = true;
                    }
                    return {
                        scrollW: document.documentElement.scrollWidth,
                        innerW: window.innerWidth,
                        skipped,
                        clippedElements: Array.from(document.querySelectorAll('.panel, .btn, .bar-btn, #ns-svg'))
                            .filter(el => el.offsetParent !== null)
                            .map(el => { const r = el.getBoundingClientRect(); return { tag: el.tagName, id: el.id, right: Math.round(r.right) }; })
                            .filter(x => x.right > window.innerWidth + 2),
                    };
                }""")
                assert post_check["scrollW"] <= post_check["innerW"] + 2, f"{label} post-render overflow: {post_check}"
                assert len(post_check["clippedElements"]) == 0, f"{label} clipped elements: {post_check['clippedElements']}"
                assert not post_check["skipped"], f"{label} post-render skipped headings"

                # 8. Preclinical GLP Duration & Thermal Envelope SVG Simulator
                page.locator("#ns-ex-fail").click()
                assert "THERMAL TRIP" in page.locator("#ns-pill").inner_text()
                assert "45 DAYS" in (page.locator("#ns-svg").text_content() or "")

                page.locator("#ns-ex-safe").click()
                assert "IDE READY · 180 DAYS" in page.locator("#ns-pill").inner_text()

                # Slider interaction (60 days, 12 mW -> SHORT GLP)
                page.locator("#ns-dy").fill("60")
                page.locator("#ns-dy").dispatch_event("input")
                assert "SHORT GLP · 60 DAYS" in page.locator("#ns-pill").inner_text()

                # 9. Theme toggle
                before_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                page.locator("#themeBtn").click()
                after_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                assert before_theme != after_theme
                page.locator("#themeBtn").click()

                assert len(console_errors) == 0, f"{label} console errors: {console_errors}"
                assert len(page_errors) == 0, f"{label} page errors: {page_errors}"

                results[label] = {
                    "passed": True,
                    "viewport": vp,
                    "scroll_width": post_check["scrollW"],
                    "inner_width": post_check["innerW"],
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "svg_count": a11y["svgCount"],
                    "small_buttons": len(a11y["smallButtons"]),
                }
                context.close()
        finally:
            browser.close()

    return results


def main() -> int:
    print("=== NeuroScale Bench (Product #29) Full 6-Dimension Suite ===")
    with tempfile.TemporaryDirectory(prefix="neuroscale_bench_test_") as tmp:
        srv, base_url, _ = start_ephemeral_server(Path(tmp))
        try:
            r1 = run_backend_contract_tests(base_url)
            print(f"[1/6] Backend API & Contract Tests: PASS ({r1['checks']} assertions, 0 HTTP 500s)")

            r2 = run_property_based_tests(base_url, num_cases=80)
            print(
                f"[2/6] Property-Based Fuzzing: PASS ({r2['total_cases']} cases: "
                f"{r2['valid_cases']} domain + {r2['invalid_cases']} adversarial, {r2['server_500s']} HTTP 500s)"
            )

            r3 = run_mutation_tests()
            print(f"[3/6] Mutation Testing: PASS ({r3['killed']}/{r3['total']} killed = {r3['kill_pct']}%)")

            r4 = run_load_concurrency_tests(base_url, total_requests=60, workers=20)
            print(
                f"[4/6] Load & Concurrency: PASS ({r4['total_requests']} reqs @ {r4['workers']} workers, "
                f"errors={r4['errors']}, p50={r4['p50_ms']}ms, p95={r4['p95_ms']}ms, {r4['req_per_s']} req/s)"
            )

            r56 = run_playwright_e2e_and_hci_tests(base_url)
            d_res = r56["desktop"]
            m_res = r56["mobile"]
            print(
                f"[5/6] Playwright E2E Desktop (1440x900): PASS "
                f"(overflow {d_res['scroll_width']}/{d_res['inner_width']}px, console_err=0, page_err=0)"
            )
            print(
                f"[6/6] Playwright E2E & HCI Mobile (390x844): PASS "
                f"(overflow {m_res['scroll_width']}/{m_res['inner_width']}px, console_err=0, page_err=0, small_btns=0)"
            )
        finally:
            srv.shutdown()
            srv.server_close()

    print("ALL 6 DIMENSIONS PASSED (100%).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
