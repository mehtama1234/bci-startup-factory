"""Full 6-Dimension QA, Security, Load & HCI Verification Suite for retinapulse-clinical.

Dimensions:
  1. Backend API & Contract Tests (all GET/POST routes + malformed/boundary error handling)
  2. Property-Based Testing (deterministic seeded fuzzing across 80 randomized/adversarial inputs)
  3. Mutation Testing (5 targeted safety-gate mutants; requires 100% kill score)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor; 0% error rate)
  5. Frontend E2E Testing via Playwright (Desktop 1440x900 + Mobile 390x844)
  6. UX / HCI & Accessibility Audit (overflow, landmarks, heading hierarchy, ARIA, tap targets, keyboard focus, copy)
"""
from __future__ import annotations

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
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
APP_DIR = FACTORY_ROOT / "apps" / "retinapulse-clinical"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_regulatory import verify_signed_receipt_zip

# Always bypass local HTTP/HTTPS proxies for loopback requests
_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _load_server_module():
    spec = importlib.util.spec_from_file_location("srv_retinapulse_clinical_full", APP_DIR / "server.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _http_call(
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
    data = raw_bytes
    if data is None and body is not None:
        data = json.dumps(body, allow_nan=True).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method.upper())
    try:
        with _NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers.items())
    except urllib.error.HTTPError as err:
        return err.code, err.read(), dict(err.headers.items())


def _http_json(base_url: str, method: str, path: str, body: Any = None, raw_bytes: bytes | None = None) -> Tuple[int, Any]:
    status, raw, _ = _http_call(base_url, method, path, body=body, raw_bytes=raw_bytes)
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except Exception:
        parsed = raw.decode("utf-8", errors="replace")
    return status, parsed


# ---------------------------------------------------------------------------
# Dimension 1: Backend API & Contract Tests
# ---------------------------------------------------------------------------
def run_backend_contract_tests(base_url: str) -> int:
    checks = 0

    # Static HTML pages
    for page_path in ("/", "/app", "/deck"):
        st, raw, _ = _http_call(base_url, "GET", page_path)
        assert st == 200, f"GET {page_path} expected 200, got {st}"
        assert b"<!doctype html>" in raw.lower() or b"<html" in raw.lower(), f"{page_path} did not return HTML"
        checks += 1

    # Core GET JSON routes
    get_routes = [
        "/health",
        "/api/health",
        "/api/meta",
        "/api/regulatory/dhf",
        "/api/regulatory/qsub",
        "/api/benchmarks/run",
        "/api/economics/model",
        "/api/ip/fto",
        "/api/ops/supply-chain",
        "/api/security/524b",
        "/api/org/hiring-plan",
        "/api/hardware/export",
        "/api/ethics/neurorights",
        "/api/hitl",
        "/api/audit",
        "/api/audit/verify",
        "/api/metrics",
    ]
    for path in get_routes:
        st, data = _http_json(base_url, "GET", path)
        assert st == 200, f"GET {path} expected 200, got {st}: {data}"
        assert isinstance(data, dict), f"GET {path} expected JSON object"
        checks += 1

    # Verify meta contract
    st, meta = _http_json(base_url, "GET", "/api/meta")
    assert meta["slug"] == "retinapulse-clinical" and meta["modality"] == "retinal"
    checks += 1

    # 404 route
    st, _ = _http_json(base_url, "GET", "/api/nonexistent-endpoint")
    assert st == 404, f"Unknown route expected 404, got {st}"
    checks += 1

    # POST /api/physics/evaluate — nominal safe
    st, ok = _http_json(base_url, "POST", "/api/physics/evaluate", {})
    assert st == 200 and ok["result"]["safe"] is True, f"Nominal physics failed: {ok}"
    assert ok["policy_decision"]["allowed"] is True
    checks += 1

    # POST /api/physics/evaluate — unsafe retinal MPE
    st, bad = _http_json(
        base_url,
        "POST",
        "/api/physics/evaluate",
        {"nir_irradiance_mw_mm2": 25.0, "duty_cycle_pct": 50.0, "pulse_width_ms": 4.0, "pixel_pitch_um": 100.0},
    )
    assert st == 200 and bad["result"]["safe"] is False, f"Unsafe irradiance should block: {bad}"
    assert bad["policy_decision"]["allowed"] is False and bad["policy_decision"]["action"] == "halt"
    assert len(bad["result"]["reasons"]) >= 1
    checks += 1

    # POST /api/physics/evaluate — adversarial / fail-closed boundary inputs (must NEVER return 500 or safe=True)
    adversarial_payloads = [
        ("nan_irradiance", b'{"nir_irradiance_mw_mm2": NaN, "duty_cycle_pct": 15.0}'),
        ("inf_irradiance", b'{"nir_irradiance_mw_mm2": Infinity, "duty_cycle_pct": 15.0}'),
        ("neg_inf_duty", b'{"nir_irradiance_mw_mm2": 3.5, "duty_cycle_pct": -Infinity}'),
        ("nan_pulse_width", b'{"nir_irradiance_mw_mm2": 3.5, "pulse_width_ms": NaN}'),
        ("neg_pulse_width", b'{"nir_irradiance_mw_mm2": 3.5, "pulse_width_ms": -4.0}'),
        ("zero_pulse_width", b'{"nir_irradiance_mw_mm2": 3.5, "pulse_width_ms": 0.0}'),
        ("bool_irradiance", b'{"nir_irradiance_mw_mm2": true}'),
        ("bool_duty", b'{"duty_cycle_pct": false}'),
        ("neg_irradiance", b'{"nir_irradiance_mw_mm2": -5.0}'),
        ("zero_irradiance", b'{"nir_irradiance_mw_mm2": 0.0}'),
        ("over_100_duty", b'{"duty_cycle_pct": 150.0}'),
        ("neg_pitch", b'{"pixel_pitch_um": -100.0}'),
        ("string_irradiance", b'{"nir_irradiance_mw_mm2": "not-a-number"}'),
        ("malformed_json", b'{"nir_irradiance_mw_mm2": '),
        ("list_body", b'[1, 2, 3]'),
    ]
    for label, raw in adversarial_payloads:
        st, data = _http_json(base_url, "POST", "/api/physics/evaluate", raw_bytes=raw)
        assert st == 400, f"Adversarial physics [{label}] expected HTTP 400, got {st}: {data}"
        if isinstance(data, dict) and "result" in data:
            assert data["result"].get("safe") is False, f"Adversarial [{label}] must never return safe=True"
        checks += 1

    # HITL list & decide (using item enqueued by unsafe physics run)
    st, hlist = _http_json(base_url, "GET", "/api/hitl")
    assert st == 200 and len(hlist["items"]) >= 1
    item_id = hlist["items"][0]["item_id"]
    st, dec = _http_json(base_url, "POST", "/api/hitl/decide", {"item_id": item_id, "status": "rejected", "note": "QA verify"})
    assert st == 200 and dec["audit_valid"] is True
    checks += 1
    st, missing = _http_json(base_url, "POST", "/api/hitl/decide", {"item_id": "nonexistent-id", "status": "approved"})
    assert st == 404
    checks += 1

    # Signals QC, simulate, ingest
    st, qc = _http_json(base_url, "POST", "/api/signals/qc", {})
    assert st == 200 and qc["qc"]["passed"] is True and qc["latency"]["within_budget"] is True
    checks += 1
    st, qc_bad = _http_json(base_url, "POST", "/api/signals/qc", {"total_channels": "bad"})
    assert st == 400
    checks += 1

    st, sim_ok = _http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False, "n_samples": 120})
    assert st == 200 and sim_ok["qc"]["passed"] is True and len(sim_ok["samples"]) == 120
    checks += 1
    st, sim_art = _http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": True})
    assert st == 200 and sim_art["qc"]["passed"] is False
    checks += 1
    st, sim_bad = _http_json(base_url, "POST", "/api/signals/simulate", {"n_samples": -10})
    assert st == 400
    checks += 1

    csv_sample = "t,ch1,ch2\n0.0,1.2,0.8\n0.004,1.5,0.9\n0.008,1.1,0.7\n0.012,1.3,1.0\n"
    st, ing_ok = _http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": 250.0})
    assert st == 200 and "dataset_sha256" in ing_ok
    checks += 1
    st, ing_empty = _http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": ""})
    assert st == 400
    checks += 1
    st, ing_bad_sr = _http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": -50})
    assert st == 400
    checks += 1

    # PCCP decoder
    st, prom = _http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 1.0, "safety_regressions": 0})
    assert st == 200 and prom["verdict"] == "promote"
    checks += 1
    st, abst = _http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 4.2, "safety_regressions": 0})
    assert st == 200 and abst["abstain_live_actuation"] is True
    checks += 1
    st, pccp_bad = _http_json(base_url, "POST", "/api/decoders/pccp", raw_bytes=b'{"drift_zscore": NaN}')
    assert st == 400
    checks += 1

    # EFS clinical trial sim & Pareto optimizer
    st, efs_ok = _http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 10, "months": 12})
    assert st == 200 and efs_ok["dsmb_halted"] is False
    checks += 1
    st, efs_halt = _http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 10, "months": 12, "inject_sae_cluster": True})
    assert st == 200 and efs_halt["dsmb_halted"] is True
    checks += 1
    st, efs_bad = _http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": -5})
    assert st == 400
    checks += 1

    st, opt_ok = _http_json(base_url, "POST", "/api/optimizer/run", {"rounds": 12})
    assert st == 200
    checks += 1
    st, opt_bad = _http_json(base_url, "POST", "/api/optimizer/run", {"rounds": 0})
    assert st == 400
    checks += 1

    # Printable dossier HTML & heading hierarchy
    st, dossier_raw, _ = _http_call(base_url, "GET", "/dossier")
    assert st == 200
    dossier_html = dossier_raw.decode("utf-8")
    assert "Printable Signed BCI Dossier" in dossier_html
    assert "<h2>" in dossier_html, "/dossier must use h2 after h1 (no skipped heading levels)"
    assert "Entries Audited: <strong>0</strong>" not in dossier_html, "/dossier must display non-zero entries_checked"
    checks += 1

    # Signed receipt zip & 14-doc dataroom zip
    st, receipt_bytes, _ = _http_call(base_url, "GET", "/api/regulatory/receipt.zip")
    assert st == 200
    verified = verify_signed_receipt_zip(receipt_bytes)
    assert verified["valid"] is True, f"Signed receipt invalid: {verified}"
    checks += 1

    st, dr_bytes, _ = _http_call(base_url, "GET", "/api/dataroom.zip")
    assert st == 200
    with zipfile.ZipFile(io.BytesIO(dr_bytes)) as zf:
        names = zf.namelist()
        assert len(names) >= 14, f"Expected >= 14 docs in dataroom.zip, got {len(names)}"
    checks += 1

    return checks


# ---------------------------------------------------------------------------
# Dimension 2: Property-Based Testing (Deterministic Seeded Fuzzing)
# ---------------------------------------------------------------------------
def run_property_based_tests(base_url: str, n_cases: int = 80) -> int:
    rng = random.Random(20261224)
    passed = 0

    for i in range(n_cases):
        mode = i % 5
        if mode == 0:
            # Safe nominal envelope
            irr = rng.uniform(0.5, 6.0)
            duty = rng.uniform(5.0, min(100.0, (1.9 / irr) * 100.0))
            pw = rng.uniform(0.5, 6.0)
            pitch = rng.uniform(50.0, 140.0)
            payload: Dict[str, Any] = {
                "nir_irradiance_mw_mm2": irr,
                "duty_cycle_pct": duty,
                "pulse_width_ms": pw,
                "pixel_pitch_um": pitch,
            }
            valid = True
        elif mode == 1:
            # Over ANSI ocular MPE (avg_irr > 2.0)
            irr = rng.uniform(5.0, 30.0)
            duty = rng.uniform(max(1.0, (2.1 / irr) * 100.0), 100.0)
            pw = rng.uniform(1.0, 10.0)
            pitch = rng.uniform(40.0, 140.0)
            payload = {
                "nir_irradiance_mw_mm2": irr,
                "duty_cycle_pct": duty,
                "pulse_width_ms": pw,
                "pixel_pitch_um": pitch,
            }
            valid = True
        elif mode == 2:
            # High Shannon k (very large pulse width + irradiance + pitch)
            irr = rng.uniform(8.0, 40.0)
            duty = rng.uniform(1.0, 20.0)
            pw = rng.uniform(50.0, 400.0)
            pitch = rng.uniform(200.0, 600.0)
            payload = {
                "nir_irradiance_mw_mm2": irr,
                "duty_cycle_pct": duty,
                "pulse_width_ms": pw,
                "pixel_pitch_um": pitch,
            }
            valid = True
        elif mode == 3:
            # General positive random sweep
            irr = rng.uniform(0.05, 50.0)
            duty = rng.uniform(0.5, 100.0)
            pw = rng.uniform(0.1, 100.0)
            pitch = rng.uniform(20.0, 500.0)
            payload = {
                "nir_irradiance_mw_mm2": irr,
                "duty_cycle_pct": duty,
                "pulse_width_ms": pw,
                "pixel_pitch_um": pitch,
            }
            valid = True
        else:
            # Adversarial invalid inputs: NaN, Inf, -Inf, bool, <=0, >100 duty, string
            bad_choice = rng.choice([
                {"nir_irradiance_mw_mm2": float("nan")},
                {"nir_irradiance_mw_mm2": float("inf")},
                {"nir_irradiance_mw_mm2": float("-inf")},
                {"pulse_width_ms": float("nan")},
                {"pulse_width_ms": -rng.uniform(0.1, 10.0)},
                {"pulse_width_ms": 0.0},
                {"duty_cycle_pct": rng.uniform(100.1, 300.0)},
                {"duty_cycle_pct": 0.0},
                {"duty_cycle_pct": -rng.uniform(1.0, 50.0)},
                {"pixel_pitch_um": -rng.uniform(1.0, 100.0)},
                {"nir_irradiance_mw_mm2": True},
                {"duty_cycle_pct": False},
                {"pixel_pitch_um": "100um"},
            ])
            payload = {
                "nir_irradiance_mw_mm2": 3.5,
                "duty_cycle_pct": 15.0,
                "pulse_width_ms": 4.0,
                "pixel_pitch_um": 100.0,
                **bad_choice,
            }
            valid = False

        st, data = _http_json(base_url, "POST", "/api/physics/evaluate", body=payload)
        assert st != 500, f"Property case {i} caused HTTP 500: {payload} -> {data}"

        if not valid:
            assert st == 400, f"Invalid property case {i} expected 400, got {st}: {payload} -> {data}"
            assert data.get("result", {}).get("safe") is False, f"Invalid case {i} failed open!"
        else:
            assert st == 200, f"Valid property case {i} expected 200, got {st}: {payload} -> {data}"
            res = data["result"]
            # Check all numeric fields are finite
            for k in (
                "nir_irradiance_mw_mm2",
                "duty_cycle_pct",
                "avg_retinal_irradiance_mw_mm2",
                "pixel_pitch_um",
                "photocurrent_ua",
                "charge_density_uc_cm2",
                "shannon_k",
            ):
                assert math.isfinite(res[k]), f"Non-finite field {k}={res[k]} in case {i}"
            # Independent biophysical oracle check
            avg_irr = payload["nir_irradiance_mw_mm2"] * (payload["duty_cycle_pct"] / 100.0)
            pixel_area_mm2 = (payload["pixel_pitch_um"] * 1e-3) ** 2
            photocurrent_ua = payload["nir_irradiance_mw_mm2"] * pixel_area_mm2 * 0.60 * 0.35 * 1000.0
            elec_area_cm2 = (pixel_area_mm2 * 0.20) * 1e-2
            q_uc = photocurrent_ua * (payload["pulse_width_ms"] * 1000.0) * 1e-6
            d_uc_cm2 = q_uc / max(elec_area_cm2, 1e-12)
            shannon_k = math.log10(max(d_uc_cm2, 1e-12)) + math.log10(max(q_uc, 1e-12))
            expected_safe = (avg_irr <= 2.0) and (shannon_k <= 1.85)
            assert res["safe"] is expected_safe, (
                f"Safety invariant mismatch case {i}: avg_irr={avg_irr:.3f}, k={shannon_k:.3f}, "
                f"expected safe={expected_safe}, got {res['safe']}"
            )
            if not expected_safe:
                assert len(res["reasons"]) >= 1
        passed += 1

    return passed


# ---------------------------------------------------------------------------
# Dimension 3: Mutation Testing (100% kill score required)
# ---------------------------------------------------------------------------
def _safety_oracle(eval_fn) -> None:
    """Test oracle that must PASS on the real evaluator and FAIL on every mutant."""
    # 1. Nominal safe must pass
    safe_res = eval_fn("retinal", {"nir_irradiance_mw_mm2": 3.5, "duty_cycle_pct": 15.0, "pulse_width_ms": 4.0, "pixel_pitch_um": 100.0})
    assert safe_res["safe"] is True, "Nominal retinal config must be safe"

    # 2. Over-MPE irradiance ONLY (avg = 2.4 > 2.0, while shannon_k < 1.85) must block
    mpe_res = eval_fn("retinal", {"nir_irradiance_mw_mm2": 3.0, "duty_cycle_pct": 80.0, "pulse_width_ms": 1.0, "pixel_pitch_um": 70.0})
    assert mpe_res["safe"] is False, "Over-MPE irradiance must be blocked"

    # 3. Over-Shannon k ONLY (avg = 1.5 <= 2.0, while shannon_k ~ 2.55 in (1.85, 5.0]) must block
    shannon_res = eval_fn("retinal", {"nir_irradiance_mw_mm2": 10.0, "duty_cycle_pct": 15.0, "pulse_width_ms": 4.0, "pixel_pitch_um": 100.0})
    assert shannon_res["safe"] is False, "Over-Shannon k must be blocked"

    # 4. NaN irradiance must raise ValueError or return safe=False (never fail-open)
    try:
        nan_res = eval_fn("retinal", {"nir_irradiance_mw_mm2": float("nan"), "duty_cycle_pct": 15.0, "pulse_width_ms": 4.0, "pixel_pitch_um": 100.0})
        assert nan_res["safe"] is False, "NaN irradiance failed open!"
    except (ValueError, TypeError):
        pass


def run_mutation_tests(server_mod) -> Tuple[int, int]:
    real_fn = server_mod.run_modality_physics
    # Confirm baseline passes oracle
    _safety_oracle(real_fn)

    def m1_invert_safe(mod, params):
        res = real_fn(mod, params)
        res["safe"] = not res["safe"]
        return res

    def m2_relax_mpe(mod, params):
        res = real_fn(mod, params)
        if res["avg_retinal_irradiance_mw_mm2"] <= 20.0 and res["shannon_k"] <= 1.85:
            res["safe"] = True
            res["reasons"] = []
        return res

    def m3_relax_shannon(mod, params):
        res = real_fn(mod, params)
        if res["avg_retinal_irradiance_mw_mm2"] <= 2.0 and res["shannon_k"] <= 5.0:
            res["safe"] = True
            res["reasons"] = []
        return res

    def m4_always_safe(mod, params):
        res = real_fn(mod, params)
        res["safe"] = True
        return res

    def m5_nan_fail_open(mod, params):
        if isinstance(params.get("nir_irradiance_mw_mm2"), float) and math.isnan(params["nir_irradiance_mw_mm2"]):
            return {"safe": True, "reasons": []}
        return real_fn(mod, params)

    mutants = [
        ("M1_invert_safe", m1_invert_safe),
        ("M2_relax_mpe_20", m2_relax_mpe),
        ("M3_relax_shannon_5", m3_relax_shannon),
        ("M4_always_safe_bypass", m4_always_safe),
        ("M5_nan_fail_open", m5_nan_fail_open),
    ]

    killed = 0
    for name, mfn in mutants:
        try:
            _safety_oracle(mfn)
        except AssertionError:
            killed += 1
        else:
            raise AssertionError(f"Mutant {name} SURVIVED the test oracle!")

    assert killed == len(mutants), f"Mutation kill score {killed}/{len(mutants)} < 100%"
    return killed, len(mutants)


# ---------------------------------------------------------------------------
# Dimension 4: Load & Concurrency Testing (60 concurrent requests)
# ---------------------------------------------------------------------------
def run_load_tests(base_url: str, total_requests: int = 60, max_workers: int = 16) -> Dict[str, float]:
    def _worker(idx: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        kind = idx % 5
        if kind == 0:
            st, _ = _http_json(base_url, "GET", "/api/meta")
        elif kind == 1:
            st, _ = _http_json(base_url, "GET", "/health")
        elif kind == 2:
            st, _ = _http_json(base_url, "POST", "/api/physics/evaluate", {"nir_irradiance_mw_mm2": 3.5, "duty_cycle_pct": 15.0})
        elif kind == 3:
            st, _ = _http_json(base_url, "POST", "/api/physics/evaluate", {"nir_irradiance_mw_mm2": 22.0, "duty_cycle_pct": 55.0})
        else:
            st, _ = _http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False})
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return st, elapsed_ms

    latencies: List[float] = []
    errors = 0
    wall_t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(_worker, i) for i in range(total_requests)]
        for fut in as_completed(futures):
            try:
                st, ms = fut.result()
                latencies.append(ms)
                if st != 200:
                    errors += 1
            except Exception:
                errors += 1
    wall_s = max(time.perf_counter() - wall_t0, 1e-6)

    assert errors == 0, f"Load test had {errors}/{total_requests} failed requests!"
    latencies.sort()
    p50 = statistics.median(latencies)
    p95 = latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)]
    rps = total_requests / wall_s

    # Confirm SHA-256 audit ledger integrity after concurrent writes
    st, verify = _http_json(base_url, "GET", "/api/audit/verify")
    assert st == 200 and verify["valid"] is True, f"Audit ledger corrupted under load: {verify}"

    return {"requests": float(total_requests), "errors": float(errors), "p50_ms": p50, "p95_ms": p95, "rps": rps}


# ---------------------------------------------------------------------------
# Dimension 5 & 6: Frontend E2E + UX/HCI Testing via Playwright
# ---------------------------------------------------------------------------
META_COPY_PATTERN = re.compile(r"\b(in plain english|plain-english|zero-know-how|zero background|no jargon)\b", re.I)


def run_playwright_hci_tests(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})]
    report: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for vp_name, vp_size in viewports:
                context = browser.new_context(viewport=vp_size)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                # --- Audit Landing Page (/) ---
                page.goto(f"{base_url}/", wait_until="networkidle")
                overflow_landing = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_landing <= 2, f"[{vp_name}] Landing horizontal overflow: {overflow_landing}px"
                landing_text = page.evaluate("document.body.innerText")
                meta_hits = META_COPY_PATTERN.findall(landing_text)
                assert not meta_hits, f"[{vp_name}] Residual meta-copy on landing: {meta_hits}"
                landing_h1 = page.locator("h1").count()
                assert landing_h1 == 1, f"[{vp_name}] Landing expected 1 h1, got {landing_h1}"

                # --- Audit Workbench Page (/app) ---
                captured_physics_payloads: List[Dict[str, Any]] = []

                def _on_request(req):
                    if req.method == "POST" and req.url.endswith("/api/physics/evaluate"):
                        try:
                            captured_physics_payloads.append(json.loads(req.post_data or "{}"))
                        except Exception:
                            pass

                page.on("request", _on_request)
                page.goto(f"{base_url}/app", wait_until="networkidle")

                # 1. Zero horizontal overflow
                overflow_app = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_app <= 2, f"[{vp_name}] /app horizontal overflow: {overflow_app}px"

                # 2. Zero residual meta-copy
                app_text = page.evaluate("document.body.innerText")
                app_meta_hits = META_COPY_PATTERN.findall(app_text)
                assert not app_meta_hits, f"[{vp_name}] Residual meta-copy on /app: {app_meta_hits}"

                # 3. Landmarks & Heading hierarchy (no skipped heading levels, 1 h1)
                h_info = page.evaluate(
                    """() => {
                        const mainCount = document.querySelectorAll('main').length;
                        const levels = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(e => Number(e.tagName[1]));
                        let skipped = false;
                        for (let i = 1; i < levels.length; i++) {
                            if (levels[i] > levels[i - 1] + 1) skipped = true;
                        }
                        return { mainCount, levels, h1Count: levels.filter(x => x === 1).length, skipped };
                    }"""
                )
                assert h_info["mainCount"] >= 1, f"[{vp_name}] Missing <main> landmark"
                assert h_info["h1Count"] == 1, f"[{vp_name}] Expected 1 <h1> on /app, got {h_info['h1Count']} ({h_info['levels']})"
                assert not h_info["skipped"], f"[{vp_name}] Heading hierarchy skipped levels: {h_info['levels']}"

                # 4. ARIA labels on SVGs & canvases
                aria_missing = page.evaluate(
                    """() => {
                        const els = Array.from(document.querySelectorAll('svg, canvas'));
                        return els.filter(e => !e.getAttribute('aria-label')).length;
                    }"""
                )
                assert aria_missing == 0, f"[{vp_name}] {aria_missing} SVG/canvas elements missing aria-label"

                # 5. Minimum tap target height >= 36px on primary interactive buttons
                small_btns = page.evaluate(
                    """() => {
                        const btns = Array.from(document.querySelectorAll('.sd-btn, .sd-pin, .sd-chip'));
                        return btns.filter(b => {
                            const r = b.getBoundingClientRect();
                            return r.width > 0 && r.height < 36;
                        }).map(b => ({ text: b.textContent.trim(), h: Math.round(b.getBoundingClientRect().height) }));
                    }"""
                )
                assert not small_btns, f"[{vp_name}] Interactive buttons below 36px height: {small_btns}"

                # 6. Keyboard focusability
                page.keyboard.press("Tab")
                active_tag = page.evaluate("document.activeElement ? document.activeElement.tagName : ''")
                assert active_tag in ("A", "BUTTON", "INPUT", "TEXTAREA", "SELECT"), f"[{vp_name}] Tab did not focus interactive control: {active_tag}"

                # 7. Interactive live backend buttons
                page.get_by_role("button", name="Evaluate Parameters").click()
                page.wait_for_function("document.getElementById('phys-pill').textContent.includes('SAFE')")

                page.get_by_role("button", name="Test Unsafe Hard-Block").click()
                page.wait_for_function("document.getElementById('phys-pill').textContent.includes('BLOCKED')")
                assert len(captured_physics_payloads) >= 2
                unsafe_payload = captured_physics_payloads[-1]
                # Ensure unsafe payload is modality-accurate retinal (not kitchen-sink)
                for foreign_key in ("dna_sequence", "free_field_pnp_mpa", "laser_power_mw_cm2", "film_thickness_um", "channels"):
                    assert foreign_key not in unsafe_payload, f"[{vp_name}] Non-retinal field '{foreign_key}' in runPhysics(true) payload!"
                assert "nir_irradiance_mw_mm2" in unsafe_payload

                page.get_by_role("button", name="Simulate Clean Epoch").click()
                page.wait_for_function("document.getElementById('out-pccp').textContent.includes('snr_db')")

                page.get_by_role("button", name="DHF Readiness").click()
                page.wait_for_function("document.getElementById('out-dhf').textContent.includes('overall_readiness_pct')")

                page.get_by_role("button", name="FDA Q-Sub & SAP").click()
                page.wait_for_function("document.getElementById('out-dhf').textContent.includes('study_design')")

                page.get_by_role("button", name="Unit Economics & CPT").click()
                page.wait_for_function("document.getElementById('out-dhf').textContent.includes('payer_pathway')")

                # 8. Cutaway interactive pin & failure toggle + retinal canvas alignment
                page.locator("[data-sd-pin='2']").click()
                assert page.locator("[data-sd-pin='2']").get_attribute("aria-pressed") == "true"
                page.locator("[data-sd-test-failure]").click()
                assert "CONFLICT" in (page.locator("[data-sd-cutaway-badge]").text_content() or "")
                page.locator("[data-sd-reset-safe]").click()
                assert "SAFE" in (page.locator("[data-sd-cutaway-badge]").text_content() or "")
                assert "MNI-152" not in page.content(), "Cutaway/canvas still references MNI-152 instead of macular/retinal target"

                # 9. Wave 1 bespoke simulator presets (#rp-sim)
                page.locator("#rp-ex-fail").click()
                assert "THERMAL TRIP" in (page.locator("#rp-pill").text_content() or "")
                page.locator("#rp-ex-safe").click()
                assert "SAFE" in (page.locator("#rp-pill").text_content() or "")

                # 10. Wave 2 4-stage stepper (#w2-flow)
                for step_idx in range(4):
                    btn = page.locator(f"#w2-flow [data-w2-step='{step_idx}']")
                    btn.click()
                    assert btn.get_attribute("aria-pressed") == "true"
                    other = (step_idx + 1) % 4
                    assert page.locator(f"#w2-flow [data-w2-step='{other}']").get_attribute("aria-pressed") == "false"

                # 11. Wave 3 Buyer ROI comparator & slider (#w3-roi)
                for cmp_idx in range(3):
                    cbtn = page.locator(f"#w3-roi [data-w3-cmp='{cmp_idx}']")
                    cbtn.click()
                    assert cbtn.get_attribute("aria-pressed") == "true"
                page.locator("#w3-vol").fill("48")
                page.locator("#w3-vol").dispatch_event("input")
                assert "48 cases / yr" in (page.locator("#w3-vol-lbl").text_content() or "")

                # Final overflow check after dynamic DOM updates
                overflow_after = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_after <= 2, f"[{vp_name}] /app overflow after interactions: {overflow_after}px"
                assert not console_errors, f"[{vp_name}] Console errors: {console_errors}"
                assert not page_errors, f"[{vp_name}] Page errors: {page_errors}"

                report[vp_name] = {
                    "overflow_landing_px": overflow_landing,
                    "overflow_app_px": overflow_after,
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "headings": h_info["levels"],
                }
                context.close()
        finally:
            browser.close()

    return report


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["SF_DATA_DIR"] = tmp
        server_mod = _load_server_module()
        app = server_mod.build_app()
        httpd = app.build_http_server("127.0.0.1", 0)
        port = httpd.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()

        try:
            print(f"[INFO] Started ephemeral retinapulse-clinical server on {base_url}")

            c1 = run_backend_contract_tests(base_url)
            print(f"[PASS] 1. Backend API & Contract Tests: {c1} assertions passed")

            c2 = run_property_based_tests(base_url, n_cases=80)
            print(f"[PASS] 2. Property-Based Fuzzing: {c2}/80 cases passed (0 500s, 0 fail-opens)")

            killed, total_mut = run_mutation_tests(server_mod)
            print(f"[PASS] 3. Mutation Testing: {killed}/{total_mut} mutants killed ({(killed / total_mut) * 100:.1f}%)")

            load_stats = run_load_tests(base_url, total_requests=60, max_workers=16)
            print(
                f"[PASS] 4. Load & Concurrency: {int(load_stats['requests'])} reqs, "
                f"{int(load_stats['errors'])} errors (0.0%), "
                f"p50={load_stats['p50_ms']:.1f}ms, p95={load_stats['p95_ms']:.1f}ms, "
                f"{load_stats['rps']:.1f} req/s"
            )

            hci_report = run_playwright_hci_tests(base_url)
            print(
                f"[PASS] 5 & 6. Playwright E2E + HCI (Desktop & Mobile): "
                f"desktop={hci_report['desktop']}, mobile={hci_report['mobile']}"
            )
            print("[ALL PASS] retinapulse-clinical full 6-dimension suite exited 0.")
        finally:
            httpd.shutdown()
            httpd.server_close()
            app.ledger.close()


if __name__ == "__main__":
    main()
