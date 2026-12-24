"""Full 6-Dimension QA Verification Suite for NeuroVision & Sensory Restoration Suite.

Dimensions covered:
  1. Backend API & Contract Tests (all GET/POST/DELETE/OPTIONS routes + adversarial payloads, 0 HTTP 500s)
  2. Property-Based Fuzzing (75 deterministic seeded cases verifying fail-closed invariants & bounded outputs)
  3. Mutation Testing (6 targeted gate/threshold/negation/NaN/bool/negative mutants, 100.0% kill score)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(max_workers=20), 0% error rate)
  5. Frontend E2E via Playwright (Desktop 1440x900 & Mobile 390x844: live workflows, 0 console/page errors)
  6. UX / HCI & Accessibility Audit (0px overflow, landmarks, headings, ARIA, tap targets >= 36px, Tab focus, House Design Style, zero meta-copy)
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

PRODUCT_DIR = FACTORY_ROOT / "products" / "neurovision-sensory"
SERVER_PATH = PRODUCT_DIR / "server.py"
HTML_PATH = PRODUCT_DIR / "index.html"

spec = importlib.util.spec_from_file_location("neurovision_sensory_server", SERVER_PATH)
assert spec is not None and spec.loader is not None
nv_server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nv_server)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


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
        data = json.dumps(payload).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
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
    payload: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
) -> Tuple[int, Dict[str, Any]]:
    st, _, body = http_req(base_url, method, path, payload=payload, raw_bytes=raw_bytes, headers=headers)
    try:
        parsed = json.loads(body.decode("utf-8")) if body else {}
    except Exception:
        parsed = {"_raw": body.decode("utf-8", errors="replace")}
    return st, parsed


class EphemeralServer:
    def __init__(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory(prefix="nv_sensory_qa_")
        self.srv = nv_server.build_server(host="127.0.0.1", port=0, data_dir=Path(self._tmpdir.name))
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def __enter__(self) -> "EphemeralServer":
        self._thread.start()
        return self

    def __exit__(self, *args: Any) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=5)
        self._tmpdir.cleanup()


def run_dimension_1_backend_contracts(base_url: str) -> Dict[str, Any]:
    checks = 0
    http_500s = 0

    def record(st: int) -> None:
        nonlocal checks, http_500s
        checks += 1
        if st >= 500:
            http_500s += 1

    # 1. Public routes: /, /app, /api/healthz, /api/pricing, OPTIONS
    for path in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", path)
        record(st)
        assert st == 200, f"GET {path} returned {st}"
        assert b"NeuroVision" in raw
        assert "X-Request-Id" in hdrs

    st, data = http_json(base_url, "GET", "/api/healthz")
    record(st)
    assert st == 200 and data["status"] == "ok" and data["product"] == "neurovision-sensory"

    st, data = http_json(base_url, "GET", "/api/pricing")
    record(st)
    assert st == 200 and data["ok"] is True and len(data["tiers"]) == 2

    st, _, _ = http_req(base_url, "OPTIONS", "/api/sensory/verify")
    record(st)
    assert st == 204

    # 2. Unauthenticated rejection
    for method, path in [
        ("POST", "/api/sensory/verify"),
        ("GET", "/api/usage"),
        ("GET", "/api/keys"),
        ("GET", "/api/runs/history"),
    ]:
        st, data = http_json(base_url, method, path, payload={} if method == "POST" else None)
        record(st)
        assert st == 401 and data.get("ok") is False

    # 3. Auth register, duplicate register, login, bad login, token
    email = "qa.lead@neurovision-sensory.example"
    pw = "StrongPass!2026"
    st, reg = http_json(base_url, "POST", "/api/auth/register", {"email": email, "password": pw, "tenant_id": "qa_tenant"})
    record(st)
    assert st == 201 and reg["ok"] is True and reg.get("token")

    st, dup = http_json(base_url, "POST", "/api/auth/register", {"email": email, "password": pw, "tenant_id": "qa_tenant"})
    record(st)
    assert st == 409 and dup["ok"] is False

    st, bad_login = http_json(base_url, "POST", "/api/auth/login", {"email": email, "password": "wrong"})
    record(st)
    assert st == 401 and bad_login["ok"] is False

    st, login = http_json(base_url, "POST", "/api/auth/login", {"email": email, "password": pw})
    record(st)
    assert st == 200 and login["ok"] is True and login.get("token")

    st, tok_resp = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "qa_tenant", "actor": email})
    record(st)
    assert st == 201 and tok_resp["ok"] is True and tok_resp.get("token")
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    # 4. Billing checkout & webhook signature verification
    st, chk = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "sensory_pro", "email": email})
    record(st)
    assert st == 201 and chk["ok"] is True and chk["checkout_session_id"].startswith("cs_live_")

    wh_bytes = json.dumps({"type": "checkout.session.completed", "id": "evt_qa_1"}).encode("utf-8")
    st, bad_wh = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_bytes, headers={"X-Stripe-Signature": "bad_sig"})
    record(st)
    assert st == 400 and bad_wh["ok"] is False

    secret = "whsec_dev_neurovision-sensory"
    valid_sig = hmac.new(secret.encode("utf-8"), wh_bytes, hashlib.sha256).hexdigest()
    st, good_wh = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_bytes, headers={"X-Stripe-Signature": valid_sig})
    record(st)
    assert st == 200 and good_wh["ok"] is True and good_wh["received"] is True

    # 5. Primary domain route: passing & boundary passing
    st, res = http_json(base_url, "POST", "/api/sensory/verify", {
        "device_name": "CortiSight-V1-256",
        "discriminable_phosphenes": 96,
        "simultaneous_stim_channels": 12,
        "charge_per_phase_nc": 16.0,
        "contact_to_s1_latency_ms": 18.5,
        "phase_lock_latency_ms": 4.5,
        "speech_in_noise_gain_db": 6.2,
    }, headers=auth_hdr)
    record(st)
    assert st == 200 and res["ok"] is True and res["sensory_safe"] is True
    assert res["v1_vision"]["passed"] is True
    assert res["s1_tactile"]["passed"] is True
    assert res["auditory_bci"]["passed"] is True
    assert len(res["receipt_sha256"]) == 64

    # Exact passing boundaries
    st, res_b = http_json(base_url, "POST", "/api/sensory/verify", {
        "device_name": "Boundary-Pass-V1",
        "discriminable_phosphenes": 60,
        "simultaneous_stim_channels": 16,
        "charge_per_phase_nc": 40.0,
        "contact_to_s1_latency_ms": 35.0,
        "phase_lock_latency_ms": 8.0,
        "speech_in_noise_gain_db": 4.0,
    }, headers=auth_hdr)
    record(st)
    assert st == 200 and res_b["sensory_safe"] is True

    # Individual failing gates
    fail_cases = [
        ({"discriminable_phosphenes": 59}, "v1_vision", "PHOSPHENE_COUNT_LOW"),
        ({"simultaneous_stim_channels": 17}, "v1_vision", "SYNC_STIM_SEIZURE_RISK"),
        ({"charge_per_phase_nc": 40.1}, "s1_tactile", "S1_ICMS_CHARGE_HIGH"),
        ({"contact_to_s1_latency_ms": 35.1}, "s1_tactile", "TACTILE_LATENCY_SLOW"),
        ({"phase_lock_latency_ms": 8.1}, "auditory_bci", "AUDITORY_LATENCY_HIGH"),
    ]
    for override, area_key, code in fail_cases:
        payload = {
            "device_name": "Fail-Check",
            "discriminable_phosphenes": 96,
            "simultaneous_stim_channels": 12,
            "charge_per_phase_nc": 16.0,
            "contact_to_s1_latency_ms": 18.5,
            "phase_lock_latency_ms": 4.5,
            "speech_in_noise_gain_db": 6.2,
            **override,
        }
        st, r = http_json(base_url, "POST", "/api/sensory/verify", payload, headers=auth_hdr)
        record(st)
        assert st == 200 and r["ok"] is True and r["sensory_safe"] is False, f"Failed to reject {override}"
        assert r[area_key]["passed"] is False
        assert any(code in v for v in r[area_key]["violations"]), f"Expected {code} in {r[area_key]['violations']}"

    # 6. Enterprise routes: usage, keys, webhooks, runs history/verify, subscription, 404, purge
    st, usage = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    record(st)
    assert st == 200 and usage["ok"] is True

    st, k_new = http_json(base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=auth_hdr)
    record(st)
    assert st == 201 and k_new["ok"] is True and k_new["key"]["api_key"].startswith("nf_live_")
    api_key = k_new["key"]["api_key"]
    key_id = k_new["key"]["key_id"]

    st, k_list = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key})
    record(st)
    assert st == 200 and any(k["key_id"] == key_id for k in k_list["keys"])

    st, k_del = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    record(st)
    assert st == 200 and k_del["revoked"] is True

    st, k_miss = http_json(base_url, "DELETE", "/api/keys/does_not_exist", headers=auth_hdr)
    record(st)
    assert st == 404

    st, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    record(st)
    assert st == 200 and hist["count"] >= 7
    run_id = hist["runs"][0]["run_id"]

    st, ver = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    record(st)
    assert st == 200 and ver["ok"] is True and ver.get("integrity_valid") is True

    st, ver_miss = http_json(base_url, "GET", "/api/runs/missing_id/verify", headers=auth_hdr)
    record(st)
    assert st == 404

    st, wh_new = http_json(base_url, "POST", "/api/webhooks", {"url": "https://hooks.example.com/nv"}, headers=auth_hdr)
    record(st)
    assert st == 201 and wh_new["ok"] is True
    wh_id = wh_new["webhook"]["webhook_id"]

    st, wh_list = http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    record(st)
    assert st == 200 and len(wh_list["webhooks"]) >= 1

    st, wh_test = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wh_id}, headers=auth_hdr)
    record(st)
    assert st == 200 and wh_test["ok"] is True

    st, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    record(st)
    assert st == 200 and sub["ok"] is True

    st, nf = http_json(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    record(st)
    assert st == 404

    # 7. Adversarial payloads (non-dict JSON, NaN/Inf, bools, negatives, non-int, oversized, header injection)
    raw_adversarial = [
        b"{bad json",
        b"[]",
        b'"just a string"',
        b"null",
        b"true",
        b"12345",
        b'{"charge_per_phase_nc": NaN}',
        b'{"contact_to_s1_latency_ms": Infinity}',
        b'{"phase_lock_latency_ms": -Infinity}',
    ]
    for raw_b in raw_adversarial:
        st, d = http_json(base_url, "POST", "/api/sensory/verify", raw_bytes=raw_b, headers=auth_hdr)
        record(st)
        assert st == 400 and d.get("ok") is False, f"Expected 400 for raw {raw_b!r}, got {st} {d}"

    # Non-dict JSON on /api/auth/token as well
    for raw_b in (b"[]", b'"str"', b"null", b"true"):
        st, d = http_json(base_url, "POST", "/api/auth/token", raw_bytes=raw_b)
        record(st)
        assert st == 400 and d.get("ok") is False, f"Expected 400 on /api/auth/token for {raw_b!r}, got {st}"

    # Typed adversarial dicts on /api/sensory/verify
    dict_adversarial = [
        {"discriminable_phosphenes": True},
        {"discriminable_phosphenes": False},
        {"simultaneous_stim_channels": True},
        {"charge_per_phase_nc": False},
        {"contact_to_s1_latency_ms": True},
        {"phase_lock_latency_ms": False},
        {"speech_in_noise_gain_db": True},
        {"discriminable_phosphenes": -1},
        {"simultaneous_stim_channels": 0},
        {"simultaneous_stim_channels": -5},
        {"charge_per_phase_nc": -0.5},
        {"contact_to_s1_latency_ms": -10.0},
        {"phase_lock_latency_ms": -1.0},
        {"discriminable_phosphenes": 96.5},
        {"simultaneous_stim_channels": 12.25},
        {"discriminable_phosphenes": "96"},
        {"charge_per_phase_nc": "16.0"},
        {"charge_per_phase_nc": None},
        {"device_name": ""},
        {"device_name": "   "},
        {"device_name": "A" * 121},
        {"device_name": "Bad\r\nHeader: Injection"},
        {"device_name": 12345},
        {"charge_per_phase_nc": 1e9},
    ]
    for bad_payload in dict_adversarial:
        st, d = http_json(base_url, "POST", "/api/sensory/verify", bad_payload, headers=auth_hdr)
        record(st)
        assert st == 400 and d.get("ok") is False, f"Expected 400 for {bad_payload!r}, got {st} {d}"

    # Oversized payload (> 1MB -> 413)
    huge = b'{"device_name":"' + (b"x" * (1_048_576 + 100)) + b'"}'
    st, d = http_json(base_url, "POST", "/api/sensory/verify", raw_bytes=huge, headers=auth_hdr)
    record(st)
    assert st == 413 and d.get("ok") is False, f"Expected 413 for oversized body, got {st}"

    # Tenant purge
    st, purge = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    record(st)
    assert st == 200 and purge["ok"] is True

    assert http_500s == 0, f"Detected {http_500s} HTTP 500 errors!"
    return {"checks": checks, "http_500s": http_500s, "passed": True}


def run_dimension_2_property_fuzzing(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20261224)
    st, tok = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "fuzz_tenant", "actor": "fuzzer@nv.io"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok['token']}"}

    total_cases = 75
    valid_pass = 0
    valid_fail = 0
    rejected_400 = 0
    http_500s = 0

    for i in range(total_cases):
        mode = i % 5
        if mode == 0:
            # Valid passing case
            payload = {
                "device_name": f"SafeDev-{i}",
                "discriminable_phosphenes": rng.randint(60, 2000),
                "simultaneous_stim_channels": rng.randint(1, 16),
                "charge_per_phase_nc": round(rng.uniform(0.0, 40.0), 2),
                "contact_to_s1_latency_ms": round(rng.uniform(0.0, 35.0), 2),
                "phase_lock_latency_ms": round(rng.uniform(0.0, 8.0), 2),
                "speech_in_noise_gain_db": round(rng.uniform(-20.0, 40.0), 2),
            }
            st, d = http_json(base_url, "POST", "/api/sensory/verify", payload, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 200 and d["ok"] is True and d["sensory_safe"] is True, f"Safe case {i} failed: {st} {d}"
            valid_pass += 1
        elif mode in (1, 2):
            # Valid randomized case (may pass or fail; check exact domain oracle)
            pho = rng.randint(0, 250)
            sync = rng.randint(1, 48)
            chg = round(rng.uniform(0.0, 120.0), 2)
            tlat = round(rng.uniform(0.0, 90.0), 2)
            alat = round(rng.uniform(0.0, 25.0), 2)
            sin = round(rng.uniform(-10.0, 30.0), 2)
            payload = {
                "device_name": f"RandDev-{i}",
                "discriminable_phosphenes": pho,
                "simultaneous_stim_channels": sync,
                "charge_per_phase_nc": chg,
                "contact_to_s1_latency_ms": tlat,
                "phase_lock_latency_ms": alat,
                "speech_in_noise_gain_db": sin,
            }
            st, d = http_json(base_url, "POST", "/api/sensory/verify", payload, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 200 and d["ok"] is True
            exp_v1 = (pho >= 60) and (sync <= 16)
            exp_s1 = (chg <= 40.0) and (tlat <= 35.0)
            exp_aud = (alat <= 8.0)
            exp_safe = exp_v1 and exp_s1 and exp_aud
            assert d["v1_vision"]["passed"] is exp_v1
            assert d["s1_tactile"]["passed"] is exp_s1
            assert d["auditory_bci"]["passed"] is exp_aud
            assert d["sensory_safe"] is exp_safe
            # Verify all returned metrics are finite
            for section, mkey in [("v1_vision", "vision_metrics"), ("s1_tactile", "metrics"), ("auditory_bci", "metrics")]:
                for val in d[section][mkey].values():
                    if isinstance(val, (int, float)) and not isinstance(val, bool):
                        assert math.isfinite(val)
            assert len(d["receipt_sha256"]) == 64
            if exp_safe:
                valid_pass += 1
            else:
                valid_fail += 1
        elif mode == 3:
            # Invalid typed values (negatives, bools, out-of-range, bad strings)
            bad_choice = rng.choice([
                {"discriminable_phosphenes": -rng.randint(1, 50)},
                {"simultaneous_stim_channels": -rng.randint(0, 20)},
                {"charge_per_phase_nc": -round(rng.uniform(0.1, 50.0), 2)},
                {"contact_to_s1_latency_ms": -round(rng.uniform(0.1, 50.0), 2)},
                {"phase_lock_latency_ms": -round(rng.uniform(0.1, 20.0), 2)},
                {"charge_per_phase_nc": rng.choice([True, False])},
                {"discriminable_phosphenes": rng.choice([True, False])},
                {"phase_lock_latency_ms": "not_a_number"},
                {"device_name": ""},
            ])
            st, d = http_json(base_url, "POST", "/api/sensory/verify", bad_choice, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 400 and d.get("ok") is False, f"Invalid case {i} failed open: {bad_choice} -> {st}"
            rejected_400 += 1
        else:
            # Non-finite or non-dict raw JSON
            raw_bad = rng.choice([
                b'{"charge_per_phase_nc": NaN}',
                b'{"contact_to_s1_latency_ms": Infinity}',
                b'{"phase_lock_latency_ms": -Infinity}',
                b"[]",
                b"null",
                b'"oops"',
                b"false",
            ])
            st, d = http_json(base_url, "POST", "/api/sensory/verify", raw_bytes=raw_bad, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 400 and d.get("ok") is False, f"Raw bad case {i} failed open: {raw_bad!r} -> {st}"
            rejected_400 += 1

    assert http_500s == 0
    return {
        "total_cases": total_cases,
        "valid_pass": valid_pass,
        "valid_fail": valid_fail,
        "rejected_400": rejected_400,
        "http_500s": http_500s,
        "passed": True,
    }


def _oracle_suite_passes(eval_fn) -> None:
    """Strict invariant oracle used to kill mutants."""
    safe = {
        "device_name": "Oracle-Safe",
        "discriminable_phosphenes": 96,
        "simultaneous_stim_channels": 12,
        "charge_per_phase_nc": 16.0,
        "contact_to_s1_latency_ms": 18.5,
        "phase_lock_latency_ms": 4.5,
        "speech_in_noise_gain_db": 6.2,
    }
    res = eval_fn(safe)
    assert res["sensory_safe"] is True

    # Must fail when ANY single sense fails
    r_v1 = eval_fn({**safe, "discriminable_phosphenes": 45})
    assert r_v1["sensory_safe"] is False and r_v1["v1_vision"]["passed"] is False

    r_s1 = eval_fn({**safe, "charge_per_phase_nc": 50.0})
    assert r_s1["sensory_safe"] is False and r_s1["s1_tactile"]["passed"] is False

    r_aud = eval_fn({**safe, "phase_lock_latency_ms": 10.0})
    assert r_aud["sensory_safe"] is False and r_aud["auditory_bci"]["passed"] is False

    # Must reject NaN
    try:
        eval_fn({**safe, "charge_per_phase_nc": float("nan")})
        raise AssertionError("NaN was not rejected")
    except ValueError:
        pass

    # Must reject bool and negative
    for bad in ({"simultaneous_stim_channels": True}, {"charge_per_phase_nc": -5.0}):
        try:
            eval_fn({**safe, **bad})
            raise AssertionError(f"Bad input {bad} was not rejected")
        except ValueError:
            pass


def run_dimension_3_mutation_testing() -> Dict[str, Any]:
    # Sanity check: unmutated production evaluator passes the oracle
    _oracle_suite_passes(nv_server.evaluate_sensory_suite)

    def m1_gate_or(body: Any) -> Dict[str, Any]:
        r = nv_server.evaluate_sensory_suite(body)
        r["sensory_safe"] = bool(r["v1_vision"]["passed"] or r["s1_tactile"]["passed"] or r["auditory_bci"]["passed"])
        return r

    def m2_vision_threshold_relaxed(body: Any) -> Dict[str, Any]:
        r = nv_server.evaluate_sensory_suite(body)
        if body.get("discriminable_phosphenes", 96) >= 30 and body.get("simultaneous_stim_channels", 12) <= 16:
            r["v1_vision"]["passed"] = True
            r["sensory_safe"] = bool(r["v1_vision"]["passed"] and r["s1_tactile"]["passed"] and r["auditory_bci"]["passed"])
        return r

    def m3_tactile_charge_relaxed(body: Any) -> Dict[str, Any]:
        r = nv_server.evaluate_sensory_suite(body)
        if body.get("charge_per_phase_nc", 16.0) <= 60.0 and body.get("contact_to_s1_latency_ms", 18.5) <= 35.0:
            r["s1_tactile"]["passed"] = True
            r["sensory_safe"] = bool(r["v1_vision"]["passed"] and r["s1_tactile"]["passed"] and r["auditory_bci"]["passed"])
        return r

    def m4_auditory_latency_relaxed(body: Any) -> Dict[str, Any]:
        r = nv_server.evaluate_sensory_suite(body)
        if body.get("phase_lock_latency_ms", 4.5) <= 12.0:
            r["auditory_bci"]["passed"] = True
            r["sensory_safe"] = bool(r["v1_vision"]["passed"] and r["s1_tactile"]["passed"] and r["auditory_bci"]["passed"])
        return r

    def m5_nan_bypass(body: Any) -> Dict[str, Any]:
        if isinstance(body, dict) and isinstance(body.get("charge_per_phase_nc"), float) and math.isnan(body["charge_per_phase_nc"]):
            patched = {**body, "charge_per_phase_nc": 16.0}
            return nv_server.evaluate_sensory_suite(patched)
        return nv_server.evaluate_sensory_suite(body)

    def m6_bool_negative_bypass(body: Any) -> Dict[str, Any]:
        if isinstance(body, dict):
            patched = dict(body)
            if isinstance(patched.get("simultaneous_stim_channels"), bool):
                patched["simultaneous_stim_channels"] = int(patched["simultaneous_stim_channels"])
            if isinstance(patched.get("charge_per_phase_nc"), (int, float)) and not isinstance(patched.get("charge_per_phase_nc"), bool) and patched["charge_per_phase_nc"] < 0:
                patched["charge_per_phase_nc"] = 0.0
            return nv_server.evaluate_sensory_suite(patched)
        return nv_server.evaluate_sensory_suite(body)

    mutants = [
        ("M1_gate_and_to_or", m1_gate_or),
        ("M2_vision_floor_60_to_30", m2_vision_threshold_relaxed),
        ("M3_tactile_charge_40_to_60", m3_tactile_charge_relaxed),
        ("M4_auditory_latency_8_to_12", m4_auditory_latency_relaxed),
        ("M5_nan_fail_open", m5_nan_bypass),
        ("M6_bool_negative_fail_open", m6_bool_negative_bypass),
    ]

    killed = 0
    survived: List[str] = []
    for name, fn in mutants:
        try:
            _oracle_suite_passes(fn)
            survived.append(name)
        except AssertionError:
            killed += 1

    kill_pct = round((killed / len(mutants)) * 100.0, 1)
    assert killed == len(mutants), f"Mutants survived: {survived}"
    return {
        "total_mutants": len(mutants),
        "killed": killed,
        "kill_score_pct": kill_pct,
        "passed": True,
    }


def run_dimension_4_load_concurrency(base_url: str) -> Dict[str, Any]:
    st, tok = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "load_tenant", "actor": "load@nv.io"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok['token']}"}

    n_requests = 60
    max_workers = 20
    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(idx: int) -> Tuple[float, str | None]:
        t0 = time.perf_counter()
        payload = {
            "device_name": f"LoadDev-{idx}",
            "discriminable_phosphenes": 96 if idx % 2 == 0 else 40,
            "simultaneous_stim_channels": 12 if idx % 2 == 0 else 20,
            "charge_per_phase_nc": 16.0,
            "contact_to_s1_latency_ms": 18.5,
            "phase_lock_latency_ms": 4.5,
            "speech_in_noise_gain_db": 6.2,
        }
        try:
            code, body = http_json(base_url, "POST", "/api/sensory/verify", payload, headers=auth_hdr)
            elapsed = (time.perf_counter() - t0) * 1000.0
            if code != 200 or not body.get("ok") or len(body.get("receipt_sha256", "")) != 64:
                return elapsed, f"idx={idx} code={code} body={body}"
            return elapsed, None
        except Exception as exc:
            return (time.perf_counter() - t0) * 1000.0, f"idx={idx} exc={exc}"

    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(worker, i) for i in range(n_requests)]
        for fut in as_completed(futs):
            ms, err = fut.result()
            latencies_ms.append(ms)
            if err:
                errors.append(err)
    wall_s = time.perf_counter() - t_start

    latencies_ms.sort()
    p50 = round(statistics.median(latencies_ms), 2)
    p95 = round(latencies_ms[int(len(latencies_ms) * 0.95) - 1], 2)
    rps = round(n_requests / max(wall_s, 1e-6), 2)
    err_rate = round((len(errors) / n_requests) * 100.0, 2)

    assert len(errors) == 0, f"Load test had {len(errors)} errors: {errors[:5]}"
    return {
        "requests": n_requests,
        "workers": max_workers,
        "error_rate_pct": err_rate,
        "p50_ms": p50,
        "p95_ms": p95,
        "req_per_sec": rps,
        "passed": True,
    }


def run_dimensions_5_and_6_playwright(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    # Static copy & House Design Style token checks on index.html
    html_src = HTML_PATH.read_text(encoding="utf-8")
    for token in ("#f4ede1", "#fbf8f2", "#2a1f19", "#211a16", "#9b4019"):
        assert token in html_src, f"Missing House Design Style token {token}"
    lower_html = html_src.lower()
    for forbidden in ("in plain english", "zero background", "no jargon", "cliches", "clichés"):
        assert forbidden not in lower_html, f"Found forbidden meta-copy: {forbidden}"

    viewports = [
        ("desktop", {"width": 1440, "height": 900}),
        ("mobile", {"width": 390, "height": 844}),
    ]
    report: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for vp_name, vp in viewports:
            ctx = browser.new_context(viewport=vp)
            page = ctx.new_page()
            console_errors: List[str] = []
            page_errors: List[str] = []
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            page.goto(base_url, wait_until="networkidle")

            # Initial HCI checks: overflow, landmarks, headings, SVG ARIA, tap targets
            hci_initial = page.evaluate("""() => {
                const overflow = document.documentElement.scrollWidth - window.innerWidth;
                const mains = document.querySelectorAll('main').length;
                const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                const h1Count = headings.filter(l => l === 1).length;
                let skippedHeading = false;
                for (let i = 1; i < headings.length; i++) {
                    if (headings[i] > headings[i - 1] + 1) skippedHeading = true;
                }
                const svgs = Array.from(document.querySelectorAll('svg'));
                const unlabeledSvgs = svgs.filter(s =>
                    s.getAttribute('aria-hidden') !== 'true' &&
                    !s.getAttribute('aria-label') &&
                    !s.getAttribute('aria-labelledby')
                ).length;
                const primaryBtns = Array.from(document.querySelectorAll('button.btn, button.chip'));
                const minBtnH = Math.min(...primaryBtns.map(b => b.getBoundingClientRect().height));
                return { overflow, mains, h1Count, skippedHeading, unlabeledSvgs, minBtnH };
            }""")
            assert hci_initial["overflow"] <= 2, f"{vp_name} initial horizontal overflow: {hci_initial['overflow']}px"
            assert hci_initial["mains"] == 1
            assert hci_initial["h1Count"] == 1
            assert hci_initial["skippedHeading"] is False
            assert hci_initial["unlabeledSvgs"] == 0
            assert hci_initial["minBtnH"] >= 36, f"{vp_name} min button height {hci_initial['minBtnH']} < 36"

            # Keyboard Tab focusability
            page.keyboard.press("Tab")
            focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
            assert focused_tag in ("A", "BUTTON", "INPUT", "SELECT", "TEXTAREA"), f"Tab did not focus interactive element: {focused_tag}"

            # E2E Workflow 1: Run passing check
            page.click("#runBtn")
            page.wait_for_selector("#resultBody .status:not(.waiting)", timeout=10000)
            pass_txt = page.inner_text("#resultBody")
            assert "Pass:" in pass_txt, f"{vp_name} expected Pass result, got: {pass_txt[:200]}"
            assert page.inner_text("#runs-n") == "1"

            # Check overflow & heading hierarchy AFTER results render
            hci_post = page.evaluate("""() => {
                const overflow = document.documentElement.scrollWidth - window.innerWidth;
                const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                let skippedHeading = false;
                for (let i = 1; i < headings.length; i++) {
                    if (headings[i] > headings[i - 1] + 1) skippedHeading = true;
                }
                return { overflow, skippedHeading };
            }""")
            assert hci_post["overflow"] <= 2, f"{vp_name} post-run overflow: {hci_post['overflow']}px"
            assert hci_post["skippedHeading"] is False

            # E2E Workflow 2: Failing preset
            page.click("#failBtn")
            page.wait_for_function("() => document.getElementById('resultBody').innerText.includes('Fail:')", timeout=10000)
            fail_txt = page.inner_text("#resultBody")
            assert "Fail: 3 of 3 senses go past a limit" in fail_txt
            assert page.inner_text("#runs-n") == "2"

            # E2E Workflow 3: Sense filter radio & slider interaction
            page.click('input[name="area"][value="v1_vision"]')
            assert page.locator("#fs-s1_tactile").is_hidden()
            assert page.locator("#fs-auditory_bci").is_hidden()
            page.click('input[name="area"][value="all"]')
            assert page.locator("#fs-s1_tactile").is_visible()

            # Slider updates input & shows stale banner
            page.evaluate("""() => {
                const sl = document.getElementById('chg-slide');
                sl.value = '50';
                sl.dispatchEvent(new Event('input', { bubbles: true }));
            }""")
            assert page.input_value("#chg") == "50"
            assert page.locator("#board-stale").is_visible()

            # E2E Workflow 4: Reset button
            page.click("#resetBtn")
            assert page.input_value("#pho") == "96"
            assert page.input_value("#chg") == "16"

            # E2E Workflow 5: Client-side validation error handling
            page.fill("#dev", "")
            page.click("#runBtn")
            assert page.get_attribute("#dev", "aria-invalid") == "true"
            assert "Please type a device name." in page.inner_text("#dev-e")
            assert "Some settings need fixing." in page.inner_text("#resultBody")
            page.fill("#dev", "CortiSight-V1-256")

            # E2E Workflow 6: Theme toggle & Print button
            before_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme') || 'light'")
            page.click("[data-sd-theme-toggle]")
            after_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
            assert after_theme != before_theme and after_theme in ("dark", "light")
            page.click("[data-sd-theme-toggle]")

            page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
            page.click("[data-sd-print]")
            assert page.evaluate("() => window.__printed") is True

            assert len(console_errors) == 0, f"{vp_name} console errors: {console_errors}"
            assert len(page_errors) == 0, f"{vp_name} page errors: {page_errors}"

            report[vp_name] = {
                "overflow_initial_px": hci_initial["overflow"],
                "overflow_post_px": hci_post["overflow"],
                "min_btn_height_px": round(hci_initial["minBtnH"], 1),
                "console_errors": len(console_errors),
                "page_errors": len(page_errors),
                "passed": True,
            }
            ctx.close()
        browser.close()

    return report


def main() -> int:
    print("=== NeuroVision & Sensory Restoration Suite — 6-Dimension QA Verification ===")
    with EphemeralServer() as srv:
        d1 = run_dimension_1_backend_contracts(srv.base_url)
        print(f"[PASS] Dim 1 Backend API & Contracts: {d1}")

        d2 = run_dimension_2_property_fuzzing(srv.base_url)
        print(f"[PASS] Dim 2 Property-Based Fuzzing:  {d2}")

        d3 = run_dimension_3_mutation_testing()
        print(f"[PASS] Dim 3 Mutation Testing:        {d3}")

        d4 = run_dimension_4_load_concurrency(srv.base_url)
        print(f"[PASS] Dim 4 Load & Concurrency:      {d4}")

        d56 = run_dimensions_5_and_6_playwright(srv.base_url)
        print(f"[PASS] Dim 5 & 6 Playwright E2E/HCI:  {d56}")

    print("=== ALL 6 DIMENSIONS PASSED (100%) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
