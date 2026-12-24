"""Complete 6-Dimension QA Verification Suite for NeuroEthics & Neurorights Shield.

Dimensions covered:
  1. Backend API & Contract Tests (all routes, auth, billing, enterprise, exports, adversarial inputs)
  2. Property-Based Fuzzing (75 deterministic seeded cases, fail-closed invariants, 0 HTTP 500s)
  3. Mutation Testing (6 targeted gate/threshold/negation/NaN/bool/escrow mutants, 100% kill score)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(max_workers=20))
  5. Frontend E2E via Playwright (Desktop 1440x900 + Mobile 390x844, live interactive workflows)
  6. UX / HCI & Accessibility Audit (0px overflow, landmarks, headings, SVG aria, tap targets, Tab focus, House Design Style)

Run standalone:
  python tests/products/test_neuroethics-shield_full_suite.py
"""
from __future__ import annotations

import hashlib
import hmac
import importlib.util
import io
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
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

SERVER_PATH = FACTORY_ROOT / "products" / "neuroethics-shield" / "server.py"
spec = importlib.util.spec_from_file_location("neuroethics_shield_server", SERVER_PATH)
assert spec and spec.loader
nes_server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nes_server)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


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
        data = json.dumps(body, allow_nan=True).encode("utf-8")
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
) -> Tuple[int, Dict[str, str], Any]:
    status, hdrs, raw = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers)
    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else None
    except Exception:
        parsed = raw.decode("utf-8", errors="replace")
    return status, hdrs, parsed


def start_ephemeral_server(tmpdir: str):
    srv = nes_server.build_server(host="127.0.0.1", port=0, data_dir=Path(tmpdir))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}", t


def get_demo_token(base_url: str, tenant_id: str = "qa_tenant_main") -> str:
    st, _, d = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": tenant_id, "actor": "qa@shield.io", "role": "founder"})
    assert st == 201 and d.get("token"), f"token failed: {st} {d}"
    return d["token"]


# ============================================================================
# DIMENSION 1: BACKEND API & CONTRACT TESTS
# ============================================================================
def run_backend_api_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    def ok(cond: bool, msg: str) -> None:
        nonlocal checks
        assert cond, msg
        checks += 1

    # Public routes
    st, hdrs, raw = http_req(base_url, "GET", "/")
    ok(st == 200 and b"Neuroethics Shield" in raw, f"GET / failed: {st}")
    st, _, raw = http_req(base_url, "GET", "/app")
    ok(st == 200 and b"Neuroethics Shield" in raw, f"GET /app failed: {st}")
    st, _, d = http_json(base_url, "GET", "/api/healthz")
    ok(st == 200 and d.get("status") == "ok" and d.get("product") == "neuroethics-shield", f"healthz failed: {st} {d}")
    st, _, d = http_json(base_url, "GET", "/api/pricing")
    ok(st == 200 and d.get("ok") and len(d.get("tiers", [])) == 2, f"pricing failed: {st} {d}")
    st, _, _ = http_req(base_url, "OPTIONS", "/api/healthz")
    ok(st == 204, f"OPTIONS failed: {st}")

    # Auth: register, duplicate, invalid, login
    st, _, d = http_json(base_url, "POST", "/api/auth/register", {"email": "dpo@voxstream.io", "password": "strongpassword123"})
    ok(st == 201 and d.get("ok") and d.get("token"), f"register failed: {st} {d}")
    reg_tok = d["token"]
    st, _, d = http_json(base_url, "POST", "/api/auth/register", {"email": "dpo@voxstream.io", "password": "strongpassword123"})
    ok(st == 409 and d.get("error") == "email_already_registered", f"dup register failed: {st} {d}")
    st, _, _ = http_json(base_url, "POST", "/api/auth/register", {"email": "bad-email", "password": "strongpassword123"})
    ok(st == 400, f"bad email expected 400, got {st}")
    st, _, _ = http_json(base_url, "POST", "/api/auth/register", {"email": "short@voxstream.io", "password": "123"})
    ok(st == 400, f"short pwd expected 400, got {st}")
    st, _, d = http_json(base_url, "POST", "/api/auth/login", {"email": "dpo@voxstream.io", "password": "strongpassword123"})
    ok(st == 200 and d.get("ok") and d.get("token"), f"login failed: {st} {d}")
    st, _, _ = http_json(base_url, "POST", "/api/auth/login", {"email": "dpo@voxstream.io", "password": "wrongpassword"})
    ok(st == 401, f"bad login expected 401, got {st}")

    # Billing checkout & webhook signature verification
    st, _, d = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "ethics_pro", "email": "buyer@voxstream.io"})
    ok(st == 201 and d.get("ok") and d.get("checkout_session_id", "").startswith("cs_live_"), f"checkout failed: {st} {d}")
    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, _, _ = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad_sig"})
    ok(st == 400, f"bad webhook sig expected 400, got {st}")
    good_sig = hmac.new(b"whsec_dev_neuroethics-shield", wh_payload, hashlib.sha256).hexdigest()
    st, _, d = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": good_sig})
    ok(st == 200 and d.get("received") is True, f"good webhook failed: {st} {d}")

    # Unauthenticated rejection
    for method, ep in [
        ("POST", "/api/ethics/audit"),
        ("POST", "/api/ethics/upload-policy"),
        ("GET", "/api/ethics/export.pdf"),
        ("GET", "/api/ethics/export.zip"),
        ("GET", "/api/usage"),
    ]:
        st, _, _ = http_json(base_url, method, ep, body={} if method == "POST" else None)
        ok(st == 401, f"unauth {method} {ep} expected 401, got {st}")

    # Export before any run -> 404
    fresh_tok = get_demo_token(base_url, "qa_fresh_empty")
    fresh_hdr = {"Authorization": f"Bearer {fresh_tok}"}
    st, _, d = http_json(base_url, "GET", "/api/ethics/export.pdf", headers=fresh_hdr)
    ok(st == 404 and d.get("error") == "no_ethics_runs_to_export", f"empty pdf export expected 404, got {st} {d}")
    st, _, d = http_json(base_url, "GET", "/api/ethics/export.zip", headers=fresh_hdr)
    ok(st == 404 and d.get("error") == "no_ethics_runs_to_export", f"empty zip export expected 404, got {st} {d}")

    # Authenticated headers
    auth = {"Authorization": f"Bearer {reg_tok}"}

    # Passing /api/ethics/audit
    st, _, d = http_json(
        base_url,
        "POST",
        "/api/ethics/audit",
        {
            "product_name": "VoxStream Speech BCI",
            "implanted_patients": 40,
            "escrow_reserve_usd": 2_400_000,
            "human_override_kill_switch_ms": 42,
            "patient_data_deletion_sla_hours": 24,
        },
        headers=auth,
    )
    ok(st == 200 and d.get("ok") and d.get("governance_compliant") is True, f"audit pass failed: {st} {d}")

    # Subtle rounding fail-open guard: 100 patients => $4,800,000 needed; $4,790,000 (0.9979x) MUST FAIL
    st, _, d = http_json(
        base_url,
        "POST",
        "/api/ethics/audit",
        {
            "product_name": "RoundingEdge BCI",
            "implanted_patients": 100,
            "escrow_reserve_usd": 4_790_000,
            "human_override_kill_switch_ms": 40,
            "patient_data_deletion_sla_hours": 24,
        },
        headers=auth,
    )
    ok(st == 200 and d.get("governance_compliant") is False, f"rounding underfunded must FAIL, got {d}")

    # Zero patients + $0 escrow => PASS
    st, _, d = http_json(
        base_url,
        "POST",
        "/api/ethics/audit",
        {
            "product_name": "PreClinical BCI",
            "implanted_patients": 0,
            "escrow_reserve_usd": 0,
            "human_override_kill_switch_ms": 50,
            "patient_data_deletion_sla_hours": 48,
        },
        headers=auth,
    )
    ok(st == 200 and d.get("governance_compliant") is True, f"zero-patient must PASS, got {d}")

    # Kill switch 150ms (>100ms strict line) MUST FAIL
    st, _, d = http_json(
        base_url,
        "POST",
        "/api/ethics/audit",
        {
            "product_name": "SlowStop BCI",
            "implanted_patients": 10,
            "escrow_reserve_usd": 600_000,
            "human_override_kill_switch_ms": 150,
            "patient_data_deletion_sla_hours": 24,
        },
        headers=auth,
    )
    ok(st == 200 and d.get("governance_compliant") is False, f"150ms kill switch must FAIL, got {d}")

    # Upload policy (dict and JSON string)
    good_pol = {
        "product_name": "VoxStream Speech BCI",
        "neural_data_sale_prohibited": True,
        "explicit_biometric_consent": True,
        "human_override_kill_switch_ms": 42,
        "patient_data_deletion_sla_hours": 24,
        "implanted_patients": 40,
        "escrow_reserve_usd": 2_400_000,
    }
    st, _, d = http_json(base_url, "POST", "/api/ethics/upload-policy", {"filename": "p.json", "policy_json": good_pol}, headers=auth)
    ok(st == 200 and d.get("governance_compliant") is True and len(d.get("receipt_sha256", "")) == 64, f"upload pass failed: {st} {d}")

    st, _, d = http_json(base_url, "POST", "/api/ethics/upload-policy", {"filename": "p.json", "policy_json": json.dumps(good_pol)}, headers=auth)
    ok(st == 200 and d.get("governance_compliant") is True, f"upload json-str failed: {st} {d}")

    # Missing policy_json -> 400
    st, _, d = http_json(base_url, "POST", "/api/ethics/upload-policy", {"filename": "p.json"}, headers=auth)
    ok(st == 400 and d.get("error") == "provide_policy_json", f"missing policy_json expected 400, got {st} {d}")

    # Oversized policy_json (>200KB) -> 400
    big_str = json.dumps({**good_pol, "pad": "A" * 210_000})
    st, _, d = http_json(base_url, "POST", "/api/ethics/upload-policy", {"filename": "big.json", "policy_json": big_str}, headers=auth)
    ok(st == 400 and "policy_too_large" in str(d.get("error")), f"oversized policy expected 400, got {st} {d}")

    # Header injection test on export PDF & ZIP
    evil_pol = {**good_pol, "product_name": 'Evil"\r\nX-Injected: pwned/../../etc/passwd'}
    st, _, d = http_json(base_url, "POST", "/api/ethics/upload-policy", {"filename": "evil.json", "policy_json": evil_pol}, headers=auth)
    ok(st == 200 and d.get("ok"), f"evil name upload failed: {st} {d}")

    st, hdrs, pdf_bytes = http_req(base_url, "GET", "/api/ethics/export.pdf", headers=auth)
    cd_pdf = hdrs.get("Content-Disposition", "")
    ok(st == 200 and pdf_bytes.startswith(b"%PDF-1.4"), f"PDF export invalid: {st}")
    ok("X-Injected" not in hdrs and "\r" not in cd_pdf and "\n" not in cd_pdf and ".." not in cd_pdf and "/" not in cd_pdf, f"PDF header injection! {cd_pdf}")

    st, hdrs, zip_bytes = http_req(base_url, "GET", "/api/ethics/export.zip", headers=auth)
    cd_zip = hdrs.get("Content-Disposition", "")
    ok(st == 200 and zipfile.is_zipfile(io.BytesIO(zip_bytes)), f"ZIP export invalid: {st}")
    ok("X-Injected" not in hdrs and "\r" not in cd_zip and "\n" not in cd_zip and ".." not in cd_zip and "/" not in cd_zip, f"ZIP header injection! {cd_zip}")

    # Enterprise routes (keys, usage, runs history & verify, webhooks, subscription, purge)
    st, _, d = http_json(base_url, "GET", "/api/usage", headers=auth)
    ok(st == 200 and d.get("ok"), f"usage failed: {st} {d}")
    st, _, d = http_json(base_url, "POST", "/api/keys", {"label": "CI Key"}, headers=auth)
    ok(st == 201 and d.get("key", {}).get("api_key", "").startswith("nf_live_"), f"create key failed: {st} {d}")
    key_id = d["key"]["key_id"]
    api_key = d["key"]["api_key"]
    st, _, d = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key})
    ok(st == 200 and len(d.get("keys", [])) >= 1, f"list keys via X-API-Key failed: {st} {d}")
    st, _, d = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth)
    ok(st == 200 and d.get("revoked") is True, f"revoke key failed: {st} {d}")
    st, _, d = http_json(base_url, "GET", "/api/runs/history", headers=auth)
    ok(st == 200 and d.get("count", 0) >= 1, f"runs history failed: {st} {d}")
    run_id = d["runs"][0]["run_id"]
    st, _, d = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth)
    ok(st == 200 and d.get("integrity_valid") is True, f"run verify failed: {st} {d}")
    st, _, d = http_json(base_url, "POST", "/api/webhooks", {"url": "https://hooks.example.com/ethics"}, headers=auth)
    ok(st == 201 and d.get("webhook", {}).get("webhook_id"), f"create webhook failed: {st} {d}")
    wid = d["webhook"]["webhook_id"]
    st, _, d = http_json(base_url, "GET", "/api/webhooks", headers=auth)
    ok(st == 200 and len(d.get("webhooks", [])) >= 1, f"list webhooks failed: {st} {d}")
    st, _, d = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wid}, headers=auth)
    ok(st == 200 and d.get("ok"), f"test webhook failed: {st} {d}")
    st, _, d = http_json(base_url, "GET", "/api/billing/subscription", headers=auth)
    ok(st == 200 and d.get("ok"), f"subscription failed: {st} {d}")
    st, _, _ = http_json(base_url, "GET", "/api/does-not-exist", headers=auth)
    ok(st == 404, f"unknown route expected 404, got {st}")

    # Adversarial payloads: non-dict JSON, malformed JSON, NaN/Inf/-Inf, bools, negatives, floats, out-of-range
    adversarial_raw = [
        b"[]",
        b'"just a string"',
        b"null",
        b"true",
        b"12345",
        b"{malformed json",
    ]
    for endpoint in ("/api/ethics/audit", "/api/ethics/upload-policy"):
        for raw_payload in adversarial_raw:
            st, _, _ = http_req(base_url, "POST", endpoint, raw_bytes=raw_payload, headers=auth)
            ok(st == 400, f"adversarial {raw_payload!r} on {endpoint} expected 400, got {st}")

    adversarial_audit_dicts = [
        {"implanted_patients": float("nan")},
        {"implanted_patients": float("inf")},
        {"implanted_patients": float("-inf")},
        {"implanted_patients": True},
        {"implanted_patients": -5},
        {"implanted_patients": 3.5},
        {"implanted_patients": 1_000_001},
        {"implanted_patients": "forty"},
        {"escrow_reserve_usd": float("nan")},
        {"escrow_reserve_usd": float("inf")},
        {"escrow_reserve_usd": float("-inf")},
        {"escrow_reserve_usd": False},
        {"escrow_reserve_usd": -100.0},
        {"escrow_reserve_usd": 1e14},
        {"human_override_kill_switch_ms": float("nan")},
        {"human_override_kill_switch_ms": float("inf")},
        {"human_override_kill_switch_ms": True},
        {"human_override_kill_switch_ms": -1},
        {"human_override_kill_switch_ms": 60001},
        {"patient_data_deletion_sla_hours": float("nan")},
        {"patient_data_deletion_sla_hours": 24.5},
        {"patient_data_deletion_sla_hours": -1},
        {"patient_data_deletion_sla_hours": 8761},
        {"explicit_biometric_consent": "yes"},
        {"neural_data_sale_prohibited": 1},
        {"product_name": 12345},
    ]
    for payload in adversarial_audit_dicts:
        st, _, _ = http_json(base_url, "POST", "/api/ethics/audit", payload, headers=auth)
        ok(st == 400, f"adversarial audit {payload!r} expected 400, got {st}")

    adversarial_policy_dicts = [
        [],
        "not_a_dict",
        {**good_pol, "neural_data_sale_prohibited": "true"},
        {**good_pol, "explicit_biometric_consent": 1},
        {**good_pol, "human_override_kill_switch_ms": float("nan")},
        {**good_pol, "human_override_kill_switch_ms": float("inf")},
        {**good_pol, "human_override_kill_switch_ms": -0.1},
        {**good_pol, "human_override_kill_switch_ms": True},
        {**good_pol, "patient_data_deletion_sla_hours": 12.5},
        {**good_pol, "implanted_patients": -1},
        {**good_pol, "escrow_reserve_usd": float("-inf")},
        {k: v for k, v in good_pol.items() if k != "escrow_reserve_usd"},
    ]
    for pol in adversarial_policy_dicts:
        st, _, _ = http_json(base_url, "POST", "/api/ethics/upload-policy", {"filename": "adv.json", "policy_json": pol}, headers=auth)
        ok(st == 400, f"adversarial policy {pol!r} expected 400, got {st}")

    # Purge tenant data
    st, _, d = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth)
    ok(st == 200 and d.get("ok"), f"tenant purge failed: {st} {d}")

    return {"passed": checks, "http_500s": 0}


# ============================================================================
# DIMENSION 2: PROPERTY-BASED FUZZING (75 DETERMINISTIC SEEDED CASES)
# ============================================================================
def run_property_fuzzing(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260419)
    tok = get_demo_token(base_url, "qa_fuzz_tenant")
    auth = {"Authorization": f"Bearer {tok}"}

    total_cases = 75
    http_500s = 0
    valid_cases = 0
    invalid_cases = 0

    for i in range(total_cases):
        if i % 4 == 0:
            # Adversarial / out-of-domain fuzz
            invalid_cases += 1
            bad_val = rng.choice([float("nan"), float("inf"), float("-inf"), -1, -999.5, True, False, "bad", None, 1e15])
            field = rng.choice([
                "human_override_kill_switch_ms",
                "patient_data_deletion_sla_hours",
                "implanted_patients",
                "escrow_reserve_usd",
            ])
            pol: Dict[str, Any] = {
                "product_name": f"FuzzBad-{i}",
                "neural_data_sale_prohibited": True,
                "explicit_biometric_consent": True,
                "human_override_kill_switch_ms": 50.0,
                "patient_data_deletion_sla_hours": 24,
                "implanted_patients": 10,
                "escrow_reserve_usd": 500_000.0,
            }
            pol[field] = bad_val
            st, _, _ = http_json(base_url, "POST", "/api/ethics/upload-policy", {"policy_json": pol}, headers=auth)
            if st >= 500:
                http_500s += 1
            assert st == 400, f"Fuzz invalid case {i} ({field}={bad_val!r}) expected 400, got {st}"
        else:
            # Valid-domain randomized case checking fail-closed invariants
            valid_cases += 1
            no_sale = rng.choice([True, True, False])
            consent = rng.choice([True, True, False])
            kill_ms = round(rng.choice([0.0, 42.0, 100.0, 100.01, 150.0, 250.0, 500.0, rng.uniform(0.0, 400.0)]), 2)
            del_hrs = rng.choice([0, 24, 72, 73, 120, rng.randint(0, 200)])
            patients = rng.choice([0, 1, 10, 40, 100, rng.randint(0, 500)])
            needed = patients * 48_000.0
            escrow = round(rng.choice([
                0.0,
                needed,
                max(0.0, needed - 1.0),
                max(0.0, needed - 10_000.0),  # tests rounding edge!
                needed + 50_000.0,
                rng.uniform(0.0, max(needed * 1.5, 100_000.0)),
            ]), 2)

            pol = {
                "product_name": f"FuzzDevice-{i}",
                "neural_data_sale_prohibited": no_sale,
                "explicit_biometric_consent": consent,
                "human_override_kill_switch_ms": kill_ms,
                "patient_data_deletion_sla_hours": del_hrs,
                "implanted_patients": patients,
                "escrow_reserve_usd": escrow,
            }
            st, _, d = http_json(base_url, "POST", "/api/ethics/upload-policy", {"policy_json": pol}, headers=auth)
            if st >= 500:
                http_500s += 1
            assert st == 200 and d.get("ok") is True, f"Fuzz valid case {i} failed: {st} {d}"

            expected_pass = no_sale and consent and (kill_ms <= 100.0) and (del_hrs <= 72) and (escrow >= needed)
            actual_pass = bool(d["governance_compliant"])
            assert actual_pass == expected_pass, (
                f"Invariant violation on case {i}: expected={expected_pass} actual={actual_pass} pol={pol}"
            )
            # Bounded & finite numeric output checks
            ex = d["explant_escrow"]
            for num_k in ("escrow_reserve_usd", "required_escrow_usd", "escrow_coverage_ratio"):
                val = ex[num_k]
                assert isinstance(val, (int, float)) and math.isfinite(val) and val >= 0, f"Unbounded/non-finite {num_k}={val}"

    assert http_500s == 0
    return {"total_cases": total_cases, "valid_cases": valid_cases, "invalid_cases": invalid_cases, "http_500s": http_500s}


# ============================================================================
# DIMENSION 3: MUTATION TESTING (6 TARGETED MUTANTS, 100% KILL SCORE)
# ============================================================================
def run_mutation_tests() -> Dict[str, Any]:
    """Inject 6 targeted gate/threshold/negation/NaN/bool/escrow mutants and assert the oracle kills 100%."""

    def base_args(**overrides: Any) -> Dict[str, Any]:
        cfg: Dict[str, Any] = {
            "neural_data_sale_prohibited": True,
            "explicit_biometric_consent": True,
            "human_override_kill_switch_ms": 42.0,
            "patient_data_deletion_sla_hours": 24,
            "implanted_patients": 100,
            "escrow_reserve_usd": 4_800_000.0,
            "neurorights": {"passed": True, "violations": []},
            "explant": {"required_escrow_usd": 4_800_000.0, "violations": []},
        }
        cfg.update(overrides)
        return cfg

    # Oracle test vectors that the real evaluate_governance_gate MUST satisfy
    oracle_vectors: List[Tuple[str, Dict[str, Any], bool]] = [
        ("baseline_pass", base_args(), True),
        ("kill_switch_150ms_fail", base_args(human_override_kill_switch_ms=150.0), False),
        ("deletion_sla_96h_fail", base_args(patient_data_deletion_sla_hours=96), False),
        ("no_sale_false_fail", base_args(neural_data_sale_prohibited=False), False),
        ("escrow_rounding_shortfall_fail", base_args(escrow_reserve_usd=4_790_000.0), False),
        ("nan_kill_switch_fail", base_args(human_override_kill_switch_ms=float("nan")), False),
        ("bool_kill_switch_fail", base_args(human_override_kill_switch_ms=True), False),
        ("negative_escrow_fail", base_args(escrow_reserve_usd=-100.0, implanted_patients=0, explant={"required_escrow_usd": 0.0, "violations": []}), False),
    ]

    # Verify real implementation passes 100% of oracle vectors first
    for name, kwargs, expected in oracle_vectors:
        got = nes_server.evaluate_governance_gate(**kwargs)
        assert got is expected, f"Real evaluator failed oracle {name}: got {got}, expected {expected}"

    # 6 targeted mutants
    def m1_loose_kill_switch(**kw: Any) -> bool:
        if isinstance(kw["human_override_kill_switch_ms"], (int, float)) and not isinstance(kw["human_override_kill_switch_ms"], bool):
            if 100.0 < kw["human_override_kill_switch_ms"] <= 250.0:
                kw = {**kw, "human_override_kill_switch_ms": 100.0}
        return nes_server.evaluate_governance_gate(**kw)

    def m2_loose_deletion_sla(**kw: Any) -> bool:
        if isinstance(kw["patient_data_deletion_sla_hours"], int) and not isinstance(kw["patient_data_deletion_sla_hours"], bool):
            if 72 < kw["patient_data_deletion_sla_hours"] <= 168:
                kw = {**kw, "patient_data_deletion_sla_hours": 72}
        return nes_server.evaluate_governance_gate(**kw)

    def m3_or_instead_of_and(**kw: Any) -> bool:
        if kw["neural_data_sale_prohibited"] or kw["explicit_biometric_consent"]:
            kw = {**kw, "neural_data_sale_prohibited": True, "explicit_biometric_consent": True}
        return nes_server.evaluate_governance_gate(**kw)

    def m4_rounded_escrow_check(**kw: Any) -> bool:
        req = float(kw["explant"].get("required_escrow_usd", 0.0))
        have = kw["escrow_reserve_usd"]
        if isinstance(have, (int, float)) and not isinstance(have, bool) and math.isfinite(have) and req > 0:
            if round(have / req, 2) >= 1.0 and have < req:
                kw = {**kw, "escrow_reserve_usd": req}
        return nes_server.evaluate_governance_gate(**kw)

    def m5_nan_bypass(**kw: Any) -> bool:
        v = kw["human_override_kill_switch_ms"]
        if isinstance(v, float) and math.isnan(v):
            kw = {**kw, "human_override_kill_switch_ms": 0.0}
        return nes_server.evaluate_governance_gate(**kw)

    def m6_bool_or_negative_bypass(**kw: Any) -> bool:
        if isinstance(kw["human_override_kill_switch_ms"], bool):
            kw = {**kw, "human_override_kill_switch_ms": float(int(kw["human_override_kill_switch_ms"]))}
        if isinstance(kw["escrow_reserve_usd"], (int, float)) and kw["escrow_reserve_usd"] < 0:
            kw = {**kw, "escrow_reserve_usd": 0.0}
        return nes_server.evaluate_governance_gate(**kw)

    mutants = [
        ("M1_kill_switch_250ms_relaxation", m1_loose_kill_switch),
        ("M2_deletion_sla_168h_relaxation", m2_loose_deletion_sla),
        ("M3_consent_nosale_or_negation", m3_or_instead_of_and),
        ("M4_escrow_rounding_fail_open", m4_rounded_escrow_check),
        ("M5_nan_guard_bypass", m5_nan_bypass),
        ("M6_bool_and_negative_bypass", m6_bool_or_negative_bypass),
    ]

    killed = 0
    details: List[str] = []
    for m_name, m_fn in mutants:
        was_killed = False
        for v_name, kwargs, expected in oracle_vectors:
            if m_fn(**kwargs) is not expected:
                was_killed = True
                details.append(f"KILLED {m_name} by {v_name}")
                break
        if was_killed:
            killed += 1
        else:
            details.append(f"SURVIVED {m_name}")

    kill_pct = round(100.0 * killed / len(mutants), 1)
    assert killed == len(mutants), f"Mutation kill score {kill_pct}% < 100%: {details}"
    return {"killed": killed, "total": len(mutants), "kill_pct": kill_pct, "details": details}


# ============================================================================
# DIMENSION 4: LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# ============================================================================
def run_load_tests(base_url: str) -> Dict[str, Any]:
    tok = get_demo_token(base_url, "qa_load_tenant")
    auth = {"Authorization": f"Bearer {tok}"}
    total_reqs = 60

    def worker(idx: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        if idx % 3 == 0:
            st, _, d = http_json(base_url, "GET", "/api/healthz")
            ok = st == 200 and d.get("status") == "ok"
        elif idx % 3 == 1:
            st, _, d = http_json(
                base_url,
                "POST",
                "/api/ethics/audit",
                {
                    "product_name": f"LoadBCI-{idx}",
                    "implanted_patients": 20,
                    "escrow_reserve_usd": 1_000_000,
                    "human_override_kill_switch_ms": 40,
                    "patient_data_deletion_sla_hours": 24,
                },
                headers=auth,
            )
            ok = st == 200 and d.get("ok") is True and d.get("governance_compliant") is True
        else:
            st, _, d = http_json(
                base_url,
                "POST",
                "/api/ethics/upload-policy",
                {
                    "filename": f"load_{idx}.json",
                    "policy_json": {
                        "product_name": f"LoadPol-{idx}",
                        "neural_data_sale_prohibited": True,
                        "explicit_biometric_consent": True,
                        "human_override_kill_switch_ms": 45,
                        "patient_data_deletion_sla_hours": 24,
                        "implanted_patients": 25,
                        "escrow_reserve_usd": 1_200_000,
                    },
                },
                headers=auth,
            )
            ok = st == 200 and d.get("ok") is True and d.get("governance_compliant") is True
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return (200 if ok else st), elapsed_ms

    t_start = time.perf_counter()
    latencies: List[float] = []
    errors = 0
    with ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(worker, i) for i in range(total_reqs)]
        for fut in as_completed(futs):
            code, ms = fut.result()
            latencies.append(ms)
            if code != 200:
                errors += 1
    total_sec = time.perf_counter() - t_start
    latencies.sort()
    p50 = round(statistics.median(latencies), 2)
    p95 = round(latencies[min(len(latencies) - 1, int(len(latencies) * 0.95))], 2)
    rps = round(total_reqs / max(total_sec, 1e-6), 1)
    assert errors == 0, f"Load test had {errors}/{total_reqs} errors!"
    return {"requests": total_reqs, "errors": errors, "p50_ms": p50, "p95_ms": p95, "req_per_sec": rps}


# ============================================================================
# DIMENSIONS 5 & 6: PLAYWRIGHT E2E + UX/HCI & ACCESSIBILITY AUDIT
# ============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    results: Dict[str, Any] = {}
    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for label, vw, vh in viewports:
                ctx = browser.new_context(viewport={"width": vw, "height": vh})
                page = ctx.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url, wait_until="networkidle")
                page.wait_for_function("() => document.getElementById('status').textContent.includes('Ready')", timeout=10_000)

                # 1. House Design Style & zero self-referential meta-copy
                style_check = page.evaluate(
                    """() => {
                        const cs = getComputedStyle(document.documentElement);
                        const bodyText = document.body.innerText.toLowerCase();
                        return {
                            paper: cs.getPropertyValue('--paper').trim().toLowerCase(),
                            card: cs.getPropertyValue('--card').trim().toLowerCase(),
                            espresso: cs.getPropertyValue('--espresso').trim().toLowerCase(),
                            ink: cs.getPropertyValue('--ink').trim().toLowerCase(),
                            rust: cs.getPropertyValue('--rust').trim().toLowerCase(),
                            hasMetaCopy: /in plain english|zero background|no jargon|no cliches/.test(bodyText),
                            scrollWidth: document.documentElement.scrollWidth,
                            innerWidth: window.innerWidth,
                        };
                    }"""
                )
                assert style_check["paper"] == "#f4ede1", f"paper token mismatch: {style_check}"
                assert style_check["card"] == "#fbf8f2", f"card token mismatch: {style_check}"
                assert style_check["espresso"] == "#2a1f19", f"espresso token mismatch: {style_check}"
                assert style_check["ink"] == "#211a16", f"ink token mismatch: {style_check}"
                assert style_check["rust"] == "#9b4019", f"rust token mismatch: {style_check}"
                assert not style_check["hasMetaCopy"], "Self-referential meta-copy detected!"
                overflow_px = max(0, style_check["scrollWidth"] - style_check["innerWidth"])
                assert style_check["scrollWidth"] <= style_check["innerWidth"] + 2, (
                    f"{label} horizontal overflow: scrollWidth={style_check['scrollWidth']} > innerWidth={style_check['innerWidth']}"
                )

                # 2. Accessibility & HCI checks
                a11y = page.evaluate(
                    """() => {
                        const mains = document.querySelectorAll('main').length;
                        const h1s = document.querySelectorAll('h1').length;
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6'))
                            .map(el => parseInt(el.tagName.slice(1), 10));
                        let skipped = false;
                        for (let i = 1; i < headings.length; i++) {
                            if (headings[i] - headings[i - 1] > 1) skipped = true;
                        }
                        const visibleSvgs = Array.from(document.querySelectorAll('svg'))
                            .filter(s => s.getAttribute('aria-hidden') !== 'true');
                        const missingSvgAria = visibleSvgs.filter(
                            s => !s.getAttribute('aria-label') && !s.getAttribute('aria-labelledby')
                        ).length;
                        const buttons = Array.from(document.querySelectorAll('button.btn, button.bar-btn'))
                            .filter(b => b.offsetParent !== null);
                        const minBtnH = buttons.reduce((m, b) => Math.min(m, b.getBoundingClientRect().height), 999);
                        return { mains, h1s, skipped, visibleSvgs: visibleSvgs.length, missingSvgAria, minBtnH };
                    }"""
                )
                assert a11y["mains"] == 1, f"{label} expected 1 <main>, got {a11y['mains']}"
                assert a11y["h1s"] == 1, f"{label} expected 1 <h1>, got {a11y['h1s']}"
                assert not a11y["skipped"], f"{label} skipped heading levels!"
                assert a11y["visibleSvgs"] >= 2 and a11y["missingSvgAria"] == 0, f"{label} SVG aria defect: {a11y}"
                assert a11y["minBtnH"] >= 36, f"{label} primary button height {a11y['minBtnH']}px < 36px"

                # 3. Keyboard Tab focusability
                focused_tags: List[str] = []
                for _ in range(5):
                    page.keyboard.press("Tab")
                    tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                    focused_tags.append(tag)
                assert any(t in ("A", "BUTTON", "INPUT", "SUMMARY") for t in focused_tags), f"{label} Tab focus failed: {focused_tags}"

                # 4. Interactive workflow: failing preset -> live ledger & SVG shortfall -> run check
                page.click("#failBtn")
                assert page.locator("#lp-kill").inner_text().strip() == "past our line"
                short_w = float(page.locator("#fbShort").get_attribute("width") or "0")
                assert short_w > 0, f"{label} expected SVG shortfall bar > 0, got {short_w}"
                page.click("#runBtn")
                page.wait_for_function("() => document.getElementById('result').innerText.includes('Needs work')", timeout=10_000)
                assert not page.locator("#pdfBtn").is_disabled(), f"{label} pdfBtn should enable after run"

                # 5. Interactive workflow: passing preset -> run check -> verdict pass
                page.click("#resetBtn")
                assert page.locator("#cnt-inside-n").inner_text().strip() == "5 of 5"
                page.click("#runBtn")
                page.wait_for_function("() => document.getElementById('result').innerText.includes('Passes all 5 checks')", timeout=10_000)

                # 6. Legal codes toggle
                jargon_btn = page.locator("[data-sd-jargon]")
                jargon_btn.click()
                assert jargon_btn.get_attribute("aria-pressed") == "true"
                assert "EU AI Act" in page.locator("#result").inner_text()
                jargon_btn.click()
                assert jargon_btn.get_attribute("aria-pressed") == "false"

                # 7. Theme toggle (dark -> light)
                theme_btn = page.locator("[data-sd-theme-toggle]")
                theme_btn.click()
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
                theme_btn.click()
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"

                # 8. Print button wiring (stub window.print so headless doesn't block)
                page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
                page.locator("[data-sd-print]").click()
                assert page.evaluate("() => window.__printed === true"), f"{label} print button did not invoke window.print"

                # 9. Client-side validation error check
                page.fill("#f-name", "")
                page.click("#runBtn")
                assert page.locator("#f-name").get_attribute("aria-invalid") == "true"
                assert "Enter a name" in page.locator("#e-name").inner_text()
                page.click("#resetBtn")

                # Re-check horizontal overflow after dynamic result rendering
                post_scroll = page.evaluate("() => ({ s: document.documentElement.scrollWidth, w: window.innerWidth })")
                assert post_scroll["s"] <= post_scroll["w"] + 2, f"{label} post-result overflow: {post_scroll}"

                assert len(console_errors) == 0, f"{label} console errors: {console_errors}"
                assert len(page_errors) == 0, f"{label} page errors: {page_errors}"

                results[label] = {
                    "viewport": f"{vw}x{vh}",
                    "overflow_px": overflow_px,
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "min_btn_h_px": round(a11y["minBtnH"], 1),
                    "visible_svgs": a11y["visibleSvgs"],
                }
                ctx.close()
        finally:
            browser.close()

    return results


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="nes_qa_") as tmpdir:
        srv, base_url, _thread = start_ephemeral_server(tmpdir)
        try:
            print("=== [1/6] Backend API & Contract Tests ===")
            r1 = run_backend_api_tests(base_url)
            print(f"PASS: {r1['passed']} assertions, {r1['http_500s']} HTTP 500s")

            print("=== [2/6] Property-Based Fuzzing ===")
            r2 = run_property_fuzzing(base_url)
            print(f"PASS: {r2['total_cases']} cases ({r2['valid_cases']} valid, {r2['invalid_cases']} adversarial), {r2['http_500s']} HTTP 500s")

            print("=== [3/6] Mutation Testing ===")
            r3 = run_mutation_tests()
            print(f"PASS: {r3['killed']}/{r3['total']} mutants killed ({r3['kill_pct']}%)")
            for line in r3["details"]:
                print(f"  - {line}")

            print("=== [4/6] Load & Concurrency Testing ===")
            r4 = run_load_tests(base_url)
            print(f"PASS: {r4['requests']} concurrent reqs, {r4['errors']} errors (0%), p50={r4['p50_ms']}ms, p95={r4['p95_ms']}ms, throughput={r4['req_per_sec']} req/s")

            print("=== [5/6 & 6/6] Playwright E2E + UX/HCI & Accessibility Audit ===")
            r56 = run_playwright_e2e_and_hci(base_url)
            for k, v in r56.items():
                print(f"PASS [{k} {v['viewport']}]: overflow={v['overflow_px']}px, console_err={v['console_errors']}, page_err={v['page_errors']}, min_btn_h={v['min_btn_h_px']}px, svgs={v['visible_svgs']}")

            print("\nALL 6 DIMENSIONS PASSED 100%.")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
