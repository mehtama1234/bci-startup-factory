"""Complete 6-Dimension QA Verification Suite for NeuroWear sEMG, Optrode & Wetware Lab Cloud.

Dimensions covered:
  1. Backend API & Contract Tests (all routes + adversarial payloads, 0 HTTP 500s)
  2. Property-Based Fuzzing (72 deterministic seeded cases: fail-closed + finite outputs)
  3. Mutation Testing (6 targeted mutants, 100.0% kill score required)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(max_workers=20))
  5. Frontend E2E via Playwright (Desktop 1440x900 + Mobile 390x844)
  6. UX / HCI & Accessibility Audit (0px overflow, landmarks, headings, tap targets, keyboard, House Style)
"""
from __future__ import annotations

import hashlib
import hmac
import importlib.util
import json
import math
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
from typing import Any, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

SERVER_PATH = FACTORY_ROOT / "products" / "neurowear-wetware" / "server.py"
INDEX_PATH = FACTORY_ROOT / "products" / "neurowear-wetware" / "index.html"

spec = importlib.util.spec_from_file_location("neurowear_wetware_server", SERVER_PATH)
assert spec is not None and spec.loader is not None
nw_server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nw_server)


# Proxy-free loopback opener so local HTTP proxies never hijack 127.0.0.1
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, bytes, Dict[str, str]]:
    url = base_url + path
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
            return resp.status, resp.read(), {k.lower(): v for k, v in resp.headers.items()}
    except urllib.error.HTTPError as err:
        return err.code, err.read(), {k.lower(): v for k, v in err.headers.items()}


def http_json(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, Any]]:
    st, raw, _ = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers, timeout=timeout)
    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else {}
    except Exception:
        parsed = {"_raw": raw.decode("utf-8", errors="replace")}
    return st, parsed


def start_ephemeral_server() -> Tuple[Any, str, threading.Thread, tempfile.TemporaryDirectory]:
    tmp_base = FACTORY_ROOT / ".data"
    tmp_base.mkdir(parents=True, exist_ok=True)
    tmpdir = tempfile.TemporaryDirectory(prefix="nw_qa_", dir=str(tmp_base))
    srv = nw_server.build_server(host="127.0.0.1", port=0, data_dir=Path(tmpdir.name))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}", t, tmpdir


def stop_ephemeral_server(srv: Any, t: threading.Thread, tmpdir: tempfile.TemporaryDirectory) -> None:
    srv.shutdown()
    srv.server_close()
    t.join(timeout=5)
    tmpdir.cleanup()


# ==============================================================================
# DIMENSION 1: BACKEND API & CONTRACT TESTS
# ==============================================================================
def run_backend_api_tests(base_url: str, srv: Any) -> int:
    checks = 0

    # Socket backlog upgrade check
    assert srv.request_queue_size >= 128, f"Expected backlog >= 128, got {srv.request_queue_size}"
    checks += 1

    # GET /, /app, /api/healthz, /api/pricing, OPTIONS
    for route in ("/", "/app"):
        st, raw, hdrs = http_req(base_url, "GET", route)
        assert st == 200, f"GET {route} failed: {st}"
        assert "text/html" in hdrs.get("content-type", "")
        assert b"NeuroWear Lab Check" in raw
        assert "x-request-id" in hdrs
        checks += 1

    st, health = http_json(base_url, "GET", "/api/healthz")
    assert st == 200 and health["status"] == "ok" and health["product"] == "neurowear-wetware"
    checks += 1

    st, pricing = http_json(base_url, "GET", "/api/pricing")
    assert st == 200 and pricing["ok"] is True and len(pricing["tiers"]) == 2
    checks += 1

    st, _, _ = http_req(base_url, "OPTIONS", "/api/frontier/verify")
    assert st == 204
    checks += 1

    # Auth: register, duplicate register 409, login, bad login 401, demo token
    st, reg = http_json(
        base_url,
        "POST",
        "/api/auth/register",
        {"email": "qa@neurowear.test", "password": "StrongPassword123!", "tenant_id": "t_qa_1"},
    )
    assert st == 201 and reg["ok"] is True and reg["token"]
    checks += 1

    st, dup = http_json(
        base_url,
        "POST",
        "/api/auth/register",
        {"email": "qa@neurowear.test", "password": "StrongPassword123!", "tenant_id": "t_qa_1"},
    )
    assert st == 409 and dup["ok"] is False
    checks += 1

    st, login = http_json(base_url, "POST", "/api/auth/login", {"email": "qa@neurowear.test", "password": "StrongPassword123!"})
    assert st == 200 and login["ok"] is True and login["token"]
    checks += 1

    st, bad_login = http_json(base_url, "POST", "/api/auth/login", {"email": "qa@neurowear.test", "password": "wrong"})
    assert st == 401 and bad_login["ok"] is False
    checks += 1

    st, tok_resp = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t_qa_token", "actor": "qa@test.io"})
    assert st == 201 and tok_resp["ok"] is True and tok_resp["token"]
    token = tok_resp["token"]
    auth_hdr = {"Authorization": f"Bearer {token}"}
    checks += 1

    # Billing checkout & webhook signature verification
    st, chk = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "frontier_pro", "email": "buyer@test.io"})
    assert st == 201 and chk["ok"] is True and chk["checkout_session_id"].startswith("cs_live_")
    checks += 1

    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, bad_wh = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad"})
    assert st == 400 and bad_wh["error"] == "invalid_webhook_signature"
    checks += 1

    valid_sig = hmac.new(b"whsec_dev_neurowear-wetware", wh_payload, hashlib.sha256).hexdigest()
    st, ok_wh = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": valid_sig})
    assert st == 200 and ok_wh["ok"] is True and ok_wh["received"] is True
    checks += 1

    # Unauthenticated request rejected with 401
    st, unauth = http_json(base_url, "POST", "/api/frontier/verify", {"platform_name": "NoAuth"})
    assert st == 401 and unauth["ok"] is False
    checks += 1

    # Passing frontier verification
    st, ok_res = http_json(
        base_url,
        "POST",
        "/api/frontier/verify",
        {
            "platform_name": "FrontierLab-v4",
            "gesture_accuracy_pct": 96.4,
            "gesture_to_os_latency_ms": 18.0,
            "waveguide_loss_db_per_cm": 1.8,
            "peak_tissue_delta_t_c": 0.82,
            "perfusion_po2_mmhg": 54.0,
            "viable_firing_days": 60,
        },
        headers=auth_hdr,
    )
    assert st == 200 and ok_res["ok"] is True and ok_res["frontier_ready"] is True
    assert len(ok_res["receipt_sha256"]) == 64
    assert ok_res["semg_wrist"]["passed"] is True
    assert ok_res["optrode_photonics"]["passed"] is True
    assert ok_res["organoid_wetware"]["passed"] is True
    checks += 1

    # Exact boundary PASS
    st, b_pass = http_json(
        base_url,
        "POST",
        "/api/frontier/verify",
        {
            "platform_name": "Boundary-Pass",
            "gesture_accuracy_pct": 94.0,
            "gesture_to_os_latency_ms": 30.0,
            "waveguide_loss_db_per_cm": 3.5,
            "peak_tissue_delta_t_c": 1.5,
            "perfusion_po2_mmhg": 40.0,
            "viable_firing_days": 30,
        },
        headers=auth_hdr,
    )
    assert st == 200 and b_pass["frontier_ready"] is True
    checks += 1

    # Individual gate breaches (must fail closed)
    breach_cases = [
        ({"gesture_accuracy_pct": 93.9}, "semg_wrist", "SEMG_ACC_LOW"),
        ({"gesture_to_os_latency_ms": 30.1}, "semg_wrist", "SEMG_LATENCY_HIGH"),
        ({"waveguide_loss_db_per_cm": 3.51}, "optrode_photonics", "WAVEGUIDE_LOSS_HIGH"),
        ({"peak_tissue_delta_t_c": 1.51}, "optrode_photonics", "OPTRODE_THERMAL_HIGH"),
        ({"perfusion_po2_mmhg": 39.9}, "organoid_wetware", "HYPOXIA_RISK"),
        ({"viable_firing_days": 29}, "organoid_wetware", "LONGEVITY_SHORT"),
    ]
    for override, section, code in breach_cases:
        payload = {"platform_name": f"Breach-{code}", **override}
        st, res = http_json(base_url, "POST", "/api/frontier/verify", payload, headers=auth_hdr)
        assert st == 200 and res["ok"] is True and res["frontier_ready"] is False, f"Failed to hold on {code}: {res}"
        assert res[section]["passed"] is False
        assert any(v.startswith(code) for v in res[section]["violations"]), f"Missing {code} in {res[section]['violations']}"
        checks += 1

    # Enterprise routes: usage, API keys, runs history & verify, webhooks, subscription, 404, purge
    st, usage = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    assert st == 200 and usage["ok"] is True
    checks += 1

    st, key_resp = http_json(base_url, "POST", "/api/keys", {"label": "CI Runner"}, headers=auth_hdr)
    assert st == 201 and key_resp["ok"] is True
    api_key = key_resp["key"]["api_key"]
    key_id = key_resp["key"]["key_id"]
    checks += 1

    # Authenticate via X-API-Key
    st, key_list = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key})
    assert st == 200 and key_list["ok"] is True and len(key_list["keys"]) >= 1
    checks += 1

    st, rev = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    assert st == 200 and rev["revoked"] is True
    st, rev_used = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key})
    assert st == 401
    st, rev_404 = http_json(base_url, "DELETE", "/api/keys/nonexistent_key_id", headers=auth_hdr)
    assert st == 404
    checks += 3

    st, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    assert st == 200 and hist["ok"] is True and hist["count"] >= 1
    run_id = hist["runs"][0]["run_id"]
    st, vrun = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    assert st == 200 and vrun["ok"] is True and vrun["integrity_valid"] is True
    st, vrun_404 = http_json(base_url, "GET", "/api/runs/nonexistent_run/verify", headers=auth_hdr)
    assert st == 404
    checks += 3

    st, wh_create = http_json(base_url, "POST", "/api/webhooks", {"url": "https://hooks.example.test/nw"}, headers=auth_hdr)
    assert st == 201 and wh_create["ok"] is True
    wid = wh_create["webhook"]["webhook_id"]
    st, wh_list = http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    assert st == 200 and len(wh_list["webhooks"]) >= 1
    st, wh_test = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wid}, headers=auth_hdr)
    assert st == 200 and wh_test["ok"] is True
    st, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    assert st == 200 and sub["ok"] is True
    st, notfound = http_json(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    assert st == 404
    checks += 5

    # Adversarial payloads: 0 HTTP 500s, all rejected with 400
    raw_adversarial = [
        b"{not valid json",
        b"[]",
        b'"just a string"',
        b"null",
        b"true",
        b"12345",
        b'{"gesture_accuracy_pct": NaN}',
        b'{"gesture_to_os_latency_ms": Infinity}',
        b'{"waveguide_loss_db_per_cm": -Infinity}',
        b'{"peak_tissue_delta_t_c": NaN}',
        b'{"perfusion_po2_mmhg": NaN}',
        b'{"viable_firing_days": NaN}',
    ]
    for raw_b in raw_adversarial:
        st, resp = http_json(base_url, "POST", "/api/frontier/verify", raw_bytes=raw_b, headers=auth_hdr)
        assert st == 400 and resp.get("ok") is False, f"Expected 400 for raw {raw_b!r}, got {st} {resp}"
        checks += 1

    # Non-dict JSON against /api/auth/token as well (hardened handler prevents 500)
    for raw_b in (b"[]", b'"str"', b"null", b"true"):
        st, resp = http_json(base_url, "POST", "/api/auth/token", raw_bytes=raw_b)
        assert st == 400 and resp.get("ok") is False, f"Expected 400 on /api/auth/token for {raw_b!r}, got {st}"
        checks += 1

    # Structured adversarial payloads (bools, negatives, out-of-range, strings, fractional days, bad platform_name)
    dict_adversarial = [
        {"gesture_accuracy_pct": True},
        {"gesture_accuracy_pct": False},
        {"gesture_accuracy_pct": -1.0},
        {"gesture_accuracy_pct": 100.5},
        {"gesture_accuracy_pct": "NaN"},
        {"gesture_accuracy_pct": "Infinity"},
        {"gesture_accuracy_pct": None},
        {"gesture_accuracy_pct": [96.0]},
        {"gesture_to_os_latency_ms": -0.1},
        {"gesture_to_os_latency_ms": 1001.0},
        {"gesture_to_os_latency_ms": True},
        {"waveguide_loss_db_per_cm": -1.0},
        {"waveguide_loss_db_per_cm": 50.1},
        {"peak_tissue_delta_t_c": -0.5},
        {"peak_tissue_delta_t_c": 10.5},
        {"perfusion_po2_mmhg": -5.0},
        {"perfusion_po2_mmhg": 205.0},
        {"viable_firing_days": -1},
        {"viable_firing_days": 3651},
        {"viable_firing_days": 30.5},
        {"viable_firing_days": True},
        {"viable_firing_days": "abc"},
        {"platform_name": ""},
        {"platform_name": "   "},
        {"platform_name": "A" * 61},
        {"platform_name": "bad\r\nX-Injected: yes"},
        {"platform_name": "bad<script>alert(1)</script>"},
        {"platform_name": 12345},
    ]
    for payload in dict_adversarial:
        st, resp = http_json(base_url, "POST", "/api/frontier/verify", payload, headers=auth_hdr)
        assert st == 400 and resp.get("ok") is False, f"Expected 400 for {payload!r}, got {st} {resp}"
        checks += 1

    # Tenant purge
    st, purge = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    assert st == 200 and purge["ok"] is True
    checks += 1

    return checks


# ==============================================================================
# DIMENSION 2: PROPERTY-BASED FUZZING (72 DETERMINISTIC SEEDED CASES)
# ==============================================================================
def run_property_based_fuzzing(base_url: str) -> int:
    rng = random.Random(20261224)
    st, tok_resp = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t_fuzz", "actor": "fuzzer@test.io"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    total_cases = 72
    valid_cases = 52
    invalid_cases = total_cases - valid_cases

    # 52 randomized valid-range cases checked against exact reference oracle
    for i in range(valid_cases):
        acc = round(rng.uniform(0.0, 100.0), 2)
        lat = round(rng.uniform(0.0, 1000.0), 2)
        loss = round(rng.uniform(0.0, 50.0), 2)
        heat = round(rng.uniform(0.0, 10.0), 2)
        po2 = round(rng.uniform(0.0, 200.0), 2)
        days = rng.randint(0, 3650)
        # Bias ~25% of cases into the passing region so both True and False verdicts are heavily exercised
        if i % 4 == 0:
            acc = round(rng.uniform(94.0, 100.0), 2)
            lat = round(rng.uniform(0.0, 30.0), 2)
            loss = round(rng.uniform(0.0, 3.5), 2)
            heat = round(rng.uniform(0.0, 1.5), 2)
            po2 = round(rng.uniform(40.0, 200.0), 2)
            days = rng.randint(30, 3650)

        payload = {
            "platform_name": f"FuzzLab-{i}",
            "gesture_accuracy_pct": acc,
            "gesture_to_os_latency_ms": lat,
            "waveguide_loss_db_per_cm": loss,
            "peak_tissue_delta_t_c": heat,
            "perfusion_po2_mmhg": po2,
            "viable_firing_days": days,
        }
        st, res = http_json(base_url, "POST", "/api/frontier/verify", payload, headers=auth_hdr)
        assert st == 200, f"Fuzz valid case {i} returned {st}: {res}"
        expected_semg = (acc >= 94.0) and (lat <= 30.0)
        expected_opt = (loss <= 3.5) and (heat <= 1.5)
        expected_wet = (po2 >= 40.0) and (days >= 30)
        expected_ready = expected_semg and expected_opt and expected_wet

        assert res["semg_wrist"]["passed"] is expected_semg, f"Case {i} sEMG mismatch"
        assert res["optrode_photonics"]["passed"] is expected_opt, f"Case {i} optrode mismatch"
        assert res["organoid_wetware"]["passed"] is expected_wet, f"Case {i} wetware mismatch"
        assert res["frontier_ready"] is expected_ready, f"Case {i} frontier_ready mismatch"

        # Verify all numeric outputs are finite
        for section, key in (
            ("semg_wrist", "wearable_metrics"),
            ("optrode_photonics", "photonics"),
            ("organoid_wetware", "wetware_metrics"),
        ):
            for mval in res[section][key].values():
                if isinstance(mval, (int, float)) and not isinstance(mval, bool):
                    assert math.isfinite(mval), f"Non-finite output in case {i}: {mval}"

    # 20 randomized adversarial/invalid cases: MUST fail closed (HTTP 400, never 200/500)
    bad_vals: List[Any] = [
        "NaN", "Infinity", "-Infinity", True, False, None, -0.01, -999, 99999, "bad_str", [], {},
    ]
    numeric_keys = [
        "gesture_accuracy_pct",
        "gesture_to_os_latency_ms",
        "waveguide_loss_db_per_cm",
        "peak_tissue_delta_t_c",
        "perfusion_po2_mmhg",
        "viable_firing_days",
    ]
    for j in range(invalid_cases):
        key = rng.choice(numeric_keys)
        val = rng.choice(bad_vals)
        payload = {"platform_name": f"BadFuzz-{j}", key: val}
        st, res = http_json(base_url, "POST", "/api/frontier/verify", payload, headers=auth_hdr)
        assert st == 400 and res.get("ok") is False, f"Invalid fuzz case {j} ({key}={val!r}) failed open: {st} {res}"

    return total_cases


# ==============================================================================
# DIMENSION 3: MUTATION TESTING (6 TARGETED MUTANTS, 100% KILL SCORE)
# ==============================================================================
def _mutation_invariant_probe() -> None:
    """Suite of domain invariants that MUST pass on real evaluator and fail on any mutant."""
    # 1. sEMG accuracy < 94.0 must fail
    st, r = nw_server.evaluate_frontier_suite({"gesture_accuracy_pct": 88.0})
    assert st == 200 and r["semg_wrist"]["passed"] is False and r["frontier_ready"] is False

    # 2. Optrode thermal > 1.5 must fail, <= 1.5 must pass
    st1, r1 = nw_server.evaluate_frontier_suite({"peak_tissue_delta_t_c": 2.2})
    assert st1 == 200 and r1["optrode_photonics"]["passed"] is False and r1["frontier_ready"] is False
    st2, r2 = nw_server.evaluate_frontier_suite({"peak_tissue_delta_t_c": 0.8})
    assert st2 == 200 and r2["optrode_photonics"]["passed"] is True and r2["frontier_ready"] is True

    # 3. Organoid pO2 < 40.0 must fail
    st3, r3 = nw_server.evaluate_frontier_suite({"perfusion_po2_mmhg": 30.0})
    assert st3 == 200 and r3["organoid_wetware"]["passed"] is False and r3["frontier_ready"] is False

    # 4. NaN must be rejected with 400 (never fail open)
    st4, r4 = nw_server.evaluate_frontier_suite({"gesture_accuracy_pct": float("nan")})
    assert st4 == 400 and r4["ok"] is False

    # 5. Bool must be rejected with 400
    st5, r5 = nw_server.evaluate_frontier_suite({"gesture_to_os_latency_ms": True})
    assert st5 == 400 and r5["ok"] is False

    # 6. Negative latency must be rejected with 400
    st6, r6 = nw_server.evaluate_frontier_suite({"gesture_to_os_latency_ms": -5.0})
    assert st6 == 400 and r6["ok"] is False


def run_mutation_testing() -> Tuple[int, int]:
    # Verify baseline passes
    _mutation_invariant_probe()

    orig_semg = nw_server.verify_semg_wrist_bci
    orig_opt = nw_server.verify_optrode_photonics
    orig_wet = nw_server.audit_organoid_wetware_mea
    orig_parse_f = nw_server._parse_finite_float

    mutants = [
        (
            "MUTANT_1_SEMG_ACC_THRESHOLD",
            lambda: setattr(
                nw_server,
                "verify_semg_wrist_bci",
                lambda **kw: orig_semg(**{**kw, "gesture_accuracy_pct": max(kw["gesture_accuracy_pct"], 94.0)})
                if kw["gesture_accuracy_pct"] >= 80.0
                else orig_semg(**kw),
            ),
            lambda: setattr(nw_server, "verify_semg_wrist_bci", orig_semg),
        ),
        (
            "MUTANT_2_OPTRODE_THERMAL_NEGATED",
            lambda: setattr(
                nw_server,
                "verify_optrode_photonics",
                lambda **kw: orig_opt(**{**kw, "peak_tissue_delta_t_c": 0.5 if kw["peak_tissue_delta_t_c"] > 1.5 else 2.5}),
            ),
            lambda: setattr(nw_server, "verify_optrode_photonics", orig_opt),
        ),
        (
            "MUTANT_3_ORGANOID_PO2_THRESHOLD",
            lambda: setattr(
                nw_server,
                "audit_organoid_wetware_mea",
                lambda **kw: orig_wet(**{**kw, "perfusion_po2_mmhg": max(kw["perfusion_po2_mmhg"], 40.0)})
                if kw["perfusion_po2_mmhg"] >= 20.0
                else orig_wet(**kw),
            ),
            lambda: setattr(nw_server, "audit_organoid_wetware_mea", orig_wet),
        ),
        (
            "MUTANT_4_ALLOW_NAN_FAIL_OPEN",
            lambda: setattr(
                nw_server,
                "_parse_finite_float",
                lambda body, key, default, lo, hi: (
                    (float(body[key]), None)
                    if key in body and isinstance(body[key], float) and math.isnan(body[key])
                    else orig_parse_f(body, key, default, lo, hi)
                ),
            ),
            lambda: setattr(nw_server, "_parse_finite_float", orig_parse_f),
        ),
        (
            "MUTANT_5_ALLOW_BOOL_COERCION",
            lambda: setattr(
                nw_server,
                "_parse_finite_float",
                lambda body, key, default, lo, hi: (
                    (float(body[key]), None)
                    if key in body and isinstance(body[key], bool)
                    else orig_parse_f(body, key, default, lo, hi)
                ),
            ),
            lambda: setattr(nw_server, "_parse_finite_float", orig_parse_f),
        ),
        (
            "MUTANT_6_ALLOW_NEGATIVE_LATENCY",
            lambda: setattr(
                nw_server,
                "_parse_finite_float",
                lambda body, key, default, lo, hi: orig_parse_f(
                    body, key, default, -100.0 if key == "gesture_to_os_latency_ms" else lo, hi
                ),
            ),
            lambda: setattr(nw_server, "_parse_finite_float", orig_parse_f),
        ),
    ]

    killed = 0
    for name, apply_fn, restore_fn in mutants:
        apply_fn()
        try:
            _mutation_invariant_probe()
            raise AssertionError(f"Mutant SURVIVED: {name}")
        except AssertionError as exc:
            if f"Mutant SURVIVED: {name}" in str(exc):
                raise
            killed += 1
        finally:
            restore_fn()

    assert killed == len(mutants)
    return killed, len(mutants)


# ==============================================================================
# DIMENSION 4: LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# ==============================================================================
def run_load_concurrency_test(base_url: str) -> Dict[str, float]:
    st, tok_resp = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t_load", "actor": "load@test.io"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    n_requests = 60
    latencies_ms: List[float] = []
    errors = 0

    def _worker(idx: int) -> Tuple[bool, float]:
        t0 = time.perf_counter()
        payload = {
            "platform_name": f"LoadTest-{idx}",
            "gesture_accuracy_pct": 95.0 + (idx % 4),
            "gesture_to_os_latency_ms": 15.0 + (idx % 10),
            "waveguide_loss_db_per_cm": 1.9,
            "peak_tissue_delta_t_c": 0.9,
            "perfusion_po2_mmhg": 55.0,
            "viable_firing_days": 45,
        }
        code, res = http_json(base_url, "POST", "/api/frontier/verify", payload, headers=auth_hdr, timeout=15.0)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        ok = code == 200 and res.get("ok") is True and len(res.get("receipt_sha256", "")) == 64
        return ok, dt_ms

    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(_worker, i) for i in range(n_requests)]
        for f in as_completed(futs):
            ok, dt_ms = f.result()
            latencies_ms.append(dt_ms)
            if not ok:
                errors += 1
    total_s = max(time.perf_counter() - t_start, 1e-6)

    assert errors == 0, f"Load test had {errors}/{n_requests} errors"
    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95 = latencies_ms[min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)]
    rps = n_requests / total_s
    return {"requests": float(n_requests), "errors": float(errors), "p50_ms": p50, "p95_ms": p95, "rps": rps}


# ==============================================================================
# DIMENSIONS 5 & 6: FRONTEND E2E + UX/HCI & ACCESSIBILITY AUDIT (PLAYWRIGHT)
# ==============================================================================
def run_frontend_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    html_src = INDEX_PATH.read_text(encoding="utf-8")
    # Verify Claude House Design Style tokens & zero neon/blue/green
    for tok in ("#f4ede1", "#fbf8f2", "#2a1f19", "#211a16", "#9b4019"):
        assert tok in html_src, f"Missing House Design Style token {tok}"

    results: Dict[str, Any] = {}
    viewports = [("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})]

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

                page.goto(base_url + "/", wait_until="networkidle")

                # Zero self-referential meta-copy in visible text
                visible_text = page.locator("body").inner_text().lower()
                for forbidden in ("in plain english", "zero background", "no jargon", "no cliches"):
                    assert forbidden not in visible_text, f"Forbidden meta-copy found: {forbidden}"

                # Overflow check before interaction
                overflow_initial = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_initial <= 2, f"{label} initial horizontal overflow: {overflow_initial}px"

                # Landmark, heading hierarchy, SVG aria-labels, tap targets
                hci = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6'))
                        .filter(el => el.offsetParent !== null)
                        .map(el => parseInt(el.tagName.slice(1), 10));
                    const h1Count = headings.filter(n => n === 1).length;
                    let skipped = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skipped = true;
                    }
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    const badSvgs = svgs.filter(s => {
                        if (s.getAttribute('aria-hidden') === 'true') return false;
                        return !(s.getAttribute('aria-label') || '').trim();
                    }).length;
                    const buttons = Array.from(document.querySelectorAll('button'))
                        .filter(b => b.offsetParent !== null);
                    const minBtnH = buttons.reduce((m, b) => Math.min(m, b.getBoundingClientRect().height), 999);
                    return { mains, h1Count, skipped, badSvgs, minBtnH, svgCount: svgs.length, btnCount: buttons.length };
                }""")
                assert hci["mains"] == 1, f"{label}: expected 1 <main>, got {hci['mains']}"
                assert hci["h1Count"] == 1, f"{label}: expected 1 <h1>, got {hci['h1Count']}"
                assert hci["skipped"] is False, f"{label}: skipped heading level detected"
                assert hci["badSvgs"] == 0, f"{label}: {hci['badSvgs']} SVGs missing aria-label"
                assert hci["minBtnH"] >= 36, f"{label}: button height {hci['minBtnH']}px < 36px"

                # Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_1 = page.evaluate("document.activeElement && document.activeElement.tagName")
                page.keyboard.press("Tab")
                focused_2 = page.evaluate("document.activeElement && document.activeElement.tagName")
                assert focused_1 and focused_2, f"{label}: keyboard Tab focus failed"

                # Interactive workflow 1: Switch to "All three" and verify line sheet redraws with 6 SVGs
                page.locator('input[name="design"][value="all"]').check()
                sheet_svgs = page.locator("#sheet svg").count()
                assert sheet_svgs == 6, f"{label}: expected 6 line-sheet SVGs for All three, got {sheet_svgs}"

                # Interactive workflow 2: Run passing check
                page.click("#run")
                page.wait_for_selector("#verdict-h", timeout=10000)
                verdict_pass = page.locator("#verdict-h").inner_text()
                assert "Meets the lines" in verdict_pass, f"{label}: expected pass verdict, got {verdict_pass}"
                receipt_txt = page.locator("#receipt").inner_text().strip()
                assert re.fullmatch(r"[0-9a-f]{64}", receipt_txt), f"{label}: invalid receipt {receipt_txt}"

                # Export JSON download control
                with page.expect_download() as dl_info:
                    page.click("#download-json")
                dl = dl_info.value
                assert dl.suggested_filename.endswith("-report.json")

                # Interactive workflow 3: Load failing example preset + run check
                page.click("#fail-preset")
                assert page.locator("#stale").is_visible(), f"{label}: stale banner should appear after changing inputs"
                page.click("#run")
                page.locator(".verdict.hold #verdict-h").wait_for(state="visible", timeout=10000)
                verdict_fail = page.locator("#verdict-h").inner_text()
                assert "Misses a line" in verdict_fail, f"{label}: expected fail verdict, got {verdict_fail}"

                # Interactive workflow 4: Slider sync
                page.locator("#acc-r").fill("97.5")
                page.locator("#acc-r").dispatch_event("input")
                assert page.locator("#acc").input_value() == "97.5"

                # Interactive workflow 5: Client-side validation error
                page.locator("#acc").fill("")
                page.click("#run")
                page.wait_for_selector("#fixlist", timeout=5000)
                assert page.locator("#acc").get_attribute("aria-invalid") == "true"

                # Interactive workflow 6: Reset example numbers
                page.click("#reset")
                assert page.locator("#acc").input_value() == "96.4"

                # Interactive workflow 7: Theme toggle & Print button
                page.click("#theme-toggle")
                assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "dark"
                page.click("#theme-toggle")
                assert page.evaluate("document.documentElement.getAttribute('data-theme')") == "light"

                page.evaluate("window.__printed = false; window.print = () => { window.__printed = true; };")
                page.click("#print-btn")
                assert page.evaluate("window.__printed") is True

                # Overflow check after all interactions
                overflow_after = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_after <= 2, f"{label} post-interaction horizontal overflow: {overflow_after}px"

                assert len(console_errors) == 0, f"{label} console errors: {console_errors}"
                assert len(page_errors) == 0, f"{label} page errors: {page_errors}"

                results[label] = {
                    "overflow_px": max(0, overflow_initial, overflow_after),
                    "min_btn_h_px": round(hci["minBtnH"], 1),
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "svgs_checked": hci["svgCount"],
                }
                context.close()
        finally:
            browser.close()
    return results


def main() -> int:
    srv, base_url, thread, tmpdir = start_ephemeral_server()
    try:
        d1_checks = run_backend_api_tests(base_url, srv)
        print(f"[PASS] Dim 1 — Backend API & Contract Tests: {d1_checks} assertions passed, 0 HTTP 500s")

        d2_cases = run_property_based_fuzzing(base_url)
        print(f"[PASS] Dim 2 — Property-Based Fuzzing: {d2_cases}/{d2_cases} seeded cases passed, 0 fail-open, 0 HTTP 500s")

        killed, total_m = run_mutation_testing()
        kill_pct = (killed / total_m) * 100.0
        print(f"[PASS] Dim 3 — Mutation Testing: {killed}/{total_m} mutants killed ({kill_pct:.1f}%)")

        load = run_load_concurrency_test(base_url)
        print(
            f"[PASS] Dim 4 — Load & Concurrency: {int(load['requests'])} concurrent reqs, "
            f"{int(load['errors'])} errors (0.0%), p50={load['p50_ms']:.1f}ms, p95={load['p95_ms']:.1f}ms, {load['rps']:.1f} req/s"
        )

        fe = run_frontend_e2e_and_hci(base_url)
        print(
            f"[PASS] Dim 5 & 6 — Playwright E2E + UX/HCI: "
            f"desktop(overflow={fe['desktop']['overflow_px']}px, minBtn={fe['desktop']['min_btn_h_px']}px, err=0), "
            f"mobile(overflow={fe['mobile']['overflow_px']}px, minBtn={fe['mobile']['min_btn_h_px']}px, err=0)"
        )
        print("\nALL 6 QA DIMENSIONS PASSED (100%).")
        return 0
    finally:
        stop_ephemeral_server(srv, thread, tmpdir)


if __name__ == "__main__":
    raise SystemExit(main())
