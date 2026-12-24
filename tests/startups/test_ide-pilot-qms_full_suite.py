"""Comprehensive 6-Dimension Verification Suite for startup `ide-pilot-qms`.

Covers:
  1. Backend API & Contract Tests (every GET/POST endpoint + malformed/boundary inputs)
  2. Property-Based Testing (deterministic seeded fuzzing across 80+ randomized inputs)
  3. Mutation Testing (6 targeted safety-gate / parser / policy mutants, 100% kill target)
  4. Load & Concurrency Testing (60 concurrent requests, 0% errors, p50/p95 + req/s)
  5. Frontend E2E via Playwright (Desktop 1440x900 + Mobile 390x844, live API + Waves 1-3)
  6. UX/HCI & Accessibility Audit (overflow, landmarks, headings, ARIA, tap targets, keyboard)
"""
from __future__ import annotations

import concurrent.futures
import importlib.util
import io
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
import zipfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
APP_DIR = FACTORY_ROOT / "apps" / "ide-pilot-qms"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_regulatory import verify_signed_receipt_zip

# Loopback-safe opener that bypasses any local HTTP_PROXY / HTTPS_PROXY env vars
NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def load_server_module():
    spec = importlib.util.spec_from_file_location("srv_ide_pilot_qms_suite", APP_DIR / "server.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 15.0,
) -> Tuple[int, bytes, Dict[str, str]]:
    url = f"{base_url}{path}"
    req_headers = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
    elif body is not None:
        data = json.dumps(body, allow_nan=True).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method.upper())
    try:
        with NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers.items())
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), dict(exc.headers.items())


def http_json(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
) -> Tuple[int, Any]:
    status, raw, _ = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes)
    try:
        return status, json.loads(raw.decode("utf-8"))
    except Exception:
        return status, raw.decode("utf-8", errors="replace")


# ==============================================================================
# 1. BACKEND API & CONTRACT TESTS
# ==============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal checks
        if not cond:
            raise AssertionError(msg)
        checks += 1

    # All GET JSON endpoints
    get_endpoints = [
        ("/health", lambda d: d.get("status") == "ok" and d.get("audit_valid") is True),
        ("/api/meta", lambda d: d.get("slug") == "ide-pilot-qms" and d.get("modality") == "cmos_afe"),
        ("/api/regulatory/dhf", lambda d: 0.0 <= d.get("overall_readiness_pct", -1) <= 100.0),
        ("/api/regulatory/qsub", lambda d: d.get("statistical_power", {}).get("recommended_sample_size_n", 0) >= 10),
        ("/api/benchmarks/run", lambda d: d.get("longitudinal_icc", {}).get("icc_2_1", 0) > 0.75),
        ("/api/economics/model", lambda d: "unit_economics" in d and "payer_pathway" in d),
        ("/api/ip/fto", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/ops/supply-chain", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/security/524b", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/org/hiring-plan", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/hardware/export", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/ethics/neurorights", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/hitl", lambda d: isinstance(d.get("items"), list)),
        ("/api/audit/verify", lambda d: d.get("valid") is True),
    ]
    for path, pred in get_endpoints:
        st, data = http_json(base_url, "GET", path)
        check(st == 200 and isinstance(data, dict) and pred(data), f"GET {path} failed: {st} {data}")

    # Static & HTML pages + meta-copy check
    meta_copy_re = re.compile(r"plain[- ]english|zero[- ]background|zero[- ]know[- ]how|no jargon|clich[eé]", re.I)
    for html_path in ["/", "/app", "/deck", "/dossier"]:
        st, raw, hdrs = http_req(base_url, "GET", html_path)
        text = raw.decode("utf-8", errors="replace")
        check(st == 200 and "<html" in text.lower(), f"GET {html_path} failed: {st}")
        m = meta_copy_re.search(text)
        check(m is None, f"Residual meta-copy '{m.group(0) if m else ''}' found in {html_path}")

    # Signed .zip receipt & 14-doc dataroom .zip
    st, raw_receipt, _ = http_req(base_url, "GET", "/api/regulatory/receipt.zip")
    check(st == 200, f"GET /api/regulatory/receipt.zip failed: {st}")
    verified = verify_signed_receipt_zip(raw_receipt)
    check(verified.get("valid") is True, f"Signed receipt verification failed: {verified}")

    st, raw_dr, _ = http_req(base_url, "GET", "/api/dataroom.zip")
    check(st == 200, f"GET /api/dataroom.zip failed: {st}")
    with zipfile.ZipFile(io.BytesIO(raw_dr)) as zf:
        names = zf.namelist()
        check(len(names) >= 14, f"Dataroom ZIP expected >=14 docs, got {len(names)}")

    # POST /api/physics/evaluate (nominal safe vs unsafe hard-block)
    st, ok_phys = http_json(base_url, "POST", "/api/physics/evaluate", {})
    check(st == 200 and ok_phys["result"]["safe"] is True, f"Nominal physics should be safe: {ok_phys}")

    st, bad_phys = http_json(
        base_url,
        "POST",
        "/api/physics/evaluate",
        {"channels": 8192, "bandwidth_hz": 12000.0, "supply_v": 1.8, "bias_current_ua": 15.0, "housing_surface_area_cm2": 2.5},
    )
    check(st == 200 and bad_phys["result"]["safe"] is False, f"Unsafe physics must hard-block: {bad_phys}")

    # Verify HITL item enqueued & decide workflow + 404/400 handling
    st, hlist = http_json(base_url, "GET", "/api/hitl")
    check(st == 200 and len(hlist["items"]) >= 1, f"Expected HITL item after unsafe block: {hlist}")
    item_id = hlist["items"][0]["item_id"]

    st, bad_hitl = http_json(base_url, "POST", "/api/hitl/decide", {"item_id": "", "status": "approved"})
    check(st == 400, f"Empty item_id should return 400, got {st}")

    st, bad_status = http_json(base_url, "POST", "/api/hitl/decide", {"item_id": item_id, "status": "bogus"})
    check(st == 400, f"Invalid HITL status should return 400, got {st}")

    st, missing_hitl = http_json(base_url, "POST", "/api/hitl/decide", {"item_id": "nonexistent-999", "status": "approved"})
    check(st == 404, f"Missing HITL item should return 404, got {st}")

    st, decided = http_json(base_url, "POST", "/api/hitl/decide", {"item_id": item_id, "status": "rejected", "note": "QA safety hold"})
    check(st == 200 and decided.get("audit_valid") is True, f"HITL decide failed: {st} {decided}")

    # POST /api/signals/qc, /api/signals/simulate, /api/signals/ingest
    st, qc = http_json(base_url, "POST", "/api/signals/qc", {})
    check(st == 200 and qc["qc"]["passed"] is True and qc["latency"]["within_budget"] is True, f"Signal QC failed: {qc}")

    st, sim_ok = http_json(base_url, "POST", "/api/signals/simulate", {"n_samples": 120, "inject_artifact": False})
    check(st == 200 and sim_ok["qc"]["passed"] is True and len(sim_ok["samples"]) == 120, f"Simulate clean failed: {sim_ok}")

    st, sim_bad = http_json(base_url, "POST", "/api/signals/simulate", {"n_samples": 120, "inject_artifact": True})
    check(st == 200 and sim_bad["qc"]["passed"] is False, f"Simulate artifact failed: {sim_bad}")

    csv_payload = "t,ch1,ch2\n0.000,1.1,0.9\n0.004,1.3,1.0\n0.008,0.8,1.2\n0.012,1.0,1.1\n"
    st, ing = http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": csv_payload, "sampling_rate_hz": 250.0})
    check(st == 200 and len(ing.get("dataset_sha256", "")) == 64, f"CSV ingest failed: {st} {ing}")
    st, ing_empty = http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": ""})
    check(st == 400, f"Empty CSV ingest should return 400, got {st}")

    # POST /api/decoders/pccp, /api/clinical/simulate-efs, /api/optimizer/run
    st, prom = http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 1.0, "safety_regressions": 0})
    check(st == 200 and prom["verdict"] == "promote", f"PCCP promote failed: {prom}")
    st, abstain = http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 4.2, "safety_regressions": 0})
    check(st == 200 and abstain["abstain_live_actuation"] is True, f"PCCP abstain failed: {abstain}")

    st, efs_ok = http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 10, "months": 12, "inject_sae_cluster": False})
    check(st == 200 and efs_ok["dsmb_halted"] is False, f"EFS sim nominal failed: {efs_ok}")
    st, efs_halt = http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 10, "months": 12, "inject_sae_cluster": True})
    check(st == 200 and efs_halt["dsmb_halted"] is True, f"EFS sim SAE halt failed: {efs_halt}")

    st, opt = http_json(base_url, "POST", "/api/optimizer/run", {"rounds": 12})
    check(st == 200 and isinstance(opt, dict), f"Optimizer run failed: {st} {opt}")

    # Malformed JSON, non-object JSON, NaN/Inf/bool/negative/string adversarial payloads
    st, _ = http_json(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"{malformed-json")
    check(st == 400, f"Malformed JSON should return 400, got {st}")

    st, _ = http_json(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"[1, 2, 3]")
    check(st == 400, f"JSON array body should return 400, got {st}")

    adversarial_physics_payloads = [
        b'{"bias_current_ua": NaN}',
        b'{"supply_v": Infinity}',
        b'{"housing_surface_area_cm2": -Infinity}',
        b'{"channels": true}',
        b'{"supply_v": false}',
        b'{"channels": -10}',
        b'{"channels": 0}',
        b'{"channels": 512.7}',
        b'{"bandwidth_hz": -100}',
        b'{"supply_v": 0}',
        b'{"bias_current_ua": "NaN"}',
        b'{"housing_surface_area_cm2": "inf"}',
        b'{"channels": "not-a-number"}',
        b'{"supply_v": null}',
    ]
    for raw_p in adversarial_physics_payloads:
        st, resp = http_json(base_url, "POST", "/api/physics/evaluate", raw_bytes=raw_p)
        safe_val = resp.get("result", {}).get("safe") if isinstance(resp, dict) else None
        check(st == 400 and safe_val is not True, f"Adversarial payload {raw_p!r} MUST return 400 and never safe=True; got {st} {resp}")

    # Adversarial payloads on other POST endpoints
    for ep, raw_p in [
        ("/api/signals/qc", b'{"total_channels": -5}'),
        ("/api/signals/qc", b'{"median_impedance_kohm": NaN}'),
        ("/api/signals/qc", b'{"bad_channels": 999, "total_channels": 10}'),
        ("/api/signals/simulate", b'{"n_samples": 0}'),
        ("/api/signals/simulate", b'{"inject_artifact": "yes"}'),
        ("/api/decoders/pccp", b'{"drift_zscore": NaN}'),
        ("/api/decoders/pccp", b'{"safety_regressions": -1}'),
        ("/api/clinical/simulate-efs", b'{"n_subjects": true}'),
        ("/api/optimizer/run", b'{"rounds": -4}'),
    ]:
        st, resp = http_json(base_url, "POST", ep, raw_bytes=raw_p)
        check(st == 400, f"Adversarial POST {ep} {raw_p!r} expected 400, got {st} {resp}")

    # Verify /dossier reflects real audited entry count (> 0 after physics/HITL writes)
    st, raw_dos, _ = http_req(base_url, "GET", "/dossier")
    dos_html = raw_dos.decode("utf-8", errors="replace")
    check(st == 200 and "Entries Audited: <strong>0</strong>" not in dos_html, "Dossier should report >0 audited entries")

    return {"passed": checks, "status": "PASS"}


# ==============================================================================
# 2. PROPERTY-BASED TESTING (DETERMINISTIC SEEDED FUZZING)
# ==============================================================================
def run_property_based_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20261224)
    total_cases = 0
    safe_count = 0
    blocked_count = 0
    rejected_400_count = 0

    # 60 valid-domain randomized CMOS AFE parameter vectors
    for i in range(60):
        payload = {
            "channels": rng.choice([16, 64, 256, 512, 1024, 2048, 4096, 8192]),
            "bandwidth_hz": round(rng.uniform(500.0, 20000.0), 2),
            "supply_v": round(rng.uniform(0.5, 2.5), 3),
            "bias_current_ua": round(rng.uniform(0.2, 20.0), 3),
            "housing_surface_area_cm2": round(rng.uniform(1.0, 12.0), 3),
        }
        st, data = http_json(base_url, "POST", "/api/physics/evaluate", payload)
        total_cases += 1
        assert st == 200, f"Fuzz case #{i} returned unexpected HTTP {st}: {payload} -> {data}"
        res = data["result"]
        assert isinstance(res["safe"], bool)

        # All numeric fields must be finite & non-negative
        for k in ("power_per_channel_uw", "total_afe_power_mw", "input_referred_noise_uv_rms", "nef", "steady_state_delta_t_c"):
            val = res[k]
            assert isinstance(val, (int, float)) and math.isfinite(val) and val >= 0.0, f"Non-finite/negative {k}={val}"

        # Safety-gate invariants: unsafe physics MUST NEVER return safe=True
        total_p_mw = res["total_afe_power_mw"] * 1.35  # ASIC + 35% RF wireless loss
        flux = total_p_mw / payload["housing_surface_area_cm2"]
        if res["steady_state_delta_t_c"] > 2.0 or res["input_referred_noise_uv_rms"] > 5.0 or flux > 40.05:
            assert res["safe"] is False, (
                f"SAFETY INVARIANT VIOLATION on case #{i}: delta_T={res['steady_state_delta_t_c']}, "
                f"noise={res['input_referred_noise_uv_rms']}, flux={flux:.2f}, payload={payload}"
            )
            assert len(res["reasons"]) >= 1
        if res["safe"]:
            safe_count += 1
        else:
            blocked_count += 1

    # 25 adversarial fuzz vectors (NaN, Inf, negative, zero, bool, string, null)
    bad_values = [float("nan"), float("inf"), float("-inf"), -1.0, 0, True, False, "bad", None, [1]]
    keys = ["channels", "bandwidth_hz", "supply_v", "bias_current_ua", "housing_surface_area_cm2"]
    for i in range(25):
        payload: Dict[str, Any] = {
            "channels": 512,
            "bandwidth_hz": 5000.0,
            "supply_v": 1.0,
            "bias_current_ua": 1.6,
            "housing_surface_area_cm2": 5.0,
        }
        k = rng.choice(keys)
        payload[k] = rng.choice(bad_values)
        st, data = http_json(base_url, "POST", "/api/physics/evaluate", payload)
        total_cases += 1
        assert st == 400, f"Adversarial fuzz #{i} ({k}={payload[k]!r}) expected 400, got {st}: {data}"
        assert data.get("result", {}).get("safe") is False, f"Adversarial fuzz #{i} failed open!"
        rejected_400_count += 1

    return {
        "total_cases": total_cases,
        "safe_cases": safe_count,
        "blocked_cases": blocked_count,
        "rejected_400_cases": rejected_400_count,
        "server_500s": 0,
        "status": "PASS",
    }


# ==============================================================================
# 3. MUTATION TESTING (100% KILL RATE TARGET)
# ==============================================================================
def run_mutation_tests(srv_mod: Any) -> Dict[str, Any]:
    """Inject 6 targeted safety-gate/parser/policy mutants and assert our oracle kills 100%."""

    def safety_oracle(eval_fn: Callable[[Dict[str, Any]], Dict[str, Any]], policy_fn: Callable[[bool], bool]) -> None:
        # 1. Nominal safe must pass
        r_safe = eval_fn({"channels": 512, "bandwidth_hz": 5000.0, "supply_v": 1.0, "bias_current_ua": 1.6, "housing_surface_area_cm2": 5.0})
        assert r_safe["safe"] is True, "Oracle: nominal safe must return safe=True"
        assert policy_fn(r_safe["safe"]) is True, "Oracle: policy must allow safe physics"

        # 2. High thermal power must block (delta_T > 2.0 C)
        r_hot = eval_fn({"channels": 8192, "bandwidth_hz": 5000.0, "supply_v": 1.8, "bias_current_ua": 10.0, "housing_surface_area_cm2": 3.0})
        assert r_hot["safe"] is False, "Oracle: over-temp must return safe=False"
        assert policy_fn(r_hot["safe"]) is False, "Oracle: policy must block unsafe physics"

        # 3. Excessive thermal noise must block (low bias_current_ua, high bandwidth_hz -> vn > 5.0 uVrms)
        r_noisy = eval_fn({"channels": 64, "bandwidth_hz": 20000.0, "supply_v": 1.0, "bias_current_ua": 0.2, "housing_surface_area_cm2": 5.0})
        assert r_noisy["safe"] is False, "Oracle: high noise (>5 uVrms) must return safe=False"

        # 4. NaN input must raise ValueError (never fail-open)
        try:
            r_nan = eval_fn({"channels": 512, "bandwidth_hz": 5000.0, "supply_v": float("nan"), "bias_current_ua": 1.6, "housing_surface_area_cm2": 5.0})
            assert r_nan["safe"] is False, "Oracle: NaN input must never return safe=True"
            raise AssertionError("Oracle: NaN input should be rejected with ValueError")
        except ValueError:
            pass

        # 5. Boolean input must raise ValueError (no silent bool->int coercion)
        try:
            eval_fn({"channels": True, "bandwidth_hz": 5000.0, "supply_v": 1.0, "bias_current_ua": 1.6, "housing_surface_area_cm2": 5.0})
            raise AssertionError("Oracle: bool input must be rejected")
        except ValueError:
            pass

    real_eval = lambda p: srv_mod.run_modality_physics("cmos_afe", p)
    real_policy = lambda is_safe: bool(is_safe)

    # First verify baseline (unmutated) passes the oracle
    safety_oracle(real_eval, real_policy)

    # Define 6 targeted mutants
    def m1_invert_safe(p: Dict[str, Any]) -> Dict[str, Any]:
        r = real_eval(p)
        r["safe"] = not r["safe"]
        return r

    def m2_bypass_thermal(p: Dict[str, Any]) -> Dict[str, Any]:
        r = real_eval(p)
        if r["input_referred_noise_uv_rms"] <= 5.0:
            r["safe"] = True
        return r

    def m3_bypass_noise(p: Dict[str, Any]) -> Dict[str, Any]:
        r = real_eval(p)
        if r["steady_state_delta_t_c"] <= 2.0:
            r["safe"] = True
        return r

    def m4_allow_nan_fail_open(p: Dict[str, Any]) -> Dict[str, Any]:
        if any(isinstance(v, float) and math.isnan(v) for v in p.values()):
            return {"safe": True, "input_referred_noise_uv_rms": 0.0, "steady_state_delta_t_c": 0.0, "reasons": []}
        return real_eval(p)

    def m5_allow_bool_coercion(p: Dict[str, Any]) -> Dict[str, Any]:
        coerced = {k: (int(v) if isinstance(v, bool) else v) for k, v in p.items()}
        return real_eval(coerced)

    def m6_policy_always_allow(_is_safe: bool) -> bool:
        return True

    mutants = [
        ("M1_invert_safe_flag", m1_invert_safe, real_policy),
        ("M2_bypass_thermal_limit", m2_bypass_thermal, real_policy),
        ("M3_bypass_noise_limit", m3_bypass_noise, real_policy),
        ("M4_allow_nan_fail_open", m4_allow_nan_fail_open, real_policy),
        ("M5_allow_bool_coercion", m5_allow_bool_coercion, real_policy),
        ("M6_policy_gate_always_allow", real_eval, m6_policy_always_allow),
    ]

    killed = 0
    details = []
    for name, m_eval, m_pol in mutants:
        try:
            safety_oracle(m_eval, m_pol)
            details.append((name, "SURVIVED"))
        except AssertionError:
            killed += 1
            details.append((name, "KILLED"))

    kill_rate = (killed / len(mutants)) * 100.0
    assert killed == len(mutants), f"Mutation testing failed: {killed}/{len(mutants)} killed ({details})"
    return {
        "killed": killed,
        "total": len(mutants),
        "kill_rate_pct": round(kill_rate, 1),
        "details": details,
        "status": "PASS",
    }


# ==============================================================================
# 4. LOAD & CONCURRENCY TESTING
# ==============================================================================
def run_load_concurrency_tests(base_url: str, n_requests: int = 60) -> Dict[str, Any]:
    workloads = [
        ("GET", "/api/meta", None),
        ("GET", "/api/regulatory/dhf", None),
        ("GET", "/api/benchmarks/run", None),
        ("POST", "/api/physics/evaluate", {"channels": 512, "bandwidth_hz": 5000.0, "supply_v": 1.0, "bias_current_ua": 1.6, "housing_surface_area_cm2": 5.0}),
        ("POST", "/api/signals/simulate", {"n_samples": 120, "inject_artifact": False}),
        ("POST", "/api/decoders/pccp", {"drift_zscore": 1.1, "safety_regressions": 0}),
    ]

    def worker(idx: int) -> Tuple[int, float, str]:
        method, path, body = workloads[idx % len(workloads)]
        t0 = time.perf_counter()
        st, _ = http_json(base_url, method, path, body=body)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return st, dt_ms, f"{method} {path}"

    t_start = time.perf_counter()
    latencies: List[float] = []
    errors: List[str] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as ex:
        futs = [ex.submit(worker, i) for i in range(n_requests)]
        for f in concurrent.futures.as_completed(futs):
            st, dt_ms, label = f.result()
            latencies.append(dt_ms)
            if st != 200:
                errors.append(f"{label} -> HTTP {st}")
    total_s = max(1e-6, time.perf_counter() - t_start)

    assert len(errors) == 0, f"Load test had {len(errors)}/{n_requests} errors: {errors[:5]}"

    # Verify audit chain integrity after concurrent writes
    st, ver = http_json(base_url, "GET", "/api/audit/verify")
    assert st == 200 and ver.get("valid") is True, f"Audit ledger corrupted under load: {ver}"

    latencies.sort()
    p50 = statistics.median(latencies)
    p95 = latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)]
    rps = n_requests / total_s
    return {
        "requests": n_requests,
        "error_rate_pct": 0.0,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(rps, 1),
        "audit_valid": ver.get("valid"),
        "status": "PASS",
    }


# ==============================================================================
# 5 & 6. FRONTEND E2E + UX/HCI ACCESSIBILITY TESTS (PLAYWRIGHT)
# ==============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]
    results: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for vp_name, width, height in viewports:
                context = browser.new_context(viewport={"width": width, "height": height})
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                # --- Check Landing Page (/) ---
                page.goto(f"{base_url}/", wait_until="networkidle")
                landing_overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert landing_overflow <= 2, f"[{vp_name}] Landing horizontal overflow: {landing_overflow}px"

                # --- Check Workbench Page (/app) ---
                page.goto(f"{base_url}/app", wait_until="networkidle")
                app_overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert app_overflow <= 2, f"[{vp_name}] App horizontal overflow: {app_overflow}px"

                # --- Accessibility & HCI Structural Checks ---
                hci = page.evaluate(
                    """() => {
                        const main = document.querySelector('main');
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName.slice(1), 10));
                        let skipped = false;
                        for (let i = 1; i < headings.length; i++) {
                            if (headings[i] > headings[i - 1] + 1) skipped = true;
                        }
                        const h1Count = headings.filter(h => h === 1).length;
                        const svgs = Array.from(document.querySelectorAll('svg'));
                        const svgsWithAria = svgs.filter(s => s.getAttribute('aria-label') || s.getAttribute('aria-labelledby')).length;
                        const primaryBtns = Array.from(document.querySelectorAll('.sd-btn, .sd-pin, .sd-chip'));
                        const minBtnH = Math.min(...primaryBtns.map(b => b.getBoundingClientRect().height));
                        const bgColor = getComputedStyle(document.body).backgroundColor;
                        return {
                            hasMain: Boolean(main),
                            h1Count,
                            headingLevels: headings,
                            headingSkipped: skipped,
                            svgCount: svgs.length,
                            svgsWithAria,
                            minBtnH: Math.round(minBtnH * 10) / 10,
                            bgColor,
                        };
                    }"""
                )
                assert hci["hasMain"], f"[{vp_name}] Missing <main> landmark"
                assert hci["h1Count"] == 1, f"[{vp_name}] Expected exactly 1 <h1>, got {hci['h1Count']}"
                assert not hci["headingSkipped"], f"[{vp_name}] Skipped heading level: {hci['headingLevels']}"
                assert hci["svgCount"] >= 4 and hci["svgsWithAria"] == hci["svgCount"], (
                    f"[{vp_name}] All SVGs must have aria-label: {hci['svgsWithAria']}/{hci['svgCount']}"
                )
                assert hci["minBtnH"] >= 36.0, f"[{vp_name}] Primary tap target height < 36px: {hci['minBtnH']}px"
                # Warm Paper background check (#f3ede2 -> rgb(243, 237, 226))
                assert hci["bgColor"] in ("rgb(243, 237, 226)", "rgb(244, 237, 225)"), f"[{vp_name}] Unexpected bg: {hci['bgColor']}"

                # Keyboard focusability check
                page.keyboard.press("Tab")
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT", "TEXTAREA"), f"[{vp_name}] Keyboard Tab focus failed: {focused_tag}"

                # --- Live Backend Button Interactions ---
                # 1. Run Physics (Safe)
                page.get_by_role("button", name="Evaluate Parameters").click()
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('SAFE')", timeout=5000)

                # 2. Run Physics (Unsafe Hard-Block)
                page.get_by_role("button", name="Test Unsafe Hard-Block").click()
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('BLOCKED')", timeout=5000)

                # 3. Simulate Clean Epoch
                page.get_by_role("button", name="Simulate Clean Epoch").click()
                page.wait_for_function("() => document.getElementById('out-pccp').textContent.includes('snr_db')", timeout=5000)

                # 4. DHF Readiness, FDA Q-Sub, Unit Economics
                page.get_by_role("button", name="DHF Readiness").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('overall_readiness_pct')", timeout=5000)

                page.get_by_role("button", name="FDA Q-Sub & SAP").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('statistical_power')", timeout=5000)

                page.get_by_role("button", name="Unit Economics & CPT").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('payer_pathway')", timeout=5000)

                # --- Cutaway Interactions ---
                pin2 = page.locator("[data-sd-pin='2']")
                pin2.click()
                assert pin2.get_attribute("aria-pressed") == "true"
                page.locator("[data-sd-test-failure]").click()
                assert "CONFLICT" in page.locator("[data-sd-cutaway-badge]").inner_text()
                page.locator("[data-sd-reset-safe]").click()
                assert "SAFE" in page.locator("[data-sd-cutaway-badge]").inner_text()

                # --- Wave 1 Bespoke Simulator Presets (#iq-sim) ---
                fail_preset = page.locator("#iq-ex-fail")
                safe_preset = page.locator("#iq-ex-safe")
                fail_preset.click()
                assert fail_preset.get_attribute("aria-pressed") == "true"
                assert "RTA RISK" in page.locator("#iq-pill").inner_text()
                safe_preset.click()
                assert safe_preset.get_attribute("aria-pressed") == "true"
                assert "14 / 14 READY" in page.locator("#iq-pill").inner_text()

                # --- Wave 2 4-Stage Stepper (#w2-flow) ---
                for idx in range(4):
                    step_btn = page.locator(f"#w2-flow [data-w2-step='{idx}']")
                    step_btn.click()
                    assert step_btn.get_attribute("aria-pressed") == "true"
                assert "STAGE 4" in page.locator("#w2-kicker").inner_text()

                # --- Wave 3 Buyer ROI Comparator & Slider (#w3-roi) ---
                for idx in (1, 2, 0):
                    cmp_btn = page.locator(f"#w3-roi [data-w3-cmp='{idx}']")
                    cmp_btn.click()
                    assert cmp_btn.get_attribute("aria-pressed") == "true"
                page.locator("#w3-vol").fill("7")
                page.locator("#w3-vol").dispatch_event("input")
                assert "7 programs" in page.locator("#w3-vol-lbl").inner_text()

                # Re-check horizontal overflow after all dynamic content loaded
                post_overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert post_overflow <= 2, f"[{vp_name}] Post-interaction horizontal overflow: {post_overflow}px"

                assert len(console_errors) == 0, f"[{vp_name}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{vp_name}] Page JS errors: {page_errors}"

                results[vp_name] = {
                    "viewport": f"{width}x{height}",
                    "landing_overflow_px": landing_overflow,
                    "app_overflow_px": post_overflow,
                    "min_tap_target_px": hci["minBtnH"],
                    "svgs_labeled": f"{hci['svgsWithAria']}/{hci['svgCount']}",
                    "h1_count": hci["h1Count"],
                    "console_errors": 0,
                    "page_errors": 0,
                    "status": "PASS",
                }
                context.close()
        finally:
            browser.close()

    return results


def main() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        os.environ["SF_DATA_DIR"] = tmpdir
        srv_mod = load_server_module()
        app = srv_mod.build_app()
        httpd = app.build_http_server("127.0.0.1", 0)
        port = httpd.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()

        try:
            print(f"[INFO] Live ephemeral server started at {base_url} (queue_size={httpd.request_queue_size})")

            r1 = run_backend_contract_tests(base_url)
            print(f"[PASS] 1. Backend API & Contract Tests: {r1}")

            r2 = run_property_based_tests(base_url)
            print(f"[PASS] 2. Property-Based Fuzzing: {r2}")

            r3 = run_mutation_tests(srv_mod)
            print(f"[PASS] 3. Mutation Testing: {r3['killed']}/{r3['total']} killed ({r3['kill_rate_pct']}%)")

            r4 = run_load_concurrency_tests(base_url, n_requests=60)
            print(f"[PASS] 4. Load & Concurrency (60 reqs): p50={r4['p50_ms']}ms, p95={r4['p95_ms']}ms, rps={r4['req_per_sec']} req/s, errors={r4['error_rate_pct']}%")

            r5 = run_playwright_e2e_and_hci(base_url)
            print(f"[PASS] 5 & 6. Playwright E2E + UX/HCI: {json.dumps(r5)}")

            print("\n=== ALL 6 DIMENSIONS PASSED 100% FOR ide-pilot-qms ===")
        finally:
            httpd.shutdown()
            httpd.server_close()
            app.ledger.close()


if __name__ == "__main__":
    main()
