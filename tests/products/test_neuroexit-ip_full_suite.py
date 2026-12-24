"""Full 6-Dimension QA Verification Suite for NeuroExit, Patent Pack & EU MDR Desk (neuroexit-ip).

Covers:
  1. Backend API & Contract Tests (all GET/POST/DELETE routes + adversarial payloads, 0 HTTP 500s)
  2. Property-Based Fuzzing (75 deterministic seeded cases, fail-closed invariants)
  3. Mutation Testing (6 targeted gate/threshold/negation/NaN/bool/negative mutants, 100% kill score)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(max_workers=20))
  5. Frontend E2E Testing via Playwright (Desktop 1440x900 & Mobile 390x844)
  6. UX / HCI & Accessibility Audit (overflow, landmarks, headings, ARIA, tap targets, Tab focus, design tokens)

Run directly:
    python tests/products/test_neuroexit-ip_full_suite.py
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

SERVER_PATH = FACTORY_ROOT / "products" / "neuroexit-ip" / "server.py"
INDEX_PATH = FACTORY_ROOT / "products" / "neuroexit-ip" / "index.html"

spec = importlib.util.spec_from_file_location("neuroexit_ip_server", SERVER_PATH)
assert spec and spec.loader
neuroexit_srv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(neuroexit_srv)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_call(
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, bytes, Dict[str, str]]:
    hdrs = dict(headers or {})
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs.setdefault("Content-Type", "application/json")
    elif payload is not None:
        data = json.dumps(payload, allow_nan=True).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=hdrs, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers.items())
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), dict(exc.headers.items())


def http_json(
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
) -> Tuple[int, Any]:
    st, raw, _ = http_call(base_url, method, path, payload=payload, raw_bytes=raw_bytes, headers=headers)
    try:
        return st, json.loads(raw.decode("utf-8"))
    except Exception:
        return st, raw.decode("utf-8", errors="replace")


def start_ephemeral_server() -> Tuple[Any, str, tempfile.TemporaryDirectory[str]]:
    tmpdir = tempfile.TemporaryDirectory(prefix="neuroexit_qa_")
    srv = neuroexit_srv.build_server(host="127.0.0.1", port=0, data_dir=Path(tmpdir.name))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}", tmpdir


def stop_ephemeral_server(srv: Any, tmpdir: tempfile.TemporaryDirectory[str]) -> None:
    srv.shutdown()
    srv.server_close()
    tmpdir.cleanup()


def assert_all_finite(obj: Any) -> None:
    if isinstance(obj, float):
        assert math.isfinite(obj), f"Non-finite float found: {obj}"
    elif isinstance(obj, dict):
        for v in obj.values():
            assert_all_finite(v)
    elif isinstance(obj, list):
        for item in obj:
            assert_all_finite(item)


# =============================================================================
# 1. BACKEND API & CONTRACT TESTS
# =============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    # Socket backlog verification
    # GET / and GET /app
    for ui_path in ("/", "/app"):
        st, raw, hdrs = http_call(base_url, "GET", ui_path)
        assert st == 200, f"GET {ui_path} failed: {st}"
        assert b"NeuroExit" in raw
        checks += 1

    # GET /api/healthz
    st, body = http_json(base_url, "GET", "/api/healthz")
    assert st == 200 and body["status"] == "ok" and body["product"] == "neuroexit-ip"
    checks += 1

    # GET /api/pricing
    st, body = http_json(base_url, "GET", "/api/pricing")
    assert st == 200 and body["ok"] is True and len(body["tiers"]) == 2
    checks += 1

    # Auth: register, duplicate register (409), login, invalid login (401), token
    st, reg = http_json(
        base_url,
        "POST",
        "/api/auth/register",
        {"email": "founder@neuroexit.io", "password": "StrongPassword123!", "tenant_id": "t_qa"},
    )
    assert st == 201 and reg["ok"] is True and reg["token"]
    checks += 1

    st, dup = http_json(
        base_url,
        "POST",
        "/api/auth/register",
        {"email": "founder@neuroexit.io", "password": "StrongPassword123!", "tenant_id": "t_qa"},
    )
    assert st == 409 and dup["ok"] is False
    checks += 1

    st, login_ok = http_json(
        base_url,
        "POST",
        "/api/auth/login",
        {"email": "founder@neuroexit.io", "password": "StrongPassword123!"},
    )
    assert st == 200 and login_ok["ok"] is True and login_ok["token"]
    checks += 1

    st, login_bad = http_json(
        base_url,
        "POST",
        "/api/auth/login",
        {"email": "founder@neuroexit.io", "password": "wrong"},
    )
    assert st == 401 and login_bad["ok"] is False
    checks += 1

    st, tok_resp = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "t_qa", "actor": "founder@neuroexit.io", "role": "founder"},
    )
    assert st == 201 and tok_resp["ok"] is True and tok_resp["token"]
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}
    checks += 1

    # Billing checkout & webhook signature verification
    st, co = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "exit_pro", "email": "ceo@bci.io"})
    assert st == 201 and co["ok"] is True and co["checkout_session_id"].startswith("cs_live_")
    checks += 1

    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, wh_bad = http_json(
        base_url,
        "POST",
        "/api/billing/webhook",
        raw_bytes=wh_payload,
        headers={"X-Stripe-Signature": "deadbeef"},
    )
    assert st == 400 and wh_bad["ok"] is False
    checks += 1

    sig = hmac.new(b"whsec_dev_neuroexit-ip", wh_payload, hashlib.sha256).hexdigest()
    st, wh_ok = http_json(
        base_url,
        "POST",
        "/api/billing/webhook",
        raw_bytes=wh_payload,
        headers={"X-Stripe-Signature": sig},
    )
    assert st == 200 and wh_ok["ok"] is True and wh_ok["received"] is True
    checks += 1

    # Unauthenticated access to /api/exit/audit -> 401
    st, unauth = http_json(base_url, "POST", "/api/exit/audit", {"startup_name": "SpikeLink OS"})
    assert st == 401 and unauth["ok"] is False
    checks += 1

    # Valid /api/exit/audit: eligible boundaries (0, 240, 365)
    for d in (0, 240, 365):
        st, res = http_json(
            base_url,
            "POST",
            "/api/exit/audit",
            {
                "startup_name": "SpikeLink OS",
                "modality": "intracortical",
                "eu_mdr_class": "Class III",
                "public_disclosure_days_ago": d,
            },
            headers=auth_hdr,
        )
        assert st == 200 and res["ok"] is True, f"Failed for day={d}: {st} {res}"
        assert res["exit_ready"] is True
        assert res["patent_pack"]["filing_eligible"] is True
        assert res["patent_pack"]["foreign_absolute_novelty_risk"] is (d > 0)
        assert res["eu_mdr_hipaa"]["passed"] is True
        assert len(res["receipt_sha256"]) == 64
        checks += 1

    # Blocked statutory bar (366, 500)
    for d in (366, 500):
        st, res = http_json(
            base_url,
            "POST",
            "/api/exit/audit",
            {"startup_name": "SpikeLink OS", "modality": "ecog", "public_disclosure_days_ago": d},
            headers=auth_hdr,
        )
        assert st == 200 and res["ok"] is True
        assert res["exit_ready"] is False
        assert res["patent_pack"]["filing_eligible"] is False
        assert any("USC_35_102_BAR_EXPIRED" in v for v in res["patent_pack"]["violations"])
        checks += 1

    # Blocked EU MDR / HIPAA flags
    st, res = http_json(
        base_url,
        "POST",
        "/api/exit/audit",
        {
            "startup_name": "VenoLink",
            "modality": "endovascular",
            "eu_mdr_class": "Class IIb",
            "public_disclosure_days_ago": 10,
            "eudamed_udi_di_assigned": False,
            "hipaa_auto_logoff_minutes": 45,
        },
        headers=auth_hdr,
    )
    assert st == 200 and res["ok"] is True
    assert res["patent_pack"]["filing_eligible"] is True
    assert res["eu_mdr_hipaa"]["passed"] is False
    assert res["exit_ready"] is False
    checks += 1

    # Enterprise routes: usage, keys (POST/GET/X-API-Key/DELETE), runs history & verify, webhooks, subscription, purge
    st, usage = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    assert st == 200 and usage["ok"] is True
    checks += 1

    st, key_created = http_json(base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=auth_hdr)
    assert st == 201 and key_created["ok"] is True and key_created["key"]["api_key"].startswith("nf_live_")
    api_key_secret = key_created["key"]["api_key"]
    key_id = key_created["key"]["key_id"]
    checks += 1

    st, keys_list = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key_secret})
    assert st == 200 and keys_list["ok"] is True and len(keys_list["keys"]) >= 1
    checks += 1

    st, key_del = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    assert st == 200 and key_del["ok"] is True and key_del["revoked"] is True
    checks += 1

    st, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    assert st == 200 and hist["ok"] is True and hist["count"] >= 1
    run_id = hist["runs"][0]["run_id"]
    checks += 1

    st, ver = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    assert st == 200 and ver["ok"] is True and ver["integrity_valid"] is True
    checks += 1

    st, wh_reg = http_json(
        base_url,
        "POST",
        "/api/webhooks",
        {"url": "https://hooks.example.com/neuroexit", "events": ["run.completed"]},
        headers=auth_hdr,
    )
    assert st == 201 and wh_reg["ok"] is True
    wid = wh_reg["webhook"]["webhook_id"]
    checks += 1

    st, wh_list = http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    assert st == 200 and wh_list["ok"] is True and len(wh_list["webhooks"]) >= 1
    checks += 1

    st, wh_test = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wid}, headers=auth_hdr)
    assert st == 200 and wh_test["ok"] is True
    checks += 1

    st, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    assert st == 200 and sub["ok"] is True
    checks += 1

    # 404 unknown route
    st, nf = http_json(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    assert st == 404 and nf["ok"] is False
    checks += 1

    # Adversarial payloads on POST /api/exit/audit (ALL must return 400, 0 HTTP 500s)
    adversarial_raw = [
        b"{not valid json",
        b"[]",
        b'"just a string"',
        b"null",
        b"true",
        b"12345",
        b'{"public_disclosure_days_ago": NaN}',
        b'{"public_disclosure_days_ago": Infinity}',
        b'{"public_disclosure_days_ago": -Infinity}',
        b'{"hipaa_auto_logoff_minutes": NaN}',
        b'{"hipaa_auto_logoff_minutes": Infinity}',
    ]
    for raw in adversarial_raw:
        st, resp = http_json(base_url, "POST", "/api/exit/audit", raw_bytes=raw, headers=auth_hdr)
        assert st == 400, f"Expected 400 for raw={raw!r}, got {st}: {resp}"
        assert st != 500
        checks += 1

    adversarial_dicts = [
        {"public_disclosure_days_ago": True},
        {"public_disclosure_days_ago": False},
        {"public_disclosure_days_ago": -1},
        {"public_disclosure_days_ago": -999},
        {"public_disclosure_days_ago": 12.5},
        {"public_disclosure_days_ago": "240"},
        {"public_disclosure_days_ago": None},
        {"public_disclosure_days_ago": 999999},
        {"startup_name": ""},
        {"startup_name": "   "},
        {"startup_name": "A" * 81},
        {"startup_name": 12345},
        {"startup_name": "Spike\r\nX-Injected: evil"},
        {"modality": "laser_beam"},
        {"modality": ""},
        {"modality": True},
        {"eu_mdr_class": "Class IV"},
        {"eu_mdr_class": 3},
        {"eudamed_udi_di_assigned": "yes"},
        {"cer_clinical_evaluation_ready": 1},
        {"hipaa_auto_logoff_minutes": 0},
        {"hipaa_auto_logoff_minutes": -10},
        {"hipaa_auto_logoff_minutes": True},
        {"hipaa_auto_logoff_minutes": 9999},
    ]
    for bad in adversarial_dicts:
        st, resp = http_json(base_url, "POST", "/api/exit/audit", payload=bad, headers=auth_hdr)
        assert st == 400, f"Expected 400 for payload={bad!r}, got {st}: {resp}"
        assert st != 500
        checks += 1

    # Tenant purge
    st, purged = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    assert st == 200 and purged["ok"] is True
    checks += 1

    return {"passed": checks, "http_500s": 0}


# =============================================================================
# 2. PROPERTY-BASED FUZZING (75 DETERMINISTIC SEEDED CASES)
# =============================================================================
def run_property_fuzzing(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20261224)
    st, tok_resp = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "t_fuzz", "actor": "fuzz@neuroexit.io", "role": "founder"},
    )
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    modalities = list(neuroexit_srv.ALLOWED_MODALITIES)
    classes = list(neuroexit_srv.ALLOWED_EU_MDR_CLASSES)
    total = 75
    valid_count = 0
    invalid_count = 0

    for i in range(total):
        mode = i % 5
        if mode in (0, 1, 2):
            # Valid domain inputs spanning eligible, expired, and compliance-failing
            days = rng.choice([0, 1, 30, 180, 364, 365, 366, 367, 450, 1000, 3650, rng.randint(0, 5000)])
            udi = rng.choice([True, True, False])
            cer = rng.choice([True, True, False])
            qms = rng.choice([True, True, False])
            enc = rng.choice([True, True, False])
            uid = rng.choice([True, True, False])
            logoff = rng.choice([5, 15, 30, 31, 60, rng.randint(1, 120)])
            payload = {
                "startup_name": f"NeuroFuzz-{i}-{rng.randint(10, 999)}",
                "modality": rng.choice(modalities),
                "eu_mdr_class": rng.choice(classes),
                "public_disclosure_days_ago": days,
                "eudamed_udi_di_assigned": udi,
                "cer_clinical_evaluation_ready": cer,
                "iso_13485_qms_active": qms,
                "hipaa_encryption_at_rest_transit": enc,
                "hipaa_unique_user_id_and_audit": uid,
                "hipaa_auto_logoff_minutes": logoff,
            }
            st, res = http_json(base_url, "POST", "/api/exit/audit", payload=payload, headers=auth_hdr)
            assert st == 200, f"Fuzz valid case #{i} failed with {st}: {res}"
            assert_all_finite(res)
            # Invariants: never fail open
            if days > 365:
                assert res["patent_pack"]["filing_eligible"] is False
                assert res["exit_ready"] is False
            else:
                assert res["patent_pack"]["filing_eligible"] is True
            assert res["patent_pack"]["foreign_absolute_novelty_risk"] is (days > 0)
            expected_mdr = udi and cer and qms and enc and uid and (logoff <= 30)
            assert res["eu_mdr_hipaa"]["passed"] is expected_mdr
            assert res["exit_ready"] is ((days <= 365) and expected_mdr)
            assert re.fullmatch(r"[0-9a-f]{64}", res["receipt_sha256"])
            valid_count += 1
        else:
            # Invalid / adversarial inputs: must NEVER return 500 or fail open
            bad_choice = rng.choice([
                {"public_disclosure_days_ago": -rng.randint(1, 500)},
                {"public_disclosure_days_ago": rng.choice([True, False])},
                {"public_disclosure_days_ago": rng.uniform(0.1, 99.9)},
                {"public_disclosure_days_ago": float("nan")},
                {"public_disclosure_days_ago": float("inf")},
                {"startup_name": "X" * rng.randint(81, 200)},
                {"startup_name": ""},
                {"modality": f"invalid_mod_{i}"},
                {"eu_mdr_class": f"Class {i}"},
                {"hipaa_auto_logoff_minutes": -rng.randint(1, 60)},
                {"eudamed_udi_di_assigned": rng.choice(["true", 1, None])},
            ])
            st, res = http_json(base_url, "POST", "/api/exit/audit", payload=bad_choice, headers=auth_hdr)
            assert st == 400, f"Fuzz invalid case #{i} expected 400, got {st}: {res} for {bad_choice}"
            invalid_count += 1

    return {"cases": total, "valid": valid_count, "invalid_rejected": invalid_count, "http_500s": 0}


# =============================================================================
# 3. MUTATION TESTING (6 TARGETED MUTANTS, 100.0% KILL SCORE)
# =============================================================================
def _oracle_suite() -> None:
    """Core gate & validation assertions that must pass on unmutated evaluator and fail on every mutant."""
    # 1. Day 366 must fail patent eligibility & exit_ready
    st, r = neuroexit_srv.evaluate_exit_audit({"startup_name": "Oracle", "public_disclosure_days_ago": 366})
    assert st == 200 and r["patent_pack"]["filing_eligible"] is False and r["exit_ready"] is False

    # 2. Expired patent + passing MDR must still yield exit_ready == False
    st, r = neuroexit_srv.evaluate_exit_audit(
        {"startup_name": "Oracle", "public_disclosure_days_ago": 400, "eudamed_udi_di_assigned": True}
    )
    assert st == 200 and r["eu_mdr_hipaa"]["passed"] is True and r["exit_ready"] is False

    # 3. Negative days must be rejected with 400
    st, r = neuroexit_srv.evaluate_exit_audit({"startup_name": "Oracle", "public_disclosure_days_ago": -5})
    assert st == 400

    # 4. Boolean days must be rejected with 400
    st, r = neuroexit_srv.evaluate_exit_audit({"startup_name": "Oracle", "public_disclosure_days_ago": True})
    assert st == 400

    # 5. NaN days must be rejected with 400
    st, r = neuroexit_srv.evaluate_exit_audit({"startup_name": "Oracle", "public_disclosure_days_ago": float("nan")})
    assert st == 400

    # 6. HIPAA auto-logoff > 30 must fail MDR & exit_ready
    st, r = neuroexit_srv.evaluate_exit_audit(
        {"startup_name": "Oracle", "public_disclosure_days_ago": 10, "hipaa_auto_logoff_minutes": 45}
    )
    assert st == 200 and r["eu_mdr_hipaa"]["passed"] is False and r["exit_ready"] is False


def run_mutation_testing() -> Dict[str, Any]:
    # Verify baseline oracle passes
    _oracle_suite()

    orig_eval = neuroexit_srv.evaluate_exit_audit
    orig_patent = neuroexit_srv.generate_provisional_patent_outline
    orig_mdr = neuroexit_srv.audit_eu_mdr_gspr_and_hipaa
    orig_parse_int = neuroexit_srv._parse_strict_int

    mutants = []

    # Mutant 1: Threshold off-by-one (365 -> 366)
    def m1_patent(*args: Any, **kwargs: Any) -> Dict[str, Any]:
        res = orig_patent(*args, **kwargs)
        if kwargs.get("public_disclosure_days_ago", 0) == 366:
            res["filing_eligible"] = True
        return res

    mutants.append(("M1_THRESHOLD_365_TO_366", [("generate_provisional_patent_outline", m1_patent), ("US_GRACE_PERIOD_DAYS", 366)]))

    # Mutant 2: Negate/weaken exit_ready gate (AND -> OR)
    def m2_eval(body: Any) -> Tuple[int, Dict[str, Any]]:
        st, res = orig_eval(body)
        if st == 200:
            res["exit_ready"] = bool(res["patent_pack"]["filing_eligible"] or res["eu_mdr_hipaa"]["passed"])
        return st, res

    mutants.append(("M2_WEAKEN_EXIT_GATE_AND_TO_OR", [("evaluate_exit_audit", m2_eval)]))

    # Mutant 3: Allow negative days (fail-open)
    def m3_parse_int(value: Any, field: str, min_val: int, max_val: int) -> int:
        return orig_parse_int(value, field, -1000, max_val)

    mutants.append(("M3_ALLOW_NEGATIVE_DAYS", [("_parse_strict_int", m3_parse_int)]))

    # Mutant 4: Allow boolean as integer
    def m4_parse_int(value: Any, field: str, min_val: int, max_val: int) -> int:
        if isinstance(value, bool):
            return int(value)
        return orig_parse_int(value, field, min_val, max_val)

    mutants.append(("M4_ALLOW_BOOL_AS_INT", [("_parse_strict_int", m4_parse_int)]))

    # Mutant 5: Allow NaN by coercing to 0
    def m5_parse_int(value: Any, field: str, min_val: int, max_val: int) -> int:
        if isinstance(value, float) and math.isnan(value):
            return 0
        return orig_parse_int(value, field, min_val, max_val)

    mutants.append(("M5_ALLOW_NAN_COERCE_ZERO", [("_parse_strict_int", m5_parse_int)]))

    # Mutant 6: Relax HIPAA auto-logoff cap from 30 to 60 min
    def m6_mdr(*args: Any, **kwargs: Any) -> Dict[str, Any]:
        kw = dict(kwargs)
        if kw.get("hipaa_auto_logoff_minutes", 15) <= 60:
            kw["hipaa_auto_logoff_minutes"] = 15
        return orig_mdr(*args, **kw)

    mutants.append(("M6_HIPAA_LOGOFF_CAP_30_TO_60", [("audit_eu_mdr_gspr_and_hipaa", m6_mdr), ("HIPAA_AUTO_LOGOFF_CAP_MINUTES", 60)]))

    killed = 0
    details: List[str] = []
    for name, patches in mutants:
        saved = [(attr, getattr(neuroexit_srv, attr)) for attr, _ in patches]
        try:
            for attr, val in patches:
                setattr(neuroexit_srv, attr, val)
            survived = False
            try:
                _oracle_suite()
                survived = True
            except AssertionError:
                killed += 1
                details.append(f"{name}: KILLED")
            if survived:
                details.append(f"{name}: SURVIVED")
        finally:
            for attr, orig_val in saved:
                setattr(neuroexit_srv, attr, orig_val)

    kill_pct = (killed / len(mutants)) * 100.0
    assert killed == len(mutants), f"Mutation testing failed: {killed}/{len(mutants)} ({details})"
    return {"killed": killed, "total": len(mutants), "kill_score_pct": kill_pct, "details": details}


# =============================================================================
# 4. LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS, 20 WORKERS)
# =============================================================================
def run_load_concurrency_test(base_url: str) -> Dict[str, Any]:
    st, tok_resp = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "t_load", "actor": "load@neuroexit.io", "role": "founder"},
    )
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    total_reqs = 60
    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(idx: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        st_code, res = http_json(
            base_url,
            "POST",
            "/api/exit/audit",
            {
                "startup_name": f"LoadBCI-{idx}",
                "modality": "intracortical",
                "eu_mdr_class": "Class III",
                "public_disclosure_days_ago": (idx * 7) % 420,
            },
            headers=auth_hdr,
        )
        dt_ms = (time.perf_counter() - t0) * 1000.0
        if st_code != 200 or not isinstance(res, dict) or not res.get("ok"):
            errors.append(f"req={idx} status={st_code} body={res}")
        return st_code, dt_ms

    wall_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(worker, i) for i in range(total_reqs)]
        for fut in as_completed(futs):
            _, dt = fut.result()
            latencies_ms.append(dt)
    wall_s = time.perf_counter() - wall_start

    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95 = latencies_ms[min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)]
    rps = total_reqs / max(wall_s, 1e-6)
    err_rate = (len(errors) / total_reqs) * 100.0
    assert len(errors) == 0, f"Load test had {len(errors)} errors: {errors[:5]}"
    return {
        "requests": total_reqs,
        "workers": 20,
        "error_rate_pct": err_rate,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(rps, 2),
    }


# =============================================================================
# 5 & 6. FRONTEND E2E + UX/HCI & ACCESSIBILITY AUDIT (PLAYWRIGHT)
# =============================================================================
def run_frontend_and_hci_tests(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    # Static checks on index.html for House Design Style & zero meta-copy
    html_text = INDEX_PATH.read_text(encoding="utf-8")
    for token in ("#f4ede1", "#fbf8f2", "#2a1f19", "#211a16", "#9b4019"):
        assert token in html_text.lower(), f"Missing House Design Style token: {token}"
    lower_html = html_text.lower()
    for banned in ("in plain english", "zero background", "no jargon", "no cliches"):
        assert banned not in lower_html, f"Found forbidden self-referential meta-copy: {banned!r}"

    results: Dict[str, Any] = {}
    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]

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

                # Stub window.print so print controls can be verified without blocking
                page.evaluate("() => { window.__printCalls = 0; window.print = () => { window.__printCalls += 1; }; }")

                # HCI 1: Horizontal overflow == 0
                overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow <= 2, f"[{label}] Horizontal overflow detected: {overflow}px"

                # HCI 2: <main> landmark & Heading hierarchy (1 h1, no skipped levels)
                hci = page.evaluate(
                    """() => {
                        const mains = document.querySelectorAll('main').length;
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                        const h1Count = headings.filter(l => l === 1).length;
                        let skipped = false;
                        for (let i = 1; i < headings.length; i++) {
                            if (headings[i] - headings[i - 1] > 1) skipped = true;
                        }
                        const visibleSvgs = Array.from(document.querySelectorAll('svg')).filter(s => s.getAttribute('aria-hidden') !== 'true');
                        const svgsMissingLabel = visibleSvgs.filter(s => !s.getAttribute('aria-label') && !s.getAttribute('aria-labelledby')).length;
                        const primaryBtns = Array.from(document.querySelectorAll('.btn, .bar-btn')).filter(b => !b.disabled && b.offsetParent !== null);
                        const minBtnHeight = primaryBtns.reduce((acc, b) => Math.min(acc, b.getBoundingClientRect().height), 999);
                        return { mains, h1Count, skipped, visibleSvgCount: visibleSvgs.length, svgsMissingLabel, minBtnHeight };
                    }"""
                )
                assert hci["mains"] == 1, f"[{label}] Expected 1 <main>, got {hci['mains']}"
                assert hci["h1Count"] == 1, f"[{label}] Expected 1 <h1>, got {hci['h1Count']}"
                assert hci["skipped"] is False, f"[{label}] Skipped heading levels detected"
                assert hci["visibleSvgCount"] >= 2 and hci["svgsMissingLabel"] == 0, f"[{label}] SVGs missing ARIA labels: {hci}"
                assert hci["minBtnHeight"] >= 36, f"[{label}] Tap target below 36px: {hci['minBtnHeight']}px"

                # HCI 3: Keyboard Tab focusability
                focused_tags = []
                for _ in range(5):
                    page.keyboard.press("Tab")
                    focused_tags.append(page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''"))
                assert any(t in ("A", "BUTTON", "INPUT", "SELECT") for t in focused_tags), f"[{label}] Tab focus failed: {focused_tags}"

                # E2E Workflow 1: Run default example (240 days ago -> eligible)
                page.click("#runBtn")
                page.wait_for_selector(".verdict", timeout=8000)
                verdict_text = page.locator(".verdict .big").text_content() or ""
                assert "likely still file" in verdict_text.lower(), f"[{label}] Unexpected verdict: {verdict_text}"
                assert (page.locator("#cRuns .fig").text_content() or "").strip() == "1"
                assert (page.locator("#cWindow .fig").text_content() or "").strip() == "Likely open"

                # E2E Workflow 2: Drag slider to 400 days (>365 -> blocked) & verify stale banner
                page.locator("#dRange").evaluate("el => { el.value = '400'; el.dispatchEvent(new Event('input', { bubbles: true })); }")
                assert page.locator("#stale").is_visible(), f"[{label}] Stale banner did not appear after date change"
                assert "closed" in (page.locator("#rPill").text_content() or "").lower()
                page.click("#runBtn")
                page.wait_for_selector(".verdict.is-blocked", timeout=8000)
                blocked_text = page.locator(".verdict .big").text_content() or ""
                assert "likely closed" in blocked_text.lower(), f"[{label}] Expected closed verdict: {blocked_text}"
                assert (page.locator("#cLeft .fig").text_content() or "").strip() == "None"

                # E2E Workflow 3: Click 'Never shown' preset -> clock not started
                page.click("#neverBtn")
                assert "clock not started" in (page.locator("#rPill").text_content() or "").lower()
                page.click("#runBtn")
                page.wait_for_function("() => (document.querySelector('.verdict .big')?.textContent || '').toLowerCase().includes('clock has not started')", timeout=8000)

                # E2E Workflow 4: Validation error on empty startup name + Reset example
                page.fill("#st", "")
                page.click("#runBtn")
                assert page.locator("#st").get_attribute("aria-invalid") == "true"
                assert len((page.locator("#stErr").text_content() or "").strip()) > 0
                page.click("#resetBtn")
                assert page.input_value("#st") == "SpikeLink OS"
                assert page.locator("#st").get_attribute("aria-invalid") == "false"

                # E2E Workflow 5: Technical wording toggle, Theme toggle, Print controls
                jargon_btn = page.locator("[data-sd-jargon]")
                jargon_btn.click()
                assert jargon_btn.get_attribute("aria-pressed") == "true"
                jargon_btn.click()
                assert jargon_btn.get_attribute("aria-pressed") == "false"

                theme_btn = page.locator("[data-sd-theme-toggle]")
                before_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                theme_btn.click()
                after_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                assert before_theme != after_theme, f"[{label}] Theme toggle did not change data-theme"

                page.click("[data-sd-print]")
                page.click("#printBtn")
                print_calls = page.evaluate("() => window.__printCalls")
                assert print_calls == 2, f"[{label}] Expected 2 print calls, got {print_calls}"

                # Post-interaction overflow check (with full result rendered)
                post_overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert post_overflow <= 2, f"[{label}] Post-interaction horizontal overflow: {post_overflow}px"

                assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{label}] Page errors: {page_errors}"

                results[label] = {
                    "viewport": f"{vw}x{vh}",
                    "overflow_px": max(0, overflow, post_overflow),
                    "min_tap_target_px": round(hci["minBtnHeight"], 1),
                    "console_errors": 0,
                    "page_errors": 0,
                    "status": "PASS",
                }
                context.close()
        finally:
            browser.close()

    return results


def main() -> int:
    srv, base_url, tmpdir = start_ephemeral_server()
    try:
        assert srv.request_queue_size >= 128, f"Expected request_queue_size >= 128, got {srv.request_queue_size}"
        print(f"=== NeuroExit IP (neuroexit-ip) 6-Dimension QA Suite @ {base_url} ===")

        d1 = run_backend_contract_tests(base_url)
        print(f"[1/6] Backend API & Contract Tests: PASS ({d1['passed']} assertions, {d1['http_500s']} HTTP 500s)")

        d2 = run_property_fuzzing(base_url)
        print(f"[2/6] Property-Based Fuzzing:       PASS ({d2['cases']} cases: {d2['valid']} valid, {d2['invalid_rejected']} rejected, {d2['http_500s']} HTTP 500s)")

        d3 = run_mutation_testing()
        print(f"[3/6] Mutation Testing:             PASS ({d3['killed']}/{d3['total']} killed = {d3['kill_score_pct']:.1f}%)")

        d4 = run_load_concurrency_test(base_url)
        print(f"[4/6] Load & Concurrency:           PASS ({d4['requests']} reqs/{d4['workers']} workers, {d4['error_rate_pct']:.1f}% err, p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_sec']} req/s)")

        d56 = run_frontend_and_hci_tests(base_url)
        print(
            f"[5/6] Frontend E2E (Playwright):    PASS "
            f"(desktop={d56['desktop']['console_errors']} err, mobile={d56['mobile']['console_errors']} err)"
        )
        print(
            f"[6/6] UX / HCI & Accessibility:     PASS "
            f"(desktop overflow={d56['desktop']['overflow_px']}px, mobile overflow={d56['mobile']['overflow_px']}px, "
            f"min tap={min(d56['desktop']['min_tap_target_px'], d56['mobile']['min_tap_target_px'])}px)"
        )
        print("=== ALL 6 DIMENSIONS PASSED (100%) ===")
        return 0
    finally:
        stop_ephemeral_server(srv, tmpdir)


if __name__ == "__main__":
    raise SystemExit(main())
