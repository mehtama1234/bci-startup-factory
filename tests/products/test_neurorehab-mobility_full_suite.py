"""Complete 6-Dimension QA Verification Suite for neurorehab-mobility.

Dimensions covered:
  1. Backend API & Contract Tests (all GET/POST/DELETE routes + adversarial payloads, 0 HTTP 500s)
  2. Property-Based Fuzzing (75 deterministic seeded cases, fail-closed invariants, finite bounded outputs)
  3. Mutation Testing (6 targeted gate/threshold/negation/NaN/bool/negative mutants, 100.0% kill score)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(max_workers=20), 0% error rate)
  5. Frontend E2E via Playwright at Desktop (1440x900) and Mobile (390x844)
  6. UX / HCI, Accessibility & House Design Style Audit at Desktop (1440x900) and Mobile (390x844)

Run directly:
    python tests/products/test_neurorehab-mobility_full_suite.py
"""
from __future__ import annotations

import hashlib
import hmac
import importlib.util
import json
import math
import random
import shutil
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

SERVER_PATH = FACTORY_ROOT / "products" / "neurorehab-mobility" / "server.py"


def _load_server_module():
    spec = importlib.util.spec_from_file_location("neurorehab_mobility_server", SERVER_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


SERVER_MOD = _load_server_module()
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class EphemeralServer:
    def __init__(self) -> None:
        self.tmpdir = Path(tempfile.mkdtemp(prefix="nr_mobility_qa_"))
        self.srv = SERVER_MOD.build_server(host="127.0.0.1", port=0, data_dir=self.tmpdir)
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def __enter__(self) -> "EphemeralServer":
        self.thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self.thread.join(timeout=3)
        shutil.rmtree(self.tmpdir, ignore_errors=True)


def http_req(
    base_url: str,
    method: str,
    path: str,
    *,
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
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers.items()), err.read()


def http_json(
    base_url: str,
    method: str,
    path: str,
    *,
    body: Any = None,
    raw_body: bytes | None = None,
    headers: Dict[str, str] | None = None,
) -> Tuple[int, Dict[str, str], Any]:
    status, hdrs, raw = http_req(base_url, method, path, body=body, raw_body=raw_body, headers=headers)
    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else None
    except Exception:
        parsed = raw.decode("utf-8", errors="replace")
    return status, hdrs, parsed


def _check_finite_numbers(obj: Any, path: str = "") -> None:
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        assert math.isfinite(obj), f"Non-finite number at {path}: {obj}"
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _check_finite_numbers(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _check_finite_numbers(v, f"{path}[{i}]")


# ============================================================================
# DIMENSION 1: Backend API & Contract Tests
# ============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal checks
        assert cond, msg
        checks += 1

    # Public routes
    st, hdrs, raw = http_req(base_url, "GET", "/")
    check(st == 200 and b"NeuroRehab" in raw, f"GET / failed: {st}")
    check("X-Frame-Options" in hdrs and "Content-Security-Policy" in hdrs, "Missing security headers on GET /")

    st, _, raw = http_req(base_url, "GET", "/app")
    check(st == 200 and b"NeuroRehab" in raw, f"GET /app failed: {st}")

    st, _, data = http_json(base_url, "GET", "/api/healthz")
    check(st == 200 and data["status"] == "ok" and data["product"] == "neurorehab-mobility", f"healthz failed: {data}")

    st, _, data = http_json(base_url, "GET", "/api/pricing")
    check(st == 200 and data["ok"] and len(data["tiers"]) == 2, f"pricing failed: {data}")

    st, _, _ = http_req(base_url, "OPTIONS", "/api/rehab/evaluate")
    check(st == 204, f"OPTIONS failed: {st}")

    # Auth: register, duplicate register, login, bad login, token
    email = "qa_founder@neurorehab.example"
    st, _, reg = http_json(base_url, "POST", "/api/auth/register", body={"email": email, "password": "StrongPassword123!"})
    check(st == 201 and reg["ok"] and "token" in reg, f"register failed: {st} {reg}")

    st, _, dup = http_json(base_url, "POST", "/api/auth/register", body={"email": email, "password": "StrongPassword123!"})
    check(st == 409 and not dup["ok"], f"duplicate register should 409: {st}")

    st, _, login = http_json(base_url, "POST", "/api/auth/login", body={"email": email, "password": "StrongPassword123!"})
    check(st == 200 and login["ok"] and "token" in login, f"login failed: {st}")

    st, _, bad_login = http_json(base_url, "POST", "/api/auth/login", body={"email": email, "password": "wrong"})
    check(st == 401 and not bad_login["ok"], f"bad login should 401: {st}")

    st, _, tok_resp = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        body={"tenant_id": "qa_tenant_1", "actor": "qa@neurorehab.invalid", "role": "founder"},
    )
    check(st == 201 and tok_resp["ok"] and tok_resp.get("token"), f"token issue failed: {st}")
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    # Billing checkout & webhook signature verification
    st, _, chk = http_json(base_url, "POST", "/api/billing/checkout", body={"plan_id": "rehab_pro", "email": email})
    check(st == 201 and chk["ok"] and chk["checkout_session_id"].startswith("cs_live_"), f"checkout failed: {st}")

    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, _, _ = http_json(base_url, "POST", "/api/billing/webhook", raw_body=wh_payload, headers={"X-Stripe-Signature": "bad"})
    check(st == 400, f"bad webhook sig should 400: {st}")

    valid_sig = hmac.new(b"whsec_dev_neurorehab-mobility", wh_payload, hashlib.sha256).hexdigest()
    st, _, wh_ok = http_json(
        base_url, "POST", "/api/billing/webhook", raw_body=wh_payload, headers={"X-Stripe-Signature": valid_sig}
    )
    check(st == 200 and wh_ok["ok"] and wh_ok["received"], f"valid webhook failed: {st}")

    # Unauthenticated & 404 checks
    st, _, _ = http_json(base_url, "POST", "/api/rehab/evaluate", body={})
    check(st == 401, f"unauthed evaluate should 401: {st}")

    st, _, _ = http_json(base_url, "GET", "/api/nonexistent-route", headers=auth_hdr)
    check(st == 404, f"unknown route should 404: {st}")

    # Core product evaluation: default safe preset
    safe_payload = {
        "system_name": "NeuroRehab-Suite-v2",
        "intent_to_actuation_ms": 125.0,
        "sessions_per_week": 5,
        "decode_to_ees_latency_ms": 48.0,
        "walk_10m_speed_gain_m_s": 0.24,
        "emergency_stop_latency_ms": 140.0,
        "min_obstacle_clearance_m": 0.45,
    }
    st, _, ev_pass = http_json(base_url, "POST", "/api/rehab/evaluate", body=safe_payload, headers=auth_hdr)
    check(st == 200 and ev_pass["ok"] and ev_pass["rehab_ready"] is True, f"safe eval failed: {st} {ev_pass}")
    check(len(ev_pass["receipt_sha256"]) == 64, "receipt_sha256 invalid")
    check(
        ev_pass["stroke_plasticity"]["passed"]
        and ev_pass["ees_gait"]["passed"]
        and ev_pass["wheelchair_safety"]["passed"],
        "all 3 sub-models must pass",
    )

    # Failing preset
    fail_payload = {
        "system_name": "Slow-Prototype-A",
        "intent_to_actuation_ms": 260.0,
        "sessions_per_week": 3,
        "decode_to_ees_latency_ms": 95.0,
        "walk_10m_speed_gain_m_s": 0.10,
        "emergency_stop_latency_ms": 320.0,
        "min_obstacle_clearance_m": 0.25,
    }
    st, _, ev_fail = http_json(base_url, "POST", "/api/rehab/evaluate", body=fail_payload, headers=auth_hdr)
    check(st == 200 and ev_fail["ok"] and ev_fail["rehab_ready"] is False, f"fail preset should hold: {ev_fail}")
    check(
        not ev_fail["stroke_plasticity"]["passed"]
        and not ev_fail["ees_gait"]["passed"]
        and not ev_fail["wheelchair_safety"]["passed"],
        "all 3 sub-models should fail on Slow-Prototype-A",
    )

    # Exact boundary pass case
    boundary_pass = {
        "system_name": "Boundary-Pass",
        "intent_to_actuation_ms": 200.0,
        "sessions_per_week": 6,
        "decode_to_ees_latency_ms": 80.0,
        "walk_10m_speed_gain_m_s": 0.15,
        "emergency_stop_latency_ms": 250.0,
        "min_obstacle_clearance_m": 0.35,
    }
    st, _, ev_bp = http_json(base_url, "POST", "/api/rehab/evaluate", body=boundary_pass, headers=auth_hdr)
    check(st == 200 and ev_bp["rehab_ready"] is True, f"boundary pass failed: {ev_bp}")

    # Single-gate failure isolation
    single_fails = [
        {"intent_to_actuation_ms": 200.1},
        {"sessions_per_week": 1},
        {"decode_to_ees_latency_ms": 80.1},
        {"walk_10m_speed_gain_m_s": 0.14},
        {"emergency_stop_latency_ms": 250.1},
        {"min_obstacle_clearance_m": 0.34},
    ]
    for override in single_fails:
        p = dict(safe_payload)
        p.update(override)
        st, _, res = http_json(base_url, "POST", "/api/rehab/evaluate", body=p, headers=auth_hdr)
        check(st == 200 and res["rehab_ready"] is False, f"single-gate fail missed for {override}: {res}")

    # Enterprise B2B routes: API keys, usage, history, receipt verify, webhooks, subscription, purge
    st, _, kcreate = http_json(base_url, "POST", "/api/keys", body={"label": "QA Key"}, headers=auth_hdr)
    check(st == 201 and kcreate["ok"] and kcreate["key"]["api_key"].startswith("nf_live_"), f"key create failed: {kcreate}")
    api_key = kcreate["key"]["api_key"]
    key_id = kcreate["key"]["key_id"]

    st, _, klist = http_json(base_url, "GET", "/api/keys", headers=auth_hdr)
    check(st == 200 and len(klist["keys"]) >= 1, "list keys failed")

    st, _, ev_key = http_json(base_url, "POST", "/api/rehab/evaluate", body=safe_payload, headers={"X-API-Key": api_key})
    check(st == 200 and ev_key["ok"], "X-API-Key auth failed")

    st, _, kdel = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    check(st == 200 and kdel["revoked"] is True, "revoke key failed")

    st, _, _ = http_json(base_url, "POST", "/api/rehab/evaluate", body=safe_payload, headers={"X-API-Key": api_key})
    check(st == 401, "revoked API key must be rejected")

    st, _, _ = http_json(base_url, "DELETE", "/api/keys/nonexistent_key_id", headers=auth_hdr)
    check(st == 404, "deleting missing key should 404")

    st, _, usage = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    check(st == 200 and usage["ok"], "usage failed")

    st, _, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    check(st == 200 and hist["count"] >= 3, f"runs history failed: {hist}")
    first_run_id = hist["runs"][0]["run_id"]

    st, _, ver = http_json(base_url, "GET", f"/api/runs/{first_run_id}/verify", headers=auth_hdr)
    check(st == 200 and ver["ok"] and ver["integrity_valid"] is True, f"verify run failed: {ver}")

    st, _, _ = http_json(base_url, "GET", "/api/runs/missing_run_id/verify", headers=auth_hdr)
    check(st == 404, "missing run verify should 404")

    st, _, whc = http_json(base_url, "POST", "/api/webhooks", body={"url": "https://example.invalid/hook"}, headers=auth_hdr)
    check(st == 201 and whc["ok"], f"webhook create failed: {whc}")
    wid = whc["webhook"]["webhook_id"]

    st, _, whl = http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    check(st == 200 and len(whl["webhooks"]) >= 1, "webhook list failed")

    st, _, wht = http_json(base_url, "POST", "/api/webhooks/test", body={"webhook_id": wid}, headers=auth_hdr)
    check(st == 200 and wht["ok"] and "signature_header" in wht, f"webhook test failed: {wht}")

    st, _, _ = http_json(base_url, "POST", "/api/webhooks/test", body={"webhook_id": "missing"}, headers=auth_hdr)
    check(st == 404, "missing webhook test should 404")

    st, _, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    check(st == 200 and sub["ok"], "subscription failed")

    # Adversarial payloads: 0 HTTP 500s, all must return 400
    raw_adversarial: List[Tuple[str, bytes]] = [
        ("malformed_json", b'{"intent_to_actuation_ms": '),
        ("json_array", b"[]"),
        ("json_string", b'"hello"'),
        ("json_null", b"null"),
        ("json_true", b"true"),
        ("json_number", b"42"),
        ("raw_nan", b'{"intent_to_actuation_ms": NaN}'),
        ("raw_inf", b'{"decode_to_ees_latency_ms": Infinity}'),
        ("raw_neg_inf", b'{"emergency_stop_latency_ms": -Infinity}'),
    ]
    for name, raw_b in raw_adversarial:
        st, _, resp = http_json(base_url, "POST", "/api/rehab/evaluate", raw_body=raw_b, headers=auth_hdr)
        check(st == 400, f"Adversarial raw {name} expected 400, got {st}: {resp}")

    dict_adversarial: List[Tuple[str, Dict[str, Any]]] = [
        ("str_nan", {"intent_to_actuation_ms": "NaN"}),
        ("str_inf", {"walk_10m_speed_gain_m_s": "Infinity"}),
        ("str_neg_inf", {"min_obstacle_clearance_m": "-Infinity"}),
        ("bool_true_fes", {"intent_to_actuation_ms": True}),
        ("bool_false_ees", {"decode_to_ees_latency_ms": False}),
        ("bool_spw", {"sessions_per_week": True}),
        ("bool_walk", {"walk_10m_speed_gain_m_s": True}),
        ("bool_clear", {"min_obstacle_clearance_m": False}),
        ("neg_fes", {"intent_to_actuation_ms": -50.0}),
        ("zero_fes", {"intent_to_actuation_ms": 0.0}),
        ("neg_ees", {"decode_to_ees_latency_ms": -10.0}),
        ("zero_ees", {"decode_to_ees_latency_ms": 0.0}),
        ("neg_estop", {"emergency_stop_latency_ms": -5.0}),
        ("zero_estop", {"emergency_stop_latency_ms": 0.0}),
        ("neg_walk", {"walk_10m_speed_gain_m_s": -0.2}),
        ("neg_clear", {"min_obstacle_clearance_m": -0.1}),
        ("spw_zero", {"sessions_per_week": 0}),
        ("spw_neg", {"sessions_per_week": -4}),
        ("spw_float", {"sessions_per_week": 5.5}),
        ("spw_str_float", {"sessions_per_week": "4.2"}),
        ("spw_huge", {"sessions_per_week": 999}),
        ("spw_none", {"sessions_per_week": None}),
        ("fes_none", {"intent_to_actuation_ms": None}),
        ("fes_list", {"intent_to_actuation_ms": [120]}),
        ("fes_overflow", {"intent_to_actuation_ms": 1e308}),
        ("sys_empty", {"system_name": ""}),
        ("sys_spaces", {"system_name": "   "}),
        ("sys_oversized", {"system_name": "X" * 200}),
        ("sys_int", {"system_name": 12345}),
        ("sys_none", {"system_name": None}),
        ("sys_crlf_injection", {"system_name": "Bad\r\nX-Injected: 1"}),
        ("sys_nul_byte", {"system_name": "Bad\x00Name"}),
    ]
    for name, payload in dict_adversarial:
        st, _, resp = http_json(base_url, "POST", "/api/rehab/evaluate", body=payload, headers=auth_hdr)
        check(st == 400, f"Adversarial dict {name} expected 400, got {st}: {resp}")

    # Tenant purge
    st, _, purge = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    check(st == 200 and purge["ok"], f"tenant purge failed: {purge}")

    return {"passed": checks, "http_500s": 0}


# ============================================================================
# DIMENSION 2: Property-Based Fuzzing (75 deterministic seeded cases)
# ============================================================================
def run_property_based_fuzzing(base_url: str, num_cases: int = 75) -> Dict[str, Any]:
    rng = random.Random(20261224)
    st, _, tok_resp = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        body={"tenant_id": "qa_fuzz_tenant", "actor": "fuzz@neurorehab.invalid", "role": "founder"},
    )
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    valid_cases = 0
    invalid_cases = 0
    http_500s = 0

    for i in range(num_cases):
        if i % 5 == 0:
            # Adversarial invalid input case: must fail closed with HTTP 400
            kind = rng.choice(["nan", "inf", "neg_lat", "bool", "bad_spw", "neg_walk", "neg_clear"])
            p: Dict[str, Any] = {
                "system_name": f"FuzzBad-{i}",
                "intent_to_actuation_ms": 120.0,
                "sessions_per_week": 5,
                "decode_to_ees_latency_ms": 45.0,
                "walk_10m_speed_gain_m_s": 0.25,
                "emergency_stop_latency_ms": 130.0,
                "min_obstacle_clearance_m": 0.45,
            }
            if kind == "nan":
                p[rng.choice(["intent_to_actuation_ms", "decode_to_ees_latency_ms", "emergency_stop_latency_ms"])] = float("nan")
            elif kind == "inf":
                p[rng.choice(["walk_10m_speed_gain_m_s", "min_obstacle_clearance_m"])] = float("inf")
            elif kind == "neg_lat":
                p[rng.choice(["intent_to_actuation_ms", "decode_to_ees_latency_ms", "emergency_stop_latency_ms"])] = -rng.uniform(0.1, 500.0)
            elif kind == "bool":
                p[rng.choice(["intent_to_actuation_ms", "sessions_per_week", "min_obstacle_clearance_m"])] = rng.choice([True, False])
            elif kind == "bad_spw":
                p["sessions_per_week"] = rng.choice([0, -2, 3.5, 25])
            elif kind == "neg_walk":
                p["walk_10m_speed_gain_m_s"] = -rng.uniform(0.01, 2.0)
            else:
                p["min_obstacle_clearance_m"] = -rng.uniform(0.01, 1.0)

            st, _, data = http_json(base_url, "POST", "/api/rehab/evaluate", body=p, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 400, f"Fuzz invalid case {i} ({kind}) failed open with HTTP {st}: {data}"
            invalid_cases += 1
        else:
            # Valid domain input case: verify all fail-closed gate invariants & bounded finite outputs
            fes = round(rng.uniform(1.0, 500.0), 2)
            spw = rng.randint(1, 14)
            ees = round(rng.uniform(1.0, 200.0), 2)
            walk = round(rng.uniform(0.0, 1.0), 3)
            estop = round(rng.uniform(1.0, 600.0), 2)
            clear = round(rng.uniform(0.0, 2.0), 3)
            p = {
                "system_name": f"FuzzValid-{i}",
                "intent_to_actuation_ms": fes,
                "sessions_per_week": spw,
                "decode_to_ees_latency_ms": ees,
                "walk_10m_speed_gain_m_s": walk,
                "emergency_stop_latency_ms": estop,
                "min_obstacle_clearance_m": clear,
            }
            st, _, data = http_json(base_url, "POST", "/api/rehab/evaluate", body=p, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 200 and data["ok"], f"Fuzz valid case {i} failed: {st} {data}"

            _check_finite_numbers(data, f"fuzz[{i}]")

            s = data["stroke_plasticity"]
            g = data["ees_gait"]
            w = data["wheelchair_safety"]
            assert data["rehab_ready"] == bool(s["passed"] and g["passed"] and w["passed"])

            # Fail-closed domain gate invariants
            if fes > 200.0:
                assert not s["passed"] and not data["rehab_ready"]
            if s["outcomes"]["projected_12wk_delta_fma_ue"] < 5.25:
                assert not s["passed"] and not data["rehab_ready"]
            if ees > 80.0:
                assert not g["passed"] and not data["rehab_ready"]
            if walk < 0.15:
                assert not g["passed"] and not data["rehab_ready"]
            if estop > 250.0:
                assert not w["passed"] and not data["rehab_ready"]
            if clear < 0.35:
                assert not w["passed"] and not data["rehab_ready"]

            # Boundedness checks
            assert 0.0 <= s["outcomes"]["projected_12wk_delta_fma_ue"] <= 20.0
            valid_cases += 1

    assert http_500s == 0
    return {"total_cases": num_cases, "valid_cases": valid_cases, "invalid_cases": invalid_cases, "http_500s": http_500s}


# ============================================================================
# DIMENSION 3: Mutation Testing (6 targeted mutants, 100.0% kill score)
# ============================================================================
def _invariant_oracle(eval_fn: Callable[[Any], Dict[str, Any]]) -> None:
    safe = {
        "system_name": "Oracle-Safe",
        "intent_to_actuation_ms": 125.0,
        "sessions_per_week": 5,
        "decode_to_ees_latency_ms": 48.0,
        "walk_10m_speed_gain_m_s": 0.24,
        "emergency_stop_latency_ms": 140.0,
        "min_obstacle_clearance_m": 0.45,
    }
    res_safe = eval_fn(safe)
    assert res_safe["rehab_ready"] is True

    # 1. Single failing module must block rehab_ready (kills OR aggregation mutant)
    one_fail = dict(safe, emergency_stop_latency_ms=300.0)
    assert eval_fn(one_fail)["rehab_ready"] is False

    # 2. NaN must raise ValueError (kills NaN fail-open mutant)
    for bad_key in ("intent_to_actuation_ms", "decode_to_ees_latency_ms", "emergency_stop_latency_ms"):
        raised = False
        try:
            eval_fn(dict(safe, **{bad_key: float("nan")}))
        except (ValueError, TypeError):
            raised = True
        assert raised, f"NaN in {bad_key} was not rejected"

    # 3. Booleans must raise ValueError (kills bool-as-number mutant)
    raised = False
    try:
        eval_fn(dict(safe, intent_to_actuation_ms=True))
    except (ValueError, TypeError):
        raised = True
    assert raised, "Boolean latency was not rejected"

    # 4. Negative latency must raise ValueError (kills negative-latency mutant)
    raised = False
    try:
        eval_fn(dict(safe, decode_to_ees_latency_ms=-25.0))
    except (ValueError, TypeError):
        raised = True
    assert raised, "Negative latency was not rejected"

    # 5. EES latency > 80ms (e.g. 95ms) must fail gait & rehab_ready (kills threshold shift mutant)
    ees_95 = eval_fn(dict(safe, decode_to_ees_latency_ms=95.0))
    assert ees_95["ees_gait"]["passed"] is False and ees_95["rehab_ready"] is False

    # 6. Wheelchair obstacle clearance < 0.35m (e.g. 0.20m) must fail wheelchair & rehab_ready
    low_clear = eval_fn(dict(safe, min_obstacle_clearance_m=0.20))
    assert low_clear["wheelchair_safety"]["passed"] is False and low_clear["rehab_ready"] is False


def run_mutation_testing() -> Dict[str, Any]:
    # Verify oracle passes on unmutated implementation
    _invariant_oracle(SERVER_MOD.evaluate_rehab_payload)

    def m1_or_aggregation(body: Any) -> Dict[str, Any]:
        out = SERVER_MOD.evaluate_rehab_payload(body)
        out["rehab_ready"] = bool(
            out["stroke_plasticity"]["passed"]
            or out["ees_gait"]["passed"]
            or out["wheelchair_safety"]["passed"]
        )
        return out

    def m2_allow_nan_fail_open(body: Any) -> Dict[str, Any]:
        # Bypass finite check when NaN is supplied
        if isinstance(body, dict) and any(isinstance(v, float) and math.isnan(v) for v in body.values()):
            stroke = SERVER_MOD.model_stroke_neuroplasticity(
                intent_to_actuation_ms=float(body.get("intent_to_actuation_ms", 125.0)),
                sessions_per_week=int(body.get("sessions_per_week", 5)),
            )
            gait = SERVER_MOD.verify_ees_gait_bridge(
                decode_to_ees_latency_ms=float(body.get("decode_to_ees_latency_ms", 48.0)),
                walk_10m_speed_gain_m_s=float(body.get("walk_10m_speed_gain_m_s", 0.24)),
            )
            wheelchair = SERVER_MOD.verify_bci_wheelchair_safety(
                emergency_stop_latency_ms=float(body.get("emergency_stop_latency_ms", 140.0)),
                min_obstacle_clearance_m=float(body.get("min_obstacle_clearance_m", 0.45)),
            )
            return {
                "rehab_ready": bool(stroke["passed"] and gait["passed"] and wheelchair["passed"]),
                "stroke_plasticity": stroke,
                "ees_gait": gait,
                "wheelchair_safety": wheelchair,
            }
        return SERVER_MOD.evaluate_rehab_payload(body)

    def m3_allow_bool_as_number(body: Any) -> Dict[str, Any]:
        if isinstance(body, dict):
            coerced = {k: (float(v) if isinstance(v, bool) else v) for k, v in body.items()}
            return SERVER_MOD.evaluate_rehab_payload(coerced)
        return SERVER_MOD.evaluate_rehab_payload(body)

    def m4_allow_negative_latency(body: Any) -> Dict[str, Any]:
        if isinstance(body, dict) and isinstance(body.get("decode_to_ees_latency_ms"), (int, float)) and body["decode_to_ees_latency_ms"] < 0:
            patched = dict(body, decode_to_ees_latency_ms=10.0)
            return SERVER_MOD.evaluate_rehab_payload(patched)
        return SERVER_MOD.evaluate_rehab_payload(body)

    def m5_threshold_shift_ees_120(body: Any) -> Dict[str, Any]:
        out = SERVER_MOD.evaluate_rehab_payload(body)
        if isinstance(body, dict) and 80.0 < float(body.get("decode_to_ees_latency_ms", 48.0)) <= 120.0:
            out["ees_gait"]["passed"] = True
            out["rehab_ready"] = bool(out["stroke_plasticity"]["passed"] and out["wheelchair_safety"]["passed"])
        return out

    def m6_negate_wheelchair_clearance(body: Any) -> Dict[str, Any]:
        out = SERVER_MOD.evaluate_rehab_payload(body)
        if isinstance(body, dict) and float(body.get("min_obstacle_clearance_m", 0.45)) < 0.35:
            out["wheelchair_safety"]["passed"] = True
            out["rehab_ready"] = bool(out["stroke_plasticity"]["passed"] and out["ees_gait"]["passed"])
        return out

    mutants = [
        ("M1_OR_AGGREGATION", m1_or_aggregation),
        ("M2_ALLOW_NAN_FAIL_OPEN", m2_allow_nan_fail_open),
        ("M3_ALLOW_BOOL_AS_NUMBER", m3_allow_bool_as_number),
        ("M4_ALLOW_NEGATIVE_LATENCY", m4_allow_negative_latency),
        ("M5_THRESHOLD_SHIFT_EES_120", m5_threshold_shift_ees_120),
        ("M6_NEGATE_WHEELCHAIR_CLEARANCE", m6_negate_wheelchair_clearance),
    ]

    killed = 0
    survived: List[str] = []
    for name, fn in mutants:
        try:
            _invariant_oracle(fn)
            survived.append(name)
        except AssertionError:
            killed += 1

    kill_score = (killed / len(mutants)) * 100.0
    assert killed == len(mutants), f"Mutants survived: {survived}"
    return {"total_mutants": len(mutants), "killed": killed, "kill_score_pct": round(kill_score, 1)}


# ============================================================================
# DIMENSION 4: Load & Concurrency Testing (60 concurrent requests, 20 workers)
# ============================================================================
def run_load_concurrency_test(base_url: str, total_requests: int = 60, max_workers: int = 20) -> Dict[str, Any]:
    st, _, tok_resp = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        body={"tenant_id": "qa_load_tenant", "actor": "load@neurorehab.invalid", "role": "founder"},
    )
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    def worker(idx: int) -> Tuple[bool, float, str]:
        t0 = time.perf_counter()
        payload = {
            "system_name": f"LoadUnit-{idx}",
            "intent_to_actuation_ms": 110.0 + (idx % 120),
            "sessions_per_week": 5,
            "decode_to_ees_latency_ms": 40.0 + (idx % 50),
            "walk_10m_speed_gain_m_s": 0.22,
            "emergency_stop_latency_ms": 130.0 + (idx % 140),
            "min_obstacle_clearance_m": 0.42,
        }
        try:
            status, _, data = http_json(base_url, "POST", "/api/rehab/evaluate", body=payload, headers=auth_hdr)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            ok = status == 200 and isinstance(data, dict) and data.get("ok") is True
            return ok, dt_ms, "" if ok else f"status={status}"
        except Exception as exc:
            dt_ms = (time.perf_counter() - t0) * 1000.0
            return False, dt_ms, repr(exc)

    t_start = time.perf_counter()
    latencies: List[float] = []
    errors: List[str] = []
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(worker, i) for i in range(total_requests)]
        for f in as_completed(futs):
            ok, dt_ms, err = f.result()
            latencies.append(dt_ms)
            if not ok:
                errors.append(err)
    wall_s = time.perf_counter() - t_start

    latencies.sort()
    p50 = statistics.median(latencies)
    p95 = latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)]
    rps = total_requests / max(wall_s, 1e-6)
    err_rate = (len(errors) / total_requests) * 100.0
    assert len(errors) == 0, f"Load test errors ({len(errors)}/{total_requests}): {errors[:5]}"
    return {
        "requests": total_requests,
        "workers": max_workers,
        "error_rate_pct": round(err_rate, 2),
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(rps, 2),
    }


# ============================================================================
# DIMENSIONS 5 & 6: Playwright E2E + UX/HCI & Accessibility Audit
# ============================================================================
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
            for label, vp in viewports:
                context = browser.new_context(viewport=vp, color_scheme="light")
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url, wait_until="networkidle")
                page.wait_for_selector("#verdictTitle", timeout=10000)

                # Initial auto-check verdict is Ready
                initial_fig = page.locator("#cAnswerFig").inner_text().strip()
                assert initial_fig == "Ready", f"[{label}] Expected initial Ready, got {initial_fig}"

                # HCI / Accessibility / Design Style checks
                hci = page.evaluate(
                    """() => {
                        const rootStyle = getComputedStyle(document.documentElement);
                        const scrollW = document.documentElement.scrollWidth;
                        const innerW = window.innerWidth;
                        const mains = document.querySelectorAll('main').length;
                        const h1s = document.querySelectorAll('h1').length;
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                        let skippedHeading = false;
                        for (let i = 1; i < headings.length; i++) {
                            if (headings[i] - headings[i - 1] > 1) skippedHeading = true;
                        }
                        const visibleSvgs = Array.from(document.querySelectorAll('svg')).filter(s => s.getAttribute('aria-hidden') !== 'true');
                        const svgsMissingAria = visibleSvgs.filter(s => !s.getAttribute('aria-label') && !s.getAttribute('aria-labelledby')).length;
                        const svgsWithAriaLabel = visibleSvgs.filter(s => !!s.getAttribute('aria-label')).length;
                        const primaryBtns = Array.from(document.querySelectorAll('.btn:not([hidden]), .bar-btn'));
                        const minBtnHeight = Math.min(...primaryBtns.map(b => b.getBoundingClientRect().height));
                        const bodyText = document.body.innerText.toLowerCase();
                        const forbiddenMeta = ['in plain english', 'zero background', 'no jargon', 'no cliches'];
                        const metaHits = forbiddenMeta.filter(f => bodyText.includes(f));
                        return {
                            overflowPx: Math.max(0, scrollW - innerW),
                            scrollW,
                            innerW,
                            mains,
                            h1s,
                            skippedHeading,
                            visibleSvgCount: visibleSvgs.length,
                            svgsMissingAria,
                            svgsWithAriaLabel,
                            minBtnHeight: Math.round(minBtnHeight * 10) / 10,
                            metaHits,
                            tokens: {
                                paper: rootStyle.getPropertyValue('--paper').trim().toLowerCase(),
                                card: rootStyle.getPropertyValue('--card').trim().toLowerCase(),
                                espresso: rootStyle.getPropertyValue('--espresso').trim().toLowerCase(),
                                ink: rootStyle.getPropertyValue('--ink').trim().toLowerCase(),
                                rust: rootStyle.getPropertyValue('--rust').trim().toLowerCase(),
                            },
                        };
                    }"""
                )

                assert hci["scrollW"] <= hci["innerW"] + 2, f"[{label}] Horizontal overflow: {hci['scrollW']} > {hci['innerW']}"
                assert hci["mains"] == 1, f"[{label}] Expected 1 <main>, got {hci['mains']}"
                assert hci["h1s"] == 1, f"[{label}] Expected 1 <h1>, got {hci['h1s']}"
                assert not hci["skippedHeading"], f"[{label}] Skipped heading level detected"
                assert hci["svgsMissingAria"] == 0, f"[{label}] SVGs missing aria label: {hci['svgsMissingAria']}"
                assert hci["svgsWithAriaLabel"] == hci["visibleSvgCount"], f"[{label}] Not all visible SVGs have aria-label"
                assert hci["minBtnHeight"] >= 36.0, f"[{label}] Button tap target < 36px: {hci['minBtnHeight']}"
                assert len(hci["metaHits"]) == 0, f"[{label}] Forbidden meta-copy found: {hci['metaHits']}"
                assert hci["tokens"] == {
                    "paper": "#f4ede1",
                    "card": "#fbf8f2",
                    "espresso": "#2a1f19",
                    "ink": "#211a16",
                    "rust": "#9b4019",
                }, f"[{label}] House Design Style tokens mismatch: {hci['tokens']}"

                # Keyboard Tab focusability
                focused_ids: List[str] = []
                for _ in range(6):
                    page.keyboard.press("Tab")
                    fid = page.evaluate("() => document.activeElement ? (document.activeElement.id || document.activeElement.tagName) : ''")
                    if fid:
                        focused_ids.append(fid)
                assert len(set(focused_ids)) >= 3, f"[{label}] Keyboard Tab did not move focus across controls: {focused_ids}"

                # Interactive workflow 1: Failing preset -> bench redraw -> stale banner -> submit -> Hold verdict
                page.click("#failBtn")
                assert page.locator("#staleMsg").is_visible(), f"[{label}] Stale banner should appear after preset click"
                ees_pill_fail = page.locator("#lane-ees-pill").inner_text().strip()
                assert "Late by" in ees_pill_fail, f"[{label}] Bench did not redraw for failing EES: {ees_pill_fail}"

                page.click("#runBtn")
                page.wait_for_function("() => document.getElementById('cAnswerFig').textContent.trim() === 'Hold'", timeout=10000)
                verdict_txt = page.locator("#verdictTitle").inner_text()
                assert "Hold" in verdict_txt, f"[{label}] Expected Hold verdict, got {verdict_txt}"

                # Interactive workflow 2: Slider input syncs number box & SVG marker transform
                ptr_before = page.locator("#lane-ees-ptr").get_attribute("transform")
                page.locator("#eesR").fill("30")
                page.locator("#eesR").dispatch_event("input")
                assert page.locator("#ees").input_value() == "30", f"[{label}] Slider did not sync to number input"
                ptr_after = page.locator("#lane-ees-ptr").get_attribute("transform")
                assert ptr_before != ptr_after, f"[{label}] SVG pointer did not move on slider input"

                # Interactive workflow 3: Undo & Reset to example
                page.click("#undoBtn")
                assert page.locator("#sys").input_value() == "NeuroRehab-Suite-v2"
                page.click("#exampleBtn")
                assert page.locator("#ees").input_value() == "48"

                # Interactive workflow 4: Validation error UX
                page.locator("#fes").fill("5")
                page.click("#runBtn")
                assert page.locator("#fes").get_attribute("aria-invalid") == "true"
                assert "10 to 2000" in page.locator("#fes-err").inner_text()
                page.locator("#fes").fill("125")
                page.locator("#fes").dispatch_event("blur")
                assert page.locator("#fes").get_attribute("aria-invalid") is None

                # Re-run safe check -> Ready
                page.click("#runBtn")
                page.wait_for_function("() => document.getElementById('cAnswerFig').textContent.trim() === 'Ready'", timeout=10000)

                # Interactive workflow 5: Theme toggle & Print button
                theme_btn = page.locator("[data-sd-theme-toggle]")
                theme_btn.click()
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
                assert theme_btn.get_attribute("aria-pressed") == "true"
                theme_btn.click()
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"
                assert theme_btn.get_attribute("aria-pressed") == "false"

                page.evaluate("() => { window.__printCalled = false; window.print = () => { window.__printCalled = true; }; }")
                page.locator("[data-sd-print]").click()
                assert page.evaluate("() => window.__printCalled === true"), f"[{label}] Print button did not invoke window.print"

                # Re-verify zero overflow after full interaction & rendered verdict
                final_overflow = page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")
                assert final_overflow <= 2, f"[{label}] Post-interaction horizontal overflow: {final_overflow}px"

                assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{label}] JS page errors: {page_errors}"

                report[label] = {
                    "viewport": f"{vp['width']}x{vp['height']}",
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "overflow_px": max(hci["overflowPx"], final_overflow),
                    "min_btn_height_px": hci["minBtnHeight"],
                    "svgs_with_aria_label": f"{hci['svgsWithAriaLabel']}/{hci['visibleSvgCount']}",
                    "tab_focus_distinct": len(set(focused_ids)),
                }
                context.close()
        finally:
            browser.close()

    return report


def main() -> int:
    print("=" * 72)
    print("NEUROREHAB-MOBILITY — 6-DIMENSION QA VERIFICATION SUITE")
    print("=" * 72)
    with EphemeralServer() as srv:
        d1 = run_backend_contract_tests(srv.base_url)
        print(f"[1/6] Backend API & Contract Tests : PASS ({d1['passed']} assertions, {d1['http_500s']} HTTP 500s)")

        d2 = run_property_based_fuzzing(srv.base_url, num_cases=75)
        print(
            f"[2/6] Property-Based Fuzzing       : PASS ({d2['total_cases']} cases: "
            f"{d2['valid_cases']} valid + {d2['invalid_cases']} invalid, {d2['http_500s']} HTTP 500s)"
        )

        d3 = run_mutation_testing()
        print(
            f"[3/6] Mutation Testing             : PASS ({d3['killed']}/{d3['total_mutants']} killed, "
            f"kill score = {d3['kill_score_pct']}%)"
        )

        d4 = run_load_concurrency_test(srv.base_url, total_requests=60, max_workers=20)
        print(
            f"[4/6] Load & Concurrency Testing   : PASS ({d4['requests']} reqs @ {d4['workers']} workers, "
            f"err={d4['error_rate_pct']}%, p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_sec']} req/s)"
        )

        d56 = run_frontend_e2e_and_hci(srv.base_url)
        for label in ("desktop", "mobile"):
            r = d56[label]
            print(
                f"[5-6/6] Playwright E2E + HCI ({label:7s} {r['viewport']}): PASS "
                f"(console_err={r['console_errors']}, page_err={r['page_errors']}, "
                f"overflow={r['overflow_px']}px, min_btn={r['min_btn_height_px']}px, "
                f"svg_aria={r['svgs_with_aria_label']}, tab_stops={r['tab_focus_distinct']})"
            )

    print("=" * 72)
    print("ALL 6 DIMENSIONS PASSED (100% PASS)")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
