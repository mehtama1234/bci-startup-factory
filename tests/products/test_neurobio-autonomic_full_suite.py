"""Comprehensive 6-Dimension QA, Security, Load & HCI Test Suite for `neurobio-autonomic`.

Dimensions covered:
  1. Backend API & Contract Tests (all endpoints + malformed/NaN/Inf/bool/negative/non-dict JSON)
  2. Property-Based Testing (80 deterministic seeded fuzz cases checking dual-gate invariants)
  3. Mutation Testing (6 targeted gate/threshold/negation/NaN mutants, asserting 100% kill score)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor, p50/p95 & req/s)
  5. Frontend E2E Testing via Playwright (desktop 1440x900 & mobile 390x844)
  6. UX/HCI & Accessibility Checks (0 overflow, landmarks, headings, aria-labels, tap targets >= 36px, keyboard Tab)

Run directly:
    python tests/products/test_neurobio-autonomic_full_suite.py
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

SERVER_PATH = FACTORY_ROOT / "products" / "neurobio-autonomic" / "server.py"
spec = importlib.util.spec_from_file_location("neurobio_autonomic_server", SERVER_PATH)
assert spec and spec.loader
srv_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(srv_mod)

# Loopback-safe opener that bypasses any local HTTP/HTTPS proxy
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, str], bytes]:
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
    timeout: float = 10.0,
) -> Tuple[int, Any]:
    st, _, raw = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers, timeout=timeout)
    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else {}
    except Exception:
        parsed = {"_raw": raw.decode("utf-8", errors="replace")}
    return st, parsed


def start_ephemeral_server(tmp_dir: Path):
    srv = srv_mod.build_server(host="127.0.0.1", port=0, data_dir=tmp_dir)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    return srv, f"http://127.0.0.1:{port}", thread


# =====================================================================
# 1. BACKEND API & CONTRACT TESTS
# =====================================================================
def run_backend_api_tests(base_url: str) -> Dict[str, Any]:
    passed = 0
    failures: List[str] = []

    def check(name: str, cond: bool, detail: str = "") -> None:
        nonlocal passed
        if cond:
            passed += 1
        else:
            failures.append(f"{name}: {detail}")

    # Public routes
    st, hdrs, raw = http_req(base_url, "GET", "/")
    check("GET / returns 200 HTML", st == 200 and b"NeuroBio Autonomic" in raw, f"status={st}")
    check("Security header X-Request-Id", "X-Request-Id" in hdrs or "x-request-id" in {k.lower() for k in hdrs}, str(hdrs.keys()))

    st, _, raw = http_req(base_url, "GET", "/app")
    check("GET /app returns 200 HTML", st == 200 and b"bioForm" in raw, f"status={st}")

    st, data = http_json(base_url, "GET", "/api/healthz")
    check("GET /api/healthz", st == 200 and data.get("status") == "ok" and data.get("product") == "neurobio-autonomic", str((st, data)))

    st, data = http_json(base_url, "GET", "/api/pricing")
    check("GET /api/pricing", st == 200 and data.get("ok") is True and len(data.get("tiers", [])) == 2, str((st, data)))

    # Auth & Billing public endpoints
    st, tok_data = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t_qa", "actor": "qa@example.com", "role": "founder"})
    check("POST /api/auth/token", st == 201 and tok_data.get("ok") is True and bool(tok_data.get("token")), str((st, tok_data)))
    auth_hdr = {"Authorization": f"Bearer {tok_data['token']}"}

    st, chk_data = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "bioelec_pro", "email": "qa@example.com"})
    check("POST /api/billing/checkout", st == 201 and chk_data.get("ok") is True and "checkout_session_id" in chk_data, str((st, chk_data)))

    wh_payload = json.dumps({"type": "checkout.session.completed"}).encode("utf-8")
    wh_sig = hmac.new(b"whsec_dev_neurobio-autonomic", wh_payload, hashlib.sha256).hexdigest()
    st, wh_ok = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": wh_sig})
    check("POST /api/billing/webhook valid sig", st == 200 and wh_ok.get("received") is True, str((st, wh_ok)))

    st, wh_bad = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad"})
    check("POST /api/billing/webhook invalid sig -> 400", st == 400 and wh_bad.get("ok") is False, str((st, wh_bad)))

    # Unauthenticated verify -> 401
    st, unauth = http_json(base_url, "POST", "/api/autonomic/verify", {"system_name": "Unauth"})
    check("POST /api/autonomic/verify without auth -> 401", st == 401, str((st, unauth)))

    # Authenticated happy path & boundary pass
    st, safe_res = http_json(
        base_url, "POST", "/api/autonomic/verify",
        {"system_name": "VagoLoop-Safe", "stim_duty_cycle_pct": 12.0, "nerve_cuff_pressure_mmhg": 8.5, "air_esd_kv": 15.0, "rf_immunity_v_per_m": 10.0},
        headers=auth_hdr,
    )
    check(
        "POST /api/autonomic/verify safe",
        st == 200 and safe_res.get("ok") is True and safe_res.get("bioelec_safe") is True
        and len(str(safe_res.get("receipt_sha256", ""))) == 64
        and safe_res.get("autonomic_bci", {}).get("passed") is True
        and safe_res.get("emc_iec60601", {}).get("passed") is True,
        str((st, safe_res)),
    )

    st, edge_pass = http_json(
        base_url, "POST", "/api/autonomic/verify",
        {"system_name": "VagoLoop-EdgePass", "stim_duty_cycle_pct": 25.0, "nerve_cuff_pressure_mmhg": 15.0, "air_esd_kv": 15.0, "rf_immunity_v_per_m": 10.0},
        headers=auth_hdr,
    )
    check("POST /api/autonomic/verify exact boundary pass", st == 200 and edge_pass.get("bioelec_safe") is True, str((st, edge_pass)))

    # Each individual gate failure
    gate_cases = [
        ("dc_over_25", {"stim_duty_cycle_pct": 25.1, "nerve_cuff_pressure_mmhg": 10.0, "air_esd_kv": 16.0, "rf_immunity_v_per_m": 12.0}, "NERVE_FATIGUE_RISK"),
        ("cp_over_15", {"stim_duty_cycle_pct": 10.0, "nerve_cuff_pressure_mmhg": 15.1, "air_esd_kv": 16.0, "rf_immunity_v_per_m": 12.0}, "CUFF_ISCHEMIA_RISK"),
        ("esd_under_15", {"stim_duty_cycle_pct": 10.0, "nerve_cuff_pressure_mmhg": 10.0, "air_esd_kv": 14.9, "rf_immunity_v_per_m": 12.0}, "ESD_IMMUNITY_LOW"),
        ("rf_under_10", {"stim_duty_cycle_pct": 10.0, "nerve_cuff_pressure_mmhg": 10.0, "air_esd_kv": 16.0, "rf_immunity_v_per_m": 9.9}, "RF_IMMUNITY_LOW"),
    ]
    for label, payload, expected_code in gate_cases:
        st, res = http_json(base_url, "POST", "/api/autonomic/verify", {"system_name": label, **payload}, headers=auth_hdr)
        all_viols = (res.get("autonomic_bci", {}).get("violations", []) if isinstance(res, dict) else []) + (
            res.get("emc_iec60601", {}).get("violations", []) if isinstance(res, dict) else []
        )
        check(
            f"Single gate fail: {label}",
            st == 200 and res.get("bioelec_safe") is False and any(expected_code in v for v in all_viols),
            str((st, res)),
        )

    # Dual-gate failure (all 4 missed)
    st, dual_fail = http_json(
        base_url, "POST", "/api/autonomic/verify",
        {"system_name": "DualFail", "stim_duty_cycle_pct": 40.0, "nerve_cuff_pressure_mmhg": 25.0, "air_esd_kv": 8.0, "rf_immunity_v_per_m": 3.0},
        headers=auth_hdr,
    )
    check(
        "Dual-gate fail all 4",
        st == 200 and dual_fail.get("bioelec_safe") is False
        and dual_fail.get("autonomic_bci", {}).get("passed") is False
        and dual_fail.get("emc_iec60601", {}).get("passed") is False,
        str((st, dual_fail)),
    )

    # Adversarial / Malformed / Boundary invalid inputs -> MUST be 400 (NEVER 500, NEVER fail-open!)
    bad_raw_cases = [
        ("malformed_json", b"{not valid json"),
        ("non_dict_list", b"[1, 2, 3]"),
        ("non_dict_string", b'"hello"'),
        ("non_dict_number", b"42"),
        ("non_dict_null", b"null"),
        ("non_dict_bool", b"true"),
        ("raw_nan_dc", b'{"system_name":"X","stim_duty_cycle_pct":NaN,"nerve_cuff_pressure_mmhg":8,"air_esd_kv":15,"rf_immunity_v_per_m":10}'),
        ("raw_inf_esd", b'{"system_name":"X","stim_duty_cycle_pct":10,"nerve_cuff_pressure_mmhg":8,"air_esd_kv":Infinity,"rf_immunity_v_per_m":10}'),
        ("raw_neginf_cp", b'{"system_name":"X","stim_duty_cycle_pct":10,"nerve_cuff_pressure_mmhg":-Infinity,"air_esd_kv":15,"rf_immunity_v_per_m":10}'),
        ("str_nan_all", b'{"system_name":"X","stim_duty_cycle_pct":"NaN","nerve_cuff_pressure_mmhg":"NaN","air_esd_kv":"NaN","rf_immunity_v_per_m":"NaN"}'),
        ("bool_true_dc", b'{"system_name":"X","stim_duty_cycle_pct":true,"nerve_cuff_pressure_mmhg":8,"air_esd_kv":15,"rf_immunity_v_per_m":10}'),
        ("bool_false_rf", b'{"system_name":"X","stim_duty_cycle_pct":10,"nerve_cuff_pressure_mmhg":8,"air_esd_kv":15,"rf_immunity_v_per_m":false}'),
        ("negative_dc", b'{"system_name":"X","stim_duty_cycle_pct":-1,"nerve_cuff_pressure_mmhg":8,"air_esd_kv":15,"rf_immunity_v_per_m":10}'),
        ("negative_cp", b'{"system_name":"X","stim_duty_cycle_pct":10,"nerve_cuff_pressure_mmhg":-0.5,"air_esd_kv":15,"rf_immunity_v_per_m":10}'),
        ("negative_esd", b'{"system_name":"X","stim_duty_cycle_pct":10,"nerve_cuff_pressure_mmhg":8,"air_esd_kv":-5,"rf_immunity_v_per_m":10}'),
        ("negative_rf", b'{"system_name":"X","stim_duty_cycle_pct":10,"nerve_cuff_pressure_mmhg":8,"air_esd_kv":15,"rf_immunity_v_per_m":-2}'),
        ("dc_over_100", b'{"system_name":"X","stim_duty_cycle_pct":105,"nerve_cuff_pressure_mmhg":8,"air_esd_kv":15,"rf_immunity_v_per_m":10}'),
        ("non_numeric_str", b'{"system_name":"X","stim_duty_cycle_pct":"abc","nerve_cuff_pressure_mmhg":8,"air_esd_kv":15,"rf_immunity_v_per_m":10}'),
        ("null_field", b'{"system_name":"X","stim_duty_cycle_pct":null,"nerve_cuff_pressure_mmhg":8,"air_esd_kv":15,"rf_immunity_v_per_m":10}'),
        ("empty_system_name", b'{"system_name":"   ","stim_duty_cycle_pct":10,"nerve_cuff_pressure_mmhg":8,"air_esd_kv":15,"rf_immunity_v_per_m":10}'),
        ("non_string_system_name", b'{"system_name":12345,"stim_duty_cycle_pct":10,"nerve_cuff_pressure_mmhg":8,"air_esd_kv":15,"rf_immunity_v_per_m":10}'),
    ]
    for label, raw_b in bad_raw_cases:
        st, res = http_json(base_url, "POST", "/api/autonomic/verify", raw_bytes=raw_b, headers=auth_hdr)
        check(f"Reject invalid input ({label}) -> 400 (no 500, no fail-open)", st == 400 and res.get("ok") is False and res.get("bioelec_safe") is not True, f"status={st} res={res}")

    # Enterprise routes
    st, usage = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    check("GET /api/usage", st == 200 and usage.get("ok") is True, str((st, usage)))

    st, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    check("GET /api/runs/history", st == 200 and hist.get("ok") is True and hist.get("count", 0) >= 6, str((st, hist)))

    st, key_res = http_json(base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=auth_hdr)
    check("POST /api/keys", st == 201 and key_res.get("ok") is True, str((st, key_res)))

    st, nf = http_json(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    check("GET unknown route -> 404", st == 404, str((st, nf)))

    return {"passed": passed, "total": passed + len(failures), "failures": failures}


# =====================================================================
# 2. PROPERTY-BASED TESTING (80 DETERMINISTIC FUZZ CASES)
# =====================================================================
def run_property_based_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260417)
    st, tok_data = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t_fuzz", "actor": "fuzz@example.com"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_data['token']}"}

    total = 80
    passed = 0
    failures: List[str] = []

    for i in range(total):
        mode = i % 5
        if mode == 0:
            # Valid safe interior
            dc = round(rng.uniform(0.0, 25.0), 3)
            cp = round(rng.uniform(0.0, 15.0), 3)
            esd = round(rng.uniform(15.0, 30.0), 3)
            rf = round(rng.uniform(10.0, 100.0), 3)
            expect_valid = True
        elif mode == 1:
            # Valid unsafe (at least one gate violated)
            dc = round(rng.uniform(0.0, 100.0), 3)
            cp = round(rng.uniform(0.0, 60.0), 3)
            esd = round(rng.uniform(0.0, 30.0), 3)
            rf = round(rng.uniform(0.0, 100.0), 3)
            if dc <= 25.0 and cp <= 15.0 and esd >= 15.0 and rf >= 10.0:
                dc = round(rng.uniform(25.1, 100.0), 3)
            expect_valid = True
        elif mode == 2:
            # Boundary / near-boundary valid
            dc = rng.choice([0.0, 24.99, 25.0, 25.01, 100.0])
            cp = rng.choice([0.0, 14.99, 15.0, 15.01, 60.0])
            esd = rng.choice([0.0, 14.99, 15.0, 15.01, 30.0])
            rf = rng.choice([0.0, 9.99, 10.0, 10.01, 100.0])
            expect_valid = True
        elif mode == 3:
            # Invalid numeric (negative or >100 dc)
            dc = rng.choice([-10.0, -0.01, 100.01, 250.0, 12.0])
            cp = rng.choice([-5.0, -0.001, 8.5])
            esd = rng.choice([-1.0, 15.0])
            rf = rng.choice([-0.5, 10.0])
            if dc >= 0 and dc <= 100 and cp >= 0 and esd >= 0 and rf >= 0:
                dc = -1.0
            expect_valid = False
        else:
            # Invalid non-finite / bool / wrong type
            bad_val = rng.choice(["NaN", "Infinity", "-Infinity", True, False, None, "bad", []])
            vals: Dict[str, Any] = {
                "stim_duty_cycle_pct": 12.0,
                "nerve_cuff_pressure_mmhg": 8.5,
                "air_esd_kv": 15.0,
                "rf_immunity_v_per_m": 10.0,
            }
            bad_key = rng.choice(list(vals.keys()))
            vals[bad_key] = bad_val
            st, res = http_json(base_url, "POST", "/api/autonomic/verify", {"system_name": f"Fuzz-{i}", **vals}, headers=auth_hdr)
            if st == 400 and res.get("ok") is False and res.get("bioelec_safe") is not True:
                passed += 1
            else:
                failures.append(f"case {i} (bad_type {bad_key}={bad_val!r}): status={st} res={res}")
            continue

        payload = {
            "system_name": f"Fuzz-{i}",
            "stim_duty_cycle_pct": dc,
            "nerve_cuff_pressure_mmhg": cp,
            "air_esd_kv": esd,
            "rf_immunity_v_per_m": rf,
        }
        st, res = http_json(base_url, "POST", "/api/autonomic/verify", payload, headers=auth_hdr)
        if st == 500:
            failures.append(f"case {i}: HTTP 500 on {payload}")
            continue
        if not expect_valid:
            if st == 400 and res.get("ok") is False and res.get("bioelec_safe") is not True:
                passed += 1
            else:
                failures.append(f"case {i} (expect 400): got {st} {res} for {payload}")
        else:
            expected_safe = (dc <= 25.0) and (cp <= 15.0) and (esd >= 15.0) and (rf >= 10.0)
            m = res.get("autonomic_bci", {}).get("metrics", {})
            e = res.get("emc_iec60601", {})
            nums_finite = all(
                isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
                for x in [
                    m.get("stim_duty_cycle_pct"),
                    m.get("nerve_cuff_pressure_mmhg"),
                    e.get("air_esd_kv"),
                    e.get("rf_immunity_v_per_m"),
                ]
            )
            if st == 200 and res.get("bioelec_safe") is expected_safe and nums_finite:
                passed += 1
            else:
                failures.append(f"case {i}: expected safe={expected_safe}, got st={st} safe={res.get('bioelec_safe')} finite={nums_finite} payload={payload}")

    return {"passed": passed, "total": total, "failures": failures}


# =====================================================================
# 3. MUTATION TESTING (6 TARGETED MUTANTS -> MUST KILL 100%)
# =====================================================================
def _oracle_suite_passes(eval_fn) -> bool:
    """Reference test vectors that every valid evaluator MUST pass."""
    vectors = [
        # (payload, expected_status, expected_safe_or_None)
        ({"system_name": "Safe", "stim_duty_cycle_pct": 12.0, "nerve_cuff_pressure_mmhg": 8.5, "air_esd_kv": 15.0, "rf_immunity_v_per_m": 10.0}, 200, True),
        ({"system_name": "EdgePass", "stim_duty_cycle_pct": 25.0, "nerve_cuff_pressure_mmhg": 15.0, "air_esd_kv": 15.0, "rf_immunity_v_per_m": 10.0}, 200, True),
        ({"system_name": "DCFail", "stim_duty_cycle_pct": 26.0, "nerve_cuff_pressure_mmhg": 8.5, "air_esd_kv": 15.0, "rf_immunity_v_per_m": 10.0}, 200, False),
        ({"system_name": "CPFail", "stim_duty_cycle_pct": 12.0, "nerve_cuff_pressure_mmhg": 16.0, "air_esd_kv": 15.0, "rf_immunity_v_per_m": 10.0}, 200, False),
        ({"system_name": "ESDFail", "stim_duty_cycle_pct": 12.0, "nerve_cuff_pressure_mmhg": 8.5, "air_esd_kv": 14.0, "rf_immunity_v_per_m": 10.0}, 200, False),
        ({"system_name": "RFFail", "stim_duty_cycle_pct": 12.0, "nerve_cuff_pressure_mmhg": 8.5, "air_esd_kv": 15.0, "rf_immunity_v_per_m": 9.0}, 200, False),
        ({"system_name": "NaN", "stim_duty_cycle_pct": float("nan"), "nerve_cuff_pressure_mmhg": 8.5, "air_esd_kv": 15.0, "rf_immunity_v_per_m": 10.0}, 400, None),
    ]
    for payload, exp_st, exp_safe in vectors:
        st, res = eval_fn(payload)
        if st != exp_st:
            return False
        if exp_safe is not None and res.get("bioelec_safe") is not exp_safe:
            return False
    return True


def run_mutation_tests() -> Dict[str, Any]:
    eval_real = getattr(srv_mod, "evaluate_autonomic_design", None)
    if eval_real is None:
        return {"killed": 0, "total": 6, "score_pct": 0.0, "failures": ["evaluate_autonomic_design not exported on server.py"]}

    # Baseline: real evaluator must pass all oracle vectors
    if not _oracle_suite_passes(eval_real):
        return {"killed": 0, "total": 6, "score_pct": 0.0, "failures": ["Real evaluate_autonomic_design failed baseline oracle"]}

    def make_mutant(kind: str):
        def _mut(body: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
            if kind == "M6_NAN_FAIL_OPEN":
                dc = body.get("stim_duty_cycle_pct", 12.0)
                if isinstance(dc, float) and math.isnan(dc):
                    return 200, {"ok": True, "bioelec_safe": True}
            st, res = eval_real(body)
            if st != 200:
                return st, res
            m = res["autonomic_bci"]["metrics"]
            e = res["emc_iec60601"]
            dc, cp, esd, rf = m["stim_duty_cycle_pct"], m["nerve_cuff_pressure_mmhg"], e["air_esd_kv"], e["rf_immunity_v_per_m"]
            if kind == "M1_DC_THRESHOLD_DRIFT":
                res = dict(res, bioelec_safe=(dc <= 30.0 and cp <= 15.0 and esd >= 15.0 and rf >= 10.0))
            elif kind == "M2_CP_THRESHOLD_DRIFT":
                res = dict(res, bioelec_safe=(dc <= 25.0 and cp <= 20.0 and esd >= 15.0 and rf >= 10.0))
            elif kind == "M3_ESD_THRESHOLD_DRIFT":
                res = dict(res, bioelec_safe=(dc <= 25.0 and cp <= 15.0 and esd >= 10.0 and rf >= 10.0))
            elif kind == "M4_RF_THRESHOLD_DRIFT":
                res = dict(res, bioelec_safe=(dc <= 25.0 and cp <= 15.0 and esd >= 15.0 and rf >= 5.0))
            elif kind == "M5_GATE_OR_INSTEAD_OF_AND":
                res = dict(res, bioelec_safe=((dc <= 25.0 and cp <= 15.0) or (esd >= 15.0 and rf >= 10.0)))
            return st, res
        return _mut

    mutants = [
        "M1_DC_THRESHOLD_DRIFT",
        "M2_CP_THRESHOLD_DRIFT",
        "M3_ESD_THRESHOLD_DRIFT",
        "M4_RF_THRESHOLD_DRIFT",
        "M5_GATE_OR_INSTEAD_OF_AND",
        "M6_NAN_FAIL_OPEN",
    ]
    killed = 0
    survivors: List[str] = []
    for name in mutants:
        if not _oracle_suite_passes(make_mutant(name)):
            killed += 1
        else:
            survivors.append(name)

    return {
        "killed": killed,
        "total": len(mutants),
        "score_pct": round(100.0 * killed / len(mutants), 1),
        "failures": [f"Mutant survived: {s}" for s in survivors],
    }


# =====================================================================
# 4. LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# =====================================================================
def run_load_tests(srv, base_url: str) -> Dict[str, Any]:
    failures: List[str] = []
    qsize = getattr(srv, "request_queue_size", 0)
    if qsize < 128:
        failures.append(f"request_queue_size={qsize} < 128")

    st, tok_data = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t_load", "actor": "load@example.com"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_data['token']}"}

    n_req = 60
    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(idx: int) -> Tuple[float, str | None]:
        t0 = time.perf_counter()
        safe = (idx % 2 == 0)
        payload = {
            "system_name": f"Load-{idx}",
            "stim_duty_cycle_pct": 12.0 if safe else 35.0,
            "nerve_cuff_pressure_mmhg": 8.5 if safe else 20.0,
            "air_esd_kv": 15.0 if safe else 10.0,
            "rf_immunity_v_per_m": 10.0 if safe else 5.0,
        }
        try:
            code, res = http_json(base_url, "POST", "/api/autonomic/verify", payload, headers=auth_hdr, timeout=15.0)
            dt = (time.perf_counter() - t0) * 1000.0
            if code != 200 or res.get("bioelec_safe") is not safe:
                return dt, f"idx={idx} code={code} safe={res.get('bioelec_safe')} expected={safe}"
            return dt, None
        except Exception as exc:
            return (time.perf_counter() - t0) * 1000.0, f"idx={idx} exc={exc}"

    t_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as ex:
        for dt, err in ex.map(worker, range(n_req)):
            latencies_ms.append(dt)
            if err:
                errors.append(err)
    elapsed = time.perf_counter() - t_start

    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95 = latencies_ms[min(len(latencies_ms) - 1, int(0.95 * len(latencies_ms)))]
    rps = n_req / max(elapsed, 1e-6)

    if errors:
        failures.extend(errors[:5])

    return {
        "requests": n_req,
        "errors": len(errors),
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_s": round(rps, 2),
        "request_queue_size": qsize,
        "failures": failures,
    }


# =====================================================================
# 5 & 6. FRONTEND E2E + UX/HCI ACCESSIBILITY TESTS (PLAYWRIGHT)
# =====================================================================
def run_playwright_e2e_hci_tests(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [
        ("desktop", {"width": 1440, "height": 900}),
        ("mobile", {"width": 390, "height": 844}),
    ]
    checks_passed = 0
    failures: List[str] = []

    def check(label: str, cond: bool, detail: str = "") -> None:
        nonlocal checks_passed
        if cond:
            checks_passed += 1
        else:
            failures.append(f"{label}: {detail}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for vp_name, vp in viewports:
                ctx = browser.new_context(viewport=vp)
                page = ctx.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url + "/", wait_until="networkidle")

                # 1. Zero horizontal overflow
                overflow = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                check(
                    f"[{vp_name}] Zero horizontal overflow",
                    overflow["sw"] <= overflow["iw"] + 2,
                    f"scrollWidth={overflow['sw']} > innerWidth={overflow['iw']}",
                )

                # 2. <main> landmark
                main_count = page.locator("main").count()
                check(f"[{vp_name}] Single <main> landmark", main_count == 1, f"count={main_count}")

                # 3. Heading hierarchy: 1 h1, no skipped levels
                headings = page.evaluate("""() => {
                    const hs = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6'));
                    return hs.map(h => parseInt(h.tagName.slice(1), 10));
                }""")
                h1_count = headings.count(1)
                skipped = any(headings[i] - headings[i - 1] > 1 for i in range(1, len(headings)))
                check(f"[{vp_name}] Valid heading hierarchy (1 h1, no skips)", h1_count == 1 and not skipped, f"headings={headings}")

                # 4. SVG aria-label & interactive controls accessible names
                svg_ok = page.evaluate("""() => {
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    return svgs.every(s => s.getAttribute('aria-hidden') === 'true' || Boolean(s.getAttribute('aria-label')));
                }""")
                check(f"[{vp_name}] SVGs have aria-label or aria-hidden", svg_ok, "SVG missing aria-label")

                # 5. Primary/action button tap-target height >= 36px
                small_btns = page.evaluate("""() => {
                    const btns = Array.from(document.querySelectorAll('button.btn, button.bar__btn')).filter(b => !b.hidden && b.offsetParent !== null);
                    return btns.map(b => ({ text: b.textContent.trim(), h: b.getBoundingClientRect().height })).filter(x => x.h < 36);
                }""")
                check(f"[{vp_name}] Visible buttons tap-target >= 36px", len(small_btns) == 0, f"small={small_btns}")

                # 6. Keyboard Tab focusability
                page.keyboard.press("Tab")
                active_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : 'NONE'")
                check(f"[{vp_name}] Keyboard Tab moves focus", active_tag not in ("BODY", "HTML", "NONE"), f"active={active_tag}")

                # 7. Interactive dual-gate workflow: initial preview -> Run check (Pass)
                check(f"[{vp_name}] Initial preview gate pass", "Preview: pass" in page.locator("#gateV").inner_text(), page.locator("#gateV").inner_text())
                page.locator("#runBtn").click()
                page.wait_for_function("() => document.getElementById('resPill').textContent.trim() === 'Pass'", timeout=10000)
                check(f"[{vp_name}] Run check returns Pass", page.locator("#cLastV").inner_text().strip() == "Pass" and page.locator("#cRunsV").inner_text().strip() == "1", "")
                check(f"[{vp_name}] Print button & copy code visible after run", not page.locator("#printBtn").is_hidden() and page.locator("#copyBtn").is_visible(), "")

                # 8. Slider / input live redraw & stale indicator
                page.locator("#dc").fill("30")
                page.locator("#dc").dispatch_event("input")
                check(f"[{vp_name}] Live board redraws to hold", "Preview: hold" in page.locator("#gateV").inner_text(), page.locator("#gateV").inner_text())
                check(f"[{vp_name}] Stale badge appears on edit", not page.locator("#stale").is_hidden(), "stale still hidden")

                # 9. Load failing example & run -> Hold
                page.locator("#failBtn").click()
                page.wait_for_function("() => document.getElementById('resPill').textContent.trim() === 'Hold'", timeout=10000)
                check(f"[{vp_name}] Failing preset returns Hold", page.locator("#cLastV").inner_text().strip() == "Hold" and page.locator("#cRunsV").inner_text().strip() == "2", "")

                # Re-check horizontal overflow AFTER result table & receipts render!
                overflow_after = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                check(
                    f"[{vp_name}] Zero horizontal overflow after result render",
                    overflow_after["sw"] <= overflow_after["iw"] + 2,
                    f"scrollWidth={overflow_after['sw']} > innerWidth={overflow_after['iw']}",
                )

                # 10. Reset button
                page.locator("#resetBtn").click()
                check(f"[{vp_name}] Reset restores Not run", page.locator("#resPill").inner_text().strip() == "Not run", "")

                # 11. Theme toggle
                before_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                page.locator("[data-sd-theme-toggle]").click()
                after_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                check(f"[{vp_name}] Theme toggle switches light/dark", before_theme != after_theme, f"{before_theme} -> {after_theme}")

                # 12. Zero console & page errors
                check(f"[{vp_name}] Zero console errors", len(console_errors) == 0, str(console_errors))
                check(f"[{vp_name}] Zero JS page errors", len(page_errors) == 0, str(page_errors))

                ctx.close()
        finally:
            browser.close()

    return {"passed": checks_passed, "total": checks_passed + len(failures), "failures": failures}


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="nb_autonomic_qa_") as td:
        srv, base_url, _ = start_ephemeral_server(Path(td))
        try:
            print("=== 1. Backend API & Contract Tests ===")
            r_api = run_backend_api_tests(base_url)
            print(f"Backend API: {r_api['passed']}/{r_api['total']} passed")
            for f in r_api["failures"]:
                print("  FAIL:", f)

            print("\n=== 2. Property-Based Fuzzing (80 cases) ===")
            r_prop = run_property_based_tests(base_url)
            print(f"Property-Based: {r_prop['passed']}/{r_prop['total']} passed")
            for f in r_prop["failures"][:10]:
                print("  FAIL:", f)

            print("\n=== 3. Mutation Testing ===")
            r_mut = run_mutation_tests()
            print(f"Mutation Kill Score: {r_mut['killed']}/{r_mut['total']} ({r_mut['score_pct']}%)")
            for f in r_mut["failures"]:
                print("  FAIL:", f)

            print("\n=== 4. Load & Concurrency Testing (60 concurrent) ===")
            r_load = run_load_tests(srv, base_url)
            print(
                f"Load: {r_load['requests']} reqs, {r_load['errors']} errors, "
                f"p50={r_load['p50_ms']}ms, p95={r_load['p95_ms']}ms, "
                f"{r_load['req_per_s']} req/s, request_queue_size={r_load['request_queue_size']}"
            )
            for f in r_load["failures"]:
                print("  FAIL:", f)

            print("\n=== 5 & 6. Frontend E2E + UX/HCI (Playwright 1440px & 390px) ===")
            r_ui = run_playwright_e2e_hci_tests(base_url)
            print(f"Playwright E2E+HCI: {r_ui['passed']}/{r_ui['total']} passed")
            for f in r_ui["failures"]:
                print("  FAIL:", f)

            all_failures = r_api["failures"] + r_prop["failures"] + r_mut["failures"] + r_load["failures"] + r_ui["failures"]
            print("\n" + ("ALL 6 DIMENSIONS PASSED (100%)" if not all_failures else f"TOTAL FAILURES: {len(all_failures)}"))
            return 0 if not all_failures else 1
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
