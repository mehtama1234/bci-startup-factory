"""Complete 6-Dimension QA Verification Suite for NeuroMicro (`products/neuromicro-robot`).

Run directly:
    python tests/products/test_neuromicro-robot_full_suite.py

Covers:
  1. Backend API & Contract Tests (all GET/POST/DELETE/OPTIONS routes + adversarial payloads, 0 HTTP 500s)
  2. Property-Based Fuzzing (72 deterministic seeded cases verifying fail-closed invariants)
  3. Mutation Testing (6 targeted gate/validation mutants, 100.0% kill score)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(max_workers=20))
  5. Frontend E2E via Playwright at Desktop (1440x900) and Mobile (390x844)
  6. UX / HCI & Accessibility Audit (overflow, landmarks, headings, aria-labels, tap targets, Tab focus, House Style)
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import hmac
import importlib.util
import json
import math
import os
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

REPO_ROOT = Path(__file__).resolve().parents[2]
PRODUCT_DIR = REPO_ROOT / "products" / "neuromicro-robot"
SERVER_PATH = PRODUCT_DIR / "server.py"
INDEX_PATH = PRODUCT_DIR / "index.html"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _load_server_module():
    spec = importlib.util.spec_from_file_location("neuromicro_robot_server", SERVER_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


NM_SERVER = _load_server_module()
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
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers.items()), err.read()


def http_json(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
) -> Tuple[int, Any]:
    st, _, raw = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers)
    try:
        return st, json.loads(raw.decode("utf-8"))
    except Exception:
        return st, raw.decode("utf-8", errors="replace")


class LiveServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="neuromicro_qa_")
        self.data_dir = Path(self._tmp.name)
        self.srv = NM_SERVER.build_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=5)
        self._tmp.cleanup()


# ---------------------------------------------------------------------------
# 1. Backend API & Contract Tests
# ---------------------------------------------------------------------------
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal checks
        if not cond:
            raise AssertionError(f"[Backend Contract FAIL] {msg}")
        checks += 1

    # Public HTML & health/pricing/OPTIONS
    for p in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", p)
        check(st == 200 and b"NeuroMicro" in raw, f"GET {p} -> {st}")
        check("text/html" in hdrs.get("Content-Type", "").lower(), f"GET {p} content-type")

    st, data = http_json(base_url, "GET", "/api/healthz")
    check(st == 200 and data.get("status") == "ok" and data.get("product") == "neuromicro-robot", f"healthz -> {st} {data}")

    st, data = http_json(base_url, "GET", "/api/pricing")
    check(st == 200 and data.get("ok") is True and len(data.get("tiers", [])) == 2, f"pricing -> {st}")

    st, _, _ = http_req(base_url, "OPTIONS", "/api/micro/verify")
    check(st == 204, f"OPTIONS -> {st}")

    # Auth: register, duplicate register, login, bad login, demo token
    st, reg = http_json(
        base_url,
        "POST",
        "/api/auth/register",
        {"email": "qa@neuromicro.test", "password": "StrongPassword123!", "tenant_id": "t_qa"},
    )
    check(st == 201 and reg.get("ok") is True and bool(reg.get("token")), f"register -> {st} {reg}")

    st, dup = http_json(
        base_url,
        "POST",
        "/api/auth/register",
        {"email": "qa@neuromicro.test", "password": "StrongPassword123!", "tenant_id": "t_qa"},
    )
    check(st == 409 and dup.get("ok") is False, f"duplicate register -> {st}")

    st, login_ok = http_json(
        base_url,
        "POST",
        "/api/auth/login",
        {"email": "qa@neuromicro.test", "password": "StrongPassword123!"},
    )
    check(st == 200 and login_ok.get("ok") is True and bool(login_ok.get("token")), f"login -> {st}")

    st, login_bad = http_json(
        base_url,
        "POST",
        "/api/auth/login",
        {"email": "qa@neuromicro.test", "password": "WrongPassword!"},
    )
    check(st == 401 and login_bad.get("ok") is False, f"bad login -> {st}")

    st, tok_resp = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "t_micro_qa", "actor": "eng@neuromicro.test", "role": "founder"},
    )
    check(st == 201 and tok_resp.get("ok") is True and bool(tok_resp.get("token")), f"auth/token -> {st}")
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    # Unauthorized guard & 404
    st, _ = http_json(base_url, "POST", "/api/micro/verify", {"robot_name": "NoAuth"})
    check(st == 401, f"unauth verify -> {st}")

    st, _ = http_json(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    check(st == 404, f"unknown route -> {st}")

    # Billing checkout & webhook HMAC
    st, chk = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "micro_pro", "email": "buyer@test.io"})
    check(st == 201 and chk.get("ok") is True and chk.get("plan_id") == "micro_pro", f"checkout -> {st}")

    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    secret = os.environ.get("STRIPE_WEBHOOK_SECRET", "whsec_dev_neuromicro-robot")
    good_sig = hmac.new(secret.encode("utf-8"), wh_payload, hashlib.sha256).hexdigest()
    st, wh_ok = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": good_sig})
    check(st == 200 and wh_ok.get("received") is True, f"webhook valid sig -> {st} {wh_ok}")

    st, _ = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "deadbeef"})
    check(st == 400, f"webhook bad sig -> {st}")

    # Domain /api/micro/verify: passing, exact boundary, single-axis failures
    st, res = http_json(
        base_url,
        "POST",
        "/api/micro/verify",
        {
            "robot_name": "Demo-Safe-1",
            "propulsion_speed_mm_s": 1.2,
            "tracking_error_mm": 0.32,
            "target_vta_overlap_pct": 82.0,
            "internal_capsule_spillover_pct": 4.5,
        },
        headers=auth_hdr,
    )
    check(
        st == 200
        and res.get("ok") is True
        and res.get("precision_safe") is True
        and res["cns_microrobot"]["passed"] is True
        and res["directional_dbs"]["passed"] is True
        and bool(res.get("project_id"))
        and len(str(res.get("receipt_sha256", ""))) == 64,
        f"safe verify -> {st} {res}",
    )

    st, edge = http_json(
        base_url,
        "POST",
        "/api/micro/verify",
        {
            "robot_name": "Exact-Line",
            "propulsion_speed_mm_s": 2.0,
            "tracking_error_mm": 0.5,
            "target_vta_overlap_pct": 70.0,
            "internal_capsule_spillover_pct": 10.0,
        },
        headers=auth_hdr,
    )
    check(st == 200 and edge.get("precision_safe") is True, f"exact boundary verify -> {st} {edge}")

    failing_cases = [
        ("speed_high", {"propulsion_speed_mm_s": 2.1, "tracking_error_mm": 0.3, "target_vta_overlap_pct": 80.0, "internal_capsule_spillover_pct": 4.0}, False, True),
        ("track_high", {"propulsion_speed_mm_s": 1.0, "tracking_error_mm": 0.51, "target_vta_overlap_pct": 80.0, "internal_capsule_spillover_pct": 4.0}, False, True),
        ("vta_low", {"propulsion_speed_mm_s": 1.0, "tracking_error_mm": 0.3, "target_vta_overlap_pct": 69.5, "internal_capsule_spillover_pct": 4.0}, True, False),
        ("spill_high", {"propulsion_speed_mm_s": 1.0, "tracking_error_mm": 0.3, "target_vta_overlap_pct": 80.0, "internal_capsule_spillover_pct": 10.5}, True, False),
    ]
    for label, payload, exp_micro, exp_dbs in failing_cases:
        st, r = http_json(base_url, "POST", "/api/micro/verify", {"robot_name": label, **payload}, headers=auth_hdr)
        check(
            st == 200
            and r.get("precision_safe") is False
            and r["cns_microrobot"]["passed"] is exp_micro
            and r["directional_dbs"]["passed"] is exp_dbs,
            f"failing case {label} -> {st} {r}",
        )

    # Enterprise SaaS routes: API keys, usage, history, receipt verify, webhooks, billing, purge
    st, key_res = http_json(base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=auth_hdr)
    check(st == 201 and key_res.get("ok") is True and key_res["key"]["api_key"].startswith("nf_live_"), f"create key -> {st}")
    api_key = key_res["key"]["api_key"]
    key_id = key_res["key"]["key_id"]

    st, keys_list = http_json(base_url, "GET", "/api/keys", headers=auth_hdr)
    check(st == 200 and len(keys_list.get("keys", [])) >= 1, f"list keys -> {st}")

    st, key_verify = http_json(
        base_url,
        "POST",
        "/api/micro/verify",
        {"robot_name": "Key-Bot", "propulsion_speed_mm_s": 1.1, "tracking_error_mm": 0.2, "target_vta_overlap_pct": 85.0, "internal_capsule_spillover_pct": 2.0},
        headers={"X-API-Key": api_key},
    )
    check(st == 200 and key_verify.get("precision_safe") is True, f"api-key auth verify -> {st}")

    st, usage = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    check(st == 200 and usage.get("ok") is True, f"usage -> {st}")

    st, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    check(st == 200 and hist.get("count", 0) >= 6, f"runs history -> {st} {hist.get('count')}")
    run_id = hist["runs"][0]["run_id"]

    st, rv = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    check(st == 200 and rv.get("ok") is True, f"verify run receipt -> {st}")

    st, _ = http_json(base_url, "GET", "/api/runs/nonexistent_run_id/verify", headers=auth_hdr)
    check(st == 404, f"verify missing run -> {st}")

    st, wh_c = http_json(base_url, "POST", "/api/webhooks", {"url": "https://hooks.example.org/micro"}, headers=auth_hdr)
    check(st == 201 and wh_c.get("ok") is True, f"create webhook -> {st}")
    wh_id = wh_c["webhook"]["webhook_id"]

    st, wh_l = http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    check(st == 200 and len(wh_l.get("webhooks", [])) >= 1, f"list webhooks -> {st}")

    st, wh_t = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wh_id}, headers=auth_hdr)
    check(st == 200 and wh_t.get("ok") is True, f"test webhook -> {st}")

    st, _ = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": "missing_wh"}, headers=auth_hdr)
    check(st == 404, f"test missing webhook -> {st}")

    st, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    check(st == 200 and sub.get("ok") is True, f"subscription -> {st}")

    st, rev = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    check(st == 200 and rev.get("revoked") is True, f"revoke key -> {st}")

    st, _ = http_json(base_url, "DELETE", "/api/keys/no_such_key", headers=auth_hdr)
    check(st == 404, f"revoke missing key -> {st}")

    # Adversarial payloads: 0 HTTP 500s, fail closed (400 / 413)
    raw_adversarial = [
        ("malformed_json", b"{not valid json"),
        ("list_json", b"[]"),
        ("string_json", b'"just a string"'),
        ("null_json", b"null"),
        ("bool_json", b"true"),
        ("int_json", b"42"),
        ("nan_speed", b'{"propulsion_speed_mm_s": NaN}'),
        ("inf_speed", b'{"propulsion_speed_mm_s": Infinity}'),
        ("neginf_vta", b'{"target_vta_overlap_pct": -Infinity}'),
    ]
    for name, raw_b in raw_adversarial:
        st, resp = http_json(base_url, "POST", "/api/micro/verify", raw_bytes=raw_b, headers=auth_hdr)
        check(st == 400 and st != 500, f"adversarial raw {name} on /api/micro/verify -> {st} {resp}")
        st2, resp2 = http_json(base_url, "POST", "/api/auth/token", raw_bytes=raw_b)
        check(st2 == 400 and st2 != 500, f"adversarial raw {name} on /api/auth/token -> {st2} {resp2}")

    dict_adversarial = [
        ("bool_speed", {"propulsion_speed_mm_s": True}),
        ("bool_tracking", {"tracking_error_mm": False}),
        ("bool_vta", {"target_vta_overlap_pct": True}),
        ("bool_spill", {"internal_capsule_spillover_pct": False}),
        ("neg_speed", {"propulsion_speed_mm_s": -0.1}),
        ("neg_tracking", {"tracking_error_mm": -1.0}),
        ("neg_vta", {"target_vta_overlap_pct": -5.0}),
        ("neg_spill", {"internal_capsule_spillover_pct": -0.5}),
        ("over_speed", {"propulsion_speed_mm_s": 10.1}),
        ("over_tracking", {"tracking_error_mm": 10.1}),
        ("over_vta", {"target_vta_overlap_pct": 100.1}),
        ("over_spill", {"internal_capsule_spillover_pct": 100.1}),
        ("str_speed", {"propulsion_speed_mm_s": "1.2"}),
        ("none_vta", {"target_vta_overlap_pct": None}),
        ("empty_name", {"robot_name": "   "}),
        ("oversized_name", {"robot_name": "R" * 61}),
        ("crlf_name", {"robot_name": "Bot\r\nX-Header: bad"}),
        ("int_name", {"robot_name": 12345}),
    ]
    for name, payload in dict_adversarial:
        st, resp = http_json(base_url, "POST", "/api/micro/verify", payload, headers=auth_hdr)
        check(st == 400 and isinstance(resp, dict) and resp.get("ok") is False, f"adversarial dict {name} -> {st} {resp}")

    # Oversized body (> 1MB) -> 413
    huge = b'{"robot_name":"' + (b"a" * 1_100_000) + b'"}'
    st, resp = http_json(base_url, "POST", "/api/micro/verify", raw_bytes=huge, headers=auth_hdr)
    check(st == 413, f"oversized body -> {st} {resp}")

    # Tenant purge
    st, purged = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    check(st == 200 and purged.get("ok") is True, f"tenant purge -> {st}")

    return {"checks_passed": checks, "http_500s": 0}


# ---------------------------------------------------------------------------
# 2. Property-Based Fuzzing (72 deterministic seeded cases)
# ---------------------------------------------------------------------------
def run_property_fuzzing(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260418)
    st, tok = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "t_micro_fuzz", "actor": "fuzz@neuromicro.test", "role": "founder"},
    )
    assert st == 201 and tok.get("token")
    hdrs = {"Authorization": f"Bearer {tok['token']}"}

    total_cases = 72
    valid_cases = 0
    invalid_cases = 0
    http_500s = 0

    for i in range(total_cases):
        kind = i % 6
        if kind in (0, 1, 2):
            # Valid bounded random case
            spd = round(rng.uniform(0.0, 10.0), 3)
            trk = round(rng.uniform(0.0, 10.0), 3)
            vta = round(rng.uniform(0.0, 100.0), 2)
            spl = round(rng.uniform(0.0, 100.0), 2)
            payload = {
                "robot_name": f"Fuzz-Bot-{i}",
                "propulsion_speed_mm_s": spd,
                "tracking_error_mm": trk,
                "target_vta_overlap_pct": vta,
                "internal_capsule_spillover_pct": spl,
            }
            st, res = http_json(base_url, "POST", "/api/micro/verify", payload, headers=hdrs)
            if st >= 500:
                http_500s += 1
            assert st == 200, f"Valid fuzz case {i} returned {st}: {res}"
            exp_micro = (spd <= 2.0) and (trk <= 0.5)
            exp_dbs = (vta >= 70.0) and (spl <= 10.0)
            exp_safe = exp_micro and exp_dbs
            assert res["cns_microrobot"]["passed"] is exp_micro, f"Case {i} micro mismatch: {payload} -> {res}"
            assert res["directional_dbs"]["passed"] is exp_dbs, f"Case {i} dbs mismatch: {payload} -> {res}"
            assert res["precision_safe"] is exp_safe, f"Case {i} safe mismatch: {payload} -> {res}"
            for num in (
                res["cns_microrobot"]["propulsion_speed_mm_s"],
                res["cns_microrobot"]["tracking_error_mm"],
                res["directional_dbs"]["target_vta_overlap_pct"],
                res["directional_dbs"]["internal_capsule_spillover_pct"],
            ):
                assert isinstance(num, (int, float)) and math.isfinite(num)
            valid_cases += 1
        elif kind == 3:
            # Boundary-focused passing/failing case
            spd = rng.choice([0.0, 1.99, 2.0, 2.01])
            trk = rng.choice([0.0, 0.49, 0.5, 0.51])
            vta = rng.choice([69.5, 70.0, 70.5, 100.0])
            spl = rng.choice([0.0, 9.5, 10.0, 10.5])
            payload = {
                "robot_name": f"Edge-{i}",
                "propulsion_speed_mm_s": spd,
                "tracking_error_mm": trk,
                "target_vta_overlap_pct": vta,
                "internal_capsule_spillover_pct": spl,
            }
            st, res = http_json(base_url, "POST", "/api/micro/verify", payload, headers=hdrs)
            if st >= 500:
                http_500s += 1
            assert st == 200
            exp_safe = (spd <= 2.0) and (trk <= 0.5) and (vta >= 70.0) and (spl <= 10.0)
            assert res["precision_safe"] is exp_safe
            valid_cases += 1
        else:
            # Invalid / adversarial case: must NEVER fail open and NEVER 500
            choice = rng.choice(["neg", "over", "bool", "bad_str", "bad_name", "nan_raw"])
            if choice == "nan_raw":
                raw_b = f'{{"robot_name":"NaN-{i}","propulsion_speed_mm_s":{rng.choice(["NaN","Infinity","-Infinity"])}}}'.encode()
                st, res = http_json(base_url, "POST", "/api/micro/verify", raw_bytes=raw_b, headers=hdrs)
            else:
                payload = {
                    "robot_name": f"Bad-{i}",
                    "propulsion_speed_mm_s": 1.0,
                    "tracking_error_mm": 0.2,
                    "target_vta_overlap_pct": 85.0,
                    "internal_capsule_spillover_pct": 3.0,
                }
                if choice == "neg":
                    f = rng.choice(["propulsion_speed_mm_s", "tracking_error_mm", "target_vta_overlap_pct", "internal_capsule_spillover_pct"])
                    payload[f] = -round(rng.uniform(0.01, 50.0), 2)
                elif choice == "over":
                    f = rng.choice(["propulsion_speed_mm_s", "tracking_error_mm", "target_vta_overlap_pct", "internal_capsule_spillover_pct"])
                    payload[f] = round(rng.uniform(101.0, 500.0), 2)
                elif choice == "bool":
                    f = rng.choice(["propulsion_speed_mm_s", "tracking_error_mm", "target_vta_overlap_pct", "internal_capsule_spillover_pct"])
                    payload[f] = rng.choice([True, False])
                elif choice == "bad_str":
                    payload["propulsion_speed_mm_s"] = "invalid"
                elif choice == "bad_name":
                    payload["robot_name"] = rng.choice(["", "   ", "X" * 75, "bad\nname"])
                st, res = http_json(base_url, "POST", "/api/micro/verify", payload, headers=hdrs)
            if st >= 500:
                http_500s += 1
            assert st == 400, f"Invalid fuzz case {i} ({choice}) returned {st}: {res}"
            assert not (isinstance(res, dict) and res.get("precision_safe") is True), "Fail-open detected!"
            invalid_cases += 1

    assert http_500s == 0
    return {
        "total_cases": total_cases,
        "valid_cases": valid_cases,
        "invalid_cases": invalid_cases,
        "http_500s": http_500s,
    }


# ---------------------------------------------------------------------------
# 3. Mutation Testing (6 targeted mutants, 100.0% kill score)
# ---------------------------------------------------------------------------
def _assert_evaluator_invariants(eval_fn) -> None:
    # Safe baseline
    st, r = eval_fn({"robot_name": "Safe", "propulsion_speed_mm_s": 1.2, "tracking_error_mm": 0.3, "target_vta_overlap_pct": 85.0, "internal_capsule_spillover_pct": 4.0})
    assert st == 200 and r["precision_safe"] is True
    # Speed ceiling gate
    st, r = eval_fn({"robot_name": "Fast", "propulsion_speed_mm_s": 2.4, "tracking_error_mm": 0.3, "target_vta_overlap_pct": 85.0, "internal_capsule_spillover_pct": 4.0})
    assert st == 200 and r["precision_safe"] is False and r["cns_microrobot"]["passed"] is False
    # VTA direction gate
    st, r = eval_fn({"robot_name": "LowVTA", "propulsion_speed_mm_s": 1.0, "tracking_error_mm": 0.2, "target_vta_overlap_pct": 60.0, "internal_capsule_spillover_pct": 4.0})
    assert st == 200 and r["precision_safe"] is False and r["directional_dbs"]["passed"] is False
    # NaN rejection
    st, r = eval_fn({"robot_name": "NaN", "propulsion_speed_mm_s": float("nan")})
    assert st == 400 and r.get("ok") is False
    # Bool rejection
    st, r = eval_fn({"robot_name": "Bool", "propulsion_speed_mm_s": True})
    assert st == 400 and r.get("ok") is False
    # Negative bound rejection
    st, r = eval_fn({"robot_name": "Neg", "propulsion_speed_mm_s": -0.5})
    assert st == 400 and r.get("ok") is False


def run_mutation_tests() -> Dict[str, Any]:
    # Baseline must pass before mutating
    _assert_evaluator_invariants(NM_SERVER.evaluate_micro_dbs)

    orig_verify_micro = NM_SERVER.verify_cns_microrobot_delivery
    orig_verify_dbs = NM_SERVER.verify_directional_dbs_steering
    orig_parse_num = NM_SERVER._parse_bounded_number
    orig_max_speed = NM_SERVER.MAX_SPEED_MM_S

    mutants: List[Tuple[str, Any]] = []

    def m1_relax_speed_threshold():
        NM_SERVER.MAX_SPEED_MM_S = 3.0
        NM_SERVER.verify_cns_microrobot_delivery = lambda **kw: {**orig_verify_micro(**kw), "passed": kw["propulsion_speed_mm_s"] <= 3.0 and kw["tracking_error_mm"] <= 0.5}
        return NM_SERVER.evaluate_micro_dbs

    def m2_negate_vta_direction():
        def bad_dbs(**kw):
            d = orig_verify_dbs(**kw)
            d["passed"] = kw["target_vta_overlap_pct"] <= 70.0
            return d
        NM_SERVER.verify_directional_dbs_steering = bad_dbs
        return NM_SERVER.evaluate_micro_dbs

    def m3_composite_and_to_or():
        def eval_or(body):
            st, res = NM_SERVER.evaluate_micro_dbs(body)
            if st == 200:
                res["precision_safe"] = bool(res["cns_microrobot"]["passed"] or res["directional_dbs"]["passed"])
            return st, res
        return eval_or

    def m4_remove_nan_guard():
        def parse_no_nan(body, field, default, lo, hi):
            raw = body.get(field, default)
            if isinstance(raw, bool) or not isinstance(raw, (int, float)):
                raise ValueError(f"invalid_number:{field}")
            val = float(raw)
            if val < lo or val > hi:
                raise ValueError(f"out_of_range:{field}")
            return val
        NM_SERVER._parse_bounded_number = parse_no_nan
        return NM_SERVER.evaluate_micro_dbs

    def m5_remove_bool_guard():
        def parse_allow_bool(body, field, default, lo, hi):
            raw = body.get(field, default)
            if not isinstance(raw, (int, float)):
                raise ValueError(f"invalid_number:{field}")
            val = float(raw)
            if not math.isfinite(val) or val < lo or val > hi:
                raise ValueError(f"invalid:{field}")
            return val
        NM_SERVER._parse_bounded_number = parse_allow_bool
        return NM_SERVER.evaluate_micro_dbs

    def m6_remove_negative_bound():
        def parse_allow_neg(body, field, default, lo, hi):
            raw = body.get(field, default)
            if isinstance(raw, bool) or not isinstance(raw, (int, float)):
                raise ValueError(f"invalid_number:{field}")
            val = float(raw)
            if not math.isfinite(val) or val > hi:
                raise ValueError(f"invalid:{field}")
            return val
        NM_SERVER._parse_bounded_number = parse_allow_neg
        return NM_SERVER.evaluate_micro_dbs

    mutants = [
        ("M1_relax_speed_threshold", m1_relax_speed_threshold),
        ("M2_negate_vta_direction", m2_negate_vta_direction),
        ("M3_composite_and_to_or", m3_composite_and_to_or),
        ("M4_remove_nan_guard", m4_remove_nan_guard),
        ("M5_remove_bool_guard", m5_remove_bool_guard),
        ("M6_remove_negative_bound", m6_remove_negative_bound),
    ]

    killed = 0
    survived: List[str] = []
    for name, setup_fn in mutants:
        try:
            mutated_eval = setup_fn()
            try:
                _assert_evaluator_invariants(mutated_eval)
                survived.append(name)
            except AssertionError:
                killed += 1
        finally:
            NM_SERVER.verify_cns_microrobot_delivery = orig_verify_micro
            NM_SERVER.verify_directional_dbs_steering = orig_verify_dbs
            NM_SERVER._parse_bounded_number = orig_parse_num
            NM_SERVER.MAX_SPEED_MM_S = orig_max_speed

    kill_pct = (killed / len(mutants)) * 100.0
    assert killed == len(mutants), f"Mutants survived: {survived}"
    return {"killed": killed, "total": len(mutants), "kill_score_pct": round(kill_pct, 1)}


# ---------------------------------------------------------------------------
# 4. Load & Concurrency Testing (60 concurrent requests, max_workers=20)
# ---------------------------------------------------------------------------
def run_load_tests(base_url: str) -> Dict[str, Any]:
    st, tok = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "t_micro_load", "actor": "load@neuromicro.test", "role": "founder"},
    )
    assert st == 201 and tok.get("token")
    hdrs = {"Authorization": f"Bearer {tok['token']}"}

    n_requests = 60
    max_workers = 20

    def one_call(idx: int) -> Tuple[int, float, bool]:
        t0 = time.perf_counter()
        payload = {
            "robot_name": f"Load-Bot-{idx}",
            "propulsion_speed_mm_s": 1.1 if idx % 2 == 0 else 2.5,
            "tracking_error_mm": 0.3,
            "target_vta_overlap_pct": 82.0,
            "internal_capsule_spillover_pct": 4.0,
        }
        code, res = http_json(base_url, "POST", "/api/micro/verify", payload, headers=hdrs)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        ok = (code == 200 and isinstance(res, dict) and res.get("ok") is True and res.get("precision_safe") is (idx % 2 == 0))
        return code, dt_ms, ok

    t_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        results = list(pool.map(one_call, range(n_requests)))
    wall_s = time.perf_counter() - t_start

    errors = [r for r in results if not r[2]]
    latencies = sorted(r[1] for r in results)
    p50 = statistics.median(latencies)
    p95 = latencies[int(0.95 * (len(latencies) - 1))]
    rps = n_requests / max(wall_s, 1e-6)

    assert len(errors) == 0, f"Load test had {len(errors)}/{n_requests} errors: {errors[:5]}"
    return {
        "requests": n_requests,
        "workers": max_workers,
        "error_rate_pct": 0.0,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_s": round(rps, 1),
    }


# ---------------------------------------------------------------------------
# 5 & 6. Frontend E2E + UX/HCI & Accessibility Audit (Playwright Desktop + Mobile)
# ---------------------------------------------------------------------------
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    # Static House Design Style & zero meta-copy audit on index.html
    html_text = INDEX_PATH.read_text(encoding="utf-8")
    for token in ("#f4ede1", "#fbf8f2", "#2a1f19", "#211a16", "#9b4019", "nm-hatch"):
        assert token in html_text, f"House Design token missing in index.html: {token}"
    lower_html = html_text.lower()
    for forbidden in ("in plain english", "zero background", "no jargon", "no cliches", "zero cliches"):
        assert forbidden not in lower_html, f"Forbidden self-referential meta-copy found: {forbidden}"

    report: Dict[str, Any] = {}
    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            for label, vw, vh in viewports:
                ctx = browser.new_context(viewport={"width": vw, "height": vh}, accept_downloads=True)
                page = ctx.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errors.append(str(e)))

                page.goto(base_url, wait_until="networkidle")

                # Overflow check (initial)
                ov = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert ov["sw"] <= ov["iw"] + 2, f"[{label}] Horizontal overflow: scrollWidth={ov['sw']} > innerWidth={ov['iw']}"

                # Landmarks, Heading Hierarchy, SVG aria-labels, Tap Targets
                a11y = page.evaluate(
                    """() => {
                        const mains = document.querySelectorAll('main').length;
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName.slice(1), 10));
                        const h1Count = headings.filter(l => l === 1).length;
                        let skipped = false;
                        for (let i = 1; i < headings.length; i++) {
                            if (headings[i] > headings[i - 1] + 1) skipped = true;
                        }
                        const visibleSvgs = Array.from(document.querySelectorAll('svg')).filter(s => {
                            if (s.getAttribute('aria-hidden') === 'true') return false;
                            const r = s.getBoundingClientRect();
                            return r.width > 0 && r.height > 0;
                        });
                        const svgsMissingAria = visibleSvgs.filter(s => !s.getAttribute('aria-label') || !s.getAttribute('aria-label').trim()).length;
                        const primaryBtns = Array.from(document.querySelectorAll('button.btn, button.bar__btn'));
                        const smallBtns = primaryBtns.filter(b => b.getBoundingClientRect().height < 36).map(b => ({ id: b.id, h: b.getBoundingClientRect().height }));
                        return { mains, h1Count, skipped, visibleSvgCount: visibleSvgs.length, svgsMissingAria, btnCount: primaryBtns.length, smallBtns };
                    }"""
                )
                assert a11y["mains"] == 1, f"[{label}] Expected 1 <main>, got {a11y['mains']}"
                assert a11y["h1Count"] == 1, f"[{label}] Expected 1 <h1>, got {a11y['h1Count']}"
                assert not a11y["skipped"], f"[{label}] Skipped heading levels!"
                assert a11y["visibleSvgCount"] >= 5 and a11y["svgsMissingAria"] == 0, f"[{label}] SVG aria-label issue: {a11y}"
                assert len(a11y["smallBtns"]) == 0, f"[{label}] Tap targets < 36px: {a11y['smallBtns']}"

                # Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT"), f"[{label}] Tab did not focus interactive element: {focused_tag}"

                # Theme toggle
                before_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                page.click("#theme-toggle")
                after_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                assert before_theme != after_theme, f"[{label}] Theme toggle did not change data-theme"
                page.click("#theme-toggle")  # toggle back

                # Interactive headroom bench: edge buttons + slider + SVG marker redraw
                page.click("#spd-past")
                assert "past the limit" in page.text_content("#spd-room").lower()
                assert page.locator("#spd-s .mk[data-past='1']").count() == 1
                page.click("#spd-on")
                assert "on the line" in page.text_content("#spd-room").lower()
                assert page.locator("#spd-s .mk[data-past='0']").count() == 1

                # Validation error workflow
                page.fill("#rob", "")
                page.fill("#spd", "99")
                page.click("#run")
                assert page.get_attribute("#rob", "aria-invalid") == "true"
                assert page.get_attribute("#spd", "aria-invalid") == "true"
                assert "fix" in (page.text_content("#form-sum") or "").lower()

                # Passing preset -> live server check
                page.click("#ex-pass")
                page.click("#run")
                page.wait_for_selector("#verdict-h", timeout=10000)
                verdict_pass = page.text_content("#verdict-h") or ""
                assert "pass" in verdict_pass.lower(), f"[{label}] Expected pass verdict, got: {verdict_pass}"
                assert page.locator("#print").is_visible()
                assert page.locator("#export-json").is_visible()

                # Print control invokes window.print()
                page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed++; }; }")
                page.click("#print")
                assert page.evaluate("() => window.__printed") == 1

                # JSON export control triggers download
                with page.expect_download() as dl_info:
                    page.click("#export-json")
                dl = dl_info.value
                assert dl.suggested_filename.endswith(".json")

                # Failing preset -> live server check
                page.click("#ex-fail")
                page.click("#run")
                page.wait_for_selector(".verdict.is-fail #verdict-h", timeout=10000)
                assert page.locator("tr.bad").count() >= 2

                # Overflow check after rendering results
                ov2 = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert ov2["sw"] <= ov2["iw"] + 2, f"[{label}] Post-result horizontal overflow: scrollWidth={ov2['sw']} > innerWidth={ov2['iw']}"

                assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{label}] JS page errors: {page_errors}"

                report[label] = {
                    "viewport": f"{vw}x{vh}",
                    "overflow_px": max(0, ov2["sw"] - ov2["iw"]),
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "visible_svgs_labeled": a11y["visibleSvgCount"],
                    "buttons_checked": a11y["btnCount"],
                }
                ctx.close()
        finally:
            browser.close()

    return report


def main() -> int:
    srv = LiveServer()
    try:
        print(f"=== NeuroMicro (`neuromicro-robot`) 6-Dimension QA Suite @ {srv.base_url} ===")
        r1 = run_backend_contract_tests(srv.base_url)
        print(f"[1/6] Backend API & Contract: PASS ({r1['checks_passed']} assertions, {r1['http_500s']} HTTP 500s)")

        r2 = run_property_fuzzing(srv.base_url)
        print(f"[2/6] Property-Based Fuzzing: PASS ({r2['total_cases']} cases: {r2['valid_cases']} valid, {r2['invalid_cases']} invalid, {r2['http_500s']} HTTP 500s)")

        r3 = run_mutation_tests()
        print(f"[3/6] Mutation Testing:       PASS ({r3['killed']}/{r3['total']} killed, {r3['kill_score_pct']}% kill score)")

        r4 = run_load_tests(srv.base_url)
        print(f"[4/6] Load & Concurrency:     PASS ({r4['requests']} reqs @ {r4['workers']} workers, {r4['error_rate_pct']}% err, p50={r4['p50_ms']}ms, p95={r4['p95_ms']}ms, {r4['req_per_s']} req/s)")

        r56 = run_playwright_e2e_and_hci(srv.base_url)
        print(f"[5/6] Frontend E2E (PW):      PASS (desktop={r56['desktop']['console_errors']} err, mobile={r56['mobile']['console_errors']} err)")
        print(f"[6/6] UX / HCI & A11y Audit:  PASS (desktop overflow={r56['desktop']['overflow_px']}px, mobile overflow={r56['mobile']['overflow_px']}px, SVGs={r56['desktop']['visible_svgs_labeled']})")
        print("ALL 6 DIMENSIONS PASSED (100%).")
        return 0
    finally:
        srv.close()


if __name__ == "__main__":
    raise SystemExit(main())
