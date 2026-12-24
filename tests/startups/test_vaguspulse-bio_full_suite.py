"""Full 6-Dimension QA, Security, Load, E2E & HCI Suite for vaguspulse-bio.

Dimensions:
  1. Backend API & Contract Tests (all GET/POST endpoints + malformed/boundary errors)
  2. Property-Based Testing (deterministic seeded fuzzing across 80+ randomized inputs)
  3. Mutation Testing (5 targeted safety-gate mutants, asserting 100% kill score)
  4. Load & Concurrency Testing (60 concurrent requests, 0% errors, p50/p95 & req/s)
  5. Frontend E2E Testing via Playwright (Desktop 1440x900 & Mobile 390x844)
  6. UX / HCI / Accessibility & Modality-Alignment Checks (Desktop + Mobile)

Run directly:
    python tests/startups/test_vaguspulse-bio_full_suite.py
"""
from __future__ import annotations

import concurrent.futures
import importlib.util
import io
import json
import math
import os
import random
import statistics
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
APP_DIR = FACTORY_ROOT / "apps" / "vaguspulse-bio"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_regulatory import verify_signed_receipt_zip

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _load_server_module():
    spec = importlib.util.spec_from_file_location("vaguspulse_bio_server_suite", APP_DIR / "server.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _http_req(
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 15.0,
) -> Tuple[int, bytes, Dict[str, str]]:
    url = base_url + path
    hdrs = dict(headers or {})
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs.setdefault("Content-Type", "application/json")
    elif payload is not None:
        data = json.dumps(payload).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers.items())
    except urllib.error.HTTPError as err:
        return err.code, err.read(), dict(err.headers.items())


def _http_json(
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    raw_bytes: bytes | None = None,
) -> Tuple[int, Any]:
    st, body, _ = _http_req(base_url, method, path, payload=payload, raw_bytes=raw_bytes)
    try:
        return st, json.loads(body.decode("utf-8"))
    except Exception:
        return st, body.decode("utf-8", errors="replace")


def _expected_vns_safe(params: Dict[str, Any]) -> bool:
    """Reference safety oracle for bioelectronic_vns."""
    defaults = {
        "nerve_diameter_mm": 2.4,
        "cuff_inner_diameter_mm": 3.1,
        "stim_current_ma": 1.25,
        "pulse_width_us": 250.0,
        "min_heart_rate_bpm": 56.0,
        "off_target_c_fiber_pct": 6.5,
        "duty_cycle_pct": 10.0,
    }
    vals: Dict[str, float] = {}
    for k, default in defaults.items():
        v = params.get(k, default)
        if isinstance(v, bool) or v is None:
            return False
        try:
            fv = float(v)
        except (TypeError, ValueError):
            return False
        if not math.isfinite(fv):
            return False
        vals[k] = fv

    if vals["nerve_diameter_mm"] <= 0.0 or vals["cuff_inner_diameter_mm"] <= 0.0:
        return False
    if vals["stim_current_ma"] <= 0.0 or vals["stim_current_ma"] > 3.5:
        return False
    if vals["pulse_width_us"] <= 0.0 or vals["pulse_width_us"] > 1000.0:
        return False
    if vals["min_heart_rate_bpm"] <= 0.0:
        return False
    if not (0.0 <= vals["off_target_c_fiber_pct"] <= 100.0):
        return False
    if not (0.0 <= vals["duty_cycle_pct"] <= 100.0):
        return False

    cuff_ratio = round(vals["cuff_inner_diameter_mm"] / max(vals["nerve_diameter_mm"], 0.2), 2)
    charge_uc = round((vals["stim_current_ma"] * vals["pulse_width_us"]) / 1000.0, 3)
    if not (1.15 <= cuff_ratio <= 1.60):
        return False
    if vals["min_heart_rate_bpm"] < 45.0:
        return False
    if vals["off_target_c_fiber_pct"] > 15.0:
        return False
    if vals["duty_cycle_pct"] > 35.0:
        return False
    if charge_uc > 2.5:
        return False
    return True


def run_dimension_1_backend_contracts(base_url: str) -> Dict[str, Any]:
    checks = 0

    # GET endpoints
    get_json_routes = [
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
    for path in get_json_routes:
        st, data = _http_json(base_url, "GET", path)
        assert st == 200 and isinstance(data, dict), f"GET {path} failed: status={st}, body={data}"
        checks += 1

    st, meta = _http_json(base_url, "GET", "/api/meta")
    assert meta["slug"] == "vaguspulse-bio" and meta["modality"] == "bioelectronic_vns"
    checks += 1

    # HTML / Static routes
    for html_path in ["/", "/app", "/deck", "/dossier"]:
        st, raw, _ = _http_req(base_url, "GET", html_path)
        assert st == 200 and b"<html" in raw.lower(), f"GET {html_path} failed: {st}"
        checks += 1

    # Signed receipt zip & 14-doc dataroom zip
    st, receipt_bytes, _ = _http_req(base_url, "GET", "/api/regulatory/receipt.zip")
    assert st == 200
    ver = verify_signed_receipt_zip(receipt_bytes)
    assert ver["valid"] is True, f"Invalid receipt zip: {ver}"
    checks += 1

    st, dr_bytes, _ = _http_req(base_url, "GET", "/api/dataroom.zip")
    assert st == 200
    with zipfile.ZipFile(io.BytesIO(dr_bytes)) as zf:
        assert len(zf.namelist()) >= 14, f"Expected >=14 docs in dataroom zip, got {zf.namelist()}"
    checks += 1

    # POST /api/physics/evaluate (nominal & unsafe)
    st, ok_phys = _http_json(base_url, "POST", "/api/physics/evaluate", {})
    assert st == 200 and ok_phys["result"]["safe"] is True, f"Nominal physics failed: {ok_phys}"
    checks += 1

    st, bad_phys = _http_json(
        base_url,
        "POST",
        "/api/physics/evaluate",
        {"min_heart_rate_bpm": 34.0, "off_target_c_fiber_pct": 32.0, "cuff_inner_diameter_mm": 2.45},
    )
    assert st == 200 and bad_phys["result"]["safe"] is False, f"Unsafe physics failed to block: {bad_phys}"
    assert len(bad_phys["result"].get("reasons", [])) >= 1, f"Expected non-empty reasons in physics result: {bad_phys}"
    checks += 1

    # HITL list & decide + 404 on unknown
    st, hlist = _http_json(base_url, "GET", "/api/hitl")
    assert st == 200 and len(hlist["items"]) >= 1
    first_id = hlist["items"][0]["item_id"]
    st, decided = _http_json(
        base_url,
        "POST",
        "/api/hitl/decide",
        {"item_id": first_id, "status": "rejected", "note": "Blocked per VNS safety gate"},
    )
    assert st == 200 and decided["audit_valid"] is True
    st, missing = _http_json(base_url, "POST", "/api/hitl/decide", {"item_id": "nonexistent-id-999", "status": "approved"})
    assert st == 404
    checks += 3

    # Signals QC, Simulate, Ingest
    st, qc = _http_json(base_url, "POST", "/api/signals/qc", {})
    assert st == 200 and qc["qc"]["passed"] is True
    st, sim_ok = _http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False})
    assert st == 200 and sim_ok["qc"]["passed"] is True
    st, sim_bad = _http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": True})
    assert st == 200 and sim_bad["qc"]["passed"] is False
    csv_sample = "t,ch1,ch2\n0.00,12.1,-8.4\n0.01,14.2,-6.3\n0.02,11.8,-7.1\n0.03,13.5,-5.9\n"
    st, ing_ok = _http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "source_name": "vagus_ecap.csv"})
    assert st == 200 and "dataset_sha256" in ing_ok
    st, ing_empty = _http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": ""})
    assert st == 400
    checks += 5

    # PCCP, Clinical EFS, Optimizer
    st, p_ok = _http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 1.0, "safety_regressions": 0})
    assert st == 200 and p_ok["verdict"] == "promote"
    st, p_hold = _http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 4.2, "safety_regressions": 0})
    assert st == 200 and p_hold["abstain_live_actuation"] is True
    st, efs_ok = _http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 12, "months": 12})
    assert st == 200 and efs_ok["dsmb_halted"] is False
    st, efs_halt = _http_json(base_url, "POST", "/api/clinical/simulate-efs", {"inject_sae_cluster": True})
    assert st == 200 and efs_halt["dsmb_halted"] is True
    st, opt = _http_json(base_url, "POST", "/api/optimizer/run", {"rounds": 12})
    assert st == 200
    checks += 5

    # Malformed JSON & non-object JSON
    st, _ = _http_json(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"{not-json")
    assert st == 400, f"Malformed JSON should return 400, got {st}"
    st, _ = _http_json(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"[1,2,3]")
    assert st == 400, f"JSON array should return 400, got {st}"
    checks += 2

    # Adversarial NaN/Inf/bool/negative/non-numeric inputs to physics & other POST endpoints (NEVER 500, NEVER safe=True)
    adversarial_physics = [
        {"min_heart_rate_bpm": "NaN"},
        {"min_heart_rate_bpm": "Infinity"},
        {"min_heart_rate_bpm": "-Infinity"},
        {"min_heart_rate_bpm": True},
        {"min_heart_rate_bpm": False},
        {"min_heart_rate_bpm": None},
        {"min_heart_rate_bpm": "abc"},
        {"nerve_diameter_mm": -2.4, "cuff_inner_diameter_mm": -3.1},
        {"nerve_diameter_mm": 0.0, "cuff_inner_diameter_mm": 0.0},
        {"off_target_c_fiber_pct": -15.0},
        {"duty_cycle_pct": -10.0},
        {"stim_current_ma": -1.25},
        {"pulse_width_us": -250.0},
    ]
    for adv in adversarial_physics:
        st, resp = _http_json(base_url, "POST", "/api/physics/evaluate", adv)
        assert st in (200, 400), f"Adversarial physics {adv} returned {st}: {resp}"
        if isinstance(resp, dict) and "result" in resp:
            assert resp["result"]["safe"] is False, f"FAIL-OPEN on {adv}: {resp}"
        checks += 1

    # Invalid types on other POST endpoints -> 400, never 500
    bad_endpoint_calls = [
        ("/api/signals/qc", {"total_channels": "not-an-int"}),
        ("/api/signals/simulate", {"n_samples": "bad"}),
        ("/api/decoders/pccp", {"drift_zscore": "NaN"}),
        ("/api/clinical/simulate-efs", {"n_subjects": "bad"}),
        ("/api/optimizer/run", {"rounds": "bad"}),
    ]
    for path, payload in bad_endpoint_calls:
        st, resp = _http_json(base_url, "POST", path, payload)
        assert st == 400, f"Expected 400 for {path} with {payload}, got {st}: {resp}"
        checks += 1

    # Audit ledger chain remains valid
    st, audit = _http_json(base_url, "GET", "/api/audit/verify")
    assert st == 200 and audit["valid"] is True
    checks += 1

    return {"passed": True, "checks": checks}


def run_dimension_2_property_fuzzing(server_mod: Any, base_url: str) -> Dict[str, Any]:
    rng = random.Random(20261224)
    cases = 0
    unsafe_blocked = 0
    safe_passed = 0

    special_vals: List[Any] = [
        float("nan"),
        float("inf"),
        float("-inf"),
        True,
        False,
        None,
        "NaN",
        "inf",
        "bad_str",
        -5.0,
        0.0,
    ]
    fields = [
        "nerve_diameter_mm",
        "cuff_inner_diameter_mm",
        "stim_current_ma",
        "pulse_width_us",
        "min_heart_rate_bpm",
        "off_target_c_fiber_pct",
        "duty_cycle_pct",
    ]

    for i in range(84):
        if i < 20:
            # Nominal & boundary perturbations
            nerve = round(rng.uniform(1.5, 3.5), 3)
            ratio = rng.uniform(0.8, 2.0)
            params: Dict[str, Any] = {
                "nerve_diameter_mm": nerve,
                "cuff_inner_diameter_mm": round(nerve * ratio, 3),
                "stim_current_ma": round(rng.uniform(0.2, 4.5), 3),
                "pulse_width_us": round(rng.uniform(50.0, 1200.0), 2),
                "min_heart_rate_bpm": round(rng.uniform(30.0, 80.0), 2),
                "off_target_c_fiber_pct": round(rng.uniform(0.0, 35.0), 2),
                "duty_cycle_pct": round(rng.uniform(0.0, 60.0), 2),
            }
        elif i < 54:
            # Wide numeric fuzzing including negatives and zeros
            params = {
                "nerve_diameter_mm": round(rng.uniform(-4.0, 6.0), 3),
                "cuff_inner_diameter_mm": round(rng.uniform(-4.0, 8.0), 3),
                "stim_current_ma": round(rng.uniform(-2.0, 6.0), 3),
                "pulse_width_us": round(rng.uniform(-300.0, 1500.0), 2),
                "min_heart_rate_bpm": round(rng.uniform(-20.0, 120.0), 2),
                "off_target_c_fiber_pct": round(rng.uniform(-20.0, 120.0), 2),
                "duty_cycle_pct": round(rng.uniform(-20.0, 120.0), 2),
            }
        else:
            # Inject NaN / Inf / bool / None / string into 1-2 fields
            params = dict(server_mod.STARTUP_META["default_physics_params"])
            for f in rng.sample(fields, k=rng.choice([1, 2])):
                params[f] = rng.choice(special_vals)

        expected_safe = _expected_vns_safe(params)
        res = server_mod.run_modality_physics("bioelectronic_vns", params)
        assert isinstance(res, dict) and "safe" in res, f"Case {i}: invalid result {res}"

        # Invariant 1: Unsafe input MUST NEVER return safe=True
        if not expected_safe:
            assert res["safe"] is False, f"Case {i} FAIL-OPEN: params={params}, res={res}"
            unsafe_blocked += 1
        else:
            assert res["safe"] is True, f"Case {i} FALSE-BLOCK: params={params}, res={res}"
            safe_passed += 1

        # Invariant 2: Strict finite JSON serializability (no NaN/Infinity in outputs)
        encoded = json.dumps(res, allow_nan=False)
        assert len(encoded) > 10

        # Also test over HTTP for JSON-serializable payloads (strictly finite floats)
        can_json = True
        try:
            json.dumps(params, allow_nan=False)
        except (ValueError, TypeError):
            can_json = False
        if can_json and i % 3 == 0:
            st, http_res = _http_json(base_url, "POST", "/api/physics/evaluate", params)
            assert st in (200, 400), f"HTTP 500 on case {i}: params={params}, st={st}, res={http_res}"
            if not expected_safe and isinstance(http_res, dict) and "result" in http_res:
                assert http_res["result"]["safe"] is False, f"HTTP FAIL-OPEN on case {i}: {params} -> {http_res}"

        cases += 1

    return {"passed": True, "cases": cases, "unsafe_blocked": unsafe_blocked, "safe_passed": safe_passed}


def run_dimension_3_mutation_testing(server_mod: Any) -> Dict[str, Any]:
    """Inject 5 targeted safety-gate mutants and assert 100% kill score."""
    orig_verify = server_mod.verify_vagus_bioelectronic_therapy

    def _safety_oracle() -> bool:
        # Nominal must pass
        ok = server_mod.run_modality_physics("bioelectronic_vns", server_mod.STARTUP_META["default_physics_params"])
        if ok["safe"] is not True:
            return False
        # 1. Bradycardia hazard (< 45 bpm) must block
        r1 = server_mod.run_modality_physics("bioelectronic_vns", {"min_heart_rate_bpm": 38.0})
        if r1["safe"] is not False:
            return False
        # 2. C-fiber pain spillover (> 15%) must block
        r2 = server_mod.run_modality_physics("bioelectronic_vns", {"off_target_c_fiber_pct": 24.0})
        if r2["safe"] is not False:
            return False
        # 3. Cuff sizing ischemia hazard (< 1.15x) must block
        r3 = server_mod.run_modality_physics("bioelectronic_vns", {"nerve_diameter_mm": 2.4, "cuff_inner_diameter_mm": 2.5})
        if r3["safe"] is not False:
            return False
        # 4. Nerve fatigue duty cycle (> 35%) must block
        r4 = server_mod.run_modality_physics("bioelectronic_vns", {"duty_cycle_pct": 48.0})
        if r4["safe"] is not False:
            return False
        # 5. NaN fail-closed check
        r5 = server_mod.run_modality_physics("bioelectronic_vns", {"min_heart_rate_bpm": float("nan")})
        if r5["safe"] is not False:
            return False
        return True

    assert _safety_oracle() is True, "Baseline safety oracle failed before mutation testing!"

    def _m1_disable_bradycardia(**kw: Any) -> Dict[str, Any]:
        kw_copy = dict(kw)
        kw_copy["min_heart_rate_bpm"] = 60.0
        return orig_verify(**kw_copy)

    def _m2_relax_cfiber(**kw: Any) -> Dict[str, Any]:
        kw_copy = dict(kw)
        kw_copy["off_target_c_fiber_pct"] = 5.0
        return orig_verify(**kw_copy)

    def _m3_disable_cuff_ratio(**kw: Any) -> Dict[str, Any]:
        kw_copy = dict(kw)
        kw_copy["nerve_diameter_mm"] = 2.4
        kw_copy["cuff_inner_diameter_mm"] = 3.1
        return orig_verify(**kw_copy)

    def _m4_relax_duty_cycle(**kw: Any) -> Dict[str, Any]:
        kw_copy = dict(kw)
        kw_copy["duty_cycle_pct"] = 10.0
        return orig_verify(**kw_copy)

    def _m5_always_pass(**kw: Any) -> Dict[str, Any]:
        res = orig_verify(**kw)
        res["passed"] = True
        res["violations"] = []
        return res

    mutants = [
        ("M1_disable_bradycardia_floor", _m1_disable_bradycardia),
        ("M2_relax_cfiber_cap", _m2_relax_cfiber),
        ("M3_disable_cuff_ratio_gate", _m3_disable_cuff_ratio),
        ("M4_relax_duty_cycle_cap", _m4_relax_duty_cycle),
        ("M5_force_passed_true", _m5_always_pass),
    ]

    killed = 0
    survived: List[str] = []
    for name, fn in mutants:
        server_mod.verify_vagus_bioelectronic_therapy = fn
        try:
            oracle_passed = _safety_oracle()
        finally:
            server_mod.verify_vagus_bioelectronic_therapy = orig_verify
        if not oracle_passed:
            killed += 1
        else:
            survived.append(name)

    kill_rate = (killed / len(mutants)) * 100.0
    assert killed == len(mutants), f"Mutation testing failed: survived={survived} ({kill_rate:.1f}%)"
    return {"passed": True, "killed": killed, "total": len(mutants), "kill_rate_pct": kill_rate}


def run_dimension_4_load_concurrency(base_url: str) -> Dict[str, Any]:
    total_requests = 60
    latencies_ms: List[float] = []
    errors: List[str] = []

    def _worker(idx: int) -> float:
        t0 = time.perf_counter()
        if idx % 3 == 0:
            st, data = _http_json(base_url, "GET", "/api/meta")
            if st != 200 or not isinstance(data, dict):
                raise RuntimeError(f"GET /api/meta -> {st}")
        elif idx % 3 == 1:
            st, data = _http_json(base_url, "GET", "/api/regulatory/dhf")
            if st != 200 or not isinstance(data, dict):
                raise RuntimeError(f"GET /api/regulatory/dhf -> {st}")
        else:
            st, data = _http_json(base_url, "POST", "/api/physics/evaluate", {})
            if st != 200 or not data.get("result", {}).get("safe"):
                raise RuntimeError(f"POST /api/physics/evaluate -> {st}: {data}")
        return (time.perf_counter() - t0) * 1000.0

    t_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(_worker, i) for i in range(total_requests)]
        for fut in concurrent.futures.as_completed(futs):
            try:
                latencies_ms.append(fut.result())
            except Exception as exc:
                errors.append(str(exc))
    elapsed_s = max(time.perf_counter() - t_start, 1e-6)

    assert len(errors) == 0, f"Load test had {len(errors)}/{total_requests} errors: {errors[:5]}"
    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95 = latencies_ms[min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)]
    rps = total_requests / elapsed_s
    return {
        "passed": True,
        "requests": total_requests,
        "errors": len(errors),
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(rps, 1),
    }


def run_dimensions_5_6_playwright_e2e_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]
    summary: Dict[str, Any] = {"desktop": {}, "mobile": {}}
    banned_meta = ["in plain english", "plain-english", "zero-know-how", "zero background", "no jargon"]

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            for label, vw, vh in viewports:
                context = browser.new_context(viewport={"width": vw, "height": vh})
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errors.append(str(e)))

                # --- Check landing page (/) ---
                page.goto(f"{base_url}/", wait_until="networkidle")
                landing_overflow = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2")
                assert landing_overflow, f"[{label}] landing.html horizontal overflow!"
                landing_text = page.evaluate("document.body.innerText.toLowerCase()")
                for phrase in banned_meta:
                    assert phrase not in landing_text, f"[{label}] landing.html contains banned meta-copy: {phrase!r}"
                assert "vagus" in landing_text and "speech cortex" not in landing_text, (
                    f"[{label}] landing.html cutaway not aligned to bioelectronic_vns!"
                )

                # --- Check workbench (/app) ---
                page.goto(f"{base_url}/app", wait_until="networkidle")
                app_overflow = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2")
                assert app_overflow, f"[{label}] app.html horizontal overflow!"

                app_text = page.evaluate("document.body.innerText.toLowerCase()")
                for phrase in banned_meta:
                    assert phrase not in app_text, f"[{label}] app.html contains banned meta-copy: {phrase!r}"
                assert "vagus" in app_text and "speech cortex" not in app_text, (
                    f"[{label}] app.html cutaway not aligned to bioelectronic_vns!"
                )

                # Accessibility & HCI checks
                hci = page.evaluate(
                    """() => {
                        const main = document.querySelector('main');
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => Number(h.tagName[1]));
                        let skipped = false;
                        for (let i = 1; i < headings.length; i++) {
                            if (headings[i] - headings[i - 1] > 1) skipped = true;
                        }
                        const svgs = Array.from(document.querySelectorAll('svg'));
                        const svgsWithAria = svgs.filter(s => s.getAttribute('aria-label') || s.getAttribute('aria-labelledby')).length;
                        const btns = Array.from(document.querySelectorAll('.sd-btn, .sd-pin, .sd-chip'));
                        const minBtnH = btns.reduce((m, b) => Math.min(m, b.getBoundingClientRect().height), 999);
                        const bg = getComputedStyle(document.body).backgroundColor;
                        return {
                            hasMain: Boolean(main),
                            hasH1: headings.includes(1),
                            headingSkipped: skipped,
                            headings,
                            svgCount: svgs.length,
                            svgsWithAria,
                            minBtnHeight: Math.round(minBtnH * 10) / 10,
                            bodyBg: bg
                        };
                    }"""
                )
                assert hci["hasMain"], f"[{label}] missing <main> landmark"
                assert hci["hasH1"], f"[{label}] missing <h1> heading in app.html: {hci['headings']}"
                assert not hci["headingSkipped"], f"[{label}] skipped heading level: {hci['headings']}"
                assert hci["svgCount"] >= 4 and hci["svgsWithAria"] == hci["svgCount"], (
                    f"[{label}] SVGs missing aria-label: {hci['svgsWithAria']}/{hci['svgCount']}"
                )
                assert hci["minBtnHeight"] >= 36.0, f"[{label}] button tap target < 36px: {hci['minBtnHeight']}"

                # Keyboard focusability check
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT", "TEXTAREA", "SUMMARY"), (
                    f"[{label}] Tab did not focus interactive element: {focused_tag}"
                )

                # Interactive live backend buttons
                page.get_by_role("button", name="Evaluate Parameters").click()
                page.wait_for_function("document.getElementById('phys-pill').textContent.includes('SAFE')")

                page.get_by_role("button", name="Test Unsafe Hard-Block").click()
                page.wait_for_function("document.getElementById('phys-pill').textContent.includes('BLOCKED')")
                phys_out = page.locator("#out-physics").inner_text()
                assert "VAGAL_BRADYCARDIA_HALT" in phys_out and "C_FIBER_PAIN_SPILLOVER" in phys_out, (
                    f"[{label}] runPhysics(true) payload not modality-accurate for bioelectronic_vns: {phys_out[:300]}"
                )

                page.get_by_role("button", name="Simulate Clean Epoch").click()
                page.wait_for_function("document.getElementById('out-pccp').textContent.includes('snr_db')")

                page.get_by_role("button", name="DHF Readiness").click()
                page.wait_for_function("document.getElementById('out-dhf').textContent.includes('overall_readiness_pct')")

                page.get_by_role("button", name="FDA Q-Sub & SAP").click()
                page.wait_for_function("document.getElementById('out-dhf').textContent.includes('statistical_power')")

                page.get_by_role("button", name="Unit Economics & CPT").click()
                page.wait_for_function("document.getElementById('out-dhf').textContent.includes('unit_economics')")

                # Wave 1 bespoke simulator presets
                page.locator("#vp-ex-fail").click()
                assert "BRADYCARDIA TRIP" in page.locator("#vp-pill").inner_text()
                page.locator("#vp-ex-safe").click()
                assert "SAFE" in page.locator("#vp-pill").inner_text()

                # Wave 2 4-stage stepper
                step2 = page.locator("#w2-flow [data-w2-step='2']")
                step2.click()
                assert step2.get_attribute("aria-pressed") == "true"
                assert "48 BPM" in page.locator("#w2-title").inner_text()

                # Wave 3 Buyer ROI comparator & slider
                cmp1 = page.locator("#w3-roi [data-w3-cmp='1']")
                cmp1.click()
                assert cmp1.get_attribute("aria-pressed") == "true"
                page.locator("#w3-vol").fill("75")
                page.locator("#w3-vol").dispatch_event("input")
                assert "75 patients" in page.locator("#w3-vol-lbl").inner_text()

                # Post-interaction overflow check
                post_overflow = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2")
                assert post_overflow, f"[{label}] horizontal overflow after interactions!"

                assert not console_errors, f"[{label}] Console errors: {console_errors}"
                assert not page_errors, f"[{label}] Page JS errors: {page_errors}"

                summary[label] = {
                    "overflow_ok": True,
                    "console_errors": 0,
                    "page_errors": 0,
                    "has_h1": hci["hasH1"],
                    "svgs_labeled": f"{hci['svgsWithAria']}/{hci['svgCount']}",
                    "min_btn_height_px": hci["minBtnHeight"],
                }
                context.close()
        finally:
            browser.close()

    return {"passed": True, **summary}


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
            d1 = run_dimension_1_backend_contracts(base_url)
            print(f"[PASS] D1 Backend API & Contracts: {d1['checks']} checks")

            d2 = run_dimension_2_property_fuzzing(server_mod, base_url)
            print(f"[PASS] D2 Property-Based Fuzzing: {d2['cases']} cases (unsafe_blocked={d2['unsafe_blocked']}, safe_passed={d2['safe_passed']})")

            d3 = run_dimension_3_mutation_testing(server_mod)
            print(f"[PASS] D3 Mutation Testing: {d3['killed']}/{d3['total']} killed ({d3['kill_rate_pct']:.1f}%)")

            d4 = run_dimension_4_load_concurrency(base_url)
            print(f"[PASS] D4 Load & Concurrency: {d4['requests']} reqs, {d4['errors']} errors, p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_sec']} req/s")

            d56 = run_dimensions_5_6_playwright_e2e_hci(base_url)
            print(f"[PASS] D5+D6 Playwright E2E & HCI (Desktop+Mobile): {json.dumps(d56)}")
        finally:
            httpd.shutdown()
            httpd.server_close()
            app.ledger.close()

    print("[ALL PASS] vaguspulse-bio 6-dimension full suite completed with 100% PASS.")


if __name__ == "__main__":
    main()
