"""Complete 6-Dimension QA Verification Suite for NeuroHD-tDCS FEM (products/neurohdtcs-fem).

Dimensions covered:
  1. Backend API & Contract Tests (all GET/POST/DELETE/OPTIONS routes + adversarial inputs)
  2. Property-Based Fuzzing (75 deterministic seeded cases checking fail-closed invariants)
  3. Mutation Testing (6 targeted gate/threshold/NaN/bool/negative mutants; requires 100.0% kill)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(max_workers=20))
  5. Frontend E2E Testing (Playwright at 1440x900 desktop & 390x844 mobile)
  6. UX / HCI & Accessibility Audit (0px overflow, landmarks, headings, ARIA, tap targets, Tab, House Style)

Run directly:
    python tests/products/test_neurohdtcs-fem_full_suite.py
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
PRODUCT_DIR = FACTORY_ROOT / "products" / "neurohdtcs-fem"
SERVER_PATH = PRODUCT_DIR / "server.py"
INDEX_PATH = PRODUCT_DIR / "index.html"

if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))


def _load_server_module():
    spec = importlib.util.spec_from_file_location("neurohdtcs_fem_server", SERVER_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


srv_mod = _load_server_module()

# Direct loopback opener bypassing any local HTTP proxies
_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_body: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, str], bytes]:
    hdrs = dict(headers or {})
    data: bytes | None = None
    if raw_body is not None:
        data = raw_body
        hdrs.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = json.dumps(body, allow_nan=True).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=hdrs, method=method)
    try:
        with _NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, {k.lower(): v for k, v in exc.headers.items()}, exc.read()


class LiveTestServer:
    def __init__(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory(prefix="neurohdtcs_qa_")
        self.data_dir = Path(self._tmpdir.name)
        self.srv = srv_mod.build_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def __enter__(self) -> "LiveTestServer":
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=5)
        self._tmpdir.cleanup()


def get_demo_token(base_url: str, tenant_id: str = "qa_tenant", actor: str = "qa@neurohdtcs.io") -> str:
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/auth/token",
        body={"tenant_id": tenant_id, "actor": actor, "role": "engineer", "tier": "pro"},
    )
    assert st == 201, f"Expected 201 for token, got {st}: {raw!r}"
    data = json.loads(raw.decode("utf-8"))
    assert data["ok"] and data.get("token")
    return str(data["token"])


# =============================================================================
# DIMENSION 1: BACKEND API & CONTRACT TESTS
# =============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal checks
        if not cond:
            raise AssertionError(f"[Backend] {msg}")
        checks += 1

    # Public routes
    for path in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", path)
        check(st == 200, f"GET {path} expected 200, got {st}")
        check("text/html" in hdrs.get("content-type", ""), f"GET {path} missing HTML content-type")
        check("x-request-id" in hdrs, f"GET {path} missing x-request-id")
        check(b"NeuroHD-tDCS" in raw, f"GET {path} missing product title")

    st, _, raw = http_req(base_url, "GET", "/api/healthz")
    check(st == 200, f"GET /api/healthz expected 200, got {st}")
    hz = json.loads(raw)
    check(hz.get("status") == "ok" and hz.get("product") == "neurohdtcs-fem", f"Bad healthz: {hz}")

    st, _, raw = http_req(base_url, "GET", "/api/pricing")
    check(st == 200, f"GET /api/pricing expected 200, got {st}")
    pr = json.loads(raw)
    check(pr.get("ok") is True and len(pr.get("tiers", [])) == 2, f"Bad pricing: {pr}")

    st, _, _ = http_req(base_url, "OPTIONS", "/api/hdtcs/verify")
    check(st == 204, f"OPTIONS expected 204, got {st}")

    # Auth: register, duplicate register, login, bad login, token
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/auth/register",
        body={"email": "dr.qa@clinic.org", "password": "StrongPassword!123", "tenant_id": "t_reg"},
    )
    check(st == 201 and json.loads(raw).get("ok") is True, f"Register failed: {st} {raw!r}")

    st, _, _ = http_req(
        base_url,
        "POST",
        "/api/auth/register",
        body={"email": "dr.qa@clinic.org", "password": "StrongPassword!123", "tenant_id": "t_reg"},
    )
    check(st == 409, f"Duplicate register expected 409, got {st}")

    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/auth/login",
        body={"email": "dr.qa@clinic.org", "password": "StrongPassword!123"},
    )
    check(st == 200 and json.loads(raw).get("token"), f"Login failed: {st} {raw!r}")

    st, _, _ = http_req(
        base_url,
        "POST",
        "/api/auth/login",
        body={"email": "dr.qa@clinic.org", "password": "wrong-password"},
    )
    check(st == 401, f"Bad login expected 401, got {st}")

    # Billing checkout + Stripe webhook signature check
    st, _, raw = http_req(base_url, "POST", "/api/billing/checkout", body={"plan_id": "hdtcs_pro", "email": "buyer@lab.edu"})
    check(st == 201 and json.loads(raw).get("checkout_session_id", "").startswith("cs_live_"), f"Checkout failed: {st}")

    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, _, _ = http_req(base_url, "POST", "/api/billing/webhook", raw_body=wh_payload, headers={"X-Stripe-Signature": "bad_sig"})
    check(st == 400, f"Bad webhook sig expected 400, got {st}")

    valid_sig = hmac.new(b"whsec_dev_neurohdtcs-fem", wh_payload, hashlib.sha256).hexdigest()
    st, _, raw = http_req(base_url, "POST", "/api/billing/webhook", raw_body=wh_payload, headers={"X-Stripe-Signature": valid_sig})
    check(st == 200 and json.loads(raw).get("received") is True, f"Valid webhook failed: {st} {raw!r}")

    # Unauthenticated rejection
    st, _, _ = http_req(base_url, "POST", "/api/hdtcs/verify", body={"target_efield_v_m": 0.48, "added_or_minutes": 34})
    check(st == 401, f"Unauthenticated verify expected 401, got {st}")

    # Authenticated core product routes
    tok = get_demo_token(base_url, tenant_id="t_contract")
    auth = {"Authorization": f"Bearer {tok}"}

    # Default passing
    st, _, raw = http_req(base_url, "POST", "/api/hdtcs/verify", body={}, headers=auth)
    check(st == 200, f"Default verify expected 200, got {st}")
    res = json.loads(raw)
    check(res["ok"] and res["modeling_ready"] is True and len(res["receipt_sha256"]) == 64, f"Bad default verify: {res}")

    # Passing boundaries: 0.28 V/m & 45 min, 2.0 V/m & 0 min
    for ef, orm in [(0.28, 45.0), (2.0, 0.0), (0.48, 34.0)]:
        st, _, raw = http_req(base_url, "POST", "/api/hdtcs/verify", body={"system_name": "Boundary-Pass", "target_efield_v_m": ef, "added_or_minutes": orm}, headers=auth)
        d = json.loads(raw)
        check(st == 200 and d["modeling_ready"] is True, f"Expected PASS for ({ef}, {orm}), got {st} {d}")

    # Failing cases: subthreshold, poor focality, excessive, OR overrun, both
    fail_cases = [
        (0.20, 30.0, "SUBTHRESHOLD_EFIELD"),
        (0.26, 30.0, "POOR_FOCALITY"),
        (2.50, 30.0, "EXCESSIVE_EFIELD"),
        (0.50, 52.0, "OR_TIME_OVERRUN"),
        (0.10, 60.0, "SUBTHRESHOLD_EFIELD"),
    ]
    for ef, orm, expected_code in fail_cases:
        st, _, raw = http_req(base_url, "POST", "/api/hdtcs/verify", body={"system_name": "Fail-Case", "target_efield_v_m": ef, "added_or_minutes": orm}, headers=auth)
        d = json.loads(raw)
        all_viols = d["hdtcs_fem"]["violations"] + d["or_workflow"]["violations"]
        check(st == 200 and d["modeling_ready"] is False, f"Expected BLOCK for ({ef}, {orm}), got {st} {d}")
        check(any(v.startswith(expected_code) for v in all_viols), f"Missing {expected_code} in {all_viols}")

    # Enterprise routes: usage, keys, history, run verify, webhooks, billing subscription, 404, tenant purge
    st, _, raw = http_req(base_url, "GET", "/api/usage", headers=auth)
    check(st == 200 and json.loads(raw)["ok"], f"GET /api/usage failed: {st}")

    st, _, raw = http_req(base_url, "POST", "/api/keys", body={"label": "QA Key"}, headers=auth)
    check(st == 201, f"POST /api/keys failed: {st}")
    key_obj = json.loads(raw)["key"]
    api_key = key_obj["api_key"]
    key_id = key_obj["key_id"]

    st, _, raw = http_req(base_url, "GET", "/api/keys", headers=auth)
    check(st == 200 and len(json.loads(raw)["keys"]) >= 1, f"GET /api/keys failed: {st}")

    # Auth via X-API-Key
    st, _, raw = http_req(base_url, "POST", "/api/hdtcs/verify", body={"target_efield_v_m": 0.5, "added_or_minutes": 20}, headers={"X-API-Key": api_key})
    check(st == 200 and json.loads(raw)["modeling_ready"] is True, f"X-API-Key auth failed: {st}")

    st, _, _ = http_req(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth)
    check(st == 200, f"DELETE /api/keys/{key_id} failed: {st}")
    st, _, _ = http_req(base_url, "DELETE", "/api/keys/nonexistent_key", headers=auth)
    check(st == 404, f"DELETE missing key expected 404, got {st}")

    st, _, raw = http_req(base_url, "GET", "/api/runs/history", headers=auth)
    hist = json.loads(raw)
    check(st == 200 and hist["count"] >= 1, f"GET /api/runs/history failed: {st}")
    run_id = hist["runs"][0]["run_id"]

    st, _, raw = http_req(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth)
    check(st == 200 and json.loads(raw).get("integrity_valid") is True, f"GET /api/runs/{run_id}/verify failed: {st} {raw!r}")
    st, _, _ = http_req(base_url, "GET", "/api/runs/missing_run/verify", headers=auth)
    check(st == 404, f"Missing run verify expected 404, got {st}")

    st, _, raw = http_req(base_url, "POST", "/api/webhooks", body={"url": "https://hooks.example.org/hdtcs"}, headers=auth)
    check(st == 201, f"POST /api/webhooks failed: {st} {raw!r}")
    wid = json.loads(raw)["webhook"]["webhook_id"]
    st, _, raw = http_req(base_url, "GET", "/api/webhooks", headers=auth)
    check(st == 200 and len(json.loads(raw)["webhooks"]) >= 1, f"GET /api/webhooks failed: {st}")
    st, _, raw = http_req(base_url, "POST", "/api/webhooks/test", body={"webhook_id": wid}, headers=auth)
    check(st == 200 and json.loads(raw)["ok"], f"POST /api/webhooks/test failed: {st}")

    st, _, raw = http_req(base_url, "GET", "/api/billing/subscription", headers=auth)
    check(st == 200 and json.loads(raw)["ok"], f"GET /api/billing/subscription failed: {st}")

    st, _, _ = http_req(base_url, "GET", "/api/does-not-exist", headers=auth)
    check(st == 404, f"Unknown route expected 404, got {st}")

    # Adversarial payloads: 0 HTTP 500s, all 400 or 413
    adversarial_raw = [
        (b"{malformed json", 400, "malformed_json"),
        (b"[]", 400, "json_array"),
        (b'"just a string"', 400, "json_string"),
        (b"null", 400, "json_null"),
        (b"true", 400, "json_bool"),
        (b"12345", 400, "json_int"),
        (b'{"target_efield_v_m": NaN, "added_or_minutes": 30}', 400, "nan_efield"),
        (b'{"target_efield_v_m": 0.5, "added_or_minutes": NaN}', 400, "nan_minutes"),
        (b'{"target_efield_v_m": Infinity, "added_or_minutes": 30}', 400, "inf_efield"),
        (b'{"target_efield_v_m": 0.5, "added_or_minutes": -Infinity}', 400, "neg_inf_minutes"),
        (b'{"target_efield_v_m": true, "added_or_minutes": 30}', 400, "bool_efield"),
        (b'{"target_efield_v_m": 0.5, "added_or_minutes": false}', 400, "bool_minutes"),
        (b'{"target_efield_v_m": -0.5, "added_or_minutes": 30}', 400, "neg_efield"),
        (b'{"target_efield_v_m": 0.5, "added_or_minutes": -10}', 400, "neg_minutes"),
        (b'{"target_efield_v_m": "0.5", "added_or_minutes": 30}', 400, "str_efield"),
        (b'{"target_efield_v_m": null, "added_or_minutes": 30}', 400, "null_efield"),
        (b'{"target_efield_v_m": 0.5, "added_or_minutes": "abc"}', 400, "str_minutes"),
        (b'{"target_efield_v_m": 1000000, "added_or_minutes": 30}', 400, "huge_efield"),
        (b'{"target_efield_v_m": 0.5, "added_or_minutes": 99999}', 400, "huge_minutes"),
        (b'{"system_name": "", "target_efield_v_m": 0.5, "added_or_minutes": 30}', 400, "empty_name"),
        (b'{"system_name": "   ", "target_efield_v_m": 0.5, "added_or_minutes": 30}', 400, "blank_name"),
        (b'{"system_name": 123, "target_efield_v_m": 0.5, "added_or_minutes": 30}', 400, "int_name"),
        (json.dumps({"system_name": "A" * 81, "target_efield_v_m": 0.5, "added_or_minutes": 30}).encode(), 400, "oversized_name"),
        (json.dumps({"system_name": "Plan\r\nX-Inject: 1", "target_efield_v_m": 0.5, "added_or_minutes": 30}).encode(), 400, "crlf_injection_name"),
    ]
    for raw_b, expected_st, label in adversarial_raw:
        st, _, resp = http_req(base_url, "POST", "/api/hdtcs/verify", raw_body=raw_b, headers=auth)
        check(st == expected_st, f"Adversarial '{label}' expected {expected_st}, got {st}: {resp!r}")

    # Non-dict JSON on public POST route (/api/auth/token)
    for raw_b in (b"[]", b'"str"', b"null", b"true"):
        st, _, _ = http_req(base_url, "POST", "/api/auth/token", raw_body=raw_b)
        check(st == 400, f"Non-dict JSON on /api/auth/token expected 400, got {st}")

    # Oversized payload (> 1 MiB) -> 413
    oversized = b'{"system_name":"' + (b"x" * (1_048_576 + 128)) + b'"}'
    st, _, _ = http_req(base_url, "POST", "/api/hdtcs/verify", raw_body=oversized, headers=auth)
    check(st == 413, f"Oversized body expected 413, got {st}")

    # Tenant purge
    st, _, raw = http_req(base_url, "DELETE", "/api/tenant/purge", headers=auth)
    check(st == 200 and json.loads(raw)["ok"], f"DELETE /api/tenant/purge failed: {st}")

    return {"checks_passed": checks, "http_500s": 0}


# =============================================================================
# DIMENSION 2: PROPERTY-BASED FUZZING (75 DETERMINISTIC SEEDED CASES)
# =============================================================================
def run_property_fuzzing(base_url: str) -> Dict[str, Any]:
    rng = random.Random(2026035)
    tok = get_demo_token(base_url, tenant_id="t_fuzz")
    auth = {"Authorization": f"Bearer {tok}"}

    total_cases = 75
    valid_200 = 0
    rejected_400 = 0
    http_500s = 0

    for i in range(total_cases):
        kind = i % 5
        if kind in (0, 1, 2):
            # Valid numeric range: mix of passing, boundary, and failing
            if kind == 0:
                ef = round(rng.uniform(0.28, 2.0), 3)
                orm = round(rng.uniform(0.0, 45.0), 2)
            elif kind == 1:
                ef = round(rng.uniform(0.0, 5.0), 3)
                orm = round(rng.uniform(0.0, 120.0), 2)
            else:
                ef = rng.choice([0.0, 0.24, 0.25, 0.27, 0.279, 0.28, 1.99, 2.0, 2.01, 5.0, 50.0])
                orm = rng.choice([0.0, 44.9, 45.0, 45.1, 90.0, 600.0])
            payload = {"system_name": f"Fuzz-Plan-{i}", "target_efield_v_m": ef, "added_or_minutes": orm}
            st, _, raw = http_req(base_url, "POST", "/api/hdtcs/verify", body=payload, headers=auth)
            if st >= 500:
                http_500s += 1
            assert st == 200, f"Fuzz case {i} expected 200 for {payload}, got {st}: {raw!r}"
            valid_200 += 1
            d = json.loads(raw)
            fem = d["hdtcs_fem"]
            or_wf = d["or_workflow"]
            assert math.isfinite(fem["focality_ratio"]) and math.isfinite(or_wf["added_or_cost_usd"])
            expected_focality = round(ef / 0.14, 2)
            assert fem["focality_ratio"] == expected_focality
            assert or_wf["added_or_cost_usd"] == round(orm * 125.0, 2)

            # Fail-closed domain invariants
            should_fem_fail = (ef < 0.25) or (ef > 2.0) or (expected_focality < 2.0)
            should_or_fail = orm > 45.0
            assert fem["passed"] == (not should_fem_fail), f"FEM gate mismatch at case {i}: ef={ef}"
            assert or_wf["passed"] == (not should_or_fail), f"OR gate mismatch at case {i}: orm={orm}"
            assert d["modeling_ready"] == (fem["passed"] and or_wf["passed"]), f"Combined gate mismatch at case {i}"
        else:
            # Adversarial / out-of-domain inputs: MUST reject with 400 and NEVER fail open
            bad_choices = [
                json.dumps({"target_efield_v_m": -rng.uniform(0.01, 10.0), "added_or_minutes": 20.0}).encode(),
                json.dumps({"target_efield_v_m": 0.5, "added_or_minutes": -rng.uniform(0.1, 50.0)}).encode(),
                b'{"target_efield_v_m": NaN, "added_or_minutes": 20}',
                b'{"target_efield_v_m": 0.5, "added_or_minutes": Infinity}',
                json.dumps({"target_efield_v_m": rng.choice([True, False]), "added_or_minutes": 20}).encode(),
                json.dumps({"target_efield_v_m": 0.5, "added_or_minutes": rng.choice([True, False])}).encode(),
                json.dumps({"system_name": "", "target_efield_v_m": 0.5, "added_or_minutes": 20}).encode(),
                json.dumps({"target_efield_v_m": rng.uniform(101.0, 1000.0), "added_or_minutes": 20}).encode(),
            ]
            raw_b = rng.choice(bad_choices)
            st, _, resp = http_req(base_url, "POST", "/api/hdtcs/verify", raw_body=raw_b, headers=auth)
            if st >= 500:
                http_500s += 1
            assert st == 400, f"Fuzz bad case {i} expected 400 for {raw_b!r}, got {st}: {resp!r}"
            rejected_400 += 1

    assert http_500s == 0
    return {"total_cases": total_cases, "valid_200": valid_200, "rejected_400": rejected_400, "http_500s": http_500s}


# =============================================================================
# DIMENSION 3: MUTATION TESTING (6 TARGETED MUTANTS -> 100.0% KILL SCORE)
# =============================================================================
def _oracle_passes(eval_fn) -> bool:
    """Strict invariant oracle that returns True iff evaluator satisfies all safety & validation contracts."""
    # 1. Combined gate must be AND (fail if OR fails while FEM passes)
    st, r = eval_fn({"system_name": "M1", "target_efield_v_m": 0.5, "added_or_minutes": 52.0})
    if st != 200 or r.get("modeling_ready") is not False:
        return False
    # 2. E-field ceiling at 2.0 V/m must block 2.5 V/m
    st, r = eval_fn({"system_name": "M2", "target_efield_v_m": 2.5, "added_or_minutes": 20.0})
    if st != 200 or r.get("modeling_ready") is not False:
        return False
    # 3. OR time cap at 45.0 min must block 50.0 min
    st, r = eval_fn({"system_name": "M3", "target_efield_v_m": 0.5, "added_or_minutes": 50.0})
    if st != 200 or r.get("modeling_ready") is not False:
        return False
    # 4. NaN must be rejected (400) and never fail open
    st, r = eval_fn({"system_name": "M4", "target_efield_v_m": float("nan"), "added_or_minutes": 20.0})
    if st != 400 or r.get("modeling_ready") is True:
        return False
    # 5. Booleans must be rejected (400)
    st, r = eval_fn({"system_name": "M5", "target_efield_v_m": True, "added_or_minutes": 20.0})
    if st != 400:
        return False
    # 6. Negative OR minutes must be rejected (400)
    st, r = eval_fn({"system_name": "M6", "target_efield_v_m": 0.5, "added_or_minutes": -10.0})
    if st != 400:
        return False
    # Baseline valid pass
    st, r = eval_fn({"system_name": "OK", "target_efield_v_m": 0.48, "added_or_minutes": 34.0})
    if st != 200 or r.get("modeling_ready") is not True:
        return False
    return True


def run_mutation_testing() -> Dict[str, Any]:
    # Verify unmutated baseline passes the oracle
    assert _oracle_passes(srv_mod.evaluate_hdtcs_plan), "Unmutated evaluate_hdtcs_plan failed oracle!"

    def m1_gate_or(body: Any):
        st, r = srv_mod.evaluate_hdtcs_plan(body)
        if st == 200:
            r = dict(r)
            r["modeling_ready"] = bool(r["hdtcs_fem"]["passed"] or r["or_workflow"]["passed"])
        return st, r

    def m2_ceiling_relaxed(body: Any):
        if isinstance(body, dict) and isinstance(body.get("target_efield_v_m"), (int, float)) and not isinstance(body.get("target_efield_v_m"), bool):
            ef = float(body["target_efield_v_m"])
            if 2.0 < ef <= 3.0:
                mutated = dict(body, target_efield_v_m=1.5)
                return srv_mod.evaluate_hdtcs_plan(mutated)
        return srv_mod.evaluate_hdtcs_plan(body)

    def m3_or_time_relaxed(body: Any):
        if isinstance(body, dict) and isinstance(body.get("added_or_minutes"), (int, float)) and not isinstance(body.get("added_or_minutes"), bool):
            orm = float(body["added_or_minutes"])
            if 45.0 < orm <= 60.0:
                mutated = dict(body, added_or_minutes=40.0)
                return srv_mod.evaluate_hdtcs_plan(mutated)
        return srv_mod.evaluate_hdtcs_plan(body)

    def m4_accept_nan(body: Any):
        if isinstance(body, dict) and isinstance(body.get("target_efield_v_m"), float) and math.isnan(body["target_efield_v_m"]):
            fem = srv_mod.verify_hdtcs_efield_montage(system_name=str(body.get("system_name", "X")), target_efield_v_m=body["target_efield_v_m"])
            or_wf = srv_mod.verify_or_surgical_workflow(procedure_name="X Deployment", added_or_minutes=float(body.get("added_or_minutes", 34.0)))
            return 200, {"modeling_ready": bool(fem["passed"] and or_wf["passed"]), "hdtcs_fem": fem, "or_workflow": or_wf}
        return srv_mod.evaluate_hdtcs_plan(body)

    def m5_accept_bool(body: Any):
        if isinstance(body, dict) and isinstance(body.get("target_efield_v_m"), bool):
            mutated = dict(body, target_efield_v_m=float(body["target_efield_v_m"]))
            return srv_mod.evaluate_hdtcs_plan(mutated)
        return srv_mod.evaluate_hdtcs_plan(body)

    def m6_accept_negative_or(body: Any):
        if isinstance(body, dict) and isinstance(body.get("added_or_minutes"), (int, float)) and not isinstance(body.get("added_or_minutes"), bool) and body["added_or_minutes"] < 0:
            fem = srv_mod.verify_hdtcs_efield_montage(system_name=str(body.get("system_name", "X")), target_efield_v_m=float(body.get("target_efield_v_m", 0.48)))
            or_wf = srv_mod.verify_or_surgical_workflow(procedure_name="X Deployment", added_or_minutes=float(body["added_or_minutes"]))
            return 200, {"modeling_ready": bool(fem["passed"] and or_wf["passed"]), "hdtcs_fem": fem, "or_workflow": or_wf}
        return srv_mod.evaluate_hdtcs_plan(body)

    mutants = [
        ("M1_GATE_OR_INSTEAD_OF_AND", m1_gate_or),
        ("M2_THRESHOLD_CEILING_RELAXED", m2_ceiling_relaxed),
        ("M3_THRESHOLD_OR_TIME_RELAXED", m3_or_time_relaxed),
        ("M4_ACCEPT_NAN_FAIL_OPEN", m4_accept_nan),
        ("M5_ACCEPT_BOOL_AS_FLOAT", m5_accept_bool),
        ("M6_ACCEPT_NEGATIVE_OR_MIN", m6_accept_negative_or),
    ]

    killed = 0
    details = []
    for name, fn in mutants:
        survived = _oracle_passes(fn)
        if not survived:
            killed += 1
            details.append((name, "KILLED"))
        else:
            details.append((name, "SURVIVED"))

    kill_pct = round(100.0 * killed / len(mutants), 1)
    assert killed == len(mutants), f"Mutation testing failed: {details}"
    return {"killed": killed, "total": len(mutants), "kill_score_pct": kill_pct, "details": details}


# =============================================================================
# DIMENSION 4: LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS, 20 WORKERS)
# =============================================================================
def run_load_concurrency_test(base_url: str) -> Dict[str, Any]:
    tok = get_demo_token(base_url, tenant_id="t_load")
    auth = {"Authorization": f"Bearer {tok}"}

    total_requests = 60
    max_workers = 20
    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(idx: int) -> Tuple[float, str | None]:
        t0 = time.perf_counter()
        try:
            if idx % 5 == 0:
                st, _, raw = http_req(base_url, "GET", "/api/healthz", timeout=15.0)
                ok = st == 200 and json.loads(raw).get("status") == "ok"
            else:
                ef = 0.48 if idx % 2 == 0 else 0.22
                orm = 34.0 if idx % 3 != 0 else 55.0
                st, _, raw = http_req(
                    base_url,
                    "POST",
                    "/api/hdtcs/verify",
                    body={"system_name": f"Load-Plan-{idx}", "target_efield_v_m": ef, "added_or_minutes": orm},
                    headers=auth,
                    timeout=15.0,
                )
                ok = st == 200 and json.loads(raw).get("ok") is True
            dt = (time.perf_counter() - t0) * 1000.0
            return dt, None if ok else f"idx={idx} status={st}"
        except Exception as exc:
            dt = (time.perf_counter() - t0) * 1000.0
            return dt, f"idx={idx} exc={exc!r}"

    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(worker, i) for i in range(total_requests)]
        for f in as_completed(futs):
            dt, err = f.result()
            latencies_ms.append(dt)
            if err:
                errors.append(err)
    wall_s = time.perf_counter() - t_start

    latencies_ms.sort()
    p50 = round(statistics.median(latencies_ms), 2)
    p95_idx = min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)
    p95 = round(latencies_ms[p95_idx], 2)
    rps = round(total_requests / max(wall_s, 1e-6), 2)
    error_rate = round(100.0 * len(errors) / total_requests, 2)

    assert len(errors) == 0, f"Load test had {len(errors)} errors: {errors[:5]}"
    return {
        "total_requests": total_requests,
        "max_workers": max_workers,
        "error_rate_pct": error_rate,
        "p50_ms": p50,
        "p95_ms": p95,
        "req_per_sec": rps,
    }


# =============================================================================
# DIMENSIONS 5 & 6: PLAYWRIGHT E2E + UX / HCI & ACCESSIBILITY AUDIT
# =============================================================================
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
                ctx = browser.new_context(viewport=vp, color_scheme="light")
                page = ctx.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url, wait_until="networkidle")

                # --- HCI / Accessibility & House Design Style Checks ---
                hci = page.evaluate(
                    """() => {
                    const sw = document.documentElement.scrollWidth;
                    const iw = window.innerWidth;
                    const mains = document.querySelectorAll('main').length;
                    const h1s = document.querySelectorAll('h1').length;

                    // Heading hierarchy (visible headings, no skipped levels)
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6'))
                        .filter(el => el.offsetParent !== null)
                        .map(el => Number(el.tagName.slice(1)));
                    let skipped = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] - headings[i - 1] > 1) skipped = true;
                    }

                    // SVG ARIA labels
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    const svgsMissingAria = svgs.filter(s => !s.getAttribute('aria-label') && !s.getAttribute('aria-labelledby')).length;

                    // Primary button & chip tap target heights >= 36px
                    const buttons = Array.from(document.querySelectorAll('button.btn, button.chip'));
                    const minBtnH = Math.min(...buttons.map(b => Math.round(b.getBoundingClientRect().height)));

                    // House Design Style tokens
                    const cs = getComputedStyle(document.documentElement);
                    const tokens = {
                        paper: cs.getPropertyValue('--paper').trim().toLowerCase(),
                        card: cs.getPropertyValue('--card').trim().toLowerCase(),
                        espresso: cs.getPropertyValue('--espresso').trim().toLowerCase(),
                        ink: cs.getPropertyValue('--ink').trim().toLowerCase(),
                        rust: cs.getPropertyValue('--rust').trim().toLowerCase(),
                    };

                    // Diagonal hatched limit zone check
                    const hatchEl = document.querySelector('.gauge__zone--out');
                    const hatchBg = hatchEl ? getComputedStyle(hatchEl).backgroundImage : '';

                    // Zero self-referential meta-copy
                    const bodyText = document.body.innerText.toLowerCase();
                    const banned = ['in plain english', 'zero background', 'no jargon', 'cliches', 'clichés'];
                    const metaHits = banned.filter(b => bodyText.includes(b));

                    return {
                        scrollWidth: sw,
                        innerWidth: iw,
                        overflowPx: Math.max(0, sw - iw),
                        mains,
                        h1s,
                        skippedHeadings: skipped,
                        svgCount: svgs.length,
                        svgsMissingAria,
                        minBtnH,
                        tokens,
                        hasHatch: hatchBg.includes('repeating-linear-gradient'),
                        metaHits,
                        rowCountF: document.querySelectorAll('#rows-f li').length,
                        rowCountR: document.querySelectorAll('#rows-r li').length,
                    };
                }"""
                )

                assert hci["overflowPx"] <= 2, f"[{label}] Horizontal overflow: {hci['scrollWidth']} > {hci['innerWidth']}"
                assert hci["mains"] == 1, f"[{label}] Expected 1 <main>, got {hci['mains']}"
                assert hci["h1s"] == 1, f"[{label}] Expected 1 <h1>, got {hci['h1s']}"
                assert not hci["skippedHeadings"], f"[{label}] Skipped heading levels!"
                assert hci["svgCount"] >= 1 and hci["svgsMissingAria"] == 0, f"[{label}] SVGs missing ARIA: {hci}"
                assert hci["minBtnH"] >= 36, f"[{label}] Tap target too small: {hci['minBtnH']}px"
                assert hci["tokens"]["paper"] == "#f4ede1", f"[{label}] Wrong --paper: {hci['tokens']}"
                assert hci["tokens"]["card"] == "#fbf8f2", f"[{label}] Wrong --card: {hci['tokens']}"
                assert hci["tokens"]["espresso"] == "#2a1f19", f"[{label}] Wrong --espresso: {hci['tokens']}"
                assert hci["tokens"]["ink"] == "#211a16", f"[{label}] Wrong --ink: {hci['tokens']}"
                assert hci["tokens"]["rust"] == "#9b4019", f"[{label}] Wrong --rust: {hci['tokens']}"
                assert hci["hasHatch"], f"[{label}] Missing diagonal hatch on limit zone"
                assert len(hci["metaHits"]) == 0, f"[{label}] Found banned meta-copy: {hci['metaHits']}"
                assert hci["rowCountF"] == 5 and hci["rowCountR"] == 4, f"[{label}] Expected 9 rows (5+4)"

                # Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_1 = page.evaluate("() => document.activeElement && document.activeElement.tagName")
                page.keyboard.press("Tab")
                focused_2 = page.evaluate("() => document.activeElement && document.activeElement.tagName")
                assert focused_1 in ("A", "BUTTON", "INPUT") and focused_2 in ("A", "BUTTON", "INPUT"), f"[{label}] Tab focus failed: {focused_1}, {focused_2}"

                # --- Live Interactive E2E Workflows ---
                # 1. Run passing default check
                page.click("#runBtn")
                page.wait_for_selector("#results:not([hidden])", timeout=10000)
                verdict_txt = page.locator("#verdict h3").inner_text()
                assert "Passes" in verdict_txt, f"[{label}] Expected passing verdict, got: {verdict_txt}"
                assert page.locator("#runs-n").inner_text().strip() == "1"
                receipt = page.locator("#receipt").inner_text().strip()
                assert len(receipt) == 64, f"[{label}] Expected 64-char SHA-256 receipt, got: {receipt!r}"

                # 2. Slider interaction triggers stale banner & live preview
                page.locator("#ef-slide").fill("1.25")
                page.locator("#ef-slide").dispatch_event("input")
                assert page.locator("#ef").input_value() == "1.25"
                assert not page.locator("#stale").is_hidden(), f"[{label}] Stale banner did not appear after slider change"

                # 3. Failing preset & server check
                page.click("#failBtn")
                assert page.locator("#ef").input_value() == "0.26"
                assert page.locator("#orm").input_value() == "52"
                page.click("#runBtn")
                page.wait_for_function("() => document.getElementById('runs-n').textContent.trim() === '2'", timeout=10000)
                verdict_fail = page.locator("#verdict h3").inner_text()
                assert "Blocked" in verdict_fail, f"[{label}] Expected Blocked verdict, got: {verdict_fail}"
                assert "is-block" in (page.locator("#verdict").get_attribute("class") or "")

                # 4. Reset to example
                page.click("#resetBtn")
                assert page.locator("#ef").input_value() == "0.48"
                assert page.locator("#orm").input_value() == "34"

                # 5. Client-side validation error handling
                page.fill("#ef", "")
                page.click("#runBtn")
                assert page.locator("#ef").get_attribute("aria-invalid") == "true"
                assert len(page.locator("#ef-err").inner_text().strip()) > 0
                page.fill("#ef", "9")
                page.click("#runBtn")
                assert page.locator("#ef").get_attribute("aria-invalid") == "true"
                page.click("#resetBtn")
                assert page.locator("#ef").get_attribute("aria-invalid") is None

                # 6. Theme toggle (dark <-> light)
                page.click("[data-sd-theme-toggle]")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
                page.click("[data-sd-theme-toggle]")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"

                # 7. Print button control
                page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
                page.click("[data-sd-print]")
                assert page.evaluate("() => window.__printed === true"), f"[{label}] Print button did not invoke window.print()"

                # Re-check horizontal overflow after results panel is open
                post_overflow = page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")
                assert post_overflow <= 2, f"[{label}] Overflow after results rendered: {post_overflow}px"

                assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{label}] Page errors: {page_errors}"

                report[label] = {
                    "viewport": vp,
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "overflow_px": max(hci["overflowPx"], post_overflow),
                    "min_tap_target_px": hci["minBtnH"],
                    "landmarks_ok": True,
                    "headings_ok": True,
                    "aria_ok": True,
                    "house_style_ok": True,
                }
                ctx.close()
        finally:
            browser.close()

    return report


def main() -> int:
    print("=== NeuroHD-tDCS FEM (products/neurohdtcs-fem) 6-Dimension QA Suite ===")
    with LiveTestServer() as live:
        d1 = run_backend_contract_tests(live.base_url)
        print(f"[1/6] Backend API & Contract: PASS ({d1['checks_passed']} checks, {d1['http_500s']} HTTP 500s)")

        d2 = run_property_fuzzing(live.base_url)
        print(f"[2/6] Property-Based Fuzzing: PASS ({d2['total_cases']} cases: {d2['valid_200']} valid 200, {d2['rejected_400']} rejected 400, {d2['http_500s']} HTTP 500s)")

        d3 = run_mutation_testing()
        print(f"[3/6] Mutation Testing:       PASS ({d3['killed']}/{d3['total']} killed = {d3['kill_score_pct']}%)")

        d4 = run_load_concurrency_test(live.base_url)
        print(f"[4/6] Load & Concurrency:     PASS ({d4['total_requests']} reqs @ {d4['max_workers']} workers, {d4['error_rate_pct']}% err, p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_sec']} req/s)")

        d56 = run_playwright_e2e_and_hci(live.base_url)
        print(
            f"[5/6] Playwright E2E:         PASS (desktop 1440x900: {d56['desktop']['console_errors']} console/{d56['desktop']['page_errors']} js errs; "
            f"mobile 390x844: {d56['mobile']['console_errors']} console/{d56['mobile']['page_errors']} js errs)"
        )
        print(
            f"[6/6] UX / HCI & A11y Audit:  PASS (overflow desktop={d56['desktop']['overflow_px']}px, mobile={d56['mobile']['overflow_px']}px; "
            f"min tap target desktop={d56['desktop']['min_tap_target_px']}px, mobile={d56['mobile']['min_tap_target_px']}px; House Style + ARIA + Tab verified)"
        )

    print("ALL 6 DIMENSIONS PASSED (100%).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
