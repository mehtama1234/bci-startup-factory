"""Complete 6-Dimension QA Verification Suite for Product #36: neurotwin-arena.

Dimensions:
  1. Backend API & Contract Tests (all GET/POST/DELETE routes + adversarial payloads)
  2. Property-Based Fuzzing (75 deterministic seeded cases, fail-closed invariants)
  3. Mutation Testing (6 targeted mutants, 100.0% kill score required)
  4. Load & Concurrency Testing (60 concurrent requests, 20 workers, 0% errors)
  5. Frontend E2E Testing (Playwright Desktop 1440x900 + Mobile 390x844)
  6. UX / HCI & Accessibility Audit (0px overflow, landmarks, headings, ARIA, tap targets, House Design Style)

Run directly:
    python tests/products/test_neurotwin-arena_full_suite.py
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import hmac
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
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

import importlib.util

_SERVER_PATH = FACTORY_ROOT / "products" / "neurotwin-arena" / "server.py"
_SPEC = importlib.util.spec_from_file_location("neurotwin_arena_server", str(_SERVER_PATH))
assert _SPEC and _SPEC.loader
nt_server = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(nt_server)

_HTML_PATH = FACTORY_ROOT / "products" / "neurotwin-arena" / "index.html"

# Proxy-free opener so local proxies never hijack 127.0.0.1 loopback traffic
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 15.0,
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
        with _OPENER.open(req, timeout=timeout) as resp:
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
        parsed = json.loads(raw.decode("utf-8"))
    except Exception:
        parsed = {"_raw": raw.decode("utf-8", errors="replace")}
    return st, parsed


class EphemeralServer:
    def __init__(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory(prefix="neurotwin_arena_qa_")
        self.srv = nt_server.build_server(host="127.0.0.1", port=0, data_dir=Path(self._tmpdir.name))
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


# =============================================================================
# DIMENSION 1: BACKEND API & CONTRACT TESTS
# =============================================================================
def run_backend_api_tests(base_url: str, srv: Any) -> Dict[str, Any]:
    checks = 0

    def chk(cond: bool, msg: str) -> None:
        nonlocal checks
        if not cond:
            raise AssertionError(f"[Backend API] FAIL: {msg}")
        checks += 1

    # Socket backlog check
    chk(getattr(srv, "request_queue_size", 0) >= 128, f"request_queue_size={getattr(srv, 'request_queue_size', 0)} < 128")

    # Public HTML & health & pricing & OPTIONS
    st, hdrs, raw = http_req(base_url, "GET", "/")
    chk(st == 200 and b"NeuroTwin" in raw, f"GET / failed: {st}")
    chk("X-Request-Id" in hdrs or "x-request-id" in {k.lower() for k in hdrs}, "Missing X-Request-Id header")

    st, _, raw = http_req(base_url, "GET", "/app")
    chk(st == 200 and b"NeuroTwin" in raw, f"GET /app failed: {st}")

    st, data = http_json(base_url, "GET", "/api/healthz")
    chk(st == 200 and data.get("status") == "ok" and data.get("product") == "neurotwin-arena", f"GET /api/healthz: {st} {data}")

    st, data = http_json(base_url, "GET", "/api/pricing")
    chk(st == 200 and data.get("ok") is True and len(data.get("tiers", [])) == 2, f"GET /api/pricing: {st} {data}")

    st, _, _ = http_req(base_url, "OPTIONS", "/api/twin/simulate")
    chk(st == 204, f"OPTIONS /api/twin/simulate: {st}")

    # Auth: register, duplicate register, login, bad login, token
    st, reg = http_json(base_url, "POST", "/api/auth/register", {"email": "qa@neurotwin.io", "password": "StrongPassword!123"})
    chk(st == 201 and reg.get("ok") is True and bool(reg.get("token")), f"POST /api/auth/register: {st} {reg}")

    st, dup = http_json(base_url, "POST", "/api/auth/register", {"email": "qa@neurotwin.io", "password": "StrongPassword!123"})
    chk(st == 409 and dup.get("ok") is False, f"Duplicate register should be 409: {st} {dup}")

    st, bad_reg = http_json(base_url, "POST", "/api/auth/register", {"email": "not-an-email", "password": "123"})
    chk(st == 400 and bad_reg.get("ok") is False, f"Invalid register should be 400: {st} {bad_reg}")

    st, login = http_json(base_url, "POST", "/api/auth/login", {"email": "qa@neurotwin.io", "password": "StrongPassword!123"})
    chk(st == 200 and login.get("ok") is True and bool(login.get("token")), f"POST /api/auth/login: {st} {login}")

    st, bad_login = http_json(base_url, "POST", "/api/auth/login", {"email": "qa@neurotwin.io", "password": "WrongPassword"})
    chk(st == 401 and bad_login.get("ok") is False, f"Bad login should be 401: {st} {bad_login}")

    st, tok_resp = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "qa_tenant", "actor": "qa@neurotwin.io", "role": "founder"})
    chk(st == 201 and tok_resp.get("ok") is True and bool(tok_resp.get("token")), f"POST /api/auth/token: {st} {tok_resp}")
    jwt_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    # Billing checkout & webhook
    st, chk_out = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "twin_pro", "email": "buyer@neurotwin.io"})
    chk(st == 201 and chk_out.get("ok") is True and str(chk_out.get("checkout_session_id", "")).startswith("cs_live_"), f"POST /api/billing/checkout: {st} {chk_out}")

    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, bad_wh = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad_sig"})
    chk(st == 400 and bad_wh.get("error") == "invalid_webhook_signature", f"Bad webhook sig: {st} {bad_wh}")

    secret = "whsec_dev_neurotwin-arena"
    good_sig = hmac.new(secret.encode("utf-8"), wh_payload, hashlib.sha256).hexdigest()
    st, good_wh = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": good_sig})
    chk(st == 200 and good_wh.get("received") is True, f"Valid webhook sig: {st} {good_wh}")

    # Unauthorized checks
    for m, p in [("POST", "/api/twin/simulate"), ("GET", "/api/usage"), ("GET", "/api/keys"), ("GET", "/api/runs/history")]:
        st, _ = http_json(base_url, m, p, body={} if m == "POST" else None)
        chk(st == 401, f"Unauthenticated {m} {p} should be 401, got {st}")

    # Core domain route: all 7 modalities + default payload
    st, default_sim = http_json(base_url, "POST", "/api/twin/simulate", {}, headers=jwt_hdr)
    chk(st == 200 and default_sim.get("ok") is True and "digital_twin" in default_sim, f"Default sim failed: {st} {default_sim}")
    run_id = default_sim.get("run_id")
    chk(bool(run_id) and len(str(default_sim.get("receipt_sha256", ""))) == 64, "Missing run_id or sha256 receipt")

    for mod in sorted(nt_server.VALID_MODALITIES):
        st, res = http_json(
            base_url,
            "POST",
            "/api/twin/simulate",
            {"modality": mod, "cohort_size": 40, "follow_up_months": 12},
            headers=jwt_hdr,
        )
        chk(st == 200 and res.get("ok") is True, f"Modality {mod} failed: {st} {res}")

    # Failing / warning scenario: SAE burst + intracortical + 36 months
    st, burst_res = http_json(
        base_url,
        "POST",
        "/api/twin/simulate",
        {
            "modality": "intracortical",
            "cohort_size": 80,
            "follow_up_months": 36,
            "glial_rate_multiplier": 2.5,
            "pccp_auto_recalibration": False,
            "inject_sae_burst": True,
        },
        headers=jwt_hdr,
    )
    chk(st == 200 and burst_res.get("ok") is True, f"Burst sim failed: {st} {burst_res}")
    chk(burst_res["safety_gate_passed"] is False, f"Burst sim should fail safety_gate_passed: {burst_res}")
    chk(burst_res["digital_twin"]["verdict"] != "COHORT_TWIN_STABLE", f"Burst sim should not be STABLE: {burst_res}")

    # Enterprise routes: usage, keys (X-API-Key & Bearer nf_live_), runs history & verify, webhooks, subscription, 404, purge
    st, usage = http_json(base_url, "GET", "/api/usage", headers=jwt_hdr)
    chk(st == 200 and usage.get("ok") is True, f"GET /api/usage: {st}")

    st, key_resp = http_json(base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=jwt_hdr)
    chk(st == 201 and key_resp.get("ok") is True, f"POST /api/keys: {st}")
    api_key = key_resp["key"]["api_key"]
    key_id = key_resp["key"]["key_id"]

    st, keys_list = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key})
    chk(st == 200 and len(keys_list.get("keys", [])) >= 1, f"GET /api/keys via X-API-Key: {st}")

    st, hist = http_json(base_url, "GET", "/api/runs/history", headers={"Authorization": f"Bearer {api_key}"})
    chk(st == 200 and hist.get("count", 0) >= 8, f"GET /api/runs/history via Bearer nf_live_: {st}")

    st, ver = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=jwt_hdr)
    chk(st == 200 and ver.get("ok") is True and ver.get("integrity_valid") is True, f"GET /api/runs/{run_id}/verify: {st} {ver}")

    st, ver_404 = http_json(base_url, "GET", "/api/runs/nonexistent_run/verify", headers=jwt_hdr)
    chk(st == 404, f"Missing run verify should be 404: {st}")

    st, wh_create = http_json(base_url, "POST", "/api/webhooks", {"url": "https://example.com/hook"}, headers=jwt_hdr)
    chk(st == 201 and wh_create.get("ok") is True, f"POST /api/webhooks: {st} {wh_create}")
    wid = wh_create["webhook"]["webhook_id"]

    st, wh_list = http_json(base_url, "GET", "/api/webhooks", headers=jwt_hdr)
    chk(st == 200 and len(wh_list.get("webhooks", [])) >= 1, f"GET /api/webhooks: {st}")

    st, wh_test = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wid}, headers=jwt_hdr)
    chk(st == 200 and wh_test.get("ok") is True, f"POST /api/webhooks/test: {st}")

    st, wh_test_404 = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": "wh_missing"}, headers=jwt_hdr)
    chk(st == 404, f"Missing webhook test should be 404: {st}")

    st, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=jwt_hdr)
    chk(st == 200 and sub.get("ok") is True, f"GET /api/billing/subscription: {st}")

    st, del_key = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=jwt_hdr)
    chk(st == 200 and del_key.get("revoked") is True, f"DELETE /api/keys: {st}")

    st, del_key_404 = http_json(base_url, "DELETE", "/api/keys/nonexistent", headers=jwt_hdr)
    chk(st == 404, f"DELETE missing key should be 404: {st}")

    st, nf = http_json(base_url, "GET", "/api/does-not-exist", headers=jwt_hdr)
    chk(st == 404, f"Unknown route should be 404: {st}")

    # Adversarial payloads (must all return 400 or 413, NEVER 500)
    non_dict_raws = [b"[]", b'"str"', b"null", b"true", b"123", b"{bad_json", b"\xff\xfe\xfd"]
    for raw_b in non_dict_raws:
        for ep in ["/api/twin/simulate", "/api/auth/token", "/api/billing/checkout"]:
            st, _ = http_json(base_url, "POST", ep, raw_bytes=raw_b, headers=jwt_hdr)
            chk(st == 400, f"Adversarial raw {raw_b!r} on {ep} expected 400, got {st}")

    non_finite_raws = [
        b'{"cohort_size": NaN}',
        b'{"cohort_size": Infinity}',
        b'{"cohort_size": -Infinity}',
        b'{"glial_rate_multiplier": NaN}',
        b'{"follow_up_months": Infinity}',
    ]
    for raw_b in non_finite_raws:
        st, _ = http_json(base_url, "POST", "/api/twin/simulate", raw_bytes=raw_b, headers=jwt_hdr)
        chk(st == 400, f"Non-finite JSON {raw_b!r} expected 400, got {st}")

    bad_payloads = [
        {"cohort_size": True},
        {"cohort_size": False},
        {"cohort_size": -10},
        {"cohort_size": 0},
        {"cohort_size": 4},
        {"cohort_size": 201},
        {"cohort_size": 40.5},
        {"cohort_size": "40"},
        {"cohort_size": None},
        {"follow_up_months": True},
        {"follow_up_months": False},
        {"follow_up_months": -5},
        {"follow_up_months": 5},
        {"follow_up_months": 37},
        {"follow_up_months": 12.5},
        {"follow_up_months": None},
        {"modality": ""},
        {"modality": "unknown_device"},
        {"modality": "x" * 200},
        {"modality": 123},
        {"modality": True},
        {"modality": None},
        {"glial_rate_multiplier": True},
        {"glial_rate_multiplier": -1.0},
        {"glial_rate_multiplier": 0.29},
        {"glial_rate_multiplier": 3.01},
        {"pccp_auto_recalibration": "true"},
        {"pccp_auto_recalibration": 1},
        {"inject_sae_burst": "yes"},
        {"inject_sae_burst": 0},
        {"seed": -1},
        {"seed": True},
        {"seed": 1.5},
    ]
    for payload in bad_payloads:
        st, resp = http_json(base_url, "POST", "/api/twin/simulate", payload, headers=jwt_hdr)
        chk(st == 400 and resp.get("ok") is False, f"Bad payload {payload!r} expected 400, got {st} {resp}")

    # Oversized payload (> 1 MiB -> 413)
    big_raw = b'{"modality":"ecog","pad":"' + (b"a" * (nt_server.MAX_BODY_BYTES + 128)) + b'"}'
    st, _ = http_json(base_url, "POST", "/api/twin/simulate", raw_bytes=big_raw, headers=jwt_hdr)
    chk(st == 413, f"Oversized payload expected 413, got {st}")

    # Header injection filename sanitizer check
    sanitized = nt_server._sanitize_header_filename('report.csv"\r\nX-Injected: evil/..\\;bad')
    chk(all(ch not in sanitized for ch in ['\r', '\n', '"', ';', '/', '\\']), f"Header injection not sanitized: {sanitized!r}")

    # Purge tenant data
    st, purge = http_json(base_url, "DELETE", "/api/tenant/purge", headers=jwt_hdr)
    chk(st == 200 and purge.get("ok") is True, f"DELETE /api/tenant/purge: {st}")

    return {"checks_passed": checks}


# =============================================================================
# DIMENSION 2: PROPERTY-BASED FUZZING (75 DETERMINISTIC SEEDED CASES)
# =============================================================================
def run_property_based_fuzzing(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260401)
    st, tok_resp = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "fuzz_tenant", "actor": "fuzz@neurotwin.io", "role": "founder"})
    assert st == 201
    hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    modalities = sorted(nt_server.VALID_MODALITIES)
    total_cases = 75
    valid_cases = 0
    invalid_cases = 0
    server_500s = 0

    for i in range(total_cases):
        if i % 3 != 0:
            # 50 valid randomized domain inputs
            mod = rng.choice(modalities)
            cohort = rng.randint(nt_server.COHORT_MIN, nt_server.COHORT_MAX)
            months = rng.randint(nt_server.MONTHS_MIN, nt_server.MONTHS_MAX)
            glial = round(rng.uniform(nt_server.GLIAL_MIN, nt_server.GLIAL_MAX), 3)
            pccp = rng.choice([True, False])
            burst = rng.choice([True, False])
            seed = rng.randint(0, 100000)
            payload = {
                "modality": mod,
                "cohort_size": cohort,
                "follow_up_months": months,
                "glial_rate_multiplier": glial,
                "pccp_auto_recalibration": pccp,
                "inject_sae_burst": burst,
                "seed": seed,
            }
            st, resp = http_json(base_url, "POST", "/api/twin/simulate", payload, headers=hdr)
            if st >= 500:
                server_500s += 1
            assert st == 200 and resp.get("ok") is True, f"Valid fuzz case {i} failed: {st} {resp} payload={payload}"
            s = resp["digital_twin"]
            km12 = float(s["km_12m_sae_free_pct"])
            km_end = float(s["km_end_sae_free_pct"])
            snr = float(s["snr_retention_pct"])
            imp = float(s["end_mean_impedance_kohm"])
            eff = float(s["end_mean_efficacy"])
            sae_n = int(s["sae_patients"])
            recal = int(s["total_recalibrations"])
            verdict = str(s["verdict"])

            # Bounded finite output invariants
            for name, val in [("km12", km12), ("km_end", km_end), ("snr", snr), ("imp", imp), ("eff", eff)]:
                assert math.isfinite(val), f"Non-finite {name}={val} on case {i}"
            assert 0.0 <= km12 <= 100.0, f"km12 out of [0,100]: {km12}"
            assert 0.0 <= km_end <= 100.0, f"km_end out of [0,100]: {km_end}"
            assert 0.0 <= snr <= 100.0, f"snr out of [0,100]: {snr}"
            assert 0 <= sae_n <= cohort, f"sae_patients {sae_n} > cohort {cohort}"
            assert imp > 0.0 and recal >= 0, f"imp={imp}, recal={recal}"

            # Fail-closed gate invariants
            if km12 < 80.0:
                assert resp["twin_ready"] is False, f"Fail-open twin_ready when km12={km12}"
            if km12 < 85.0:
                assert verdict == "COHORT_TWIN_SAFETY_CONFLICT", f"Expected SAFETY_CONFLICT when km12={km12}, got {verdict}"
                assert resp["safety_gate_passed"] is False, f"Fail-open safety_gate_passed when km12={km12}"
            if snr < 68.0:
                assert verdict != "COHORT_TWIN_STABLE", f"Fail-open STABLE when snr={snr}"
                assert resp["safety_gate_passed"] is False, f"Fail-open safety_gate_passed when snr={snr}"
            if resp["safety_gate_passed"] is True:
                assert resp["twin_ready"] is True and km12 >= 85.0 and snr >= 68.0 and verdict == "COHORT_TWIN_STABLE"
            valid_cases += 1
        else:
            # 25 invalid / boundary / adversarial randomized inputs
            choice = i % 5
            if choice == 0:
                payload = {"modality": rng.choice(["", "bad", "eeg", 999, False, None]), "cohort_size": 40, "follow_up_months": 12}
            elif choice == 1:
                payload = {"modality": "ecog", "cohort_size": rng.choice([-50, 0, 4, 201, 500, True, False, 12.3, "40"]), "follow_up_months": 12}
            elif choice == 2:
                payload = {"modality": "ecog", "cohort_size": 40, "follow_up_months": rng.choice([-6, 0, 5, 37, 100, True, False, 12.7])}
            elif choice == 3:
                payload = {"modality": "ecog", "cohort_size": 40, "follow_up_months": 12, "glial_rate_multiplier": rng.choice([-1.0, 0.0, 0.1, 3.5, True, "1.0"])}
            else:
                payload = {"modality": "ecog", "cohort_size": 40, "follow_up_months": 12, "inject_sae_burst": rng.choice(["true", 1, None, []])}
            st, resp = http_json(base_url, "POST", "/api/twin/simulate", payload, headers=hdr)
            if st >= 500:
                server_500s += 1
            assert st == 400 and resp.get("ok") is False, f"Invalid fuzz case {i} failed open: {st} {resp} payload={payload}"
            invalid_cases += 1

    assert server_500s == 0, f"Observed {server_500s} HTTP 500s during fuzzing"
    return {
        "total_cases": total_cases,
        "valid_cases": valid_cases,
        "invalid_cases": invalid_cases,
        "server_500s": server_500s,
    }


# =============================================================================
# DIMENSION 3: MUTATION TESTING (6 TARGETED MUTANTS, 100% KILL SCORE)
# =============================================================================
def _gate_and_validation_oracle() -> None:
    """Strict oracle assertions that must pass on unmutated code and fail on every mutant."""
    arena_ok = {"leaderboard": [{"name": "TestChamp"}]}

    # 1. Threshold check: km12=72.0 must fail twin_ready (< 80.0)
    res_low_km = nt_server.evaluate_twin_gate(
        {"km_12m_sae_free_pct": 72.0, "km_end_sae_free_pct": 70.0, "snr_retention_pct": 85.0, "verdict": "COHORT_TWIN_SAFETY_CONFLICT"},
        arena_ok,
    )
    assert res_low_km["twin_ready"] is False, "Unsafe km12=72.0 must fail twin_ready"
    assert res_low_km["safety_gate_passed"] is False, "Unsafe km12=72.0 must fail safety_gate_passed"

    # 2. Safe cohort must pass both gates
    res_safe = nt_server.evaluate_twin_gate(
        {"km_12m_sae_free_pct": 95.0, "km_end_sae_free_pct": 92.0, "snr_retention_pct": 88.0, "verdict": "COHORT_TWIN_STABLE"},
        arena_ok,
    )
    assert res_safe["twin_ready"] is True, "Safe cohort must pass twin_ready"
    assert res_safe["safety_gate_passed"] is True, "Safe cohort must pass safety_gate_passed"

    # 3. NaN in summary must fail closed
    res_nan = nt_server.evaluate_twin_gate(
        {"km_12m_sae_free_pct": float("nan"), "km_end_sae_free_pct": 95.0, "snr_retention_pct": 90.0, "verdict": "COHORT_TWIN_STABLE"},
        arena_ok,
    )
    assert res_nan["twin_ready"] is False and res_nan["safety_gate_passed"] is False, "NaN must fail closed"

    # 4. Boolean cohort_size must be rejected
    st_bool, _ = nt_server.evaluate_twin_simulation({"modality": "ecog", "cohort_size": True, "follow_up_months": 12})
    assert st_bool == 400, f"Bool cohort_size must be 400, got {st_bool}"

    # 5. Negative cohort_size must be rejected
    st_neg, _ = nt_server.evaluate_twin_simulation({"modality": "ecog", "cohort_size": -10, "follow_up_months": 12})
    assert st_neg == 400, f"Negative cohort_size must be 400, got {st_neg}"

    # 6. Unknown modality must be rejected
    st_mod, _ = nt_server.evaluate_twin_simulation({"modality": "rogue_implant", "cohort_size": 40, "follow_up_months": 12})
    assert st_mod == 400, f"Unknown modality must be 400, got {st_mod}"


def run_mutation_tests() -> Dict[str, Any]:
    # Confirm baseline passes
    _gate_and_validation_oracle()

    killed = 0
    details: List[str] = []

    def test_mutant(name: str, apply_fn: Any, restore_fn: Any) -> None:
        nonlocal killed
        apply_fn()
        try:
            _gate_and_validation_oracle()
        except AssertionError:
            killed += 1
            details.append(f"KILLED: {name}")
        else:
            details.append(f"SURVIVED: {name}")
        finally:
            restore_fn()

    # Mutant 1: Threshold relaxation (TWIN_READY_KM12_MIN 80.0 -> 50.0)
    orig_thresh = nt_server.TWIN_READY_KM12_MIN
    test_mutant(
        "M1_threshold_relaxation_80_to_50",
        lambda: setattr(nt_server, "TWIN_READY_KM12_MIN", 50.0),
        lambda: setattr(nt_server, "TWIN_READY_KM12_MIN", orig_thresh),
    )

    # Mutant 2: Gate negation (flip safety_gate_passed)
    orig_gate = nt_server.evaluate_twin_gate

    def _mut_negate_gate(summary: Dict[str, Any], arena: Dict[str, Any]) -> Dict[str, Any]:
        r = orig_gate(summary, arena)
        return {"twin_ready": r["twin_ready"], "safety_gate_passed": not r["safety_gate_passed"]}

    test_mutant(
        "M2_safety_gate_negation",
        lambda: setattr(nt_server, "evaluate_twin_gate", _mut_negate_gate),
        lambda: setattr(nt_server, "evaluate_twin_gate", orig_gate),
    )

    # Mutant 3: NaN bypass in gate (treat NaN as passing)
    def _mut_nan_bypass(summary: Dict[str, Any], arena: Dict[str, Any]) -> Dict[str, Any]:
        km12 = float(summary.get("km_12m_sae_free_pct", 0.0))
        if math.isnan(km12):
            return {"twin_ready": True, "safety_gate_passed": True}
        return orig_gate(summary, arena)

    test_mutant(
        "M3_nan_fail_open_bypass",
        lambda: setattr(nt_server, "evaluate_twin_gate", _mut_nan_bypass),
        lambda: setattr(nt_server, "evaluate_twin_gate", orig_gate),
    )

    # Mutant 4: Boolean-as-int bypass in _parse_strict_int
    orig_parse_int = nt_server._parse_strict_int

    def _mut_bool_int(raw: Any, field: str, lo: int, hi: int) -> int:
        if isinstance(raw, bool):
            return max(lo, int(raw))
        return orig_parse_int(raw, field, lo, hi)

    test_mutant(
        "M4_bool_as_int_bypass",
        lambda: setattr(nt_server, "_parse_strict_int", _mut_bool_int),
        lambda: setattr(nt_server, "_parse_strict_int", orig_parse_int),
    )

    # Mutant 5: Negative/range bypass in _parse_strict_int
    def _mut_neg_int(raw: Any, field: str, lo: int, hi: int) -> int:
        if isinstance(raw, int) and not isinstance(raw, bool) and raw < 0:
            return raw
        return orig_parse_int(raw, field, lo, hi)

    test_mutant(
        "M5_negative_range_bypass",
        lambda: setattr(nt_server, "_parse_strict_int", _mut_neg_int),
        lambda: setattr(nt_server, "_parse_strict_int", orig_parse_int),
    )

    # Mutant 6: Unknown modality fail-open fallback
    orig_parse_mod = nt_server._parse_modality

    def _mut_mod_fallback(raw: Any) -> str:
        if isinstance(raw, str):
            return raw.strip().lower() or "ecog"
        return orig_parse_mod(raw)

    test_mutant(
        "M6_modality_fail_open_fallback",
        lambda: setattr(nt_server, "_parse_modality", _mut_mod_fallback),
        lambda: setattr(nt_server, "_parse_modality", orig_parse_mod),
    )

    total = 6
    kill_pct = round((killed / total) * 100.0, 1)
    assert killed == total, f"Mutation kill score {kill_pct}% < 100.0%: {details}"
    return {"killed": killed, "total": total, "kill_score_pct": kill_pct, "details": details}


# =============================================================================
# DIMENSION 4: LOAD & CONCURRENCY TESTING (60 CONCURRENT, 20 WORKERS)
# =============================================================================
def run_load_tests(base_url: str) -> Dict[str, Any]:
    st, tok_resp = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "load_tenant", "actor": "load@neurotwin.io", "role": "founder"})
    assert st == 201
    hdr = {"Authorization": f"Bearer {tok_resp['token']}"}
    modalities = sorted(nt_server.VALID_MODALITIES)

    def _one_call(idx: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        st_code, data = http_json(
            base_url,
            "POST",
            "/api/twin/simulate",
            {"modality": modalities[idx % len(modalities)], "cohort_size": 40, "follow_up_months": 12},
            headers=hdr,
        )
        dt_ms = (time.perf_counter() - t0) * 1000.0
        ok = st_code == 200 and data.get("ok") is True
        return (200 if ok else st_code), dt_ms

    n_req = 60
    t_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as ex:
        results = list(ex.map(_one_call, range(n_req)))
    total_s = max(time.perf_counter() - t_start, 1e-6)

    errors = sum(1 for code, _ in results if code != 200)
    latencies = sorted(ms for _, ms in results)
    p50 = round(statistics.median(latencies), 2)
    p95 = round(latencies[int(0.95 * (len(latencies) - 1))], 2)
    rps = round(n_req / total_s, 2)

    assert errors == 0, f"Load test had {errors}/{n_req} errors"
    return {"requests": n_req, "workers": 20, "errors": errors, "error_rate_pct": 0.0, "p50_ms": p50, "p95_ms": p95, "req_per_s": rps}


# =============================================================================
# DIMENSIONS 5 & 6: FRONTEND E2E + UX/HCI & ACCESSIBILITY AUDIT (PLAYWRIGHT)
# =============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    # Static source checks for House Design Style & zero self-referential meta-copy
    html_src = _HTML_PATH.read_text(encoding="utf-8")
    html_lower = html_src.lower()
    for token in ["#f4ede1", "#fbf8f2", "#2a1f19", "#211a16", "#9b4019"]:
        assert token in html_lower, f"Missing House Design Style token {token} in index.html"
    assert "repeating-linear-gradient(135deg" in html_lower and "nt-hatch" in html_lower, "Missing diagonal-hatched limit zone"
    for forbidden in ["in plain english", "zero background", "no jargon", "cliches", "clichés"]:
        assert forbidden not in html_lower, f"Forbidden self-referential meta-copy found: {forbidden!r}"

    summary: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for label, vp in [("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})]:
                context = browser.new_context(viewport=vp)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url, wait_until="networkidle")

                # Stub window.print so clicking Print never blocks headless Chromium
                page.evaluate("() => { window.__printCalled = 0; window.print = () => { window.__printCalled += 1; }; }")

                # Check 0px horizontal overflow before interactions
                overflow_before = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_before <= 2, f"[{label}] Initial horizontal overflow: {overflow_before}px"

                # HCI & Accessibility checks
                hci = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => Number(h.tagName[1]));
                    const h1Count = headings.filter(n => n === 1).length;
                    let skipped = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] - headings[i - 1] > 1) skipped = true;
                    }
                    const visibleSvgs = Array.from(document.querySelectorAll('svg')).filter(s => s.getAttribute('aria-hidden') !== 'true');
                    const svgsWithLabel = visibleSvgs.filter(s => !!(s.getAttribute('aria-label') || s.getAttribute('aria-labelledby'))).length;
                    const primaryBtns = Array.from(document.querySelectorAll('button.btn, button.chip')).filter(b => b.offsetParent !== null);
                    const minBtnH = primaryBtns.reduce((acc, b) => Math.min(acc, b.getBoundingClientRect().height), 999);
                    return { mains, h1Count, skipped, totalSvgs: visibleSvgs.length, svgsWithLabel, minBtnH: Math.round(minBtnH * 10) / 10 };
                }""")
                assert hci["mains"] == 1, f"[{label}] Expected 1 <main>, got {hci['mains']}"
                assert hci["h1Count"] == 1, f"[{label}] Expected 1 <h1>, got {hci['h1Count']}"
                assert hci["skipped"] is False, f"[{label}] Skipped heading levels detected"
                assert hci["totalSvgs"] >= 2 and hci["svgsWithLabel"] == hci["totalSvgs"], f"[{label}] SVGs missing ARIA labels: {hci}"
                assert hci["minBtnH"] >= 36, f"[{label}] Primary button tap target < 36px: {hci['minBtnH']}"

                # Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_tag_1 = page.evaluate("() => document.activeElement && document.activeElement.tagName")
                page.keyboard.press("Tab")
                focused_tag_2 = page.evaluate("() => document.activeElement && document.activeElement.tagName")
                assert focused_tag_1 in ("A", "BUTTON", "INPUT", "SELECT") and focused_tag_2 in ("A", "BUTTON", "INPUT", "SELECT"), (
                    f"[{label}] Keyboard Tab focus failed: {focused_tag_1}, {focused_tag_2}"
                )

                # Workflow 1: Run default safe preset (ECoG, 40, 12)
                page.click("#run-btn")
                page.wait_for_selector("#result .verdict", timeout=10000)
                verdict_1 = page.inner_text("#result .verdict")
                assert "ECoG" in verdict_1 and "40 made-up patients" in verdict_1, f"[{label}] Unexpected verdict: {verdict_1}"
                assert page.inner_text("#cRunsFig").strip() == "1", f"[{label}] Expected 1 run"
                assert page.locator("#map .m-tok").count() == 1, f"[{label}] Expected 1 map token"

                # Workflow 2: Validation error handling (invalid cohort_size=3)
                page.fill("#cohort", "3")
                page.click("#run-btn")
                assert page.get_attribute("#cohort", "aria-invalid") == "true", f"[{label}] Expected aria-invalid=true"
                assert "5 to 200" in page.inner_text("#cohort-err"), f"[{label}] Expected range error text"

                # Workflow 3: Warning preset (Intracortical, 40, 36) + run
                page.click("#warn-btn")
                assert page.input_value("#mod") == "intracortical" and page.input_value("#months") == "36"
                page.click("#run-btn")
                page.wait_for_selector("#result .verdict.under", timeout=10000)

                # Workflow 4: Reset preset
                page.click("#reset-btn")
                assert page.input_value("#mod") == "ecog" and page.input_value("#cohort") == "40" and page.input_value("#months") == "12"

                # Workflow 5: Sweep all 7 types, pin run, check comparison, check overflow after long results, clear table
                page.click("#sweep-btn")
                page.wait_for_function("() => document.getElementById('cTypesFig').textContent.includes('7 of 7')", timeout=20000)
                assert page.locator("#runs-body tr").count() >= 7, f"[{label}] Expected >=7 rows in runs table"
                page.locator("#runs-body [data-pin-run]").first.click()
                assert "Pinned:" in page.inner_text("#compare"), f"[{label}] Expected Pinned comparison text"

                # Check overflow after results & full 7-modality sweep table render
                overflow_after = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_after <= 2, f"[{label}] Post-sweep horizontal overflow: {overflow_after}px"

                # Also verify no panel or dl.nums row extends beyond viewport width
                max_el_right = page.evaluate("""() => {
                    const els = Array.from(document.querySelectorAll('main .panel, dl.nums > div, table.runs'));
                    return Math.max(0, ...els.map(e => Math.round(e.getBoundingClientRect().right)));
                }""")
                assert max_el_right <= vp["width"] + 2, f"[{label}] Element right edge {max_el_right}px exceeds viewport {vp['width']}px"

                page.click("#clear-runs")
                assert page.inner_text("#cRunsFig").strip() == "No runs yet", f"[{label}] Clear runs did not reset count"

                # Workflow 6: Cutaway disclosure, jargon toggle, layer pin, explode range slider
                page.locator("[data-sd-cutaway] summary").click()
                page.click("[data-sd-jargon]")
                assert page.get_attribute("[data-sd-jargon]", "aria-pressed") == "true"
                page.click('[data-sd-pin="2"]')
                assert page.get_attribute('[data-sd-pin="2"]', "aria-pressed") == "true"
                assert "Layer 2" in page.inner_text("[data-sd-cutaway-info]")
                page.locator("#explode").fill("80")
                page.locator("#explode").dispatch_event("input")
                assert page.inner_text("[data-sd-explode-val]").strip() == "80%"

                # Workflow 7: Theme toggle & Print control
                page.click("[data-sd-theme-toggle]")
                theme_1 = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                page.click("[data-sd-theme-toggle]")
                theme_2 = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                assert theme_1 in ("dark", "light") and theme_2 in ("dark", "light") and theme_1 != theme_2, f"[{label}] Theme toggle failed"

                page.click("[data-sd-print]")
                assert page.evaluate("() => window.__printCalled") == 1, f"[{label}] Print button did not invoke window.print()"

                assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{label}] JS page errors: {page_errors}"

                summary[label] = {
                    "viewport": f"{vp['width']}x{vp['height']}",
                    "console_errors": 0,
                    "page_errors": 0,
                    "overflow_before_px": overflow_before,
                    "overflow_after_px": overflow_after,
                    "max_element_right_px": max_el_right,
                    "hci": hci,
                }
                context.close()
        finally:
            browser.close()

    return summary


def main() -> int:
    print("=" * 72)
    print("NEUROTWIN-ARENA 6-DIMENSION QA VERIFICATION SUITE")
    print("=" * 72)

    with EphemeralServer() as env:
        d1 = run_backend_api_tests(env.base_url, env.srv)
        print(f"[PASS] Dim 1 — Backend API & Contract: {d1['checks_passed']} checks passed, 0 HTTP 500s")

        d2 = run_property_based_fuzzing(env.base_url)
        print(f"[PASS] Dim 2 — Property-Based Fuzzing: {d2['total_cases']} cases ({d2['valid_cases']} valid, {d2['invalid_cases']} invalid), {d2['server_500s']} HTTP 500s")

        d3 = run_mutation_tests()
        print(f"[PASS] Dim 3 — Mutation Testing: {d3['killed']}/{d3['total']} killed ({d3['kill_score_pct']}%)")

        d4 = run_load_tests(env.base_url)
        print(f"[PASS] Dim 4 — Load & Concurrency: {d4['requests']} reqs ({d4['workers']} workers), {d4['errors']} errors (0%), p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_s']} req/s")

        d56 = run_playwright_e2e_and_hci(env.base_url)
        for k, v in d56.items():
            print(
                f"[PASS] Dim 5/6 — Playwright {k} ({v['viewport']}): 0 console/page errs, "
                f"overflow={v['overflow_before_px']}/{v['overflow_after_px']}px, "
                f"min_btn_h={v['hci']['minBtnH']}px, svgs={v['hci']['svgsWithLabel']}/{v['hci']['totalSvgs']}"
            )

    print("=" * 72)
    print("ALL 6 DIMENSIONS PASSED (100% PASS)")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
