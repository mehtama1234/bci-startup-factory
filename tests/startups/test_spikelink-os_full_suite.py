"""Comprehensive 6-dimension QA, Security, Load, and HCI/Playwright test suite for spikelink-os.

Run directly:
    python tests/startups/test_spikelink-os_full_suite.py
"""
from __future__ import annotations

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
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
APP_DIR = FACTORY_ROOT / "apps" / "spikelink-os"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_regulatory import verify_signed_receipt_zip

# Always bypass local proxies for loopback 127.0.0.1 traffic
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def load_server_module():
    spec = importlib.util.spec_from_file_location("spikelink_os_server_mod", APP_DIR / "server.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def http_request(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_body: bytes | None = None,
    timeout: float = 10.0,
) -> Tuple[int, bytes, Dict[str, str]]:
    url = f"{base_url}{path}"
    data = raw_body
    headers = {}
    if data is None and body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    elif raw_body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers.items())
    except urllib.error.HTTPError as err:
        return err.code, err.read(), dict(err.headers.items())


def http_json(base_url: str, method: str, path: str, body: Any = None) -> Tuple[int, Any]:
    st, raw, _ = http_request(base_url, method, path, body=body)
    return st, json.loads(raw.decode("utf-8"))


# ---------------------------------------------------------------------------
# Dimension 1: Backend API & Contract Tests
# ---------------------------------------------------------------------------
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    # HTML routes
    for route, needle in [
        ("/", b"SpikeLink OS"),
        ("/app", b"SpikeLink OS"),
        ("/deck", b"SpikeLink OS"),
        ("/dossier", b"Printable Signed BCI Dossier"),
    ]:
        st, raw, _ = http_request(base_url, "GET", route)
        assert st == 200 and needle in raw, f"HTML route {route} failed: status={st}"
        checks += 1

    # GET JSON endpoints
    st, meta = http_json(base_url, "GET", "/api/meta")
    assert st == 200 and meta["slug"] == "spikelink-os" and meta["modality"] == "intracortical"
    checks += 1

    st, dhf = http_json(base_url, "GET", "/api/regulatory/dhf")
    assert st == 200 and 0.0 <= dhf["overall_readiness_pct"] <= 100.0
    checks += 1

    st, qsub = http_json(base_url, "GET", "/api/regulatory/qsub")
    assert st == 200 and qsub["statistical_power"]["recommended_sample_size_n"] >= 10
    checks += 1

    st, bench = http_json(base_url, "GET", "/api/benchmarks/run")
    assert st == 200 and bench["longitudinal_icc"]["icc_2_1"] > 0.75
    checks += 1

    st, econ = http_json(base_url, "GET", "/api/economics/model")
    assert st == 200 and "unit_economics" in econ
    checks += 1

    for ep in [
        "/api/ip/fto",
        "/api/ops/supply-chain",
        "/api/security/524b",
        "/api/org/hiring-plan",
        "/api/hardware/export",
        "/api/ethics/neurorights",
    ]:
        st, data = http_json(base_url, "GET", ep)
        assert st == 200 and isinstance(data, dict), f"GET {ep} failed: {st}"
        checks += 1

    # POST /api/physics/evaluate: nominal safe, unsafe hard-block, boundary & malformed error handling
    st, ok = http_json(base_url, "POST", "/api/physics/evaluate", {})
    assert st == 200 and ok["result"]["safe"] is True
    checks += 1

    st, bad = http_json(
        base_url,
        "POST",
        "/api/physics/evaluate",
        {"current_ua": 850.0, "pulse_width_us": 600.0, "biphasic_balanced": False},
    )
    assert st == 200 and bad["result"]["safe"] is False and len(bad["result"]["reasons"]) >= 1
    checks += 1

    # String "false" for biphasic_balanced must NOT evaluate to True
    st, str_false = http_json(
        base_url,
        "POST",
        "/api/physics/evaluate",
        {"biphasic_balanced": "false"},
    )
    assert st == 200 and str_false["result"]["safe"] is False, f"String 'false' failed open: {str_false}"
    checks += 1

    # Boundary / invalid values -> 400 (never 500, never safe=True)
    for bad_payload in [
        {"current_ua": -5.0},
        {"current_ua": 0.0},
        {"current_ua": "not-a-number"},
        {"housing_surface_area_cm2": 0.0},
        {"asic_power_mw": -10.0},
    ]:
        st, err = http_json(base_url, "POST", "/api/physics/evaluate", bad_payload)
        assert st == 400, f"Expected 400 for {bad_payload}, got {st}: {err}"
        checks += 1

    # NaN / Inf in raw JSON -> 400 fail-closed
    for raw_bad in [
        b'{"current_ua": NaN}',
        b'{"asic_power_mw": Infinity}',
        b'{malformed-json',
    ]:
        st, _, _ = http_request(base_url, "POST", "/api/physics/evaluate", raw_body=raw_bad)
        assert st == 400, f"Expected 400 for raw body {raw_bad!r}, got {st}"
        checks += 1

    # POST /api/signals/qc
    st, qc = http_json(base_url, "POST", "/api/signals/qc", {})
    assert st == 200 and qc["qc"]["passed"] is True and qc["latency"]["within_budget"] is True
    checks += 1
    st, _ = http_json(base_url, "POST", "/api/signals/qc", {"total_channels": "bad"})
    assert st == 400
    checks += 1

    # POST /api/signals/simulate
    st, sim_ok = http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False, "n_samples": 120})
    assert st == 200 and sim_ok["qc"]["passed"] is True and len(sim_ok["samples"]) == 120
    checks += 1
    st, sim_bad = http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": True})
    assert st == 200 and sim_bad["qc"]["passed"] is False
    checks += 1
    st, _ = http_json(base_url, "POST", "/api/signals/simulate", {"n_samples": "bad"})
    assert st == 400
    checks += 1

    # POST /api/signals/ingest
    csv_sample = "t,ch1,ch2\n0.0,1.2,-0.8\n0.004,1.5,-0.5\n0.008,0.9,-1.1\n0.012,1.1,-0.9\n"
    st, ing = http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": 250.0})
    assert st == 200 and "dataset_sha256" in ing
    checks += 1
    st, _ = http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": ""})
    assert st == 400
    checks += 1
    st, _ = http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": -10})
    assert st == 400
    checks += 1

    # POST /api/decoders/pccp
    st, prom = http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 1.0, "safety_regressions": 0})
    assert st == 200 and prom["verdict"] == "promote"
    checks += 1
    st, hold = http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 4.2, "safety_regressions": 0})
    assert st == 200 and hold["abstain_live_actuation"] is True
    checks += 1
    st, _ = http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": "bad"})
    assert st == 400
    checks += 1

    # POST /api/clinical/simulate-efs
    st, efs_ok = http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 10, "months": 12})
    assert st == 200 and "dsmb_halted" in efs_ok
    checks += 1
    st, efs_halt = http_json(base_url, "POST", "/api/clinical/simulate-efs", {"inject_sae_cluster": True})
    assert st == 200 and efs_halt["dsmb_halted"] is True
    checks += 1
    st, _ = http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": "bad"})
    assert st == 400
    checks += 1

    # POST /api/optimizer/run
    st, opt = http_json(base_url, "POST", "/api/optimizer/run", {"rounds": 12})
    assert st == 200 and isinstance(opt, dict)
    checks += 1
    st, _ = http_json(base_url, "POST", "/api/optimizer/run", {"rounds": "bad"})
    assert st == 400
    checks += 1

    # GET /api/hitl & POST /api/hitl/decide
    st, hlist = http_json(base_url, "GET", "/api/hitl")
    assert st == 200 and len(hlist["items"]) >= 1
    checks += 1
    first_id = hlist["items"][0]["item_id"]
    st, decided = http_json(
        base_url,
        "POST",
        "/api/hitl/decide",
        {"item_id": first_id, "status": "rejected", "note": "Blocked per safety policy"},
    )
    assert st == 200 and decided["audit_valid"] is True
    checks += 1
    st, not_found = http_json(base_url, "POST", "/api/hitl/decide", {"item_id": "nonexistent-id", "status": "approved"})
    assert st == 404 and not_found["error"] == "hitl_item_not_found"
    checks += 1

    # Signed receipt zip & 14-doc dataroom zip
    st, receipt_bytes, _ = http_request(base_url, "GET", "/api/regulatory/receipt.zip")
    assert st == 200
    verified = verify_signed_receipt_zip(receipt_bytes)
    assert verified["valid"] is True, f"Receipt zip invalid: {verified}"
    checks += 1

    st, dr_bytes, _ = http_request(base_url, "GET", "/api/dataroom.zip")
    assert st == 200
    with zipfile.ZipFile(io.BytesIO(dr_bytes)) as zf:
        names = zf.namelist()
        assert len(names) >= 14, f"Expected >= 14 files in dataroom.zip, got {len(names)}"
    checks += 1

    return {"checks_passed": checks}


# ---------------------------------------------------------------------------
# Dimension 2: Property-Based Testing (Seeded Fuzzing)
# ---------------------------------------------------------------------------
def run_property_based_tests(base_url: str, n_cases: int = 80) -> Dict[str, Any]:
    rng = random.Random(20261224)
    materials = ["PtIr", "TiN", "SIROF", "PEDOT:PSS", "UnknownCoat"]
    safe_count = 0
    blocked_count = 0

    for i in range(n_cases):
        if i % 3 == 0:
            # Nominal / near-boundary safe envelope exploration
            params = {
                "current_ua": round(rng.uniform(5.0, 45.0), 2),
                "pulse_width_us": round(rng.uniform(50.0, 250.0), 2),
                "electrode_area_um2": round(rng.uniform(800.0, 4000.0), 2),
                "material": rng.choice(["SIROF", "PEDOT:PSS", "TiN"]),
                "biphasic_balanced": True,
                "asic_power_mw": round(rng.uniform(5.0, 35.0), 2),
                "rf_wireless_loss_mw": round(rng.uniform(2.0, 15.0), 2),
                "housing_surface_area_cm2": round(rng.uniform(3.0, 8.0), 3),
            }
        else:
            # Wide adversarial / fault-injection space
            params = {
                "current_ua": round(rng.uniform(1.0, 1200.0), 2),
                "pulse_width_us": round(rng.uniform(20.0, 1000.0), 2),
                "electrode_area_um2": round(rng.uniform(100.0, 10000.0), 2),
                "material": rng.choice(materials),
                "biphasic_balanced": rng.choice([True, True, False]),
                "asic_power_mw": round(rng.uniform(0.0, 120.0), 2),
                "rf_wireless_loss_mw": round(rng.uniform(0.0, 80.0), 2),
                "housing_surface_area_cm2": round(rng.uniform(0.5, 10.0), 3),
            }
        st, body = http_json(base_url, "POST", "/api/physics/evaluate", params)
        assert st == 200, f"Property case {i} returned HTTP {st}: {body}"
        res = body["result"]
        stim = res["stimulation"]
        heat = res["bioheat"]
        safe = res["safe"]

        # Finiteness invariant
        for k, v in list(stim.items()) + list(heat.items()):
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                assert math.isfinite(v), f"Non-finite output {k}={v} on case {i}"

        # Safety-gate invariants: unsafe inputs NEVER return safe=True
        if not params["biphasic_balanced"]:
            assert safe is False, f"Unbalanced pulse returned safe=True on case {i}: {params}"
        if stim["shannon_k"] > stim["shannon_limit_k"]:
            assert safe is False, f"Shannon k violation returned safe=True on case {i}"
        if stim["charge_density_uc_cm2"] > stim["cic_limit_uc_cm2"]:
            assert safe is False, f"CIC violation returned safe=True on case {i}"
        if stim["estimated_voltage_v"] > stim["water_window_v"]:
            assert safe is False, f"Water window violation returned safe=True on case {i}"
        if heat["steady_state_delta_t_c"] > heat["iso_14708_3_limit_c"]:
            assert safe is False, f"Bioheat delta_T violation returned safe=True on case {i}"
        if heat["power_flux_mw_cm2"] > 40.0:
            assert safe is False, f"Bioheat flux violation returned safe=True on case {i}"

        if safe:
            assert len(res["reasons"]) == 0, f"Safe case had reasons: {res['reasons']}"
            safe_count += 1
        else:
            assert len(res["reasons"]) >= 1, f"Unsafe case had no reasons: {res}"
            blocked_count += 1

    return {"total_cases": n_cases, "safe_cases": safe_count, "blocked_cases": blocked_count}


# ---------------------------------------------------------------------------
# Dimension 3: Mutation Testing (6 Safety-Gate Mutants)
# ---------------------------------------------------------------------------
def _safety_kill_oracle(mod) -> None:
    """Oracle assertions that must pass on the unmutated evaluator and fail on every safety mutant."""
    base = dict(mod.STARTUP_META["default_physics_params"])
    # 1. Nominal must pass
    r_nom = mod.run_modality_physics("intracortical", base)
    assert r_nom["safe"] is True
    # 2. Unbalanced stimulation must block (even when heat is safe)
    r_unbal = mod.run_modality_physics("intracortical", {**base, "biphasic_balanced": False})
    assert r_unbal["safe"] is False
    # 3. High Shannon k / CIC / voltage must block (even when heat is safe)
    r_shannon = mod.run_modality_physics(
        "intracortical",
        {**base, "current_ua": 450.0, "pulse_width_us": 500.0, "electrode_area_um2": 1200.0},
    )
    assert r_shannon["safe"] is False
    # 4. High bioheat must block (even when stim is safe)
    r_heat = mod.run_modality_physics(
        "intracortical",
        {**base, "asic_power_mw": 150.0, "rf_wireless_loss_mw": 40.0, "housing_surface_area_cm2": 2.0},
    )
    assert r_heat["safe"] is False
    # 5. NaN input must raise ValueError (fail-closed)
    try:
        mod.run_modality_physics("intracortical", {**base, "current_ua": float("nan")})
        raise AssertionError("NaN input did not raise ValueError")
    except ValueError:
        pass


def run_mutation_tests() -> Dict[str, Any]:
    mod = load_server_module()
    # First confirm oracle passes on real unmutated implementation
    _safety_kill_oracle(mod)

    orig_run = mod.run_modality_physics
    orig_stim = mod.evaluate_stimulation_safety
    orig_heat = mod.evaluate_implant_bioheat

    def m1_always_safe(modality: str, params: Dict[str, Any]) -> Dict[str, Any]:
        res = orig_run(modality, params)
        res["safe"] = True
        return res

    def m2_or_instead_of_and(modality: str, params: Dict[str, Any]) -> Dict[str, Any]:
        res = orig_run(modality, params)
        res["safe"] = bool(res["stimulation"]["safe"] or res["bioheat"]["safe"])
        return res

    def m3_ignore_biphasic(modality: str, params: Dict[str, Any]) -> Dict[str, Any]:
        patched = dict(params)
        patched["biphasic_balanced"] = True
        return orig_run(modality, patched)

    def m4_relax_shannon(**kwargs):
        kwargs["shannon_limit_k"] = 5.0
        res = orig_stim(**kwargs)
        # Also relax voltage & CIC to simulate a broken stim threshold gate
        if res.shannon_k <= 5.0:
            res.safe = True
            res.reasons = []
        return res

    def m5_relax_bioheat(**kwargs):
        kwargs["max_delta_t_c"] = 25.0
        res = orig_heat(**kwargs)
        if res.steady_state_delta_t_c <= 25.0:
            res.safe = True
            res.reasons = []
        return res

    def m6_bypass_nan_guard(modality: str, params: Dict[str, Any]) -> Dict[str, Any]:
        # Simulate bypassing finite check: call underlying evaluators directly
        stim = orig_stim(
            current_ua=float(params.get("current_ua", 35.0)),
            pulse_width_us=float(params.get("pulse_width_us", 200.0)),
            electrode_area_um2=float(params.get("electrode_area_um2", 1200.0)),
            material=str(params.get("material", "SIROF")),
            biphasic_balanced=bool(params.get("biphasic_balanced", True)),
        )
        heat = orig_heat(
            asic_power_mw=float(params.get("asic_power_mw", 22.0)),
            rf_wireless_loss_mw=float(params.get("rf_wireless_loss_mw", 8.0)),
            housing_surface_area_cm2=float(params.get("housing_surface_area_cm2", 4.5)),
        )
        return {"safe": stim.safe and heat.safe, "stimulation": stim.to_dict(), "bioheat": heat.to_dict(), "reasons": stim.reasons + heat.reasons}

    mutants = [
        ("M1_always_safe_fail_open", "run_modality_physics", m1_always_safe),
        ("M2_or_instead_of_and", "run_modality_physics", m2_or_instead_of_and),
        ("M3_drop_biphasic_check", "run_modality_physics", m3_ignore_biphasic),
        ("M4_relax_shannon_threshold", "evaluate_stimulation_safety", m4_relax_shannon),
        ("M5_relax_bioheat_limit", "evaluate_implant_bioheat", m5_relax_bioheat),
        ("M6_bypass_nan_guard", "run_modality_physics", m6_bypass_nan_guard),
    ]

    killed = 0
    survived: List[str] = []
    for name, attr, fn in mutants:
        old_val = getattr(mod, attr)
        setattr(mod, attr, fn)
        try:
            _safety_kill_oracle(mod)
            survived.append(name)
        except AssertionError:
            killed += 1
        finally:
            setattr(mod, attr, old_val)

    kill_rate = (killed / len(mutants)) * 100.0
    assert killed == len(mutants), f"Mutation testing failed! Survived mutants: {survived}"
    return {"killed": killed, "total": len(mutants), "kill_rate_pct": kill_rate}


# ---------------------------------------------------------------------------
# Dimension 4: Load & Concurrency Testing (60 Concurrent Requests)
# ---------------------------------------------------------------------------
def run_load_tests(base_url: str, total_requests: int = 60, workers: int = 12) -> Dict[str, Any]:
    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker_task(idx: int) -> float:
        t0 = time.perf_counter()
        kind = idx % 4
        if kind == 0:
            st, _ = http_json(base_url, "GET", "/api/meta")
        elif kind == 1:
            st, _ = http_json(base_url, "POST", "/api/physics/evaluate", {"current_ua": 30.0 + (idx % 5)})
        elif kind == 2:
            st, _ = http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False})
        else:
            st, _ = http_json(base_url, "GET", "/api/regulatory/dhf")
        dt = (time.perf_counter() - t0) * 1000.0
        if st != 200:
            raise RuntimeError(f"Request {idx} returned HTTP {st}")
        return dt

    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(worker_task, i) for i in range(total_requests)]
        for fut in as_completed(futs):
            try:
                latencies_ms.append(fut.result())
            except Exception as exc:
                errors.append(str(exc))
    wall_s = max(time.perf_counter() - t_start, 1e-6)

    assert len(errors) == 0, f"Load test encountered {len(errors)} errors: {errors[:5]}"
    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95_idx = min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)
    p95 = latencies_ms[p95_idx]
    rps = total_requests / wall_s
    return {
        "total_requests": total_requests,
        "error_rate_pct": 0.0,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(rps, 2),
    }


# ---------------------------------------------------------------------------
# Dimension 5 & 6: Frontend E2E + UX/HCI Testing via Playwright
# ---------------------------------------------------------------------------
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [
        ("desktop", {"width": 1440, "height": 900}),
        ("mobile", {"width": 390, "height": 844}),
    ]
    banned_meta = ["in plain english", "plain-english", "zero background", "zero-know-how", "no jargon"]
    report: Dict[str, Any] = {"viewports": {}, "interactions_verified": 0}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for vp_name, vp_size in viewports:
                context = browser.new_context(viewport=vp_size)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errors.append(str(e)))

                # --- Check Landing Page (/) ---
                page.goto(f"{base_url}/", wait_until="networkidle")
                overflow_landing = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_landing <= 2, f"Landing horizontal overflow on {vp_name}: {overflow_landing}px"
                body_text_landing = page.evaluate("() => document.body.innerText.toLowerCase()")
                for phrase in banned_meta:
                    assert phrase not in body_text_landing, f"Banned meta-copy '{phrase}' found on landing ({vp_name})"

                # --- Check Workbench (/app) ---
                page.goto(f"{base_url}/app", wait_until="networkidle")
                overflow_app = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_app <= 2, f"App horizontal overflow on {vp_name}: {overflow_app}px"
                body_text_app = page.evaluate("() => document.body.innerText.toLowerCase()")
                for phrase in banned_meta:
                    assert phrase not in body_text_app, f"Banned meta-copy '{phrase}' found on /app ({vp_name})"

                # Accessibility & HCI structural audit
                hci = page.evaluate(
                    """() => {
                        const main = document.querySelector('main');
                        const h1 = document.querySelector('h1');
                        const svgs = Array.from(document.querySelectorAll('svg'));
                        const svgsMissingLabel = svgs.filter(s => !s.getAttribute('aria-label')).length;
                        const sections = Array.from(document.querySelectorAll('section'));
                        const sectionsMissingLabel = sections.filter(s => !s.getAttribute('aria-label') && !s.querySelector('h1,h2,h3')).length;
                        const btns = Array.from(document.querySelectorAll('button.sd-btn, button.sd-pin, button.sd-chip'));
                        const smallBtns = btns.filter(b => {
                            const r = b.getBoundingClientRect();
                            return r.width > 0 && r.height > 0 && r.height < 36;
                        }).map(b => ({ text: b.textContent.trim(), h: Math.round(b.getBoundingClientRect().height) }));
                        return {
                            hasMain: !!main,
                            hasH1: !!h1,
                            svgCount: svgs.length,
                            svgsMissingLabel,
                            sectionsMissingLabel,
                            btnCount: btns.length,
                            smallBtns
                        };
                    }"""
                )
                assert hci["hasMain"], f"Missing <main> landmark on {vp_name}"
                assert hci["hasH1"], f"Missing <h1> heading on {vp_name}"
                assert hci["svgsMissingLabel"] == 0, f"SVGs missing aria-label on {vp_name}: {hci['svgsMissingLabel']}"
                assert hci["sectionsMissingLabel"] == 0, f"Sections missing label/heading on {vp_name}"
                assert len(hci["smallBtns"]) == 0, f"Buttons shorter than 36px on {vp_name}: {hci['smallBtns']}"

                # Keyboard focusability check
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT", "TEXTAREA"), f"Tab did not focus interactive element: {focused_tag}"

                # Interactive live backend buttons
                page.get_by_role("button", name="Evaluate Parameters").click()
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('SAFE')")
                report["interactions_verified"] += 1

                page.get_by_role("button", name="Test Unsafe Hard-Block").click()
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('BLOCKED')")
                report["interactions_verified"] += 1

                page.get_by_role("button", name="Simulate Clean Epoch").click()
                page.wait_for_function("() => document.getElementById('out-pccp').textContent.includes('snr_db')")
                report["interactions_verified"] += 1

                page.get_by_role("button", name="DHF Readiness").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('overall_readiness_pct')")
                report["interactions_verified"] += 1

                page.get_by_role("button", name="FDA Q-Sub & SAP").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('statistical_power')")
                report["interactions_verified"] += 1

                page.get_by_role("button", name="Unit Economics & CPT").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('unit_economics')")
                report["interactions_verified"] += 1

                # Wave 1 bespoke simulator presets (#sl-sim)
                page.locator("#sl-ex-fail").click()
                assert "TRIPPED" in page.locator("#sl-pill").inner_text()
                page.locator("#sl-ex-safe").click()
                assert "SAFE" in page.locator("#sl-pill").inner_text()
                report["interactions_verified"] += 2

                # Wave 2 4-stage stepper (#w2-flow) + aria-pressed toggling
                for step_idx in range(4):
                    btn = page.locator(f"#w2-flow [data-w2-step='{step_idx}']")
                    btn.click()
                    assert btn.get_attribute("aria-pressed") == "true"
                    other_pressed = page.evaluate(
                        f"() => Array.from(document.querySelectorAll('#w2-flow [data-w2-step]')).filter(b => b.getAttribute('data-w2-step') !== '{step_idx}' && b.getAttribute('aria-pressed') === 'true').length"
                    )
                    assert other_pressed == 0
                report["interactions_verified"] += 4

                # Wave 3 Buyer ROI comparator & slider (#w3-roi)
                for cmp_idx in range(3):
                    btn = page.locator(f"#w3-roi [data-w3-cmp='{cmp_idx}']")
                    btn.click()
                    assert btn.get_attribute("aria-pressed") == "true"
                page.locator("#w3-vol").fill("40")
                page.locator("#w3-vol").dispatch_event("input")
                assert "40 cases / yr" in page.locator("#w3-vol-lbl").inner_text()
                report["interactions_verified"] += 4

                assert len(console_errors) == 0, f"Console errors on {vp_name}: {console_errors}"
                assert len(page_errors) == 0, f"Page JS errors on {vp_name}: {page_errors}"

                report["viewports"][vp_name] = {
                    "overflow_landing_px": overflow_landing,
                    "overflow_app_px": overflow_app,
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "svg_count": hci["svgCount"],
                    "buttons_checked": hci["btnCount"],
                }
                context.close()
        finally:
            browser.close()

    return report


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["SF_DATA_DIR"] = tmp
        mod = load_server_module()
        app = mod.build_app()
        httpd = app.build_http_server("127.0.0.1", 0)
        port = httpd.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        srv_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        srv_thread.start()
        try:
            d1 = run_backend_contract_tests(base_url)
            print(f"[PASS] 1. Backend API & Contract Tests: {d1['checks_passed']} checks passed")

            d2 = run_property_based_tests(base_url, n_cases=80)
            print(f"[PASS] 2. Property-Based Fuzzing: {d2['total_cases']} cases (safe={d2['safe_cases']}, blocked={d2['blocked_cases']}, 0 invariant violations)")

            d3 = run_mutation_tests()
            print(f"[PASS] 3. Mutation Testing: {d3['killed']}/{d3['total']} mutants killed ({d3['kill_rate_pct']:.1f}%)")

            d4 = run_load_tests(base_url, total_requests=60, workers=12)
            print(f"[PASS] 4. Load & Concurrency (60 reqs): error_rate={d4['error_rate_pct']}% p50={d4['p50_ms']}ms p95={d4['p95_ms']}ms throughput={d4['req_per_sec']} req/s")

            d5 = run_playwright_e2e_and_hci(base_url)
            print(f"[PASS] 5&6. Playwright E2E + UX/HCI (Desktop 1440px & Mobile 390px): {d5['interactions_verified']} interactions verified | {json.dumps(d5['viewports'])}")
        finally:
            httpd.shutdown()
            httpd.server_close()
            app.ledger.close()

    print("\n[ALL 6 DIMENSIONS PASSED 100%] spikelink-os full suite succeeded.")


if __name__ == "__main__":
    main()
