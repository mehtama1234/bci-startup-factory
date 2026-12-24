"""Full 6-dimension QA, Security, Load, E2E & HCI Suite for steerdbs-neuro.

Run directly:
    python tests/startups/test_steerdbs-neuro_full_suite.py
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
from typing import Any, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
APP_DIR = FACTORY_ROOT / "apps" / "steerdbs-neuro"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_regulatory import verify_signed_receipt_zip

NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def load_server_module():
    spec = importlib.util.spec_from_file_location("srv_steerdbs_neuro_suite", APP_DIR / "server.py")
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
    url = base_url + path
    data: bytes | None = None
    headers: Dict[str, str] = {}
    if raw_bytes is not None:
        data = raw_bytes
        headers["Content-Type"] = content_type
    elif body is not None:
        data = json.dumps(body, allow_nan=True).encode("utf-8")
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), dict(exc.headers)


def http_json(base_url: str, method: str, path: str, body: Any = None) -> Tuple[int, Dict[str, Any]]:
    st, raw, _ = http_req(base_url, method, path, body=body)
    return st, json.loads(raw.decode("utf-8"))


def assert_all_numbers_finite(obj: Any, path: str = "root") -> None:
    if isinstance(obj, bool) or obj is None or isinstance(obj, str):
        return
    if isinstance(obj, (int, float)):
        assert math.isfinite(obj), f"Non-finite number at {path}: {obj!r}"
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            assert_all_numbers_finite(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            assert_all_numbers_finite(v, f"{path}[{i}]")


# =============================================================================
# 1. BACKEND API & CONTRACT TESTS
# =============================================================================
def run_backend_contract_tests(base_url: str) -> int:
    checks = 0

    # GET HTML & JSON endpoints
    get_json_endpoints = [
        ("/health", lambda d: d.get("status") == "ok" and d.get("audit_valid") is True),
        ("/api/meta", lambda d: d.get("slug") == "steerdbs-neuro" and d.get("modality") == "directional_dbs"),
        ("/api/regulatory/dhf", lambda d: 0.0 <= d.get("overall_readiness_pct", -1) <= 100.0),
        ("/api/regulatory/qsub", lambda d: d["statistical_power"]["recommended_sample_size_n"] >= 10),
        ("/api/benchmarks/run", lambda d: d["longitudinal_icc"]["icc_2_1"] > 0.75),
        ("/api/economics/model", lambda d: d["unit_economics"]["gross_margin_pct"] > 0),
        ("/api/ip/fto", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/ops/supply-chain", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/security/524b", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/org/hiring-plan", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/hardware/export", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/ethics/neurorights", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/hitl", lambda d: isinstance(d.get("items"), list)),
    ]
    for path, pred in get_json_endpoints:
        st, data = http_json(base_url, "GET", path)
        assert st == 200, f"GET {path} expected 200, got {st}: {data}"
        assert pred(data), f"GET {path} contract failed: {data}"
        assert_all_numbers_finite(data, f"GET {path}")
        checks += 1

    # HTML pages
    for path, marker in [
        ("/", b"SteerDBS Neuro"),
        ("/app", b"SteerDBS Neuro"),
        ("/dossier", b"Printable Signed BCI Dossier"),
    ]:
        st, raw, _ = http_req(base_url, "GET", path)
        assert st == 200 and marker in raw, f"GET {path} failed (status={st})"
        checks += 1

    # Signed ZIP downloads
    st, raw_receipt, _ = http_req(base_url, "GET", "/api/regulatory/receipt.zip")
    assert st == 200
    verified = verify_signed_receipt_zip(raw_receipt)
    assert verified["valid"] is True, f"Receipt zip invalid: {verified}"
    checks += 1

    st, raw_dr, _ = http_req(base_url, "GET", "/api/dataroom.zip")
    assert st == 200
    with zipfile.ZipFile(io.BytesIO(raw_dr)) as zf:
        names = zf.namelist()
        assert len(names) >= 14, f"Expected >=14 dataroom files, got {len(names)}"
    checks += 1

    # POST /api/physics/evaluate (nominal safe + unsafe hard-block + fail-closed edge cases)
    st, ok = http_json(base_url, "POST", "/api/physics/evaluate", {})
    assert st == 200 and ok["result"]["safe"] is True
    assert ok["policy_decision"]["allowed"] is True and ok["policy_decision"]["action"] == "allow"
    checks += 1

    st, bad = http_json(
        base_url,
        "POST",
        "/api/physics/evaluate",
        {
            "segmented_contacts": 8,
            "target_vta_overlap_pct": 48.0,
            "internal_capsule_spillover_pct": 24.0,
            "therapeutic_window_ma": 0.9,
            "micc_imbalance_pct": 2.4,
        },
    )
    assert st == 200 and bad["result"]["safe"] is False
    assert bad["policy_decision"]["allowed"] is False and bad["policy_decision"]["action"] == "halt"
    assert len(bad["result"].get("reasons", [])) >= 4
    checks += 1

    # Adversarial fail-open payloads on /api/physics/evaluate
    adversarial_payloads = [
        {"target_vta_overlap_pct": float("nan")},
        {"internal_capsule_spillover_pct": float("nan")},
        {"therapeutic_window_ma": float("nan")},
        {"micc_imbalance_pct": float("nan")},
        {"target_vta_overlap_pct": float("inf")},
        {"internal_capsule_spillover_pct": float("-inf")},
        {"therapeutic_window_ma": float("inf")},
        {"micc_imbalance_pct": float("-inf")},
        {"target_vta_overlap_pct": True},
        {"segmented_contacts": True},
        {"segmented_contacts": 0},
        {"segmented_contacts": -8},
        {"internal_capsule_spillover_pct": -5.0},
        {"micc_imbalance_pct": -0.5},
        {"target_vta_overlap_pct": 140.0},
        {"target_vta_overlap_pct": "not-a-number"},
        {"therapeutic_window_ma": None},
    ]
    for payload in adversarial_payloads:
        st, resp = http_json(base_url, "POST", "/api/physics/evaluate", payload)
        assert st in (200, 400), f"Unexpected status {st} for {payload}: {resp}"
        assert resp.get("result", {}).get("safe") is False, f"FAIL-OPEN on {payload}: {resp}"
        assert_all_numbers_finite(resp, f"adversarial({payload})")
        checks += 1

    # HITL list + decide (valid + error cases)
    st, hlist = http_json(base_url, "GET", "/api/hitl")
    assert st == 200 and len(hlist["items"]) >= 1
    item_id = hlist["items"][0]["item_id"]
    st, dec = http_json(base_url, "POST", "/api/hitl/decide", {"item_id": item_id, "status": "rejected", "note": "QA block"})
    assert st == 200 and dec["audit_valid"] is True
    checks += 1

    st, err = http_json(base_url, "POST", "/api/hitl/decide", {"item_id": "", "status": "approved"})
    assert st == 400
    st, err = http_json(base_url, "POST", "/api/hitl/decide", {"item_id": item_id, "status": "bogus"})
    assert st == 400
    st, err = http_json(base_url, "POST", "/api/hitl/decide", {"item_id": "nonexistent-id", "status": "approved"})
    assert st == 404
    checks += 3

    # POST /api/signals/qc (valid + invalid)
    st, qc = http_json(base_url, "POST", "/api/signals/qc", {})
    assert st == 200 and qc["qc"]["passed"] is True and qc["latency"]["within_budget"] is True
    st, qc_bad = http_json(base_url, "POST", "/api/signals/qc", {"total_channels": "bad"})
    assert st == 400
    checks += 2

    # POST /api/signals/simulate (clean + artifact + invalid)
    st, s_ok = http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False})
    assert st == 200 and s_ok["qc"]["passed"] is True and len(s_ok["samples"]) == 120
    st, s_bad = http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": True})
    assert st == 200 and s_bad["qc"]["passed"] is False
    st, s_inv = http_json(base_url, "POST", "/api/signals/simulate", {"n_samples": -10})
    assert st == 400
    checks += 3

    # POST /api/signals/ingest (valid + empty + bad rate)
    csv_sample = "t,ch1,ch2\n0.000,12.1,-8.4\n0.004,13.5,-7.9\n0.008,11.2,-9.1\n0.012,14.0,-6.5\n"
    st, ing = http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": 250.0})
    assert st == 200 and "dataset_sha256" in ing
    st, ing_empty = http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": ""})
    assert st == 400
    st, ing_bad = http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": -5})
    assert st == 400
    checks += 3

    # POST /api/decoders/pccp (promote + abstain + invalid)
    st, prom = http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 1.0, "safety_regressions": 0})
    assert st == 200 and prom["verdict"] == "promote"
    st, hold = http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 4.2, "safety_regressions": 0})
    assert st == 200 and hold["abstain_live_actuation"] is True
    st, pccp_inv = http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": "nan"})
    assert st == 400
    checks += 3

    # POST /api/clinical/simulate-efs (nominal + SAE halt + invalid)
    st, efs_ok = http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 12, "months": 12})
    assert st == 200 and "dsmb_halted" in efs_ok
    st, efs_sae = http_json(base_url, "POST", "/api/clinical/simulate-efs", {"inject_sae_cluster": True})
    assert st == 200 and efs_sae["dsmb_halted"] is True
    st, efs_inv = http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 0})
    assert st == 400
    checks += 3

    # POST /api/optimizer/run (nominal + invalid)
    st, opt = http_json(base_url, "POST", "/api/optimizer/run", {"rounds": 12})
    assert st == 200 and isinstance(opt, dict)
    st, opt_inv = http_json(base_url, "POST", "/api/optimizer/run", {"rounds": -5})
    assert st == 400
    checks += 2

    # Malformed JSON, non-object JSON, 404
    st, _, _ = http_req(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"{not valid json")
    assert st == 400
    st, _, _ = http_req(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"[1, 2, 3]")
    assert st == 400
    st, _, _ = http_req(base_url, "GET", "/api/does-not-exist")
    assert st == 404
    checks += 3

    return checks


# =============================================================================
# 2. PROPERTY-BASED FUZZING (80 DETERMINISTIC SEEDED CASES)
# =============================================================================
def run_property_fuzz_tests(mod: Any, base_url: str) -> int:
    rng = random.Random(20261224)
    cases = 80
    specials = [float("nan"), float("inf"), float("-inf"), True, False, None, "abc", -1.0, -50.0, 150.0]

    for i in range(cases):
        if i % 5 == 0:
            # Known-safe region
            params = {
                "segmented_contacts": rng.choice([3, 4, 8, 12, 16, 32]),
                "target_vta_overlap_pct": round(rng.uniform(70.0, 100.0), 3),
                "internal_capsule_spillover_pct": round(rng.uniform(0.0, 10.0), 3),
                "therapeutic_window_ma": round(rng.uniform(1.5, 10.0), 3),
                "micc_imbalance_pct": round(rng.uniform(0.0, 1.0), 3),
            }
            expected_safe = True
        elif i % 5 == 1:
            # Guaranteed threshold violation
            params = {
                "segmented_contacts": rng.choice([4, 8, 16]),
                "target_vta_overlap_pct": round(rng.uniform(0.0, 69.99), 3),
                "internal_capsule_spillover_pct": round(rng.uniform(0.0, 40.0), 3),
                "therapeutic_window_ma": round(rng.uniform(0.0, 4.0), 3),
                "micc_imbalance_pct": round(rng.uniform(0.0, 5.0), 3),
            }
            expected_safe = False
        elif i % 5 == 2:
            # Adversarial special value injection
            params = dict(mod.STARTUP_META["default_physics_params"])
            bad_key = rng.choice(list(params.keys()))
            params[bad_key] = rng.choice(specials)
            expected_safe = False
        else:
            # Wide random sweep across valid + invalid ranges
            params = {
                "segmented_contacts": rng.randint(-4, 72),
                "target_vta_overlap_pct": round(rng.uniform(-20.0, 125.0), 3),
                "internal_capsule_spillover_pct": round(rng.uniform(-10.0, 50.0), 3),
                "therapeutic_window_ma": round(rng.uniform(-2.0, 25.0), 3),
                "micc_imbalance_pct": round(rng.uniform(-2.0, 10.0), 3),
            }
            expected_safe = (
                3 <= params["segmented_contacts"] <= 64
                and 70.0 <= params["target_vta_overlap_pct"] <= 100.0
                and 0.0 <= params["internal_capsule_spillover_pct"] <= 10.0
                and 1.5 <= params["therapeutic_window_ma"] <= 20.0
                and 0.0 <= params["micc_imbalance_pct"] <= 1.0
            )

        res = mod.run_modality_physics("directional_dbs", params)
        assert isinstance(res["safe"], bool)
        assert_all_numbers_finite(res, f"fuzz[{i}]")
        if expected_safe:
            assert res["safe"] is True, f"Fuzz[{i}] expected safe=True for {params}, got {res}"
        else:
            assert res["safe"] is False, f"Fuzz[{i}] FAIL-OPEN for {params}: {res}"

        # Also exercise HTTP path on every 4th fuzz case to ensure 0 HTTP 500s
        if i % 4 == 0:
            st, http_res = http_json(base_url, "POST", "/api/physics/evaluate", params)
            assert st == 200, f"Fuzz[{i}] HTTP status {st} for {params}: {http_res}"
            assert http_res["result"]["safe"] is expected_safe
            assert_all_numbers_finite(http_res, f"fuzz_http[{i}]")

    return cases


# =============================================================================
# 3. MUTATION TESTING (6 TARGETED SAFETY-GATE MUTANTS -> 100% KILL SCORE)
# =============================================================================
def _safety_oracle(eval_fn) -> None:
    # Nominal safe
    r_ok = eval_fn("directional_dbs", {
        "segmented_contacts": 8,
        "target_vta_overlap_pct": 82.0,
        "internal_capsule_spillover_pct": 4.5,
        "therapeutic_window_ma": 2.4,
        "micc_imbalance_pct": 0.3,
    })
    assert r_ok["safe"] is True

    # Boundary unsafe vectors targeting each gate + NaN
    unsafe_vectors = [
        {"target_vta_overlap_pct": 65.0},           # kills M1 (<70 relaxed to <50)
        {"internal_capsule_spillover_pct": 14.0},   # kills M2 (>10 relaxed to >25)
        {"therapeutic_window_ma": 1.1},             # kills M3 (<1.5 relaxed to <0.5)
        {"micc_imbalance_pct": 1.8},                # kills M4 (>1.0 relaxed to >3.0)
        {"target_vta_overlap_pct": 40.0, "internal_capsule_spillover_pct": 30.0},  # kills M5 (always-pass)
        {"target_vta_overlap_pct": float("nan")},   # kills M6 (NaN fail-open)
    ]
    base = {
        "segmented_contacts": 8,
        "target_vta_overlap_pct": 82.0,
        "internal_capsule_spillover_pct": 4.5,
        "therapeutic_window_ma": 2.4,
        "micc_imbalance_pct": 0.3,
    }
    for vec in unsafe_vectors:
        merged = {**base, **vec}
        res = eval_fn("directional_dbs", merged)
        assert res["safe"] is False, f"Oracle failed to block unsafe vector {vec}: {res}"


def run_mutation_tests(mod: Any) -> Tuple[int, int]:
    # Verify oracle passes on unmutated code
    _safety_oracle(mod.run_modality_physics)

    orig_verify = mod.verify_directional_dbs_steering

    def make_mutated_verify(mode: str):
        def mutated(
            device_name: str = "SteerDBS-8Seg",
            segmented_contacts: int = 8,
            target_vta_overlap_pct: float = 82.0,
            internal_capsule_spillover_pct: float = 4.5,
            therapeutic_window_ma: float = 2.4,
            micc_imbalance_pct: float = 0.3,
        ) -> Dict[str, Any]:
            violations: List[str] = []
            vta_min = 50.0 if mode == "M1_vta_threshold_relaxed" else 70.0
            cap_max = 25.0 if mode == "M2_spillover_threshold_relaxed" else 10.0
            win_min = 0.5 if mode == "M3_window_threshold_relaxed" else 1.5
            micc_max = 3.0 if mode == "M4_micc_threshold_relaxed" else 1.0
            if float(target_vta_overlap_pct) < vta_min:
                violations.append("LOW_TARGET_VTA")
            if float(internal_capsule_spillover_pct) > cap_max:
                violations.append("CAPSULAR_SIDE_EFFECT_RISK")
            if float(therapeutic_window_ma) < win_min:
                violations.append("NARROW_THERAPEUTIC_WINDOW")
            if float(micc_imbalance_pct) > micc_max:
                violations.append("MICC_IMBALANCE")
            passed = True if mode == "M5_pass_negation_flip" else (len(violations) == 0)
            return {
                "schema": "neuroforge.directional_dbs_steering.v1",
                "device_name": device_name,
                "segmented_contacts": segmented_contacts,
                "target_vta_overlap_pct": target_vta_overlap_pct,
                "internal_capsule_spillover_pct": internal_capsule_spillover_pct,
                "therapeutic_window_ma": therapeutic_window_ma,
                "micc_imbalance_pct": micc_imbalance_pct,
                "passed": passed,
                "verdict": "PASS" if passed else "BLOCK",
                "violations": violations,
            }
        return mutated

    mutants = [
        "M1_vta_threshold_relaxed",
        "M2_spillover_threshold_relaxed",
        "M3_window_threshold_relaxed",
        "M4_micc_threshold_relaxed",
        "M5_pass_negation_flip",
        "M6_nan_fail_open",
    ]
    killed = 0
    for m in mutants:
        if m == "M6_nan_fail_open":
            def nan_fail_open_eval(_modality: str, params: Dict[str, Any]) -> Dict[str, Any]:
                res = orig_verify(
                    device_name="SteerDBS Neuro",
                    segmented_contacts=int(params.get("segmented_contacts", 8)),
                    target_vta_overlap_pct=float(params.get("target_vta_overlap_pct", 82.0)),
                    internal_capsule_spillover_pct=float(params.get("internal_capsule_spillover_pct", 4.5)),
                    therapeutic_window_ma=float(params.get("therapeutic_window_ma", 2.4)),
                    micc_imbalance_pct=float(params.get("micc_imbalance_pct", 0.3)),
                )
                return {"safe": res["passed"], **res}
            try:
                _safety_oracle(nan_fail_open_eval)
            except AssertionError:
                killed += 1
        else:
            mod.verify_directional_dbs_steering = make_mutated_verify(m)
            try:
                _safety_oracle(mod.run_modality_physics)
            except AssertionError:
                killed += 1
            finally:
                mod.verify_directional_dbs_steering = orig_verify

    assert killed == len(mutants), f"Mutation kill score {killed}/{len(mutants)} < 100%"
    return killed, len(mutants)


# =============================================================================
# 4. LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# =============================================================================
def run_load_tests(base_url: str, total_requests: int = 60) -> Dict[str, float]:
    def worker(idx: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        kind = idx % 4
        if kind == 0:
            st, _ = http_json(base_url, "GET", "/api/meta")
        elif kind == 1:
            st, _ = http_json(base_url, "GET", "/api/regulatory/dhf")
        elif kind == 2:
            st, _ = http_json(base_url, "POST", "/api/physics/evaluate", {})
        else:
            st, _ = http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False})
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return st, dt_ms

    wall_t0 = time.perf_counter()
    latencies: List[float] = []
    errors = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(worker, i) for i in range(total_requests)]
        for fut in concurrent.futures.as_completed(futs):
            st, dt_ms = fut.result()
            latencies.append(dt_ms)
            if st != 200:
                errors += 1
    wall_s = max(time.perf_counter() - wall_t0, 1e-6)
    latencies.sort()
    p50 = statistics.median(latencies)
    p95 = latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)]
    rps = total_requests / wall_s
    assert errors == 0, f"Load test had {errors}/{total_requests} errors"
    return {"requests": total_requests, "errors": errors, "p50_ms": p50, "p95_ms": p95, "rps": rps}


# =============================================================================
# 5 & 6. FRONTEND E2E + UX/HCI TESTS (PLAYWRIGHT DESKTOP 1440x900 & MOBILE 390x844)
# =============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    meta_copy_re = re.compile(r"(in plain english|plain-english|zero background|zero-know-how|no jargon|no clich)", re.I)
    summary: Dict[str, Any] = {"viewports": [], "checks_passed": 0}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for vp_name, vp in [("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})]:
                context = browser.new_context(viewport=vp)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                # --- Landing page checks ---
                page.goto(f"{base_url}/", wait_until="networkidle")
                overflow_landing = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_landing <= 2, f"{vp_name} landing overflow: {overflow_landing}px"
                body_text_landing = page.inner_text("body")
                assert not meta_copy_re.search(body_text_landing), f"Residual meta-copy on landing: {meta_copy_re.search(body_text_landing)}"
                assert "8-contact directional lead tip" in body_text_landing
                assert "Hair-thin flexible threads" not in body_text_landing
                summary["checks_passed"] += 4

                # --- Workbench /app checks ---
                page.goto(f"{base_url}/app", wait_until="networkidle")
                overflow_app = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_app <= 2, f"{vp_name} /app overflow: {overflow_app}px"
                body_text_app = page.inner_text("body")
                assert not meta_copy_re.search(body_text_app), f"Residual meta-copy on /app: {meta_copy_re.search(body_text_app)}"
                assert "8-contact directional lead tip" in body_text_app
                assert "Hair-thin flexible threads" not in body_text_app
                summary["checks_passed"] += 4

                # Landmark & heading hierarchy check (<h1> present, no skipped levels)
                headings = page.evaluate("""() => {
                    const main = document.querySelector('main');
                    const hs = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName.slice(1), 10));
                    return { hasMain: Boolean(main), levels: hs };
                }""")
                assert headings["hasMain"], f"{vp_name}: missing <main> landmark"
                assert headings["levels"] and headings["levels"][0] == 1, f"{vp_name}: heading hierarchy must start with h1: {headings['levels']}"
                for prev, curr in zip(headings["levels"], headings["levels"][1:]):
                    assert curr <= prev + 1, f"{vp_name}: skipped heading level {prev} -> {curr} in {headings['levels']}"
                summary["checks_passed"] += 2

                # SVG & section aria-label checks
                a11y_info = page.evaluate("""() => {
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    const missingSvgLabel = svgs.filter(s => !s.getAttribute('aria-label')).length;
                    const btns = Array.from(document.querySelectorAll('.sd-btn, .sd-pin, .sd-chip'));
                    const tooSmall = btns.filter(b => b.getBoundingClientRect().height < 35.5).map(b => ({text: b.textContent.trim(), h: b.getBoundingClientRect().height}));
                    return { svgCount: svgs.length, missingSvgLabel, btnCount: btns.length, tooSmall };
                }""")
                assert a11y_info["svgCount"] >= 4 and a11y_info["missingSvgLabel"] == 0, f"{vp_name}: SVGs missing aria-label: {a11y_info}"
                assert len(a11y_info["tooSmall"]) == 0, f"{vp_name}: buttons < 36px height: {a11y_info['tooSmall']}"
                summary["checks_passed"] += 2

                # Keyboard focusability check
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT", "TEXTAREA"), f"{vp_name}: Tab did not focus interactive element ({focused_tag})"
                summary["checks_passed"] += 1

                # Live backend buttons: Evaluate Parameters (safe) & Test Unsafe Hard-Block
                page.get_by_role("button", name="Evaluate Parameters").click()
                page.wait_for_function("document.getElementById('phys-pill').textContent.includes('SAFE')")
                assert "SAFE" in page.inner_text("#phys-pill")

                page.get_by_role("button", name="Test Unsafe Hard-Block").click()
                page.wait_for_function("document.getElementById('phys-pill').textContent.includes('BLOCKED')")
                assert "BLOCKED" in page.inner_text("#phys-pill")
                assert "conflict" in (page.get_attribute("#phys-card", "class") or "")
                summary["checks_passed"] += 2

                # Live backend buttons: Simulate Clean Epoch, DHF, FDA Q-Sub, Unit Economics
                page.get_by_role("button", name="Simulate Clean Epoch").click()
                page.wait_for_function("document.getElementById('out-pccp').textContent.includes('\"passed\": true')")

                page.get_by_role("button", name="DHF Readiness").click()
                page.wait_for_function("document.getElementById('out-dhf').textContent.includes('overall_readiness_pct')")

                page.get_by_role("button", name="FDA Q-Sub & SAP").click()
                page.wait_for_function("document.getElementById('out-dhf').textContent.includes('study_design')")

                page.get_by_role("button", name="Unit Economics & CPT").click()
                page.wait_for_function("document.getElementById('out-dhf').textContent.includes('unit_economics')")
                summary["checks_passed"] += 4

                # Wave 1 bespoke DBS simulator presets
                page.locator("#sd-ex-fail").click()
                assert "CAPSULE SPILLOVER" in page.inner_text("#sd-pill")
                assert "sd-state--conflict" in (page.get_attribute("#sd-pill", "class") or "")
                page.locator("#sd-ex-safe").click()
                assert "SAFE" in page.inner_text("#sd-pill")
                assert "sd-state--verified" in (page.get_attribute("#sd-pill", "class") or "")
                summary["checks_passed"] += 2

                # Wave 2 4-stage stepper + aria-pressed toggling
                for step_idx in [1, 2, 3, 0]:
                    btn = page.locator(f"#w2-flow [data-w2-step='{step_idx}']")
                    btn.click()
                    assert btn.get_attribute("aria-pressed") == "true"
                summary["checks_passed"] += 1

                # Wave 3 Buyer ROI comparator + slider + aria-pressed toggling
                for cmp_idx in [1, 2, 0]:
                    btn = page.locator(f"#w3-roi [data-w3-cmp='{cmp_idx}']")
                    btn.click()
                    assert btn.get_attribute("aria-pressed") == "true"
                page.locator("#w3-vol").fill("75")
                page.locator("#w3-vol").dispatch_event("input")
                assert "75 patients / yr" in page.inner_text("#w3-vol-lbl")
                summary["checks_passed"] += 2

                # Zero console/page errors
                assert len(console_errors) == 0, f"{vp_name}: console errors: {console_errors}"
                assert len(page_errors) == 0, f"{vp_name}: page errors: {page_errors}"
                summary["checks_passed"] += 1

                summary["viewports"].append({
                    "name": vp_name,
                    "landing_overflow_px": overflow_landing,
                    "app_overflow_px": overflow_app,
                    "svg_count": a11y_info["svgCount"],
                    "btn_count": a11y_info["btnCount"],
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                })
                context.close()
        finally:
            browser.close()

    return summary


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["SF_DATA_DIR"] = tmp
        mod = load_server_module()
        app = mod.build_app()
        httpd = app.build_http_server("127.0.0.1", 0)
        port = httpd.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            # 1. Backend API & Contract Tests
            n_backend = run_backend_contract_tests(base_url)
            print(f"[PASS] 1. Backend API & Contract Tests: {n_backend}/{n_backend} checks passed")

            # 2. Property-Based Fuzzing
            n_fuzz = run_property_fuzz_tests(mod, base_url)
            print(f"[PASS] 2. Property-Based Fuzzing: {n_fuzz}/{n_fuzz} deterministic cases passed (0 fail-open, 0 HTTP 500)")

            # 3. Mutation Testing
            killed, total_mut = run_mutation_tests(mod)
            print(f"[PASS] 3. Mutation Testing: {killed}/{total_mut} mutants killed ({(killed/total_mut)*100:.1f}% kill rate)")

            # 4. Load & Concurrency Testing
            load = run_load_tests(base_url, total_requests=60)
            print(
                f"[PASS] 4. Load & Concurrency: {int(load['requests'])} concurrent reqs, "
                f"errors={int(load['errors'])} (0.0%), p50={load['p50_ms']:.1f}ms, "
                f"p95={load['p95_ms']:.1f}ms, throughput={load['rps']:.1f} req/s"
            )

            # 5 & 6. Playwright E2E + UX/HCI (Desktop 1440x900 + Mobile 390x844)
            pw = run_playwright_e2e_and_hci(base_url)
            print(f"[PASS] 5&6. Playwright E2E + UX/HCI: {pw['checks_passed']} checks passed across desktop & mobile")
            for vp in pw["viewports"]:
                print(
                    f"       - {vp['name']}: landing_overflow={vp['landing_overflow_px']}px, "
                    f"app_overflow={vp['app_overflow_px']}px, svgs={vp['svg_count']}, "
                    f"btns={vp['btn_count']}, console_err={vp['console_errors']}, page_err={vp['page_errors']}"
                )
        finally:
            httpd.shutdown()
            httpd.server_close()
            app.ledger.close()

    print("\n[ALL 6 DIMENSIONS PASSED] steerdbs-neuro full verification suite complete.")


if __name__ == "__main__":
    main()
