"""Comprehensive 6-Dimension QA Verification Suite for Product #26: neuroxr-rehab.

Dimensions:
  1. Backend API & Contract Tests (every GET/POST/DELETE route + adversarial payloads)
  2. Property-Based Fuzzing (75 deterministic seeded cases)
  3. Mutation Testing (6 targeted mutants, 100.0% kill score required)
  4. Load & Concurrency Testing (60 concurrent requests, 20 workers, 0% errors)
  5. Frontend E2E via Playwright (Desktop 1440x900 + Mobile 390x844)
  6. UX / HCI & Accessibility Audit (0px overflow, landmarks, headings, ARIA, tap targets, House tokens)

Run directly:
    python tests/products/test_neuroxr-rehab_full_suite.py
"""
from __future__ import annotations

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
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

SERVER_PATH = FACTORY_ROOT / "products" / "neuroxr-rehab" / "server.py"
INDEX_PATH = FACTORY_ROOT / "products" / "neuroxr-rehab" / "index.html"


def _load_server_module():
    spec = importlib.util.spec_from_file_location("neuroxr_rehab_server", SERVER_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _http_req(
    opener: urllib.request.OpenerDirector,
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    headers: Dict[str, str] | None = None,
    raw_bytes: bytes | None = None,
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
        with opener.open(req, timeout=15) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()), exc.read()


def _http_json(
    opener: urllib.request.OpenerDirector,
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    headers: Dict[str, str] | None = None,
    raw_bytes: bytes | None = None,
) -> Tuple[int, Any]:
    st, _, raw = _http_req(opener, base_url, method, path, body=body, headers=headers, raw_bytes=raw_bytes)
    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else {}
    except Exception:
        parsed = {"_raw": raw.decode("utf-8", errors="replace")}
    return st, parsed


def _start_test_server(mod, data_dir: Path):
    srv = mod.build_server(host="127.0.0.1", port=0, data_dir=data_dir)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}", t


# ---------------------------------------------------------------------------
# Dimension 1: Backend API & Contract Tests
# ---------------------------------------------------------------------------
def run_backend_api_tests(base_url: str) -> Dict[str, Any]:
    opener = _make_opener()
    checks = 0
    server_500s = 0

    def record(status: int):
        nonlocal checks, server_500s
        checks += 1
        if status >= 500:
            server_500s += 1

    # Public routes
    for path in ("/", "/app"):
        st, hdrs, raw = _http_req(opener, base_url, "GET", path)
        record(st)
        assert st == 200, f"GET {path} expected 200, got {st}"
        assert b"NeuroXR" in raw

    st, data = _http_json(opener, base_url, "GET", "/api/healthz")
    record(st)
    assert st == 200 and data["status"] == "ok" and data["product"] == "neuroxr-rehab"

    st, data = _http_json(opener, base_url, "GET", "/api/pricing")
    record(st)
    assert st == 200 and data["ok"] is True and len(data["tiers"]) == 2

    st, _, _ = _http_req(opener, base_url, "OPTIONS", "/api/xr/verify")
    record(st)
    assert st == 204

    # Auth: register, duplicate register, login, bad login, token
    email = "qa.rehab@neuroxr.example"
    st, reg = _http_json(
        opener,
        base_url,
        "POST",
        "/api/auth/register",
        {"email": email, "password": "StrongPassword!234", "tenant_id": "qa_rehab_tenant"},
    )
    record(st)
    assert st == 201 and reg["ok"] is True and reg.get("token")

    st, dup = _http_json(
        opener,
        base_url,
        "POST",
        "/api/auth/register",
        {"email": email, "password": "StrongPassword!234", "tenant_id": "qa_rehab_tenant"},
    )
    record(st)
    assert st == 409 and dup["ok"] is False

    st, login_bad = _http_json(
        opener, base_url, "POST", "/api/auth/login", {"email": email, "password": "wrong"}
    )
    record(st)
    assert st == 401 and login_bad["ok"] is False

    st, login_ok = _http_json(
        opener, base_url, "POST", "/api/auth/login", {"email": email, "password": "StrongPassword!234"}
    )
    record(st)
    assert st == 200 and login_ok["ok"] is True and login_ok.get("token")

    st, tok_res = _http_json(
        opener,
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "qa_rehab_tenant", "actor": email, "role": "founder"},
    )
    record(st)
    assert st == 201 and tok_res["ok"] is True
    token = tok_res["token"]
    auth_hdr = {"Authorization": f"Bearer {token}"}

    # Unauthenticated rejection
    st, unauth = _http_json(opener, base_url, "POST", "/api/xr/verify", {})
    record(st)
    assert st == 401 and unauth["ok"] is False

    # Unknown authenticated route -> 404
    st, nf = _http_json(opener, base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    record(st)
    assert st == 404 and nf["ok"] is False

    # Billing checkout & webhook signature verification
    st, chk = _http_json(
        opener, base_url, "POST", "/api/billing/checkout", {"plan_id": "xr_pro", "email": email}
    )
    record(st)
    assert st == 201 and chk["ok"] is True and chk["plan_id"] == "xr_pro"

    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    secret = os.environ.get("STRIPE_WEBHOOK_SECRET", "whsec_dev_neuroxr-rehab")
    good_sig = hmac.new(secret.encode("utf-8"), wh_payload, hashlib.sha256).hexdigest()

    st, wh_bad = _http_json(
        opener,
        base_url,
        "POST",
        "/api/billing/webhook",
        raw_bytes=wh_payload,
        headers={"X-Stripe-Signature": "deadbeef"},
    )
    record(st)
    assert st == 400 and wh_bad["ok"] is False

    st, wh_ok = _http_json(
        opener,
        base_url,
        "POST",
        "/api/billing/webhook",
        raw_bytes=wh_payload,
        headers={"X-Stripe-Signature": good_sig},
    )
    record(st)
    assert st == 200 and wh_ok["ok"] is True and wh_ok["received"] is True

    # Core product endpoint: passing default & explicit safe payload
    st, ok_def = _http_json(opener, base_url, "POST", "/api/xr/verify", {}, headers=auth_hdr)
    record(st)
    assert st == 200 and ok_def["ok"] is True and ok_def["xr_ready"] is True
    assert len(ok_def["receipt_sha256"]) == 64

    st, ok_safe = _http_json(
        opener,
        base_url,
        "POST",
        "/api/xr/verify",
        {
            "device_name": "ClinicRig-A",
            "ssvep_flicker_hz": 36.0,
            "typing_speed_wpm": 26.0,
            "vr_motion_to_photon_ms": 12.0,
            "patients_per_therapist": 4,
        },
        headers=auth_hdr,
    )
    record(st)
    assert st == 200 and ok_safe["xr_ready"] is True
    assert ok_safe["xr_aac"]["passed"] is True and ok_safe["vr_fleet"]["passed"] is True

    # Core product endpoint: failing presets (each gate)
    failing_cases = [
        ({"typing_speed_wpm": 9.0}, "AAC_THROUGHPUT_LOW"),
        ({"vr_motion_to_photon_ms": 28.0}, "VR_CYBERSICKNESS_RISK"),
        ({"patients_per_therapist": 1}, "CLINIC_ROI_BOTTLENECK"),
        ({"ssvep_flicker_hz": 20.0, "flicker_modulation_pct": 45.0}, "IEEE_1789_PHOTOSENSITIVE_RISK"),
        ({"gaze_eeg_fusion_latency_ms": 150.0}, "XR_FUSION_LATENCY_HIGH"),
        ({"unit_cogs_usd": 5000.0}, "DMEPOS_MARGIN_THIN"),
        ({"fes_artifact_rejection_db": 10.0}, "FES_EEG_CONTAMINATION"),
    ]
    for payload, expected_code in failing_cases:
        st, res = _http_json(opener, base_url, "POST", "/api/xr/verify", payload, headers=auth_hdr)
        record(st)
        assert st == 200, f"Expected 200 for failing gate {expected_code}, got {st}: {res}"
        assert res["xr_ready"] is False, f"Gate {expected_code} failed open!"
        all_v = res["xr_aac"]["violations"] + res["vr_fleet"]["violations"]
        assert any(expected_code in v for v in all_v), f"Missing {expected_code} in {all_v}"

    # Enterprise routes: keys, usage, history, verify, webhooks, subscription
    st, key_res = _http_json(opener, base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=auth_hdr)
    record(st)
    assert st == 201 and key_res["ok"] is True
    key_id = key_res["key"]["key_id"]
    api_key = key_res["key"]["api_key"]

    st, keys_list = _http_json(opener, base_url, "GET", "/api/keys", headers={"X-API-Key": api_key})
    record(st)
    assert st == 200 and len(keys_list["keys"]) >= 1

    st, usage = _http_json(opener, base_url, "GET", "/api/usage", headers=auth_hdr)
    record(st)
    assert st == 200 and usage["ok"] is True

    st, hist = _http_json(opener, base_url, "GET", "/api/runs/history", headers=auth_hdr)
    record(st)
    assert st == 200 and hist["count"] >= 2
    run_id = hist["runs"][0]["run_id"]

    st, ver = _http_json(opener, base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    record(st)
    assert st == 200 and ver["ok"] is True

    st, ver_404 = _http_json(opener, base_url, "GET", "/api/runs/no_such_run/verify", headers=auth_hdr)
    record(st)
    assert st == 404

    st, wh_new = _http_json(
        opener,
        base_url,
        "POST",
        "/api/webhooks",
        {"url": "https://hooks.example.org/neuroxr", "events": ["run.completed"]},
        headers=auth_hdr,
    )
    record(st)
    assert st == 201 and wh_new["ok"] is True
    wid = wh_new["webhook"]["webhook_id"]

    st, wh_list = _http_json(opener, base_url, "GET", "/api/webhooks", headers=auth_hdr)
    record(st)
    assert st == 200 and len(wh_list["webhooks"]) >= 1

    st, wh_test = _http_json(
        opener, base_url, "POST", "/api/webhooks/test", {"webhook_id": wid}, headers=auth_hdr
    )
    record(st)
    assert st == 200 and wh_test["ok"] is True

    st, sub = _http_json(opener, base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    record(st)
    assert st == 200 and sub["ok"] is True

    st, del_key = _http_json(opener, base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    record(st)
    assert st == 200 and del_key["revoked"] is True

    st, del_key_404 = _http_json(opener, base_url, "DELETE", "/api/keys/missing_key", headers=auth_hdr)
    record(st)
    assert st == 404

    # Adversarial payloads: raw malformed JSON, non-dict JSON, NaN/Inf, booleans, negatives, CRLF
    raw_adversarial = [
        b"{not valid json",
        b"[]",
        b'"just a string"',
        b"null",
        b"true",
        b"12345",
        b'{"ssvep_flicker_hz": NaN}',
        b'{"vr_motion_to_photon_ms": Infinity}',
        b'{"typing_speed_wpm": -Infinity}',
    ]
    for raw_b in raw_adversarial:
        st, res = _http_json(opener, base_url, "POST", "/api/xr/verify", raw_bytes=raw_b, headers=auth_hdr)
        record(st)
        assert st == 400, f"Expected 400 for raw payload {raw_b!r}, got {st}: {res}"
        assert res.get("ok") is False

    # Non-dict JSON on public POST endpoints too
    for pub_ep in ("/api/auth/token", "/api/billing/checkout"):
        for raw_b in (b"[]", b'"str"', b"null", b"true"):
            st, res = _http_json(opener, base_url, "POST", pub_ep, raw_bytes=raw_b)
            record(st)
            assert st == 400, f"Expected 400 on {pub_ep} for {raw_b!r}, got {st}"

    # Typed adversarial dicts on /api/xr/verify
    dict_adversarial = [
        {"ssvep_flicker_hz": True},
        {"ssvep_flicker_hz": False},
        {"ssvep_flicker_hz": -10.0},
        {"ssvep_flicker_hz": 0.0},
        {"ssvep_flicker_hz": 150.0},
        {"ssvep_flicker_hz": "NaN"},
        {"ssvep_flicker_hz": "Infinity"},
        {"ssvep_flicker_hz": "abc"},
        {"ssvep_flicker_hz": None},
        {"typing_speed_wpm": True},
        {"typing_speed_wpm": -1.0},
        {"typing_speed_wpm": 999.0},
        {"typing_speed_wpm": "inf"},
        {"vr_motion_to_photon_ms": False},
        {"vr_motion_to_photon_ms": 0.0},
        {"vr_motion_to_photon_ms": -5.0},
        {"vr_motion_to_photon_ms": 500.0},
        {"patients_per_therapist": True},
        {"patients_per_therapist": 0},
        {"patients_per_therapist": -2},
        {"patients_per_therapist": 2.5},
        {"patients_per_therapist": "2.5"},
        {"patients_per_therapist": 99},
        {"device_name": ""},
        {"device_name": "   "},
        {"device_name": "X" * 150},
        {"device_name": "Bad\r\nX-Injected: 1"},
        {"device_name": 12345},
    ]
    for bad_body in dict_adversarial:
        st, res = _http_json(opener, base_url, "POST", "/api/xr/verify", bad_body, headers=auth_hdr)
        record(st)
        assert st == 400, f"Expected 400 for {bad_body!r}, got {st}: {res}"
        assert res.get("ok") is False

    # Tenant purge
    st, purge = _http_json(opener, base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    record(st)
    assert st == 200 and purge["ok"] is True

    assert server_500s == 0, f"Encountered {server_500s} HTTP 500 errors!"
    return {"checks": checks, "http_500s": server_500s}


# ---------------------------------------------------------------------------
# Dimension 2: Property-Based Fuzzing (75 deterministic seeded cases)
# ---------------------------------------------------------------------------
def run_property_fuzzing(base_url: str) -> Dict[str, Any]:
    opener = _make_opener()
    st, tok_res = _http_json(
        opener,
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "qa_fuzz_tenant", "actor": "fuzzer@neuroxr.example", "role": "founder"},
    )
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_res['token']}"}

    rng = random.Random(20260426)
    total_cases = 75
    valid_cases = 0
    invalid_cases = 0
    http_500s = 0

    for i in range(total_cases):
        if i % 5 == 0:
            # Invalid domain / type mutation
            invalid_cases += 1
            kind = i % 25
            if kind == 0:
                payload = {"ssvep_flicker_hz": rng.uniform(-100.0, 0.5)}
            elif kind == 5:
                payload = {"typing_speed_wpm": rng.uniform(-50.0, -0.01)}
            elif kind == 10:
                payload = {"vr_motion_to_photon_ms": rng.uniform(100.5, 500.0)}
            elif kind == 15:
                payload = {"patients_per_therapist": rng.choice([True, False, 0, -3, 2.5, 25])}
            else:
                payload = {"ssvep_flicker_hz": rng.choice(["NaN", "Infinity", "-Infinity", True, None])}
            st, res = _http_json(opener, base_url, "POST", "/api/xr/verify", payload, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 400 and res.get("ok") is False, f"Fuzz invalid case {i} failed open: {st} {res}"
        else:
            valid_cases += 1
            hz = round(rng.uniform(1.0, 100.0), 2)
            mod_pct = round(rng.uniform(0.0, 100.0), 2)
            fusion_ms = round(rng.uniform(10.0, 220.0), 2)
            wpm = round(rng.uniform(0.0, 60.0), 2)
            reimb = round(rng.uniform(2000.0, 15000.0), 2)
            cogs = round(rng.uniform(500.0, 8000.0), 2)
            vr_ms = round(rng.uniform(1.0, 60.0), 2)
            fes_db = round(rng.uniform(5.0, 45.0), 2)
            ppt = rng.randint(1, 20)

            payload = {
                "device_name": f"FuzzRig-{i}",
                "ssvep_flicker_hz": hz,
                "flicker_modulation_pct": mod_pct,
                "gaze_eeg_fusion_latency_ms": fusion_ms,
                "typing_speed_wpm": wpm,
                "medicare_e2510_reimbursement_usd": reimb,
                "unit_cogs_usd": cogs,
                "vr_motion_to_photon_ms": vr_ms,
                "fes_artifact_rejection_db": fes_db,
                "patients_per_therapist": ppt,
            }
            st, res = _http_json(opener, base_url, "POST", "/api/xr/verify", payload, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 200 and res.get("ok") is True, f"Fuzz valid case {i} failed: {st} {res}"

            # Oracle invariants
            margin = round(((reimb - cogs) / max(reimb, 1.0)) * 100.0, 1)
            expected_xr_pass = not (
                (14.0 <= hz <= 26.0 and mod_pct > 30.0)
                or fusion_ms > 120.0
                or wpm < 12.0
                or margin < 60.0
            )
            expected_vr_pass = not (vr_ms > 20.0 or fes_db < 18.0 or ppt < 2)
            expected_ready = expected_xr_pass and expected_vr_pass

            assert res["xr_aac"]["passed"] is expected_xr_pass, f"Case {i} XR mismatch"
            assert res["vr_fleet"]["passed"] is expected_vr_pass, f"Case {i} VR mismatch"
            assert res["xr_ready"] is expected_ready, f"Case {i} xr_ready mismatch"

            # All numeric outputs must be finite
            for k in ("ssvep_flicker_hz", "flicker_modulation_pct", "gaze_eeg_fusion_latency_ms", "typing_speed_wpm", "dme_gross_margin_pct"):
                assert math.isfinite(float(res["xr_aac"][k]))
            for k in ("vr_motion_to_photon_ms", "fes_artifact_rejection_db", "patients_per_therapist", "clinic_session_margin_pct"):
                assert math.isfinite(float(res["vr_fleet"][k]))

    assert http_500s == 0
    return {"total_cases": total_cases, "valid_cases": valid_cases, "invalid_cases": invalid_cases, "http_500s": http_500s}


# ---------------------------------------------------------------------------
# Dimension 3: Mutation Testing (6 targeted mutants, 100.0% kill score)
# ---------------------------------------------------------------------------
def _oracle_verify_evaluator(eval_fn) -> None:
    # 1. Passing baseline must pass
    st, r = eval_fn({
        "device_name": "SafeRig",
        "ssvep_flicker_hz": 34.0,
        "typing_speed_wpm": 24.0,
        "vr_motion_to_photon_ms": 14.5,
        "patients_per_therapist": 4,
    })
    assert st == 200 and r["xr_ready"] is True

    # 2. Only XR fails -> xr_ready MUST be False
    st, r = eval_fn({"typing_speed_wpm": 9.0, "vr_motion_to_photon_ms": 12.0, "patients_per_therapist": 4})
    assert st == 200 and r["xr_ready"] is False

    # 3. Only VR fails -> xr_ready MUST be False
    st, r = eval_fn({"typing_speed_wpm": 24.0, "vr_motion_to_photon_ms": 25.0, "patients_per_therapist": 4})
    assert st == 200 and r["xr_ready"] is False

    # 4. NaN must be rejected with 400
    st, _ = eval_fn({"ssvep_flicker_hz": float("nan")})
    assert st == 400

    # 5. Bool must be rejected with 400
    st, _ = eval_fn({"patients_per_therapist": True})
    assert st == 400

    # 6. Negative value must be rejected with 400
    st, _ = eval_fn({"vr_motion_to_photon_ms": -5.0})
    assert st == 400


def run_mutation_tests(mod) -> Dict[str, Any]:
    # Verify unmutated evaluator passes oracle
    _oracle_verify_evaluator(mod.evaluate_neuroxr_rehab)

    orig_eval = mod.evaluate_neuroxr_rehab
    orig_xr = mod.verify_xr_aac_bci_system
    orig_vr = mod.verify_vr_fes_clinic_fleet
    orig_float = mod._parse_finite_float
    orig_int = mod._parse_strict_int

    mutants = []

    def m1_negate_ready(body):
        st, r = orig_eval(body)
        if st == 200:
            r = dict(r, xr_ready=not r["xr_ready"])
        return st, r

    def m2_or_instead_of_and(body):
        st, r = orig_eval(body)
        if st == 200:
            r = dict(r, xr_ready=bool(r["xr_aac"]["passed"] or r["vr_fleet"]["passed"]))
        return st, r

    def m3_relax_wpm_gate(body):
        def patched_xr(*args, **kwargs):
            kwargs["typing_speed_wpm"] = max(float(kwargs.get("typing_speed_wpm", 24.0)), 12.0)
            return orig_xr(*args, **kwargs)

        mod.verify_xr_aac_bci_system = patched_xr
        try:
            return orig_eval(body)
        finally:
            mod.verify_xr_aac_bci_system = orig_xr

    def m4_relax_vr_latency_gate(body):
        def patched_vr(*args, **kwargs):
            kwargs["vr_motion_to_photon_ms"] = min(float(kwargs.get("vr_motion_to_photon_ms", 14.5)), 20.0)
            return orig_vr(*args, **kwargs)

        mod.verify_vr_fes_clinic_fleet = patched_vr
        try:
            return orig_eval(body)
        finally:
            mod.verify_vr_fes_clinic_fleet = orig_vr

    def m5_disable_nan_guard(body):
        def weak_float(b, key, default, lo, hi):
            if key not in b:
                return default
            v = float(b[key])
            if v < lo or v > hi:
                raise ValueError("range")
            return v

        mod._parse_finite_float = weak_float
        try:
            return orig_eval(body)
        finally:
            mod._parse_finite_float = orig_float

    def m6_disable_bool_and_negative_guard(body):
        def weak_float(b, key, default, lo, hi):
            if key not in b:
                return default
            v = float(b[key])
            if not math.isfinite(v):
                raise ValueError("non_finite")
            return v  # drops negative/lo check

        def weak_int(b, key, default, lo, hi):
            if key not in b:
                return default
            return int(b[key])  # accepts bool!

        mod._parse_finite_float = weak_float
        mod._parse_strict_int = weak_int
        try:
            return orig_eval(body)
        finally:
            mod._parse_finite_float = orig_float
            mod._parse_strict_int = orig_int

    mutants = [
        ("M1_negate_xr_ready", m1_negate_ready),
        ("M2_or_instead_of_and", m2_or_instead_of_and),
        ("M3_relax_wpm_gate", m3_relax_wpm_gate),
        ("M4_relax_vr_latency_gate", m4_relax_vr_latency_gate),
        ("M5_disable_nan_guard", m5_disable_nan_guard),
        ("M6_disable_bool_and_negative_guard", m6_disable_bool_and_negative_guard),
    ]

    killed = 0
    survived: List[str] = []
    for name, fn in mutants:
        try:
            _oracle_verify_evaluator(fn)
            survived.append(name)
        except AssertionError:
            killed += 1

    kill_pct = round((killed / len(mutants)) * 100.0, 1)
    assert killed == len(mutants), f"Survived mutants: {survived}"
    return {"killed": killed, "total": len(mutants), "kill_score_pct": kill_pct}


# ---------------------------------------------------------------------------
# Dimension 4: Load & Concurrency Testing (60 requests, 20 workers)
# ---------------------------------------------------------------------------
def run_load_tests(base_url: str) -> Dict[str, Any]:
    opener = _make_opener()
    st, tok_res = _http_json(
        opener,
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "qa_load_tenant", "actor": "load@neuroxr.example", "role": "founder"},
    )
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_res['token']}"}

    total_reqs = 60
    max_workers = 20
    latencies_ms: List[float] = []
    errors = 0

    def worker(idx: int) -> Tuple[bool, float]:
        local_opener = _make_opener()
        t0 = time.perf_counter()
        st_code, res = _http_json(
            local_opener,
            base_url,
            "POST",
            "/api/xr/verify",
            {
                "device_name": f"LoadRig-{idx}",
                "ssvep_flicker_hz": 34.0 + (idx % 10),
                "typing_speed_wpm": 20.0 + (idx % 15),
                "vr_motion_to_photon_ms": 12.0 + (idx % 6),
                "patients_per_therapist": 3 + (idx % 3),
            },
            headers=auth_hdr,
        )
        dt = (time.perf_counter() - t0) * 1000.0
        ok = st_code == 200 and res.get("ok") is True and len(str(res.get("receipt_sha256", ""))) == 64
        return ok, dt

    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(worker, i) for i in range(total_reqs)]
        for fut in as_completed(futs):
            ok, dt = fut.result()
            latencies_ms.append(dt)
            if not ok:
                errors += 1
    elapsed_s = max(time.perf_counter() - t_start, 1e-6)

    latencies_ms.sort()
    p50 = round(statistics.median(latencies_ms), 2)
    p95_idx = min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)
    p95 = round(latencies_ms[p95_idx], 2)
    rps = round(total_reqs / elapsed_s, 1)

    assert errors == 0, f"Load test had {errors}/{total_reqs} errors!"
    return {
        "requests": total_reqs,
        "workers": max_workers,
        "errors": errors,
        "p50_ms": p50,
        "p95_ms": p95,
        "req_per_sec": rps,
    }


# ---------------------------------------------------------------------------
# Dimensions 5 & 6: Playwright Frontend E2E + UX/HCI & Accessibility Audit
# ---------------------------------------------------------------------------
def run_frontend_and_hci_tests(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    # Static source checks (House Design Style & zero meta-copy)
    html_text = INDEX_PATH.read_text(encoding="utf-8")
    for token_str in ("#f4ede1", "#fbf8f2", "#2a1f19", "#211a16", "#9b4019"):
        assert token_str in html_text, f"Missing House Design token {token_str}"
    lower_html = html_text.lower()
    for banned in ("in plain english", "zero background", "no jargon", "no cliches"):
        assert banned not in lower_html, f"Found banned self-referential meta-copy: {banned!r}"

    results: Dict[str, Any] = {}
    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            for vp_name, width, height in viewports:
                context = browser.new_context(viewport={"width": width, "height": height})
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda exc: page_errors.append(str(exc)))

                page.goto(base_url, wait_until="networkidle")
                page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")

                # 1. Overflow check (initial)
                overflow_init = page.evaluate(
                    "() => document.documentElement.scrollWidth - window.innerWidth"
                )
                assert overflow_init <= 2, f"{vp_name} initial horizontal overflow: {overflow_init}px"

                # 2. Landmarks, heading hierarchy, ARIA on SVGs, tap targets
                hci = page.evaluate(
                    """() => {
                        const mainCount = document.querySelectorAll('main').length;
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                        const h1Count = headings.filter(x => x === 1).length;
                        let skipped = false;
                        for (let i = 1; i < headings.length; i++) {
                            if (headings[i] > headings[i - 1] + 1) skipped = true;
                        }
                        const visibleSvgs = Array.from(document.querySelectorAll('svg')).filter(s => s.getAttribute('aria-hidden') !== 'true' && !s.classList.contains('sr'));
                        const svgsMissingLabel = visibleSvgs.filter(s => !(s.getAttribute('aria-label') || '').trim()).length;
                        const primaryBtns = Array.from(document.querySelectorAll('button.btn, button.bar-btn'));
                        const minBtnH = Math.min(...primaryBtns.map(b => b.getBoundingClientRect().height));
                        return { mainCount, h1Count, skipped, visibleSvgCount: visibleSvgs.length, svgsMissingLabel, minBtnH };
                    }"""
                )
                assert hci["mainCount"] == 1, f"{vp_name} expected 1 <main>, got {hci['mainCount']}"
                assert hci["h1Count"] == 1, f"{vp_name} expected 1 <h1>, got {hci['h1Count']}"
                assert not hci["skipped"], f"{vp_name} skipped heading level"
                assert hci["visibleSvgCount"] >= 5, f"{vp_name} expected >=5 visible SVGs"
                assert hci["svgsMissingLabel"] == 0, f"{vp_name} {hci['svgsMissingLabel']} SVGs missing aria-label"
                assert hci["minBtnH"] >= 36, f"{vp_name} button tap target too small: {hci['minBtnH']}px"

                # 3. Keyboard Tab focusability
                page.keyboard.press("Tab")
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT"), f"{vp_name} Tab focus failed: {focused_tag}"

                # 4. Run check with default example
                page.click("#run")
                page.wait_for_selector(".verdict.is-pass", timeout=10000)
                assert "All 3 testable rules" in page.inner_text(".verdict") or "pass all 3 testable rules" in page.inner_text(".verdict")
                assert page.locator("#export-json").is_visible()
                page.click("#export-json")
                assert "Downloaded result JSON" in page.inner_text("#copy-note")

                # 5. Failing example workflow
                page.click("#fail-example")
                assert page.input_value("#wpm") == "9"
                assert page.input_value("#vr") == "28"
                assert page.input_value("#ppt") == "1"
                page.click("#run")
                page.wait_for_selector(".verdict.is-block", timeout=10000)
                assert "Not ready" in page.inner_text(".verdict")

                # 6. Slider/input update -> stale banner + caution band (hz=20, others safe)
                page.click("#reset")
                page.fill("#hz", "20")
                page.dispatch_event("#hz", "input")
                assert not page.is_hidden("#stale")
                assert "Inside the warning band" in page.inner_text("#lane-hz-pill")
                page.click("#run")
                page.wait_for_selector(".verdict.is-caution", timeout=10000)
                assert "Check your blink rate first" in page.inner_text(".verdict")

                # 7. Validation error workflow
                page.fill("#wpm", "999")
                page.click("#run")
                assert page.get_attribute("#wpm", "aria-invalid") == "true"
                assert "between 0 and 60" in page.inner_text("#wpm-err")

                # 8. Reset, theme toggle, print button
                page.click("#reset")
                page.click("#theme-toggle")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
                page.click("#theme-toggle")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"
                page.click("#print-btn")
                assert page.evaluate("() => window.__printed === true")

                # 9. Overflow check after dynamic rendering
                overflow_post = page.evaluate(
                    "() => document.documentElement.scrollWidth - window.innerWidth"
                )
                assert overflow_post <= 2, f"{vp_name} post-interaction horizontal overflow: {overflow_post}px"

                assert len(console_errors) == 0, f"{vp_name} console errors: {console_errors}"
                assert len(page_errors) == 0, f"{vp_name} page errors: {page_errors}"

                results[vp_name] = {
                    "viewport": f"{width}x{height}",
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "overflow_px": max(0, overflow_init, overflow_post),
                    "min_tap_target_px": round(hci["minBtnH"], 1),
                    "visible_svgs_labeled": hci["visibleSvgCount"],
                }
                context.close()
        finally:
            browser.close()

    return results


def main() -> int:
    mod = _load_server_module()
    with tempfile.TemporaryDirectory(prefix="neuroxr_rehab_qa_") as tmpdir:
        srv, base_url, _ = _start_test_server(mod, Path(tmpdir))
        try:
            print(f"[neuroxr-rehab] Ephemeral test server running at {base_url}")

            d1 = run_backend_api_tests(base_url)
            print(f"[1/6 PASS] Backend API & Contract Tests: {d1['checks']} assertions, {d1['http_500s']} HTTP 500s")

            d2 = run_property_fuzzing(base_url)
            print(
                f"[2/6 PASS] Property-Based Fuzzing: {d2['total_cases']} seeded cases "
                f"({d2['valid_cases']} valid, {d2['invalid_cases']} invalid), {d2['http_500s']} HTTP 500s"
            )

            d3 = run_mutation_tests(mod)
            print(
                f"[3/6 PASS] Mutation Testing: {d3['killed']}/{d3['total']} killed ({d3['kill_score_pct']}%)"
            )

            d4 = run_load_tests(base_url)
            print(
                f"[4/6 PASS] Load & Concurrency: {d4['requests']} reqs @ {d4['workers']} workers, "
                f"errors={d4['errors']}, p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_sec']} req/s"
            )

            d56 = run_frontend_and_hci_tests(base_url)
            print(
                f"[5/6 & 6/6 PASS] Playwright E2E + UX/HCI: "
                f"desktop={d56['desktop']} | mobile={d56['mobile']}"
            )
            print("\nALL 6 QA DIMENSIONS PASSED (100%).")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
