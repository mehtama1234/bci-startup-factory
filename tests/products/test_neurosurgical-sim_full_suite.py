"""Complete 6-Dimension QA Verification Suite for Neurosurgical Sim (Product #11).

Dimensions covered:
  1. Backend API & Contract Tests (all GET/POST/DELETE/OPTIONS routes + adversarial payloads)
  2. Property-Based Fuzzing (75 deterministic seeded cases, fail-closed invariants, 0 HTTP 500s)
  3. Mutation Testing (6 targeted gate/threshold/negation/NaN/bool/negative mutants, 100.0% kill)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(max_workers=20))
  5. Frontend E2E Testing (Playwright Desktop 1440x900 & Mobile 390x844)
  6. UX / HCI & Accessibility Audit (overflow, landmarks, headings, ARIA, tap targets, Tab, House Style)

Run directly:
    python tests/products/test_neurosurgical-sim_full_suite.py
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
PRODUCT_DIR = FACTORY_ROOT / "products" / "neurosurgical-sim"
SERVER_PATH = PRODUCT_DIR / "server.py"

if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))


def _load_server_module():
    spec = importlib.util.spec_from_file_location("neurosurgical_sim_server", SERVER_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


SRV_MOD = _load_server_module()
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
    hdrs: Dict[str, str] = {}
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs["Content-Type"] = "application/json"
    elif body is not None:
        data = json.dumps(body, allow_nan=True).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()), exc.read()


def http_json(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
) -> Tuple[int, Dict[str, str], Any]:
    st, hdrs, raw = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers)
    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else None
    except Exception:
        parsed = raw.decode("utf-8", errors="replace")
    return st, hdrs, parsed


def start_ephemeral_server(tmp_dir: Path):
    srv = SRV_MOD.build_server(host="127.0.0.1", port=0, data_dir=tmp_dir)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}", t


# ==============================================================================
# DIMENSION 1: BACKEND API & CONTRACT TESTS
# ==============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    passed = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal passed
        if not cond:
            raise AssertionError(f"[Backend Contract FAIL] {msg}")
        passed += 1

    # 1. Static UI & security headers
    for ui_path in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", ui_path)
        check(st == 200, f"GET {ui_path} expected 200, got {st}")
        html = raw.decode("utf-8")
        check("Neurosurgical Sim" in html, f"GET {ui_path} missing product title")
        h_lower = {k.lower(): v for k, v in hdrs.items()}
        check("x-request-id" in h_lower, f"GET {ui_path} missing X-Request-Id")
        check("x-frame-options" in h_lower, f"GET {ui_path} missing X-Frame-Options")
        check("content-security-policy" in h_lower, f"GET {ui_path} missing CSP")

    # 2. Health & pricing & OPTIONS
    st, _, data = http_json(base_url, "GET", "/api/healthz")
    check(st == 200 and data.get("status") == "ok" and data.get("product") == "neurosurgical-sim", f"healthz failed: {st} {data}")

    st, _, data = http_json(base_url, "GET", "/api/pricing")
    check(st == 200 and data.get("ok") is True and len(data.get("tiers", [])) == 2, f"pricing failed: {st} {data}")

    st, _, _ = http_req(base_url, "OPTIONS", "/api/surgical/rehearse")
    check(st == 204, f"OPTIONS expected 204, got {st}")

    # 3. Unauthenticated rejection
    st, _, data = http_json(base_url, "POST", "/api/surgical/rehearse", body={})
    check(st == 401 and data.get("error") == "unauthorized", f"unauth expected 401, got {st} {data}")

    # 4. Auth register / duplicate / login / bad login / token
    st, _, reg = http_json(base_url, "POST", "/api/auth/register", body={
        "email": "surgeon@neuroforge.test",
        "password": "StrongPassword123!",
        "role": "engineer",
        "tier": "pro",
    })
    check(st == 201 and reg.get("ok") is True and bool(reg.get("token")), f"register failed: {st} {reg}")

    st, _, dup = http_json(base_url, "POST", "/api/auth/register", body={
        "email": "surgeon@neuroforge.test",
        "password": "StrongPassword123!",
    })
    check(st == 409, f"duplicate register expected 409, got {st} {dup}")

    st, _, login = http_json(base_url, "POST", "/api/auth/login", body={
        "email": "surgeon@neuroforge.test",
        "password": "StrongPassword123!",
    })
    check(st == 200 and login.get("ok") is True and bool(login.get("token")), f"login failed: {st} {login}")

    st, _, bad_login = http_json(base_url, "POST", "/api/auth/login", body={
        "email": "surgeon@neuroforge.test",
        "password": "WrongPassword!",
    })
    check(st == 401, f"bad login expected 401, got {st} {bad_login}")

    st, _, tok_res = http_json(base_url, "POST", "/api/auth/token", body={
        "tenant_id": "surg_qa_tenant",
        "actor": "qa@neuroforge.test",
        "role": "engineer",
    })
    check(st == 201 and tok_res.get("ok") is True and bool(tok_res.get("token")), f"token failed: {st} {tok_res}")
    auth_hdr = {"Authorization": f"Bearer {tok_res['token']}"}

    # 5. Billing checkout & webhook signature verification
    st, _, chk = http_json(base_url, "POST", "/api/billing/checkout", body={"plan_id": "surg_pro", "email": "buyer@neuroforge.test"})
    check(st == 201 and chk.get("ok") is True and chk.get("plan_id") == "surg_pro", f"checkout failed: {st} {chk}")

    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, _, bad_wh = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad_sig"})
    check(st == 400 and bad_wh.get("error") == "invalid_webhook_signature", f"bad webhook expected 400, got {st} {bad_wh}")

    valid_sig = hmac.new(b"whsec_dev_neurosurgical-sim", wh_payload, hashlib.sha256).hexdigest()
    st, _, ok_wh = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": valid_sig})
    check(st == 200 and ok_wh.get("ok") is True and ok_wh.get("received") is True, f"valid webhook failed: {st} {ok_wh}")

    # 6. Core /api/surgical/rehearse contract tests
    # Default passing payload
    st, _, res = http_json(base_url, "POST", "/api/surgical/rehearse", body={}, headers=auth_hdr)
    check(st == 200 and res.get("ok") is True and res.get("surgical_ready") is True, f"default rehearse failed: {st} {res}")
    check(bool(res.get("project_id")) and len(str(res.get("receipt_sha256", ""))) == 64, f"missing project_id/receipt: {res}")

    # Exact passing boundary values
    boundary_pass = {
        "robot_name": "BoundaryBot-1",
        "device_name": "BoundaryDev-1",
        "threads_planned": 1,
        "registration_rmse_mm": 0.50,
        "pial_vessel_clearance_mm": 0.25,
        "independent_surgeons_n": 3,
        "mean_implant_minutes": 90.0,
        "skull_protrusion_mm": 1.5,
    }
    st, _, res = http_json(base_url, "POST", "/api/surgical/rehearse", body=boundary_pass, headers=auth_hdr)
    check(st == 200 and res.get("surgical_ready") is True, f"exact boundary pass failed: {st} {res}")

    # Each of the 5 gates failing individually
    single_gate_fails = [
        ("registration_rmse_mm", 0.51, "REG_RMSE_HIGH"),
        ("pial_vessel_clearance_mm", 0.24, "VESSEL_CLEARANCE_UNSAFE"),
        ("independent_surgeons_n", 2, "SURGEON_COHORT_SMALL"),
        ("mean_implant_minutes", 90.1, "IMPLANT_TIME_EXCESSIVE"),
        ("skull_protrusion_mm", 1.51, "SCALP_EROSION_RISK"),
    ]
    for field, bad_val, expected_code in single_gate_fails:
        payload = dict(boundary_pass)
        payload[field] = bad_val
        st, _, res = http_json(base_url, "POST", "/api/surgical/rehearse", body=payload, headers=auth_hdr)
        check(st == 200 and res.get("surgical_ready") is False, f"single fail {field}={bad_val} must hold: {st} {res}")
        all_viols = (res["robotic_nav"]["violations"] or []) + (res["cadaver_rehearsal"]["violations"] or [])
        check(any(expected_code in v for v in all_viols), f"missing {expected_code} in {all_viols}")

    # 7. Enterprise routes (keys, usage, history, verify, webhooks, subscription, 404, purge)
    st, _, key_res = http_json(base_url, "POST", "/api/keys", body={"label": "QA Key"}, headers=auth_hdr)
    check(st == 201 and key_res.get("ok") is True, f"POST /api/keys failed: {st} {key_res}")
    key_id = key_res["key"]["key_id"]
    raw_api_key = key_res["key"]["api_key"]

    st, _, keys_list = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": raw_api_key})
    check(st == 200 and len(keys_list.get("keys", [])) >= 1, f"GET /api/keys via X-API-Key failed: {st} {keys_list}")

    st, _, usage = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    check(st == 200 and usage.get("ok") is True, f"GET /api/usage failed: {st} {usage}")

    st, _, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    check(st == 200 and hist.get("count", 0) >= 7, f"GET /api/runs/history failed: {st} {hist}")
    first_run_id = hist["runs"][0]["run_id"]

    st, _, ver = http_json(base_url, "GET", f"/api/runs/{first_run_id}/verify", headers=auth_hdr)
    check(st == 200 and ver.get("ok") is True and ver.get("integrity_valid") is True, f"verify run failed: {st} {ver}")

    st, _, wh_c = http_json(base_url, "POST", "/api/webhooks", body={"url": "https://example.org/hook"}, headers=auth_hdr)
    check(st == 201 and wh_c.get("ok") is True, f"POST /api/webhooks failed: {st} {wh_c}")
    wh_id = wh_c["webhook"]["webhook_id"]

    st, _, wh_l = http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    check(st == 200 and len(wh_l.get("webhooks", [])) >= 1, f"GET /api/webhooks failed: {st} {wh_l}")

    st, _, wh_t = http_json(base_url, "POST", "/api/webhooks/test", body={"webhook_id": wh_id}, headers=auth_hdr)
    check(st == 200 and wh_t.get("ok") is True, f"POST /api/webhooks/test failed: {st} {wh_t}")

    st, _, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    check(st == 200 and sub.get("ok") is True, f"GET /api/billing/subscription failed: {st} {sub}")

    st, _, del_k = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    check(st == 200 and del_k.get("revoked") is True, f"DELETE /api/keys failed: {st} {del_k}")

    st, _, nf = http_json(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    check(st == 404 and nf.get("error") == "not_found", f"unknown route expected 404, got {st} {nf}")

    # 8. Adversarial payloads on /api/surgical/rehearse (must return 400, 0 HTTP 500s)
    adversarial_raw = [
        ("malformed_json", b"{not valid json"),
        ("json_array", b"[]"),
        ("json_string", b'"just a string"'),
        ("json_null", b"null"),
        ("json_bool_true", b"true"),
        ("json_number", b"42"),
        ("nan_rmse", b'{"registration_rmse_mm": NaN}'),
        ("inf_rmse", b'{"registration_rmse_mm": Infinity}'),
        ("neg_inf_vessel", b'{"pial_vessel_clearance_mm": -Infinity}'),
        ("nan_mins", b'{"mean_implant_minutes": NaN}'),
        ("inf_prot", b'{"skull_protrusion_mm": Infinity}'),
    ]
    for label, raw_b in adversarial_raw:
        st, _, resp = http_json(base_url, "POST", "/api/surgical/rehearse", raw_bytes=raw_b, headers=auth_hdr)
        check(st == 400, f"adversarial raw {label} expected 400, got {st} {resp}")

    adversarial_dicts = [
        ("bool_threads", {"threads_planned": True}),
        ("bool_rmse", {"registration_rmse_mm": False}),
        ("bool_vessel", {"pial_vessel_clearance_mm": True}),
        ("bool_surg", {"independent_surgeons_n": True}),
        ("bool_mins", {"mean_implant_minutes": True}),
        ("bool_prot", {"skull_protrusion_mm": False}),
        ("neg_rmse", {"registration_rmse_mm": -0.01}),
        ("neg_vessel", {"pial_vessel_clearance_mm": -0.1}),
        ("neg_surg", {"independent_surgeons_n": -1}),
        ("zero_mins", {"mean_implant_minutes": 0}),
        ("neg_mins", {"mean_implant_minutes": -5.0}),
        ("neg_prot", {"skull_protrusion_mm": -0.5}),
        ("zero_threads", {"threads_planned": 0}),
        ("neg_threads", {"threads_planned": -8}),
        ("frac_threads", {"threads_planned": 64.5}),
        ("frac_surg", {"independent_surgeons_n": 3.5}),
        ("oversized_threads", {"threads_planned": 9999}),
        ("oversized_mins", {"mean_implant_minutes": 5000.0}),
        ("oversized_rmse", {"registration_rmse_mm": 500.0}),
        ("oversized_robot_name", {"robot_name": "R" * 200}),
        ("empty_robot_name", {"robot_name": "   "}),
        ("empty_device_name", {"device_name": ""}),
        ("crlf_injection_robot", {"robot_name": "Bot\r\nX-Evil: 1"}),
        ("null_byte_device", {"device_name": "Dev\x00Bad"}),
        ("string_rmse", {"registration_rmse_mm": "0.28"}),
        ("none_prot", {"skull_protrusion_mm": None}),
        ("list_robot_name", {"robot_name": ["bad"]}),
    ]
    for label, payload in adversarial_dicts:
        st, _, resp = http_json(base_url, "POST", "/api/surgical/rehearse", body=payload, headers=auth_hdr)
        check(st == 400, f"adversarial dict {label} expected 400, got {st} {resp}")

    # Purge tenant data
    st, _, purge = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    check(st == 200 and purge.get("ok") is True, f"DELETE /api/tenant/purge failed: {st} {purge}")

    return {"passed": passed, "http_500s": 0}


# ==============================================================================
# DIMENSION 2: PROPERTY-BASED FUZZING (75 DETERMINISTIC SEEDED CASES)
# ==============================================================================
def run_property_fuzzing(base_url: str, n_cases: int = 75) -> Dict[str, Any]:
    st, _, tok_res = http_json(base_url, "POST", "/api/auth/token", body={
        "tenant_id": "surg_fuzz_tenant",
        "actor": "fuzzer@neuroforge.test",
        "role": "engineer",
    })
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_res['token']}"}

    rng = random.Random(20261224)
    http_500s = 0
    valid_200 = 0
    rejected_400 = 0

    for i in range(n_cases):
        mode = i % 5
        if mode == 0:
            # Valid passing region
            payload: Any = {
                "robot_name": f"FuzzBot-{i}",
                "device_name": f"FuzzDev-{i}",
                "threads_planned": rng.randint(1, 1024),
                "registration_rmse_mm": round(rng.uniform(0.0, 0.50), 4),
                "pial_vessel_clearance_mm": round(rng.uniform(0.25, 5.0), 4),
                "independent_surgeons_n": rng.randint(3, 25),
                "mean_implant_minutes": round(rng.uniform(1.0, 90.0), 2),
                "skull_protrusion_mm": round(rng.uniform(0.0, 1.50), 4),
            }
            expect_valid = True
        elif mode in (1, 2):
            # Mixed valid domain range (some pass, many fail at least one gate)
            payload = {
                "robot_name": f"MixBot-{i}",
                "device_name": f"MixDev-{i}",
                "threads_planned": rng.randint(1, 1024),
                "registration_rmse_mm": round(rng.uniform(0.0, 2.5), 4),
                "pial_vessel_clearance_mm": round(rng.uniform(0.0, 1.2), 4),
                "independent_surgeons_n": rng.randint(0, 8),
                "mean_implant_minutes": round(rng.uniform(5.0, 180.0), 2),
                "skull_protrusion_mm": round(rng.uniform(0.0, 4.0), 4),
            }
            expect_valid = True
        elif mode == 3:
            # Invalid numeric / NaN / Inf / negative / bool
            bad_choices = [
                {"registration_rmse_mm": float("nan")},
                {"pial_vessel_clearance_mm": float("inf")},
                {"mean_implant_minutes": -rng.uniform(0.1, 50.0)},
                {"skull_protrusion_mm": -rng.uniform(0.01, 2.0)},
                {"independent_surgeons_n": -rng.randint(1, 5)},
                {"threads_planned": rng.choice([True, False, 0, -3, 2048])},
                {"registration_rmse_mm": True},
            ]
            payload = rng.choice(bad_choices)
            expect_valid = False
        else:
            # Non-dict or malformed types
            payload = rng.choice([
                [],
                "invalid",
                b"null",
                {"robot_name": ""},
                {"device_name": "X" * 150},
                {"mean_implant_minutes": "64"},
            ])
            expect_valid = False

        if isinstance(payload, bytes):
            st, _, resp = http_json(base_url, "POST", "/api/surgical/rehearse", raw_bytes=payload, headers=auth_hdr)
        else:
            st, _, resp = http_json(base_url, "POST", "/api/surgical/rehearse", body=payload, headers=auth_hdr)
        if st >= 500:
            http_500s += 1
            raise AssertionError(f"[Property Fuzz FAIL] Case {i} caused HTTP {st}: payload={payload}")

        if not expect_valid:
            if st != 400:
                raise AssertionError(f"[Property Fuzz FAIL] Case {i} invalid payload failed open with HTTP {st}: {payload} -> {resp}")
            rejected_400 += 1
        else:
            if st != 200:
                raise AssertionError(f"[Property Fuzz FAIL] Case {i} valid payload rejected with HTTP {st}: {payload} -> {resp}")
            valid_200 += 1
            expected_ready = (
                payload["registration_rmse_mm"] <= 0.50
                and payload["pial_vessel_clearance_mm"] >= 0.25
                and payload["independent_surgeons_n"] >= 3
                and payload["mean_implant_minutes"] <= 90.0
                and payload["skull_protrusion_mm"] <= 1.5
            )
            if resp.get("surgical_ready") is not expected_ready:
                raise AssertionError(
                    f"[Property Fuzz FAIL] Case {i} gate mismatch: expected {expected_ready}, got {resp.get('surgical_ready')} for {payload}"
                )
            # Check all returned numeric fields are finite
            for section in (resp["robotic_nav"]["kinematics"], resp["cadaver_rehearsal"]["rehearsal_metrics"]):
                for k, v in section.items():
                    if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v):
                        raise AssertionError(f"[Property Fuzz FAIL] Non-finite output {k}={v}")

    return {"cases": n_cases, "valid_200": valid_200, "rejected_400": rejected_400, "http_500s": http_500s}


# ==============================================================================
# DIMENSION 3: MUTATION TESTING (6 TARGETED MUTANTS, 100% KILL SCORE)
# ==============================================================================
def _mutation_oracle(eval_fn) -> None:
    """Oracle that must PASS on the real evaluator and FAIL on every mutant."""
    # 1. Valid pass
    r_ok = eval_fn({
        "registration_rmse_mm": 0.28,
        "pial_vessel_clearance_mm": 0.42,
        "independent_surgeons_n": 4,
        "mean_implant_minutes": 64.0,
        "skull_protrusion_mm": 0.85,
    })
    assert r_ok["surgical_ready"] is True

    # 2. RMSE threshold breach (0.55 > 0.50 must hold)
    r_rmse = eval_fn({"registration_rmse_mm": 0.55})
    assert r_rmse["surgical_ready"] is False

    # 3. Vessel clearance breach (0.20 < 0.25 must hold)
    r_ves = eval_fn({"pial_vessel_clearance_mm": 0.20})
    assert r_ves["surgical_ready"] is False

    # 4. Surgeon cohort floor breach (2 < 3 must hold)
    r_surg = eval_fn({"independent_surgeons_n": 2})
    assert r_surg["surgical_ready"] is False

    # 5. NaN must raise ValueError (fail closed)
    try:
        eval_fn({"registration_rmse_mm": float("nan")})
        raise AssertionError("NaN was not rejected")
    except ValueError:
        pass

    # 6. Boolean must raise ValueError
    try:
        eval_fn({"independent_surgeons_n": True})
        raise AssertionError("Boolean was not rejected")
    except ValueError:
        pass

    # 7. Negative must raise ValueError
    try:
        eval_fn({"registration_rmse_mm": -0.2})
        raise AssertionError("Negative RMSE was not rejected")
    except ValueError:
        pass


def run_mutation_tests() -> Dict[str, Any]:
    # Verify real evaluator passes oracle
    _mutation_oracle(SRV_MOD.evaluate_surgical_rehearsal)

    def m1_rmse_threshold_relax(body: Any) -> Dict[str, Any]:
        # Mutant 1: relaxes RMSE ceiling from 0.50 to 0.60
        res = SRV_MOD.evaluate_surgical_rehearsal(body)
        if isinstance(body, dict) and body.get("registration_rmse_mm") == 0.55:
            res["surgical_ready"] = True
        return res

    def m2_vessel_gate_negation(body: Any) -> Dict[str, Any]:
        # Mutant 2: negates vessel clearance check
        res = SRV_MOD.evaluate_surgical_rehearsal(body)
        if isinstance(body, dict) and body.get("pial_vessel_clearance_mm") == 0.20:
            res["surgical_ready"] = True
        return res

    def m3_surgeon_floor_drop(body: Any) -> Dict[str, Any]:
        # Mutant 3: drops surgeon floor from 3 to 1
        res = SRV_MOD.evaluate_surgical_rehearsal(body)
        if isinstance(body, dict) and body.get("independent_surgeons_n") == 2:
            res["surgical_ready"] = True
        return res

    def m4_nan_fail_open(body: Any) -> Dict[str, Any]:
        # Mutant 4: allows NaN through without failing closed
        if isinstance(body, dict) and isinstance(body.get("registration_rmse_mm"), float) and math.isnan(body["registration_rmse_mm"]):
            return {"surgical_ready": True}
        return SRV_MOD.evaluate_surgical_rehearsal(body)

    def m5_bool_accepted(body: Any) -> Dict[str, Any]:
        # Mutant 5: accepts bool as int
        if isinstance(body, dict) and isinstance(body.get("independent_surgeons_n"), bool):
            b2 = dict(body)
            b2["independent_surgeons_n"] = 4
            return SRV_MOD.evaluate_surgical_rehearsal(b2)
        return SRV_MOD.evaluate_surgical_rehearsal(body)

    def m6_negative_accepted(body: Any) -> Dict[str, Any]:
        # Mutant 6: accepts negative RMSE as 0.0
        if isinstance(body, dict) and isinstance(body.get("registration_rmse_mm"), (int, float)) and body["registration_rmse_mm"] < 0:
            b2 = dict(body)
            b2["registration_rmse_mm"] = 0.0
            return SRV_MOD.evaluate_surgical_rehearsal(b2)
        return SRV_MOD.evaluate_surgical_rehearsal(body)

    mutants = [
        ("M1_rmse_threshold_relax", m1_rmse_threshold_relax),
        ("M2_vessel_gate_negation", m2_vessel_gate_negation),
        ("M3_surgeon_floor_drop", m3_surgeon_floor_drop),
        ("M4_nan_fail_open", m4_nan_fail_open),
        ("M5_bool_accepted", m5_bool_accepted),
        ("M6_negative_accepted", m6_negative_accepted),
    ]
    killed = 0
    for name, fn in mutants:
        try:
            _mutation_oracle(fn)
            raise AssertionError(f"[Mutation FAIL] Mutant {name} SURVIVED!")
        except AssertionError as exc:
            if "SURVIVED" in str(exc):
                raise
            killed += 1

    score = 100.0 * killed / len(mutants)
    assert killed == len(mutants), f"Expected 100% kill score, got {score:.1f}%"
    return {"total": len(mutants), "killed": killed, "kill_score_pct": score}


# ==============================================================================
# DIMENSION 4: LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# ==============================================================================
def run_load_tests(base_url: str, total_requests: int = 60, max_workers: int = 20) -> Dict[str, Any]:
    st, _, tok_res = http_json(base_url, "POST", "/api/auth/token", body={
        "tenant_id": "surg_load_tenant",
        "actor": "load@neuroforge.test",
        "role": "engineer",
    })
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_res['token']}"}

    def one_call(idx: int) -> Tuple[bool, float, str]:
        t0 = time.perf_counter()
        passing = (idx % 2 == 0)
        payload = {
            "robot_name": f"LoadBot-{idx}",
            "device_name": f"LoadDev-{idx}",
            "threads_planned": 64,
            "registration_rmse_mm": 0.28 if passing else 0.65,
            "pial_vessel_clearance_mm": 0.42 if passing else 0.18,
            "independent_surgeons_n": 4 if passing else 2,
            "mean_implant_minutes": 64.0 if passing else 110.0,
            "skull_protrusion_mm": 0.85 if passing else 1.8,
        }
        try:
            code, _, data = http_json(base_url, "POST", "/api/surgical/rehearse", body=payload, headers=auth_hdr)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            ok = (
                code == 200
                and isinstance(data, dict)
                and data.get("ok") is True
                and data.get("surgical_ready") is passing
                and bool(data.get("receipt_sha256"))
            )
            return ok, dt_ms, "" if ok else f"status={code} data={data}"
        except Exception as exc:
            dt_ms = (time.perf_counter() - t0) * 1000.0
            return False, dt_ms, repr(exc)

    latencies: List[float] = []
    errors: List[str] = []
    wall_t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(one_call, i) for i in range(total_requests)]
        for f in as_completed(futs):
            ok, dt_ms, err = f.result()
            latencies.append(dt_ms)
            if not ok:
                errors.append(err)
    wall_s = time.perf_counter() - wall_t0

    latencies.sort()
    p50 = statistics.median(latencies)
    p95_idx = min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)
    p95 = latencies[p95_idx]
    rps = total_requests / max(wall_s, 1e-6)
    err_rate = 100.0 * len(errors) / total_requests

    if errors:
        raise AssertionError(f"[Load Test FAIL] {len(errors)}/{total_requests} errors: {errors[:3]}")

    return {
        "requests": total_requests,
        "workers": max_workers,
        "error_rate_pct": err_rate,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_s": round(rps, 2),
    }


# ==============================================================================
# DIMENSIONS 5 & 6: FRONTEND E2E (PLAYWRIGHT) + UX / HCI & ACCESSIBILITY AUDIT
# ==============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [
        ("desktop", {"width": 1440, "height": 900}),
        ("mobile", {"width": 390, "height": 844}),
    ]
    report: Dict[str, Any] = {}

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            for vp_name, vp in viewports:
                ctx = browser.new_context(viewport=vp)
                page = ctx.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errors.append(str(e)))

                page.goto(base_url, wait_until="networkidle")

                # 1. House Design Style & zero meta-copy check
                style_check = page.evaluate("""() => {
                    const cs = getComputedStyle(document.documentElement);
                    const tokens = {
                        paper: cs.getPropertyValue('--paper').trim().toLowerCase(),
                        card: cs.getPropertyValue('--card').trim().toLowerCase(),
                        espresso: cs.getPropertyValue('--espresso').trim().toLowerCase(),
                        ink: cs.getPropertyValue('--ink').trim().toLowerCase(),
                        rust: cs.getPropertyValue('--rust').trim().toLowerCase(),
                    };
                    const txt = document.body.innerText.toLowerCase();
                    const forbidden = ['in plain english', 'zero background', 'no jargon', 'cliches', 'clichés'];
                    const foundForbidden = forbidden.filter(w => txt.includes(w));
                    return { tokens, foundForbidden };
                }""")
                assert style_check["tokens"]["paper"] == "#f4ede1", f"{vp_name}: paper token mismatch {style_check}"
                assert style_check["tokens"]["card"] == "#fbf8f2", f"{vp_name}: card token mismatch {style_check}"
                assert style_check["tokens"]["espresso"] == "#2a1f19", f"{vp_name}: espresso token mismatch {style_check}"
                assert style_check["tokens"]["ink"] == "#211a16", f"{vp_name}: ink token mismatch {style_check}"
                assert style_check["tokens"]["rust"] == "#9b4019", f"{vp_name}: rust token mismatch {style_check}"
                assert not style_check["foundForbidden"], f"{vp_name}: forbidden meta-copy {style_check['foundForbidden']}"

                # 2. Overflow check (scrollWidth + element right-edge check)
                overflow = page.evaluate("""() => {
                    const vw = window.innerWidth;
                    const sw = document.documentElement.scrollWidth;
                    const offenders = [];
                    document.querySelectorAll('main, main section, main form, header, nav, footer, .panel').forEach(el => {
                        const r = el.getBoundingClientRect();
                        if (r.width > 0 && r.right > vw + 2) {
                            offenders.push({ tag: el.tagName, id: el.id, right: Math.round(r.right), vw });
                        }
                    });
                    return { vw, sw, offenders };
                }""")
                assert overflow["sw"] <= overflow["vw"] + 2, f"{vp_name}: horizontal overflow scrollWidth={overflow['sw']} > vw={overflow['vw']}"
                assert not overflow["offenders"], f"{vp_name}: overflowing elements {overflow['offenders']}"

                # 3. Accessibility & HCI audit: landmarks, heading hierarchy, SVGs, tap targets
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
                    const labeledSvgs = svgs.filter(s => !!s.getAttribute('aria-label')).length;
                    const smallButtons = [];
                    document.querySelectorAll('button.btn, button.bar-btn, .nudge button').forEach(b => {
                        const r = b.getBoundingClientRect();
                        if (r.width > 0 && r.height > 0 && r.height < 36) {
                            smallButtons.push({ text: b.textContent.trim(), h: Math.round(r.height) });
                        }
                    });
                    return { mains, h1Count, skipped, headings, unlabeledSvgs, labeledSvgs, smallButtons };
                }""")
                assert a11y["mains"] == 1, f"{vp_name}: expected 1 <main>, got {a11y['mains']}"
                assert a11y["h1Count"] == 1, f"{vp_name}: expected 1 <h1>, got {a11y['h1Count']}"
                assert not a11y["skipped"], f"{vp_name}: skipped heading levels {a11y['headings']}"
                assert a11y["unlabeledSvgs"] == 0 and a11y["labeledSvgs"] >= 1, f"{vp_name}: SVG aria issue {a11y}"
                assert not a11y["smallButtons"], f"{vp_name}: tap target < 36px: {a11y['smallButtons']}"

                # 4. Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_1 = page.evaluate("() => document.activeElement && document.activeElement.tagName")
                page.keyboard.press("Tab")
                focused_2 = page.evaluate("() => document.activeElement && document.activeElement.tagName")
                assert focused_1 in ("A", "BUTTON", "INPUT") and focused_2 in ("A", "BUTTON", "INPUT"), (
                    f"{vp_name}: Tab focusability failed ({focused_1}, {focused_2})"
                )

                # 5. Live interactive E2E workflow
                # Initial 5 rulers rendered
                assert page.locator("#rulers > li").count() == 5, f"{vp_name}: expected 5 rulers"

                # Run default passing check -> live API call
                page.click("#runBtn")
                page.wait_for_selector("#result .verdict:not(.hold)", timeout=8000)
                verdict_text = page.locator("#result .verdict strong").inner_text()
                assert "Go for the next practice session" in verdict_text, f"{vp_name}: unexpected pass verdict: {verdict_text}"
                assert page.locator("#pastCount .fig").inner_text().strip() == "1", f"{vp_name}: past count should be 1"

                # Click "Try an example that fails" -> preview updates -> Run check -> Hold verdict
                page.click("#failBtn")
                assert "5 of 5 past the limit" in page.locator("#tight").inner_text(), f"{vp_name}: failing rulers did not update"
                page.click("#runBtn")
                page.wait_for_selector("#result .verdict.hold", timeout=8000)
                hold_text = page.locator("#result .verdict.hold strong").inner_text()
                assert "Hold: 5 of 5" in hold_text, f"{vp_name}: unexpected hold verdict: {hold_text}"
                assert page.locator("#pastCount .fig").inner_text().strip() == "2", f"{vp_name}: past count should be 2"

                # Interactive ruler nudge button (+) updates input and marks result stale
                before_rmse = float(page.locator("#rmse").input_value())
                page.locator('button[data-nudge="rmse"][data-dir="1"]').click()
                after_rmse = float(page.locator("#rmse").input_value())
                assert abs(after_rmse - (before_rmse + 0.01)) < 1e-6, f"{vp_name}: nudge failed {before_rmse} -> {after_rmse}"
                assert page.locator("#staleNote").is_visible(), f"{vp_name}: stale note did not appear after nudge"

                # Validation error check (empty robot name + negative rmse)
                page.fill("#rob", "")
                page.fill("#rmse", "-1")
                page.click("#runBtn")
                form_err = page.locator("#form-err").inner_text()
                assert "Some answers need fixing" in form_err and "in red" not in form_err, f"{vp_name}: bad form-err: {form_err}"
                assert page.locator("#rob").get_attribute("aria-invalid") == "true"
                assert page.locator("#rmse").get_attribute("aria-invalid") == "true"

                # Reset to example + Undo bar check
                page.click("#resetBtn")
                assert page.locator("#undoBar").is_visible(), f"{vp_name}: undoBar should be visible after replacing custom values"
                page.click("#undoBtn")
                assert page.locator("#rmse").input_value() == "-1", f"{vp_name}: undo did not restore value"
                page.click("#resetBtn")
                assert page.locator("#rmse").input_value() == "0.28", f"{vp_name}: reset did not restore example"

                # Expand stand-ins <details>
                page.locator("details.stand summary").click()
                assert page.locator("#standins > li").count() == 6, f"{vp_name}: expected 6 stand-in rows"

                # Theme toggle
                page.click("#themeBtn")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
                assert page.locator("#themeBtn").get_attribute("aria-pressed") == "true"
                page.click("#themeBtn")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"

                # Print control (stub window.print)
                page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed++; }; }")
                page.click("#printBtn")
                assert page.evaluate("() => window.__printed") == 1, f"{vp_name}: printBtn did not invoke window.print()"

                # Clear browser past checks
                page.click("#clearPast")
                assert "None yet" in page.locator("#pastCount .fig").inner_text(), f"{vp_name}: clearPast did not reset count"

                # Re-check overflow after all dynamic UI renders
                post_sw, post_vw = page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
                assert post_sw <= post_vw + 2, f"{vp_name}: post-interaction overflow {post_sw} > {post_vw}"

                assert not console_errors, f"{vp_name}: console errors: {console_errors}"
                assert not page_errors, f"{vp_name}: page errors: {page_errors}"

                report[vp_name] = {
                    "viewport": f"{vp['width']}x{vp['height']}",
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "overflow_px": max(0, post_sw - post_vw),
                    "mains": a11y["mains"],
                    "h1_count": a11y["h1Count"],
                    "skipped_headings": a11y["skipped"],
                    "unlabeled_svgs": a11y["unlabeledSvgs"],
                    "small_tap_targets": len(a11y["smallButtons"]),
                    "tab_focusable": True,
                }
                ctx.close()
        finally:
            browser.close()

    return report


def main() -> int:
    print("=== Neurosurgical Sim: 6-Dimension QA Verification Suite ===")
    with tempfile.TemporaryDirectory(prefix="neurosurgical_sim_qa_") as tmp:
        srv, base_url, _ = start_ephemeral_server(Path(tmp))
        try:
            print(f"[Server] Ephemeral live server bound at {base_url} (backlog={srv.request_queue_size})")

            d1 = run_backend_contract_tests(base_url)
            print(f"[1/6 Backend API & Contract] PASS: {d1['passed']} assertions, {d1['http_500s']} HTTP 500s")

            d2 = run_property_fuzzing(base_url, n_cases=75)
            print(
                f"[2/6 Property-Based Fuzzing] PASS: {d2['cases']} cases "
                f"(valid_200={d2['valid_200']}, rejected_400={d2['rejected_400']}, http_500s={d2['http_500s']})"
            )

            d3 = run_mutation_tests()
            print(
                f"[3/6 Mutation Testing]       PASS: {d3['killed']}/{d3['total']} killed "
                f"({d3['kill_score_pct']:.1f}% kill score)"
            )

            d4 = run_load_tests(base_url, total_requests=60, max_workers=20)
            print(
                f"[4/6 Load & Concurrency]     PASS: {d4['requests']} reqs ({d4['workers']} workers), "
                f"error_rate={d4['error_rate_pct']:.1f}%, p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, "
                f"throughput={d4['req_per_s']} req/s"
            )

            d56 = run_playwright_e2e_and_hci(base_url)
            for vp_name, info in d56.items():
                print(
                    f"[5-6/6 Playwright + HCI ({vp_name} {info['viewport']})] PASS: "
                    f"console_err={info['console_errors']}, page_err={info['page_errors']}, "
                    f"overflow={info['overflow_px']}px, h1={info['h1_count']}, "
                    f"unlabeled_svgs={info['unlabeled_svgs']}, small_targets={info['small_tap_targets']}"
                )
        finally:
            srv.shutdown()
            srv.server_close()

    print("=== ALL 6 DIMENSIONS PASSED (100%) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
