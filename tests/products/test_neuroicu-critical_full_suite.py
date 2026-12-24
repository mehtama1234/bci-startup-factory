"""Comprehensive 6-Dimension QA Verification Suite for NeuroICU & Home Care Desk (neuroicu-critical).

Dimensions:
  1. Backend API & Contract Tests (every GET/POST/DELETE route + adversarial payloads, 0 HTTP 500s)
  2. Property-Based Fuzzing (75 deterministic seeded randomized cases, fail-closed invariants)
  3. Mutation Testing (6 targeted gate/threshold/NaN/bool/negative mutants, 100.0% kill score)
  4. Load & Concurrency Testing (60 concurrent requests, 20 workers, 0% error rate, p50/p95 & req/s)
  5. Frontend E2E (Playwright) at Desktop (1440x900) and Mobile (390x844)
  6. UX / HCI & Accessibility Audit (0px overflow, landmarks, headings, ARIA, tap targets, palette)

Run directly:
  python tests/products/test_neuroicu-critical_full_suite.py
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

SERVER_PATH = FACTORY_ROOT / "products" / "neuroicu-critical" / "server.py"
_SPEC = importlib.util.spec_from_file_location("neuroicu_critical_server", SERVER_PATH)
assert _SPEC and _SPEC.loader
neuroicu_server = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(neuroicu_server)

# Bypass any system/local HTTP proxy for 127.0.0.1 loopback calls
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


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
    hdrs = dict(headers or {})
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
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
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, Any]]:
    status, _, raw = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers, timeout=timeout)
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except Exception:
        parsed = {"_raw": raw.decode("utf-8", errors="replace")}
    return status, parsed


def start_ephemeral_server(tmp_dir: Path) -> Tuple[Any, threading.Thread, str]:
    srv = neuroicu_server.build_server(host="127.0.0.1", port=0, data_dir=tmp_dir)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, t, f"http://127.0.0.1:{port}"


# ---------------------------------------------------------------------------
# Dimension 1: Backend API & Contract Tests
# ---------------------------------------------------------------------------
def run_backend_contract_tests(base_url: str) -> int:
    checks = 0

    # 1. Static HTML routes + security headers
    for route in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", route)
        assert st == 200, f"GET {route} expected 200, got {st}"
        assert b"NeuroICU" in raw, f"GET {route} missing NeuroICU title"
        lower_hdrs = {k.lower(): v for k, v in hdrs.items()}
        assert "x-request-id" in lower_hdrs, f"Missing X-Request-Id on {route}"
        assert "x-frame-options" in lower_hdrs, f"Missing X-Frame-Options on {route}"
        checks += 1

    # 2. Health & pricing
    st, data = http_json(base_url, "GET", "/api/healthz")
    assert st == 200 and data.get("status") == "ok" and data.get("product") == "neuroicu-critical"
    checks += 1

    st, data = http_json(base_url, "GET", "/api/pricing")
    assert st == 200 and data.get("ok") is True and len(data.get("tiers", [])) == 2
    checks += 1

    # 3. Auth register / duplicate / login / bad login / token
    email = "icu-lead@hospital.example"
    pwd = "StrongPassword#2026"
    st, reg = http_json(base_url, "POST", "/api/auth/register", {"email": email, "password": pwd, "tenant_id": "icu_t1"})
    assert st == 201 and reg.get("ok") is True and reg.get("token")
    checks += 1

    st, dup = http_json(base_url, "POST", "/api/auth/register", {"email": email, "password": pwd, "tenant_id": "icu_t1"})
    assert st == 409 and dup.get("ok") is False
    checks += 1

    st, login_ok = http_json(base_url, "POST", "/api/auth/login", {"email": email, "password": pwd})
    assert st == 200 and login_ok.get("ok") is True and login_ok.get("token")
    checks += 1

    st, login_bad = http_json(base_url, "POST", "/api/auth/login", {"email": email, "password": "wrong"})
    assert st == 401 and login_bad.get("ok") is False
    checks += 1

    st, tok_res = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "icu_contract", "actor": "nurse@icu.example", "role": "founder"},
    )
    assert st == 201 and tok_res.get("ok") is True and tok_res.get("token")
    token = tok_res["token"]
    auth_hdr = {"Authorization": f"Bearer {token}"}
    checks += 1

    # 4. Billing checkout & webhook signature verification
    st, co = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "icu_pro", "email": email})
    assert st == 201 and co.get("ok") is True and co.get("checkout_session_id", "").startswith("cs_live_")
    checks += 1

    wh_body = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, wh_bad = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_body, headers={"X-Stripe-Signature": "deadbeef"})
    assert st == 400 and wh_bad.get("ok") is False
    checks += 1

    wh_secret = "whsec_dev_neuroicu-critical"
    valid_sig = hmac.new(wh_secret.encode("utf-8"), wh_body, hashlib.sha256).hexdigest()
    st, wh_ok = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_body, headers={"X-Stripe-Signature": valid_sig})
    assert st == 200 and wh_ok.get("received") is True
    checks += 1

    # 5. Unauthorized access blocked
    st, unauth = http_json(base_url, "POST", "/api/care/audit", {"device_name": "UnauthKit"})
    assert st == 401 and unauth.get("ok") is False
    checks += 1

    # 6. Domain POST /api/care/audit: pass, fail, and exact boundary tests
    st, pass_res = http_json(
        base_url,
        "POST",
        "/api/care/audit",
        {
            "device_name": "RapidEEG-Pass",
            "setup_to_signal_minutes": 4.2,
            "ncse_sensitivity_pct": 94.0,
            "nasa_tlx_score_0_100": 42.0,
            "caregiver_donning_minutes": 2.8,
        },
        headers=auth_hdr,
    )
    assert st == 200 and pass_res.get("ok") is True and pass_res.get("care_ready") is True
    assert pass_res["icu_eeg"]["passed"] is True
    assert pass_res["cognitive_load"]["passed"] is True
    assert pass_res["home_caregiver"]["passed"] is True
    assert len(pass_res.get("receipt_sha256", "")) == 64
    checks += 1

    st, fail_res = http_json(
        base_url,
        "POST",
        "/api/care/audit",
        {
            "device_name": "SlowKit-Fail",
            "setup_to_signal_minutes": 9.0,
            "ncse_sensitivity_pct": 84.0,
            "nasa_tlx_score_0_100": 72.0,
            "caregiver_donning_minutes": 6.5,
        },
        headers=auth_hdr,
    )
    assert st == 200 and fail_res.get("ok") is True and fail_res.get("care_ready") is False
    assert fail_res["icu_eeg"]["passed"] is False and len(fail_res["icu_eeg"]["violations"]) >= 2
    assert fail_res["cognitive_load"]["passed"] is False
    assert fail_res["home_caregiver"]["passed"] is False
    checks += 1

    # Exact boundary pass
    st, b_pass = http_json(
        base_url,
        "POST",
        "/api/care/audit",
        {
            "device_name": "Boundary-Pass",
            "setup_to_signal_minutes": 6.0,
            "ncse_sensitivity_pct": 90.0,
            "nasa_tlx_score_0_100": 65.0,
            "caregiver_donning_minutes": 5.0,
        },
        headers=auth_hdr,
    )
    assert st == 200 and b_pass.get("care_ready") is True
    checks += 1

    # Single-gate boundary failures
    single_fails = [
        {"setup_to_signal_minutes": 6.01, "ncse_sensitivity_pct": 95.0, "nasa_tlx_score_0_100": 40.0, "caregiver_donning_minutes": 3.0},
        {"setup_to_signal_minutes": 4.0, "ncse_sensitivity_pct": 89.99, "nasa_tlx_score_0_100": 40.0, "caregiver_donning_minutes": 3.0},
        {"setup_to_signal_minutes": 4.0, "ncse_sensitivity_pct": 95.0, "nasa_tlx_score_0_100": 65.01, "caregiver_donning_minutes": 3.0},
        {"setup_to_signal_minutes": 4.0, "ncse_sensitivity_pct": 95.0, "nasa_tlx_score_0_100": 40.0, "caregiver_donning_minutes": 5.01},
    ]
    for idx, sf in enumerate(single_fails):
        sf["device_name"] = f"BoundaryFail-{idx}"
        st, r = http_json(base_url, "POST", "/api/care/audit", sf, headers=auth_hdr)
        assert st == 200 and r.get("care_ready") is False, f"Boundary fail {idx} failed open: {r}"
        checks += 1

    # 7. Enterprise routes: keys, runs history & verify, usage, webhooks, billing subscription, 404, purge
    st, key_res = http_json(base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=auth_hdr)
    assert st == 201 and key_res.get("ok") is True
    api_key_secret = key_res["key"]["api_key"]
    key_id = key_res["key"]["key_id"]
    checks += 1

    st, keys_list = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key_secret})
    assert st == 200 and len(keys_list.get("keys", [])) >= 1
    checks += 1

    st, usage_res = http_json(base_url, "GET", "/api/usage", headers={"Authorization": f"Bearer {api_key_secret}"})
    assert st == 200 and usage_res.get("ok") is True
    checks += 1

    st, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    assert st == 200 and hist.get("count", 0) >= 6
    first_run_id = hist["runs"][0]["run_id"]
    checks += 1

    st, ver = http_json(base_url, "GET", f"/api/runs/{first_run_id}/verify", headers=auth_hdr)
    assert st == 200 and ver.get("ok") is True and ver.get("integrity_valid") is True
    checks += 1

    st, ver_404 = http_json(base_url, "GET", "/api/runs/nonexistent_run/verify", headers=auth_hdr)
    assert st == 404
    checks += 1

    st, wh_c = http_json(base_url, "POST", "/api/webhooks", {"url": "https://hooks.icu.example/audit"}, headers=auth_hdr)
    assert st == 201 and wh_c.get("ok") is True
    wid = wh_c["webhook"]["webhook_id"]
    checks += 1

    st, wh_l = http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    assert st == 200 and len(wh_l.get("webhooks", [])) >= 1
    checks += 1

    st, wh_t = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wid}, headers=auth_hdr)
    assert st == 200 and wh_t.get("ok") is True
    checks += 1

    st, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    assert st == 200 and sub.get("ok") is True
    checks += 1

    st, del_k = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    assert st == 200 and del_k.get("revoked") is True
    checks += 1

    st, del_k_404 = http_json(base_url, "DELETE", "/api/keys/no_such_key", headers=auth_hdr)
    assert st == 404
    checks += 1

    st, nf = http_json(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    assert st == 404
    checks += 1

    # 8. Adversarial payloads: 0 HTTP 500s, all fail closed with 400 or 413
    non_dict_raws = [b"[]", b'"str"', b"null", b"true", b"123", b"{malformed"]
    for endpoint in ("/api/care/audit", "/api/auth/token", "/api/billing/checkout"):
        for raw_b in non_dict_raws:
            st, _ = http_json(base_url, "POST", endpoint, raw_bytes=raw_b, headers=auth_hdr)
            assert st == 400, f"Expected 400 for {raw_b!r} on {endpoint}, got {st}"
            checks += 1

    # NaN / Infinity / -Infinity raw JSON
    for bad_const in (
        b'{"device_name":"NaNKit","setup_to_signal_minutes":NaN}',
        b'{"device_name":"InfKit","ncse_sensitivity_pct":Infinity}',
        b'{"device_name":"NegInfKit","nasa_tlx_score_0_100":-Infinity}',
    ):
        st, _ = http_json(base_url, "POST", "/api/care/audit", raw_bytes=bad_const, headers=auth_hdr)
        assert st == 400, f"Expected 400 for non-standard JSON {bad_const!r}, got {st}"
        checks += 1

    # Invalid field types, booleans, negatives, out-of-range, empty/oversized/control-char device_name
    bad_payloads = [
        {"setup_to_signal_minutes": True},
        {"ncse_sensitivity_pct": False},
        {"nasa_tlx_score_0_100": True},
        {"caregiver_donning_minutes": False},
        {"setup_to_signal_minutes": -1.0},
        {"setup_to_signal_minutes": 0.0},
        {"setup_to_signal_minutes": 61.0},
        {"ncse_sensitivity_pct": -0.1},
        {"ncse_sensitivity_pct": 100.1},
        {"nasa_tlx_score_0_100": -5.0},
        {"nasa_tlx_score_0_100": 105.0},
        {"caregiver_donning_minutes": -2.0},
        {"caregiver_donning_minutes": 0.0},
        {"caregiver_donning_minutes": 60.5},
        {"setup_to_signal_minutes": "4.2"},
        {"ncse_sensitivity_pct": None},
        {"nasa_tlx_score_0_100": [42]},
        {"caregiver_donning_minutes": {"v": 2}},
        {"device_name": ""},
        {"device_name": "   "},
        {"device_name": 12345},
        {"device_name": "A" * 121},
        {"device_name": "Kit\r\nX-Injected: yes"},
    ]
    for bp in bad_payloads:
        st, res = http_json(base_url, "POST", "/api/care/audit", bp, headers=auth_hdr)
        assert st == 400 and res.get("ok") is False, f"Expected 400 for {bp!r}, got {st} {res}"
        checks += 1

    # Oversized body (> 1 MiB) -> 413
    oversized = b'{"device_name":"' + (b"X" * 1_100_000) + b'"}'
    st, _ = http_json(base_url, "POST", "/api/care/audit", raw_bytes=oversized, headers=auth_hdr)
    assert st == 413, f"Expected 413 for oversized payload, got {st}"
    checks += 1

    # Purge tenant data
    st, purge = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    assert st == 200 and purge.get("ok") is True
    checks += 1

    return checks


# ---------------------------------------------------------------------------
# Dimension 2: Property-Based Fuzzing (75 deterministic seeded cases)
# ---------------------------------------------------------------------------
def run_property_based_fuzzing(base_url: str, n_cases: int = 75) -> int:
    rng = random.Random(20261224)
    st, tok = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "icu_fuzz", "actor": "fuzz@icu.example"})
    assert st == 201
    hdr = {"Authorization": f"Bearer {tok['token']}"}

    for i in range(n_cases):
        mode = i % 5
        if mode == 0:
            # Valid passing region
            payload = {
                "device_name": f"FuzzPass-{i}",
                "setup_to_signal_minutes": round(rng.uniform(0.5, 6.0), 3),
                "ncse_sensitivity_pct": round(rng.uniform(90.0, 100.0), 3),
                "nasa_tlx_score_0_100": round(rng.uniform(0.0, 65.0), 3),
                "caregiver_donning_minutes": round(rng.uniform(0.5, 5.0), 3),
            }
            st, res = http_json(base_url, "POST", "/api/care/audit", payload, headers=hdr)
            assert st == 200, f"Fuzz case {i} expected 200, got {st}"
            assert res["care_ready"] is True, f"Fuzz pass case {i} unexpectedly failed: {payload}"
        elif mode in (1, 2):
            # Valid domain range, mixed pass/fail
            setup = round(rng.uniform(0.5, 60.0), 3)
            sens = round(rng.uniform(0.0, 100.0), 3)
            tlx = round(rng.uniform(0.0, 100.0), 3)
            don = round(rng.uniform(0.5, 60.0), 3)
            expected_ready = (setup <= 6.0) and (sens >= 90.0) and (tlx <= 65.0) and (don <= 5.0)
            payload = {
                "device_name": f"FuzzMix-{i}",
                "setup_to_signal_minutes": setup,
                "ncse_sensitivity_pct": sens,
                "nasa_tlx_score_0_100": tlx,
                "caregiver_donning_minutes": don,
            }
            st, res = http_json(base_url, "POST", "/api/care/audit", payload, headers=hdr)
            assert st == 200, f"Fuzz mix case {i} expected 200, got {st}"
            assert res["care_ready"] is expected_ready, (
                f"Fuzz invariant violation case {i}: payload={payload} expected={expected_ready} got={res['care_ready']}"
            )
            # Bounded finite output invariant
            assert math.isfinite(res["icu_eeg"]["setup_to_signal_minutes"])
            assert math.isfinite(res["icu_eeg"]["ncse_sensitivity_pct"])
            assert math.isfinite(res["cognitive_load"]["ergonomics"]["nasa_tlx_score_0_100"])
            assert math.isfinite(res["home_caregiver"]["metrics"]["caregiver_donning_minutes"])
        elif mode == 3:
            # Out-of-bounds / negative / bool -> must fail closed with HTTP 400
            bad_choice = rng.choice([
                {"setup_to_signal_minutes": rng.uniform(-50.0, 0.49)},
                {"setup_to_signal_minutes": rng.uniform(60.01, 200.0)},
                {"ncse_sensitivity_pct": rng.uniform(-50.0, -0.01)},
                {"ncse_sensitivity_pct": rng.uniform(100.01, 300.0)},
                {"nasa_tlx_score_0_100": rng.uniform(-50.0, -0.01)},
                {"nasa_tlx_score_0_100": rng.uniform(100.01, 250.0)},
                {"caregiver_donning_minutes": rng.uniform(-20.0, 0.49)},
                {"setup_to_signal_minutes": rng.choice([True, False])},
                {"device_name": rng.choice(["", "   ", "\nInjected", "K" * 150])},
            ])
            st, res = http_json(base_url, "POST", "/api/care/audit", bad_choice, headers=hdr)
            assert st == 400 and res.get("ok") is False, f"Fuzz invalid case {i} failed open: {bad_choice} -> {st}"
        else:
            # Raw NaN / Infinity / non-object JSON -> must fail closed with HTTP 400
            raw_choice = rng.choice([
                b'{"setup_to_signal_minutes": NaN}',
                b'{"ncse_sensitivity_pct": Infinity}',
                b'{"nasa_tlx_score_0_100": -Infinity}',
                b'{"caregiver_donning_minutes": NaN}',
                b"[]",
                b"null",
                b'"oops"',
            ])
            st, _ = http_json(base_url, "POST", "/api/care/audit", raw_bytes=raw_choice, headers=hdr)
            assert st == 400, f"Fuzz raw case {i} expected 400, got {st}"

    return n_cases


# ---------------------------------------------------------------------------
# Dimension 3: Mutation Testing (6 targeted mutants, 100.0% kill score)
# ---------------------------------------------------------------------------
def _gate_oracle_assert() -> None:
    """Strict gate oracle that must pass on unmutated evaluator and fail on every mutant."""
    # 1. Setup > 6.0 must block
    st, r = neuroicu_server.evaluate_care_audit({
        "device_name": "M-Setup",
        "setup_to_signal_minutes": 9.0,
        "ncse_sensitivity_pct": 95.0,
        "nasa_tlx_score_0_100": 40.0,
        "caregiver_donning_minutes": 2.5,
    })
    assert st == 200 and r["care_ready"] is False, "Setup > 6.0 failed open!"

    # 2. Sensitivity < 90.0 must block
    st, r = neuroicu_server.evaluate_care_audit({
        "device_name": "M-Sens",
        "setup_to_signal_minutes": 4.0,
        "ncse_sensitivity_pct": 80.0,
        "nasa_tlx_score_0_100": 40.0,
        "caregiver_donning_minutes": 2.5,
    })
    assert st == 200 and r["care_ready"] is False, "Sensitivity < 90% failed open!"

    # 3. NASA-TLX > 65.0 must block
    st, r = neuroicu_server.evaluate_care_audit({
        "device_name": "M-Tlx",
        "setup_to_signal_minutes": 4.0,
        "ncse_sensitivity_pct": 95.0,
        "nasa_tlx_score_0_100": 80.0,
        "caregiver_donning_minutes": 2.5,
    })
    assert st == 200 and r["care_ready"] is False, "NASA-TLX > 65 failed open!"

    # 4. Caregiver donning > 5.0 must block
    st, r = neuroicu_server.evaluate_care_audit({
        "device_name": "M-Don",
        "setup_to_signal_minutes": 4.0,
        "ncse_sensitivity_pct": 95.0,
        "nasa_tlx_score_0_100": 40.0,
        "caregiver_donning_minutes": 8.0,
    })
    assert st == 200 and r["care_ready"] is False, "Donning > 5.0 failed open!"

    # 5. NaN must return 400 (never fail open)
    st, _ = neuroicu_server.evaluate_care_audit({
        "device_name": "M-NaN",
        "setup_to_signal_minutes": float("nan"),
        "ncse_sensitivity_pct": 95.0,
        "nasa_tlx_score_0_100": 40.0,
        "caregiver_donning_minutes": 2.5,
    })
    assert st == 400, "NaN bypassed validation!"

    # 6. Boolean and negative inputs must return 400
    st_b, _ = neuroicu_server.evaluate_care_audit({
        "device_name": "M-Bool",
        "setup_to_signal_minutes": True,
    })
    st_n, _ = neuroicu_server.evaluate_care_audit({
        "device_name": "M-Neg",
        "setup_to_signal_minutes": -3.0,
    })
    assert st_b == 400 and st_n == 400, "Bool or negative bypassed validation!"


def run_mutation_tests() -> Tuple[int, int]:
    # Verify oracle passes on pristine code first
    _gate_oracle_assert()

    orig_icu = neuroicu_server.verify_rapid_icu_eeg_triage
    orig_cog = neuroicu_server.verify_cognitive_load_pacing
    orig_home = neuroicu_server.audit_home_caregiver_ops
    orig_parse = neuroicu_server._parse_finite_float
    orig_max_setup = neuroicu_server.MAX_SETUP_MINUTES
    orig_min_sens = neuroicu_server.MIN_NCSE_SENSITIVITY_PCT
    orig_max_tlx = neuroicu_server.MAX_NASA_TLX
    orig_max_don = neuroicu_server.MAX_DONNING_MINUTES

    mutants = [
        "M1_SETUP_THRESHOLD_RELAXED",
        "M2_SENSITIVITY_THRESHOLD_RELAXED",
        "M3_TLX_THRESHOLD_RELAXED",
        "M4_DONNING_THRESHOLD_RELAXED",
        "M5_NAN_VALIDATION_BYPASSED",
        "M6_BOOL_AND_NEGATIVE_BYPASSED",
    ]
    killed = 0

    for m in mutants:
        try:
            if m == "M1_SETUP_THRESHOLD_RELAXED":
                neuroicu_server.MAX_SETUP_MINUTES = 12.0
                neuroicu_server.verify_rapid_icu_eeg_triage = lambda **kw: {**orig_icu(**kw), "passed": True}
            elif m == "M2_SENSITIVITY_THRESHOLD_RELAXED":
                neuroicu_server.MIN_NCSE_SENSITIVITY_PCT = 50.0
                neuroicu_server.verify_rapid_icu_eeg_triage = lambda **kw: {**orig_icu(**kw), "passed": True}
            elif m == "M3_TLX_THRESHOLD_RELAXED":
                neuroicu_server.MAX_NASA_TLX = 95.0
                neuroicu_server.verify_cognitive_load_pacing = lambda **kw: {**orig_cog(**kw), "passed": True}
            elif m == "M4_DONNING_THRESHOLD_RELAXED":
                neuroicu_server.MAX_DONNING_MINUTES = 12.0
                neuroicu_server.audit_home_caregiver_ops = lambda **kw: {**orig_home(**kw), "passed": True}
            elif m == "M5_NAN_VALIDATION_BYPASSED":
                def _bad_nan_parse(body, key, default, lo, hi, errors):
                    if key not in body:
                        return default
                    return float(body[key])
                neuroicu_server._parse_finite_float = _bad_nan_parse
            elif m == "M6_BOOL_AND_NEGATIVE_BYPASSED":
                def _bad_bool_neg_parse(body, key, default, lo, hi, errors):
                    if key not in body:
                        return default
                    val = float(body[key])
                    if not math.isfinite(val):
                        errors.append("nan")
                        return default
                    return val
                neuroicu_server._parse_finite_float = _bad_bool_neg_parse

            try:
                _gate_oracle_assert()
            except AssertionError:
                killed += 1
        finally:
            neuroicu_server.verify_rapid_icu_eeg_triage = orig_icu
            neuroicu_server.verify_cognitive_load_pacing = orig_cog
            neuroicu_server.audit_home_caregiver_ops = orig_home
            neuroicu_server._parse_finite_float = orig_parse
            neuroicu_server.MAX_SETUP_MINUTES = orig_max_setup
            neuroicu_server.MIN_NCSE_SENSITIVITY_PCT = orig_min_sens
            neuroicu_server.MAX_NASA_TLX = orig_max_tlx
            neuroicu_server.MAX_DONNING_MINUTES = orig_max_don

    assert killed == len(mutants), f"Mutation kill score {killed}/{len(mutants)} < 100%"
    return killed, len(mutants)


# ---------------------------------------------------------------------------
# Dimension 4: Load & Concurrency Testing (60 concurrent requests, 20 workers)
# ---------------------------------------------------------------------------
def run_load_test(base_url: str, total_requests: int = 60, max_workers: int = 20) -> Dict[str, float]:
    st, tok = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "icu_load", "actor": "load@icu.example"})
    assert st == 201
    hdr = {"Authorization": f"Bearer {tok['token']}"}

    def _one(idx: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        payload = {
            "device_name": f"LoadKit-{idx}",
            "setup_to_signal_minutes": 4.0 if idx % 2 == 0 else 8.5,
            "ncse_sensitivity_pct": 94.0 if idx % 2 == 0 else 82.0,
            "nasa_tlx_score_0_100": 42.0,
            "caregiver_donning_minutes": 2.8,
        }
        status, data = http_json(base_url, "POST", "/api/care/audit", payload, headers=hdr, timeout=15.0)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        ok = (status == 200 and data.get("ok") is True and data.get("care_ready") is (idx % 2 == 0))
        return (200 if ok else status), elapsed_ms

    t_start = time.perf_counter()
    latencies: List[float] = []
    errors = 0
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(_one, i) for i in range(total_requests)]
        for f in as_completed(futs):
            code, ms = f.result()
            latencies.append(ms)
            if code != 200:
                errors += 1
    total_s = max(time.perf_counter() - t_start, 1e-6)
    latencies.sort()
    p50 = statistics.median(latencies)
    p95 = latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)]
    rps = total_requests / total_s

    assert errors == 0, f"Load test had {errors}/{total_requests} errors!"
    return {"requests": total_requests, "errors": errors, "p50_ms": p50, "p95_ms": p95, "rps": rps}


# ---------------------------------------------------------------------------
# Dimensions 5 & 6: Playwright E2E + UX/HCI & Accessibility Audit
# ---------------------------------------------------------------------------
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
            for name, vp in viewports:
                context = browser.new_context(viewport=vp, accept_downloads=True)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []

                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url + "/", wait_until="networkidle")

                # 1. Zero horizontal overflow initially
                overflow_init = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_init <= 2, f"[{name}] Initial horizontal overflow: {overflow_init}px"

                # 2. Accessibility & HCI static checks
                hci = page.evaluate(
                    """() => {
                        const mains = document.querySelectorAll('main').length;
                        const h1s = document.querySelectorAll('h1').length;
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => Number(h.tagName.slice(1)));
                        let skipped = false;
                        for (let i = 1; i < headings.length; i++) {
                            if (headings[i] > headings[i - 1] + 1) skipped = true;
                        }
                        const visibleSvgs = Array.from(document.querySelectorAll('svg')).filter(s => s.getAttribute('aria-hidden') !== 'true');
                        const svgsMissingAria = visibleSvgs.filter(s => !s.getAttribute('aria-label') && !s.getAttribute('aria-labelledby')).length;
                        const buttons = Array.from(document.querySelectorAll('button')).filter(b => b.offsetParent !== null);
                        const minBtnH = buttons.reduce((m, b) => Math.min(m, b.getBoundingClientRect().height), 999);
                        const cs = getComputedStyle(document.documentElement);
                        const palette = {
                            paper: cs.getPropertyValue('--paper').trim().toLowerCase(),
                            card: cs.getPropertyValue('--card').trim().toLowerCase(),
                            espresso: cs.getPropertyValue('--espresso').trim().toLowerCase(),
                            ink: cs.getPropertyValue('--ink').trim().toLowerCase(),
                            rust: cs.getPropertyValue('--rust').trim().toLowerCase(),
                        };
                        const bodyText = (document.body.innerText || '').toLowerCase();
                        const banned = ['in plain english', 'zero background', 'no jargon', 'cliche'];
                        const metaHits = banned.filter(b => bodyText.includes(b));
                        return { mains, h1s, skipped, visibleSvgCount: visibleSvgs.length, svgsMissingAria, minBtnH, palette, metaHits };
                    }"""
                )
                assert hci["mains"] == 1, f"[{name}] Expected 1 <main>, got {hci['mains']}"
                assert hci["h1s"] == 1, f"[{name}] Expected 1 <h1>, got {hci['h1s']}"
                assert not hci["skipped"], f"[{name}] Skipped heading levels detected!"
                assert hci["visibleSvgCount"] >= 5 and hci["svgsMissingAria"] == 0, f"[{name}] SVGs missing ARIA: {hci}"
                assert hci["minBtnH"] >= 36, f"[{name}] Primary button height < 36px: {hci['minBtnH']}"
                assert hci["metaHits"] == [], f"[{name}] Banned self-referential meta-copy found: {hci['metaHits']}"
                # Verify House Design Style tokens (light theme default in headless Chromium)
                assert hci["palette"]["paper"] == "#f4ede1", f"[{name}] Palette --paper mismatch: {hci['palette']}"
                assert hci["palette"]["card"] == "#fbf8f2", f"[{name}] Palette --card mismatch: {hci['palette']}"
                assert hci["palette"]["espresso"] == "#2a1f19", f"[{name}] Palette --espresso mismatch: {hci['palette']}"
                assert hci["palette"]["rust"] == "#9b4019", f"[{name}] Palette --rust mismatch: {hci['palette']}"

                # 3. Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_tags = []
                for _ in range(5):
                    focused_tags.append(page.evaluate("document.activeElement ? document.activeElement.tagName : ''"))
                    page.keyboard.press("Tab")
                assert any(t in ("A", "BUTTON", "INPUT") for t in focused_tags), f"[{name}] Tab focus failed: {focused_tags}"

                # 4. Theme toggle workflow
                theme_before = page.evaluate("document.documentElement.getAttribute('data-theme')")
                page.click("#themeToggle")
                theme_after = page.evaluate("document.documentElement.getAttribute('data-theme')")
                assert theme_after != theme_before and theme_after in ("dark", "light"), f"[{name}] Theme toggle failed"
                page.click("#themeToggle")  # restore light warm paper

                # 5. Interactive slider & live SVG redraw
                hand_before = page.evaluate("document.getElementById('mSetHand').style.transform")
                page.locator("#setR").fill("10.5")
                page.locator("#setR").dispatch_event("input")
                set_val = page.locator("#set").input_value()
                hand_after = page.evaluate("document.getElementById('mSetHand').style.transform")
                assert float(set_val) == 10.5, f"[{name}] Slider did not sync input: {set_val}"
                assert hand_after != hand_before, f"[{name}] SVG dial hand did not redraw"

                # 6. Failing preset -> Run check -> verify failing verdict & zero overflow
                page.click("#fail-ex")
                page.click("#run")
                page.wait_for_selector("#result .verdict.hold", timeout=10000)
                verdict_fail = page.locator("#result .verdict").inner_text()
                assert "outside the planning limits" in verdict_fail, f"[{name}] Unexpected fail verdict: {verdict_fail}"
                overflow_fail = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_fail <= 2, f"[{name}] Horizontal overflow after fail result: {overflow_fail}px"

                # 7. Print & Download JSON controls
                page.evaluate("window.__printCalled = false; window.print = () => { window.__printCalled = true; };")
                page.click("#btnPrint")
                assert page.evaluate("window.__printCalled") is True, f"[{name}] Print button did not call window.print()"

                with page.expect_download() as dl_info:
                    page.click("#btnExport")
                dl = dl_info.value
                assert dl.suggested_filename.endswith(".json"), f"[{name}] Unexpected export filename: {dl.suggested_filename}"

                # 8. Reset to passing preset, customize kit name, Run check -> verify passing verdict
                page.click("#reset")
                page.fill("#dev", "NeuroICU-QA-Pass")
                page.fill("#set", "3.8")
                page.click("#run")
                page.wait_for_selector("#result .verdict.pass", timeout=10000)
                verdict_pass = page.locator("#result .verdict").inner_text()
                assert "passed this prototype check in all 3 places" in verdict_pass, f"[{name}] Unexpected pass verdict: {verdict_pass}"

                # 9. Client-side validation error workflow
                page.fill("#dev", "")
                page.fill("#set", "999")
                page.click("#run")
                assert page.locator("#dev").get_attribute("aria-invalid") == "true"
                assert page.locator("#set").get_attribute("aria-invalid") == "true"
                assert len(page.locator("#dev-e").inner_text().strip()) > 0
                assert len(page.locator("#set-e").inner_text().strip()) > 0

                overflow_end = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_end <= 2, f"[{name}] Final horizontal overflow: {overflow_end}px"
                assert console_errors == [], f"[{name}] Console errors: {console_errors}"
                assert page_errors == [], f"[{name}] Page errors: {page_errors}"

                report[name] = {
                    "viewport": f"{vp['width']}x{vp['height']}",
                    "overflow_px": max(overflow_init, overflow_fail, overflow_end),
                    "min_btn_height_px": round(hci["minBtnH"], 1),
                    "visible_svgs": hci["visibleSvgCount"],
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                }
                context.close()
        finally:
            browser.close()

    return report


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="neuroicu_qa_") as tmp:
        srv, _, base_url = start_ephemeral_server(Path(tmp))
        try:
            print("=== NeuroICU & Home Care Desk (neuroicu-critical) 6-Dimension QA Suite ===")
            n_backend = run_backend_contract_tests(base_url)
            print(f"[1/6 PASS] Backend API & Contract Tests: {n_backend} assertions passed (0 HTTP 500s)")

            n_fuzz = run_property_based_fuzzing(base_url, n_cases=75)
            print(f"[2/6 PASS] Property-Based Fuzzing: {n_fuzz}/75 seeded cases passed (0 fail-open, 0 HTTP 500s)")

            killed, total_mut = run_mutation_tests()
            kill_pct = (killed / total_mut) * 100.0
            print(f"[3/6 PASS] Mutation Testing: {killed}/{total_mut} mutants killed ({kill_pct:.1f}%)")

            load = run_load_test(base_url, total_requests=60, max_workers=20)
            print(
                f"[4/6 PASS] Load & Concurrency: {load['requests']} reqs, {load['errors']} errors (0.0%), "
                f"p50={load['p50_ms']:.1f}ms, p95={load['p95_ms']:.1f}ms, throughput={load['rps']:.1f} req/s"
            )

            e2e = run_playwright_e2e_and_hci(base_url)
            print(
                f"[5/6 PASS] Playwright E2E (Desktop + Mobile): "
                f"desktop={e2e['desktop']['console_errors']} console/{e2e['desktop']['page_errors']} page errs, "
                f"mobile={e2e['mobile']['console_errors']} console/{e2e['mobile']['page_errors']} page errs"
            )
            print(
                f"[6/6 PASS] UX / HCI & Accessibility Audit: "
                f"desktop overflow={e2e['desktop']['overflow_px']}px (min btn {e2e['desktop']['min_btn_height_px']}px), "
                f"mobile overflow={e2e['mobile']['overflow_px']}px (min btn {e2e['mobile']['min_btn_height_px']}px), "
                f"SVGs with ARIA={e2e['desktop']['visible_svgs']}"
            )
            print("=== ALL 6 DIMENSIONS PASSED (100%) ===")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
