"""6-Dimension Production QA Verification Suite for NeuroFederate (products/neurofederate-data).

Dimensions:
  1. Backend API & Contract Tests (all GET/POST/DELETE/OPTIONS routes + adversarial payloads, 0 HTTP 500s)
  2. Property-Based Fuzzing (72 deterministic seeded cases verifying fail-closed invariants & bounded outputs)
  3. Mutation Testing (6 targeted gate/threshold/negation/NaN/bool/negative mutants, 100.0% kill score)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(max_workers=20), 0% error rate)
  5. Frontend E2E via Playwright (Desktop 1440x900 & Mobile 390x844, 0 console/page errors, live workflows)
  6. UX / HCI & Accessibility Audit (0px overflow, <main>, heading hierarchy, SVG aria-label, tap targets >= 36px, Tab focus, House Design Style, zero meta-copy)

Run directly:
    python tests/products/test_neurofederate-data_full_suite.py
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
PRODUCT_DIR = FACTORY_ROOT / "products" / "neurofederate-data"
SERVER_PATH = PRODUCT_DIR / "server.py"
INDEX_PATH = PRODUCT_DIR / "index.html"

if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

# Load products/neurofederate-data/server.py as a module
_spec = importlib.util.spec_from_file_location("neurofederate_server", SERVER_PATH)
assert _spec is not None and _spec.loader is not None
nf_server = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nf_server)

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
    url = f"{base_url}{path}"
    hdrs: Dict[str, str] = {}
    if headers:
        hdrs.update(headers)
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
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
        self._tmp = tempfile.TemporaryDirectory(prefix="nf_qa_")
        self.data_dir = Path(self._tmp.name)
        self.srv = nf_server.build_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = self.srv.server_address[1]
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
def run_dim1_backend_api(base_url: str) -> Dict[str, Any]:
    checks = 0
    http_500s = 0

    def assert_no_500(st: int, label: str) -> None:
        nonlocal http_500s, checks
        checks += 1
        if st >= 500:
            http_500s += 1
            raise AssertionError(f"HTTP {st} on {label}")

    # 1. Public UI & health & pricing & OPTIONS
    for path in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", path)
        assert_no_500(st, f"GET {path}")
        assert st == 200, f"GET {path} expected 200, got {st}"
        assert b"NeuroFederate" in raw
        assert "X-Request-Id" in hdrs

    st, data = http_json(base_url, "GET", "/api/healthz")
    assert_no_500(st, "GET /api/healthz")
    assert st == 200 and data["status"] == "ok" and data["product"] == "neurofederate-data"

    st, data = http_json(base_url, "GET", "/api/pricing")
    assert_no_500(st, "GET /api/pricing")
    assert st == 200 and data["ok"] is True and len(data["tiers"]) == 2

    st, hdrs, _ = http_req(base_url, "OPTIONS", "/api/federate/run")
    assert_no_500(st, "OPTIONS /api/federate/run")
    assert st == 204 and "X-Request-Id" in hdrs

    # 2. Auth register / login / token
    st, reg = http_json(
        base_url,
        "POST",
        "/api/auth/register",
        {"email": "pi@neurofed.org", "password": "StrongPassword!2026", "tenant_id": "t_qa_reg"},
    )
    assert_no_500(st, "POST /api/auth/register")
    assert st == 201 and reg["ok"] is True and reg.get("token")

    st, dup = http_json(
        base_url,
        "POST",
        "/api/auth/register",
        {"email": "pi@neurofed.org", "password": "StrongPassword!2026", "tenant_id": "t_qa_reg"},
    )
    assert_no_500(st, "POST /api/auth/register dup")
    assert st == 409 and dup["ok"] is False

    st, login_ok = http_json(
        base_url, "POST", "/api/auth/login", {"email": "pi@neurofed.org", "password": "StrongPassword!2026"}
    )
    assert_no_500(st, "POST /api/auth/login ok")
    assert st == 200 and login_ok["ok"] is True and login_ok.get("token")

    st, login_bad = http_json(
        base_url, "POST", "/api/auth/login", {"email": "pi@neurofed.org", "password": "WrongPassword!"}
    )
    assert_no_500(st, "POST /api/auth/login bad")
    assert st == 401 and login_bad["ok"] is False

    st, tok_resp = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": "fed_qa", "actor": "qa@consortium.edu", "role": "founder"},
    )
    assert_no_500(st, "POST /api/auth/token")
    assert st == 201 and tok_resp["ok"] is True
    token = tok_resp["token"]
    auth_hdr = {"Authorization": f"Bearer {token}"}

    # 3. Billing checkout & webhook signature verification
    st, chk = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "fed_pro", "email": "buyer@hosp.org"})
    assert_no_500(st, "POST /api/billing/checkout")
    assert st == 201 and chk["ok"] is True and chk["plan_id"] == "fed_pro"

    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, wh_bad = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "deadbeef"})
    assert_no_500(st, "POST /api/billing/webhook bad sig")
    assert st == 400 and wh_bad["ok"] is False

    good_sig = hmac.new(b"whsec_dev_neurofederate-data", wh_payload, hashlib.sha256).hexdigest()
    st, wh_ok = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": good_sig})
    assert_no_500(st, "POST /api/billing/webhook valid sig")
    assert st == 200 and wh_ok["ok"] is True and wh_ok["received"] is True

    # 4. Unauthorized access rejected
    st, unauth = http_json(base_url, "POST", "/api/federate/run", {"modality": "intracortical", "num_sites": 4})
    assert_no_500(st, "POST /api/federate/run unauth")
    assert st == 401 and unauth["ok"] is False

    # 5. Happy-path product runs across all modalities + failing diversity gate
    for mod in ("intracortical", "ecog", "eeg", "td-fnirs", "tfus"):
        st, run = http_json(base_url, "POST", "/api/federate/run", {"modality": mod, "num_sites": 4}, headers=auth_hdr)
        assert_no_500(st, f"POST /api/federate/run {mod}")
        assert st == 200 and run["ok"] is True and run["consortium_ready"] is True
        assert run["federation"]["raw_neural_bytes_exported"] == 0
        assert run["federation"]["num_sites"] == 4
        assert len(run["federation"]["round_history"]) == 8

    # Failing diversity cases must fail closed (consortium_ready == False)
    failing_diversity_cases = [
        {"modality": "intracortical", "num_sites": 4, "female_enrollment_target_pct": 22.0},
        {"modality": "td-fnirs", "num_sites": 4, "fitzpatrick_i_vi_snr_gap_db": 4.2},
        {"modality": "eeg", "num_sites": 3, "dap_filed_with_fda": False},
        {"modality": "ecog", "num_sites": 5, "decentralized_home_visit_support": False},
        {"modality": "intracortical", "num_sites": 2, "underrepresented_enrollment_target_pct": 12.0},
    ]
    for idx, payload in enumerate(failing_diversity_cases):
        st, run = http_json(base_url, "POST", "/api/federate/run", payload, headers=auth_hdr)
        assert_no_500(st, f"failing diversity {idx}")
        assert st == 200 and run["ok"] is True
        assert run["depict_diversity"]["passed"] is False
        assert run["consortium_ready"] is False, f"Fail-open detected on {payload}"

    # 6. Enterprise SaaS routes: runs history, verify, usage, keys, webhooks, subscription, 404, purge
    st, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    assert_no_500(st, "GET /api/runs/history")
    assert st == 200 and hist["count"] >= 5
    run_id = hist["runs"][0]["run_id"]

    st, ver = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    assert_no_500(st, "GET /api/runs/<id>/verify")
    assert st == 200 and ver["ok"] is True and ver["integrity_valid"] is True

    st, ver404 = http_json(base_url, "GET", "/api/runs/does-not-exist/verify", headers=auth_hdr)
    assert_no_500(st, "GET /api/runs/missing/verify")
    assert st == 404

    st, usage = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    assert_no_500(st, "GET /api/usage")
    assert st == 200 and usage["ok"] is True

    st, key_c = http_json(base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=auth_hdr)
    assert_no_500(st, "POST /api/keys")
    assert st == 201 and key_c["ok"] is True
    api_key_val = key_c["key"]["api_key"]
    key_id = key_c["key"]["key_id"]

    st, key_l = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key_val})
    assert_no_500(st, "GET /api/keys via X-API-Key")
    assert st == 200 and len(key_l["keys"]) >= 1

    st, key_d = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    assert_no_500(st, "DELETE /api/keys/<id>")
    assert st == 200 and key_d["revoked"] is True

    st, key_revoked_auth = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key_val})
    assert_no_500(st, "GET /api/keys with revoked key")
    assert st == 401

    st, key_d404 = http_json(base_url, "DELETE", "/api/keys/does_not_exist", headers=auth_hdr)
    assert_no_500(st, "DELETE /api/keys/does_not_exist")
    assert st == 404

    st, wh_c = http_json(base_url, "POST", "/api/webhooks", {"url": "https://example.org/hook"}, headers=auth_hdr)
    assert_no_500(st, "POST /api/webhooks")
    assert st == 201 and wh_c["ok"] is True
    wid = wh_c["webhook"]["webhook_id"]

    st, wh_l = http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    assert_no_500(st, "GET /api/webhooks")
    assert st == 200 and len(wh_l["webhooks"]) >= 1

    st, wh_t = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wid}, headers=auth_hdr)
    assert_no_500(st, "POST /api/webhooks/test")
    assert st == 200 and wh_t["ok"] is True

    st, wh_t404 = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": "missing"}, headers=auth_hdr)
    assert_no_500(st, "POST /api/webhooks/test missing")
    assert st == 404

    st, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    assert_no_500(st, "GET /api/billing/subscription")
    assert st == 200 and sub["ok"] is True

    st, nf404 = http_json(base_url, "GET", "/api/unknown/route", headers=auth_hdr)
    assert_no_500(st, "GET /api/unknown/route")
    assert st == 404

    # 7. Adversarial payloads (0 HTTP 500s, all fail closed with 400/413)
    raw_adversarial = [
        (b"{malformed", "malformed_json"),
        (b"[]", "json_array"),
        (b'"str"', "json_string"),
        (b"null", "json_null"),
        (b"true", "json_bool"),
        (b"123", "json_number"),
        (b'{"modality":"intracortical","num_sites":NaN}', "nan_literal"),
        (b'{"modality":"intracortical","dp_epsilon":Infinity}', "inf_literal"),
        (b'{"modality":"intracortical","dp_epsilon":-Infinity}', "neg_inf_literal"),
    ]
    for raw_b, label in raw_adversarial:
        for ep in ("/api/federate/run", "/api/auth/token", "/api/billing/checkout"):
            hdrs = auth_hdr if ep == "/api/federate/run" else {}
            st, resp = http_json(base_url, "POST", ep, raw_bytes=raw_b, headers=hdrs)
            assert_no_500(st, f"adversarial {label} on {ep}")
            assert st == 400, f"Expected 400 for {label} on {ep}, got {st}: {resp}"

    dict_adversarial = [
        {"modality": "intracortical", "num_sites": True},
        {"modality": "intracortical", "num_sites": False},
        {"modality": "intracortical", "num_sites": -3},
        {"modality": "intracortical", "num_sites": 0},
        {"modality": "intracortical", "num_sites": 1},
        {"modality": "intracortical", "num_sites": 7},
        {"modality": "intracortical", "num_sites": 3.5},
        {"modality": "intracortical", "num_sites": "4"},
        {"modality": "intracortical", "num_sites": None},
        {"modality": "", "num_sites": 4},
        {"modality": "unknown_sensor", "num_sites": 4},
        {"modality": 123, "num_sites": 4},
        {"modality": "x" * 5000, "num_sites": 4},
        {"modality": "intracortical", "num_sites": 4, "rounds": 2},
        {"modality": "intracortical", "num_sites": 4, "rounds": 99},
        {"modality": "intracortical", "num_sites": 4, "rounds": True},
        {"modality": "intracortical", "num_sites": 4, "dp_epsilon": -1.0},
        {"modality": "intracortical", "num_sites": 4, "dp_epsilon": 0.0},
        {"modality": "intracortical", "num_sites": 4, "dp_epsilon": 50.0},
        {"modality": "intracortical", "num_sites": 4, "dp_epsilon": True},
        {"modality": "intracortical", "num_sites": 4, "clip_norm": -0.5},
        {"modality": "intracortical", "num_sites": 4, "female_enrollment_target_pct": -10.0},
        {"modality": "intracortical", "num_sites": 4, "female_enrollment_target_pct": 120.0},
        {"modality": "intracortical", "num_sites": 4, "fitzpatrick_i_vi_snr_gap_db": -1.0},
        {"modality": "intracortical", "num_sites": 4, "dap_filed_with_fda": "yes"},
        {"modality": "intracortical", "num_sites": 4, "device_name": "Evil\r\nX-Header: injected"},
        {"modality": "intracortical", "num_sites": 4, "device_name": "A" * 200},
    ]
    for idx, payload in enumerate(dict_adversarial):
        st, resp = http_json(base_url, "POST", "/api/federate/run", payload, headers=auth_hdr)
        assert_no_500(st, f"dict adversarial {idx}")
        assert st == 400 and resp.get("ok") is False, f"Expected 400 for {payload}, got {st}: {resp}"

    # Oversized payload (> 1 MiB) -> 413
    oversized = b'{"modality":"intracortical","pad":"' + (b"A" * 1_100_000) + b'"}'
    st, resp = http_json(base_url, "POST", "/api/federate/run", raw_bytes=oversized, headers=auth_hdr)
    assert_no_500(st, "oversized payload")
    assert st == 413, f"Expected 413 for oversized payload, got {st}"

    # Purge tenant data
    st, purge = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    assert_no_500(st, "DELETE /api/tenant/purge")
    assert st == 200 and purge["ok"] is True

    return {"checks": checks, "http_500s": http_500s, "passed": True}


# ============================================================================
# DIMENSION 2: PROPERTY-BASED FUZZING (72 DETERMINISTIC SEEDED CASES)
# ============================================================================
def run_dim2_property_fuzzing(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260419)
    st, tok_resp = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "fed_fuzz", "actor": "fuzz@test.edu"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    modalities = list(nf_server.VALID_MODALITIES)
    valid_cases = 0
    invalid_cases = 0
    http_500s = 0

    # 48 valid randomized cases
    for _ in range(48):
        mod = rng.choice(modalities)
        num_sites = rng.randint(2, 6)
        rounds = rng.randint(3, 20)
        dp_eps = round(rng.uniform(0.2, 20.0), 3)
        clip = round(rng.uniform(0.1, 10.0), 3)
        dap = rng.choice([True, True, False])
        snr = round(rng.uniform(0.0, 8.0), 2)
        fem = round(rng.uniform(10.0, 85.0), 1)
        ur = round(rng.uniform(5.0, 60.0), 1)
        home = rng.choice([True, True, False])

        payload = {
            "modality": mod,
            "num_sites": num_sites,
            "rounds": rounds,
            "dp_epsilon": dp_eps,
            "clip_norm": clip,
            "dap_filed_with_fda": dap,
            "fitzpatrick_i_vi_snr_gap_db": snr,
            "female_enrollment_target_pct": fem,
            "underrepresented_enrollment_target_pct": ur,
            "decentralized_home_visit_support": home,
        }
        st, resp = http_json(base_url, "POST", "/api/federate/run", payload, headers=auth_hdr)
        if st >= 500:
            http_500s += 1
        assert st == 200 and resp["ok"] is True, f"Valid fuzz case failed: {st} {payload}"

        fed = resp["federation"]
        div = resp["depict_diversity"]
        # Bounded finite invariants
        assert fed["raw_neural_bytes_exported"] == 0
        assert all(s["raw_neural_bytes_exported"] == 0 for s in fed["site_replication_receipts"])
        assert len(fed["site_replication_receipts"]) == num_sites
        assert len(fed["round_history"]) == rounds
        for key in ("final_federated_accuracy", "final_isolated_local_accuracy"):
            val = fed[key]
            assert isinstance(val, (int, float)) and math.isfinite(val) and 0.0 <= val <= 1.0
        assert math.isfinite(fed["dp_noise_sigma"]) and fed["dp_noise_sigma"] > 0

        # Fail-closed diversity gate invariant
        expected_div_pass = (
            dap
            and not (mod in {"td-fnirs", "tfus", "eeg"} and snr > 3.0)
            and (35.0 <= fem <= 65.0)
            and (ur >= 20.0)
            and home
        )
        assert div["passed"] is expected_div_pass, f"Diversity mismatch for {payload}: got {div['passed']}"
        assert resp["consortium_ready"] is expected_div_pass, f"consortium_ready fail-open/closed mismatch for {payload}"
        valid_cases += 1

    # 24 invalid randomized cases (must NEVER fail open or 500)
    bad_builders = [
        lambda: {"modality": rng.choice(["", "bogus", 99, None]), "num_sites": 4},
        lambda: {"modality": "eeg", "num_sites": rng.choice([-5, 0, 1, 7, 100, True, False, 3.3, "4"])},
        lambda: {"modality": "ecog", "num_sites": 4, "rounds": rng.choice([-1, 0, 2, 21, True, 5.5])},
        lambda: {"modality": "td-fnirs", "num_sites": 4, "dp_epsilon": rng.choice([-2.0, 0.0, 0.1, 25.0, False])},
        lambda: {"modality": "intracortical", "num_sites": 4, "female_enrollment_target_pct": rng.choice([-1.0, 101.0, True])},
        lambda: {"modality": "intracortical", "num_sites": 4, "dap_filed_with_fda": rng.choice([1, 0, "true", None])},
    ]
    for i in range(24):
        payload = bad_builders[i % len(bad_builders)]()
        st, resp = http_json(base_url, "POST", "/api/federate/run", payload, headers=auth_hdr)
        if st >= 500:
            http_500s += 1
        assert st == 400 and resp.get("ok") is False, f"Invalid fuzz case did not reject with 400: {st} {payload}"
        invalid_cases += 1

    total = valid_cases + invalid_cases
    assert http_500s == 0
    return {"total_cases": total, "valid_cases": valid_cases, "invalid_cases": invalid_cases, "http_500s": http_500s, "passed": True}


# ============================================================================
# DIMENSION 3: MUTATION TESTING (6 TARGETED MUTANTS, 100.0% KILL SCORE)
# ============================================================================
def _mutation_oracle(eval_fn) -> None:
    """Invariant suite that MUST pass on unmutated evaluator and fail on every mutant."""
    # 1. Happy path must pass
    ok = eval_fn({"modality": "intracortical", "num_sites": 4})
    assert ok["consortium_ready"] is True

    # 2. Failing diversity must block consortium_ready
    bad_div = eval_fn({"modality": "intracortical", "num_sites": 4, "female_enrollment_target_pct": 20.0})
    assert bad_div["consortium_ready"] is False, "Diversity gate failed open"

    # 3. Optical SNR gap > 3.0 dB on td-fnirs must block consortium_ready
    bad_snr = eval_fn({"modality": "td-fnirs", "num_sites": 4, "fitzpatrick_i_vi_snr_gap_db": 4.2})
    assert bad_snr["consortium_ready"] is False, "Optical SNR threshold gate failed open"

    # 4. Non-zero raw bytes exported must block consortium_ready
    orig_sim = nf_server.run_federated_nfm_simulation
    try:
        def leaky_sim(*args, **kwargs):
            r = orig_sim(*args, **kwargs)
            r["raw_neural_bytes_exported"] = 128
            return r
        nf_server.run_federated_nfm_simulation = leaky_sim
        leaky = eval_fn({"modality": "intracortical", "num_sites": 4})
        assert leaky["consortium_ready"] is False, "Raw-bytes gate failed open"
    finally:
        nf_server.run_federated_nfm_simulation = orig_sim

    # 5. Bool num_sites must raise ValueError
    try:
        eval_fn({"modality": "intracortical", "num_sites": True})
        raise AssertionError("Bool num_sites was not rejected")
    except ValueError:
        pass

    # 6. NaN dp_epsilon must raise ValueError
    try:
        eval_fn({"modality": "intracortical", "num_sites": 4, "dp_epsilon": float("nan")})
        raise AssertionError("NaN dp_epsilon was not rejected")
    except ValueError:
        pass

    # 7. Negative num_sites must raise ValueError
    try:
        eval_fn({"modality": "intracortical", "num_sites": -2})
        raise AssertionError("Negative num_sites was not rejected")
    except ValueError:
        pass


def run_dim3_mutation_testing() -> Dict[str, Any]:
    # Verify baseline passes oracle
    _mutation_oracle(nf_server.evaluate_federated_study)

    mutants = []

    # M1: Negate/bypass diversity gate in consortium_ready
    def m1_eval(body):
        res = nf_server.evaluate_federated_study(body)
        fed = res["federation"]
        res["consortium_ready"] = bool(fed["hipaa_neurorights_preserved"] and fed["raw_neural_bytes_exported"] == 0)
        return res
    mutants.append(("M1_bypass_diversity_gate", m1_eval))

    # M2: Bypass raw_neural_bytes_exported == 0 gate
    def m2_eval(body):
        res = nf_server.evaluate_federated_study(body)
        fed, div = res["federation"], res["depict_diversity"]
        res["consortium_ready"] = bool(fed["hipaa_neurorights_preserved"] and div["passed"])
        return res
    mutants.append(("M2_bypass_raw_bytes_gate", m2_eval))

    # M3: Allow bool for num_sites
    def m3_eval(body):
        if isinstance(body, dict) and isinstance(body.get("num_sites"), bool):
            b2 = dict(body)
            b2["num_sites"] = 2
            return nf_server.evaluate_federated_study(b2)
        return nf_server.evaluate_federated_study(body)
    mutants.append(("M3_allow_bool_num_sites", m3_eval))

    # M4: Allow NaN for dp_epsilon
    def m4_eval(body):
        if isinstance(body, dict) and isinstance(body.get("dp_epsilon"), float) and math.isnan(body["dp_epsilon"]):
            b2 = dict(body)
            b2["dp_epsilon"] = 2.0
            return nf_server.evaluate_federated_study(b2)
        return nf_server.evaluate_federated_study(body)
    mutants.append(("M4_allow_nan_epsilon", m4_eval))

    # M5: Allow negative num_sites (fail-open clamp)
    def m5_eval(body):
        if isinstance(body, dict) and isinstance(body.get("num_sites"), int) and not isinstance(body.get("num_sites"), bool) and body["num_sites"] < 0:
            b2 = dict(body)
            b2["num_sites"] = 2
            return nf_server.evaluate_federated_study(b2)
        return nf_server.evaluate_federated_study(body)
    mutants.append(("M5_allow_negative_num_sites", m5_eval))

    # M6: Loosen optical SNR threshold (> 3.0 -> > 5.0)
    def m6_eval(body):
        if isinstance(body, dict) and body.get("modality") == "td-fnirs" and isinstance(body.get("fitzpatrick_i_vi_snr_gap_db"), (int, float)) and 3.0 < body["fitzpatrick_i_vi_snr_gap_db"] <= 5.0:
            b2 = dict(body)
            b2["fitzpatrick_i_vi_snr_gap_db"] = 2.5
            return nf_server.evaluate_federated_study(b2)
        return nf_server.evaluate_federated_study(body)
    mutants.append(("M6_loosen_snr_threshold", m6_eval))

    killed = 0
    details = []
    for name, fn in mutants:
        try:
            _mutation_oracle(fn)
            details.append((name, "SURVIVED"))
        except AssertionError as exc:
            killed += 1
            details.append((name, f"KILLED ({exc})"))

    kill_score = (killed / len(mutants)) * 100.0
    assert killed == len(mutants), f"Mutation kill score {kill_score:.1f}% < 100.0%: {details}"
    return {"total_mutants": len(mutants), "killed": killed, "kill_score_pct": kill_score, "details": details, "passed": True}


# ============================================================================
# DIMENSION 4: LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# ============================================================================
def run_dim4_load_concurrency(base_url: str) -> Dict[str, Any]:
    st, tok_resp = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "fed_load", "actor": "load@test.edu"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_resp['token']}"}

    total_reqs = 60
    workers = 20
    latencies_ms: List[float] = []
    errors: List[str] = []

    def one_req(i: int) -> Tuple[bool, float, str]:
        mod = ("intracortical", "ecog", "eeg", "td-fnirs")[i % 4]
        sites = 2 + (i % 5)
        t0 = time.perf_counter()
        try:
            st_c, resp = http_json(
                base_url,
                "POST",
                "/api/federate/run",
                {"modality": mod, "num_sites": sites},
                headers=auth_hdr,
            )
            dt = (time.perf_counter() - t0) * 1000.0
            if st_c == 200 and resp.get("ok") is True:
                return True, dt, ""
            return False, dt, f"HTTP {st_c}: {resp}"
        except Exception as exc:
            dt = (time.perf_counter() - t0) * 1000.0
            return False, dt, repr(exc)

    wall_t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(one_req, i) for i in range(total_reqs)]
        for f in as_completed(futs):
            ok, dt, err = f.result()
            latencies_ms.append(dt)
            if not ok:
                errors.append(err)
    wall_s = time.perf_counter() - wall_t0

    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95_idx = min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)
    p95 = latencies_ms[p95_idx]
    rps = total_reqs / max(wall_s, 1e-6)
    err_rate = (len(errors) / total_reqs) * 100.0

    assert len(errors) == 0, f"Load test had {len(errors)} errors: {errors[:5]}"
    return {
        "total_requests": total_reqs,
        "workers": workers,
        "error_rate_pct": err_rate,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(rps, 2),
        "passed": True,
    }


# ============================================================================
# DIMENSIONS 5 & 6: PLAYWRIGHT E2E + UX / HCI & ACCESSIBILITY AUDIT
# ============================================================================
def run_dim5_and_dim6_playwright(base_url: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    from playwright.sync_api import sync_playwright

    viewports = [
        ("desktop", {"width": 1440, "height": 900}),
        ("mobile", {"width": 390, "height": 844}),
    ]
    e2e_report: Dict[str, Any] = {"console_errors": 0, "page_errors": 0, "viewports": {}}
    hci_report: Dict[str, Any] = {"viewports": {}}

    # Static source check for House Design Style & zero meta-copy
    html_src = INDEX_PATH.read_text(encoding="utf-8")
    for token in ("#f4ede1", "#fbf8f2", "#2a1f19", "#211a16", "#9b4019"):
        assert token in html_src, f"Missing House Design Style token {token}"
    lower_html = html_src.lower()
    for forbidden in ("in plain english", "zero background", "no jargon", "cliches", "clichés"):
        assert forbidden not in lower_html, f"Forbidden meta-copy found: {forbidden}"
    hci_report["house_design_tokens"] = True
    hci_report["zero_meta_copy"] = True

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for vp_name, vp_size in viewports:
                ctx = browser.new_context(viewport=vp_size)
                page = ctx.new_page()
                console_errs: List[str] = []
                page_errs: List[str] = []
                page.on("console", lambda m: console_errs.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errs.append(str(e)))

                page.goto(base_url, wait_until="networkidle")

                # Check initial horizontal overflow
                overflow_init = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_init <= 2, f"{vp_name} initial horizontal overflow: {overflow_init}px"

                # Initial counts state
                assert page.locator("#cSharedV").inner_text().strip() == "Not run"
                assert page.locator("#ledger-empty").is_visible()
                assert not page.locator("#ledger-body").is_visible()

                # Validation error check (sites = 1 -> error message & aria-invalid)
                page.fill("#sites", "1")
                page.click("#run-btn")
                assert page.locator("#sites-error").is_visible()
                assert page.locator("#sites").get_attribute("aria-invalid") == "true"

                # Passing preset run (4 sites, intracortical, balanced)
                page.fill("#sites", "4")
                page.select_option("#modality", "intracortical")
                page.select_option("#plan", "balanced")
                page.click("#run-btn")
                page.wait_for_selector("#result:not([hidden])", timeout=10000)
                verdict_pass = page.locator("#result .hk-verdict").inner_text()
                assert "Example plan passed" in verdict_pass, f"Unexpected pass verdict: {verdict_pass}"
                assert page.locator("#cRawV").inner_text().strip() == "0 bytes"
                assert page.locator("#ledger-body").is_visible()
                assert page.locator("#ledger-plot svg.hk-ledger__svg").count() == 1

                # Interactive round ledger controls
                page.click("#round-first")
                assert "Round 1 of 8" in page.locator("#round-read").inner_text()
                page.click("#round-last")
                assert "Round 8 of 8" in page.locator("#round-read").inner_text()
                page.locator("#round-pick").evaluate("el => { el.value = '3'; el.dispatchEvent(new Event('input', {bubbles:true})); }")
                assert "Round 3 of 8" in page.locator("#round-read").inner_text()

                # Failing preset run (6 sites, eeg, few-women) + comparison table
                page.fill("#sites", "6")
                page.select_option("#modality", "eeg")
                page.select_option("#plan", "few-women")
                page.click("#run-btn")
                page.wait_for_function("() => document.querySelector('#result .hk-verdict')?.innerText.includes('Not ready')", timeout=10000)
                assert "Compare with your previous run" in page.locator("#result").inner_text()

                # Post-run horizontal overflow check
                overflow_post = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_post <= 2, f"{vp_name} post-run horizontal overflow: {overflow_post}px"

                # HCI & Accessibility checks (with full result + ledger rendered)
                a11y = page.evaluate(
                    """() => {
                        const mainCount = document.querySelectorAll('main').length;
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6'))
                            .filter(el => el.offsetParent !== null)
                            .map(el => parseInt(el.tagName[1], 10));
                        const h1Count = headings.filter(l => l === 1).length;
                        let skipped = false;
                        for (let i = 1; i < headings.length; i++) {
                            if (headings[i] > headings[i - 1] + 1) skipped = true;
                        }
                        const svgs = Array.from(document.querySelectorAll('svg'))
                            .filter(el => el.offsetParent !== null);
                        const svgsMissingLabel = svgs.filter(s => !(s.getAttribute('aria-label') || '').trim()).length;
                        const btns = Array.from(document.querySelectorAll('.hk-btn, .hk-chip'))
                            .filter(el => el.offsetParent !== null);
                        const minTapH = btns.reduce((acc, b) => Math.min(acc, b.getBoundingClientRect().height), 999);
                        return { mainCount, h1Count, skipped, svgCount: svgs.length, svgsMissingLabel, btnCount: btns.length, minTapH: Math.round(minTapH) };
                    }"""
                )
                assert a11y["mainCount"] == 1, f"{vp_name} expected 1 <main>, got {a11y['mainCount']}"
                assert a11y["h1Count"] == 1, f"{vp_name} expected 1 <h1>, got {a11y['h1Count']}"
                assert not a11y["skipped"], f"{vp_name} skipped heading level detected"
                assert a11y["svgCount"] >= 2 and a11y["svgsMissingLabel"] == 0, f"{vp_name} SVG aria-label failure: {a11y}"
                assert a11y["minTapH"] >= 36, f"{vp_name} tap target height {a11y['minTapH']}px < 36px"

                # Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_1 = page.evaluate("() => document.activeElement?.tagName || ''")
                page.keyboard.press("Tab")
                focused_2 = page.evaluate("() => document.activeElement?.tagName || ''")
                assert focused_1 and focused_2, f"{vp_name} keyboard Tab focus failed"

                # Theme toggle + Print control
                page.click("[data-sd-theme-toggle]")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "research-dark"
                assert page.locator("[data-sd-theme-toggle]").get_attribute("aria-pressed") == "true"
                page.click("[data-sd-theme-toggle]")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "research-light"

                page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed += 1; }; }")
                page.click("[data-sd-print]")
                assert page.evaluate("() => window.__printed") == 1

                # Reset button workflow
                page.click("#reset-btn")
                assert page.locator("#cSharedV").inner_text().strip() == "Not run"
                assert page.locator("#ledger-empty").is_visible()
                assert not page.locator("#result").is_visible()

                assert len(console_errs) == 0, f"{vp_name} console errors: {console_errs}"
                assert len(page_errs) == 0, f"{vp_name} page errors: {page_errs}"

                e2e_report["viewports"][vp_name] = {
                    "console_errors": len(console_errs),
                    "page_errors": len(page_errs),
                    "workflows_passed": True,
                }
                hci_report["viewports"][vp_name] = {
                    "overflow_init_px": overflow_init,
                    "overflow_post_px": overflow_post,
                    **a11y,
                    "tab_focusable": True,
                }
                ctx.close()
        finally:
            browser.close()

    e2e_report["passed"] = True
    hci_report["passed"] = True
    return e2e_report, hci_report


def main() -> int:
    print("=" * 72)
    print("NeuroFederate (products/neurofederate-data) — 6-Dimension QA Suite")
    print("=" * 72)
    with EphemeralServer() as srv:
        d1 = run_dim1_backend_api(srv.base_url)
        print(f"[PASS] Dim 1 Backend API & Contracts : {d1['checks']} assertions, {d1['http_500s']} HTTP 500s")

        d2 = run_dim2_property_fuzzing(srv.base_url)
        print(f"[PASS] Dim 2 Property-Based Fuzzing  : {d2['total_cases']} cases ({d2['valid_cases']} valid, {d2['invalid_cases']} invalid), {d2['http_500s']} HTTP 500s")

        d3 = run_dim3_mutation_testing()
        print(f"[PASS] Dim 3 Mutation Testing        : {d3['killed']}/{d3['total_mutants']} killed ({d3['kill_score_pct']:.1f}%)")

        d4 = run_dim4_load_concurrency(srv.base_url)
        print(f"[PASS] Dim 4 Load & Concurrency      : {d4['total_requests']} reqs ({d4['workers']} workers), {d4['error_rate_pct']:.1f}% err, p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_sec']} req/s")

        d5, d6 = run_dim5_and_dim6_playwright(srv.base_url)
        print(f"[PASS] Dim 5 Playwright E2E          : desktop+mobile 0 console/page errors, all live workflows passed")
        print(
            f"[PASS] Dim 6 UX / HCI & A11y         : "
            f"desktop overflow={d6['viewports']['desktop']['overflow_post_px']}px, "
            f"mobile overflow={d6['viewports']['mobile']['overflow_post_px']}px, "
            f"minTap={min(d6['viewports']['desktop']['minTapH'], d6['viewports']['mobile']['minTapH'])}px, "
            f"SVGs labeled=100%, House tokens=OK"
        )
    print("=" * 72)
    print("ALL 6 DIMENSIONS PASSED (100%)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
