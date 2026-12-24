"""Complete 6-Dimension QA Verification Suite for NeuroSterile & Battery Verification Bench (neurosterile-hil).

Dimensions:
  1. Backend API & Contract Tests (all GET/POST/DELETE/OPTIONS routes + adversarial inputs)
  2. Property-Based Fuzzing (75 deterministic seeded cases, fail-closed invariants, 0 500s)
  3. Mutation Testing (6 targeted mutants, 100.0% kill score required)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(max_workers=20))
  5. Frontend E2E Testing via Playwright (Desktop 1440x900 & Mobile 390x844)
  6. UX / HCI & Accessibility Audit (overflow, landmarks, headings, aria-label, tap targets, Tab, House Style)
"""
from __future__ import annotations

import concurrent.futures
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
from pathlib import Path
from typing import Any, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
PRODUCT_DIR = FACTORY_ROOT / "products" / "neurosterile-hil"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

# Load products/neurosterile-hil/server.py cleanly despite hyphen in folder name
_spec = importlib.util.spec_from_file_location("neurosterile_hil_server", PRODUCT_DIR / "server.py")
assert _spec is not None and _spec.loader is not None
ns_server = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ns_server)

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
) -> Tuple[int, Dict[str, Any]]:
    st, _, raw = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers)
    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else {}
    except Exception:
        parsed = {"_raw": raw.decode("utf-8", errors="replace")}
    return st, parsed


class EphemeralServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="ns_hil_qa_")
        self.srv = ns_server.build_server(host="127.0.0.1", port=0, data_dir=Path(self._tmp.name))
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def __enter__(self) -> "EphemeralServer":
        self._thread.start()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=5)
        self._tmp.cleanup()


# ============================================================================
# 1. BACKEND API & CONTRACT TESTS
# ============================================================================
def run_backend_api_tests(base_url: str) -> int:
    checks = 0

    # HTML routes
    for path in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", path)
        assert st == 200, f"GET {path} -> {st}"
        html = raw.decode("utf-8")
        assert "NeuroSterile" in html and "#f4ede1" in html and "#9b4019" in html
        assert "X-Request-Id" in hdrs or "x-request-id" in {k.lower() for k in hdrs}
        checks += 1

    # Health & Pricing & OPTIONS & 404
    st, data = http_json(base_url, "GET", "/api/healthz")
    assert st == 200 and data.get("status") == "ok" and data.get("product") == "neurosterile-hil"
    checks += 1

    st, data = http_json(base_url, "GET", "/api/pricing")
    assert st == 200 and data.get("ok") is True and len(data.get("tiers", [])) == 2
    checks += 1

    st, _, _ = http_req(base_url, "OPTIONS", "/api/sterile/verify")
    assert st == 204
    checks += 1

    # Auth: register, duplicate register, login, bad login, token
    st, reg = http_json(
        base_url,
        "POST",
        "/api/auth/register",
        {"email": "qa@neurosterile.test", "password": "StrongPassword123!", "tenant_id": "t_qa_1"},
    )
    assert st == 201 and reg.get("ok") is True and reg.get("token")
    checks += 1

    st, dup = http_json(
        base_url,
        "POST",
        "/api/auth/register",
        {"email": "qa@neurosterile.test", "password": "StrongPassword123!", "tenant_id": "t_qa_1"},
    )
    assert st == 409 and dup.get("ok") is False
    checks += 1

    st, login_bad = http_json(
        base_url,
        "POST",
        "/api/auth/login",
        {"email": "qa@neurosterile.test", "password": "WrongPassword!"},
    )
    assert st == 401 and login_bad.get("ok") is False
    checks += 1

    st, login_ok = http_json(
        base_url,
        "POST",
        "/api/auth/login",
        {"email": "qa@neurosterile.test", "password": "StrongPassword123!"},
    )
    assert st == 200 and login_ok.get("token")
    checks += 1

    st, tok_resp = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "t_demo_qa", "actor": "tester@qa.io", "role": "founder"},
    )
    assert st == 201 and tok_resp.get("token")
    tok = tok_resp["token"]
    auth_hdr = {"Authorization": f"Bearer {tok}"}
    checks += 1

    # Billing checkout & webhook (bad sig + valid HMAC sig)
    st, chk = http_json(
        base_url,
        "POST",
        "/api/billing/checkout",
        {"plan_id": "sterile_pro", "email": "buyer@qa.io"},
    )
    assert st == 201 and chk.get("ok") is True and chk.get("checkout_session_id", "").startswith("cs_live_")
    checks += 1

    wh_bytes = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, wh_bad = http_json(
        base_url,
        "POST",
        "/api/billing/webhook",
        raw_bytes=wh_bytes,
        headers={"X-Stripe-Signature": "deadbeef"},
    )
    assert st == 400 and wh_bad.get("error") == "invalid_webhook_signature"
    checks += 1

    good_sig = hmac.new(b"whsec_dev_neurosterile-hil", wh_bytes, hashlib.sha256).hexdigest()
    st, wh_ok = http_json(
        base_url,
        "POST",
        "/api/billing/webhook",
        raw_bytes=wh_bytes,
        headers={"X-Stripe-Signature": good_sig},
    )
    assert st == 200 and wh_ok.get("received") is True
    checks += 1

    # Unauthorized check
    st, unauth = http_json(base_url, "POST", "/api/sterile/verify", {})
    assert st == 401 and unauth.get("error") == "unauthorized"
    checks += 1

    # Unknown route while authenticated -> 404
    st, nf = http_json(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    assert st == 404 and nf.get("error") == "not_found"
    checks += 1

    # Core verify: passing EtO, passing Gamma, passing solid-state, failing shelf, failing battery
    st, p_eto = http_json(
        base_url,
        "POST",
        "/api/sterile/verify",
        {
            "device_name": "VenoLink Stent-16",
            "method": "EtO_ISO11135",
            "astm_f1980_shelf_life_months": 24,
            "cell_chemistry": "medical_li_ion_lco",
            "target_years": 10,
            "recharges_per_week": 5.0,
        },
        headers=auth_hdr,
    )
    assert st == 200 and p_eto["ok"] is True and p_eto["preclin_ready"] is True
    assert p_eto["sterilization"]["passed"] is True and p_eto["battery_aging"]["passed"] is True
    assert len(p_eto["receipt_sha256"]) == 64
    checks += 1

    st, p_gamma = http_json(
        base_url,
        "POST",
        "/api/sterile/verify",
        {
            "device_name": "Gamma Probe",
            "method": "Gamma_ISO11137",
            "astm_f1980_shelf_life_months": 12,
            "cell_chemistry": "solid_state",
            "target_years": 15,
            "recharges_per_week": 7.0,
        },
        headers=auth_hdr,
    )
    assert st == 200 and p_gamma["preclin_ready"] is True
    checks += 1

    st, f_shelf = http_json(
        base_url,
        "POST",
        "/api/sterile/verify",
        {
            "device_name": "Short Shelf Pack",
            "method": "EtO_ISO11135",
            "astm_f1980_shelf_life_months": 6,
            "cell_chemistry": "medical_li_ion_lco",
            "target_years": 5,
            "recharges_per_week": 2.0,
        },
        headers=auth_hdr,
    )
    assert st == 200 and f_shelf["preclin_ready"] is False and f_shelf["sterilization"]["passed"] is False
    assert any("SHORT_SHELF_LIFE" in v for v in f_shelf["sterilization"]["violations"])
    checks += 1

    st, f_batt = http_json(
        base_url,
        "POST",
        "/api/sterile/verify",
        {
            "device_name": "Heavy Drain Unit",
            "method": "EtO_ISO11135",
            "astm_f1980_shelf_life_months": 24,
            "cell_chemistry": "medical_li_ion_lco",
            "target_years": 15,
            "recharges_per_week": 14.0,
        },
        headers=auth_hdr,
    )
    assert st == 200 and f_batt["preclin_ready"] is False and f_batt["battery_aging"]["passed"] is False
    assert any("BATTERY_EOL_EARLY" in v for v in f_batt["battery_aging"]["violations"])
    checks += 1

    # Enterprise routes: usage, keys, runs history & verify, webhooks, subscription, purge
    st, usage = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    assert st == 200 and usage["ok"] is True
    checks += 1

    st, created_key = http_json(base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=auth_hdr)
    assert st == 201 and created_key["ok"] is True
    api_key_val = created_key["key"]["api_key"]
    key_id = created_key["key"]["key_id"]
    checks += 1

    st, listed_keys = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key_val})
    assert st == 200 and len(listed_keys["keys"]) >= 1
    checks += 1

    st, del_key = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    assert st == 200 and del_key["revoked"] is True
    st, del_missing = http_json(base_url, "DELETE", "/api/keys/nonexistent_key", headers=auth_hdr)
    assert st == 404
    checks += 2

    st, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    assert st == 200 and hist["count"] >= 4
    run_id = hist["runs"][0]["run_id"]
    st, ver = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    assert st == 200 and ver["ok"] is True
    st, ver_404 = http_json(base_url, "GET", "/api/runs/missing_run_id/verify", headers=auth_hdr)
    assert st == 404
    checks += 3

    st, wh_create = http_json(
        base_url,
        "POST",
        "/api/webhooks",
        {"url": "https://hooks.example.test/neurosterile"},
        headers=auth_hdr,
    )
    assert st == 201 and wh_create["ok"] is True
    wid = wh_create["webhook"]["webhook_id"]
    st, wh_list = http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    assert st == 200 and len(wh_list["webhooks"]) >= 1
    st, wh_test = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wid}, headers=auth_hdr)
    assert st == 200 and wh_test["ok"] is True
    st, wh_test_404 = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": "missing_wh"}, headers=auth_hdr)
    assert st == 404
    checks += 4

    st, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    assert st == 200 and sub["ok"] is True
    checks += 1

    # Adversarial payloads (must all return 400 or 413, NEVER 500 or 200)
    raw_bad_payloads = [
        (b"{malformed json", "/api/sterile/verify", auth_hdr, 400),
        (b"[]", "/api/sterile/verify", auth_hdr, 400),
        (b'"just a string"', "/api/sterile/verify", auth_hdr, 400),
        (b"null", "/api/sterile/verify", auth_hdr, 400),
        (b"true", "/api/sterile/verify", auth_hdr, 400),
        (b"12345", "/api/sterile/verify", auth_hdr, 400),
        (b"[]", "/api/auth/token", {}, 400),
        (b"null", "/api/billing/checkout", {}, 400),
        (b'{"astm_f1980_shelf_life_months": NaN}', "/api/sterile/verify", auth_hdr, 400),
        (b'{"astm_f1980_shelf_life_months": Infinity}', "/api/sterile/verify", auth_hdr, 400),
        (b'{"recharges_per_week": -Infinity}', "/api/sterile/verify", auth_hdr, 400),
        (b'{"target_years": NaN}', "/api/sterile/verify", auth_hdr, 400),
    ]
    for raw_b, path, hdr, expected_st in raw_bad_payloads:
        st, resp = http_json(base_url, "POST", path, raw_bytes=raw_b, headers=hdr)
        assert st == expected_st, f"Expected {expected_st} for {raw_b!r} on {path}, got {st}: {resp}"
        checks += 1

    dict_bad_payloads = [
        {"astm_f1980_shelf_life_months": True},
        {"astm_f1980_shelf_life_months": False},
        {"astm_f1980_shelf_life_months": -5},
        {"astm_f1980_shelf_life_months": 0},
        {"astm_f1980_shelf_life_months": 121},
        {"astm_f1980_shelf_life_months": "24"},
        {"astm_f1980_shelf_life_months": None},
        {"target_years": True},
        {"target_years": False},
        {"target_years": -3},
        {"target_years": 0},
        {"target_years": 16},
        {"target_years": 5.5},
        {"target_years": "10"},
        {"target_years": None},
        {"recharges_per_week": True},
        {"recharges_per_week": -2.0},
        {"recharges_per_week": 0.0},
        {"recharges_per_week": 0.4},
        {"recharges_per_week": 14.5},
        {"recharges_per_week": "5"},
        {"recharges_per_week": None},
        {"device_name": ""},
        {"device_name": "   "},
        {"device_name": "A" * 121},
        {"device_name": "Bad\r\nHeader"},
        {"device_name": 12345},
        {"method": "Autoclave_Steam"},
        {"method": ""},
        {"method": None},
        {"cell_chemistry": "lead_acid"},
        {"cell_chemistry": None},
    ]
    for bad in dict_bad_payloads:
        st, resp = http_json(base_url, "POST", "/api/sterile/verify", bad, headers=auth_hdr)
        assert st == 400 and resp.get("ok") is False, f"Expected 400 for {bad!r}, got {st}: {resp}"
        checks += 1

    # Oversized payload -> 413
    oversized = b'{"device_name":"' + (b"x" * (ns_server.MAX_REQUEST_BODY_BYTES + 100)) + b'"}'
    st, resp = http_json(base_url, "POST", "/api/sterile/verify", raw_bytes=oversized, headers=auth_hdr)
    assert st == 413 and resp.get("error") == "payload_too_large"
    checks += 1

    # Header injection filename sanitizer unit check
    sanitized = ns_server._sanitize_filename('report\r\nX-Evil: 1"../../etc/passwd.pdf')
    assert "\r" not in sanitized and "\n" not in sanitized and '"' not in sanitized and "/" not in sanitized
    checks += 1

    # Tenant purge
    st, purge = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    assert st == 200 and purge["ok"] is True
    checks += 1

    return checks


# ============================================================================
# 2. PROPERTY-BASED FUZZING (75 DETERMINISTIC SEEDED CASES)
# ============================================================================
def run_property_based_fuzzing(base_url: str, n_cases: int = 75) -> int:
    rng = random.Random(20261224)
    st, tok_resp = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "t_fuzz_qa", "actor": "fuzzer@qa.io", "role": "founder"},
    )
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    valid_methods = ["EtO_ISO11135", "Gamma_ISO11137"]
    valid_chems = ["medical_li_ion_lco", "solid_state"]
    adversarial_scalars: List[Any] = [True, False, None, -10, 0, 999, "bad", [], {}]

    for i in range(n_cases):
        if i % 3 == 0:
            # Adversarial / out-of-range / type-confused payload -> must return 400, never 500 or 200
            payload: Dict[str, Any] = {
                "device_name": f"FuzzDev-{i}",
                "method": rng.choice(valid_methods),
                "astm_f1980_shelf_life_months": rng.randint(1, 120),
                "cell_chemistry": rng.choice(valid_chems),
                "target_years": rng.randint(1, 15),
                "recharges_per_week": round(rng.uniform(0.5, 14.0), 2),
            }
            corrupt_field = rng.choice(list(payload.keys()))
            if corrupt_field == "device_name":
                payload[corrupt_field] = rng.choice(["", "   ", "X" * 200, "bad\nname", 42, None])
            elif corrupt_field == "method":
                payload[corrupt_field] = rng.choice(["Steam", "", None, 123])
            elif corrupt_field == "cell_chemistry":
                payload[corrupt_field] = rng.choice(["alkaline", "", None, True])
            else:
                payload[corrupt_field] = rng.choice(adversarial_scalars)

            st, resp = http_json(base_url, "POST", "/api/sterile/verify", payload, headers=auth_hdr)
            assert st == 400, f"Fuzz adversarial case {i} expected 400, got {st}: {payload} -> {resp}"
            assert st != 500
        else:
            # Valid domain payload -> must return 200 and satisfy all fail-closed & bounded invariants
            shelf_mo = round(rng.uniform(1.0, 120.0), 2)
            yrs = rng.randint(1, 15)
            rpw = round(rng.uniform(0.5, 14.0), 2)
            payload = {
                "device_name": f"Implant-{i}",
                "method": rng.choice(valid_methods),
                "astm_f1980_shelf_life_months": shelf_mo,
                "cell_chemistry": rng.choice(valid_chems),
                "target_years": yrs,
                "recharges_per_week": rpw,
            }
            st, resp = http_json(base_url, "POST", "/api/sterile/verify", payload, headers=auth_hdr)
            assert st == 200, f"Fuzz valid case {i} expected 200, got {st}: {payload} -> {resp}"
            sterile = resp["sterilization"]
            batt = resp["battery_aging"]

            end_soh = float(batt["end_soh_pct"])
            delta_t = float(batt["charge_delta_t_c"])
            swelling = float(batt["estimated_swelling_pct"])

            # Bounded finite outputs
            assert math.isfinite(end_soh) and 40.0 <= end_soh <= 100.0
            assert math.isfinite(delta_t) and 0.0 < delta_t <= 10.0
            assert math.isfinite(swelling) and 0.0 <= swelling <= 50.0
            assert len(batt["yearly_soh_curve"]) == yrs + 1

            # Fail-closed gate invariants
            if shelf_mo < 12.0:
                assert sterile["passed"] is False and resp["preclin_ready"] is False
            if end_soh < 78.0 or delta_t > 2.0 or swelling > 8.0:
                assert batt["passed"] is False and resp["preclin_ready"] is False
            assert resp["preclin_ready"] is (bool(sterile["passed"]) and bool(batt["passed"]))

    return n_cases


# ============================================================================
# 3. MUTATION TESTING (6 TARGETED MUTANTS, 100.0% KILL SCORE)
# ============================================================================
def _mutation_oracle() -> None:
    """Oracle assertions against ns_server.evaluate_sterile_battery."""
    # 1. Passing baseline (24 mo, 10 yr, 5 rpw -> end_soh=83.7%, swelling=4.56%)
    res_pass = ns_server.evaluate_sterile_battery({
        "device_name": "OraclePass",
        "method": "EtO_ISO11135",
        "astm_f1980_shelf_life_months": 24.0,
        "cell_chemistry": "medical_li_ion_lco",
        "target_years": 10,
        "recharges_per_week": 5.0,
    })
    assert res_pass["preclin_ready"] is True

    # 2. One clock fails (shelf life 6 mo < 12 mo), battery passes -> MUST NOT fail open
    res_one_fail = ns_server.evaluate_sterile_battery({
        "device_name": "OracleOneFail",
        "method": "EtO_ISO11135",
        "astm_f1980_shelf_life_months": 6.0,
        "cell_chemistry": "medical_li_ion_lco",
        "target_years": 5,
        "recharges_per_week": 2.0,
    })
    assert res_one_fail["preclin_ready"] is False

    # 3. NaN input MUST raise ValueError
    try:
        ns_server.evaluate_sterile_battery({"astm_f1980_shelf_life_months": float("nan")})
        raise AssertionError("NaN was not rejected")
    except ValueError:
        pass

    # 4. Boolean input MUST raise ValueError
    try:
        ns_server.evaluate_sterile_battery({"target_years": True})
        raise AssertionError("Boolean target_years was not rejected")
    except ValueError:
        pass

    # 5. Negative recharges_per_week MUST raise ValueError
    try:
        ns_server.evaluate_sterile_battery({"recharges_per_week": -5.0})
        raise AssertionError("Negative recharges_per_week was not rejected")
    except ValueError:
        pass


def run_mutation_testing() -> Tuple[int, int]:
    # Verify unmutated oracle passes first
    _mutation_oracle()

    killed = 0
    total = 6

    # Mutant 1: Gate negation / OR instead of AND (fail-open when only one clock passes)
    orig_eval = ns_server.evaluate_sterile_battery
    try:
        def _m1(body: Dict[str, Any]) -> Dict[str, Any]:
            r = orig_eval(body)
            r["preclin_ready"] = bool(r["sterilization"]["passed"] or r["battery_aging"]["passed"])
            return r
        ns_server.evaluate_sterile_battery = _m1
        try:
            _mutation_oracle()
        except AssertionError:
            killed += 1
    finally:
        ns_server.evaluate_sterile_battery = orig_eval

    # Mutant 2: Shelf-life threshold shift (12.0 -> 30.0)
    orig_shelf = ns_server.SHELF_LIFE_MIN_PASS_MONTHS
    try:
        ns_server.SHELF_LIFE_MIN_PASS_MONTHS = 30.0
        try:
            _mutation_oracle()
        except AssertionError:
            killed += 1
    finally:
        ns_server.SHELF_LIFE_MIN_PASS_MONTHS = orig_shelf

    # Mutant 3: Battery SoH threshold shift (78.0 -> 90.0)
    orig_soh = ns_server.BATTERY_MIN_SOH_PCT
    try:
        ns_server.BATTERY_MIN_SOH_PCT = 90.0
        try:
            _mutation_oracle()
        except AssertionError:
            killed += 1
    finally:
        ns_server.BATTERY_MIN_SOH_PCT = orig_soh

    # Mutant 4: Skip NaN/Inf finite check
    orig_pff = ns_server._parse_finite_float
    try:
        def _m4(val: Any, field: str, min_val: float, max_val: float) -> float:
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                raise ValueError(f"invalid_{field}")
            f = float(val)
            if f < min_val or f > max_val:
                raise ValueError(f"{field}_out_of_range")
            return f
        ns_server._parse_finite_float = _m4
        try:
            _mutation_oracle()
        except AssertionError:
            killed += 1
    finally:
        ns_server._parse_finite_float = orig_pff

    # Mutant 5: Accept booleans in strict int parser
    orig_psi = ns_server._parse_strict_int
    try:
        def _m5(val: Any, field: str, min_val: int, max_val: int) -> int:
            if not isinstance(val, (int, float)):
                raise ValueError(f"invalid_{field}")
            iv = int(val)
            if iv < min_val or iv > max_val:
                raise ValueError(f"{field}_out_of_range")
            return iv
        ns_server._parse_strict_int = _m5
        try:
            _mutation_oracle()
        except AssertionError:
            killed += 1
    finally:
        ns_server._parse_strict_int = orig_psi

    # Mutant 6: Allow negative recharges_per_week
    orig_min_rpw = ns_server.MIN_RECHARGES_PER_WEEK
    try:
        ns_server.MIN_RECHARGES_PER_WEEK = -10.0
        try:
            _mutation_oracle()
        except AssertionError:
            killed += 1
    finally:
        ns_server.MIN_RECHARGES_PER_WEEK = orig_min_rpw

    assert killed == total, f"Mutation kill score {killed}/{total} < 100%"
    return killed, total


# ============================================================================
# 4. LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS, 20 WORKERS)
# ============================================================================
def run_load_testing(base_url: str, n_requests: int = 60, max_workers: int = 20) -> Dict[str, float]:
    st, tok_resp = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "t_load_qa", "actor": "load@qa.io", "role": "founder"},
    )
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    def _one(idx: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        payload = {
            "device_name": f"LoadDevice-{idx}",
            "method": "EtO_ISO11135" if idx % 2 == 0 else "Gamma_ISO11137",
            "astm_f1980_shelf_life_months": 24,
            "cell_chemistry": "medical_li_ion_lco" if idx % 2 == 0 else "solid_state",
            "target_years": 10,
            "recharges_per_week": 5.0,
        }
        code, data = http_json(base_url, "POST", "/api/sterile/verify", payload, headers=auth_hdr)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        if code != 200 or not data.get("ok"):
            return code, dt_ms
        return 200, dt_ms

    t_start = time.perf_counter()
    results: List[Tuple[int, float]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(_one, i) for i in range(n_requests)]
        for f in concurrent.futures.as_completed(futs):
            results.append(f.result())
    wall_s = max(1e-6, time.perf_counter() - t_start)

    errors = sum(1 for code, _ in results if code != 200)
    latencies = sorted(ms for _, ms in results)
    p50 = statistics.median(latencies)
    p95 = latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)]
    rps = n_requests / wall_s
    assert errors == 0, f"Load test had {errors}/{n_requests} errors"
    return {"requests": float(n_requests), "errors": float(errors), "p50_ms": p50, "p95_ms": p95, "rps": rps}


# ============================================================================
# 5 & 6. FRONTEND E2E + UX/HCI & ACCESSIBILITY AUDIT (PLAYWRIGHT)
# ============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]
    summary: Dict[str, Any] = {}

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
                page.wait_for_function("() => document.querySelector('#result')?.textContent?.includes('Ready')")

                # Stub window.print so print button can be verified without blocking
                page.evaluate("() => { window.__printCalls = 0; window.print = () => { window.__printCalls += 1; }; }")

                # Check initial horizontal overflow
                overflow_init = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_init <= 2, f"[{label}] initial horizontal overflow: {overflow_init}px"

                # House Design Style & zero self-referential meta-copy
                style_check = page.evaluate("""() => {
                    const cs = getComputedStyle(document.documentElement);
                    const text = document.body.innerText.toLowerCase();
                    return {
                        paper: cs.getPropertyValue('--paper').trim(),
                        card: cs.getPropertyValue('--card').trim(),
                        espresso: cs.getPropertyValue('--espresso').trim(),
                        ink: cs.getPropertyValue('--ink').trim(),
                        rust: cs.getPropertyValue('--rust').trim(),
                        badCopy: ['in plain english', 'zero background', 'no jargon', 'no cliches'].filter(p => text.includes(p))
                    };
                }""")
                assert style_check["paper"].lower() == "#f4ede1", style_check
                assert style_check["card"].lower() == "#fbf8f2", style_check
                assert style_check["espresso"].lower() == "#2a1f19", style_check
                assert style_check["ink"].lower() == "#211a16", style_check
                assert style_check["rust"].lower() == "#9b4019", style_check
                assert len(style_check["badCopy"]) == 0, f"Forbidden meta-copy found: {style_check['badCopy']}"

                # Landmarks & heading hierarchy
                a11y_init = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const hs = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(e => Number(e.tagName[1]));
                    const h1Count = hs.filter(x => x === 1).length;
                    let skipped = false;
                    for (let i = 1; i < hs.length; i++) {
                        if (hs[i] > hs[i - 1] + 1) skipped = true;
                    }
                    const svgsMissingAria = Array.from(document.querySelectorAll('svg')).filter(s => !(s.getAttribute('aria-label') || '').trim()).length;
                    return { mains, h1Count, skipped, svgsMissingAria };
                }""")
                assert a11y_init["mains"] == 1, a11y_init
                assert a11y_init["h1Count"] == 1 and not a11y_init["skipped"], a11y_init
                assert a11y_init["svgsMissingAria"] == 0, a11y_init

                # Tap target height >= 36px on primary controls
                tap_heights = page.evaluate("""() => {
                    const ids = ['runBtn', 'resetBtn', 'failPresetBtn', 'themeBtn', 'printBtn'];
                    return ids.map(id => {
                        const r = document.getElementById(id).getBoundingClientRect();
                        return { id, h: Math.round(r.height) };
                    });
                }""")
                for item in tap_heights:
                    assert item["h"] >= 36, f"[{label}] tap target too small: {item}"

                # Keyboard Tab focusability
                focused_ids: List[str] = []
                for _ in range(10):
                    page.keyboard.press("Tab")
                    fid = page.evaluate("() => document.activeElement?.id || document.activeElement?.tagName")
                    focused_ids.append(fid)
                assert len(set(focused_ids)) >= 5, f"[{label}] Tab focus did not advance: {focused_ids}"

                # Workflow 1: Run passing default example
                page.click("#runBtn")
                page.wait_for_selector(".verdict:not(.hold)")
                page.wait_for_selector("svg.tl")

                # Verify timeline SVG aria-label & interactive slider + jump buttons
                tl_aria = page.get_attribute("svg.tl", "aria-label")
                assert tl_aria and len(tl_aria.strip()) > 5
                page.click("#tlEnd")
                say_end = page.text_content("#tlSay") or ""
                assert "Year 10" in say_end, say_end
                page.click("#tlShelf")
                say_shelf = page.text_content("#tlSay") or ""
                assert "Month 24" in say_shelf, say_shelf
                page.locator("#tlRange").fill("0")
                page.locator("#tlRange").dispatch_event("input")
                assert "Month 0" in (page.text_content("#tlSay") or "")

                # Check overflow after rendering results & expanding details
                page.click("details summary")
                overflow_pass = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_pass <= 2, f"[{label}] overflow after passing run: {overflow_pass}px"

                # Workflow 2: Failing preset + run + tlCross button
                page.click("#failPresetBtn")
                page.click("#runBtn")
                page.wait_for_selector(".verdict.hold")
                page.wait_for_selector("#tlCross")
                page.click("#tlCross")
                assert "under the 78% line" in (page.text_content("#tlSay") or "")
                overflow_fail = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_fail <= 2, f"[{label}] overflow after failing run: {overflow_fail}px"

                # Workflow 3: Validation error handling
                page.fill("#dev", "")
                page.fill("#sh", "0")
                page.click("#runBtn")
                assert page.get_attribute("#dev", "aria-invalid") == "true"
                assert page.get_attribute("#sh", "aria-invalid") == "true"
                assert "Enter a device name" in (page.text_content("#devErr") or "")

                # Workflow 4: Reset example
                page.click("#resetBtn")
                assert page.input_value("#sh") == "24"
                assert page.get_attribute("#c-shelf", "data-state") == "notrun"

                # Workflow 5: Theme toggle & Print control
                before_theme = page.get_attribute("html", "data-theme")
                page.click("#themeBtn")
                after_theme = page.get_attribute("html", "data-theme")
                assert after_theme != before_theme
                page.click("#themeBtn")
                assert page.get_attribute("html", "data-theme") == before_theme

                page.click("#printBtn")
                assert page.evaluate("() => window.__printCalls") == 1

                assert len(console_errors) == 0, f"[{label}] console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{label}] page errors: {page_errors}"

                summary[label] = {
                    "viewport": f"{vw}x{vh}",
                    "overflow_px": max(0, overflow_init, overflow_pass, overflow_fail),
                    "min_tap_px": min(x["h"] for x in tap_heights),
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "a11y_pass": True,
                }
                context.close()
        finally:
            browser.close()

    return summary


def main() -> int:
    print("=== NeuroSterile & Battery Verification Bench (neurosterile-hil) 6-Dimension QA Suite ===")
    with EphemeralServer() as srv:
        api_checks = run_backend_api_tests(srv.base_url)
        print(f"[1/6] Backend API & Contract Tests: PASS ({api_checks} checks, 0 HTTP 500s)")

        fuzz_cases = run_property_based_fuzzing(srv.base_url, n_cases=75)
        print(f"[2/6] Property-Based Fuzzing: PASS ({fuzz_cases} seeded cases, 0 HTTP 500s, fail-closed verified)")

        killed, total = run_mutation_testing()
        kill_pct = 100.0 * killed / total
        print(f"[3/6] Mutation Testing: PASS ({killed}/{total} mutants killed = {kill_pct:.1f}%)")

        load_metrics = run_load_testing(srv.base_url, n_requests=60, max_workers=20)
        print(
            f"[4/6] Load & Concurrency Testing: PASS (60 reqs / 20 workers, "
            f"0% errors, p50={load_metrics['p50_ms']:.1f}ms, p95={load_metrics['p95_ms']:.1f}ms, "
            f"throughput={load_metrics['rps']:.1f} req/s)"
        )

        ui_summary = run_playwright_e2e_and_hci(srv.base_url)
        print(
            f"[5/6] Frontend E2E (Playwright): PASS "
            f"(desktop console/page errs={ui_summary['desktop']['console_errors']}/{ui_summary['desktop']['page_errors']}, "
            f"mobile console/page errs={ui_summary['mobile']['console_errors']}/{ui_summary['mobile']['page_errors']})"
        )
        print(
            f"[6/6] UX / HCI & Accessibility Audit: PASS "
            f"(desktop overflow={ui_summary['desktop']['overflow_px']}px, min_tap={ui_summary['desktop']['min_tap_px']}px; "
            f"mobile overflow={ui_summary['mobile']['overflow_px']}px, min_tap={ui_summary['mobile']['min_tap_px']}px)"
        )
    print("=== ALL 6 DIMENSIONS PASSED (100%) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
