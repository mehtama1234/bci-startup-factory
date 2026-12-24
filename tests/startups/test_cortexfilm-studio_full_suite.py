"""Comprehensive 6-Dimension QA, Security, Property, Mutation, Load & Playwright HCI Suite
for CortexFilm Studio (`apps/cortexfilm-studio`).

Run directly:
    python tests/startups/test_cortexfilm-studio_full_suite.py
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
from typing import Any, Callable, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
APP_DIR = FACTORY_ROOT / "apps" / "cortexfilm-studio"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_physics.ecog_surface import ECoGSurfaceResult
from packages.bci_regulatory import verify_signed_receipt_zip

# Loopback opener bypassing any local HTTP proxy
NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_req(
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    raw_bytes: bytes | None = None,
    content_type: str = "application/json",
    timeout: float = 15.0,
) -> Tuple[int, bytes, Dict[str, str]]:
    data: bytes | None = None
    headers: Dict[str, str] = {}
    if raw_bytes is not None:
        data = raw_bytes
        headers["Content-Type"] = content_type
    elif payload is not None:
        data = json.dumps(payload, allow_nan=True).encode("utf-8")
        headers["Content-Type"] = content_type
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=headers, method=method)
    try:
        with NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers.items())
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), dict(exc.headers.items())


def load_server_module():
    spec = importlib.util.spec_from_file_location("cortexfilm_studio_srv_suite", APP_DIR / "server.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class EphemeralStartupServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._prev_data_dir = os.environ.get("SF_DATA_DIR")
        os.environ["SF_DATA_DIR"] = self._tmp.name
        self.mod = load_server_module()
        import http.server
        http.server.ThreadingHTTPServer.request_queue_size = 64
        self.app = self.mod.build_app()
        self.httpd = self.app.build_http_server("127.0.0.1", 0)
        self.port = self.httpd.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def __enter__(self) -> "EphemeralStartupServer":
        self._thread.start()
        return self

    def __exit__(self, *_exc: Any) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        self._thread.join(timeout=5.0)
        try:
            self.app.ledger.close()
        except Exception:
            pass
        if self._prev_data_dir is None:
            os.environ.pop("SF_DATA_DIR", None)
        else:
            os.environ["SF_DATA_DIR"] = self._prev_data_dir
        self._tmp.cleanup()


# ============================================================================
# 1. BACKEND API & CONTRACT TESTS
# ============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    # Static HTML pages
    for path, marker in [
        ("/", b"CortexFilm Studio"),
        ("/app", b"CortexFilm Studio"),
        ("/deck", b"CortexFilm Studio"),
        ("/dossier", b"Printable Signed BCI Dossier"),
    ]:
        st, body, _ = http_req(base_url, "GET", path)
        assert st == 200 and marker in body, f"GET {path} failed: {st}"
        checks += 1

    # Health & Meta
    st, body, _ = http_req(base_url, "GET", "/health")
    assert st == 200 and json.loads(body)["status"] == "ok"
    checks += 1

    st, body, _ = http_req(base_url, "GET", "/api/meta")
    meta = json.loads(body)
    assert st == 200 and meta["slug"] == "cortexfilm-studio" and meta["modality"] == "ecog"
    checks += 1

    # All GET API endpoints
    get_endpoints = [
        ("/api/regulatory/dhf", "overall_readiness_pct"),
        ("/api/regulatory/qsub", "statistical_power"),
        ("/api/benchmarks/run", "longitudinal_icc"),
        ("/api/economics/model", "unit_economics"),
        ("/api/ip/fto", None),
        ("/api/ops/supply-chain", None),
        ("/api/security/524b", None),
        ("/api/org/hiring-plan", None),
        ("/api/hardware/export", None),
        ("/api/ethics/neurorights", None),
        ("/api/hitl", "items"),
    ]
    for path, required_key in get_endpoints:
        st, body, _ = http_req(base_url, "GET", path)
        assert st == 200, f"GET {path} returned {st}: {body[:200]!r}"
        parsed = json.loads(body)
        assert isinstance(parsed, dict), f"GET {path} did not return JSON object"
        if required_key:
            assert required_key in parsed, f"GET {path} missing {required_key}"
        checks += 1

    # Signed receipt ZIP & 14-doc dataroom ZIP
    st, receipt_bytes, _ = http_req(base_url, "GET", "/api/regulatory/receipt.zip")
    assert st == 200
    verified = verify_signed_receipt_zip(receipt_bytes)
    assert verified["valid"] is True, f"Signed receipt failed verification: {verified}"
    checks += 1

    st, dataroom_bytes, _ = http_req(base_url, "GET", "/api/dataroom.zip")
    assert st == 200
    with zipfile.ZipFile(io.BytesIO(dataroom_bytes), "r") as zf:
        names = zf.namelist()
        assert len(names) >= 14, f"Expected >= 14 dataroom entries, got {len(names)}"
    checks += 1

    # POST /api/physics/evaluate (nominal safe + unsafe hard-block)
    st, body, _ = http_req(base_url, "POST", "/api/physics/evaluate", {})
    ok = json.loads(body)
    assert st == 200 and ok["result"]["safe"] is True
    checks += 1

    st, body, _ = http_req(
        base_url,
        "POST",
        "/api/physics/evaluate",
        {"film_thickness_um": 65.0, "electrode_diameter_um": 50.0, "site_pitch_um": 2500.0},
    )
    bad = json.loads(body)
    assert st == 200 and bad["result"]["safe"] is False and len(bad["result"]["reasons"]) >= 2
    checks += 1

    # HITL queue + decide (valid + nonexistent 404)
    st, body, _ = http_req(base_url, "GET", "/api/hitl")
    items = json.loads(body)["items"]
    assert st == 200 and len(items) >= 1
    first_id = items[0]["item_id"]
    st, body, _ = http_req(
        base_url,
        "POST",
        "/api/hitl/decide",
        {"item_id": first_id, "status": "rejected", "note": "QA contract test rejection"},
    )
    assert st == 200 and json.loads(body)["audit_valid"] is True
    checks += 1

    st, body, _ = http_req(
        base_url,
        "POST",
        "/api/hitl/decide",
        {"item_id": "nonexistent-item-999", "status": "approved"},
    )
    assert st == 404, f"Expected 404 for unknown HITL item, got {st}"
    checks += 1

    # POST /api/signals/qc, /api/signals/simulate, /api/signals/ingest
    st, body, _ = http_req(base_url, "POST", "/api/signals/qc", {})
    qc = json.loads(body)
    assert st == 200 and qc["qc"]["passed"] is True and qc["latency"]["within_budget"] is True
    checks += 1

    st, body, _ = http_req(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False, "n_samples": 120})
    sim_ok = json.loads(body)
    assert st == 200 and sim_ok["qc"]["passed"] is True and len(sim_ok["samples"]) == 120
    checks += 1

    st, body, _ = http_req(base_url, "POST", "/api/signals/simulate", {"inject_artifact": True, "n_samples": 120})
    sim_bad = json.loads(body)
    assert st == 200 and sim_bad["qc"]["passed"] is False
    checks += 1

    csv_sample = "t,ch1,ch2\n0.000,12.1,-8.4\n0.004,13.5,-7.9\n0.008,11.2,-9.1\n0.012,14.0,-6.5\n"
    st, body, _ = http_req(
        base_url,
        "POST",
        "/api/signals/ingest",
        {"csv_text": csv_sample, "sampling_rate_hz": 250.0, "source_name": "qa_ecog.csv"},
    )
    assert st == 200 and "dataset_sha256" in json.loads(body)
    checks += 1

    st, body, _ = http_req(base_url, "POST", "/api/signals/ingest", {"csv_text": ""})
    assert st == 400
    checks += 1

    # POST /api/decoders/pccp (promote vs abstain)
    st, body, _ = http_req(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 1.0, "safety_regressions": 0})
    assert st == 200 and json.loads(body)["verdict"] == "promote"
    checks += 1

    st, body, _ = http_req(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 4.2, "safety_regressions": 0})
    assert st == 200 and json.loads(body)["abstain_live_actuation"] is True
    checks += 1

    # POST /api/clinical/simulate-efs (clean vs SAE halt)
    st, body, _ = http_req(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 10, "months": 12})
    assert st == 200 and "dsmb_halted" in json.loads(body)
    checks += 1

    st, body, _ = http_req(
        base_url,
        "POST",
        "/api/clinical/simulate-efs",
        {"n_subjects": 10, "months": 12, "inject_sae_cluster": True},
    )
    assert st == 200 and json.loads(body)["dsmb_halted"] is True
    checks += 1

    # POST /api/optimizer/run
    st, body, _ = http_req(base_url, "POST", "/api/optimizer/run", {"rounds": 16})
    assert st == 200 and isinstance(json.loads(body), dict)
    checks += 1

    # Malformed JSON & boundary error handling (MUST return 400, NEVER 500)
    malformed_cases = [
        ("POST", "/api/physics/evaluate", b"{not valid json"),
        ("POST", "/api/physics/evaluate", b"[1, 2, 3]"),
        ("POST", "/api/physics/evaluate", json.dumps({"film_thickness_um": -5.0}).encode()),
        ("POST", "/api/physics/evaluate", json.dumps({"electrode_diameter_um": 0.0}).encode()),
        ("POST", "/api/physics/evaluate", json.dumps({"site_pitch_um": "not-a-number"}).encode()),
        ("POST", "/api/physics/evaluate", b'{"film_thickness_um": NaN}'),
        ("POST", "/api/physics/evaluate", b'{"film_thickness_um": Infinity}'),
        ("POST", "/api/signals/qc", json.dumps({"total_channels": "bad"}).encode()),
        ("POST", "/api/signals/simulate", json.dumps({"n_samples": "bad"}).encode()),
        ("POST", "/api/decoders/pccp", json.dumps({"drift_zscore": "bad"}).encode()),
        ("POST", "/api/clinical/simulate-efs", json.dumps({"n_subjects": "bad"}).encode()),
        ("POST", "/api/optimizer/run", json.dumps({"rounds": "bad"}).encode()),
    ]
    for method, path, raw in malformed_cases:
        st, body, _ = http_req(base_url, method, path, raw_bytes=raw)
        assert st == 400, f"Malformed/boundary case {method} {path} ({raw!r}) expected 400, got {st}: {body[:200]!r}"
        checks += 1

    return {"checks_passed": checks}


# ============================================================================
# 2. PROPERTY-BASED TESTING (DETERMINISTIC SEEDED FUZZING)
# ============================================================================
def run_property_based_tests(base_url: str, n_cases: int = 80) -> Dict[str, Any]:
    rng = random.Random(20261224)
    safe_count = 0
    unsafe_count = 0
    rejected_count = 0

    # Deterministic edge & randomized fuzz cases
    cases: List[Dict[str, Any]] = [
        # Exact boundary cases
        {"film_thickness_um": 25.0, "electrode_diameter_um": 50.0, "site_pitch_um": 1000.0},
        {"film_thickness_um": 25.01, "electrode_diameter_um": 50.0, "site_pitch_um": 1000.0},
        {"film_thickness_um": 12.0, "electrode_diameter_um": 50.0, "site_pitch_um": 1000.01},
        {"film_thickness_um": 12.0, "electrode_diameter_um": 19.0, "site_pitch_um": 400.0},  # impedance > 150
        {"film_thickness_um": 12.0, "electrode_diameter_um": 20.0, "site_pitch_um": 400.0},  # impedance ~143.2 <= 150
        # Invalid non-positive / non-finite cases
        {"film_thickness_um": 0.0, "electrode_diameter_um": 50.0, "site_pitch_um": 400.0},
        {"film_thickness_um": -10.0, "electrode_diameter_um": 50.0, "site_pitch_um": 400.0},
        {"film_thickness_um": float("nan"), "electrode_diameter_um": 50.0, "site_pitch_um": 400.0},
        {"film_thickness_um": float("inf"), "electrode_diameter_um": 50.0, "site_pitch_um": 400.0},
    ]

    while len(cases) < n_cases:
        mode = rng.choice(["safe_zone", "unsafe_zone", "wild"])
        if mode == "safe_zone":
            t = rng.uniform(1.0, 25.0)
            d = rng.uniform(21.0, 200.0)
            p = rng.uniform(50.0, 1000.0)
        elif mode == "unsafe_zone":
            t = rng.uniform(25.5, 120.0) if rng.random() < 0.5 else rng.uniform(2.0, 24.0)
            d = rng.uniform(2.0, 19.0) if rng.random() < 0.5 else rng.uniform(25.0, 100.0)
            p = rng.uniform(1005.0, 4000.0) if rng.random() < 0.5 else rng.uniform(100.0, 950.0)
        else:
            t = rng.uniform(-5.0, 80.0)
            d = rng.uniform(-5.0, 120.0)
            p = rng.uniform(-50.0, 3000.0)
        cases.append({"film_thickness_um": t, "electrode_diameter_um": d, "site_pitch_um": p})

    for idx, params in enumerate(cases):
        st, body, _ = http_req(base_url, "POST", "/api/physics/evaluate", params)
        assert st != 500, f"Property case #{idx} caused HTTP 500: {params} -> {body[:200]!r}"

        t, d, p = params["film_thickness_um"], params["electrode_diameter_um"], params["site_pitch_um"]
        all_valid = all(math.isfinite(v) and v > 0 for v in (t, d, p))
        if not all_valid:
            assert st == 400, f"Invalid case #{idx} ({params}) must return 400, got {st}"
            data = json.loads(body)
            assert data.get("result", {}).get("safe") is not True
            rejected_count += 1
            continue

        assert st == 200, f"Valid case #{idx} ({params}) expected 200, got {st}"
        data = json.loads(body)
        res = data["result"]

        # Finite & bounded output invariant
        for k in ("film_thickness_um", "electrode_diameter_um", "site_pitch_um", "bending_stiffness_pa_m3", "estimated_impedance_kohm"):
            val = res[k]
            assert isinstance(val, (int, float)) and math.isfinite(val) and val >= 0.0, f"Non-finite/negative {k}={val}"

        # Exact biophysical safety-gate invariant
        area_um2 = math.pi * ((d / 2.0) ** 2)
        est_imp = 45000.0 / max(area_um2, 1.0)
        expected_safe = (t <= 25.0) and (est_imp <= 150.0) and (p <= 1000.0)

        if not expected_safe:
            assert res["safe"] is False, f"SAFETY VIOLATION on case #{idx}: {params} returned safe=True!"
            assert len(res["reasons"]) >= 1, f"Unsafe case #{idx} missing reasons"
            assert data["policy_decision"]["allowed"] is False, f"PolicyGate failed to block unsafe case #{idx}"
            unsafe_count += 1
        else:
            assert res["safe"] is True, f"Expected safe=True on case #{idx}: {params}, got {res}"
            assert data["policy_decision"]["allowed"] is True
            safe_count += 1

    return {
        "total_cases": len(cases),
        "safe_cases": safe_count,
        "unsafe_blocked_cases": unsafe_count,
        "invalid_rejected_cases": rejected_count,
        "server_500s": 0,
    }


# ============================================================================
# 3. MUTATION TESTING (SAFETY-GATE MUTANT KILL RATE)
# ============================================================================
def _safety_gate_oracle(eval_fn: Callable[..., ECoGSurfaceResult]) -> None:
    """Assert core biophysical safety invariants against an evaluator function."""
    # 1. Nominal safe must pass
    nom = eval_fn(film_thickness_um=12.0, electrode_diameter_um=50.0, site_pitch_um=400.0)
    assert nom.safe is True, "Nominal safe array must pass"

    # 2. Film thickness > 25 um must fail
    thick = eval_fn(film_thickness_um=32.0, electrode_diameter_um=50.0, site_pitch_um=400.0)
    assert thick.safe is False, "Film thickness 32 um (> 25 um) must be blocked"

    # 3. High impedance (> 150 kOhm, e.g. d=15 um -> ~254.6 kOhm) must fail
    hi_imp = eval_fn(film_thickness_um=12.0, electrode_diameter_um=15.0, site_pitch_um=400.0)
    assert hi_imp.safe is False, "Impedance > 150 kOhm must be blocked"

    # 4. Coarse pitch (> 1000 um) must fail Nyquist gate
    coarse = eval_fn(film_thickness_um=12.0, electrode_diameter_um=50.0, site_pitch_um=1400.0)
    assert coarse.safe is False, "Pitch 1400 um (> 1000 um) must be blocked"


def run_mutation_tests(srv_mod: Any) -> Dict[str, Any]:
    orig_fn = srv_mod.evaluate_ecog_surface_array

    # Sanity: unmutated evaluator MUST pass oracle
    _safety_gate_oracle(orig_fn)

    def make_mutant(
        thickness_limit: float = 25.0,
        impedance_limit: float = 150.0,
        pitch_limit: float = 1000.0,
        invert_safe: bool = False,
        always_safe: bool = False,
    ) -> Callable[..., ECoGSurfaceResult]:
        def _mutated(
            film_thickness_um: float = 12.0,
            electrode_diameter_um: float = 50.0,
            site_pitch_um: float = 400.0,
            youngs_modulus_gpa: float = 2.8,
        ) -> ECoGSurfaceResult:
            h_m = film_thickness_um * 1e-6
            stiffness = ((youngs_modulus_gpa * 1e9) * (h_m ** 3)) / (12.0 * (1.0 - 0.34 ** 2))
            area_um2 = math.pi * ((electrode_diameter_um / 2.0) ** 2)
            est_impedance_kohm = 45000.0 / max(area_um2, 1.0)
            nyquist_ok = site_pitch_um <= pitch_limit
            reasons: list[str] = []
            if film_thickness_um > thickness_limit:
                reasons.append("thickness limit")
            if est_impedance_kohm > impedance_limit:
                reasons.append("impedance limit")
            if not nyquist_ok:
                reasons.append("nyquist limit")
            safe = True if always_safe else ((len(reasons) > 0) if invert_safe else (len(reasons) == 0))
            return ECoGSurfaceResult(
                safe=safe,
                evidence_tier="mutant",
                film_thickness_um=round(film_thickness_um, 2),
                electrode_diameter_um=round(electrode_diameter_um, 1),
                site_pitch_um=round(site_pitch_um, 1),
                bending_stiffness_pa_m3=round(stiffness, 12),
                estimated_impedance_kohm=round(est_impedance_kohm, 2),
                high_gamma_nyquist_ok=nyquist_ok,
                reasons=reasons,
            )

        return _mutated

    mutants = [
        ("M1_thickness_threshold_relaxed_50um", make_mutant(thickness_limit=50.0)),
        ("M2_impedance_threshold_relaxed_300kohm", make_mutant(impedance_limit=300.0)),
        ("M3_nyquist_pitch_relaxed_2000um", make_mutant(pitch_limit=2000.0)),
        ("M4_safe_predicate_negated", make_mutant(invert_safe=True)),
        ("M5_safe_hardcoded_true", make_mutant(always_safe=True)),
    ]

    killed = 0
    survived: list[str] = []
    try:
        for name, mutant_fn in mutants:
            srv_mod.evaluate_ecog_surface_array = mutant_fn
            try:
                _safety_gate_oracle(srv_mod.evaluate_ecog_surface_array)
                survived.append(name)
            except AssertionError:
                killed += 1
    finally:
        srv_mod.evaluate_ecog_surface_array = orig_fn

    kill_rate = (killed / len(mutants)) * 100.0
    assert killed == len(mutants), f"Mutation testing failed! Survived mutants: {survived}"
    return {"mutants_total": len(mutants), "mutants_killed": killed, "kill_rate_pct": kill_rate}


# ============================================================================
# 4. LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# ============================================================================
def run_load_tests(base_url: str, total_requests: int = 60, workers: int = 12) -> Dict[str, Any]:
    workload: List[Tuple[str, str, Any]] = [
        ("GET", "/api/meta", None),
        ("POST", "/api/physics/evaluate", {"film_thickness_um": 12.0, "electrode_diameter_um": 50.0, "site_pitch_um": 400.0}),
        ("POST", "/api/signals/simulate", {"inject_artifact": False, "n_samples": 120}),
        ("GET", "/api/regulatory/dhf", None),
        ("GET", "/api/benchmarks/run", None),
        ("GET", "/api/economics/model", None),
    ]

    def _one(idx: int) -> Tuple[int, float]:
        method, path, payload = workload[idx % len(workload)]
        t0 = time.perf_counter()
        st, _body, _ = http_req(base_url, method, path, payload)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return st, dt_ms

    t_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(_one, range(total_requests)))
    wall_s = max(time.perf_counter() - t_start, 1e-6)

    errors = [st for st, _ in results if st != 200]
    latencies = sorted(dt for _, dt in results)
    p50 = statistics.median(latencies)
    p95 = latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)]
    rps = total_requests / wall_s

    assert len(errors) == 0, f"Load test encountered {len(errors)} non-200 errors: {errors[:10]}"
    return {
        "total_requests": total_requests,
        "workers": workers,
        "error_rate_pct": 0.0,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(rps, 2),
    }


# ============================================================================
# 5 & 6. FRONTEND E2E + UX/HCI ACCESSIBILITY TESTS (PLAYWRIGHT DESKTOP + MOBILE)
# ============================================================================
def run_playwright_hci_tests(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [
        ("desktop", {"width": 1440, "height": 900}),
        ("mobile", {"width": 390, "height": 844}),
    ]
    report: Dict[str, Any] = {}

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            for vp_name, vp_size in viewports:
                context = browser.new_context(viewport=vp_size)
                page = context.new_page()
                console_errors: list[str] = []
                page_errors: list[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                # --- Check Landing Page (/) ---
                page.goto(f"{base_url}/", wait_until="networkidle")
                landing_overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert landing_overflow <= 2, f"[{vp_name}] Landing horizontal overflow: {landing_overflow}px"

                landing_text_lc = page.evaluate("document.body.innerText.toLowerCase()")
                for banned in ("in plain english", "plain-english", "zero background", "zero-know-how", "no jargon"):
                    assert banned not in landing_text_lc, f"[{vp_name}] Meta-copy found on landing page: {banned!r}"

                assert page.locator("main").count() == 1, f"[{vp_name}] Landing missing <main>"
                assert page.locator("h1").count() == 1, f"[{vp_name}] Landing must have exactly 1 <h1>"

                # --- Check Live Workbench (/app) ---
                page.goto(f"{base_url}/app", wait_until="networkidle")
                app_overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert app_overflow <= 2, f"[{vp_name}] Workbench horizontal overflow: {app_overflow}px"

                app_text_lc = page.evaluate("document.body.innerText.toLowerCase()")
                for banned in ("in plain english", "plain-english", "zero background", "zero-know-how", "no jargon"):
                    assert banned not in app_text_lc, f"[{vp_name}] Meta-copy found on workbench: {banned!r}"

                # Landmark & Heading Hierarchy check
                assert page.locator("main").count() == 1, f"[{vp_name}] Workbench missing <main>"
                h_levels = page.evaluate(
                    "Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(e => Number(e.tagName[1]))"
                )
                assert 1 in h_levels, f"[{vp_name}] Workbench missing <h1> heading (found {h_levels})"
                for prev, curr in zip(h_levels, h_levels[1:]):
                    assert curr <= prev + 1, f"[{vp_name}] Skipped heading level in workbench: h{prev} -> h{curr} ({h_levels})"

                # SVG aria-label check
                unlabeled_svgs = page.evaluate(
                    "Array.from(document.querySelectorAll('svg')).filter(s => !s.getAttribute('aria-label')).length"
                )
                assert unlabeled_svgs == 0, f"[{vp_name}] Found {unlabeled_svgs} SVGs missing aria-label"

                # Minimum tap-target height (>= 36px) on visible primary buttons
                small_buttons = page.evaluate(
                    """() => Array.from(document.querySelectorAll('.sd-btn, .sd-pin, .sd-chip'))
                        .filter(el => el.offsetParent !== null)
                        .map(el => ({ text: el.textContent.trim().slice(0, 32), h: Math.round(el.getBoundingClientRect().height) }))
                        .filter(b => b.h < 36)"""
                )
                assert len(small_buttons) == 0, f"[{vp_name}] Buttons below 36px tap height: {small_buttons}"

                # Keyboard focusability check
                page.keyboard.press("Tab")
                active_tag = page.evaluate("document.activeElement ? document.activeElement.tagName : ''")
                assert active_tag in ("A", "BUTTON", "INPUT", "TEXTAREA", "SUMMARY"), f"[{vp_name}] Tab focus failed: {active_tag}"

                # Interactive live backend buttons
                page.get_by_role("button", name="Evaluate Parameters").click()
                page.wait_for_function("document.getElementById('phys-pill').textContent.includes('SAFE')")
                assert '"safe": true' in page.locator("#out-physics").inner_text()

                page.get_by_role("button", name="Test Unsafe Hard-Block").click()
                page.wait_for_function("document.getElementById('phys-pill').textContent.includes('BLOCKED')")
                page.wait_for_function("document.getElementById('hitl-list').innerText.includes('Physics Safety Block')")

                page.get_by_role("button", name="Simulate Clean Epoch").click()
                page.wait_for_function("document.getElementById('out-pccp').innerText.includes('\"passed\": true')")

                page.get_by_role("button", name="DHF Readiness").click()
                page.wait_for_function("document.getElementById('out-dhf').innerText.includes('overall_readiness_pct')")

                page.get_by_role("button", name="FDA Q-Sub & SAP").click()
                page.wait_for_function("document.getElementById('out-dhf').innerText.includes('recommended_sample_size_n')")

                page.get_by_role("button", name="Unit Economics & CPT").click()
                page.wait_for_function("document.getElementById('out-dhf').innerText.includes('gross_margin_pct')")

                # Wave 1 bespoke simulator presets
                page.locator("#cf-ex-fail").click()
                assert "HOSPITAL LOSS" in page.locator("#cf-pill").inner_text()
                page.locator("#cf-ex-safe").click()
                assert "HOSPITAL PROFIT" in page.locator("#cf-pill").inner_text()

                # Wave 2 4-stage stepper
                w2_titles = set()
                for idx in range(4):
                    btn = page.locator(f"#w2-flow [data-w2-step='{idx}']")
                    btn.click()
                    assert btn.get_attribute("aria-pressed") == "true"
                    w2_titles.add(page.locator("#w2-title").inner_text())
                assert len(w2_titles) == 4, f"[{vp_name}] Wave 2 stepper did not render 4 distinct stages"

                # Wave 3 Buyer ROI comparator & slider
                w3_kickers = set()
                for idx in range(3):
                    btn = page.locator(f"#w3-roi [data-w3-cmp='{idx}']")
                    btn.click()
                    assert btn.get_attribute("aria-pressed") == "true"
                    w3_kickers.add(page.locator("#w3-kicker").inner_text())
                assert len(w3_kickers) == 3, f"[{vp_name}] Wave 3 comparator did not toggle 3 benchmarks"

                page.locator("#w3-vol").fill("80")
                page.locator("#w3-vol").dispatch_event("input")
                assert "80 cases / yr" in page.locator("#w3-vol-lbl").inner_text()

                # Re-check mobile/desktop overflow after dynamic updates
                post_overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert post_overflow <= 2, f"[{vp_name}] Post-interaction horizontal overflow: {post_overflow}px"

                assert len(console_errors) == 0, f"[{vp_name}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{vp_name}] Page JS errors: {page_errors}"

                report[vp_name] = {
                    "landing_overflow_px": landing_overflow,
                    "app_overflow_px": max(app_overflow, post_overflow),
                    "console_errors": 0,
                    "page_errors": 0,
                    "headings_ok": True,
                    "svgs_labeled": True,
                    "tap_targets_ok": True,
                    "keyboard_focus_ok": True,
                }
                context.close()
        finally:
            browser.close()

    return report


def main() -> None:
    print("=== CortexFilm Studio 6-Dimension QA & HCI Suite ===")
    with EphemeralStartupServer() as srv:
        b = run_backend_contract_tests(srv.base_url)
        print(f"[PASS] 1. Backend API & Contract: {b['checks_passed']} checks passed")

        p = run_property_based_tests(srv.base_url, n_cases=80)
        print(
            f"[PASS] 2. Property-Based Fuzzing: {p['total_cases']} cases "
            f"(safe={p['safe_cases']}, unsafe_blocked={p['unsafe_blocked_cases']}, "
            f"invalid_rejected={p['invalid_rejected_cases']}, 500s={p['server_500s']})"
        )

        m = run_mutation_tests(srv.mod)
        print(
            f"[PASS] 3. Mutation Testing: {m['mutants_killed']}/{m['mutants_total']} killed "
            f"({m['kill_rate_pct']:.1f}% kill rate)"
        )

        ld = run_load_tests(srv.base_url, total_requests=60, workers=12)
        print(
            f"[PASS] 4. Load & Concurrency: {ld['total_requests']} reqs ({ld['workers']} workers), "
            f"err={ld['error_rate_pct']}%, p50={ld['p50_ms']}ms, p95={ld['p95_ms']}ms, {ld['req_per_sec']} req/s"
        )

        ui = run_playwright_hci_tests(srv.base_url)
        for vp, metrics in ui.items():
            print(
                f"[PASS] 5/6. Playwright E2E + HCI ({vp}): overflow={metrics['app_overflow_px']}px, "
                f"js_errors={metrics['console_errors'] + metrics['page_errors']}, "
                f"headings={metrics['headings_ok']}, tap_targets={metrics['tap_targets_ok']}, "
                f"keyboard={metrics['keyboard_focus_ok']}"
            )
    print("=== ALL 6 DIMENSIONS PASSED 100% ===")


if __name__ == "__main__":
    main()
