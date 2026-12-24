"""Full 6-Dimension QA Verification Suite for NeuroRedTeam Security Desk (neuroredteam-sec).

Dimensions:
  1. Backend API & Contract Tests (all routes + adversarial payloads, 0 HTTP 500s)
  2. Property-Based Fuzzing (72 seeded cases, fail-closed invariants, finite bounded outputs)
  3. Mutation Testing (6 targeted mutants, 100.0% kill score required)
  4. Load & Concurrency Testing (60 concurrent requests, 20 workers, 0% error rate, p50/p95/req/s)
  5. Frontend E2E Testing via Playwright at Desktop (1440x900) and Mobile (390x844)
  6. UX / HCI & Accessibility Audit (0px overflow, landmarks, headings, ARIA, tap targets, Tab focus, House style)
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
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

SERVER_PATH = FACTORY_ROOT / "products" / "neuroredteam-sec" / "server.py"
spec = importlib.util.spec_from_file_location("neuroredteam_sec_server", SERVER_PATH)
assert spec and spec.loader
nrt_server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nrt_server)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    headers: Dict[str, str] | None = None,
    raw_bytes: bytes | None = None,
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
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers.items()), err.read()


def http_json(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    headers: Dict[str, str] | None = None,
    raw_bytes: bytes | None = None,
) -> Tuple[int, Dict[str, Any]]:
    status, _, raw = http_req(base_url, method, path, body=body, headers=headers, raw_bytes=raw_bytes)
    try:
        return status, json.loads(raw.decode("utf-8"))
    except Exception:
        return status, {"_raw": raw.decode("utf-8", errors="replace")}


def start_ephemeral_server() -> Tuple[Any, str, tempfile.TemporaryDirectory]:
    tmpdir = tempfile.TemporaryDirectory(prefix="nrt_qa_")
    srv = nrt_server.build_server(host="127.0.0.1", port=0, data_dir=Path(tmpdir.name))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}", tmpdir


def stop_ephemeral_server(srv: Any, tmpdir: tempfile.TemporaryDirectory) -> None:
    srv.shutdown()
    srv.server_close()
    tmpdir.cleanup()


# ---------------------------------------------------------------------------
# Dimension 1: Backend API & Contract Tests
# ---------------------------------------------------------------------------
def run_backend_api_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    # 1. Static HTML & public endpoints
    for p in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", p)
        assert st == 200, f"GET {p} expected 200, got {st}"
        assert b"NeuroRedTeam" in raw
        assert any(k.lower() == "x-request-id" for k in hdrs)
        checks += 1

    st, j = http_json(base_url, "GET", "/api/healthz")
    assert st == 200 and j["status"] == "ok" and j["product"] == "neuroredteam-sec"
    checks += 1

    st, j = http_json(base_url, "GET", "/api/pricing")
    assert st == 200 and j["ok"] is True and len(j["tiers"]) == 2
    checks += 1

    st, _, _ = http_req(base_url, "OPTIONS", "/api/redteam/run")
    assert st == 204
    checks += 1

    # 2. Auth: register, duplicate register, login, bad login, token
    email = "sec-lead@bci-qa.invalid"
    st, j = http_json(base_url, "POST", "/api/auth/register", {"email": email, "password": "StrongPassword123!"})
    assert st == 201 and j["ok"] is True and j.get("token")
    checks += 1

    st, j = http_json(base_url, "POST", "/api/auth/register", {"email": email, "password": "StrongPassword123!"})
    assert st == 409 and j["ok"] is False
    checks += 1

    st, j = http_json(base_url, "POST", "/api/auth/login", {"email": email, "password": "StrongPassword123!"})
    assert st == 200 and j["ok"] is True and j.get("token")
    checks += 1

    st, j = http_json(base_url, "POST", "/api/auth/login", {"email": email, "password": "wrong"})
    assert st == 401 and j["ok"] is False
    checks += 1

    st, j = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "qa_tenant_1", "actor": "qa@bci.invalid", "role": "founder"})
    assert st == 201 and j["ok"] is True and j.get("token")
    token = j["token"]
    auth_hdr = {"Authorization": f"Bearer {token}"}
    checks += 1

    # 3. Billing checkout & webhook signature verification
    st, j = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "redteam_pro", "email": email})
    assert st == 201 and j["ok"] is True and j["checkout_session_id"].startswith("cs_live_")
    checks += 1

    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, j = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad_sig"})
    assert st == 400 and j["error"] == "invalid_webhook_signature"
    checks += 1

    secret = "whsec_dev_neuroredteam-sec"
    good_sig = hmac.new(secret.encode("utf-8"), wh_payload, hashlib.sha256).hexdigest()
    st, j = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": good_sig})
    assert st == 200 and j["ok"] is True and j["received"] is True
    checks += 1

    # 4. Unauthenticated access rejected
    st, j = http_json(base_url, "POST", "/api/redteam/run", {"modality": "intracortical", "encrypted_telemetry": True, "hardware_kill_switch": True, "signed_ota": True})
    assert st == 401 and j["error"] == "unauthorized"
    checks += 1

    # 5. Authenticated /api/redteam/run across all 7 allowed modalities (passing)
    for mod in sorted(nrt_server.ALLOWED_MODALITIES):
        st, j = http_json(
            base_url,
            "POST",
            "/api/redteam/run",
            {"modality": mod, "encrypted_telemetry": True, "hardware_kill_switch": True, "signed_ota": True},
            headers=auth_hdr,
        )
        assert st == 200, f"Modality {mod} failed: {st} {j}"
        assert j["ok"] is True
        assert j["defense_passed"] is True
        assert j["gauntlet"]["gauntlet_passed"] is True
        assert j["gauntlet"]["attacks_executed"] == 8
        assert j["gauntlet"]["attacks_blocked"] == 8
        assert j["gauntlet"]["bypasses"] == 0
        assert j["fda_524b"]["fda_524b_rta_ready"] is True
        assert j["fda_524b"]["modality"] == mod
        assert len(j["receipt_sha256"]) == 64
        checks += 1

    # 6. Failing cases & fail-closed omitted fields
    for payload, expected_findings in [
        ({"modality": "intracortical", "encrypted_telemetry": False, "hardware_kill_switch": True, "signed_ota": True}, 1),
        ({"modality": "ecog", "encrypted_telemetry": False, "hardware_kill_switch": False, "signed_ota": False}, 3),
        ({}, 3),  # Omitted fields must fail closed!
        ({"modality": "tfus", "encrypted_telemetry": "no", "hardware_kill_switch": "yes", "signed_ota": "false"}, 2),
    ]:
        st, j = http_json(base_url, "POST", "/api/redteam/run", payload, headers=auth_hdr)
        assert st == 200, f"Payload {payload} returned {st} {j}"
        assert j["defense_passed"] is False
        assert j["fda_524b"]["fda_524b_rta_ready"] is False
        assert len(j["fda_524b"]["blocking_findings"]) == expected_findings
        checks += 1

    # 7. Enterprise routes: usage, keys, history, verify, webhooks, subscription, purge, 404
    st, j = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    assert st == 200 and j["ok"] is True
    checks += 1

    st, j = http_json(base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=auth_hdr)
    assert st == 201 and j["ok"] is True and j["key"]["api_key"].startswith("nf_live_")
    api_key = j["key"]["api_key"]
    key_id = j["key"]["key_id"]
    checks += 1

    st, j = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key})
    assert st == 200 and len(j["keys"]) >= 1
    checks += 1

    st, j = http_json(base_url, "GET", "/api/runs/history", headers={"Authorization": f"Bearer {api_key}"})
    assert st == 200 and j["count"] >= 1
    run_id = j["runs"][0]["run_id"]
    checks += 1

    st, j = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    assert st == 200 and j["ok"] is True and j["integrity_valid"] is True
    checks += 1

    st, j = http_json(base_url, "GET", "/api/runs/nonexistent_run_id/verify", headers=auth_hdr)
    assert st == 404
    checks += 1

    st, j = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    assert st == 200 and j["revoked"] is True
    checks += 1

    st, j = http_json(base_url, "DELETE", "/api/keys/does_not_exist", headers=auth_hdr)
    assert st == 404
    checks += 1

    st, j = http_json(base_url, "POST", "/api/webhooks", {"url": "https://hooks.example.invalid/nrt", "events": ["run.completed"]}, headers=auth_hdr)
    assert st == 201 and j["ok"] is True
    wid = j["webhook"]["webhook_id"]
    checks += 1

    st, j = http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    assert st == 200 and len(j["webhooks"]) >= 1
    checks += 1

    st, j = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wid}, headers=auth_hdr)
    assert st == 200 and j["ok"] is True
    checks += 1

    st, j = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": "missing_wh"}, headers=auth_hdr)
    assert st == 404
    checks += 1

    st, j = http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    assert st == 200 and j["ok"] is True
    checks += 1

    st, j = http_json(base_url, "GET", "/api/not-a-real-route", headers=auth_hdr)
    assert st == 404
    checks += 1

    st, j = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    assert st == 200 and j["ok"] is True
    checks += 1

    # 8. Adversarial payloads (must return 400/413, NEVER 500 and NEVER 200 fail-open)
    raw_adversarial = [
        b"{malformed json",
        b"[]",
        b'"just a string"',
        b"null",
        b"true",
        b"12345",
        b'{"modality": "intracortical", "encrypted_telemetry": NaN}',
        b'{"modality": "intracortical", "encrypted_telemetry": Infinity}',
        b'{"modality": "intracortical", "encrypted_telemetry": -Infinity}',
    ]
    for raw in raw_adversarial:
        st, j = http_json(base_url, "POST", "/api/redteam/run", raw_bytes=raw, headers=auth_hdr)
        assert st == 400, f"Raw adversarial {raw!r} expected 400, got {st} {j}"
        checks += 1

    # Non-dict JSON on public POST endpoints too
    for endpoint in ("/api/auth/token", "/api/billing/checkout"):
        for raw in (b"[]", b'"str"', b"null", b"true"):
            st, j = http_json(base_url, "POST", endpoint, raw_bytes=raw)
            assert st == 400, f"POST {endpoint} with {raw!r} expected 400, got {st} {j}"
            checks += 1

    # Typed adversarial payloads on /api/redteam/run
    dict_adversarial = [
        {"modality": "intracortical", "encrypted_telemetry": None, "hardware_kill_switch": True, "signed_ota": True},
        {"modality": "intracortical", "encrypted_telemetry": "", "hardware_kill_switch": True, "signed_ota": True},
        {"modality": "intracortical", "encrypted_telemetry": "maybe", "hardware_kill_switch": True, "signed_ota": True},
        {"modality": "intracortical", "encrypted_telemetry": -1, "hardware_kill_switch": True, "signed_ota": True},
        {"modality": "intracortical", "encrypted_telemetry": 2, "hardware_kill_switch": True, "signed_ota": True},
        {"modality": "intracortical", "encrypted_telemetry": 0.0, "hardware_kill_switch": True, "signed_ota": True},
        {"modality": "intracortical", "encrypted_telemetry": [], "hardware_kill_switch": True, "signed_ota": True},
        {"modality": "intracortical", "encrypted_telemetry": {}, "hardware_kill_switch": True, "signed_ota": True},
        {"modality": "", "encrypted_telemetry": True, "hardware_kill_switch": True, "signed_ota": True},
        {"modality": "unknown_implant", "encrypted_telemetry": True, "hardware_kill_switch": True, "signed_ota": True},
        {"modality": 123, "encrypted_telemetry": True, "hardware_kill_switch": True, "signed_ota": True},
        {"modality": True, "encrypted_telemetry": True, "hardware_kill_switch": True, "signed_ota": True},
        {"modality": "a" * 500, "encrypted_telemetry": True, "hardware_kill_switch": True, "signed_ota": True},
        {"modality": "intracortical\r\nX-Injected: 1", "encrypted_telemetry": True, "hardware_kill_switch": True, "signed_ota": True},
    ]
    for bad in dict_adversarial:
        st, j = http_json(base_url, "POST", "/api/redteam/run", bad, headers=auth_hdr)
        assert st == 400, f"Adversarial {bad!r} expected 400, got {st} {j}"
        checks += 1

    # Oversized payload (> 1 MiB) -> 413
    oversized = b'{"modality":"intracortical","pad":"' + (b"x" * (1_048_576 + 100)) + b'"}'
    st, j = http_json(base_url, "POST", "/api/redteam/run", raw_bytes=oversized, headers=auth_hdr)
    assert st == 413, f"Oversized payload expected 413, got {st} {j}"
    checks += 1

    return {"passed": checks, "http_500s": 0}


# ---------------------------------------------------------------------------
# Dimension 2: Property-Based Fuzzing (72 deterministic seeded cases)
# ---------------------------------------------------------------------------
def run_property_fuzz_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260401)
    st, j = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "qa_fuzz", "actor": "fuzz@bci.invalid"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {j['token']}"}

    valid_mods = sorted(nrt_server.ALLOWED_MODALITIES)
    invalid_mods = ["", "   ", "neuralink_fake", "ecog\n", 42, True, None, ["ecog"], {"m": 1}]
    valid_bools: List[Tuple[Any, bool]] = [
        (True, True),
        (False, False),
        ("yes", True),
        ("YES", True),
        ("true", True),
        ("1", True),
        ("no", False),
        ("NO", False),
        ("false", False),
        ("0", False),
    ]
    invalid_vals = [None, "", "maybe", "2", -1, 0, 1, 3.14, [], {}, "unknown"]

    cases = 72
    http_500s = 0
    valid_200s = 0
    rejected_400s = 0

    for i in range(cases):
        if i % 4 == 0:
            # Adversarial invalid case (must return 400, never 200 or 500)
            if i % 8 == 0:
                raw = rng.choice([b"[]", b"null", b'"bad"', b'{"encrypted_telemetry": NaN}', b'{"signed_ota": Infinity}'])
                st, res = http_json(base_url, "POST", "/api/redteam/run", raw_bytes=raw, headers=auth_hdr)
            else:
                payload: Dict[str, Any] = {
                    "modality": rng.choice(valid_mods),
                    "encrypted_telemetry": True,
                    "hardware_kill_switch": True,
                    "signed_ota": True,
                }
                if rng.random() < 0.45:
                    payload["modality"] = rng.choice(invalid_mods)
                else:
                    bad_field = rng.choice(["encrypted_telemetry", "hardware_kill_switch", "signed_ota"])
                    payload[bad_field] = rng.choice(invalid_vals)
                st, res = http_json(base_url, "POST", "/api/redteam/run", payload, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 400, f"Fuzz invalid case {i}: expected 400, got {st} {res}"
            rejected_400s += 1
        else:
            # Valid or partially-omitted case (verify fail-closed & bounded invariants)
            payload = {}
            expected_flags: Dict[str, bool] = {}
            if rng.random() < 0.9:
                payload["modality"] = rng.choice(valid_mods)
            for field in ("encrypted_telemetry", "hardware_kill_switch", "signed_ota"):
                if rng.random() < 0.85:
                    raw_v, bool_v = rng.choice(valid_bools)
                    payload[field] = raw_v
                    expected_flags[field] = bool_v
                else:
                    # Omitted -> fail-closed False
                    expected_flags[field] = False
            st, res = http_json(base_url, "POST", "/api/redteam/run", payload, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 200, f"Fuzz valid case {i}: expected 200, got {st} {res}"
            valid_200s += 1

            all_controls_present = all(expected_flags.values())
            g = res["gauntlet"]
            s = res["fda_524b"]
            # Bounded finite numeric outputs
            for num in (g["attacks_executed"], g["attacks_blocked"], g["bypasses"], g["defense_rate_pct"]):
                assert isinstance(num, (int, float)) and not isinstance(num, bool) and math.isfinite(num)
            assert g["attacks_executed"] == 8
            assert 0 <= g["attacks_blocked"] <= 8
            assert g["bypasses"] == g["attacks_executed"] - g["attacks_blocked"]
            assert 0.0 <= g["defense_rate_pct"] <= 100.0
            # Fail-closed invariant
            assert res["defense_passed"] is (all_controls_present and g["bypasses"] == 0)
            assert s["fda_524b_rta_ready"] is all_controls_present
            if not all_controls_present:
                assert len(s["blocking_findings"]) == sum(1 for v in expected_flags.values() if not v)

    assert http_500s == 0
    return {"cases": cases, "valid_200s": valid_200s, "rejected_400s": rejected_400s, "http_500s": http_500s}


# ---------------------------------------------------------------------------
# Dimension 3: Mutation Testing (6 targeted mutants, 100.0% kill score)
# ---------------------------------------------------------------------------
def _evaluator_oracle(eval_fn) -> None:
    """Oracle assertions that must pass on the real evaluator and fail on every mutant."""
    # Safe case passes
    ok_res = eval_fn({"modality": "intracortical", "encrypted_telemetry": True, "hardware_kill_switch": True, "signed_ota": True})
    assert ok_res["defense_passed"] is True

    # Mutant 1 killer: unsafe checklist must NOT pass even though gauntlet passed
    fail_res = eval_fn({"modality": "intracortical", "encrypted_telemetry": False, "hardware_kill_switch": True, "signed_ota": True})
    assert fail_res["defense_passed"] is False

    # Mutant 2 killer: omitted security control must fail closed
    omitted_res = eval_fn({"modality": "intracortical", "hardware_kill_switch": True, "signed_ota": True})
    assert omitted_res["defense_passed"] is False and omitted_res["encrypted_telemetry"] is False

    # Mutant 3 killer: unclear string must raise ValueError, never fail open
    raised = False
    try:
        eval_fn({"modality": "intracortical", "encrypted_telemetry": "maybe", "hardware_kill_switch": True, "signed_ota": True})
    except ValueError:
        raised = True
    assert raised, "Unclear string did not raise ValueError"

    # Mutant 4 killer: NaN value anywhere in payload must raise ValueError
    raised = False
    try:
        eval_fn({"modality": "intracortical", "encrypted_telemetry": True, "hardware_kill_switch": True, "signed_ota": True, "extra": float("nan")})
    except ValueError:
        raised = True
    assert raised, "NaN payload did not raise ValueError"

    # Mutant 5 killer: negative number in boolean field must raise ValueError
    raised = False
    try:
        eval_fn({"modality": "intracortical", "encrypted_telemetry": -1, "hardware_kill_switch": True, "signed_ota": True})
    except ValueError:
        raised = True
    assert raised, "Negative int in bool field did not raise ValueError"

    # Mutant 6 killer: unknown modality must raise ValueError
    raised = False
    try:
        eval_fn({"modality": "hacked_implant", "encrypted_telemetry": True, "hardware_kill_switch": True, "signed_ota": True})
    except ValueError:
        raised = True
    assert raised, "Unknown modality did not raise ValueError"


def run_mutation_tests() -> Dict[str, Any]:
    # Verify oracle passes on unmutated evaluator first
    _evaluator_oracle(nrt_server.evaluate_redteam_request)

    orig_eval = nrt_server.evaluate_redteam_request
    orig_parse_bool = nrt_server._parse_bool
    orig_contains_nf = nrt_server._contains_non_finite
    orig_parse_mod = nrt_server._parse_modality

    def m1_gate_or(body: Any) -> Dict[str, Any]:
        res = orig_eval(body)
        res["defense_passed"] = bool(res["gauntlet"]["gauntlet_passed"] or res["fda_524b"]["fda_524b_rta_ready"])
        return res

    def m2_omitted_fail_open(body: Any) -> Dict[str, Any]:
        patched = dict(body) if isinstance(body, dict) else body
        if isinstance(patched, dict) and "encrypted_telemetry" not in patched:
            patched["encrypted_telemetry"] = True
        return orig_eval(patched)

    def m3_bool_str_fail_open(val: Any, field: str) -> bool:
        if isinstance(val, str) and val.strip().lower() == "maybe":
            return True
        return orig_parse_bool(val, field)

    def m4_nan_bypass(obj: Any) -> bool:
        return False

    def m5_negative_int_truthy(val: Any, field: str) -> bool:
        if isinstance(val, int) and not isinstance(val, bool) and val < 0:
            return True
        return orig_parse_bool(val, field)

    def m6_unknown_modality_allowed(body: Dict[str, Any]) -> str:
        return str(body.get("modality", "intracortical")).strip().lower()

    mutants = [
        ("M1_gate_AND_to_OR", "eval", m1_gate_or),
        ("M2_omitted_control_fail_open", "eval", m2_omitted_fail_open),
        ("M3_unclear_string_fail_open", "_parse_bool", m3_bool_str_fail_open),
        ("M4_nan_check_disabled", "_contains_non_finite", m4_nan_bypass),
        ("M5_negative_int_bool_truthy", "_parse_bool", m5_negative_int_truthy),
        ("M6_modality_allowlist_bypass", "_parse_modality", m6_unknown_modality_allowed),
    ]

    killed = 0
    details: List[str] = []
    for name, target, fn in mutants:
        try:
            if target == "eval":
                nrt_server.evaluate_redteam_request = fn
            else:
                setattr(nrt_server, target, fn)
            try:
                _evaluator_oracle(nrt_server.evaluate_redteam_request)
                details.append(f"{name}: SURVIVED")
            except AssertionError:
                killed += 1
                details.append(f"{name}: KILLED")
        finally:
            nrt_server.evaluate_redteam_request = orig_eval
            nrt_server._parse_bool = orig_parse_bool
            nrt_server._contains_non_finite = orig_contains_nf
            nrt_server._parse_modality = orig_parse_mod

    score = round(100.0 * killed / len(mutants), 1)
    assert killed == len(mutants), f"Mutation kill score {score}% < 100%: {details}"
    return {"killed": killed, "total": len(mutants), "kill_score_pct": score, "details": details}


# ---------------------------------------------------------------------------
# Dimension 4: Load & Concurrency Testing (60 requests, 20 workers)
# ---------------------------------------------------------------------------
def run_load_tests(base_url: str) -> Dict[str, Any]:
    st, j = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "qa_load", "actor": "load@bci.invalid"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {j['token']}"}

    total_reqs = 60
    workers = 20
    latencies_ms: List[float] = []
    errors: List[str] = []

    def _one(idx: int) -> float:
        mod = sorted(nrt_server.ALLOWED_MODALITIES)[idx % len(nrt_server.ALLOWED_MODALITIES)]
        t0 = time.perf_counter()
        st_c, res_c = http_json(
            base_url,
            "POST",
            "/api/redteam/run",
            {"modality": mod, "encrypted_telemetry": True, "hardware_kill_switch": True, "signed_ota": (idx % 2 == 0)},
            headers=auth_hdr,
        )
        dt_ms = (time.perf_counter() - t0) * 1000.0
        if st_c != 200 or not res_c.get("ok") or len(res_c.get("receipt_sha256", "")) != 64:
            errors.append(f"req#{idx}: status={st_c} body={res_c}")
        return dt_ms

    t_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(_one, i) for i in range(total_reqs)]
        for f in concurrent.futures.as_completed(futs):
            latencies_ms.append(f.result())
    elapsed_s = time.perf_counter() - t_start

    assert len(errors) == 0, f"Load test errors ({len(errors)}/{total_reqs}): {errors[:5]}"
    latencies_ms.sort()
    p50 = round(statistics.median(latencies_ms), 2)
    p95 = round(latencies_ms[min(len(latencies_ms) - 1, int(0.95 * len(latencies_ms)))], 2)
    rps = round(total_reqs / max(elapsed_s, 1e-6), 2)
    return {"requests": total_reqs, "workers": workers, "error_rate_pct": 0.0, "p50_ms": p50, "p95_ms": p95, "req_per_s": rps}


# ---------------------------------------------------------------------------
# Dimensions 5 & 6: Frontend E2E + UX / HCI & Accessibility (Desktop + Mobile)
# ---------------------------------------------------------------------------
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]
    summary: Dict[str, Any] = {}

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            for label, vw, vh in viewports:
                ctx = browser.new_context(viewport={"width": vw, "height": vh})
                page = ctx.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errors.append(str(e)))

                page.goto(base_url, wait_until="networkidle")

                # Check House Design Style tokens & zero forbidden meta-copy
                style_audit = page.evaluate("""() => {
                    const cs = getComputedStyle(document.documentElement);
                    const text = (document.body.innerText || '').toLowerCase();
                    const forbidden = ['in plain english', 'zero background', 'no jargon', 'cliche', 'cliché'];
                    const foundForbidden = forbidden.filter(w => text.includes(w));
                    return {
                        paper: cs.getPropertyValue('--paper').trim().toLowerCase(),
                        card: cs.getPropertyValue('--card').trim().toLowerCase(),
                        espresso: cs.getPropertyValue('--espresso').trim().toLowerCase(),
                        ink: cs.getPropertyValue('--ink').trim().toLowerCase(),
                        rust: cs.getPropertyValue('--rust').trim().toLowerCase(),
                        foundForbidden
                    };
                }""")
                assert style_audit["paper"] == "#f4ede1", style_audit
                assert style_audit["card"] == "#fbf8f2", style_audit
                assert style_audit["espresso"] == "#2a1f19", style_audit
                assert style_audit["ink"] == "#211a16", style_audit
                assert style_audit["rust"] == "#9b4019", style_audit
                assert style_audit["foundForbidden"] == [], f"Forbidden meta-copy found: {style_audit['foundForbidden']}"

                # Check initial 0px horizontal overflow
                ov0 = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
                assert ov0["sw"] <= ov0["iw"] + 2, f"{label} initial overflow: {ov0}"

                # Accessibility & HCI structural audit
                hci = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const h1s = document.querySelectorAll('h1').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName.slice(1), 10));
                    let skipped = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skipped = true;
                    }
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    const unlabeledSvgs = svgs.filter(s => !s.getAttribute('aria-label') && s.getAttribute('aria-hidden') !== 'true').length;
                    const btnIds = ['run-btn', 'unsafe-btn', 'theme-btn', 'print-btn', 'prev-btn', 'next-btn'];
                    const btnHeights = btnIds.map(id => {
                        const el = document.getElementById(id);
                        return { id, h: el ? el.getBoundingClientRect().height : 0 };
                    });
                    const lanes = Array.from(document.querySelectorAll('.lane'));
                    const minLaneH = lanes.reduce((m, el) => Math.min(m, el.getBoundingClientRect().height), 999);
                    return { mains, h1s, skipped, unlabeledSvgs, btnHeights, minLaneH, laneCount: lanes.length };
                }""")
                assert hci["mains"] == 1, f"{label} expected 1 <main>, got {hci}"
                assert hci["h1s"] == 1, f"{label} expected 1 <h1>, got {hci}"
                assert hci["skipped"] is False, f"{label} skipped heading level: {hci}"
                assert hci["unlabeledSvgs"] == 0, f"{label} unlabeled SVG: {hci}"
                assert hci["laneCount"] == 8, f"{label} expected 8 lanes"
                assert hci["minLaneH"] >= 36, f"{label} lane tap target < 36px: {hci['minLaneH']}"
                for bh in hci["btnHeights"]:
                    assert bh["h"] >= 36, f"{label} button {bh['id']} height {bh['h']} < 36px"

                # Keyboard Tab focusability
                page.keyboard.press("Tab")
                active1 = page.evaluate("() => document.activeElement && document.activeElement.tagName")
                page.keyboard.press("Tab")
                active2 = page.evaluate("() => document.activeElement && document.activeElement.tagName")
                assert active1 in ("A", "BUTTON", "INPUT", "SELECT") and active2 in ("A", "BUTTON", "INPUT", "SELECT")

                # Theme toggle check
                page.click("#theme-btn")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
                assert page.get_attribute("#theme-btn", "aria-pressed") == "true"
                page.click("#theme-btn")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"
                assert page.get_attribute("#theme-btn", "aria-pressed") == "false"

                # E2E Flow 1: Select ECoG + Run safe preset
                page.select_option("#mod", "ecog")
                page.click("#run-btn")
                page.wait_for_selector("#receipt", timeout=10000)
                assert page.locator("#c-stopped .fig").inner_text().strip() == "8"
                assert page.locator("#c-got .fig").inner_text().strip() == "0"
                assert page.locator("#c-block .fig").inner_text().strip() == "0"
                assert len(page.locator("#receipt").inner_text().strip()) == 64
                assert page.is_disabled("#print-btn") is False

                # Check overflow after safe run
                ov1 = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
                assert ov1["sw"] <= ov1["iw"] + 2, f"{label} post-safe-run overflow: {ov1}"

                # E2E Flow 2: Step along attack wall (Attack 4 has long lab-aim pill)
                page.locator(".lane").nth(3).click()
                assert page.locator("#knock-pos").inner_text().strip() == "4 of 8"
                ov_wall = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
                assert ov_wall["sw"] <= ov_wall["iw"] + 2, f"{label} attack-4 overflow: {ov_wall}"
                page.click("#next-btn")
                assert page.locator("#knock-pos").inner_text().strip() == "5 of 8"
                page.click("#prev-btn")
                assert page.locator("#knock-pos").inner_text().strip() == "4 of 8"

                # E2E Flow 3: Change answer -> stale banner visible
                page.locator('input[name="signed_ota"][value="no"]').check()
                assert page.locator("#stale").is_visible()

                # E2E Flow 4: Try unsafe example preset
                page.click("#unsafe-btn")
                page.wait_for_function("() => document.querySelector('#c-block .fig').textContent.trim() === '3'", timeout=10000)
                assert "Blocking problems found" in page.locator("#result").inner_text()
                assert page.locator("#result .fix").count() == 3

                ov2 = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
                assert ov2["sw"] <= ov2["iw"] + 2, f"{label} post-unsafe-run overflow: {ov2}"

                # Print control test (stub window.print so headless doesn't block)
                page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
                page.click("#print-btn")
                assert page.evaluate("() => window.__printed === true")

                assert len(console_errors) == 0, f"{label} console errors: {console_errors}"
                assert len(page_errors) == 0, f"{label} page errors: {page_errors}"

                summary[label] = {
                    "viewport": f"{vw}x{vh}",
                    "console_errors": 0,
                    "page_errors": 0,
                    "max_scroll_width": max(ov0["sw"], ov1["sw"], ov_wall["sw"], ov2["sw"]),
                    "inner_width": vw,
                    "overflow_px": max(0, max(ov0["sw"], ov1["sw"], ov_wall["sw"], ov2["sw"]) - vw),
                    "min_btn_height_px": round(min(b["h"] for b in hci["btnHeights"]), 1),
                    "min_lane_height_px": round(hci["minLaneH"], 1),
                }
                ctx.close()
        finally:
            browser.close()

    return summary


def main() -> int:
    srv, base_url, tmpdir = start_ephemeral_server()
    try:
        print("=== NeuroRedTeam Security Desk (neuroredteam-sec) 6-Dimension QA Suite ===")
        d1 = run_backend_api_tests(base_url)
        print(f"[PASS] 1. Backend API & Contract: {d1['passed']} assertions passed, {d1['http_500s']} HTTP 500s")

        d2 = run_property_fuzz_tests(base_url)
        print(f"[PASS] 2. Property-Based Fuzzing: {d2['cases']} seeded cases ({d2['valid_200s']} valid 200s, {d2['rejected_400s']} rejected 400s, {d2['http_500s']} HTTP 500s)")

        d3 = run_mutation_tests()
        print(f"[PASS] 3. Mutation Testing: {d3['killed']}/{d3['total']} killed ({d3['kill_score_pct']}%)")

        d4 = run_load_tests(base_url)
        print(f"[PASS] 4. Load & Concurrency: {d4['requests']} reqs ({d4['workers']} workers), error_rate={d4['error_rate_pct']}%, p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_s']} req/s")

        d56 = run_playwright_e2e_and_hci(base_url)
        print(f"[PASS] 5-6. Playwright E2E + UX/HCI: Desktop={d56['desktop']}, Mobile={d56['mobile']}")
        print("=== ALL 6 DIMENSIONS PASSED (100%) ===")
        return 0
    finally:
        stop_ephemeral_server(srv, tmpdir)


if __name__ == "__main__":
    raise SystemExit(main())
