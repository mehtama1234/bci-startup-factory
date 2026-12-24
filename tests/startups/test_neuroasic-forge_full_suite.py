"""Comprehensive 6-Dimension QA, Security, Load, and HCI/Playwright Suite for neuroasic-forge.

Run directly:
    python tests/startups/test_neuroasic-forge_full_suite.py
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
APP_DIR = FACTORY_ROOT / "apps" / "neuroasic-forge"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_regulatory import verify_signed_receipt_zip

# Proxy-free opener so local HTTP proxies never hijack 127.0.0.1 loopback traffic
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def load_server_module():
    spec = importlib.util.spec_from_file_location("srv_neuroasic_forge_full", APP_DIR / "server.py")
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
    content_type: str = "application/json",
    timeout: float = 15.0,
) -> Tuple[int, bytes, Dict[str, str]]:
    data: bytes | None = None
    headers: Dict[str, str] = {}
    if raw_bytes is not None:
        data = raw_bytes
        headers["Content-Type"] = content_type
    elif body is not None:
        data = json.dumps(body, allow_nan=True).encode("utf-8")
        headers["Content-Type"] = content_type
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=headers, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers.items())
    except urllib.error.HTTPError as err:
        return err.code, err.read(), dict(err.headers.items())


def http_json(base_url: str, method: str, path: str, body: Any = None, raw_bytes: bytes | None = None) -> Tuple[int, Any]:
    st, raw, _ = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes)
    try:
        return st, json.loads(raw.decode("utf-8"))
    except Exception:
        return st, raw.decode("utf-8", errors="replace")


# ==============================================================================
# DIMENSION A: BACKEND API & CONTRACT TESTS
# ==============================================================================
def run_backend_contract_tests(base_url: str) -> int:
    checks = 0

    # 1. Static pages & dossier
    for page, marker in [
        ("/", b"NeuroASIC Forge"),
        ("/app", b"NeuroASIC Forge"),
        ("/deck", b"NeuroASIC Forge"),
        ("/dossier", b"Printable Signed BCI Dossier"),
    ]:
        st, raw, _ = http_req(base_url, "GET", page)
        assert st == 200 and marker in raw, f"GET {page} failed: status={st}"
        checks += 1

    # 2. All GET API endpoints
    st, health = http_json(base_url, "GET", "/health")
    assert st == 200 and health.get("status") == "ok" and health.get("audit_valid") is True
    checks += 1

    st, meta = http_json(base_url, "GET", "/api/meta")
    assert st == 200 and meta["slug"] == "neuroasic-forge" and meta["modality"] == "cmos_afe"
    checks += 1

    for ep in [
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
    ]:
        st, payload = http_json(base_url, "GET", ep)
        assert st == 200 and isinstance(payload, dict), f"GET {ep} failed: {st}"
        checks += 1

    # 3. Signed receipt zip & 14-doc dataroom zip
    st, receipt_bytes, _ = http_req(base_url, "GET", "/api/regulatory/receipt.zip")
    assert st == 200
    ver = verify_signed_receipt_zip(receipt_bytes)
    assert ver["valid"] is True, f"Receipt verification failed: {ver}"
    checks += 1

    st, dr_bytes, _ = http_req(base_url, "GET", "/api/dataroom.zip")
    assert st == 200
    with zipfile.ZipFile(io.BytesIO(dr_bytes)) as zf:
        names = zf.namelist()
        assert len(names) >= 14, f"Expected >=14 dataroom files, got {len(names)}"
    checks += 1

    # 4. POST /api/physics/evaluate (nominal safe + unsafe hard-block)
    st, safe_res = http_json(base_url, "POST", "/api/physics/evaluate", body={})
    assert st == 200 and safe_res["result"]["safe"] is True
    checks += 1

    st, unsafe_res = http_json(
        base_url,
        "POST",
        "/api/physics/evaluate",
        body={"channels": 8192, "bandwidth_hz": 7500.0, "supply_v": 1.2, "bias_current_ua": 15.0, "housing_surface_area_cm2": 4.5},
    )
    assert st == 200 and unsafe_res["result"]["safe"] is False and len(unsafe_res["result"]["reasons"]) >= 1
    checks += 1

    # 5. HITL queue populated by unsafe block -> decide + 404 unknown item
    st, hlist = http_json(base_url, "GET", "/api/hitl")
    assert st == 200 and len(hlist["items"]) >= 1
    item_id = hlist["items"][0]["item_id"]
    st, decided = http_json(base_url, "POST", "/api/hitl/decide", body={"item_id": item_id, "status": "rejected", "note": "QA verification"})
    assert st == 200 and decided["audit_valid"] is True
    checks += 1

    st, not_found = http_json(base_url, "POST", "/api/hitl/decide", body={"item_id": "nonexistent-id-999", "status": "approved"})
    assert st == 404
    checks += 1

    # 6. Signals QC, Simulate, Ingest
    st, qc = http_json(base_url, "POST", "/api/signals/qc", body={})
    assert st == 200 and qc["qc"]["passed"] is True and qc["latency"]["within_budget"] is True
    checks += 1

    st, sim_ok = http_json(base_url, "POST", "/api/signals/simulate", body={"inject_artifact": False, "n_samples": 120})
    assert st == 200 and sim_ok["qc"]["passed"] is True and len(sim_ok["samples"]) == 120
    checks += 1

    st, sim_bad = http_json(base_url, "POST", "/api/signals/simulate", body={"inject_artifact": True})
    assert st == 200 and sim_bad["qc"]["passed"] is False
    checks += 1

    csv_sample = "t,ch1,ch2\n0.000,12.1,-8.4\n0.004,14.5,-6.2\n0.008,11.0,-9.1\n0.012,13.2,-7.5\n"
    st, ing = http_json(base_url, "POST", "/api/signals/ingest", body={"csv_text": csv_sample, "sampling_rate_hz": 250.0})
    assert st == 200 and "dataset_sha256" in ing
    checks += 1

    st, ing_err = http_json(base_url, "POST", "/api/signals/ingest", body={"csv_text": ""})
    assert st == 400
    checks += 1

    # 7. PCCP promote vs high-drift abstain
    st, prom = http_json(base_url, "POST", "/api/decoders/pccp", body={"drift_zscore": 1.0, "safety_regressions": 0})
    assert st == 200 and prom["verdict"] == "promote"
    checks += 1

    st, abstain = http_json(base_url, "POST", "/api/decoders/pccp", body={"drift_zscore": 4.2, "safety_regressions": 0})
    assert st == 200 and abstain["abstain_live_actuation"] is True
    checks += 1

    # 8. Clinical EFS & Pareto Optimizer
    st, efs_ok = http_json(base_url, "POST", "/api/clinical/simulate-efs", body={"n_subjects": 10, "months": 12, "inject_sae_cluster": False})
    assert st == 200 and efs_ok["dsmb_halted"] is False
    checks += 1

    st, efs_halt = http_json(base_url, "POST", "/api/clinical/simulate-efs", body={"n_subjects": 10, "months": 12, "inject_sae_cluster": True})
    assert st == 200 and efs_halt["dsmb_halted"] is True
    checks += 1

    st, opt = http_json(base_url, "POST", "/api/optimizer/run", body={"rounds": 12})
    assert st == 200 and isinstance(opt, dict)
    checks += 1

    # 9. Malformed JSON, non-object JSON, NaN/Inf/bool/negative boundary rejection (0 500s!)
    st, _ = http_json(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"{malformed json")
    assert st == 400, f"Malformed JSON should return 400, got {st}"
    checks += 1

    st, _ = http_json(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"[1, 2, 3]")
    assert st == 400, f"Non-object JSON should return 400, got {st}"
    checks += 1

    adversarial_physics = [
        {"bandwidth_hz": "NaN"},
        {"supply_v": "nan"},
        {"housing_surface_area_cm2": "Infinity"},
        {"bias_current_ua": "-Infinity"},
        {"channels": True},
        {"supply_v": False},
        {"bias_current_ua": True},
        {"channels": -1024},
        {"channels": 0},
        {"channels": 12.5},
        {"bandwidth_hz": 0.0},
        {"bandwidth_hz": -500.0},
        {"supply_v": -1.0},
        {"housing_surface_area_cm2": 0.0},
        {"channels": "not-a-number"},
    ]
    for bad_payload in adversarial_physics:
        st, resp = http_json(base_url, "POST", "/api/physics/evaluate", body=bad_payload)
        assert st == 400, f"Adversarial payload {bad_payload} returned {st} instead of 400: {resp}"
        assert resp.get("result", {}).get("safe") is False, f"Fail-open on {bad_payload}: {resp}"
        checks += 1

    # Raw JSON NaN/Infinity literals
    for raw_bad in [b'{"bandwidth_hz": NaN}', b'{"supply_v": Infinity}', b'{"housing_surface_area_cm2": -Infinity}']:
        st, resp = http_json(base_url, "POST", "/api/physics/evaluate", raw_bytes=raw_bad)
        assert st == 400, f"Raw non-finite JSON {raw_bad!r} returned {st}: {resp}"
        if isinstance(resp, dict) and "result" in resp:
            assert resp["result"].get("safe") is False
        checks += 1

    # Boundary rejection on other POST routes
    for ep, bad in [
        ("/api/signals/qc", {"total_channels": -5}),
        ("/api/signals/qc", {"bad_channels": 999, "total_channels": 10}),
        ("/api/signals/qc", {"budget_p95_ms": "NaN"}),
        ("/api/signals/simulate", {"n_samples": 0}),
        ("/api/signals/simulate", {"inject_artifact": "yes"}),
        ("/api/decoders/pccp", {"drift_zscore": "NaN"}),
        ("/api/decoders/pccp", {"safety_regressions": True}),
        ("/api/clinical/simulate-efs", {"n_subjects": -1}),
        ("/api/optimizer/run", {"rounds": 0}),
    ]:
        st, resp = http_json(base_url, "POST", ep, body=bad)
        assert st == 400, f"POST {ep} with {bad} returned {st} instead of 400: {resp}"
        checks += 1

    return checks


# ==============================================================================
# DIMENSION B: PROPERTY-BASED TESTING (DETERMINISTIC SEEDED FUZZING)
# ==============================================================================
def run_property_based_tests(base_url: str, n_cases: int = 80) -> int:
    rng = random.Random(20261224)
    for i in range(n_cases):
        mode = i % 5
        if mode == 0:
            # Nominal-to-high sweep
            payload = {
                "channels": rng.choice([64, 256, 512, 1024, 2048, 4096, 8192]),
                "bandwidth_hz": round(rng.uniform(500.0, 20000.0), 2),
                "supply_v": round(rng.uniform(0.6, 2.5), 3),
                "bias_current_ua": round(rng.uniform(0.2, 20.0), 3),
                "housing_surface_area_cm2": round(rng.uniform(0.5, 10.0), 3),
            }
            expect_valid = True
        elif mode == 1:
            # Starved bias -> high thermal noise (> 5 uVrms)
            payload = {
                "channels": rng.randint(128, 1024),
                "bandwidth_hz": round(rng.uniform(8000.0, 25000.0), 2),
                "supply_v": 1.0,
                "bias_current_ua": round(rng.uniform(0.05, 0.4), 4),
                "housing_surface_area_cm2": 4.5,
            }
            expect_valid = True
        elif mode == 2:
            # High thermal power -> ISO 14708-3 delta_T > 2.0 C
            payload = {
                "channels": rng.randint(4096, 16384),
                "bandwidth_hz": 7500.0,
                "supply_v": round(rng.uniform(1.2, 3.3), 2),
                "bias_current_ua": round(rng.uniform(8.0, 30.0), 2),
                "housing_surface_area_cm2": round(rng.uniform(0.5, 4.0), 2),
            }
            expect_valid = True
        elif mode == 3:
            # Adversarial non-finite / negative / bool
            adv_choices = [
                {"channels": -rng.randint(1, 500)},
                {"bandwidth_hz": "NaN"},
                {"supply_v": "Infinity"},
                {"bias_current_ua": -round(rng.uniform(0.1, 10.0), 2)},
                {"housing_surface_area_cm2": -round(rng.uniform(0.1, 5.0), 2)},
                {"channels": rng.choice([True, False])},
                {"supply_v": rng.choice([True, False])},
            ]
            payload = rng.choice(adv_choices)
            expect_valid = False
        else:
            # Tight safe-zone neighborhood
            payload = {
                "channels": rng.choice([256, 512, 1024]),
                "bandwidth_hz": round(rng.uniform(2000.0, 7500.0), 2),
                "supply_v": round(rng.uniform(0.8, 1.1), 3),
                "bias_current_ua": round(rng.uniform(1.5, 3.0), 3),
                "housing_surface_area_cm2": round(rng.uniform(3.5, 6.0), 3),
            }
            expect_valid = True

        st, resp = http_json(base_url, "POST", "/api/physics/evaluate", body=payload)
        assert st != 500, f"Fuzz case {i} triggered HTTP 500: payload={payload} resp={resp}"
        if not expect_valid:
            assert st == 400, f"Fuzz case {i} expected 400, got {st}: {payload}"
            assert resp.get("result", {}).get("safe") is False, f"Fuzz case {i} fail-open!"
        else:
            assert st == 200, f"Fuzz case {i} expected 200, got {st}: {payload} -> {resp}"
            res = resp["result"]
            # Finite & bounded outputs
            for metric in ("power_per_channel_uw", "total_afe_power_mw", "input_referred_noise_uv_rms", "nef", "steady_state_delta_t_c"):
                val = res[metric]
                assert isinstance(val, (int, float)) and math.isfinite(val) and val >= 0.0, f"Non-finite/negative {metric}={val}"
            # Safety-gate invariant: unsafe physics MUST NEVER return safe=True
            delta_t = res["steady_state_delta_t_c"]
            noise = res["input_referred_noise_uv_rms"]
            total_pwr_with_rf = res["total_afe_power_mw"] * 1.35
            flux = total_pwr_with_rf / payload["housing_surface_area_cm2"]
            if delta_t > 2.01 or noise > 5.01 or flux > 40.5:
                assert res["safe"] is False, f"Safety invariant violated on case {i}: delta_t={delta_t}, noise={noise}, flux={flux}, res={res}"
    return n_cases


# ==============================================================================
# DIMENSION C: MUTATION TESTING (100% KILL SCORE REQUIRED)
# ==============================================================================
def run_mutation_tests(srv_mod: Any) -> Tuple[int, int]:
    def oracle(eval_fn) -> None:
        # 1. Nominal must pass
        r_safe = eval_fn("cmos_afe", {"channels": 1024, "bandwidth_hz": 7500.0, "supply_v": 1.0, "bias_current_ua": 1.8, "housing_surface_area_cm2": 4.5})
        assert r_safe["safe"] is True, "Nominal safe config rejected"

        # 2. High thermal load must fail
        r_hot = eval_fn("cmos_afe", {"channels": 8192, "bandwidth_hz": 7500.0, "supply_v": 1.2, "bias_current_ua": 15.0, "housing_surface_area_cm2": 4.5})
        assert r_hot["safe"] is False, "Overheating config returned safe=True"

        # 3. High noise floor (starved bias) must fail
        r_noisy = eval_fn("cmos_afe", {"channels": 256, "bandwidth_hz": 12000.0, "supply_v": 1.0, "bias_current_ua": 0.15, "housing_surface_area_cm2": 4.5})
        assert r_noisy["safe"] is False, "High-noise config returned safe=True"

        # 4. NaN must raise ValueError or return safe=False (never safe=True)
        try:
            r_nan = eval_fn("cmos_afe", {"channels": 1024, "bandwidth_hz": float("nan"), "supply_v": 1.0, "bias_current_ua": 1.8, "housing_surface_area_cm2": 4.5})
            assert r_nan["safe"] is False, "NaN bypassed safety gate!"
        except (ValueError, TypeError):
            pass

        # 5. Bool must raise ValueError/TypeError
        raised_bool = False
        try:
            eval_fn("cmos_afe", {"channels": True, "bandwidth_hz": 7500.0, "supply_v": 1.0, "bias_current_ua": 1.8, "housing_surface_area_cm2": 4.5})
        except (ValueError, TypeError):
            raised_bool = True
        assert raised_bool, "Boolean channels was not rejected"

    # Baseline unmutated oracle must pass
    oracle(srv_mod.run_modality_physics)

    orig_eval = srv_mod.run_modality_physics

    def m1_negate_safe(mod: str, params: Dict[str, Any]) -> Dict[str, Any]:
        out = orig_eval(mod, params)
        out["safe"] = not out["safe"]
        return out

    def m2_always_safe(mod: str, params: Dict[str, Any]) -> Dict[str, Any]:
        out = orig_eval(mod, params)
        out["safe"] = True
        return out

    def m3_drop_noise_gate(mod: str, params: Dict[str, Any]) -> Dict[str, Any]:
        res = srv_mod.evaluate_neural_afe(
            channels=int(params.get("channels", 1024)),
            bandwidth_hz=float(params.get("bandwidth_hz", 7500.0)),
            supply_v=float(params.get("supply_v", 1.0)),
            bias_current_ua=float(params.get("bias_current_ua", 1.8)),
            housing_surface_area_cm2=float(params.get("housing_surface_area_cm2", 4.5)),
            max_noise_uv_rms=50.0,
        )
        return res.to_dict()

    def m4_drop_thermal_gate(mod: str, params: Dict[str, Any]) -> Dict[str, Any]:
        out = orig_eval(mod, params)
        filtered = [r for r in out.get("reasons", []) if "heating" not in r.lower() and "flux" not in r.lower()]
        out["reasons"] = filtered
        out["safe"] = len(filtered) == 0
        return out

    def m5_allow_nan_fail_open(mod: str, params: Dict[str, Any]) -> Dict[str, Any]:
        res = srv_mod.evaluate_neural_afe(
            channels=int(params.get("channels", 1024)),
            bandwidth_hz=float(params.get("bandwidth_hz", 7500.0)),
            supply_v=float(params.get("supply_v", 1.0)),
            bias_current_ua=float(params.get("bias_current_ua", 1.8)),
            housing_surface_area_cm2=float(params.get("housing_surface_area_cm2", 4.5)),
        )
        return res.to_dict()

    def m6_allow_bool_coercion(mod: str, params: Dict[str, Any]) -> Dict[str, Any]:
        clean = dict(params)
        if isinstance(clean.get("channels"), bool):
            clean["channels"] = int(clean["channels"])
        return orig_eval(mod, clean)

    mutants = [
        ("M1_negate_safe", m1_negate_safe),
        ("M2_always_safe", m2_always_safe),
        ("M3_drop_noise_gate", m3_drop_noise_gate),
        ("M4_drop_thermal_gate", m4_drop_thermal_gate),
        ("M5_allow_nan_fail_open", m5_allow_nan_fail_open),
        ("M6_allow_bool_coercion", m6_allow_bool_coercion),
    ]

    killed = 0
    for name, fn in mutants:
        try:
            oracle(fn)
            raise AssertionError(f"Mutant {name} SURVIVED!")
        except AssertionError as exc:
            if "SURVIVED" in str(exc):
                raise
            killed += 1
    assert killed == len(mutants), f"Mutation score {killed}/{len(mutants)} < 100%"
    return killed, len(mutants)


# ==============================================================================
# DIMENSION D: LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# ==============================================================================
def run_load_tests(base_url: str, total_requests: int = 60, max_workers: int = 20) -> Dict[str, float]:
    tasks: List[Tuple[str, str, Any]] = []
    for i in range(total_requests):
        r = i % 5
        if r == 0:
            tasks.append(("GET", "/api/meta", None))
        elif r == 1:
            tasks.append(("POST", "/api/physics/evaluate", {"channels": 1024, "bandwidth_hz": 7500.0, "supply_v": 1.0, "bias_current_ua": 1.8, "housing_surface_area_cm2": 4.5}))
        elif r == 2:
            tasks.append(("POST", "/api/physics/evaluate", {"channels": 8192, "bias_current_ua": 15.0}))
        elif r == 3:
            tasks.append(("POST", "/api/signals/simulate", {"inject_artifact": False, "n_samples": 120}))
        else:
            tasks.append(("GET", "/api/regulatory/dhf", None))

    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(item: Tuple[str, str, Any]) -> float:
        method, path, body = item
        t0 = time.perf_counter()
        st, _ = http_json(base_url, method, path, body=body)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        if st != 200:
            raise RuntimeError(f"{method} {path} returned {st}")
        return dt_ms

    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(worker, t) for t in tasks]
        for f in as_completed(futs):
            try:
                latencies_ms.append(f.result())
            except Exception as exc:
                errors.append(str(exc))
    total_s = max(time.perf_counter() - t_start, 1e-6)

    assert len(errors) == 0, f"Load test had {len(errors)}/{total_requests} errors: {errors[:5]}"
    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95_idx = min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)
    p95 = latencies_ms[p95_idx]
    rps = total_requests / total_s
    return {"requests": total_requests, "errors": 0, "p50_ms": p50, "p95_ms": p95, "rps": rps}


# ==============================================================================
# DIMENSIONS E & F: FRONTEND E2E + UX/HCI PLAYWRIGHT (DESKTOP 1440 + MOBILE 390)
# ==============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    meta_copy_re = re.compile(r"plain[- ]english|zero[- ]background|zero[- ]know[- ]how|no jargon|jargon[- ]free", re.I)
    summary: Dict[str, Any] = {"viewports": [], "hci_checks_passed": 0}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for vp_name, vp_size in [("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})]:
                context = browser.new_context(viewport=vp_size)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                # 1. Check Landing (/) and Dossier (/dossier) for zero overflow, heading hierarchy, zero meta-copy
                for path in ["/", "/dossier", "/deck"]:
                    page.goto(f"{base_url}{path}", wait_until="networkidle")
                    ov = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                    assert ov["sw"] <= ov["iw"] + 2, f"{vp_name} {path} horizontal overflow: scrollWidth={ov['sw']} > innerWidth={ov['iw']}"
                    body_txt = page.evaluate("() => document.body.innerText")
                    assert not meta_copy_re.search(body_txt), f"Residual meta-copy found on {path}: {meta_copy_re.search(body_txt).group(0)}"
                    if path in ("/", "/dossier"):
                        levels = page.evaluate("() => Array.from(document.querySelectorAll('h1,h2,h3,h4')).map(h => parseInt(h.tagName[1], 10))")
                        assert 1 in levels, f"{path} missing <h1>"
                        for a, b in zip(levels, levels[1:]):
                            assert b <= a + 1, f"{path} skipped heading level: h{a} -> h{b}"
                    summary["hci_checks_passed"] += 1

                # 2. Load Live Workbench (/app)
                page.goto(f"{base_url}/app", wait_until="networkidle")
                page.wait_for_timeout(200)

                # Zero horizontal overflow on /app
                ov = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert ov["sw"] <= ov["iw"] + 2, f"{vp_name} /app horizontal overflow: scrollWidth={ov['sw']} > innerWidth={ov['iw']}"
                summary["hci_checks_passed"] += 1

                # Zero meta-copy on /app
                app_txt = page.evaluate("() => document.body.innerText")
                assert not meta_copy_re.search(app_txt), f"Residual meta-copy on /app: {meta_copy_re.search(app_txt).group(0)}"
                summary["hci_checks_passed"] += 1

                # House Design Style palette check (Warm Paper #f3ede2 / #fbf7f0)
                bg_color = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
                assert bg_color in ("rgb(243, 237, 226)", "rgb(244, 237, 225)"), f"Unexpected House Style background: {bg_color}"
                summary["hci_checks_passed"] += 1

                # Accessibility landmarks, heading hierarchy, SVG aria-labels, tap targets, keyboard focus
                a11y = page.evaluate(
                    """() => {
                        const mainCount = document.querySelectorAll('main').length;
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                        const svgsWithoutAria = Array.from(document.querySelectorAll('svg')).filter(s => !s.getAttribute('aria-label')).length;
                        const smallBtns = Array.from(document.querySelectorAll('button.sd-btn, button.sd-pin, button.sd-chip'))
                            .map(b => ({ text: b.innerText.trim(), h: b.getBoundingClientRect().height }))
                            .filter(x => x.h > 0 && x.h < 35.5);
                        return { mainCount, headings, svgsWithoutAria, smallBtns };
                    }"""
                )
                assert a11y["mainCount"] == 1, f"Expected 1 <main>, got {a11y['mainCount']}"
                assert 1 in a11y["headings"], f"/app missing <h1>: {a11y['headings']}"
                for a, b in zip(a11y["headings"], a11y["headings"][1:]):
                    assert b <= a + 1, f"/app skipped heading level: h{a} -> h{b}"
                assert a11y["svgsWithoutAria"] == 0, f"Found {a11y['svgsWithoutAria']} SVGs without aria-label"
                assert len(a11y["smallBtns"]) == 0, f"Buttons shorter than 36px on {vp_name}: {a11y['smallBtns']}"
                summary["hci_checks_passed"] += 4

                # Keyboard focusability check
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT", "TEXTAREA"), f"Tab did not focus interactive element: {focused_tag}"
                summary["hci_checks_passed"] += 1

                # Interactive backend buttons on /app
                page.get_by_role("button", name="Evaluate Parameters").click()
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('SAFE')")
                summary["hci_checks_passed"] += 1

                page.get_by_role("button", name="Test Unsafe Hard-Block").click()
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('BLOCKED')")
                # Verify modality-accurate cmos_afe output (no stray tfus/dna keys)
                out_phys = page.locator("#out-physics").inner_text()
                assert "steady_state_delta_t_c" in out_phys and "total_afe_power_mw" in out_phys
                summary["hci_checks_passed"] += 1

                page.get_by_role("button", name="Simulate Clean Epoch").click()
                page.wait_for_function("() => document.getElementById('out-pccp').textContent.includes('snr_db')")
                summary["hci_checks_passed"] += 1

                page.get_by_role("button", name="DHF Readiness").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('overall_readiness_pct')")
                page.get_by_role("button", name="FDA Q-Sub & SAP").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('study_design')")
                page.get_by_role("button", name="Unit Economics & CPT").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('payer_pathway')")
                summary["hci_checks_passed"] += 3

                # Wave 1 bespoke simulator (#na-sim)
                page.locator("#na-ex-fail").click()
                assert "NOISY" in page.locator("#na-pill").inner_text()
                assert "sd-state--conflict" in (page.locator("#na-pill").get_attribute("class") or "")
                page.locator("#na-ex-safe").click()
                assert "CLEAN" in page.locator("#na-pill").inner_text()
                assert "sd-state--verified" in (page.locator("#na-pill").get_attribute("class") or "")
                # Test power-trip boundary via sliders
                page.locator("#na-b").fill("14")
                page.locator("#na-b").dispatch_event("input")
                page.locator("#na-c").fill("2048")
                page.locator("#na-c").dispatch_event("input")
                assert "POWER TRIP" in page.locator("#na-pill").inner_text()
                page.locator("#na-ex-safe").click()
                summary["hci_checks_passed"] += 1

                # Wave 2 4-stage stepper (#w2-flow) + aria-pressed toggling
                for idx in range(4):
                    btn = page.locator(f"#w2-flow [data-w2-step='{idx}']")
                    btn.click()
                    pressed_states = page.evaluate(
                        "() => Array.from(document.querySelectorAll('#w2-flow [data-w2-step]')).map(b => b.getAttribute('aria-pressed'))"
                    )
                    expected = ["true" if j == idx else "false" for j in range(4)]
                    assert pressed_states == expected, f"Wave 2 aria-pressed mismatch at step {idx}: {pressed_states}"
                summary["hci_checks_passed"] += 1

                # Wave 3 Buyer ROI comparator & slider (#w3-roi) + aria-pressed toggling
                for idx in range(3):
                    btn = page.locator(f"#w3-roi [data-w3-cmp='{idx}']")
                    btn.click()
                    pressed_states = page.evaluate(
                        "() => Array.from(document.querySelectorAll('#w3-roi [data-w3-cmp]')).map(b => b.getAttribute('aria-pressed'))"
                    )
                    expected = ["true" if j == idx else "false" for j in range(3)]
                    assert pressed_states == expected, f"Wave 3 aria-pressed mismatch at cmp {idx}: {pressed_states}"
                page.locator("#w3-vol").fill("1500")
                page.locator("#w3-vol").dispatch_event("input")
                assert "1,500 units" in page.locator("#w3-vol-lbl").inner_text()
                summary["hci_checks_passed"] += 1

                # Re-check horizontal overflow after all interactions
                ov_after = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert ov_after["sw"] <= ov_after["iw"] + 2, f"{vp_name} /app overflow after interactions: {ov_after}"

                assert len(console_errors) == 0, f"{vp_name} console errors: {console_errors}"
                assert len(page_errors) == 0, f"{vp_name} page errors: {page_errors}"
                summary["viewports"].append(vp_name)
                context.close()
        finally:
            browser.close()

    return summary


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["SF_DATA_DIR"] = tmp
        srv_mod = load_server_module()
        app = srv_mod.build_app()
        httpd = app.build_http_server("127.0.0.1", 0)
        port = httpd.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()

        try:
            n_backend = run_backend_contract_tests(base_url)
            print(f"[PASS] Dimension A — Backend API & Contract Tests: {n_backend}/{n_backend} checks passed")

            n_prop = run_property_based_tests(base_url, n_cases=80)
            print(f"[PASS] Dimension B — Property-Based Fuzzing: {n_prop}/{n_prop} randomized cases passed (0 500s, 0 fail-opens)")

            killed, total_mut = run_mutation_tests(srv_mod)
            kill_pct = (killed / total_mut) * 100.0
            print(f"[PASS] Dimension C — Mutation Testing: {killed}/{total_mut} mutants killed ({kill_pct:.1f}%)")

            load_stats = run_load_tests(base_url, total_requests=60, max_workers=20)
            print(
                f"[PASS] Dimension D — Load & Concurrency: {int(load_stats['requests'])} concurrent requests, "
                f"0% errors, p50={load_stats['p50_ms']:.1f}ms, p95={load_stats['p95_ms']:.1f}ms, "
                f"throughput={load_stats['rps']:.1f} req/s"
            )

            pw_stats = run_playwright_e2e_and_hci(base_url)
            print(
                f"[PASS] Dimensions E & F — Playwright E2E + UX/HCI ({', '.join(pw_stats['viewports'])}): "
                f"{pw_stats['hci_checks_passed']} checks passed, 0 JS/console errors, 0 overflow"
            )
        finally:
            httpd.shutdown()
            httpd.server_close()
            app.ledger.close()

    print("[ALL PASS] neuroasic-forge 6-dimension full suite exited 0.")


if __name__ == "__main__":
    main()
