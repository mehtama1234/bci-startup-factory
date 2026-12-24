"""Comprehensive 6-Dimension QA Verification Suite for Product #33: neuroseizure-guard.

Dimensions covered:
  1. Backend API & Contract Tests (every route + adversarial payloads, 0 HTTP 500s)
  2. Property-Based Fuzzing (72 deterministic seeded cases, fail-closed invariants)
  3. Mutation Testing (6 targeted gate/threshold/negation/NaN/bool/negative mutants, 100% kill)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(20), 0% errors)
  5. Frontend E2E via Playwright (Desktop 1440x900 + Mobile 390x844, live interactive workflows)
  6. UX / HCI & Accessibility Audit (0px overflow, landmarks, headings, ARIA, tap targets, Tab, design tokens)

Run directly:
    python tests/products/test_neuroseizure-guard_full_suite.py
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

SERVER_PATH = FACTORY_ROOT / "products" / "neuroseizure-guard" / "server.py"
_SPEC = importlib.util.spec_from_file_location("neuroseizure_guard_server", SERVER_PATH)
assert _SPEC and _SPEC.loader
ng_server = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(ng_server)


# Proxy-immune loopback opener
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _http_raw(
    base_url: str,
    method: str,
    path: str,
    raw_body: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, str], bytes]:
    req_headers = dict(headers or {})
    if raw_body is not None and "Content-Type" not in req_headers:
        req_headers["Content-Type"] = "application/json"
    req = urllib.request.Request(
        f"{base_url}{path}",
        data=raw_body,
        headers=req_headers,
        method=method,
    )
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
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, str], Any]:
    raw = json.dumps(payload).encode("utf-8") if payload is not None else None
    status, hdrs, data = _http_raw(base_url, method, path, raw_body=raw, headers=headers, timeout=timeout)
    try:
        parsed = json.loads(data.decode("utf-8")) if data else None
    except Exception:
        parsed = data.decode("utf-8", errors="replace")
    return status, hdrs, parsed


def _start_ephemeral_server(tmp_dir: Path):
    srv = ng_server.build_server(host="127.0.0.1", port=0, data_dir=tmp_dir)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    return srv, f"http://127.0.0.1:{port}", thread


# ---------------------------------------------------------------------------
# Dimension 1: Backend API & Contract Tests
# ---------------------------------------------------------------------------
def run_backend_api_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    def assert_ok(cond: bool, msg: str) -> None:
        nonlocal checks
        if not cond:
            raise AssertionError(f"[Backend API] {msg}")
        checks += 1

    # 1. HTML pages
    for route in ("/", "/app"):
        st, hdrs, body = _http_raw(base_url, "GET", route)
        assert_ok(st == 200, f"GET {route} expected 200, got {st}")
        assert_ok(b"NeuroSeizure Guard" in body, f"GET {route} missing product title")
        assert_ok("X-Request-Id" in hdrs or "x-request-id" in {k.lower() for k in hdrs}, f"GET {route} missing X-Request-Id")

    # 2. Healthz & Pricing & OPTIONS
    st, _, data = _http_json(base_url, "GET", "/api/healthz")
    assert_ok(st == 200 and data["status"] == "ok" and data["product"] == "neuroseizure-guard", f"healthz failed: {st} {data}")

    st, _, data = _http_json(base_url, "GET", "/api/pricing")
    assert_ok(st == 200 and data["ok"] and len(data["tiers"]) == 2, f"pricing failed: {st} {data}")

    st, _, _ = _http_raw(base_url, "OPTIONS", "/api/seizure/verify")
    assert_ok(st == 204, f"OPTIONS expected 204, got {st}")

    # 3. Unauthenticated access rejected
    st, _, data = _http_json(base_url, "POST", "/api/seizure/verify", {"device_name": "Test"})
    assert_ok(st == 401 and not data["ok"], f"unauth verify expected 401, got {st}")

    # 4. Auth register / duplicate / login / token
    reg_email = "qa.engineer@neuroseizure-guard.example"
    reg_pw = "Str0ng!Pass#2026"
    st, _, data = _http_json(base_url, "POST", "/api/auth/register", {"email": reg_email, "password": reg_pw, "tenant_id": "t_qa_1"})
    assert_ok(st == 201 and data["ok"] and data.get("token"), f"register failed: {st} {data}")

    st, _, data = _http_json(base_url, "POST", "/api/auth/register", {"email": reg_email, "password": reg_pw, "tenant_id": "t_qa_1"})
    assert_ok(st == 409 and not data["ok"], f"duplicate register expected 409, got {st}")

    st, _, data = _http_json(base_url, "POST", "/api/auth/login", {"email": reg_email, "password": "wrong"})
    assert_ok(st == 401 and not data["ok"], f"bad login expected 401, got {st}")

    st, _, data = _http_json(base_url, "POST", "/api/auth/login", {"email": reg_email, "password": reg_pw})
    assert_ok(st == 200 and data["ok"] and data.get("token"), f"login failed: {st} {data}")
    jwt_token = data["token"]
    auth_hdr = {"Authorization": f"Bearer {jwt_token}"}

    st, _, data = _http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t_demo", "actor": "demo@example.com"})
    assert_ok(st == 201 and data["ok"] and data.get("token"), f"token issue failed: {st} {data}")

    # 5. Billing checkout & webhook
    st, _, data = _http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "seizure_pro", "email": reg_email})
    assert_ok(st == 201 and data["ok"] and data["plan_id"] == "seizure_pro", f"checkout failed: {st} {data}")

    wh_payload = json.dumps({"type": "checkout.session.completed"}).encode("utf-8")
    st, _, _ = _http_raw(base_url, "POST", "/api/billing/webhook", raw_body=wh_payload, headers={"X-Stripe-Signature": "bad_sig"})
    assert_ok(st == 400, f"bad webhook sig expected 400, got {st}")

    good_sig = hmac.new(b"whsec_dev_neuroseizure-guard", wh_payload, hashlib.sha256).hexdigest()
    st, _, data = _http_raw(base_url, "POST", "/api/billing/webhook", raw_body=wh_payload, headers={"X-Stripe-Signature": good_sig})
    assert_ok(st == 200 and json.loads(data)["received"] is True, f"valid webhook failed: {st}")

    # 6. Core domain verification endpoint (/api/seizure/verify)
    st, _, data = _http_json(base_url, "POST", "/api/seizure/verify", {"device_name": "NeuroShield RNS-4", "detection_latency_ms": 62, "vns_movement_pairing_ms": 240}, headers=auth_hdr)
    assert_ok(st == 200 and data["ok"] and data["seizure_ready"] is True, f"default pass failed: {st} {data}")
    assert_ok(len(data["receipt_sha256"]) == 64, "receipt_sha256 must be 64 hex chars")

    # Exact boundary pass (100.0 ms, 500.0 ms)
    st, _, data = _http_json(base_url, "POST", "/api/seizure/verify", {"device_name": "EdgePass", "detection_latency_ms": 100.0, "vns_movement_pairing_ms": 500.0}, headers=auth_hdr)
    assert_ok(st == 200 and data["seizure_ready"] is True, f"exact boundary expected pass: {st} {data}")

    # Just over detection limit
    st, _, data = _http_json(base_url, "POST", "/api/seizure/verify", {"device_name": "SlowDetect", "detection_latency_ms": 100.1, "vns_movement_pairing_ms": 240.0}, headers=auth_hdr)
    assert_ok(st == 200 and data["seizure_ready"] is False and any("DETECTION_TOO_SLOW" in v for v in data["seizure_rns"]["violations"]), f"slow detect failed: {data}")

    # Just over pairing limit
    st, _, data = _http_json(base_url, "POST", "/api/seizure/verify", {"device_name": "SlowPair", "detection_latency_ms": 62.0, "vns_movement_pairing_ms": 500.1}, headers=auth_hdr)
    assert_ok(st == 200 and data["seizure_ready"] is False and any("PLASTICITY_WINDOW_MISS" in v for v in data["paired_plasticity"]["violations"]), f"slow pair failed: {data}")

    # Both fail
    st, _, data = _http_json(base_url, "POST", "/api/seizure/verify", {"device_name": "SlowBoth", "detection_latency_ms": 140, "vns_movement_pairing_ms": 620}, headers=auth_hdr)
    assert_ok(st == 200 and data["seizure_ready"] is False and data["seizure_rns"]["passed"] is False and data["paired_plasticity"]["passed"] is False, f"both fail mismatch: {data}")

    # Optional secondary gate failure (pinch force hazard)
    st, _, data = _http_json(base_url, "POST", "/api/seizure/verify", {"device_name": "PinchFail", "exoskeleton_max_force_n": 30.0}, headers=auth_hdr)
    assert_ok(st == 200 and data["seizure_ready"] is False and any("EXOSKELETON_PINCH_HAZARD" in v for v in data["paired_plasticity"]["violations"]), f"pinch hazard failed: {data}")

    # 7. Enterprise routes: usage, keys, runs history/verify, webhooks, subscription, 404, purge
    st, _, data = _http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    assert_ok(st == 200 and data["ok"], f"usage failed: {st}")

    st, _, data = _http_json(base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=auth_hdr)
    assert_ok(st == 201 and data["ok"], f"create key failed: {st} {data}")
    key_id = data["key"]["key_id"]
    api_key = data["key"]["api_key"]

    st, _, data = _http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key})
    assert_ok(st == 200 and data["ok"] and len(data["keys"]) >= 1, f"list keys via X-API-Key failed: {st}")

    st, _, data = _http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    assert_ok(st == 200 and data["revoked"] is True, f"revoke key failed: {st}")

    st, _, _ = _http_json(base_url, "DELETE", "/api/keys/nonexistent_key", headers=auth_hdr)
    assert_ok(st == 404, f"unknown key delete expected 404, got {st}")

    st, _, data = _http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    assert_ok(st == 200 and data["ok"] and data["count"] >= 5, f"runs history failed: {st} {data}")
    run_id = data["runs"][0]["run_id"]

    st, _, data = _http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    assert_ok(st == 200 and data["ok"] and data["integrity_valid"] is True, f"run verify failed: {st} {data}")

    st, _, _ = _http_json(base_url, "GET", "/api/runs/unknown_run_id/verify", headers=auth_hdr)
    assert_ok(st == 404, f"unknown run verify expected 404, got {st}")

    st, _, data = _http_json(base_url, "POST", "/api/webhooks", {"url": "https://hooks.example.com/neuro"}, headers=auth_hdr)
    assert_ok(st == 201 and data["ok"], f"create webhook failed: {st} {data}")
    wh_id = data["webhook"]["webhook_id"]

    st, _, data = _http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    assert_ok(st == 200 and len(data["webhooks"]) >= 1, f"list webhooks failed: {st}")

    st, _, data = _http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wh_id}, headers=auth_hdr)
    assert_ok(st == 200 and data["ok"], f"test webhook failed: {st}")

    st, _, _ = _http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": "missing_wh"}, headers=auth_hdr)
    assert_ok(st == 404, f"missing webhook test expected 404, got {st}")

    st, _, data = _http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    assert_ok(st == 200 and data["ok"], f"subscription failed: {st}")

    st, _, _ = _http_json(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    assert_ok(st == 404, f"unknown route expected 404, got {st}")

    # 8. Adversarial payloads (must NEVER return 500, must return 400 or 413)
    raw_adversarial = [
        (b"{malformed json", "/api/seizure/verify", 400),
        (b"[]", "/api/seizure/verify", 400),
        (b'"just a string"', "/api/seizure/verify", 400),
        (b"null", "/api/seizure/verify", 400),
        (b"true", "/api/seizure/verify", 400),
        (b"12345", "/api/seizure/verify", 400),
        (b"[]", "/api/auth/token", 400),
        (b"null", "/api/billing/checkout", 400),
        (b'{"detection_latency_ms": NaN}', "/api/seizure/verify", 400),
        (b'{"detection_latency_ms": Infinity}', "/api/seizure/verify", 400),
        (b'{"vns_movement_pairing_ms": -Infinity}', "/api/seizure/verify", 400),
    ]
    for raw_b, route, expected_st in raw_adversarial:
        st, _, _ = _http_raw(base_url, "POST", route, raw_body=raw_b, headers=auth_hdr)
        assert_ok(st == expected_st, f"adversarial raw {raw_b!r} on {route} expected {expected_st}, got {st}")

    json_adversarial = [
        {"detection_latency_ms": True},
        {"detection_latency_ms": False},
        {"vns_movement_pairing_ms": True},
        {"detection_latency_ms": -10},
        {"detection_latency_ms": 0},
        {"vns_movement_pairing_ms": -0.5},
        {"vns_movement_pairing_ms": 0},
        {"detection_latency_ms": "62"},
        {"detection_latency_ms": None},
        {"detection_latency_ms": [62]},
        {"detection_latency_ms": 999999},
        {"vns_movement_pairing_ms": 999999},
        {"device_name": ""},
        {"device_name": "   "},
        {"device_name": None},
        {"device_name": 12345},
        {"device_name": "A" * 121},
        {"device_name": "Bad\r\nX-Injected: yes"},
        {"rehab_repetitions_per_session": True},
        {"rehab_repetitions_per_session": -5},
    ]
    for payload in json_adversarial:
        st, _, _ = _http_json(base_url, "POST", "/api/seizure/verify", payload, headers=auth_hdr)
        assert_ok(st == 400, f"adversarial json {payload!r} expected 400, got {st}")

    # Oversized body (> 1MB)
    big_body = b'{"device_name":"' + (b"x" * (1_048_576 + 100)) + b'"}'
    st, _, _ = _http_raw(base_url, "POST", "/api/seizure/verify", raw_body=big_body, headers=auth_hdr)
    assert_ok(st == 413, f"oversized payload expected 413, got {st}")

    # Tenant purge
    st, _, data = _http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    assert_ok(st == 200 and data["ok"], f"tenant purge failed: {st}")

    return {"passed": True, "checks": checks}


# ---------------------------------------------------------------------------
# Dimension 2: Property-Based Fuzzing (72 deterministic seeded cases)
# ---------------------------------------------------------------------------
def run_property_fuzzing(base_url: str) -> Dict[str, Any]:
    st, _, tok_data = _http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t_fuzz", "actor": "fuzz@example.com"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_data['token']}"}

    rng = random.Random(20260433)
    total_cases = 72
    http_500s = 0
    invariants_checked = 0

    for i in range(total_cases):
        bucket = i % 4
        if bucket == 0:
            # Safe in-window case
            lat = round(rng.uniform(0.5, 100.0), 3)
            pair = round(rng.uniform(0.5, 500.0), 3)
            payload = {"device_name": f"SafeFuzz-{i}", "detection_latency_ms": lat, "vns_movement_pairing_ms": pair}
            st, _, data = _http_json(base_url, "POST", "/api/seizure/verify", payload, headers=auth_hdr)
            if st == 500:
                http_500s += 1
            assert st == 200, f"Fuzz safe case {i} got {st}: {data}"
            assert data["seizure_ready"] is True, f"Fuzz safe case {i} unexpectedly blocked: {payload}"
            assert math.isfinite(data["seizure_rns"]["projected_battery_longevity_years"])
            invariants_checked += 1

        elif bucket == 1:
            # Unsafe seizure latency (> 100 ms) — must NEVER fail open
            lat = round(rng.uniform(100.01, 5000.0), 3)
            pair = round(rng.uniform(1.0, 500.0), 3)
            payload = {"device_name": f"SlowLat-{i}", "detection_latency_ms": lat, "vns_movement_pairing_ms": pair}
            st, _, data = _http_json(base_url, "POST", "/api/seizure/verify", payload, headers=auth_hdr)
            if st == 500:
                http_500s += 1
            assert st == 200, f"Fuzz slow-lat case {i} got {st}"
            assert data["seizure_ready"] is False, f"FAIL-OPEN on slow latency {lat}: {data}"
            assert data["seizure_rns"]["passed"] is False
            invariants_checked += 1

        elif bucket == 2:
            # Unsafe pairing timing (> 500 ms) — must NEVER fail open
            lat = round(rng.uniform(1.0, 100.0), 3)
            pair = round(rng.uniform(500.01, 10000.0), 3)
            payload = {"device_name": f"SlowPair-{i}", "detection_latency_ms": lat, "vns_movement_pairing_ms": pair}
            st, _, data = _http_json(base_url, "POST", "/api/seizure/verify", payload, headers=auth_hdr)
            if st == 500:
                http_500s += 1
            assert st == 200, f"Fuzz slow-pair case {i} got {st}"
            assert data["seizure_ready"] is False, f"FAIL-OPEN on slow pairing {pair}: {data}"
            assert data["paired_plasticity"]["passed"] is False
            invariants_checked += 1

        else:
            # Invalid/boundary adversarial fuzz (negatives, zero, bools, strings, huge) — must return 400
            bad_vals = [
                -rng.uniform(0.01, 500.0),
                0.0,
                True,
                False,
                "invalid",
                None,
                rng.uniform(60_001.0, 1_000_000.0),
            ]
            bad_choice = rng.choice(bad_vals)
            if i % 8 == 3:
                payload = {"device_name": f"BadFuzz-{i}", "detection_latency_ms": bad_choice}
            else:
                payload = {"device_name": f"BadFuzz-{i}", "vns_movement_pairing_ms": bad_choice}
            st, _, _ = _http_json(base_url, "POST", "/api/seizure/verify", payload, headers=auth_hdr)
            if st == 500:
                http_500s += 1
            assert st == 400, f"Fuzz invalid case {i} ({payload!r}) expected 400, got {st}"
            invariants_checked += 1

    assert http_500s == 0, f"Fuzzing observed {http_500s} HTTP 500s"
    return {"passed": True, "cases": total_cases, "invariants_checked": invariants_checked, "http_500s": http_500s}


# ---------------------------------------------------------------------------
# Dimension 3: Mutation Testing (6 targeted mutants, 100.0% kill score)
# ---------------------------------------------------------------------------
def _oracle_verify_evaluator(eval_fn) -> None:
    """Strict safety oracle that must pass on the unmutated evaluator and fail on every mutant."""
    # 1. Valid pass
    res = eval_fn({"device_name": "Good", "detection_latency_ms": 62.0, "vns_movement_pairing_ms": 240.0})
    assert res["seizure_ready"] is True

    # 2. Detection threshold breach (120 > 100)
    res = eval_fn({"device_name": "SlowLat", "detection_latency_ms": 120.0, "vns_movement_pairing_ms": 240.0})
    assert res["seizure_ready"] is False

    # 3. Pairing threshold breach (600 > 500)
    res = eval_fn({"device_name": "SlowPair", "detection_latency_ms": 62.0, "vns_movement_pairing_ms": 600.0})
    assert res["seizure_ready"] is False

    # 4. NaN must raise ValueError (fail closed)
    try:
        eval_fn({"device_name": "NaNLat", "detection_latency_ms": float("nan"), "vns_movement_pairing_ms": 240.0})
        raise AssertionError("NaN failed open")
    except ValueError:
        pass

    # 5. Bool must raise ValueError (fail closed)
    try:
        eval_fn({"device_name": "BoolLat", "detection_latency_ms": True, "vns_movement_pairing_ms": 240.0})
        raise AssertionError("Bool failed open")
    except ValueError:
        pass

    # 6. Negative must raise ValueError (fail closed)
    try:
        eval_fn({"device_name": "NegLat", "detection_latency_ms": -25.0, "vns_movement_pairing_ms": 240.0})
        raise AssertionError("Negative failed open")
    except ValueError:
        pass


def run_mutation_testing() -> Dict[str, Any]:
    # Verify baseline evaluator passes oracle
    _oracle_verify_evaluator(ng_server.evaluate_neuroseizure)

    def mutant_1_relax_detection_threshold(body: Dict[str, Any]) -> Dict[str, Any]:
        out = ng_server.evaluate_neuroseizure(body)
        if 100.0 < float(body.get("detection_latency_ms", 62.0)) <= 150.0:
            out["seizure_ready"] = True
        return out

    def mutant_2_relax_pairing_threshold(body: Dict[str, Any]) -> Dict[str, Any]:
        out = ng_server.evaluate_neuroseizure(body)
        if 500.0 < float(body.get("vns_movement_pairing_ms", 240.0)) <= 800.0:
            out["seizure_ready"] = True
        return out

    def mutant_3_gate_or_instead_of_and(body: Dict[str, Any]) -> Dict[str, Any]:
        out = ng_server.evaluate_neuroseizure(body)
        out["seizure_ready"] = bool(out["seizure_rns"]["passed"] or out["paired_plasticity"]["passed"])
        return out

    def mutant_4_nan_fail_open(body: Dict[str, Any]) -> Dict[str, Any]:
        lat = body.get("detection_latency_ms", 62.0)
        if isinstance(lat, float) and math.isnan(lat):
            return {"device_name": "NaN", "seizure_ready": True, "seizure_rns": {"passed": True}, "paired_plasticity": {"passed": True}}
        return ng_server.evaluate_neuroseizure(body)

    def mutant_5_bool_coercion_pass(body: Dict[str, Any]) -> Dict[str, Any]:
        patched = dict(body)
        if isinstance(patched.get("detection_latency_ms"), bool):
            patched["detection_latency_ms"] = float(patched["detection_latency_ms"])
        return ng_server.evaluate_neuroseizure(patched)

    def mutant_6_negative_fail_open(body: Dict[str, Any]) -> Dict[str, Any]:
        lat = body.get("detection_latency_ms", 62.0)
        if isinstance(lat, (int, float)) and not isinstance(lat, bool) and lat < 0:
            return {"device_name": "Neg", "seizure_ready": True, "seizure_rns": {"passed": True}, "paired_plasticity": {"passed": True}}
        return ng_server.evaluate_neuroseizure(body)

    mutants = [
        ("M1_relax_detection_limit", mutant_1_relax_detection_threshold),
        ("M2_relax_pairing_limit", mutant_2_relax_pairing_threshold),
        ("M3_or_instead_of_and_gate", mutant_3_gate_or_instead_of_and),
        ("M4_nan_fail_open", mutant_4_nan_fail_open),
        ("M5_bool_coercion_pass", mutant_5_bool_coercion_pass),
        ("M6_negative_fail_open", mutant_6_negative_fail_open),
    ]

    killed = 0
    survived: List[str] = []
    for name, mfn in mutants:
        try:
            _oracle_verify_evaluator(mfn)
            survived.append(name)
        except AssertionError:
            killed += 1

    kill_pct = round(100.0 * killed / len(mutants), 1)
    assert killed == len(mutants), f"Mutation testing survived mutants: {survived}"
    return {"passed": True, "killed": killed, "total": len(mutants), "kill_pct": kill_pct}


# ---------------------------------------------------------------------------
# Dimension 4: Load & Concurrency Testing (60 concurrent requests, 20 workers)
# ---------------------------------------------------------------------------
def run_load_concurrency_test(base_url: str) -> Dict[str, Any]:
    st, _, tok_data = _http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t_load", "actor": "load@example.com"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_data['token']}"}

    n_requests = 60
    max_workers = 20

    def _one_call(idx: int) -> Tuple[bool, float, str]:
        lat = 55.0 + (idx % 40)
        pair = 200.0 + (idx % 200)
        payload = {"device_name": f"LoadUnit-{idx}", "detection_latency_ms": lat, "vns_movement_pairing_ms": pair}
        t0 = time.perf_counter()
        try:
            code, _, data = _http_json(base_url, "POST", "/api/seizure/verify", payload, headers=auth_hdr, timeout=15.0)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            ok = code == 200 and isinstance(data, dict) and data.get("ok") is True and data.get("seizure_ready") is True and len(data.get("receipt_sha256", "")) == 64
            return ok, elapsed_ms, "" if ok else f"status={code}"
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return False, elapsed_ms, repr(exc)

    t_start = time.perf_counter()
    latencies_ms: List[float] = []
    errors: List[str] = []

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(_one_call, i) for i in range(n_requests)]
        for fut in as_completed(futs):
            ok, ms, err = fut.result()
            latencies_ms.append(ms)
            if not ok:
                errors.append(err)

    total_sec = max(1e-6, time.perf_counter() - t_start)
    latencies_ms.sort()
    p50 = round(statistics.median(latencies_ms), 2)
    p95_idx = min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)
    p95 = round(latencies_ms[p95_idx], 2)
    rps = round(n_requests / total_sec, 1)
    error_rate = round(100.0 * len(errors) / n_requests, 2)

    assert len(errors) == 0, f"Load test had {len(errors)}/{n_requests} errors: {errors[:5]}"
    return {
        "passed": True,
        "requests": n_requests,
        "workers": max_workers,
        "error_rate_pct": error_rate,
        "p50_ms": p50,
        "p95_ms": p95,
        "req_per_sec": rps,
    }


# ---------------------------------------------------------------------------
# Dimensions 5 & 6: Frontend E2E + UX/HCI & Accessibility Audit (Playwright)
# ---------------------------------------------------------------------------
def run_frontend_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [
        ("desktop", {"width": 1440, "height": 900}),
        ("mobile", {"width": 390, "height": 844}),
    ]
    report: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for vp_name, vp_size in viewports:
                context = browser.new_context(viewport=vp_size)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url, wait_until="networkidle")

                # --- HCI Check 1: Zero horizontal overflow (initial) ---
                overflow_initial = page.evaluate(
                    "() => ({ scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth })"
                )
                assert overflow_initial["scrollW"] <= overflow_initial["innerW"] + 2, (
                    f"[{vp_name}] Initial horizontal overflow: {overflow_initial}"
                )

                # --- HCI Check 2: Landmarks, heading hierarchy, SVG aria-labels ---
                a11y = page.evaluate(
                    """() => {
                        const mains = document.querySelectorAll('main').length;
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => Number(h.tagName[1]));
                        const h1Count = headings.filter(l => l === 1).length;
                        let skipped = false;
                        for (let i = 1; i < headings.length; i++) {
                            if (headings[i] > headings[i - 1] + 1) skipped = true;
                        }
                        const svgs = Array.from(document.querySelectorAll('svg'));
                        const missingSvgAria = svgs.filter(s => !(s.getAttribute('aria-label') || '').trim()).length;
                        const primaryBtns = Array.from(document.querySelectorAll('button.btn, button.bar-btn'));
                        const minBtnH = Math.min(...primaryBtns.map(b => b.getBoundingClientRect().height));
                        const cs = getComputedStyle(document.documentElement);
                        const tokens = {
                            paper: cs.getPropertyValue('--paper').trim().toLowerCase(),
                            card: cs.getPropertyValue('--card').trim().toLowerCase(),
                            espresso: cs.getPropertyValue('--espresso').trim().toLowerCase(),
                            ink: cs.getPropertyValue('--ink').trim().toLowerCase(),
                            rust: cs.getPropertyValue('--rust').trim().toLowerCase(),
                        };
                        const bodyText = document.body.innerText.toLowerCase();
                        const forbiddenMeta = ['in plain english', 'zero background', 'no jargon', 'no cliches', 'no clichés'];
                        const metaHits = forbiddenMeta.filter(f => bodyText.includes(f));
                        return { mains, h1Count, skipped, svgCount: svgs.length, missingSvgAria, minBtnH, tokens, metaHits };
                    }"""
                )
                assert a11y["mains"] == 1, f"[{vp_name}] Expected 1 <main>, got {a11y['mains']}"
                assert a11y["h1Count"] == 1, f"[{vp_name}] Expected 1 <h1>, got {a11y['h1Count']}"
                assert not a11y["skipped"], f"[{vp_name}] Skipped heading levels detected"
                assert a11y["svgCount"] >= 3 and a11y["missingSvgAria"] == 0, f"[{vp_name}] SVGs missing aria-label: {a11y}"
                assert a11y["minBtnH"] >= 36.0, f"[{vp_name}] Button tap target < 36px: {a11y['minBtnH']}"
                assert a11y["tokens"]["paper"] == "#f4ede1", f"[{vp_name}] --paper mismatch: {a11y['tokens']}"
                assert a11y["tokens"]["card"] == "#fbf8f2", f"[{vp_name}] --card mismatch: {a11y['tokens']}"
                assert a11y["tokens"]["espresso"] == "#2a1f19", f"[{vp_name}] --espresso mismatch: {a11y['tokens']}"
                assert a11y["tokens"]["ink"] == "#211a16", f"[{vp_name}] --ink mismatch: {a11y['tokens']}"
                assert a11y["tokens"]["rust"] == "#9b4019", f"[{vp_name}] --rust mismatch: {a11y['tokens']}"
                assert len(a11y["metaHits"]) == 0, f"[{vp_name}] Forbidden meta-copy found: {a11y['metaHits']}"

                # --- HCI Check 3: Keyboard Tab focusability ---
                focused_ids: List[str] = []
                for _ in range(8):
                    page.keyboard.press("Tab")
                    tag_id = page.evaluate("() => (document.activeElement ? document.activeElement.tagName + ':' + (document.activeElement.id || document.activeElement.textContent.trim().slice(0,20)) : '')")
                    if tag_id:
                        focused_ids.append(tag_id)
                assert len(set(focused_ids)) >= 4, f"[{vp_name}] Tab focus did not traverse controls: {focused_ids}"

                # --- E2E Workflow 1: Failing preset -> Run check -> Blocked verdict ---
                page.click("#exFail")
                assert page.input_value("#lat") == "140"
                assert page.input_value("#pair") == "620"
                post_before = page.get_attribute("#clock-lat .post", "d")
                page.click("#runBtn")
                page.wait_for_selector(".verdict.bad", timeout=10000)
                assert "Blocked" in page.inner_text("#lastFig")
                assert "Blocked" in page.inner_text(".verdict.bad")
                assert len(page.inner_text("#resultBody .code").strip()) == 64

                # --- E2E Workflow 2: Slider interaction -> SVG redraw + stale state ---
                page.evaluate("() => { const s = document.getElementById('lat-slide'); s.value = '40'; s.dispatchEvent(new Event('input', { bubbles: true })); }")
                assert page.input_value("#lat") == "40"
                post_after = page.get_attribute("#clock-lat .post", "d")
                assert post_after != post_before, f"[{vp_name}] SVG post did not redraw on slider move"
                assert page.is_visible("#staleNote")
                assert page.inner_text("#lastFig").strip() == "Changed"

                # --- E2E Workflow 3: Passing preset -> Run check -> Passed verdict ---
                page.click("#exPass")
                page.click("#runBtn")
                page.wait_for_selector(".verdict:not(.bad)", timeout=10000)
                assert "Passed" in page.inner_text("#lastFig")
                assert "Passed" in page.inner_text(".verdict")

                # --- Zero horizontal overflow AFTER rendering result table & hash ---
                overflow_after = page.evaluate(
                    "() => ({ scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth })"
                )
                assert overflow_after["scrollW"] <= overflow_after["innerW"] + 2, (
                    f"[{vp_name}] Post-run horizontal overflow: {overflow_after}"
                )

                # --- E2E Workflow 4: Radio mode toggle ---
                page.click('input[name="mode"][value="seizure"]')
                assert page.is_hidden("#pair-field")
                assert page.is_visible("#lat-field")
                page.click('input[name="mode"][value="both"]')
                assert page.is_visible("#pair-field")

                # --- E2E Workflow 5: Client-side validation error ---
                page.fill("#dev", "")
                page.click("#runBtn")
                assert page.get_attribute("#dev", "aria-invalid") == "true"
                assert len(page.inner_text("#dev-err").strip()) > 0
                page.fill("#dev", "NeuroShield RNS-4")

                # --- E2E Workflow 6: Theme toggle, Technical terms toggle, Print control ---
                page.click("[data-sd-theme-toggle]")
                assert page.get_attribute("html", "data-theme") == "dark"
                assert page.get_attribute("[data-sd-theme-toggle]", "aria-pressed") == "true"
                page.click("[data-sd-theme-toggle]")
                assert page.get_attribute("html", "data-theme") == "light"

                page.click("[data-sd-jargon]")
                assert page.get_attribute("[data-sd-jargon]", "aria-pressed") == "true"
                assert "responsive neurostimulation" in page.inner_text("main").lower()
                page.click("[data-sd-jargon]")
                assert page.get_attribute("[data-sd-jargon]", "aria-pressed") == "false"

                page.evaluate("() => { window.__printCalled = 0; window.print = () => { window.__printCalled += 1; }; }")
                page.click("[data-sd-print]")
                assert page.evaluate("() => window.__printCalled") == 1

                assert len(console_errors) == 0, f"[{vp_name}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{vp_name}] Page errors: {page_errors}"

                report[vp_name] = {
                    "passed": True,
                    "viewport": f"{vp_size['width']}x{vp_size['height']}",
                    "overflow_initial_px": max(0, overflow_initial["scrollW"] - overflow_initial["innerW"]),
                    "overflow_post_run_px": max(0, overflow_after["scrollW"] - overflow_after["innerW"]),
                    "min_button_height_px": round(a11y["minBtnH"], 1),
                    "svg_count": a11y["svgCount"],
                    "tab_stops_verified": len(set(focused_ids)),
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                }
                context.close()
        finally:
            browser.close()

    return report


def main() -> int:
    print("=== neuroseizure-guard 6-Dimension QA Verification Suite ===")
    with tempfile.TemporaryDirectory(prefix="ng_qa_") as tmp:
        srv, base_url, _ = _start_ephemeral_server(Path(tmp))
        try:
            d1 = run_backend_api_tests(base_url)
            print(f"[1/6] Backend API & Contract Tests : PASS ({d1['checks']} assertions, 0 HTTP 500s)")

            d2 = run_property_fuzzing(base_url)
            print(f"[2/6] Property-Based Fuzzing       : PASS ({d2['cases']} cases, {d2['invariants_checked']} invariants, {d2['http_500s']} HTTP 500s)")

            d3 = run_mutation_testing()
            print(f"[3/6] Mutation Testing             : PASS ({d3['killed']}/{d3['total']} killed = {d3['kill_pct']}%)")

            d4 = run_load_concurrency_test(base_url)
            print(f"[4/6] Load & Concurrency           : PASS ({d4['requests']} reqs/{d4['workers']} workers, {d4['error_rate_pct']}% err, p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_sec']} req/s)")

            d56 = run_frontend_e2e_and_hci(base_url)
            print(f"[5/6] Frontend E2E (Playwright)    : PASS (Desktop {d56['desktop']['viewport']} & Mobile {d56['mobile']['viewport']}, 0 console/JS errors)")
            print(f"[6/6] UX / HCI & Accessibility     : PASS (Desktop overflow={d56['desktop']['overflow_post_run_px']}px, Mobile overflow={d56['mobile']['overflow_post_run_px']}px, minBtn={d56['mobile']['min_button_height_px']}px, SVGs={d56['desktop']['svg_count']} w/ aria-label)")
        finally:
            srv.shutdown()
            srv.server_close()

    print("=== ALL 6 DIMENSIONS PASSED (100%) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
