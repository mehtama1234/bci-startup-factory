"""Comprehensive 6-Dimension QA, Safety, Load & HCI Test Suite for neuroshield-rns.

Covers:
  1. Backend API & Contract Tests (all GET/POST routes + malformed/boundary error handling)
  2. Property-Based Testing (deterministic seeded fuzzing across 80+ inputs for fail-closed invariants)
  3. Mutation Testing (5 targeted safety-gate/threshold/negation mutants, asserting 100% kill score)
  4. Load & Concurrency Testing (60 concurrent requests, 0% error rate, p50/p95 latency & req/s)
  5. Frontend E2E Testing via Playwright (desktop 1440x900 + mobile 390x844, live backend & Waves 1-3)
  6. UX/HCI & Accessibility Checks (overflow, heading hierarchy, ARIA, tap targets >=36px, focus, zero meta-copy)

Run directly:
    python tests/startups/test_neuroshield-rns_full_suite.py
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
APP_DIR = FACTORY_ROOT / "apps" / "neuroshield-rns"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_regulatory import verify_signed_receipt_zip

# Always bypass local HTTP proxies for loopback traffic
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def load_server_module():
    spec = importlib.util.spec_from_file_location("srv_neuroshield_rns_suite", APP_DIR / "server.py")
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
    url = f"{base_url}{path}"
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
        with _OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers.items())
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), dict(exc.headers.items())


def start_ephemeral_server(mod, data_dir: str):
    os.environ["SF_DATA_DIR"] = data_dir
    app = mod.build_app()
    httpd = app.build_http_server("127.0.0.1", 0)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{port}"
    return app, httpd, thread, base_url


def stop_ephemeral_server(app, httpd, thread) -> None:
    try:
        httpd.shutdown()
        httpd.server_close()
    finally:
        try:
            app.ledger.close()
        except Exception:
            pass
    thread.join(timeout=3.0)


# ============================================================================
# 1. BACKEND API & CONTRACT TESTS
# ============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    # Static HTML pages
    for page, marker in [
        ("/", b"NeuroShield RNS"),
        ("/app", b"NeuroShield RNS"),
        ("/deck", b"NeuroShield RNS"),
        ("/dossier", b"Printable Signed BCI Dossier"),
    ]:
        st, raw, _ = http_req(base_url, "GET", page)
        assert st == 200, f"GET {page} returned {st}"
        assert marker in raw, f"GET {page} missing marker {marker!r}"
        checks += 1

    # Core GET JSON routes
    get_routes = [
        ("/health", "status"),
        ("/api/meta", "slug"),
        ("/api/regulatory/dhf", "overall_readiness_pct"),
        ("/api/regulatory/qsub", "statistical_power"),
        ("/api/benchmarks/run", "longitudinal_icc"),
        ("/api/economics/model", "unit_economics"),
        ("/api/ip/fto", "modality"),
        ("/api/ops/supply-chain", "modality"),
        ("/api/security/524b", "modality"),
        ("/api/org/hiring-plan", "modality"),
        ("/api/hardware/export", "bridge_type"),
        ("/api/ethics/neurorights", "modality"),
        ("/api/hitl", "items"),
        ("/api/audit", "entries"),
        ("/api/audit/verify", "valid"),
        ("/api/metrics", "counters"),
    ]
    for path, key in get_routes:
        st, raw, _ = http_req(base_url, "GET", path)
        assert st == 200, f"GET {path} failed with {st}: {raw[:200]!r}"
        data = json.loads(raw.decode("utf-8"))
        assert key in data, f"GET {path} missing key {key!r}: {list(data.keys())}"
        checks += 1

    # Signed receipt zip & 14-doc dataroom zip
    st, receipt_bytes, _ = http_req(base_url, "GET", "/api/regulatory/receipt.zip")
    assert st == 200
    verified = verify_signed_receipt_zip(receipt_bytes)
    assert verified["valid"] is True, f"Receipt zip invalid: {verified}"
    checks += 1

    st, dr_bytes, _ = http_req(base_url, "GET", "/api/dataroom.zip")
    assert st == 200
    with zipfile.ZipFile(io.BytesIO(dr_bytes)) as zf:
        names = zf.namelist()
        assert len(names) >= 14, f"Dataroom expected >=14 files, got {len(names)}"
    checks += 1

    # POST /api/physics/evaluate — nominal safe
    st, raw, _ = http_req(base_url, "POST", "/api/physics/evaluate", {})
    assert st == 200
    data = json.loads(raw)
    assert data["result"]["safe"] is True, f"Nominal physics should be safe: {data}"
    checks += 1

    # POST /api/physics/evaluate — unsafe hard-block + reasons + HITL enqueue
    unsafe_payload = {
        "detection_latency_ms": 220.0,
        "seizure_sensitivity_pct": 80.0,
        "false_stim_per_day": 6.5,
        "battery_capacity_mah": 600.0,
        "quiescent_current_ua": 45.0,
        "stim_avg_current_ua": 15.0,
    }
    st, raw, _ = http_req(base_url, "POST", "/api/physics/evaluate", unsafe_payload)
    assert st == 200
    bad = json.loads(raw)
    assert bad["result"]["safe"] is False, f"Unsafe payload must fail-closed: {bad}"
    assert bad["result"].get("reasons"), f"Unsafe result must include non-empty reasons: {bad}"
    assert bad["policy_decision"]["allowed"] is False
    checks += 1

    # HITL list & decide + 404 on unknown item
    st, raw, _ = http_req(base_url, "GET", "/api/hitl")
    assert st == 200
    items = json.loads(raw)["items"]
    assert len(items) >= 1, "Unsafe physics block must enqueue HITL item"
    item_id = items[0]["item_id"]

    st, raw, _ = http_req(
        base_url,
        "POST",
        "/api/hitl/decide",
        {"item_id": item_id, "status": "rejected", "note": "Blocked by QA"},
    )
    assert st == 200
    dec = json.loads(raw)
    assert dec["audit_valid"] is True
    checks += 1

    st, _, _ = http_req(base_url, "POST", "/api/hitl/decide", {"item_id": "nonexistent-id-999", "status": "approved"})
    assert st == 404, f"Unknown HITL item should return 404, got {st}"
    checks += 1

    # POST /api/signals/qc, /simulate, /ingest
    st, raw, _ = http_req(base_url, "POST", "/api/signals/qc", {})
    assert st == 200 and json.loads(raw)["qc"]["passed"] is True
    checks += 1

    st, raw, _ = http_req(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False})
    assert st == 200 and json.loads(raw)["qc"]["passed"] is True
    st, raw, _ = http_req(base_url, "POST", "/api/signals/simulate", {"inject_artifact": True})
    assert st == 200 and json.loads(raw)["qc"]["passed"] is False
    checks += 2

    csv_sample = "t,ch1,ch2\n0.000,12.1,-8.4\n0.004,14.2,-7.9\n0.008,11.5,-9.1\n0.012,13.0,-8.2\n"
    st, raw, _ = http_req(base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": 250.0})
    assert st == 200 and "dataset_sha256" in json.loads(raw)
    st, _, _ = http_req(base_url, "POST", "/api/signals/ingest", {"csv_text": ""})
    assert st == 400, f"Empty csv_text must return 400, got {st}"
    checks += 2

    # POST /api/decoders/pccp
    st, raw, _ = http_req(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 1.0, "safety_regressions": 0})
    assert st == 200 and json.loads(raw)["verdict"] == "promote"
    st, raw, _ = http_req(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 4.2, "safety_regressions": 0})
    assert st == 200 and json.loads(raw)["abstain_live_actuation"] is True
    checks += 2

    # POST /api/clinical/simulate-efs & /api/optimizer/run
    st, raw, _ = http_req(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 10, "months": 12, "inject_sae_cluster": False})
    assert st == 200 and "dsmb_halted" in json.loads(raw)
    st, raw, _ = http_req(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 10, "months": 12, "inject_sae_cluster": True})
    assert st == 200 and json.loads(raw)["dsmb_halted"] is True
    st, raw, _ = http_req(base_url, "POST", "/api/optimizer/run", {"rounds": 12})
    assert st == 200 and isinstance(json.loads(raw), dict)
    checks += 3

    # Malformed JSON, non-object JSON, NaN/Inf/bool/type-error handling (MUST NOT return 500 or safe=True)
    st, _, _ = http_req(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"{not valid json")
    assert st == 400, f"Malformed JSON must return 400, got {st}"
    st, _, _ = http_req(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"[1, 2, 3]")
    assert st == 400, f"Array JSON must return 400, got {st}"
    checks += 2

    adversarial_physics = [
        b'{"detection_latency_ms": NaN}',
        b'{"seizure_sensitivity_pct": NaN}',
        b'{"false_stim_per_day": NaN}',
        b'{"battery_capacity_mah": Infinity}',
        b'{"quiescent_current_ua": -Infinity}',
        b'{"detection_latency_ms": true}',
        b'{"seizure_sensitivity_pct": false}',
        b'{"detection_latency_ms": "not-a-number"}',
        b'{"battery_capacity_mah": null}',
        b'{"detection_latency_ms": -5.0}',
        b'{"seizure_sensitivity_pct": 140.0}',
        b'{"false_stim_per_day": -1.0}',
        b'{"quiescent_current_ua": 0.0, "stim_avg_current_ua": 0.0}',
    ]
    for raw_payload in adversarial_physics:
        st, raw, _ = http_req(base_url, "POST", "/api/physics/evaluate", raw_bytes=raw_payload)
        assert st in (200, 400), f"Adversarial physics {raw_payload!r} caused unexpected HTTP {st}: {raw[:200]!r}"
        resp_obj = json.loads(raw.decode("utf-8"))
        res_safe = resp_obj.get("result", {}).get("safe") if isinstance(resp_obj.get("result"), dict) else None
        assert res_safe is not True, f"FAIL-OPEN on {raw_payload!r}: {resp_obj}"
        checks += 1

    # Bad types on other POST endpoints must return 400 (never 500)
    bad_posts = [
        ("/api/signals/qc", {"total_channels": "abc"}),
        ("/api/signals/simulate", {"n_samples": "bad"}),
        ("/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": "NaN"}),
        ("/api/decoders/pccp", {"drift_zscore": "not-float"}),
        ("/api/clinical/simulate-efs", {"n_subjects": "ten"}),
        ("/api/optimizer/run", {"rounds": "many"}),
    ]
    for path, bad_body in bad_posts:
        st, raw, _ = http_req(base_url, "POST", path, bad_body)
        assert st == 400, f"Bad payload on {path} returned {st} instead of 400: {raw[:200]!r}"
        checks += 1

    # 404 on unknown route
    st, _, _ = http_req(base_url, "GET", "/api/does-not-exist")
    assert st == 404
    checks += 1

    return {"passed": True, "checks": checks}


# ============================================================================
# 2. PROPERTY-BASED TESTING (DETERMINISTIC SEEDED FUZZING)
# ============================================================================
def _is_physically_safe_rns(params: Dict[str, Any]) -> bool:
    """Reference oracle for closed_loop_rns safety invariants."""
    keys = [
        "detection_latency_ms",
        "seizure_sensitivity_pct",
        "false_stim_per_day",
        "battery_capacity_mah",
        "quiescent_current_ua",
        "stim_avg_current_ua",
    ]
    vals: Dict[str, float] = {}
    for k in keys:
        v = params[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return False
        fv = float(v)
        if not math.isfinite(fv):
            return False
        vals[k] = fv

    if vals["detection_latency_ms"] <= 0.0 or vals["detection_latency_ms"] > 100.0:
        return False
    if vals["seizure_sensitivity_pct"] < 92.0 or vals["seizure_sensitivity_pct"] > 100.0:
        return False
    if vals["false_stim_per_day"] < 0.0 or vals["false_stim_per_day"] > 2.0:
        return False
    if vals["battery_capacity_mah"] <= 0.0:
        return False
    if vals["quiescent_current_ua"] <= 0.0 or vals["stim_avg_current_ua"] < 0.0:
        return False

    total_ua = max(1.0, vals["quiescent_current_ua"] + vals["stim_avg_current_ua"])
    longevity_years = round(((vals["battery_capacity_mah"] * 1000.0) / total_ua) / (24.0 * 365.25), 2)
    if longevity_years < 8.0:
        return False
    return True


def run_property_based_tests(mod, base_url: str) -> Dict[str, Any]:
    rng = random.Random(20261224)
    total_cases = 80
    safe_count = 0
    unsafe_count = 0

    special_vals: List[Any] = [float("nan"), float("inf"), float("-inf"), True, False, None, "abc", -10.0, 0.0]

    for i in range(total_cases):
        if i < 20:
            # Safe neighborhood around nominal
            params: Dict[str, Any] = {
                "detection_latency_ms": round(rng.uniform(10.0, 99.5), 2),
                "seizure_sensitivity_pct": round(rng.uniform(92.1, 99.9), 2),
                "false_stim_per_day": round(rng.uniform(0.0, 1.95), 2),
                "battery_capacity_mah": round(rng.uniform(1100.0, 2200.0), 1),
                "quiescent_current_ua": round(rng.uniform(4.0, 10.0), 2),
                "stim_avg_current_ua": round(rng.uniform(1.0, 5.0), 2),
            }
        elif i < 55:
            # Wide numeric fuzzing including boundary & negative values
            params = {
                "detection_latency_ms": round(rng.uniform(-50.0, 350.0), 2),
                "seizure_sensitivity_pct": round(rng.uniform(-10.0, 130.0), 2),
                "false_stim_per_day": round(rng.uniform(-5.0, 12.0), 2),
                "battery_capacity_mah": round(rng.uniform(-200.0, 2500.0), 1),
                "quiescent_current_ua": round(rng.uniform(-5.0, 80.0), 2),
                "stim_avg_current_ua": round(rng.uniform(-5.0, 40.0), 2),
            }
        else:
            # Adversarial NaN / Inf / bool / None / string injection
            params = dict(mod.STARTUP_META["default_physics_params"])
            bad_key = rng.choice(list(params.keys()))
            params[bad_key] = rng.choice(special_vals)

        expected_safe = _is_physically_safe_rns(params)

        # Direct Python evaluator check
        direct = mod.run_modality_physics("closed_loop_rns", params)
        assert isinstance(direct, dict) and "safe" in direct
        if not expected_safe:
            assert direct["safe"] is False, f"Case {i}: direct evaluator failed OPEN on {params} -> {direct}"
            unsafe_count += 1
        else:
            assert direct["safe"] is True, f"Case {i}: direct evaluator false-blocked valid safe params {params} -> {direct}"
            safe_count += 1

        # All numeric fields returned by direct evaluator must be finite
        for k, v in direct.items():
            if isinstance(v, float):
                assert math.isfinite(v), f"Case {i}: non-finite float output {k}={v} for {params}"

        # Live HTTP check (0 server 500s, fail-closed invariant)
        st, raw, _ = http_req(base_url, "POST", "/api/physics/evaluate", params)
        assert st in (200, 400), f"Case {i}: HTTP {st} on {params}: {raw[:200]!r}"
        body_obj = json.loads(raw.decode("utf-8"))
        http_safe = body_obj.get("result", {}).get("safe") if isinstance(body_obj.get("result"), dict) else False
        if not expected_safe:
            assert http_safe is not True, f"Case {i}: HTTP endpoint failed OPEN on {params} -> {body_obj}"
        else:
            assert st == 200 and http_safe is True, f"Case {i}: HTTP endpoint rejected valid safe params {params} -> {body_obj}"

    return {"passed": True, "total_cases": total_cases, "safe_cases": safe_count, "unsafe_cases": unsafe_count}


# ============================================================================
# 3. MUTATION TESTING
# ============================================================================
def _safety_gate_oracle(mod) -> None:
    """Test oracle that must pass on the unmutated evaluator and fail on every mutant."""
    nom = dict(mod.STARTUP_META["default_physics_params"])
    assert mod.run_modality_physics("closed_loop_rns", nom)["safe"] is True

    # Latency boundary: 100.0 pass, 120.0 block
    assert mod.run_modality_physics("closed_loop_rns", {**nom, "detection_latency_ms": 120.0})["safe"] is False
    # Sensitivity boundary: 85.0 block
    assert mod.run_modality_physics("closed_loop_rns", {**nom, "seizure_sensitivity_pct": 85.0})["safe"] is False
    # False stim boundary: 3.5 block
    assert mod.run_modality_physics("closed_loop_rns", {**nom, "false_stim_per_day": 3.5})["safe"] is False
    # Battery longevity boundary: low capacity / high drain -> <8 yrs block
    assert mod.run_modality_physics("closed_loop_rns", {**nom, "battery_capacity_mah": 400.0, "quiescent_current_ua": 25.0})["safe"] is False


def run_mutation_tests(mod) -> Dict[str, Any]:
    # Verify baseline oracle passes
    _safety_gate_oracle(mod)

    orig_fn = mod.verify_closed_loop_seizure_rns

    def m1_invert_passed(**kw):
        res = orig_fn(**kw)
        res["passed"] = not res["passed"]
        return res

    def m2_relax_latency(**kw):
        kw_copy = dict(kw)
        if kw_copy.get("detection_latency_ms", 0) <= 250.0:
            kw_copy["detection_latency_ms"] = 60.0
        return orig_fn(**kw_copy)

    def m3_relax_sensitivity(**kw):
        kw_copy = dict(kw)
        if kw_copy.get("seizure_sensitivity_pct", 100.0) >= 70.0:
            kw_copy["seizure_sensitivity_pct"] = 95.0
        return orig_fn(**kw_copy)

    def m4_relax_false_stim(**kw):
        kw_copy = dict(kw)
        if kw_copy.get("false_stim_per_day", 0.0) <= 10.0:
            kw_copy["false_stim_per_day"] = 0.5
        return orig_fn(**kw_copy)

    def m5_disable_battery_gate(**kw):
        kw_copy = dict(kw)
        kw_copy["battery_capacity_mah"] = 5000.0
        return orig_fn(**kw_copy)

    mutants = [
        ("M1_invert_passed_gate", m1_invert_passed),
        ("M2_relax_latency_threshold_250ms", m2_relax_latency),
        ("M3_relax_sensitivity_floor_70pct", m3_relax_sensitivity),
        ("M4_relax_false_stim_cap_10day", m4_relax_false_stim),
        ("M5_disable_battery_longevity_gate", m5_disable_battery_gate),
    ]

    killed = 0
    survived: List[str] = []
    for name, mut_fn in mutants:
        mod.verify_closed_loop_seizure_rns = mut_fn
        try:
            _safety_gate_oracle(mod)
            survived.append(name)
        except AssertionError:
            killed += 1
        finally:
            mod.verify_closed_loop_seizure_rns = orig_fn

    kill_rate_pct = round((killed / len(mutants)) * 100.0, 1)
    assert killed == len(mutants), f"Mutation testing failed: survived={survived}"
    return {
        "passed": True,
        "killed": killed,
        "total": len(mutants),
        "kill_rate_pct": kill_rate_pct,
    }


# ============================================================================
# 4. LOAD & CONCURRENCY TESTING
# ============================================================================
def run_load_tests(base_url: str, n_requests: int = 60, max_workers: int = 16) -> Dict[str, Any]:
    tasks: List[Tuple[str, str, Any]] = []
    for i in range(n_requests):
        m = i % 5
        if m == 0:
            tasks.append(("GET", "/health", None))
        elif m == 1:
            tasks.append(("GET", "/api/meta", None))
        elif m == 2:
            tasks.append(("POST", "/api/physics/evaluate", {}))
        elif m == 3:
            tasks.append(("GET", "/api/regulatory/dhf", None))
        else:
            tasks.append(("POST", "/api/signals/simulate", {"inject_artifact": False}))

    latencies_ms: List[float] = []
    errors: List[str] = []
    t_start = time.perf_counter()

    def worker(task: Tuple[str, str, Any]) -> Tuple[float, str | None]:
        method, path, payload = task
        t0 = time.perf_counter()
        try:
            st, raw, _ = http_req(base_url, method, path, payload, timeout=15.0)
            elapsed = (time.perf_counter() - t0) * 1000.0
            if st != 200:
                return elapsed, f"{method} {path} -> HTTP {st}"
            json.loads(raw.decode("utf-8"))
            return elapsed, None
        except Exception as exc:
            return (time.perf_counter() - t0) * 1000.0, f"{method} {path} -> {exc!r}"

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(worker, t) for t in tasks]
        for fut in as_completed(futures):
            lat, err = fut.result()
            latencies_ms.append(lat)
            if err:
                errors.append(err)

    total_s = max(0.001, time.perf_counter() - t_start)
    latencies_ms.sort()
    p50 = round(statistics.median(latencies_ms), 2)
    p95_idx = min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)
    p95 = round(latencies_ms[p95_idx], 2)
    rps = round(n_requests / total_s, 1)

    assert len(errors) == 0, f"Load test had {len(errors)}/{n_requests} errors: {errors[:5]}"
    return {
        "passed": True,
        "requests": n_requests,
        "errors": len(errors),
        "p50_ms": p50,
        "p95_ms": p95,
        "req_per_sec": rps,
    }


# ============================================================================
# 5 & 6. FRONTEND E2E + UX/HCI PLAYWRIGHT TESTS (DESKTOP 1440 + MOBILE 390)
# ============================================================================
FORBIDDEN_META_COPY = [
    "in plain english",
    "plain-english",
    "zero background",
    "zero-know-how",
    "no jargon",
    "cliches",
]


def _audit_page_hci(page, label: str, viewport_name: str) -> Dict[str, Any]:
    # Overflow check
    dims = page.evaluate(
        "() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })"
    )
    assert dims["sw"] <= dims["iw"] + 2, (
        f"[{label} @ {viewport_name}] Horizontal overflow: scrollWidth={dims['sw']} > innerWidth={dims['iw']}"
    )

    # Residual meta-copy check
    body_text = page.evaluate("() => (document.body.innerText || '').toLowerCase()")
    for phrase in FORBIDDEN_META_COPY:
        assert phrase not in body_text, f"[{label} @ {viewport_name}] Forbidden meta-copy found: {phrase!r}"

    # Landmark & heading hierarchy check
    a11y = page.evaluate(
        """() => {
            const hasMain = !!document.querySelector('main');
            const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName.slice(1), 10));
            let skipped = [];
            for (let i = 1; i < headings.length; i++) {
                if (headings[i] > headings[i - 1] + 1) {
                    skipped.push([headings[i - 1], headings[i]]);
                }
            }
            const svgs = Array.from(document.querySelectorAll('svg'));
            const unlabeledSvgs = svgs.filter(s => !s.getAttribute('aria-label') && !s.getAttribute('aria-hidden')).length;
            const navs = Array.from(document.querySelectorAll('nav'));
            const unlabeledNavs = navs.filter(n => !n.getAttribute('aria-label') && !n.getAttribute('aria-labelledby')).length;
            const buttons = Array.from(document.querySelectorAll('.sd-btn, .sd-pin, .sd-chip'));
            const smallButtons = buttons
                .map(b => ({ text: (b.innerText || '').trim().slice(0, 30), h: Math.round(b.getBoundingClientRect().height) }))
                .filter(x => x.h > 0 && x.h < 36);
            return {
                hasMain,
                h1Count: headings.filter(x => x === 1).length,
                headings,
                skipped,
                svgCount: svgs.length,
                unlabeledSvgs,
                unlabeledNavs,
                buttonCount: buttons.length,
                smallButtons,
            };
        }"""
    )
    assert a11y["hasMain"], f"[{label} @ {viewport_name}] Missing <main> landmark"
    assert a11y["h1Count"] >= 1, f"[{label} @ {viewport_name}] Missing <h1> heading (headings={a11y['headings']})"
    assert not a11y["skipped"], f"[{label} @ {viewport_name}] Skipped heading levels: {a11y['skipped']}"
    assert a11y["unlabeledSvgs"] == 0, f"[{label} @ {viewport_name}] {a11y['unlabeledSvgs']} SVGs missing aria-label"
    assert a11y["unlabeledNavs"] == 0, f"[{label} @ {viewport_name}] {a11y['unlabeledNavs']} <nav> missing aria-label"
    assert not a11y["smallButtons"], f"[{label} @ {viewport_name}] Tap targets < 36px: {a11y['smallButtons']}"

    # Keyboard focusability check
    page.keyboard.press("Tab")
    focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
    assert focused_tag in ("A", "BUTTON", "INPUT", "TEXTAREA", "SUMMARY"), (
        f"[{label} @ {viewport_name}] Tab did not focus interactive element, got {focused_tag!r}"
    )

    return {
        "overflow_px": max(0, dims["sw"] - dims["iw"]),
        "h1_count": a11y["h1Count"],
        "svg_count": a11y["svgCount"],
        "buttons_checked": a11y["buttonCount"],
    }


def run_playwright_e2e_hci_tests(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    summary: Dict[str, Any] = {"viewports": {}}
    viewports = [
        ("desktop_1440x900", {"width": 1440, "height": 900}),
        ("mobile_390x844", {"width": 390, "height": 844}),
    ]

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

                # 1. Landing page audit
                page.goto(f"{base_url}/", wait_until="networkidle")
                landing_hci = _audit_page_hci(page, "landing", vp_name)

                # 2. App Workbench audit
                page.goto(f"{base_url}/app", wait_until="networkidle")
                app_hci = _audit_page_hci(page, "app", vp_name)

                # 3. Interactive live backend buttons
                page.get_by_role("button", name="Evaluate Parameters").click()
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('SAFE')")
                assert '"safe": true' in page.locator("#out-physics").inner_text()

                page.get_by_role("button", name="Test Unsafe Hard-Block").click()
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('BLOCKED')")
                assert '"safe": false' in page.locator("#out-physics").inner_text()

                page.get_by_role("button", name="Simulate Clean Epoch").click()
                page.wait_for_function("() => document.getElementById('out-pccp').textContent.includes('snr_db')")

                page.get_by_role("button", name="DHF Readiness").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('overall_readiness_pct')")

                page.get_by_role("button", name="FDA Q-Sub & SAP").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('statistical_power')")

                page.get_by_role("button", name="Unit Economics & CPT").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('unit_economics')")

                # 4. Cutaway interactive pin & failure toggle
                pin2 = page.locator("[data-sd-cutaway] [data-sd-pin='2']")
                pin2.click()
                assert pin2.get_attribute("aria-pressed") == "true"
                page.locator("[data-sd-cutaway] [data-sd-test-failure]").click()
                assert "CONFLICT" in page.locator("[data-sd-cutaway-badge]").inner_text()
                page.locator("[data-sd-cutaway] [data-sd-reset-safe]").click()
                assert "SAFE" in page.locator("[data-sd-cutaway-badge]").inner_text()

                # 5. Wave 1 bespoke 3T MRI simulator presets
                page.locator("#ns-ex-fail").click()
                assert "OVERHEAT" in page.locator("#ns-pill").inner_text()
                page.locator("#ns-ex-safe").click()
                assert "3T MRI SAFE" in page.locator("#ns-pill").inner_text()

                # 6. Wave 2 4-stage stepper
                for idx in range(4):
                    btn = page.locator(f"#w2-flow [data-w2-step='{idx}']")
                    btn.click()
                    assert btn.get_attribute("aria-pressed") == "true"
                assert "Post-Scan" in page.locator("#w2-title").inner_text()

                # 7. Wave 3 Buyer ROI comparator & volume slider
                for idx in range(3):
                    btn = page.locator(f"#w3-roi [data-w3-cmp='{idx}']")
                    btn.click()
                    assert btn.get_attribute("aria-pressed") == "true"
                page.locator("#w3-vol").fill("40")
                page.locator("#w3-vol").dispatch_event("input")
                assert "40 cases / yr" in page.locator("#w3-vol-lbl").inner_text()
                assert "1,080K" in page.locator("#w3-kicker").inner_text()

                assert not console_errors, f"[{vp_name}] Console errors: {console_errors}"
                assert not page_errors, f"[{vp_name}] Page errors: {page_errors}"

                summary["viewports"][vp_name] = {
                    "landing": landing_hci,
                    "app": app_hci,
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                }
                context.close()
        finally:
            browser.close()

    summary["passed"] = True
    return summary


def main() -> None:
    mod = load_server_module()
    with tempfile.TemporaryDirectory() as tmp:
        app, httpd, thread, base_url = start_ephemeral_server(mod, tmp)
        try:
            print("=== [1/6] Backend API & Contract Tests ===")
            r1 = run_backend_contract_tests(base_url)
            print(f"[PASS] Backend API & Contract: {r1['checks']} assertions passed.")

            print("=== [2/6] Property-Based Fuzzing ===")
            r2 = run_property_based_tests(mod, base_url)
            print(f"[PASS] Property-Based: {r2['total_cases']} cases ({r2['safe_cases']} safe, {r2['unsafe_cases']} unsafe, 0 fail-open, 0 500s).")

            print("=== [3/6] Mutation Testing ===")
            r3 = run_mutation_tests(mod)
            print(f"[PASS] Mutation Testing: {r3['killed']}/{r3['total']} killed ({r3['kill_rate_pct']}% kill score).")

            print("=== [4/6] Load & Concurrency Testing ===")
            r4 = run_load_tests(base_url, n_requests=60, max_workers=16)
            print(f"[PASS] Load Test: {r4['requests']} concurrent reqs, {r4['errors']} errors, p50={r4['p50_ms']}ms, p95={r4['p95_ms']}ms, {r4['req_per_sec']} req/s.")

            print("=== [5-6/6] Playwright E2E + UX/HCI (Desktop 1440px + Mobile 390px) ===")
            r5 = run_playwright_e2e_hci_tests(base_url)
            print(f"[PASS] Playwright E2E + UX/HCI: {json.dumps(r5['viewports'])}")
        finally:
            stop_ephemeral_server(app, httpd, thread)

    print("\n[ALL 6 DIMENSIONS PASSED] neuroshield-rns full suite exited 0.")


if __name__ == "__main__":
    main()
