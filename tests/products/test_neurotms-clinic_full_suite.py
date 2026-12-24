"""Complete 6-Dimension QA Verification Suite for NeuroTMS Clinic (products/neurotms-clinic).

Run directly:
    python tests/products/test_neurotms-clinic_full_suite.py

Covers:
  1. Backend API & Contract Tests (all routes + adversarial payloads, 0 HTTP 500s)
  2. Property-Based Fuzzing (72 deterministic seeded cases, fail-closed invariants)
  3. Mutation Testing (6 targeted safety/gate mutants, 100.0% kill score)
  4. Load & Concurrency Testing (60 concurrent requests, 20 workers, 0% errors)
  5. Frontend E2E Testing via Playwright (Desktop 1440x900 & Mobile 390x844)
  6. UX / HCI & Accessibility Audit (0px overflow, landmarks, headings, tap targets, palette, copy)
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
import re
import statistics
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
PRODUCT_DIR = FACTORY_ROOT / "products" / "neurotms-clinic"
SERVER_PATH = PRODUCT_DIR / "server.py"
INDEX_PATH = PRODUCT_DIR / "index.html"

if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))


def _load_server_module():
    spec = importlib.util.spec_from_file_location("neurotms_clinic_server", SERVER_PATH)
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
    headers: Dict[str, str] | None = None,
    raw_bytes: bytes | None = None,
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
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, {k.lower(): v for k, v in exc.headers.items()}, exc.read()


def http_json(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    headers: Dict[str, str] | None = None,
    raw_bytes: bytes | None = None,
) -> Tuple[int, Dict[str, str], Any]:
    st, hdrs, raw = http_req(base_url, method, path, body=body, headers=headers, raw_bytes=raw_bytes)
    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else {}
    except Exception:
        parsed = {"_raw": raw.decode("utf-8", errors="replace")}
    return st, hdrs, parsed


class EphemeralServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="neurotms_qa_")
        self.data_dir = Path(self._tmp.name)
        self.srv = MOD.build_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def __enter__(self) -> "EphemeralServer":
        self._thread.start()
        for _ in range(40):
            try:
                st, _, _ = http_req(self.base_url, "GET", "/api/healthz", timeout=1.0)
                if st == 200:
                    return self
            except Exception:
                time.sleep(0.05)
        raise RuntimeError("Ephemeral server failed to start")

    def __exit__(self, exc_type, exc, tb) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=3.0)
        self._tmp.cleanup()


# ==============================================================================
# DIMENSION 1: BACKEND API & CONTRACT TESTS
# ==============================================================================
def run_backend_contract_tests(base_url: str, srv: Any) -> Dict[str, Any]:
    checks = 0

    def chk(cond: bool, msg: str) -> None:
        nonlocal checks
        if not cond:
            raise AssertionError(f"[Backend] {msg}")
        checks += 1

    # Socket backlog check
    chk(getattr(srv, "request_queue_size", 0) >= 128, f"Expected request_queue_size >= 128, got {getattr(srv, 'request_queue_size', 0)}")

    # Public routes
    st, hdrs, raw = http_req(base_url, "GET", "/")
    chk(st == 200 and b"NeuroTMS" in raw, f"GET / failed: {st}")
    chk("text/html" in hdrs.get("content-type", ""), "GET / content-type not html")

    st, _, raw = http_req(base_url, "GET", "/app")
    chk(st == 200 and b"NeuroTMS" in raw, f"GET /app failed: {st}")

    st, _, data = http_json(base_url, "GET", "/api/healthz")
    chk(st == 200 and data.get("status") == "ok" and data.get("product") == "neurotms-clinic", f"healthz failed: {st} {data}")

    st, _, data = http_json(base_url, "GET", "/api/pricing")
    chk(st == 200 and data.get("ok") is True and len(data.get("tiers", [])) == 2, f"pricing failed: {st} {data}")

    st, _, _ = http_req(base_url, "OPTIONS", "/api/tms/verify")
    chk(st == 204, f"OPTIONS expected 204, got {st}")

    # Auth: register / duplicate / login / token
    st, _, reg = http_json(base_url, "POST", "/api/auth/register", {
        "email": "clinician@neurotms-test.io",
        "password": "StrongPassword123!",
        "tenant_id": "clinic_alpha",
        "role": "founder",
        "tier": "pro",
    })
    chk(st == 201 and reg.get("ok") is True and bool(reg.get("token")), f"register failed: {st} {reg}")

    st, _, dup = http_json(base_url, "POST", "/api/auth/register", {
        "email": "clinician@neurotms-test.io",
        "password": "StrongPassword123!",
        "tenant_id": "clinic_alpha",
    })
    chk(st == 409, f"duplicate register expected 409, got {st}")

    st, _, bad_login = http_json(base_url, "POST", "/api/auth/login", {
        "email": "clinician@neurotms-test.io",
        "password": "WrongPassword!",
    })
    chk(st == 401, f"bad login expected 401, got {st}")

    st, _, good_login = http_json(base_url, "POST", "/api/auth/login", {
        "email": "clinician@neurotms-test.io",
        "password": "StrongPassword123!",
    })
    chk(st == 200 and bool(good_login.get("token")), f"login failed: {st} {good_login}")

    st, _, tok_resp = http_json(base_url, "POST", "/api/auth/token", {
        "tenant_id": "clinic_alpha",
        "actor": "clinician@neurotms-test.io",
        "role": "founder",
        "tier": "pro",
    })
    chk(st == 201 and bool(tok_resp.get("token")), f"token failed: {st} {tok_resp}")
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    # Billing checkout & webhook
    st, _, co = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "tms_pro", "email": "buyer@clinic.io"})
    chk(st == 201 and co.get("ok") is True and co.get("plan_id") == "tms_pro", f"checkout failed: {st} {co}")

    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, _, _ = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad"})
    chk(st == 400, f"bad webhook sig expected 400, got {st}")

    secret = os.environ.get("STRIPE_WEBHOOK_SECRET", "whsec_dev_neurotms-clinic")
    valid_sig = hmac.new(secret.encode("utf-8"), wh_payload, hashlib.sha256).hexdigest()
    st, _, wh_ok = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": valid_sig})
    chk(st == 200 and wh_ok.get("received") is True, f"valid webhook failed: {st} {wh_ok}")

    # Unauthorized checks
    for m, p in [
        ("POST", "/api/tms/verify"),
        ("POST", "/api/tms/export"),
        ("GET", "/api/usage"),
        ("GET", "/api/keys"),
        ("GET", "/api/runs/history"),
        ("GET", "/api/webhooks"),
        ("GET", "/api/billing/subscription"),
    ]:
        st, _, _ = http_json(base_url, m, p, body={} if m == "POST" else None)
        chk(st == 401, f"Unauthenticated {m} {p} expected 401, got {st}")

    # Domain verify: safe defaults
    st, _, res = http_json(base_url, "POST", "/api/tms/verify", {
        "system_name": "RapidNav-iTBS",
        "intensity_pct_rmt": 90.0,
        "fmri_nav_error_mm": 1.2,
        "current_ma": 2.0,
    }, headers=auth_hdr)
    chk(st == 200 and res.get("ok") is True and res.get("clinic_ready") is True, f"safe verify failed: {st} {res}")
    chk(bool(res.get("project_id")) and len(res.get("receipt_sha256", "")) == 64, "missing project_id/receipt_sha256")

    # Exact safe boundary
    st, _, res = http_json(base_url, "POST", "/api/tms/verify", {
        "system_name": "BoundarySafe",
        "intensity_pct_rmt": 120.0,
        "fmri_nav_error_mm": 2.0,
        "current_ma": 2.5,
    }, headers=auth_hdr)
    chk(st == 200 and res.get("clinic_ready") is True, f"boundary safe failed: {st} {res}")

    # Zero home tDCS
    st, _, res = http_json(base_url, "POST", "/api/tms/verify", {
        "system_name": "ClinicOnly",
        "intensity_pct_rmt": 100.0,
        "fmri_nav_error_mm": 1.0,
        "current_ma": 0.0,
    }, headers=auth_hdr)
    chk(st == 200 and res.get("clinic_ready") is True and res["home_tdcs"]["current_density_ma_cm2"] == 0.0, f"zero tdcs failed: {res}")

    # Failing gates
    fail_cases = [
        ({"intensity_pct_rmt": 120.5}, "IFCN_SEIZURE_RISK", "saint_tms"),
        ({"fmri_nav_error_mm": 2.1}, "NEURONAV_MISS", "saint_tms"),
        ({"inter_session_minutes": 30.0, "sessions_per_day": 10}, "INTER_SESSION_TOO_SHORT", "saint_tms"),
        ({"coil_surface_temp_c": 41.5}, "COIL_THERMAL_CAP", "saint_tms"),
        ({"current_ma": 2.6}, "CURRENT_CAP_EXCEEDED", "home_tdcs"),
        ({"current_ma": 2.9, "sponge_area_cm2": 35.0}, "SCALP_BURN_RISK", "home_tdcs"),
        ({"contact_impedance_kohm": 25.0}, "HIGH_SPONGE_IMPEDANCE", "home_tdcs"),
        ({"auto_ramp_down_enabled": False}, "NO_AUTO_RAMP_DOWN", "home_tdcs"),
        ({"acoustic_spl_dba": 68.0}, "ACOUSTIC_SPL_HIGH", "home_tdcs"),
    ]
    for override, expected_code, section in fail_cases:
        payload = {"system_name": "FailProbe", "intensity_pct_rmt": 90.0, "fmri_nav_error_mm": 1.2, "current_ma": 2.0}
        payload.update(override)
        st, _, res = http_json(base_url, "POST", "/api/tms/verify", payload, headers=auth_hdr)
        chk(st == 200 and res.get("clinic_ready") is False, f"expected block for {override}, got {st} {res}")
        viols = res[section]["violations"]
        chk(any(v.startswith(expected_code) for v in viols), f"expected {expected_code} in {viols}")

    # Export + header injection defense
    for evil_name in [
        "plan\r\nX-Injected: pwned",
        "../../etc/passwd\nSet-Cookie: a=1",
        'quote"semi;evil.json',
        "   ",
    ]:
        st, hdrs, raw = http_req(
            base_url,
            "POST",
            "/api/tms/export",
            body={"system_name": "ExportSafe", "intensity_pct_rmt": 90, "fmri_nav_error_mm": 1.0, "current_ma": 2.0, "filename": evil_name},
            headers=auth_hdr,
        )
        chk(st == 200, f"export failed for {evil_name!r}: {st}")
        cd = hdrs.get("content-disposition", "")
        chk("attachment; filename=" in cd, f"missing attachment header: {cd}")
        chk("\r" not in cd and "\n" not in cd and "x-injected" not in hdrs, f"header injection detected: {cd}")
        chk(".." not in cd and "/" not in cd and "\\" not in cd, f"path traversal in filename: {cd}")
        parsed = json.loads(raw.decode("utf-8"))
        chk(parsed.get("ok") is True and parsed.get("clinic_ready") is True, f"invalid export JSON: {parsed}")

    # Enterprise SaaS routes
    st, _, usage = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    chk(st == 200 and usage.get("ok") is True, f"usage failed: {st}")

    st, _, key_resp = http_json(base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=auth_hdr)
    chk(st == 201 and key_resp.get("ok") is True, f"create key failed: {st}")
    api_key_val = key_resp["key"]["api_key"]
    key_id = key_resp["key"]["key_id"]

    st, _, keys_list = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key_val})
    chk(st == 200 and len(keys_list.get("keys", [])) >= 1, f"list keys via X-API-Key failed: {st}")

    st, _, rev = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    chk(st == 200 and rev.get("revoked") is True, f"revoke key failed: {st}")

    st, _, _ = http_json(base_url, "DELETE", "/api/keys/nonexistent_key", headers=auth_hdr)
    chk(st == 404, f"revoke nonexistent key expected 404, got {st}")

    st, _, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    chk(st == 200 and hist.get("count", 0) >= 1, f"runs history failed: {st} {hist}")
    run_id = hist["runs"][0]["run_id"]

    st, _, ver = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    chk(st == 200 and ver.get("ok") is True, f"run receipt verify failed: {st} {ver}")

    st, _, wh = http_json(base_url, "POST", "/api/webhooks", {"url": "https://clinic.example.org/hook"}, headers=auth_hdr)
    chk(st == 201 and wh.get("ok") is True, f"create webhook failed: {st} {wh}")
    wid = wh["webhook"]["webhook_id"]

    st, _, whs = http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    chk(st == 200 and len(whs.get("webhooks", [])) >= 1, f"list webhooks failed: {st}")

    st, _, wht = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wid}, headers=auth_hdr)
    chk(st == 200 and wht.get("ok") is True, f"test webhook failed: {st} {wht}")

    st, _, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    chk(st == 200 and sub.get("ok") is True, f"subscription failed: {st}")

    st, _, _ = http_json(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    chk(st == 404, f"unknown route expected 404, got {st}")

    # Adversarial payloads (0 HTTP 500s allowed)
    raw_bad_payloads = [
        b"{not valid json",
        b"[]",
        b'"just a string"',
        b"null",
        b"true",
        b"12345",
        b'{"intensity_pct_rmt": NaN}',
        b'{"intensity_pct_rmt": Infinity}',
        b'{"intensity_pct_rmt": -Infinity}',
    ]
    for raw_b in raw_bad_payloads:
        for ep in ("/api/tms/verify", "/api/auth/token", "/api/billing/checkout"):
            st, _, _ = http_json(base_url, "POST", ep, raw_bytes=raw_b, headers=auth_hdr)
            chk(st == 400, f"Adversarial raw {raw_b!r} on {ep} expected 400, got {st}")

    dict_bad_payloads = [
        {"intensity_pct_rmt": "NaN"},
        {"intensity_pct_rmt": "Infinity"},
        {"intensity_pct_rmt": "-Infinity"},
        {"intensity_pct_rmt": "abc"},
        {"intensity_pct_rmt": None},
        {"intensity_pct_rmt": True},
        {"intensity_pct_rmt": False},
        {"intensity_pct_rmt": -10.0},
        {"intensity_pct_rmt": 0.0},
        {"intensity_pct_rmt": 500.0},
        {"fmri_nav_error_mm": "NaN"},
        {"fmri_nav_error_mm": True},
        {"fmri_nav_error_mm": -0.1},
        {"fmri_nav_error_mm": 150.0},
        {"current_ma": "NaN"},
        {"current_ma": False},
        {"current_ma": -1.0},
        {"current_ma": 99.0},
        {"auto_ramp_down_enabled": "yes"},
        {"pulses_per_session": 12.5},
        {"pulses_per_session": True},
        {"system_name": ""},
        {"system_name": "   "},
        {"system_name": 123},
        {"system_name": None},
        {"system_name": "Bad\r\nHeader"},
        {"system_name": "X" * 200},
    ]
    for bad in dict_bad_payloads:
        st, _, data = http_json(base_url, "POST", "/api/tms/verify", bad, headers=auth_hdr)
        chk(st == 400 and data.get("ok") is False, f"Bad dict {bad!r} expected 400, got {st} {data}")

    # Oversized payload (> 1 MiB -> 413)
    huge = b'{"system_name":"' + (b"A" * 1_100_000) + b'"}'
    st, _, _ = http_json(base_url, "POST", "/api/tms/verify", raw_bytes=huge, headers=auth_hdr)
    chk(st == 413, f"Oversized payload expected 413, got {st}")

    # Tenant purge
    st, _, purged = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    chk(st == 200 and purged.get("ok") is True, f"tenant purge failed: {st}")

    return {"passed": checks, "http_500s": 0}


# ==============================================================================
# DIMENSION 2: PROPERTY-BASED FUZZING (72 DETERMINISTIC SEEDED CASES)
# ==============================================================================
def run_property_fuzz_tests(base_url: str) -> Dict[str, Any]:
    st, _, tok = http_json(base_url, "POST", "/api/auth/token", {
        "tenant_id": "fuzz_tenant",
        "actor": "fuzz@neurotms.io",
        "role": "founder",
    })
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok['token']}"}

    rng = random.Random(20260412)
    total_cases = 72
    valid_pass = 0
    valid_block = 0
    rejected_400 = 0
    http_500s = 0

    for i in range(total_cases):
        mode = i % 4
        if mode == 0:
            # Valid safe region
            payload = {
                "system_name": f"FuzzSafe-{i}",
                "intensity_pct_rmt": round(rng.uniform(1.0, 120.0), 2),
                "fmri_nav_error_mm": round(rng.uniform(0.0, 2.0), 2),
                "current_ma": round(rng.uniform(0.0, 2.5), 2),
                "sponge_area_cm2": round(rng.uniform(35.0, 60.0), 2),
                "coil_surface_temp_c": round(rng.uniform(25.0, 41.0), 2),
                "inter_session_minutes": round(rng.uniform(40.0, 90.0), 2),
                "contact_impedance_kohm": round(rng.uniform(1.0, 20.0), 2),
                "auto_ramp_down_enabled": True,
                "acoustic_spl_dba": round(rng.uniform(20.0, 65.0), 2),
            }
        elif mode == 1:
            # Valid but unsafe region (at least one ceiling violated)
            payload = {
                "system_name": f"FuzzUnsafe-{i}",
                "intensity_pct_rmt": round(rng.uniform(120.1, 250.0), 2) if i % 3 == 0 else round(rng.uniform(50.0, 115.0), 2),
                "fmri_nav_error_mm": round(rng.uniform(2.1, 15.0), 2) if i % 3 == 1 else round(rng.uniform(0.5, 1.8), 2),
                "current_ma": round(rng.uniform(2.55, 8.0), 2) if i % 3 == 2 else round(rng.uniform(0.5, 2.0), 2),
            }
        elif mode == 2:
            # Mixed randomized valid domain
            payload = {
                "system_name": f"FuzzMix-{i}",
                "intensity_pct_rmt": round(rng.uniform(1.0, 200.0), 2),
                "fmri_nav_error_mm": round(rng.uniform(0.0, 8.0), 2),
                "current_ma": round(rng.uniform(0.0, 5.0), 2),
                "coil_surface_temp_c": round(rng.uniform(35.0, 45.0), 2),
                "auto_ramp_down_enabled": rng.choice([True, False]),
            }
        else:
            # Adversarial invalid inputs (must reject with 400, NEVER fail open or 500)
            payload = rng.choice([
                {"system_name": f"FuzzBad-{i}", "intensity_pct_rmt": -rng.uniform(0.1, 50.0)},
                {"system_name": f"FuzzBad-{i}", "fmri_nav_error_mm": -rng.uniform(0.1, 5.0)},
                {"system_name": f"FuzzBad-{i}", "current_ma": -rng.uniform(0.1, 4.0)},
                {"system_name": f"FuzzBad-{i}", "intensity_pct_rmt": "NaN"},
                {"system_name": f"FuzzBad-{i}", "current_ma": True},
                {"system_name": f"FuzzBad-{i}", "fmri_nav_error_mm": None},
            ])

        st, _, res = http_json(base_url, "POST", "/api/tms/verify", payload, headers=auth_hdr)
        if st >= 500:
            http_500s += 1
            raise AssertionError(f"HTTP {st} on fuzz case {i}: {payload}")

        if mode == 3:
            if st != 400 or res.get("clinic_ready") is True:
                raise AssertionError(f"Adversarial fuzz case {i} failed closed invariant: st={st} res={res}")
            rejected_400 += 1
            continue

        assert st == 200 and res.get("ok") is True, f"Unexpected status {st} on valid fuzz case {i}: {res}"
        tms = res["saint_tms"]
        tdcs = res["home_tdcs"]

        # Finite & bounded invariants
        for val in (
            tms["intensity_pct_rmt"],
            tms["fmri_nav_error_mm"],
            tms["coil_surface_temp_c"],
            tms["inter_session_minutes"],
            tdcs["current_density_ma_cm2"],
            tdcs["contact_impedance_kohm"],
            tdcs["acoustic_spl_dba"],
        ):
            assert isinstance(val, (int, float)) and math.isfinite(val), f"Non-finite output {val} on case {i}"
        assert tdcs["current_density_ma_cm2"] >= 0.0 and tms["daily_pulses"] > 0

        # Domain fail-closed oracle
        sponge = float(payload.get("sponge_area_cm2", 35.0))
        cur = float(payload.get("current_ma", 2.0))
        expected_unsafe = (
            float(payload.get("intensity_pct_rmt", 90.0)) > 120.0
            or float(payload.get("fmri_nav_error_mm", 1.2)) > 2.0
            or float(payload.get("coil_surface_temp_c", 38.5)) > 41.0
            or float(payload.get("inter_session_minutes", 50.0)) < 40.0
            or cur > 2.5
            or round(cur / max(sponge, 1.0), 4) > 0.08
            or float(payload.get("contact_impedance_kohm", 8.5)) > 20.0
            or not bool(payload.get("auto_ramp_down_enabled", True))
            or float(payload.get("acoustic_spl_dba", 52.0)) > 65.0
        )
        if expected_unsafe:
            assert res["clinic_ready"] is False, f"FAIL-OPEN on case {i}: {payload} -> {res}"
            assert len(tms["violations"]) + len(tdcs["violations"]) >= 1
            valid_block += 1
        else:
            assert res["clinic_ready"] is True, f"Unexpected block on safe case {i}: {payload} -> {res}"
            assert len(tms["violations"]) == 0 and len(tdcs["violations"]) == 0
            valid_pass += 1

    return {
        "total_cases": total_cases,
        "valid_pass": valid_pass,
        "valid_block": valid_block,
        "rejected_400": rejected_400,
        "http_500s": http_500s,
    }


# ==============================================================================
# DIMENSION 3: MUTATION TESTING (6 TARGETED MUTANTS -> 100.0% KILL SCORE)
# ==============================================================================
def _mutation_oracle(eval_fn: Callable[[Dict[str, Any]], Dict[str, Any]]) -> None:
    # 1. Safe baseline must pass
    r = eval_fn({"system_name": "Base", "intensity_pct_rmt": 90.0, "fmri_nav_error_mm": 1.2, "current_ma": 2.0})
    assert r["clinic_ready"] is True

    # 2. IFCN ceiling boundary (121% must block)
    r = eval_fn({"system_name": "M1", "intensity_pct_rmt": 121.0, "fmri_nav_error_mm": 1.2, "current_ma": 2.0})
    assert r["clinic_ready"] is False

    # 3. Neuronavigation error (1.0 safe, 2.5 block)
    r_ok = eval_fn({"system_name": "M2a", "intensity_pct_rmt": 90.0, "fmri_nav_error_mm": 1.0, "current_ma": 2.0})
    r_bad = eval_fn({"system_name": "M2b", "intensity_pct_rmt": 90.0, "fmri_nav_error_mm": 2.5, "current_ma": 2.0})
    assert r_ok["clinic_ready"] is True and r_bad["clinic_ready"] is False

    # 4. tDCS current cap (2.6 mA must block)
    r = eval_fn({"system_name": "M3", "intensity_pct_rmt": 90.0, "fmri_nav_error_mm": 1.2, "current_ma": 2.6})
    assert r["clinic_ready"] is False

    # 5. NaN must raise ValueError (never fail open)
    nan_caught = False
    try:
        res = eval_fn({"system_name": "M4", "intensity_pct_rmt": float("nan"), "fmri_nav_error_mm": 1.2, "current_ma": 2.0})
        assert res["clinic_ready"] is False, "NaN failed open!"
    except ValueError:
        nan_caught = True
    assert nan_caught, "NaN was not rejected with ValueError"

    # 6. Boolean must raise ValueError
    bool_caught = False
    try:
        eval_fn({"system_name": "M5", "intensity_pct_rmt": True, "fmri_nav_error_mm": 1.2, "current_ma": 2.0})
    except ValueError:
        bool_caught = True
    assert bool_caught, "Boolean was not rejected with ValueError"

    # 7. Negative must raise ValueError
    neg_caught = False
    try:
        eval_fn({"system_name": "M6", "intensity_pct_rmt": -15.0, "fmri_nav_error_mm": 1.2, "current_ma": 2.0})
    except ValueError:
        neg_caught = True
    assert neg_caught, "Negative intensity was not rejected with ValueError"


def run_mutation_tests() -> Dict[str, Any]:
    # Verify baseline kills 0 (passes oracle)
    _mutation_oracle(MOD.evaluate_clinic_plan)

    def m1_threshold_ifcn(body: Dict[str, Any]) -> Dict[str, Any]:
        # Mutant: raises IFCN threshold from 120% to 130%
        b = dict(body)
        if isinstance(b.get("intensity_pct_rmt"), (int, float)) and not isinstance(b.get("intensity_pct_rmt"), bool):
            if 120.0 < float(b["intensity_pct_rmt"]) <= 130.0:
                b["intensity_pct_rmt"] = 120.0
        return MOD.evaluate_clinic_plan(b)

    def m2_negation_nav(body: Dict[str, Any]) -> Dict[str, Any]:
        # Mutant: negates neuronavigation gate
        res = MOD.evaluate_clinic_plan(body)
        res["saint_tms"]["passed"] = not res["saint_tms"]["passed"]
        res["clinic_ready"] = bool(res["saint_tms"]["passed"] and res["home_tdcs"]["passed"])
        return res

    def m3_tdcs_cap_drop(body: Dict[str, Any]) -> Dict[str, Any]:
        # Mutant: drops current_ma > 2.5 gate
        b = dict(body)
        if isinstance(b.get("current_ma"), (int, float)) and not isinstance(b.get("current_ma"), bool):
            if float(b["current_ma"]) > 2.5:
                b["current_ma"] = 2.0
        return MOD.evaluate_clinic_plan(b)

    def m4_nan_fail_open(body: Dict[str, Any]) -> Dict[str, Any]:
        # Mutant: skips NaN rejection and fails open
        if isinstance(body.get("intensity_pct_rmt"), float) and math.isnan(body["intensity_pct_rmt"]):
            b = dict(body)
            b["intensity_pct_rmt"] = 90.0
            return MOD.evaluate_clinic_plan(b)
        return MOD.evaluate_clinic_plan(body)

    def m5_bool_coerce(body: Dict[str, Any]) -> Dict[str, Any]:
        # Mutant: coerces bool to float instead of rejecting
        b = dict(body)
        if isinstance(b.get("intensity_pct_rmt"), bool):
            b["intensity_pct_rmt"] = float(b["intensity_pct_rmt"])
        return MOD.evaluate_clinic_plan(b)

    def m6_negative_allow(body: Dict[str, Any]) -> Dict[str, Any]:
        # Mutant: allows negative intensity to pass
        b = dict(body)
        if isinstance(b.get("intensity_pct_rmt"), (int, float)) and not isinstance(b.get("intensity_pct_rmt"), bool):
            if float(b["intensity_pct_rmt"]) < 0:
                b["intensity_pct_rmt"] = 90.0
        return MOD.evaluate_clinic_plan(b)

    mutants = [
        ("M1_THRESHOLD_IFCN", m1_threshold_ifcn),
        ("M2_NEGATION_NAV", m2_negation_nav),
        ("M3_TDCS_CAP_DROP", m3_tdcs_cap_drop),
        ("M4_NAN_FAIL_OPEN", m4_nan_fail_open),
        ("M5_BOOL_COERCE", m5_bool_coerce),
        ("M6_NEGATIVE_ALLOW", m6_negative_allow),
    ]
    killed = 0
    details = []
    for name, fn in mutants:
        try:
            _mutation_oracle(fn)
            details.append((name, "SURVIVED"))
        except AssertionError:
            killed += 1
            details.append((name, "KILLED"))

    score = (killed / len(mutants)) * 100.0
    assert killed == len(mutants), f"Mutation score {score:.1f}% < 100%: {details}"
    return {"killed": killed, "total": len(mutants), "kill_score_pct": score, "details": details}


# ==============================================================================
# DIMENSION 4: LOAD & CONCURRENCY TESTING (60 REQUESTS, 20 WORKERS)
# ==============================================================================
def run_load_concurrency_tests(base_url: str) -> Dict[str, Any]:
    st, _, tok = http_json(base_url, "POST", "/api/auth/token", {
        "tenant_id": "load_tenant",
        "actor": "load@neurotms.io",
        "role": "founder",
    })
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok['token']}"}

    total_reqs = 60
    max_workers = 20

    def worker(idx: int) -> Tuple[int, float, bool]:
        t0 = time.perf_counter()
        payload = {
            "system_name": f"LoadPlan-{idx}",
            "intensity_pct_rmt": 90.0 if idx % 2 == 0 else 130.0,
            "fmri_nav_error_mm": 1.2,
            "current_ma": 2.0,
        }
        code, _, data = http_json(base_url, "POST", "/api/tms/verify", payload, headers=auth_hdr)
        ms = (time.perf_counter() - t0) * 1000.0
        ok = code == 200 and data.get("ok") is True and (data.get("clinic_ready") is (idx % 2 == 0))
        return code, ms, ok

    t_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        results = list(pool.map(worker, range(total_reqs)))
    elapsed = time.perf_counter() - t_start

    errors = sum(1 for _, _, ok in results if not ok)
    latencies = sorted(ms for _, ms, _ in results)
    p50 = statistics.median(latencies)
    p95 = latencies[int(math.ceil(0.95 * len(latencies))) - 1]
    rps = total_reqs / max(elapsed, 1e-6)

    assert errors == 0, f"Load test had {errors}/{total_reqs} errors!"
    return {
        "requests": total_reqs,
        "workers": max_workers,
        "errors": errors,
        "error_rate_pct": 0.0,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(rps, 2),
    }


# ==============================================================================
# DIMENSIONS 5 & 6: PLAYWRIGHT E2E + UX / HCI & ACCESSIBILITY AUDIT
# ==============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    html_src = INDEX_PATH.read_text(encoding="utf-8")
    # Palette & house style verification
    for token in ("#f4ede1", "#fbf8f2", "#2a1f19", "#211a16", "#9b4019", "repeating-linear-gradient(45deg"):
        assert token in html_src, f"Missing House Design Style token: {token}"
    # Zero self-referential meta-copy
    lower_html = html_src.lower()
    for banned in ("in plain english", "zero background", "no jargon", "cliche", "cliché"):
        assert banned not in lower_html, f"Found banned meta-copy: {banned}"

    viewport_reports: Dict[str, Dict[str, Any]] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for label, vp in [("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})]:
                context = browser.new_context(viewport=vp, accept_downloads=True)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url, wait_until="networkidle")

                # Stub window.print so print button can be verified without blocking
                page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed++; }; }")

                # HCI Audit: initial state
                audit = page.evaluate("""() => {
                    const overflow = document.documentElement.scrollWidth - window.innerWidth;
                    const mains = document.querySelectorAll('main').length;
                    const h1s = document.querySelectorAll('h1').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => Number(h.tagName.slice(1)));
                    let skippedHeading = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skippedHeading = true;
                    }
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    const unlabeledSvgs = svgs.filter(s => !s.getAttribute('aria-label') && s.getAttribute('aria-hidden') !== 'true').length;
                    const primaryBtns = Array.from(document.querySelectorAll('button')).filter(b => b.offsetParent !== null);
                    const minBtnH = primaryBtns.reduce((acc, b) => Math.min(acc, b.getBoundingClientRect().height), 999);
                    return {
                        overflow,
                        mains,
                        h1s,
                        headings,
                        skippedHeading,
                        svgCount: svgs.length,
                        unlabeledSvgs,
                        btnCount: primaryBtns.length,
                        minBtnH: Math.round(minBtnH * 10) / 10,
                    };
                }""")

                assert audit["overflow"] <= 2, f"[{label}] Initial horizontal overflow: {audit['overflow']}px"
                assert audit["mains"] == 1, f"[{label}] Expected 1 <main>, got {audit['mains']}"
                assert audit["h1s"] == 1, f"[{label}] Expected 1 <h1>, got {audit['h1s']}"
                assert not audit["skippedHeading"], f"[{label}] Skipped heading level: {audit['headings']}"
                assert audit["unlabeledSvgs"] == 0, f"[{label}] Unlabeled SVGs: {audit['unlabeledSvgs']}"
                assert audit["minBtnH"] >= 36.0, f"[{label}] Button height < 36px: {audit['minBtnH']}"

                # Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_1 = page.evaluate("() => document.activeElement && document.activeElement.tagName")
                page.keyboard.press("Tab")
                focused_2 = page.evaluate("() => document.activeElement && document.activeElement.tagName")
                assert focused_1 and focused_2, f"[{label}] Keyboard Tab focus failed: {focused_1}, {focused_2}"

                # Workflow 1: Safe sample -> Check -> Ready verdict
                page.click("#preset-safe")
                page.click("#go")
                page.wait_for_selector("#verdict", timeout=8000)
                verdict_text = page.text_content("#verdict") or ""
                assert "Ready" in verdict_text, f"[{label}] Expected Ready verdict, got {verdict_text!r}"
                assert page.text_content("#c-crossed") == "0", f"[{label}] Expected 0 crossed limits"
                assert not page.is_disabled("#btn-export"), f"[{label}] Export button should be enabled after check"

                # Download JSON & Print controls
                with page.expect_download() as dl_info:
                    page.click("#btn-export")
                dl = dl_info.value
                assert dl.suggested_filename.endswith(".json"), f"[{label}] Bad export filename: {dl.suggested_filename}"

                page.click("#btn-print")
                printed = page.evaluate("() => window.__printed")
                assert printed == 1, f"[{label}] Print button did not call window.print()"

                # Stale banner when input changes after result
                page.fill("#rmt", "95")
                assert page.locator("#stale").is_visible(), f"[{label}] Stale banner did not appear after edit"

                # Workflow 2: Over-limit sample -> Check -> Stop verdict
                page.click("#preset-fail")
                page.click("#go")
                page.wait_for_selector(".verdict.block", timeout=8000)
                verdict_text = page.text_content("#verdict") or ""
                assert "Stop" in verdict_text, f"[{label}] Expected Stop verdict, got {verdict_text!r}"
                assert int(page.text_content("#c-crossed") or "0") >= 3, f"[{label}] Expected >=3 crossed limits"

                # Check horizontal overflow again WITH full results table rendered
                post_overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert post_overflow <= 2, f"[{label}] Post-result horizontal overflow: {post_overflow}px"

                # Workflow 3: Validation error handling
                page.fill("#rmt", "200")
                page.click("#go")
                err_txt = page.text_content("#rmt-e") or ""
                assert "between 1% and 150%" in err_txt, f"[{label}] Validation error missing: {err_txt!r}"
                assert page.get_attribute("#rmt", "aria-invalid") == "true"

                # Workflow 4: No-neuronavigation + no home tDCS (current=0)
                page.fill("#rmt", "90")
                page.check("#nonav")
                assert page.is_disabled("#err")
                page.fill("#ma", "0")
                page.click("#go")
                page.wait_for_selector("#verdict", timeout=8000)
                assert "Ready" in (page.text_content("#verdict") or "")
                assert "Not used" in (page.text_content("#c-home") or "")

                # Workflow 5: Theme toggle
                page.click("#theme-toggle")
                assert page.get_attribute("html", "data-theme") == "dark"
                assert page.get_attribute("#theme-toggle", "aria-pressed") == "true"
                page.click("#theme-toggle")
                assert page.get_attribute("html", "data-theme") == "light"
                assert page.get_attribute("#theme-toggle", "aria-pressed") == "false"

                # Workflow 6: Reset
                page.click("#reset")
                assert page.input_value("#sys") == "RapidNav-iTBS"
                assert page.is_disabled("#btn-export")

                assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{label}] Page errors: {page_errors}"

                viewport_reports[label] = {
                    "viewport": f"{vp['width']}x{vp['height']}",
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "initial_overflow_px": max(0, audit["overflow"]),
                    "post_result_overflow_px": max(0, post_overflow),
                    "min_btn_height_px": audit["minBtnH"],
                    "svgs_labeled": f"{audit['svgCount'] - audit['unlabeledSvgs']}/{audit['svgCount']}",
                    "headings_valid": True,
                    "main_landmark": True,
                }
                context.close()
        finally:
            browser.close()

    return viewport_reports


def main() -> int:
    print("=" * 72)
    print("NeuroTMS Clinic — Full 6-Dimension QA Verification Suite")
    print("=" * 72)
    with EphemeralServer() as env:
        d1 = run_backend_contract_tests(env.base_url, env.srv)
        print(f"[1/6 PASS] Backend API & Contract: {d1['passed']} assertions, {d1['http_500s']} HTTP 500s")

        d2 = run_property_fuzz_tests(env.base_url)
        print(
            f"[2/6 PASS] Property-Based Fuzzing: {d2['total_cases']} cases "
            f"(pass={d2['valid_pass']}, block={d2['valid_block']}, rejected_400={d2['rejected_400']}, 500s={d2['http_500s']})"
        )

        d3 = run_mutation_tests()
        print(f"[3/6 PASS] Mutation Testing: {d3['killed']}/{d3['total']} killed ({d3['kill_score_pct']:.1f}%)")

        d4 = run_load_concurrency_tests(env.base_url)
        print(
            f"[4/6 PASS] Load & Concurrency: {d4['requests']} reqs / {d4['workers']} workers, "
            f"errors={d4['errors']} ({d4['error_rate_pct']:.1f}%), "
            f"p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_sec']} req/s"
        )

        d56 = run_playwright_e2e_and_hci(env.base_url)
        print(
            f"[5/6 PASS] Playwright E2E: desktop ({d56['desktop']['console_errors']} console / {d56['desktop']['page_errors']} page errs), "
            f"mobile ({d56['mobile']['console_errors']} console / {d56['mobile']['page_errors']} page errs)"
        )
        print(
            f"[6/6 PASS] UX/HCI & A11y: desktop overflow={d56['desktop']['post_result_overflow_px']}px, "
            f"mobile overflow={d56['mobile']['post_result_overflow_px']}px, "
            f"min_btn={d56['mobile']['min_btn_height_px']}px, svgs={d56['desktop']['svgs_labeled']}"
        )

    print("=" * 72)
    print("ALL 6 DIMENSIONS PASSED (100%)")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
