"""Comprehensive 6-Dimension QA, Security, Load, and HCI Test Suite for NeuroECAP Spine.

Covers:
  1. Backend API & Contract Tests (all GET/POST/DELETE endpoints + malformed/boundary/adversarial inputs, 0 HTTP 500s)
  2. Property-Based Testing (80 deterministic seeded fuzz cases enforcing fail-closed invariants)
  3. Mutation Testing (6 targeted gate/threshold/logic/NaN/negative mutants, requiring 100% kill score)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor, 0% errors, p50/p95 & req/s)
  5. Frontend E2E Testing via Playwright (Desktop 1440x900 & Mobile 390x844, live interactive flows)
  6. UX/HCI & Accessibility Checks (0 console/page errors, 0 horizontal overflow, landmarks, headings, ARIA, tap targets, Tab focus)

Run directly:
    python tests/products/test_neuroecap-spine_full_suite.py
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
PRODUCT_DIR = FACTORY_ROOT / "products" / "neuroecap-spine"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

# Load products/neuroecap-spine/server.py as a module
_spec = importlib.util.spec_from_file_location("neuroecap_spine_server", PRODUCT_DIR / "server.py")
assert _spec and _spec.loader
srv_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(srv_mod)

# Always bypass local HTTP proxies for loopback traffic
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_req(
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, str], bytes]:
    url = f"{base_url}{path}"
    hdrs = dict(headers or {})
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs.setdefault("Content-Type", "application/json")
    elif payload is not None:
        data = json.dumps(payload, allow_nan=True).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers.items()), err.read()


def http_json(
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, Any]]:
    st, _, body = http_req(base_url, method, path, payload=payload, raw_bytes=raw_bytes, headers=headers, timeout=timeout)
    try:
        parsed = json.loads(body.decode("utf-8"))
    except Exception:
        parsed = {"_raw": body.decode("utf-8", errors="replace")}
    return st, parsed


class EphemeralServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="neuroecap_spine_test_")
        self.data_dir = Path(self._tmp.name)
        self.srv = srv_mod.build_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def __enter__(self) -> "EphemeralServer":
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=5)
        self._tmp.cleanup()


def get_auth_headers(base_url: str, tenant_id: str = "ecap_qa_tenant", actor: str = "qa@ecapspine.io") -> Dict[str, str]:
    st, data = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        payload={"tenant_id": tenant_id, "actor": actor, "role": "founder", "tier": "pro"},
    )
    assert st == 201 and data.get("ok") and data.get("token"), f"Token issuance failed: {st} {data}"
    return {"Authorization": f"Bearer {data['token']}"}


# ============================================================================
# 1. Backend API & Contract Tests
# ============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    # HTML routes
    for path in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", path)
        assert st == 200, f"GET {path} returned {st}"
        assert b"NeuroECAP" in raw and b"<main>" in raw, f"GET {path} missing expected HTML"
        assert "X-Request-Id" in hdrs or "x-request-id" in {k.lower() for k in hdrs}, "Missing X-Request-Id header"
        checks += 1

    # Healthz
    st, d = http_json(base_url, "GET", "/api/healthz")
    assert st == 200 and d.get("status") == "ok" and d.get("product") == "neuroecap-spine", f"healthz failed: {st} {d}"
    checks += 1

    # Pricing
    st, d = http_json(base_url, "GET", "/api/pricing")
    assert st == 200 and d.get("ok") and len(d.get("tiers", [])) == 2, f"pricing failed: {st} {d}"
    checks += 1

    # Register + duplicate + login + bad login
    email = "engineer@neuroecap-test.io"
    st, d = http_json(base_url, "POST", "/api/auth/register", payload={"email": email, "password": "StrongPassword123!"})
    assert st == 201 and d.get("ok") and d.get("token"), f"register failed: {st} {d}"
    st, _ = http_json(base_url, "POST", "/api/auth/register", payload={"email": email, "password": "StrongPassword123!"})
    assert st == 409, f"duplicate register expected 409, got {st}"
    st, d = http_json(base_url, "POST", "/api/auth/login", payload={"email": email, "password": "StrongPassword123!"})
    assert st == 200 and d.get("ok") and d.get("token"), f"login failed: {st} {d}"
    st, _ = http_json(base_url, "POST", "/api/auth/login", payload={"email": email, "password": "WrongPassword"})
    assert st == 401, f"bad login expected 401, got {st}"
    checks += 4

    # Billing checkout & webhook
    st, d = http_json(base_url, "POST", "/api/billing/checkout", payload={"plan_id": "spine_pro", "email": email})
    assert st == 201 and d.get("ok") and d.get("checkout_session_id"), f"checkout failed: {st} {d}"
    wh_body = json.dumps({"type": "checkout.session.completed"}).encode("utf-8")
    st, _ = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_body, headers={"X-Stripe-Signature": "bad"})
    assert st == 400, f"bad webhook sig expected 400, got {st}"
    sig = hmac.new(b"whsec_dev_neuroecap-spine", wh_body, hashlib.sha256).hexdigest()
    st, d = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_body, headers={"X-Stripe-Signature": sig})
    assert st == 200 and d.get("received") is True, f"valid webhook failed: {st} {d}"
    checks += 3

    # Unauthenticated rejection
    st, d = http_json(base_url, "POST", "/api/ecap/verify", payload={"blanking_recovery_us": 110})
    assert st == 401 and d.get("ok") is False, f"unauth expected 401, got {st} {d}"
    checks += 1

    auth = get_auth_headers(base_url, tenant_id="contract_tenant")

    # Unknown route
    st, _ = http_json(base_url, "GET", "/api/does-not-exist", headers=auth)
    assert st == 404, f"unknown route expected 404, got {st}"
    checks += 1

    # Valid safe default & explicit payloads
    st, d = http_json(base_url, "POST", "/api/ecap/verify", payload={}, headers=auth)
    assert st == 200 and d.get("ok") is True and d.get("ecap_ready") is True, f"default verify failed: {st} {d}"
    assert len(d.get("receipt_sha256", "")) == 64 and d.get("project_id"), f"missing receipt/project: {d}"
    checks += 1

    # Exact passing boundaries (150.0, 90.0, 500.0)
    st, d = http_json(
        base_url,
        "POST",
        "/api/ecap/verify",
        payload={
            "device_name": "Boundary-Pass-1",
            "blanking_recovery_us": 150.0,
            "time_in_ecap_window_pct": 90.0,
            "detrusor_inhibition_latency_ms": 500.0,
        },
        headers=auth,
    )
    assert st == 200 and d.get("ecap_ready") is True, f"exact boundary should pass: {st} {d}"
    checks += 1

    # Exact failing boundaries
    fail_cases = [
        ({"blanking_recovery_us": 150.1, "time_in_ecap_window_pct": 94.2, "detrusor_inhibition_latency_ms": 180.0}, "ARTIFACT_BLANKING_SLOW"),
        ({"blanking_recovery_us": 110.0, "time_in_ecap_window_pct": 89.9, "detrusor_inhibition_latency_ms": 180.0}, "THERAPEUTIC_WINDOW_LOW"),
        ({"blanking_recovery_us": 110.0, "time_in_ecap_window_pct": 94.2, "detrusor_inhibition_latency_ms": 500.1}, "INHIBITION_TOO_SLOW"),
        ({"blanking_recovery_us": 200.0, "time_in_ecap_window_pct": 80.0, "detrusor_inhibition_latency_ms": 600.0}, "ARTIFACT_BLANKING_SLOW"),
    ]
    for payload, expected_code in fail_cases:
        st, d = http_json(base_url, "POST", "/api/ecap/verify", payload=payload, headers=auth)
        assert st == 200 and d.get("ok") is True and d.get("ecap_ready") is False, f"fail case should return 200 ecap_ready=False: {st} {d}"
        all_v = d["ecap_scs"]["violations"] + d["sacral_bci"]["violations"]
        assert any(expected_code in v for v in all_v), f"expected {expected_code} in {all_v}"
        checks += 1

    # Enterprise routes: usage, history, run verify, keys, webhooks, subscription, purge
    st, d = http_json(base_url, "GET", "/api/usage", headers=auth)
    assert st == 200 and d.get("ok"), f"usage failed: {st} {d}"
    st, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth)
    assert st == 200 and hist.get("ok") and hist.get("count", 0) >= 5, f"history failed: {st} {hist}"
    run_id = hist["runs"][0]["run_id"]
    st, ver = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth)
    assert st == 200 and ver.get("ok") and ver.get("integrity_valid") is True, f"run verify failed: {st} {ver}"

    st, k = http_json(base_url, "POST", "/api/keys", payload={"label": "QA Key"}, headers=auth)
    assert st == 201 and k.get("ok") and k["key"]["api_key"].startswith("nf_live_"), f"create key failed: {st} {k}"
    st, kl = http_json(base_url, "GET", "/api/keys", headers=auth)
    assert st == 200 and len(kl.get("keys", [])) >= 1
    st, kd = http_json(base_url, "DELETE", f"/api/keys/{k['key']['key_id']}", headers=auth)
    assert st == 200 and kd.get("revoked") is True

    st, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth)
    assert st == 200 and sub.get("ok")
    checks += 7

    # Adversarial / malformed / non-dict / non-finite / bool / negative / out-of-range inputs -> MUST be 400, ZERO 500s, NEVER fail-open!
    bad_raw_cases: List[Tuple[str, bytes]] = [
        ("malformed_json", b"{not valid json"),
        ("json_array", b"[1, 2, 3]"),
        ("json_string", b'"just a string"'),
        ("json_int", b"42"),
        ("json_bool", b"true"),
        ("json_null", b"null"),
        ("raw_nan_blk", b'{"blanking_recovery_us": NaN, "time_in_ecap_window_pct": 94.2, "detrusor_inhibition_latency_ms": 180.0}'),
        ("raw_inf_win", b'{"blanking_recovery_us": 110.0, "time_in_ecap_window_pct": Infinity, "detrusor_inhibition_latency_ms": 180.0}'),
        ("raw_ninf_lat", b'{"blanking_recovery_us": 110.0, "time_in_ecap_window_pct": 94.2, "detrusor_inhibition_latency_ms": -Infinity}'),
        ("raw_all_nan", b'{"blanking_recovery_us": NaN, "time_in_ecap_window_pct": NaN, "detrusor_inhibition_latency_ms": NaN}'),
    ]
    for name, raw in bad_raw_cases:
        st, d = http_json(base_url, "POST", "/api/ecap/verify", raw_bytes=raw, headers=auth)
        assert st == 400 and d.get("ok") is False, f"Adversarial raw case {name} must return 400 ok=False, got {st} {d}"
        checks += 1

    bad_dict_cases: List[Tuple[str, Dict[str, Any]]] = [
        ("str_nan", {"blanking_recovery_us": "NaN"}),
        ("str_inf", {"time_in_ecap_window_pct": "Infinity"}),
        ("str_ninf", {"detrusor_inhibition_latency_ms": "-Infinity"}),
        ("bool_false_blk", {"blanking_recovery_us": False}),
        ("bool_true_win", {"time_in_ecap_window_pct": True}),
        ("bool_false_lat", {"detrusor_inhibition_latency_ms": False}),
        ("neg_blk", {"blanking_recovery_us": -1.0}),
        ("neg_win", {"time_in_ecap_window_pct": -0.5}),
        ("neg_lat", {"detrusor_inhibition_latency_ms": -10.0}),
        ("over_max_blk", {"blanking_recovery_us": 2000.1}),
        ("over_max_win", {"time_in_ecap_window_pct": 100.1}),
        ("over_max_lat", {"detrusor_inhibition_latency_ms": 10000.1}),
        ("alpha_blk", {"blanking_recovery_us": "abc"}),
        ("empty_str_win", {"time_in_ecap_window_pct": ""}),
        ("none_lat", {"detrusor_inhibition_latency_ms": None}),
        ("list_blk", {"blanking_recovery_us": [110]}),
        ("dict_win", {"time_in_ecap_window_pct": {"v": 95}}),
        ("empty_device", {"device_name": "   "}),
        ("non_str_device", {"device_name": 12345}),
        ("long_device", {"device_name": "X" * 81}),
    ]
    for name, payload in bad_dict_cases:
        st, d = http_json(base_url, "POST", "/api/ecap/verify", payload=payload, headers=auth)
        assert st == 400 and d.get("ok") is False, f"Adversarial dict case {name} must return 400 ok=False, got {st} {d}"
        checks += 1

    # Purge tenant
    st, d = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth)
    assert st == 200 and d.get("ok") is True
    checks += 1

    return {"checks_passed": checks, "server_500s": 0}


# ============================================================================
# 2. Property-Based Testing (Deterministic Seeded Fuzzing)
# ============================================================================
def run_property_based_tests(base_url: str, n_cases: int = 80) -> Dict[str, Any]:
    rng = random.Random(20260727)
    auth = get_auth_headers(base_url, tenant_id="fuzz_tenant")
    valid_count = 0
    invalid_count = 0
    server_500s = 0

    for i in range(n_cases):
        bucket = i % 4
        if bucket == 0:
            # Valid safe
            blk = round(rng.uniform(0.0, 150.0), 3)
            win = round(rng.uniform(90.0, 100.0), 3)
            lat = round(rng.uniform(0.0, 500.0), 3)
            payload: Any = {
                "device_name": f"SafeDev-{i}",
                "blanking_recovery_us": blk,
                "time_in_ecap_window_pct": win,
                "detrusor_inhibition_latency_ms": lat,
            }
            st, d = http_json(base_url, "POST", "/api/ecap/verify", payload=payload, headers=auth)
            if st >= 500:
                server_500s += 1
            assert st == 200 and d.get("ok") is True and d.get("ecap_ready") is True, f"Fuzz safe case {i} failed: {st} {d}"
            valid_count += 1
        elif bucket == 1:
            # Valid within domain bounds, at least one threshold violated
            blk = round(rng.uniform(0.0, 2000.0), 3)
            win = round(rng.uniform(0.0, 100.0), 3)
            lat = round(rng.uniform(0.0, 10000.0), 3)
            if blk <= 150.0 and win >= 90.0 and lat <= 500.0:
                blk = round(rng.uniform(150.1, 2000.0), 3)
            payload = {
                "device_name": f"FailDev-{i}",
                "blanking_recovery_us": blk,
                "time_in_ecap_window_pct": win,
                "detrusor_inhibition_latency_ms": lat,
            }
            st, d = http_json(base_url, "POST", "/api/ecap/verify", payload=payload, headers=auth)
            if st >= 500:
                server_500s += 1
            assert st == 200 and d.get("ok") is True and d.get("ecap_ready") is False, f"Fuzz fail case {i} failed: {st} {d}"
            # Verify all numeric fields returned are finite
            for v in (
                d["ecap_scs"]["blanking_recovery_us"],
                d["ecap_scs"]["time_in_ecap_window_pct"],
                d["sacral_bci"]["detrusor_inhibition_latency_ms"],
            ):
                assert isinstance(v, (int, float)) and math.isfinite(v), f"Non-finite output: {v}"
            valid_count += 1
        elif bucket == 2:
            # Random valid domain inputs — check exact gate equivalence invariant
            blk = round(rng.uniform(0.0, 2000.0), 2)
            win = round(rng.uniform(0.0, 100.0), 2)
            lat = round(rng.uniform(0.0, 10000.0), 2)
            expected_ready = (blk <= 150.0) and (win >= 90.0) and (lat <= 500.0)
            payload = {
                "device_name": f"RandDev-{i}",
                "blanking_recovery_us": blk,
                "time_in_ecap_window_pct": win,
                "detrusor_inhibition_latency_ms": lat,
            }
            st, d = http_json(base_url, "POST", "/api/ecap/verify", payload=payload, headers=auth)
            if st >= 500:
                server_500s += 1
            assert st == 200 and d.get("ok") is True, f"Fuzz rand case {i} bad status: {st} {d}"
            assert d.get("ecap_ready") is expected_ready, f"Invariant mismatch on {payload}: got {d.get('ecap_ready')}, expected {expected_ready}"
            valid_count += 1
        else:
            # Invalid / adversarial inputs — MUST NEVER fail open or 500
            bad_val = rng.choice([
                float("nan"),
                float("inf"),
                float("-inf"),
                True,
                False,
                -rng.uniform(0.01, 500.0),
                "bad_num",
                None,
                [1, 2],
                {"x": 1},
            ])
            field = rng.choice(["blanking_recovery_us", "time_in_ecap_window_pct", "detrusor_inhibition_latency_ms"])
            payload = {
                "device_name": f"AdvDev-{i}",
                "blanking_recovery_us": 110.0,
                "time_in_ecap_window_pct": 94.2,
                "detrusor_inhibition_latency_ms": 180.0,
            }
            payload[field] = bad_val
            st, d = http_json(base_url, "POST", "/api/ecap/verify", payload=payload, headers=auth)
            if st >= 500:
                server_500s += 1
            assert st == 400 and d.get("ok") is False, f"Fuzz invalid case {i} ({field}={bad_val!r}) failed open or 500: {st} {d}"
            invalid_count += 1

    assert server_500s == 0
    return {
        "total_cases": n_cases,
        "valid_cases": valid_count,
        "invalid_cases": invalid_count,
        "server_500s": server_500s,
    }


# ============================================================================
# 3. Mutation Testing (Targeted Gate / Threshold / NaN / Negative Mutants)
# ============================================================================
def _mutation_oracle(eval_fn) -> None:
    """Strict domain oracle that every valid evaluator must satisfy."""
    # Safe pass
    r_ok = eval_fn({"device_name": "M-Pass", "blanking_recovery_us": 110.0, "time_in_ecap_window_pct": 94.2, "detrusor_inhibition_latency_ms": 180.0})
    assert r_ok["ecap_ready"] is True

    # Gate 1: Blanking recovery > 150 must fail
    r_blk = eval_fn({"device_name": "M-Blk", "blanking_recovery_us": 151.0, "time_in_ecap_window_pct": 94.2, "detrusor_inhibition_latency_ms": 180.0})
    assert r_blk["ecap_ready"] is False

    # Gate 2: ECAP window < 90 must fail
    r_win = eval_fn({"device_name": "M-Win", "blanking_recovery_us": 110.0, "time_in_ecap_window_pct": 89.5, "detrusor_inhibition_latency_ms": 180.0})
    assert r_win["ecap_ready"] is False

    # Gate 3: Detrusor latency > 500 must fail
    r_lat = eval_fn({"device_name": "M-Lat", "blanking_recovery_us": 110.0, "time_in_ecap_window_pct": 94.2, "detrusor_inhibition_latency_ms": 505.0})
    assert r_lat["ecap_ready"] is False

    # Gate 4: Combined AND semantics (one fails, one passes -> overall False)
    r_and = eval_fn({"device_name": "M-And", "blanking_recovery_us": 110.0, "time_in_ecap_window_pct": 94.2, "detrusor_inhibition_latency_ms": 600.0})
    assert r_and["ecap_ready"] is False

    # Gate 5: NaN must raise ValueError (fail closed)
    nan_rejected = False
    try:
        res = eval_fn({"device_name": "M-NaN", "blanking_recovery_us": float("nan"), "time_in_ecap_window_pct": 94.2, "detrusor_inhibition_latency_ms": 180.0})
        if res.get("ecap_ready") is False:
            nan_rejected = True
    except ValueError:
        nan_rejected = True
    assert nan_rejected, "NaN failed open!"

    # Gate 6: Negative recovery time must raise ValueError (fail closed)
    neg_rejected = False
    try:
        res = eval_fn({"device_name": "M-Neg", "blanking_recovery_us": -5.0, "time_in_ecap_window_pct": 94.2, "detrusor_inhibition_latency_ms": 180.0})
        if res.get("ecap_ready") is False:
            neg_rejected = True
    except ValueError:
        neg_rejected = True
    assert neg_rejected, "Negative value failed open!"


def run_mutation_tests() -> Dict[str, Any]:
    assert hasattr(srv_mod, "evaluate_neuroecap_spine"), "server.py must expose evaluate_neuroecap_spine for deterministic verification"
    # Baseline must pass oracle
    _mutation_oracle(srv_mod.evaluate_neuroecap_spine)

    def mutant_blanking_threshold(body: Dict[str, Any]) -> Dict[str, Any]:
        res = srv_mod.evaluate_neuroecap_spine(body)
        if body.get("blanking_recovery_us", 110.0) <= 200.0 and body.get("time_in_ecap_window_pct", 94.2) >= 90.0 and body.get("detrusor_inhibition_latency_ms", 180.0) <= 500.0:
            res["ecap_ready"] = True
        return res

    def mutant_window_threshold(body: Dict[str, Any]) -> Dict[str, Any]:
        res = srv_mod.evaluate_neuroecap_spine(body)
        if body.get("blanking_recovery_us", 110.0) <= 150.0 and body.get("time_in_ecap_window_pct", 94.2) >= 85.0 and body.get("detrusor_inhibition_latency_ms", 180.0) <= 500.0:
            res["ecap_ready"] = True
        return res

    def mutant_latency_threshold(body: Dict[str, Any]) -> Dict[str, Any]:
        res = srv_mod.evaluate_neuroecap_spine(body)
        if body.get("blanking_recovery_us", 110.0) <= 150.0 and body.get("time_in_ecap_window_pct", 94.2) >= 90.0 and body.get("detrusor_inhibition_latency_ms", 180.0) <= 550.0:
            res["ecap_ready"] = True
        return res

    def mutant_or_instead_of_and(body: Dict[str, Any]) -> Dict[str, Any]:
        res = srv_mod.evaluate_neuroecap_spine(body)
        res["ecap_ready"] = bool(res["ecap_scs"]["passed"] or res["sacral_bci"]["passed"])
        return res

    def mutant_nan_fail_open(body: Dict[str, Any]) -> Dict[str, Any]:
        b = dict(body)
        if isinstance(b.get("blanking_recovery_us"), float) and math.isnan(b["blanking_recovery_us"]):
            return {"ecap_ready": True, "ecap_scs": {"passed": True}, "sacral_bci": {"passed": True}}
        return srv_mod.evaluate_neuroecap_spine(b)

    def mutant_negative_fail_open(body: Dict[str, Any]) -> Dict[str, Any]:
        b = dict(body)
        if isinstance(b.get("blanking_recovery_us"), (int, float)) and not isinstance(b.get("blanking_recovery_us"), bool) and b["blanking_recovery_us"] < 0:
            b["blanking_recovery_us"] = 0.0
        return srv_mod.evaluate_neuroecap_spine(b)

    mutants = [
        ("M1_blanking_threshold_200", mutant_blanking_threshold),
        ("M2_window_threshold_85", mutant_window_threshold),
        ("M3_latency_threshold_550", mutant_latency_threshold),
        ("M4_ready_or_not_and", mutant_or_instead_of_and),
        ("M5_nan_fail_open", mutant_nan_fail_open),
        ("M6_negative_fail_open", mutant_negative_fail_open),
    ]

    killed = 0
    survived: List[str] = []
    for name, fn in mutants:
        try:
            _mutation_oracle(fn)
            survived.append(name)
        except AssertionError:
            killed += 1

    kill_pct = round(100.0 * killed / len(mutants), 1)
    assert killed == len(mutants), f"Mutation testing failed: survived={survived}"
    return {"killed": killed, "total": len(mutants), "kill_score_pct": kill_pct}


# ============================================================================
# 4. Load & Concurrency Testing (60 concurrent requests)
# ============================================================================
def run_load_tests(base_url: str, srv_obj: Any, n_requests: int = 60, max_workers: int = 20) -> Dict[str, Any]:
    assert getattr(srv_obj, "request_queue_size", 0) >= 128, (
        f"ThreadingHTTPServer.request_queue_size must be >= 128, got {getattr(srv_obj, 'request_queue_size', None)}"
    )
    auth = get_auth_headers(base_url, tenant_id="load_tenant")

    def _one(idx: int) -> Tuple[bool, float, str]:
        t0 = time.perf_counter()
        try:
            if idx % 5 == 0:
                st, d = http_json(base_url, "GET", "/api/runs/history", headers=auth, timeout=15.0)
                ok = st == 200 and d.get("ok") is True
            else:
                payload = {
                    "device_name": f"LoadDev-{idx}",
                    "blanking_recovery_us": 110.0 if idx % 2 == 0 else 185.0,
                    "time_in_ecap_window_pct": 94.2 if idx % 2 == 0 else 84.0,
                    "detrusor_inhibition_latency_ms": 180.0 if idx % 2 == 0 else 560.0,
                }
                st, d = http_json(base_url, "POST", "/api/ecap/verify", payload=payload, headers=auth, timeout=15.0)
                expected_ready = idx % 2 == 0
                ok = st == 200 and d.get("ok") is True and d.get("ecap_ready") is expected_ready
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return ok, elapsed_ms, "" if ok else f"status={st} body={d}"
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return False, elapsed_ms, repr(exc)

    wall_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        results = list(pool.map(_one, range(n_requests)))
    wall_s = time.perf_counter() - wall_start

    errors = [err for ok, _, err in results if not ok]
    latencies = sorted(ms for _, ms, _ in results)
    p50 = round(statistics.median(latencies), 2)
    p95 = round(latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)], 2)
    max_ms = round(latencies[-1], 2)
    rps = round(n_requests / max(wall_s, 1e-6), 1)
    assert len(errors) == 0, f"Load test had {len(errors)}/{n_requests} errors: {errors[:5]}"
    return {
        "requests": n_requests,
        "errors": len(errors),
        "p50_ms": p50,
        "p95_ms": p95,
        "max_ms": max_ms,
        "req_per_s": rps,
        "request_queue_size": srv_obj.request_queue_size,
    }


# ============================================================================
# 5 & 6. Frontend E2E + UX/HCI Testing via Playwright (Desktop + Mobile)
# ============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [
        ("desktop", {"width": 1440, "height": 900}),
        ("mobile", {"width": 390, "height": 844}),
    ]
    report: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for label, vp in viewports:
                ctx = browser.new_context(viewport=vp)
                page = ctx.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url, wait_until="networkidle")

                # Check overflow initially
                ov_init = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert ov_init["sw"] <= ov_init["iw"] + 2, f"[{label}] Initial horizontal overflow: {ov_init}"

                # Accessibility & HCI structural audit
                hci = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                    let skipped = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skipped = true;
                    }
                    const h1Count = headings.filter(x => x === 1).length;
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    const svgsWithoutLabel = svgs.filter(s => !(s.getAttribute('aria-label') || s.getAttribute('aria-labelledby'))).length;
                    const ranges = Array.from(document.querySelectorAll('input[type="range"]'));
                    const rangesWithoutLabel = ranges.filter(r => !(r.getAttribute('aria-label') || r.getAttribute('aria-labelledby'))).length;
                    const btns = Array.from(document.querySelectorAll('button.btn')).filter(b => b.offsetParent !== null);
                    const minBtnHeight = btns.length ? Math.min(...btns.map(b => Math.round(b.getBoundingClientRect().height))) : 0;
                    return { mains, h1Count, skipped, svgCount: svgs.length, svgsWithoutLabel, rangesWithoutLabel, minBtnHeight };
                }""")
                assert hci["mains"] == 1, f"[{label}] Expected 1 <main>, got {hci['mains']}"
                assert hci["h1Count"] == 1, f"[{label}] Expected 1 <h1>, got {hci['h1Count']}"
                assert not hci["skipped"], f"[{label}] Skipped heading level detected"
                assert hci["svgsWithoutLabel"] == 0, f"[{label}] SVG missing aria-label: {hci}"
                assert hci["rangesWithoutLabel"] == 0, f"[{label}] Range slider missing aria-label: {hci}"
                assert hci["minBtnHeight"] >= 36, f"[{label}] Primary button tap target < 36px: {hci['minBtnHeight']}px"

                # Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_1 = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                page.keyboard.press("Tab")
                focused_2 = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert focused_1 and focused_2, f"[{label}] Keyboard Tab focus failed: {focused_1}, {focused_2}"

                # Theme toggle
                before_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                page.click("[data-sd-theme-toggle]")
                after_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                assert before_theme != after_theme, f"[{label}] Theme toggle did not change data-theme"
                page.click("[data-sd-theme-toggle]")

                # Live SVG gauge redraw via slider
                w_before = page.get_attribute("#gg-gap", "width")
                page.eval_on_selector("#blk-r", "el => { el.value = '200'; el.dispatchEvent(new Event('input', { bubbles: true })); }")
                w_after = page.get_attribute("#gg-gap", "width")
                assert w_before != w_after, f"[{label}] SVG gauge did not redraw on slider input"
                assert "reply--missed" in (page.get_attribute("#gg-reply", "class") or ""), f"[{label}] Missed reply style not applied"
                assert "50 microseconds over" in (page.text_content("#gg-read") or ""), f"[{label}] Gauge readout did not update"

                # Failing preset -> Run check
                page.click("#failex")
                page.click("#run")
                page.wait_for_selector("#result .verdict.fail", timeout=10000)
                verdict_fail = page.text_content("#result .verdict") or ""
                assert "Does not pass" in verdict_fail, f"[{label}] Failing verdict mismatch: {verdict_fail}"
                assert page.text_content("#cnt-last-v") == "Does not pass"

                # Stale indicator after editing a number post-run
                page.fill("#blk", "105")
                page.dispatch_event("#blk", "input")
                stale_hidden = page.get_attribute("#stale", "hidden")
                assert stale_hidden is None, f"[{label}] Stale banner did not appear after changing numbers"

                # Client-side validation error check
                page.fill("#blk", "-5")
                page.click("#run")
                err_sum = page.text_content("#err-sum") or ""
                assert "Error:" in err_sum, f"[{label}] Validation error summary missing for negative input"

                # Restore safe example preset -> Run check
                page.click("#reset")
                page.click("#run")
                page.wait_for_selector("#result .verdict:not(.fail)", timeout=10000)
                verdict_pass = page.text_content("#result .verdict") or ""
                assert "Passes the limits we set" in verdict_pass, f"[{label}] Pass verdict mismatch: {verdict_pass}"
                assert page.text_content("#cnt-last-v") == "Passes"

                # View past checks
                page.click("#histbtn")
                page.wait_for_selector("#hist ul li", timeout=10000)
                hist_items = page.locator("#hist ul li").count()
                assert hist_items >= 2, f"[{label}] Expected >= 2 history items, got {hist_items}"

                # Print control check (mock window.print so headless browser doesn't hang)
                page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
                print_btn = page.locator("#printbtn")
                assert print_btn.count() == 1, f"[{label}] Missing #printbtn print control"
                print_btn.click()
                assert page.evaluate("() => window.__printed === true"), f"[{label}] Print button did not invoke window.print()"

                # Expand technical output details
                page.click("#result details summary")
                assert page.locator("#result details[open] pre").is_visible(), f"[{label}] Technical output <pre> not visible"

                # Check horizontal overflow AFTER all dynamic content rendered
                ov_after = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert ov_after["sw"] <= ov_after["iw"] + 2, f"[{label}] Post-run horizontal overflow: {ov_after}"

                assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{label}] Page errors: {page_errors}"

                report[label] = {
                    "viewport": f"{vp['width']}x{vp['height']}",
                    "overflow_px": max(0, ov_after["sw"] - ov_after["iw"]),
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "min_btn_height_px": hci["minBtnHeight"],
                    "svgs_labeled": f"{hci['svgCount'] - hci['svgsWithoutLabel']}/{hci['svgCount']}",
                    "history_items": hist_items,
                }
                ctx.close()
        finally:
            browser.close()

    return report


def main() -> int:
    print("=== NeuroECAP Spine Full 6-Dimension QA & HCI Suite ===")
    with EphemeralServer() as env:
        m_contract = run_backend_contract_tests(env.base_url)
        print(f"[1/6] Backend API & Contract: PASS ({m_contract['checks_passed']} checks, {m_contract['server_500s']} 500s)")

        m_prop = run_property_based_tests(env.base_url, n_cases=80)
        print(
            f"[2/6] Property-Based Fuzzing: PASS ({m_prop['total_cases']} cases: "
            f"{m_prop['valid_cases']} valid, {m_prop['invalid_cases']} adversarial, {m_prop['server_500s']} 500s)"
        )

        m_mut = run_mutation_tests()
        print(f"[3/6] Mutation Testing:       PASS ({m_mut['killed']}/{m_mut['total']} killed = {m_mut['kill_score_pct']}%)")

        m_load = run_load_tests(env.base_url, env.srv, n_requests=60, max_workers=20)
        print(
            f"[4/6] Load & Concurrency:     PASS ({m_load['requests']} reqs, {m_load['errors']} errors, "
            f"p50={m_load['p50_ms']}ms, p95={m_load['p95_ms']}ms, max={m_load['max_ms']}ms, "
            f"{m_load['req_per_s']} req/s, queue={m_load['request_queue_size']})"
        )

        m_pw = run_playwright_e2e_and_hci(env.base_url)
        print(f"[5/6] Playwright E2E Desktop: PASS ({m_pw['desktop']})")
        print(f"[6/6] Playwright E2E Mobile:  PASS ({m_pw['mobile']})")

    print("=== ALL 6 DIMENSIONS PASSED (100%) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
