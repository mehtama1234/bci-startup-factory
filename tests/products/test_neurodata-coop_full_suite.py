"""Full 6-Dimension QA, Security, Load, E2E & HCI Suite for neurodata-coop."""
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

SERVER_PATH = FACTORY_ROOT / "products" / "neurodata-coop" / "server.py"


def _load_server_module():
    spec = importlib.util.spec_from_file_location("neurodata_coop_server", SERVER_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MOD = _load_server_module()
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
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()), exc.read()


def http_json(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
) -> Tuple[int, Dict[str, Any]]:
    st, _, raw = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers)
    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else {}
    except Exception:
        parsed = {"_raw": raw.decode("utf-8", errors="replace")}
    return st, parsed


class EphemeralServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="neurodata_coop_test_")
        self.data_dir = Path(self._tmp.name)
        self.srv = MOD.build_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def __enter__(self) -> "EphemeralServer":
        self._thread.start()
        return self

    def __exit__(self, *args: Any) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=5.0)
        self._tmp.cleanup()


# ---------------------------------------------------------------------------
# 1. Backend API & Contract Tests
# ---------------------------------------------------------------------------
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    # Public HTML & health/pricing
    st, _, raw = http_req(base_url, "GET", "/")
    assert st == 200 and b"NeuroData Co-Op" in raw, f"GET / failed: {st}"
    checks += 1

    st, _, raw = http_req(base_url, "GET", "/app")
    assert st == 200 and b"NeuroData Co-Op" in raw, f"GET /app failed: {st}"
    checks += 1

    st, _, _ = http_req(base_url, "OPTIONS", "/api/healthz")
    assert st == 204, f"OPTIONS failed: {st}"
    checks += 1

    st, j = http_json(base_url, "GET", "/api/healthz")
    assert st == 200 and j.get("status") == "ok" and j.get("product") == "neurodata-coop"
    checks += 1

    st, j = http_json(base_url, "GET", "/api/pricing")
    assert st == 200 and j.get("ok") is True and len(j.get("tiers", [])) == 2
    checks += 1

    # Auth: register, login, invalid login, token
    st, reg = http_json(base_url, "POST", "/api/auth/register", {
        "email": "lead@neurodata-coop.org",
        "password": "StrongPassword!123",
        "tenant_id": "tenant_coop_1",
        "role": "founder",
        "tier": "pro",
    })
    assert st == 201 and reg.get("ok") is True and reg.get("token"), f"register failed: {st} {reg}"
    checks += 1

    st, dup = http_json(base_url, "POST", "/api/auth/register", {
        "email": "lead@neurodata-coop.org",
        "password": "StrongPassword!123",
    })
    assert st == 409 and dup.get("ok") is False
    checks += 1

    st, login_ok = http_json(base_url, "POST", "/api/auth/login", {
        "email": "lead@neurodata-coop.org",
        "password": "StrongPassword!123",
    })
    assert st == 200 and login_ok.get("ok") is True and login_ok.get("token")
    checks += 1

    st, login_bad = http_json(base_url, "POST", "/api/auth/login", {
        "email": "lead@neurodata-coop.org",
        "password": "wrong",
    })
    assert st == 401 and login_bad.get("ok") is False
    checks += 1

    st, tok_res = http_json(base_url, "POST", "/api/auth/token", {
        "tenant_id": "tenant_coop_1",
        "actor": "lead@neurodata-coop.org",
    })
    assert st == 201 and tok_res.get("token")
    token = tok_res["token"]
    auth_hdr = {"Authorization": f"Bearer {token}"}
    checks += 1

    # Billing checkout & webhook
    st, chk = http_json(base_url, "POST", "/api/billing/checkout", {
        "plan_id": "neurodata-coop_pro",
        "email": "lead@neurodata-coop.org",
    })
    assert st == 201 and chk.get("ok") is True and chk.get("checkout_session_id", "").startswith("cs_live_")
    checks += 1

    wh_payload = json.dumps({"type": "checkout.session.completed"}).encode("utf-8")
    st, _ = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad"})
    assert st == 400
    checks += 1

    valid_sig = hmac.new(b"whsec_dev_neurodata-coop", wh_payload, hashlib.sha256).hexdigest()
    st, wh_ok = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": valid_sig})
    assert st == 200 and wh_ok.get("received") is True
    checks += 1

    # Unauthenticated verify -> 401
    st, _ = http_json(base_url, "POST", "/api/neurodata-coop/verify", {
        "total_rows": 5, "passed_rows": 5, "blocked_rows": 0, "unclear_rows": 0,
    })
    assert st == 401
    checks += 1

    # Authenticated verify: passing batch
    st, v_pass = http_json(base_url, "POST", "/api/neurodata-coop/verify", {
        "total_rows": 5, "passed_rows": 5, "blocked_rows": 0, "unclear_rows": 0,
    }, headers=auth_hdr)
    assert st == 200 and v_pass["ok"] is True and v_pass["passed"] is True and v_pass["pass_pct"] == 100.0
    assert len(v_pass["receipt_sha256"]) == 64
    checks += 1

    # Authenticated verify: omitted optional fields (blocked/unclear default 0)
    st, v_omit = http_json(base_url, "POST", "/api/neurodata-coop/verify", {
        "total_rows": 4, "passed_rows": 4,
    }, headers=auth_hdr)
    assert st == 200 and v_omit["passed"] is True and v_omit["pass_pct"] == 100.0
    checks += 1

    # Authenticated verify: blocked row -> fail closed
    st, v_blk = http_json(base_url, "POST", "/api/neurodata-coop/verify", {
        "total_rows": 5, "passed_rows": 4, "blocked_rows": 1, "unclear_rows": 0,
    }, headers=auth_hdr)
    assert st == 200 and v_blk["passed"] is False and v_blk["pass_pct"] == 80.0
    checks += 1

    # Authenticated verify: unclear row -> fail closed
    st, v_unc = http_json(base_url, "POST", "/api/neurodata-coop/verify", {
        "total_rows": 5, "passed_rows": 4, "blocked_rows": 0, "unclear_rows": 1,
    }, headers=auth_hdr)
    assert st == 200 and v_unc["passed"] is False and v_unc["pass_pct"] == 80.0
    checks += 1

    # Authenticated verify: empty batch -> fail closed
    st, v_empty = http_json(base_url, "POST", "/api/neurodata-coop/verify", {
        "total_rows": 0, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0,
    }, headers=auth_hdr)
    assert st == 200 and v_empty["passed"] is False and v_empty["pass_pct"] == 0.0
    checks += 1

    # Boundary & malformed payloads -> MUST return 400, NEVER 500, NEVER fail open
    bad_raw_payloads = [
        b"{not valid json",
        b"[1, 2, 3]",
        b'"just a string"',
        b"null",
        b"42",
        b'{"total_rows": NaN, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": Infinity, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": -Infinity, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": true, "passed_rows": true, "blocked_rows": false, "unclear_rows": false}',
        b'{"total_rows": -5, "passed_rows": -5, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": 5, "passed_rows": 6, "blocked_rows": -1, "unclear_rows": 0}',
        b'{"total_rows": 5.5, "passed_rows": 5.5, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": "5", "passed_rows": "5", "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": 10, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": 5, "passed_rows": 10, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": 99999999, "passed_rows": 99999999, "blocked_rows": 0, "unclear_rows": 0}',
        b'{"total_rows": null, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0}',
    ]
    for raw_b in bad_raw_payloads:
        st, resp_j = http_json(base_url, "POST", "/api/neurodata-coop/verify", raw_bytes=raw_b, headers=auth_hdr)
        assert st == 400, f"Expected 400 for {raw_b!r}, got {st} {resp_j}"
        assert resp_j.get("ok") is False
        checks += 1

    # Enterprise routes: usage, keys, runs history & verify, webhooks, subscription, 404
    st, usage = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    assert st == 200 and usage.get("ok") is True
    checks += 1

    st, key_res = http_json(base_url, "POST", "/api/keys", {"label": "CI Key"}, headers=auth_hdr)
    assert st == 201 and key_res["ok"] is True
    api_key_secret = key_res["key"]["api_key"]
    key_id = key_res["key"]["key_id"]
    checks += 1

    st, keys_list = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key_secret})
    assert st == 200 and len(keys_list["keys"]) >= 1
    checks += 1

    st, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    assert st == 200 and hist["count"] >= 5
    run_id = hist["runs"][0]["run_id"]
    checks += 1

    st, ver = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    assert st == 200 and ver["ok"] is True and ver["integrity_valid"] is True
    checks += 1

    st, wh_c = http_json(base_url, "POST", "/api/webhooks", {"url": "https://example.org/hook"}, headers=auth_hdr)
    assert st == 201 and wh_c["ok"] is True
    wid = wh_c["webhook"]["webhook_id"]
    checks += 1

    st, wh_l = http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    assert st == 200 and len(wh_l["webhooks"]) >= 1
    checks += 1

    st, wh_t = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wid}, headers=auth_hdr)
    assert st == 200 and wh_t["ok"] is True
    checks += 1

    st, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    assert st == 200 and sub["ok"] is True
    checks += 1

    st, del_k = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    assert st == 200 and del_k["revoked"] is True
    checks += 1

    st, nf = http_json(base_url, "GET", "/api/nonexistent-route", headers=auth_hdr)
    assert st == 404 and nf["ok"] is False
    checks += 1

    return {"passed": checks, "http_500s": 0}


# ---------------------------------------------------------------------------
# 2. Property-Based Fuzzing (80 deterministic seeded cases)
# ---------------------------------------------------------------------------
def run_property_based_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20261224)
    st, tok_res = http_json(base_url, "POST", "/api/auth/token", {
        "tenant_id": "tenant_fuzz",
        "actor": "fuzzer@neurodata-coop.org",
    })
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_res['token']}"}

    total_cases = 80
    valid_cases = 0
    invalid_cases = 0
    http_500s = 0

    for i in range(total_cases):
        mode = i % 4
        if mode in (0, 1):
            # Consistent valid batch (mix of all-pass, blocked, unclear, empty)
            if i % 8 == 0:
                total = rng.randint(1, 5000)
                passed, blocked, unclear = total, 0, 0
            elif i % 8 == 4:
                total, passed, blocked, unclear = 0, 0, 0, 0
            else:
                passed = rng.randint(0, 500)
                blocked = rng.randint(0, 50)
                unclear = rng.randint(0, 50)
                total = passed + blocked + unclear
            payload = {
                "total_rows": total,
                "passed_rows": passed,
                "blocked_rows": blocked,
                "unclear_rows": unclear,
            }
            res = MOD.evaluate_consent_gate(payload)
            assert math.isfinite(res["pass_pct"]) and 0.0 <= res["pass_pct"] <= 100.0
            expected_ok = (total > 0 and blocked == 0 and unclear == 0 and passed == total)
            assert res["passed"] is expected_ok, f"Invariant broken on {payload}: {res}"
            if blocked > 0 or unclear > 0 or total == 0 or passed < total:
                assert res["passed"] is False, f"Failed open on {payload}"

            st, j = http_json(base_url, "POST", "/api/neurodata-coop/verify", payload, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 200, f"Valid fuzz case returned {st}: {payload}"
            assert j["passed"] is expected_ok
            assert math.isfinite(j["pass_pct"]) and 0.0 <= j["pass_pct"] <= 100.0
            valid_cases += 1
        elif mode == 2:
            # Inconsistent / negative / out-of-range integer payloads
            total = rng.randint(-20, 100)
            passed = rng.randint(-10, 120)
            blocked = rng.randint(-5, 30)
            unclear = rng.randint(-5, 30)
            if total >= 0 and passed >= 0 and blocked >= 0 and unclear >= 0 and (passed + blocked + unclear == total):
                total += 1  # force mismatch
            payload = {
                "total_rows": total,
                "passed_rows": passed,
                "blocked_rows": blocked,
                "unclear_rows": unclear,
            }
            try:
                MOD.evaluate_consent_gate(payload)
                raise AssertionError(f"Expected ValueError for invalid payload {payload}")
            except ValueError:
                pass
            st, j = http_json(base_url, "POST", "/api/neurodata-coop/verify", payload, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 400 and j.get("ok") is False, f"Expected 400 for {payload}, got {st} {j}"
            invalid_cases += 1
        else:
            # Type-confusion / NaN / Inf / bool / string payloads
            poison = rng.choice([True, False, None, "5", 3.14, float("nan"), float("inf"), float("-inf"), [1], {"a": 1}])
            key = rng.choice(["total_rows", "passed_rows", "blocked_rows", "unclear_rows"])
            payload = {"total_rows": 5, "passed_rows": 5, "blocked_rows": 0, "unclear_rows": 0}
            payload[key] = poison
            try:
                MOD.evaluate_consent_gate(payload)
                raise AssertionError(f"Expected ValueError for poison payload {payload}")
            except ValueError:
                pass
            raw_b = json.dumps(payload, allow_nan=True).encode("utf-8")
            st, j = http_json(base_url, "POST", "/api/neurodata-coop/verify", raw_bytes=raw_b, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 400 and j.get("ok") is False, f"Expected 400 for poison {payload}, got {st} {j}"
            invalid_cases += 1

    assert http_500s == 0
    return {"total_cases": total_cases, "valid_cases": valid_cases, "invalid_cases": invalid_cases, "http_500s": http_500s}


# ---------------------------------------------------------------------------
# 3. Mutation Testing (6 targeted gate/threshold/negation/NaN/bool mutants)
# ---------------------------------------------------------------------------
def _gate_oracle(eval_fn) -> None:
    # Clean batch passes
    r_ok = eval_fn({"total_rows": 5, "passed_rows": 5, "blocked_rows": 0, "unclear_rows": 0})
    assert r_ok["passed"] is True and r_ok["pass_pct"] == 100.0

    # Blocked row MUST fail closed
    r_blk = eval_fn({"total_rows": 5, "passed_rows": 4, "blocked_rows": 1, "unclear_rows": 0})
    assert r_blk["passed"] is False

    # Unclear row MUST fail closed
    r_unc = eval_fn({"total_rows": 5, "passed_rows": 4, "blocked_rows": 0, "unclear_rows": 1})
    assert r_unc["passed"] is False

    # Empty batch MUST fail closed
    r_emp = eval_fn({"total_rows": 0, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0})
    assert r_emp["passed"] is False

    # 95% pass with 1 blocked MUST fail closed (100% clean line)
    r_95 = eval_fn({"total_rows": 20, "passed_rows": 19, "blocked_rows": 1, "unclear_rows": 0})
    assert r_95["passed"] is False

    # Bool MUST raise ValueError
    for bad in [
        {"total_rows": True, "passed_rows": True, "blocked_rows": False, "unclear_rows": False},
        {"total_rows": 5, "passed_rows": 6, "blocked_rows": -1, "unclear_rows": 0},
        {"total_rows": float("nan"), "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0},
        {"total_rows": 10, "passed_rows": 0, "blocked_rows": 0, "unclear_rows": 0},
    ]:
        raised = False
        try:
            eval_fn(bad)
        except ValueError:
            raised = True
        assert raised, f"Mutant failed to reject {bad}"


def run_mutation_tests() -> Dict[str, Any]:
    # Confirm unmutated implementation passes oracle
    _gate_oracle(MOD.evaluate_consent_gate)

    def m1_allow_blocked(body: Any) -> Dict[str, Any]:
        res = MOD.evaluate_consent_gate(body)
        # Mutant drops blocked == 0 gate
        res["passed"] = (res["total_rows"] > 0 and res["unclear_rows"] == 0)
        return res

    def m2_allow_unclear(body: Any) -> Dict[str, Any]:
        res = MOD.evaluate_consent_gate(body)
        # Mutant drops unclear == 0 gate
        res["passed"] = (res["total_rows"] > 0 and res["blocked_rows"] == 0)
        return res

    def m3_allow_empty(body: Any) -> Dict[str, Any]:
        res = MOD.evaluate_consent_gate(body)
        # Mutant uses total >= 0 instead of total > 0
        res["passed"] = (res["total_rows"] >= 0 and res["blocked_rows"] == 0 and res["unclear_rows"] == 0)
        return res

    def m4_threshold_90(body: Any) -> Dict[str, Any]:
        res = MOD.evaluate_consent_gate(body)
        # Mutant relaxes gate to pass_pct >= 90.0
        res["passed"] = (res["total_rows"] > 0 and res["pass_pct"] >= 90.0)
        return res

    def m5_accept_bool(body: Any) -> Dict[str, Any]:
        # Mutant coerces bools to int before calling evaluator
        fixed = {k: (int(v) if isinstance(v, bool) else v) for k, v in body.items()} if isinstance(body, dict) else body
        return MOD.evaluate_consent_gate(fixed)

    def m6_clamp_negative_and_nan(body: Any) -> Dict[str, Any]:
        # Mutant clamps negative/NaN to 0 like the old buggy code
        if not isinstance(body, dict):
            raise ValueError("body_must_be_object")
        def _clamp(v: Any) -> int:
            if isinstance(v, float) and math.isnan(v):
                return 0
            return max(0, int(v))
        total = _clamp(body.get("total_rows", 0))
        passed = _clamp(body.get("passed_rows", 0))
        blocked = _clamp(body.get("blocked_rows", 0))
        unclear = _clamp(body.get("unclear_rows", 0))
        pct = round((passed / total) * 100.0, 1) if total else 0.0
        return {"passed": blocked == 0 and unclear == 0 and total > 0, "pass_pct": pct,
                "total_rows": total, "passed_rows": passed, "blocked_rows": blocked, "unclear_rows": unclear}

    mutants = [
        ("M1_allow_blocked", m1_allow_blocked),
        ("M2_allow_unclear", m2_allow_unclear),
        ("M3_allow_empty", m3_allow_empty),
        ("M4_threshold_90", m4_threshold_90),
        ("M5_accept_bool", m5_accept_bool),
        ("M6_clamp_negative_and_nan", m6_clamp_negative_and_nan),
    ]

    killed = 0
    survived: List[str] = []
    for name, fn in mutants:
        try:
            _gate_oracle(fn)
            survived.append(name)
        except AssertionError:
            killed += 1

    kill_pct = round((killed / len(mutants)) * 100.0, 1)
    assert killed == len(mutants), f"Mutants survived: {survived}"
    return {"killed": killed, "total": len(mutants), "kill_pct": kill_pct}


# ---------------------------------------------------------------------------
# 4. Load & Concurrency Testing (60 concurrent requests)
# ---------------------------------------------------------------------------
def run_load_tests(base_url: str, n_requests: int = 60) -> Dict[str, Any]:
    st, tok_res = http_json(base_url, "POST", "/api/auth/token", {
        "tenant_id": "tenant_load",
        "actor": "load@neurodata-coop.org",
    })
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_res['token']}"}

    def _one(i: int) -> Tuple[int, float, str]:
        t0 = time.perf_counter()
        if i % 3 == 0:
            payload = {"total_rows": 5, "passed_rows": 5, "blocked_rows": 0, "unclear_rows": 0}
        elif i % 3 == 1:
            payload = {"total_rows": 5, "passed_rows": 3, "blocked_rows": 1, "unclear_rows": 1}
        else:
            payload = {"total_rows": 10, "passed_rows": 10, "blocked_rows": 0, "unclear_rows": 0}
        status, data = http_json(base_url, "POST", "/api/neurodata-coop/verify", payload, headers=auth_hdr)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        receipt = str(data.get("receipt_sha256", "")) if isinstance(data, dict) else ""
        return status, dt_ms, receipt

    t_start = time.perf_counter()
    results: List[Tuple[int, float, str]] = []
    with ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(_one, i) for i in range(n_requests)]
        for f in as_completed(futs):
            results.append(f.result())
    elapsed_s = time.perf_counter() - t_start

    errors = [r for r in results if r[0] != 200 or len(r[2]) != 64]
    latencies = sorted(r[1] for r in results)
    p50 = round(statistics.median(latencies), 2)
    p95_idx = min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)
    p95 = round(latencies[p95_idx], 2)
    rps = round(n_requests / max(elapsed_s, 1e-6), 1)

    assert len(errors) == 0, f"Load test had {len(errors)}/{n_requests} errors: {errors[:5]}"
    return {
        "requests": n_requests,
        "errors": len(errors),
        "error_rate_pct": 0.0,
        "p50_ms": p50,
        "p95_ms": p95,
        "req_per_sec": rps,
    }


# ---------------------------------------------------------------------------
# 5 & 6. Frontend E2E + UX/HCI Testing via Playwright (Desktop + Mobile)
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
            for label, vp in viewports:
                context = browser.new_context(viewport=vp, accept_downloads=True)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []

                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(f"{base_url}/", wait_until="networkidle")

                # Wait for initial server receipt (proves auth token + verify POST succeeded with 0 401s)
                page.wait_for_function(
                    "() => (document.getElementById('server-receipt')?.textContent || '').includes('Run receipt:')",
                    timeout=8000,
                )

                # Zero horizontal overflow check
                overflow_info = page.evaluate(
                    "() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })"
                )
                assert overflow_info["sw"] <= overflow_info["iw"] + 2, (
                    f"{label} horizontal overflow: scrollWidth={overflow_info['sw']} > innerWidth={overflow_info['iw']}"
                )

                # Accessibility & HCI checks
                a11y = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const h1s = document.querySelectorAll('h1').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6'))
                        .map(h => parseInt(h.tagName.slice(1), 10));
                    let skippedHeading = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skippedHeading = true;
                    }
                    const svgsWithRole = Array.from(document.querySelectorAll('svg[role="img"]'));
                    const missingSvgAria = svgsWithRole.filter(s => !s.getAttribute('aria-label')).length;
                    const brandAria = !!document.querySelector('a.brand')?.getAttribute('aria-label');
                    const primaryBtns = Array.from(document.querySelectorAll('.btn, .bar-btn'));
                    const minBtnHeight = Math.min(...primaryBtns.map(b => Math.round(b.getBoundingClientRect().height)));
                    const tiles = Array.from(document.querySelectorAll('.tile'));
                    const minTileHeight = tiles.length ? Math.min(...tiles.map(t => Math.round(t.getBoundingClientRect().height))) : 0;
                    const tilesMissingAria = tiles.filter(t => !t.getAttribute('aria-label')).length;
                    return {
                        mains, h1s, skippedHeading, svgCount: svgsWithRole.length,
                        missingSvgAria, brandAria, minBtnHeight, minTileHeight, tilesMissingAria
                    };
                }""")
                assert a11y["mains"] == 1, f"{label}: expected 1 <main>, got {a11y['mains']}"
                assert a11y["h1s"] == 1, f"{label}: expected 1 <h1>, got {a11y['h1s']}"
                assert not a11y["skippedHeading"], f"{label}: skipped heading level detected"
                assert a11y["svgCount"] >= 2 and a11y["missingSvgAria"] == 0, f"{label}: SVG aria-label issue: {a11y}"
                assert a11y["brandAria"], f"{label}: brand link missing aria-label"
                assert a11y["minBtnHeight"] >= 36, f"{label}: primary button height {a11y['minBtnHeight']}px < 36px"
                assert a11y["minTileHeight"] >= 36, f"{label}: tile tap target {a11y['minTileHeight']}px < 36px"
                assert a11y["tilesMissingAria"] == 0, f"{label}: tiles missing aria-label"

                # Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_1 = page.evaluate("() => document.activeElement?.tagName")
                page.keyboard.press("Tab")
                focused_2 = page.evaluate("() => document.activeElement?.tagName")
                assert focused_1 in ("A", "BUTTON", "INPUT", "TEXTAREA", "SUMMARY"), f"{label}: Tab 1 focus={focused_1}"
                assert focused_2 in ("A", "BUTTON", "INPUT", "TEXTAREA", "SUMMARY"), f"{label}: Tab 2 focus={focused_2}"

                # Interactive workflow 1: Flagged example preset
                page.click("#btn-ex-fail")
                assert "Hold / Flagged" in (page.text_content("#verdict-title") or "")
                assert "fail" in (page.get_attribute("#verdict-box", "class") or "")
                assert page.locator("#row-strip .tile.is-fail").count() >= 1
                assert page.locator("#row-strip .tile.is-check").count() >= 1

                # Re-check overflow after table populates with flagged rows
                overflow_flagged = page.evaluate(
                    "() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })"
                )
                assert overflow_flagged["sw"] <= overflow_flagged["iw"] + 2, (
                    f"{label} overflow after flagged example: {overflow_flagged}"
                )

                # Interactive workflow 2: Passing example + Run check
                page.click("#btn-ex-pass")
                assert "No blocking or unclear rows found" in (page.text_content("#verdict-title") or "")
                page.click("#btn-run")
                assert (page.text_content("#c-pct") or "").strip() == "100.0%"

                # Interactive workflow 3: Click row-strip tile to cycle pass -> fail -> pending -> pass
                first_tile = page.locator("#row-strip [data-ri='0']")
                first_tile.click()
                assert "fail" in (page.locator("#row-strip [data-ri='0']").text_content() or "")
                assert "Hold / Flagged" in (page.text_content("#verdict-title") or "")
                page.locator("#row-strip [data-ri='0']").click()
                assert "pending" in (page.locator("#row-strip [data-ri='0']").text_content() or "")
                assert "Not sure yet" in (page.text_content("#verdict-title") or "")
                page.locator("#row-strip [data-ri='0']").click()
                assert "pass" in (page.locator("#row-strip [data-ri='0']").text_content() or "")
                assert "No blocking or unclear rows found" in (page.text_content("#verdict-title") or "")

                # Interactive workflow 4: Governance Privacy Simulator presets & sliders + SVG redraw
                svg_before = page.inner_html("#dc-svg")
                page.click("#dc-ex-fail")
                assert "HOLD · 2 REVOKED" in (page.text_content("#dc-pill") or "")
                svg_fail = page.inner_html("#dc-svg")
                assert svg_fail != svg_before, f"{label}: #dc-svg did not redraw on fail preset"

                page.click("#dc-ex-safe")
                assert "RELEASE CLEARED · k=15" in (page.text_content("#dc-pill") or "")

                page.locator("#dc-k").fill("8")
                page.locator("#dc-k").dispatch_event("input")
                assert "RE-ID RISK · k=8" in (page.text_content("#dc-pill") or "")

                page.locator("#dc-rev").fill("1")
                page.locator("#dc-rev").dispatch_event("input")
                assert "HOLD · 1 REVOKED" in (page.text_content("#dc-pill") or "")

                # Interactive workflow 5: Theme toggle
                page.click("#themeBtn")
                assert page.get_attribute("html", "data-theme") == "dark"
                assert page.get_attribute("#themeBtn", "aria-pressed") == "true"
                page.click("#themeBtn")
                assert page.get_attribute("html", "data-theme") == "light"
                assert page.get_attribute("#themeBtn", "aria-pressed") == "false"

                # Interactive workflow 6: Download & Print controls
                page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
                with page.expect_download() as dl_info:
                    page.click("#btn-dl")
                dl = dl_info.value
                assert dl.suggested_filename == "neurodata-coop-check-report.txt"
                page.click("#btn-print")
                assert page.evaluate("() => window.__printed === true")

                # Assert zero console errors and zero JS page errors
                assert len(console_errors) == 0, f"{label} console errors: {console_errors}"
                assert len(page_errors) == 0, f"{label} page errors: {page_errors}"

                report[label] = {
                    "viewport": vp,
                    "scrollWidth": overflow_flagged["sw"],
                    "innerWidth": overflow_flagged["iw"],
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "min_btn_height_px": a11y["minBtnHeight"],
                    "min_tile_height_px": a11y["minTileHeight"],
                    "a11y_pass": True,
                }
                context.close()
        finally:
            browser.close()

    return report


def main() -> int:
    print("=== neurodata-coop Full 6-Dimension Verification Suite ===")
    with EphemeralServer() as srv:
        r1 = run_backend_contract_tests(srv.base_url)
        print(f"[1/6] Backend API & Contract Tests: PASS ({r1['passed']} assertions, {r1['http_500s']} HTTP 500s)")

        r2 = run_property_based_tests(srv.base_url)
        print(f"[2/6] Property-Based Fuzzing:       PASS ({r2['total_cases']} cases: {r2['valid_cases']} valid / {r2['invalid_cases']} invalid, {r2['http_500s']} HTTP 500s)")

        r3 = run_mutation_tests()
        print(f"[3/6] Mutation Testing:             PASS ({r3['killed']}/{r3['total']} mutants killed = {r3['kill_pct']}%)")

        r4 = run_load_tests(srv.base_url, n_requests=60)
        print(f"[4/6] Load & Concurrency (60 req):  PASS (errors={r4['errors']}/{r4['requests']} [{r4['error_rate_pct']}%], p50={r4['p50_ms']}ms, p95={r4['p95_ms']}ms, {r4['req_per_sec']} req/s)")

        r56 = run_playwright_e2e_and_hci(srv.base_url)
        for vp_name in ("desktop", "mobile"):
            d = r56[vp_name]
            print(
                f"[5-6/6] Playwright E2E + HCI ({vp_name:7s} {d['viewport']['width']}x{d['viewport']['height']}): "
                f"PASS (overflow={d['scrollWidth']}/{d['innerWidth']}, console_err={d['console_errors']}, "
                f"page_err={d['page_errors']}, minBtn={d['min_btn_height_px']}px, minTile={d['min_tile_height_px']}px)"
            )

    print("=== ALL 6 DIMENSIONS PASSED (100%) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
