"""Complete 6-Dimension QA Verification Suite for Product #15: neurosonic-noninvasive.

Dimensions:
  1. Backend API & Contract Tests (all routes + adversarial payloads, 0 HTTP 500s)
  2. Property-Based Fuzzing (75 deterministic seeded cases)
  3. Mutation Testing (6 targeted mutants, 100.0% kill score required)
  4. Load & Concurrency Testing (60 concurrent requests, 20 workers, 0% error rate)
  5. Frontend E2E Testing via Playwright (Desktop 1440x900 + Mobile 390x844)
  6. UX / HCI, Accessibility, House Design Style & Copy Audit
"""
from __future__ import annotations

import hashlib
import hmac
import importlib.util
import json
import math
import os
import random
import re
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

PRODUCT_DIR = FACTORY_ROOT / "products" / "neurosonic-noninvasive"
SERVER_PATH = PRODUCT_DIR / "server.py"
INDEX_PATH = PRODUCT_DIR / "index.html"


def _load_product_server_module():
    spec = importlib.util.spec_from_file_location("neurosonic_noninvasive_server", SERVER_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


srv_mod = _load_product_server_module()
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
    elif method == "POST":
        data = b""
        hdrs.setdefault("Content-Length", "0")

    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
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
) -> Tuple[int, Dict[str, str], Any]:
    st, hdrs, body = http_req(base_url, method, path, payload=payload, raw_bytes=raw_bytes, headers=headers, timeout=timeout)
    try:
        parsed = json.loads(body.decode("utf-8")) if body else None
    except Exception:
        parsed = body.decode("utf-8", errors="replace")
    return st, hdrs, parsed


class EphemeralServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="neurosonic_qa_")
        self.data_dir = Path(self._tmp.name)
        self.srv = srv_mod.build_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = int(self.srv.server_address[1])
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def __enter__(self) -> "EphemeralServer":
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=3.0)
        self._tmp.cleanup()


# ============================================================================
# DIMENSION 1: BACKEND API & CONTRACT TESTS
# ============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal checks
        if not cond:
            raise AssertionError(f"[Backend API] FAILED: {msg}")
        checks += 1

    # 1. Public UI & health & pricing routes
    for ui_path in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", ui_path)
        check(st == 200, f"GET {ui_path} expected 200, got {st}")
        check(b"NeuroSonic" in raw, f"GET {ui_path} missing NeuroSonic content")
        hdr_lower = {k.lower(): v for k, v in hdrs.items()}
        check("x-request-id" in hdr_lower, f"GET {ui_path} missing X-Request-Id")
        check("x-frame-options" in hdr_lower, f"GET {ui_path} missing X-Frame-Options")

    st, _, health = http_json(base_url, "GET", "/api/healthz")
    check(st == 200 and health.get("status") == "ok" and health.get("product") == "neurosonic-noninvasive", f"healthz bad: {st} {health}")

    st, _, pricing = http_json(base_url, "GET", "/api/pricing")
    check(st == 200 and pricing.get("ok") is True and len(pricing.get("tiers", [])) == 2, f"pricing bad: {st} {pricing}")

    # 2. Auth: register, duplicate register, login, bad login, token
    email = "qa-engineer@neurosonic.example"
    password = "StrongPassword!2026"
    st, _, reg = http_json(base_url, "POST", "/api/auth/register", {"email": email, "password": password, "tenant_id": "qa_tenant_1"})
    check(st == 201 and reg.get("ok") is True and bool(reg.get("token")), f"register bad: {st} {reg}")

    st, _, dup = http_json(base_url, "POST", "/api/auth/register", {"email": email, "password": password, "tenant_id": "qa_tenant_1"})
    check(st == 409 and dup.get("ok") is False, f"duplicate register expected 409, got {st} {dup}")

    st, _, login = http_json(base_url, "POST", "/api/auth/login", {"email": email, "password": password})
    check(st == 200 and login.get("ok") is True and bool(login.get("token")), f"login bad: {st} {login}")

    st, _, bad_login = http_json(base_url, "POST", "/api/auth/login", {"email": email, "password": "wrong"})
    check(st == 401 and bad_login.get("ok") is False, f"bad login expected 401, got {st}")

    st, _, tok_resp = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "qa_tenant_2", "actor": "qa@example.invalid", "role": "engineer"})
    check(st == 201 and tok_resp.get("ok") is True and bool(tok_resp.get("token")), f"token bad: {st} {tok_resp}")
    jwt_token = tok_resp["token"]
    auth_hdr = {"Authorization": f"Bearer {jwt_token}"}

    # 3. Billing checkout & webhook HMAC verification
    st, _, co = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "noninvasive_pro", "email": email})
    check(st == 201 and co.get("ok") is True and co.get("checkout_session_id", "").startswith("cs_live_"), f"checkout bad: {st} {co}")

    wh_secret = os.environ.get("STRIPE_WEBHOOK_SECRET", "whsec_dev_neurosonic-noninvasive")
    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, _, bad_wh = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "deadbeef"})
    check(st == 400 and bad_wh.get("ok") is False, f"bad webhook sig expected 400, got {st}")

    good_sig = hmac.new(wh_secret.encode("utf-8"), wh_payload, hashlib.sha256).hexdigest()
    st, _, ok_wh = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": good_sig})
    check(st == 200 and ok_wh.get("ok") is True and ok_wh.get("received") is True, f"good webhook expected 200, got {st} {ok_wh}")

    # 4. Unauthenticated access must return 401
    st, _, unauth = http_json(base_url, "POST", "/api/noninvasive/verify", {})
    check(st == 401 and unauth.get("ok") is False, f"unauth verify expected 401, got {st}")

    # 5. Primary domain endpoint: passing default, exact boundaries, individual failures, full fail preset
    st, _, ok_default = http_json(base_url, "POST", "/api/noninvasive/verify", {}, headers=auth_hdr)
    check(
        st == 200 and ok_default.get("ok") is True and ok_default.get("noninvasive_ready") is True
        and ok_default["phased_tfus"]["passed"] is True
        and ok_default["opm_meg"]["passed"] is True
        and ok_default["sws_memory"]["passed"] is True
        and len(ok_default.get("receipt_sha256", "")) == 64,
        f"default verify failed: {st} {ok_default}",
    )

    exact_pass = {
        "system_name": "Exact-Boundary-Pass",
        "mechanical_index": 1.9,
        "ispta_mw_cm2": 720.0,
        "sensor_noise_ft_rthz": 15.0,
        "head_motion_tolerance_deg": 30.0,
        "upstate_phase_lock_pct": 80.0,
        "rem_preservation_pct": 92.0,
    }
    st, _, b_pass = http_json(base_url, "POST", "/api/noninvasive/verify", exact_pass, headers=auth_hdr)
    check(st == 200 and b_pass.get("noninvasive_ready") is True, f"exact boundary pass failed: {st} {b_pass}")

    single_failures = [
        ({"mechanical_index": 1.91}, "phased_tfus", "FDA_ACOUSTIC_LIMIT"),
        ({"ispta_mw_cm2": 720.1}, "phased_tfus", "FDA_ACOUSTIC_LIMIT"),
        ({"sensor_noise_ft_rthz": 15.1}, "opm_meg", "MEG_NOISE_HIGH"),
        ({"head_motion_tolerance_deg": 29.9}, "opm_meg", "MOTION_TOLERANCE_LOW"),
        ({"upstate_phase_lock_pct": 79.9}, "sws_memory", "PHASE_LOCK_LOW"),
        ({"rem_preservation_pct": 91.9}, "sws_memory", "REM_SUPPRESSION_RISK"),
    ]
    for override, part_key, expected_code in single_failures:
        payload = dict(exact_pass)
        payload.update(override)
        st, _, res = http_json(base_url, "POST", "/api/noninvasive/verify", payload, headers=auth_hdr)
        check(
            st == 200 and res.get("noninvasive_ready") is False and res[part_key]["passed"] is False
            and any(v.startswith(expected_code) for v in res[part_key]["violations"]),
            f"single failure {override} did not fail with {expected_code}: {st} {res}",
        )

    fail_preset = {
        "system_name": "Early-prototype-A",
        "mechanical_index": 2.2,
        "ispta_mw_cm2": 410,
        "sensor_noise_ft_rthz": 18,
        "head_motion_tolerance_deg": 42,
        "upstate_phase_lock_pct": 74,
        "rem_preservation_pct": 96,
    }
    st, _, fp = http_json(base_url, "POST", "/api/noninvasive/verify", fail_preset, headers=auth_hdr)
    check(
        st == 200 and fp.get("noninvasive_ready") is False
        and fp["phased_tfus"]["passed"] is False
        and fp["opm_meg"]["passed"] is False
        and fp["sws_memory"]["passed"] is False,
        f"fail preset bad: {st} {fp}",
    )

    # 6. Enterprise routes: usage, keys (create/list/use/delete), runs history & verify, webhooks, subscription, purge, 404
    st, _, usage = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    check(st == 200 and usage.get("ok") is True, f"usage bad: {st} {usage}")

    st, _, k_create = http_json(base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=auth_hdr)
    check(st == 201 and k_create.get("ok") is True and k_create["key"]["api_key"].startswith("nf_live_"), f"key create bad: {st} {k_create}")
    api_key = k_create["key"]["api_key"]
    key_id = k_create["key"]["key_id"]

    st, _, k_list = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key})
    check(st == 200 and k_list.get("ok") is True and len(k_list.get("keys", [])) >= 1, f"key list via X-API-Key bad: {st} {k_list}")

    st, _, k_del = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    check(st == 200 and k_del.get("revoked") is True, f"key delete bad: {st} {k_del}")

    st, _, k_revoked_use = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key})
    check(st == 401, f"revoked API key expected 401, got {st}")

    st, _, k_del404 = http_json(base_url, "DELETE", "/api/keys/nonexistent_key_id", headers=auth_hdr)
    check(st == 404, f"nonexistent key delete expected 404, got {st}")

    st, _, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    check(st == 200 and hist.get("ok") is True and hist.get("count", 0) >= 1, f"runs history bad: {st} {hist}")
    run_id = hist["runs"][0]["run_id"]

    st, _, rv = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    check(
        st == 200 and rv.get("ok") is True and rv.get("integrity_valid") is True
        and rv.get("stored_sha256") == rv.get("recomputed_sha256"),
        f"run verify bad: {st} {rv}",
    )

    st, _, rv404 = http_json(base_url, "GET", "/api/runs/nonexistent_run_id/verify", headers=auth_hdr)
    check(st == 404, f"nonexistent run verify expected 404, got {st}")

    st, _, wh_c = http_json(base_url, "POST", "/api/webhooks", {"url": "https://hooks.example.invalid/neurosonic"}, headers=auth_hdr)
    check(st == 201 and wh_c.get("ok") is True, f"webhook create bad: {st} {wh_c}")
    wh_id = wh_c["webhook"]["webhook_id"]

    st, _, wh_l = http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    check(st == 200 and len(wh_l.get("webhooks", [])) >= 1, f"webhook list bad: {st} {wh_l}")

    st, _, wh_t = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wh_id}, headers=auth_hdr)
    check(st == 200 and wh_t.get("ok") is True, f"webhook test bad: {st} {wh_t}")

    st, _, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    check(st == 200 and sub.get("ok") is True, f"subscription bad: {st} {sub}")

    st, _, nf = http_json(base_url, "GET", "/api/nonexistent-endpoint", headers=auth_hdr)
    check(st == 404 and nf.get("ok") is False, f"unknown route expected 404, got {st}")

    # 7. Adversarial payloads: 0 HTTP 500s across all malformed / non-dict / NaN / Inf / bool / negative / oversized cases
    adversarial_raw = [
        ("/api/noninvasive/verify", b"{not valid json", 400),
        ("/api/noninvasive/verify", b"[]", 400),
        ("/api/noninvasive/verify", b'"just a string"', 400),
        ("/api/noninvasive/verify", b"null", 400),
        ("/api/noninvasive/verify", b"true", 400),
        ("/api/noninvasive/verify", b"12345", 400),
        ("/api/auth/token", b"[]", 400),
        ("/api/auth/token", b"null", 400),
        ("/api/billing/checkout", b'"str"', 400),
        ("/api/noninvasive/verify", b'{"mechanical_index": NaN}', 400),
        ("/api/noninvasive/verify", b'{"ispta_mw_cm2": Infinity}', 400),
        ("/api/noninvasive/verify", b'{"head_motion_tolerance_deg": -Infinity}', 400),
        ("/api/noninvasive/verify", b'{"upstate_phase_lock_pct": NaN}', 400),
        ("/api/noninvasive/verify", b'{"rem_preservation_pct": Infinity}', 400),
    ]
    for path, raw_b, expected_st in adversarial_raw:
        st, _, resp = http_json(base_url, "POST", path, raw_bytes=raw_b, headers=auth_hdr)
        check(st == expected_st, f"adversarial raw {path} {raw_b!r}: expected {expected_st}, got {st} ({resp})")

    adversarial_dicts = [
        {"mechanical_index": True},
        {"mechanical_index": False},
        {"ispta_mw_cm2": True},
        {"sensor_noise_ft_rthz": False},
        {"head_motion_tolerance_deg": True},
        {"upstate_phase_lock_pct": True},
        {"rem_preservation_pct": False},
        {"mechanical_index": -0.01},
        {"ispta_mw_cm2": -1.0},
        {"sensor_noise_ft_rthz": -5.0},
        {"head_motion_tolerance_deg": -10.0},
        {"upstate_phase_lock_pct": -1.0},
        {"rem_preservation_pct": -1.0},
        {"mechanical_index": 5.01},
        {"ispta_mw_cm2": 5000.1},
        {"sensor_noise_ft_rthz": 200.1},
        {"head_motion_tolerance_deg": 180.1},
        {"upstate_phase_lock_pct": 100.1},
        {"rem_preservation_pct": 100.1},
        {"mechanical_index": "0.95"},
        {"ispta_mw_cm2": "abc"},
        {"sensor_noise_ft_rthz": None},
        {"head_motion_tolerance_deg": [42]},
        {"upstate_phase_lock_pct": {"v": 90}},
        {"system_name": ""},
        {"system_name": "   "},
        {"system_name": "A" * 81},
        {"system_name": "Bad\r\nHeader-Injection"},
        {"system_name": "Null\x00Byte"},
        {"system_name": 12345},
        {"system_name": None},
    ]
    for bad_d in adversarial_dicts:
        st, _, resp = http_json(base_url, "POST", "/api/noninvasive/verify", bad_d, headers=auth_hdr)
        check(st == 400 and isinstance(resp, dict) and resp.get("ok") is False, f"adversarial dict {bad_d} expected 400, got {st} {resp}")

    # Oversized payload (> 1 MiB) -> 413
    oversized = b'{"system_name":"' + (b"X" * (1_048_576 + 128)) + b'"}'
    st, _, resp = http_json(base_url, "POST", "/api/noninvasive/verify", raw_bytes=oversized, headers=auth_hdr)
    check(st == 413, f"oversized payload expected 413, got {st} {resp}")

    # Tenant purge
    st, _, purge = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    check(st == 200 and purge.get("ok") is True, f"tenant purge bad: {st} {purge}")

    return {"passed": checks, "failed": 0, "http_500s": 0}


# ============================================================================
# DIMENSION 2: PROPERTY-BASED FUZZING (75 DETERMINISTIC SEEDED CASES)
# ============================================================================
def run_property_fuzzing(base_url: str) -> Dict[str, Any]:
    st, _, tok_resp = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "qa_fuzz_tenant", "actor": "fuzzer@example.invalid", "role": "engineer"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    rng = random.Random(20261224)
    total_cases = 75
    valid_cases = 0
    invalid_cases = 0
    http_500s = 0

    for i in range(total_cases):
        mode = i % 5
        if mode in (0, 1, 2):
            # Valid finite in-bounds domain sample (mix of passing and failing)
            mi = round(rng.uniform(0.0, 5.0), 3)
            ispta = round(rng.uniform(0.0, 5000.0), 2)
            opm = round(rng.uniform(0.0, 200.0), 2)
            motion = round(rng.uniform(0.0, 180.0), 2)
            lock = round(rng.uniform(0.0, 100.0), 2)
            rem = round(rng.uniform(0.0, 100.0), 2)
            if mode == 0:
                # Bias ~1/3 of valid cases into the passing region so both outcomes are heavily exercised
                mi = round(rng.uniform(0.0, 1.9), 3)
                ispta = round(rng.uniform(0.0, 720.0), 2)
                opm = round(rng.uniform(0.0, 15.0), 2)
                motion = round(rng.uniform(30.0, 180.0), 2)
                lock = round(rng.uniform(80.0, 100.0), 2)
                rem = round(rng.uniform(92.0, 100.0), 2)

            payload = {
                "system_name": f"Fuzz-Design-{i}",
                "mechanical_index": mi,
                "ispta_mw_cm2": ispta,
                "sensor_noise_ft_rthz": opm,
                "head_motion_tolerance_deg": motion,
                "upstate_phase_lock_pct": lock,
                "rem_preservation_pct": rem,
            }
            st, _, res = http_json(base_url, "POST", "/api/noninvasive/verify", payload, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 200, f"Fuzz valid case {i} expected 200, got {st}: {res}"

            expected_tfus = (mi <= 1.9) and (ispta <= 720.0)
            expected_opm = (opm <= 15.0) and (motion >= 30.0)
            expected_sws = (lock >= 80.0) and (rem >= 92.0)
            expected_ready = expected_tfus and expected_opm and expected_sws

            assert res["phased_tfus"]["passed"] is expected_tfus, f"Fuzz {i} tfus mismatch: {payload} -> {res['phased_tfus']}"
            assert res["opm_meg"]["passed"] is expected_opm, f"Fuzz {i} opm mismatch: {payload} -> {res['opm_meg']}"
            assert res["sws_memory"]["passed"] is expected_sws, f"Fuzz {i} sws mismatch: {payload} -> {res['sws_memory']}"
            assert res["noninvasive_ready"] is expected_ready, f"Fuzz {i} gate mismatch"

            # Verify all returned metrics are finite numbers
            for section, group in (("phased_tfus", "acoustics"), ("opm_meg", "metrics"), ("sws_memory", "sleep_metrics")):
                for mk, mv in res[section][group].items():
                    assert isinstance(mv, (int, float)) and not isinstance(mv, bool) and math.isfinite(mv), f"Non-finite output {section}.{group}.{mk}={mv}"
            assert len(res.get("receipt_sha256", "")) == 64
            valid_cases += 1
        else:
            # Adversarial / out-of-bounds / non-finite / wrong-type sample: MUST fail closed (400)
            choice = rng.choice(["neg", "over", "bool", "str", "nan_raw", "inf_raw", "bad_name"])
            if choice == "nan_raw":
                key = rng.choice(list(srv_mod.NUMERIC_SPECS.keys()))
                raw_b = f'{{"{key}": NaN}}'.encode("utf-8")
                st, _, res = http_json(base_url, "POST", "/api/noninvasive/verify", raw_bytes=raw_b, headers=auth_hdr)
            elif choice == "inf_raw":
                key = rng.choice(list(srv_mod.NUMERIC_SPECS.keys()))
                sign = rng.choice(["", "-"])
                raw_b = f'{{"{key}": {sign}Infinity}}'.encode("utf-8")
                st, _, res = http_json(base_url, "POST", "/api/noninvasive/verify", raw_bytes=raw_b, headers=auth_hdr)
            else:
                payload = {"system_name": f"Fuzz-Bad-{i}"}
                key = rng.choice(list(srv_mod.NUMERIC_SPECS.keys()))
                _, hi, _ = srv_mod.NUMERIC_SPECS[key]
                if choice == "neg":
                    payload[key] = -round(rng.uniform(0.01, 50.0), 2)
                elif choice == "over":
                    payload[key] = round(hi + rng.uniform(0.1, 100.0), 2)
                elif choice == "bool":
                    payload[key] = rng.choice([True, False])
                elif choice == "str":
                    payload[key] = rng.choice(["bad", "1.0", "", "NaN"])
                else:
                    payload["system_name"] = rng.choice(["", "   ", "X" * 90, "a\nb", 42])
                st, _, res = http_json(base_url, "POST", "/api/noninvasive/verify", payload, headers=auth_hdr)

            if st >= 500:
                http_500s += 1
            assert st == 400, f"Fuzz invalid case {i} ({choice}) failed open or wrong status: {st} {res}"
            invalid_cases += 1

    assert http_500s == 0
    return {"total_cases": total_cases, "valid_cases": valid_cases, "invalid_cases": invalid_cases, "http_500s": http_500s}


# ============================================================================
# DIMENSION 3: MUTATION TESTING (6 TARGETED MUTANTS, 100% KILL SCORE)
# ============================================================================
def _run_mutation_oracle() -> None:
    """Strict specification oracle that MUST pass on unmutated code and fail on every mutant."""
    # 1. Passing baseline
    st, res = srv_mod.evaluate_noninvasive_suite({
        "system_name": "Oracle-Pass",
        "mechanical_index": 1.2,
        "ispta_mw_cm2": 500.0,
        "sensor_noise_ft_rthz": 10.0,
        "head_motion_tolerance_deg": 45.0,
        "upstate_phase_lock_pct": 85.0,
        "rem_preservation_pct": 95.0,
    })
    assert st == 200 and res["noninvasive_ready"] is True

    # 2. Single-gate failure must fail overall gate (kills OR-instead-of-AND mutant)
    st, res = srv_mod.evaluate_noninvasive_suite({
        "system_name": "Oracle-SingleFail",
        "mechanical_index": 2.2,
        "ispta_mw_cm2": 400.0,
        "sensor_noise_ft_rthz": 9.0,
        "head_motion_tolerance_deg": 45.0,
        "upstate_phase_lock_pct": 90.0,
        "rem_preservation_pct": 96.0,
    })
    assert st == 200 and res["phased_tfus"]["passed"] is False and res["noninvasive_ready"] is False

    # 3. Tight MI threshold check (kills relaxed MI threshold mutant)
    st, res = srv_mod.evaluate_noninvasive_suite({"mechanical_index": 1.95})
    assert st == 200 and res["phased_tfus"]["passed"] is False and res["noninvasive_ready"] is False

    # 4. Head motion tolerance direction check (kills negated motion comparison mutant)
    st, res = srv_mod.evaluate_noninvasive_suite({"head_motion_tolerance_deg": 25.0})
    assert st == 200 and res["opm_meg"]["passed"] is False and res["noninvasive_ready"] is False
    st, res = srv_mod.evaluate_noninvasive_suite({"head_motion_tolerance_deg": 45.0})
    assert st == 200 and res["opm_meg"]["passed"] is True and res["noninvasive_ready"] is True

    # 5. NaN must fail closed with 400 (kills NaN guard removal mutant)
    st, res = srv_mod.evaluate_noninvasive_suite({"mechanical_index": float("nan")})
    assert st == 400 and res.get("ok") is False

    # 6. Boolean must fail closed with 400 (kills bool guard removal mutant)
    st, res = srv_mod.evaluate_noninvasive_suite({"mechanical_index": True})
    assert st == 400 and res.get("ok") is False

    # 7. Negative value must fail closed with 400 (kills negative bound removal mutant)
    st, res = srv_mod.evaluate_noninvasive_suite({"mechanical_index": -0.5})
    assert st == 400 and res.get("ok") is False


def run_mutation_tests() -> Dict[str, Any]:
    # Baseline oracle must pass on real code
    _run_mutation_oracle()

    mutants: List[Tuple[str, Callable[[], Callable[[], None]]]] = []

    # Mutant 1: Combine sub-gates with OR instead of AND
    def m1_apply() -> Callable[[], None]:
        orig = srv_mod.evaluate_noninvasive_suite
        def mutated(body: Any):
            st, res = orig(body)
            if st == 200:
                res["noninvasive_ready"] = bool(
                    res["phased_tfus"]["passed"] or res["opm_meg"]["passed"] or res["sws_memory"]["passed"]
                )
            return st, res
        srv_mod.evaluate_noninvasive_suite = mutated
        return lambda: setattr(srv_mod, "evaluate_noninvasive_suite", orig)
    mutants.append(("M1_GATE_OR_INSTEAD_OF_AND", m1_apply))

    # Mutant 2: Relax tFUS MI limit from 1.9 to 2.5
    def m2_apply() -> Callable[[], None]:
        orig = srv_mod.verify_phased_tfus_aberration
        def mutated(**kwargs):
            mi = kwargs.get("mechanical_index", 0.95)
            kwargs["mechanical_index"] = 1.5 if mi <= 2.5 else mi
            return orig(**kwargs)
        srv_mod.verify_phased_tfus_aberration = mutated
        return lambda: setattr(srv_mod, "verify_phased_tfus_aberration", orig)
    mutants.append(("M2_TFUS_MI_THRESHOLD_RELAXED", m2_apply))

    # Mutant 3: Negate OPM head motion tolerance gate (< 30 flipped to > 30)
    def m3_apply() -> Callable[[], None]:
        orig = srv_mod.verify_opm_spintronic_meg
        def mutated(**kwargs):
            mot = kwargs.get("head_motion_tolerance_deg", 42.0)
            kwargs["head_motion_tolerance_deg"] = 40.0 if mot < 30.0 else 20.0
            return orig(**kwargs)
        srv_mod.verify_opm_spintronic_meg = mutated
        return lambda: setattr(srv_mod, "verify_opm_spintronic_meg", orig)
    mutants.append(("M3_OPM_MOTION_NEGATED", m3_apply))

    # Mutant 4: Remove NaN/Infinity finiteness guard
    def m4_apply() -> Callable[[], None]:
        orig = srv_mod._parse_finite_float
        def mutated(body, key, min_val, max_val, default):
            if key not in body:
                return default, None
            raw = body[key]
            if isinstance(raw, bool) or not isinstance(raw, (int, float)):
                return None, "bad"
            val = float(raw)
            if val < min_val or val > max_val:
                return None, "range"
            return val, None
        srv_mod._parse_finite_float = mutated
        return lambda: setattr(srv_mod, "_parse_finite_float", orig)
    mutants.append(("M4_NAN_GUARD_REMOVED", m4_apply))

    # Mutant 5: Remove boolean guard
    def m5_apply() -> Callable[[], None]:
        orig = srv_mod._parse_finite_float
        def mutated(body, key, min_val, max_val, default):
            if key not in body:
                return default, None
            raw = body[key]
            if not isinstance(raw, (int, float)):
                return None, "bad"
            val = float(raw)
            if not math.isfinite(val) or val < min_val or val > max_val:
                return None, "range"
            return val, None
        srv_mod._parse_finite_float = mutated
        return lambda: setattr(srv_mod, "_parse_finite_float", orig)
    mutants.append(("M5_BOOL_GUARD_REMOVED", m5_apply))

    # Mutant 6: Remove negative lower-bound guard
    def m6_apply() -> Callable[[], None]:
        orig = srv_mod._parse_finite_float
        def mutated(body, key, min_val, max_val, default):
            if key not in body:
                return default, None
            raw = body[key]
            if isinstance(raw, bool) or not isinstance(raw, (int, float)):
                return None, "bad"
            val = float(raw)
            if not math.isfinite(val) or val > max_val:
                return None, "range"
            return val, None
        srv_mod._parse_finite_float = mutated
        return lambda: setattr(srv_mod, "_parse_finite_float", orig)
    mutants.append(("M6_NEGATIVE_GUARD_REMOVED", m6_apply))

    killed = 0
    survived: List[str] = []
    for name, apply_fn in mutants:
        restore = apply_fn()
        try:
            _run_mutation_oracle()
            survived.append(name)
        except AssertionError:
            killed += 1
        finally:
            restore()

    kill_pct = (killed / len(mutants)) * 100.0
    assert killed == len(mutants), f"Mutation test failed! Survived mutants: {survived}"
    return {"killed": killed, "total": len(mutants), "kill_score_pct": kill_pct, "survived": survived}


# ============================================================================
# DIMENSION 4: LOAD & CONCURRENCY TESTING (60 REQUESTS, 20 WORKERS)
# ============================================================================
def run_load_concurrency_tests(base_url: str) -> Dict[str, Any]:
    st, _, tok_resp = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "qa_load_tenant", "actor": "load@example.invalid", "role": "engineer"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    n_requests = 60
    max_workers = 20
    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(idx: int) -> Tuple[float, str | None]:
        payload = {
            "system_name": f"Load-Run-{idx}",
            "mechanical_index": 0.95 if idx % 2 == 0 else 2.1,
            "ispta_mw_cm2": 420.0,
            "sensor_noise_ft_rthz": 9.5,
            "head_motion_tolerance_deg": 42.0,
            "upstate_phase_lock_pct": 86.5,
            "rem_preservation_pct": 96.0,
        }
        t0 = time.perf_counter()
        try:
            st_code, _, res = http_json(base_url, "POST", "/api/noninvasive/verify", payload, headers=auth_hdr, timeout=15.0)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            if st_code != 200 or not isinstance(res, dict) or res.get("ok") is not True:
                return elapsed_ms, f"req {idx}: status={st_code} body={res}"
            expected_ready = (idx % 2 == 0)
            if res.get("noninvasive_ready") is not expected_ready:
                return elapsed_ms, f"req {idx}: ready={res.get('noninvasive_ready')} expected={expected_ready}"
            return elapsed_ms, None
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return elapsed_ms, f"req {idx}: exception={exc!r}"

    wall_t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(worker, i) for i in range(n_requests)]
        for fut in as_completed(futs):
            lat, err = fut.result()
            latencies_ms.append(lat)
            if err:
                errors.append(err)
    wall_s = time.perf_counter() - wall_t0

    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95 = latencies_ms[min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)]
    rps = n_requests / wall_s if wall_s > 0 else 0.0
    error_rate = (len(errors) / n_requests) * 100.0

    assert len(errors) == 0, f"Load test had {len(errors)} errors: {errors[:5]}"
    return {
        "requests": n_requests,
        "workers": max_workers,
        "errors": len(errors),
        "error_rate_pct": error_rate,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(rps, 2),
    }


# ============================================================================
# DIMENSIONS 5 & 6: PLAYWRIGHT E2E + UX / HCI & ACCESSIBILITY AUDIT
# ============================================================================
def run_frontend_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    # Static copy & palette audit on index.html
    html_text = INDEX_PATH.read_text(encoding="utf-8")
    lower_html = html_text.lower()
    forbidden_meta = ["in plain english", "zero background", "no jargon", "cliches", "clichés"]
    for phrase in forbidden_meta:
        assert phrase not in lower_html, f"Forbidden self-referential meta-copy found: {phrase!r}"

    for token_check in ("--paper:#f4ede1", "--card:#fbf8f2", "--espresso:#2a1f19", "--ink:#211a16", "--rust:#9b4019"):
        assert token_check in html_text, f"House Design Style token missing: {token_check}"

    viewports = [
        ("desktop", 1440, 900),
        ("mobile", 390, 844),
    ]
    report: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for label, vw, vh in viewports:
                context = browser.new_context(viewport={"width": vw, "height": vh})
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url, wait_until="networkidle")
                # Wait for demo token initialization
                page.wait_for_function("() => document.getElementById('status').textContent.includes('Ready.')", timeout=8000)

                # 1. HCI / Accessibility structure checks
                audit = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const h1s = document.querySelectorAll('h1').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => Number(h.tagName[1]));
                    let skipped = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skipped = true;
                    }
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    const svgsMissingAria = svgs.filter(s => !s.getAttribute('aria-label') && s.getAttribute('aria-hidden') !== 'true').length;
                    const ranges = Array.from(document.querySelectorAll('input[type=range]'));
                    const rangesMissingAria = ranges.filter(r => !r.getAttribute('aria-label')).length;
                    const buttons = Array.from(document.querySelectorAll('button')).filter(b => b.offsetParent !== null);
                    const minBtnH = buttons.reduce((acc, b) => Math.min(acc, b.getBoundingClientRect().height), 999);
                    const overflowBefore = document.documentElement.scrollWidth - window.innerWidth;
                    const rootStyle = getComputedStyle(document.documentElement);
                    return {
                        mains,
                        h1s,
                        skipped,
                        svgs: svgs.length,
                        svgsMissingAria,
                        ranges: ranges.length,
                        rangesMissingAria,
                        buttonCount: buttons.length,
                        minBtnH,
                        overflowBefore,
                        paper: rootStyle.getPropertyValue('--paper').trim(),
                        card: rootStyle.getPropertyValue('--card').trim(),
                        rust: rootStyle.getPropertyValue('--rust').trim(),
                    };
                }""")

                assert audit["mains"] == 1, f"[{label}] Expected 1 <main>, got {audit['mains']}"
                assert audit["h1s"] == 1, f"[{label}] Expected 1 <h1>, got {audit['h1s']}"
                assert audit["skipped"] is False, f"[{label}] Skipped heading levels detected"
                assert audit["svgs"] >= 1 and audit["svgsMissingAria"] == 0, f"[{label}] SVG aria-label missing: {audit}"
                assert audit["ranges"] == 6 and audit["rangesMissingAria"] == 0, f"[{label}] Range aria-label missing: {audit}"
                assert audit["minBtnH"] >= 36.0, f"[{label}] Tap target < 36px: {audit['minBtnH']}"
                assert audit["overflowBefore"] <= 2, f"[{label}] Horizontal overflow before run: {audit['overflowBefore']}px"

                # 2. Keyboard Tab focusability
                page.keyboard.press("Tab")
                active_tag_1 = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                page.keyboard.press("Tab")
                active_tag_2 = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert active_tag_1 in ("A", "BUTTON", "INPUT") and active_tag_2 in ("A", "BUTTON", "INPUT"), (
                    f"[{label}] Keyboard Tab did not focus interactive elements: {active_tag_1}, {active_tag_2}"
                )

                # 3. Live workflow: Run check (passing default)
                page.evaluate("() => { window.__printCalls = 0; window.print = () => { window.__printCalls += 1; }; }")
                page.click("#run")
                page.wait_for_selector(".verdict[data-state='ready']", timeout=8000)
                verdict_txt = page.locator("#c-verdict .fig").text_content()
                parts_txt = page.locator("#c-parts .fig").text_content()
                assert verdict_txt == "Ready" and parts_txt == "3 of 3", f"[{label}] Passing run mismatch: {verdict_txt}, {parts_txt}"

                # Check overflow AFTER results table is rendered
                overflow_after = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_after <= 2, f"[{label}] Horizontal overflow after run: {overflow_after}px"

                # Test Print verdict button
                page.click("#print-verdict")
                print_calls = page.evaluate("() => window.__printCalls")
                assert print_calls == 1, f"[{label}] Print verdict button did not invoke window.print()"

                # 4. Slider interaction -> updates input & marks results stale
                page.locator("#mi-s").evaluate("el => { el.value = '2.4'; el.dispatchEvent(new Event('input', { bubbles: true })); }")
                assert page.locator("#mi").input_value() == "2.4", f"[{label}] Slider did not sync to #mi"
                assert page.locator("#results").get_attribute("data-stale") is not None, f"[{label}] Results not marked stale on slider change"

                # 5. Failing preset -> Run check -> Hold verdict
                page.click("#ex-fail")
                assert "hold" in (page.locator("#gate").text_content() or "").lower(), f"[{label}] Preview gate did not predict hold"
                page.click("#run")
                page.wait_for_selector(".verdict[data-state='hold']", timeout=8000)
                assert page.locator("#c-verdict .fig").text_content() == "Hold", f"[{label}] Failing run did not show Hold"
                assert page.locator("#c-parts .fig").text_content() == "0 of 3", f"[{label}] Failing preset expected 0 of 3"

                # 6. Client validation error workflow
                page.fill("#sys", "")
                page.fill("#mi", "99")
                page.click("#run")
                assert page.locator("#sys").get_attribute("aria-invalid") == "true", f"[{label}] Empty #sys not marked aria-invalid"
                assert page.locator("#mi").get_attribute("aria-invalid") == "true", f"[{label}] Out-of-range #mi not marked aria-invalid"

                # 7. Reset form workflow
                page.click("#reset")
                assert page.locator("#sys").input_value() == "SonoQuant-Frontier-v3", f"[{label}] Reset did not restore #sys"
                assert page.locator("#c-verdict .fig").text_content() == "not run", f"[{label}] Reset did not clear counts"

                # 8. Theme toggle workflow
                initial_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                page.click("[data-sd-theme-toggle]")
                toggled_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                assert toggled_theme != initial_theme and toggled_theme in ("dark", "light"), f"[{label}] Theme toggle failed"
                page.click("[data-sd-theme-toggle]")
                restored_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                assert restored_theme == initial_theme, f"[{label}] Theme toggle restore failed"

                assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{label}] Page errors: {page_errors}"

                report[label] = {
                    "viewport": f"{vw}x{vh}",
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "overflow_before_px": audit["overflowBefore"],
                    "overflow_after_px": overflow_after,
                    "min_button_height_px": round(audit["minBtnH"], 1),
                    "svgs_checked": audit["svgs"],
                    "ranges_checked": audit["ranges"],
                }
                context.close()
        finally:
            browser.close()

    return report


def main() -> int:
    print("=== NeuroSonic & Non-Invasive Frontier Suite: 6-Dimension QA Suite ===")
    with EphemeralServer() as env:
        print(f"Ephemeral server live at {env.base_url} (backlog={env.srv.request_queue_size})")

        d1 = run_backend_contract_tests(env.base_url)
        print(f"[PASS] Dim 1 — Backend API & Contract: {d1['passed']} checks passed, {d1['http_500s']} HTTP 500s")

        d2 = run_property_fuzzing(env.base_url)
        print(
            f"[PASS] Dim 2 — Property-Based Fuzzing: {d2['total_cases']} cases "
            f"({d2['valid_cases']} valid, {d2['invalid_cases']} adversarial), {d2['http_500s']} HTTP 500s"
        )

        d3 = run_mutation_tests()
        print(
            f"[PASS] Dim 3 — Mutation Testing: {d3['killed']}/{d3['total']} mutants killed "
            f"({d3['kill_score_pct']:.1f}% kill score)"
        )

        d4 = run_load_concurrency_tests(env.base_url)
        print(
            f"[PASS] Dim 4 — Load & Concurrency: {d4['requests']} reqs ({d4['workers']} workers), "
            f"{d4['error_rate_pct']:.1f}% error rate, p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_sec']} req/s"
        )

        d56 = run_frontend_e2e_and_hci(env.base_url)
        for vp_name, info in d56.items():
            print(
                f"[PASS] Dim 5 & 6 — Playwright E2E + HCI ({vp_name} {info['viewport']}): "
                f"console_err={info['console_errors']}, page_err={info['page_errors']}, "
                f"overflow={info['overflow_before_px']}px/{info['overflow_after_px']}px, "
                f"min_btn_h={info['min_button_height_px']}px"
            )

    print("=== ALL 6 DIMENSIONS PASSED (100%) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
