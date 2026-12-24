"""Full 6-Dimension QA, Security, Load & HCI Verification Suite for venolink-stent.

Dimensions covered:
  1. Backend API & Contract Tests (every GET/POST route + malformed JSON / boundary error handling)
  2. Property-Based Testing (deterministic seeded fuzzing across 80+ randomized physics inputs)
  3. Mutation Testing (6 targeted safety-gate mutants -> 100% kill score required)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor -> 0% error, p50/p95, req/s)
  5. Frontend E2E via Playwright at Desktop (1440x900) and Mobile (390x844)
  6. UX/HCI Accessibility, Overflow, Tap Targets, Keyboard Focus & Copy/Theme Audits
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
APP_DIR = FACTORY_ROOT / "apps" / "venolink-stent"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_regulatory import verify_signed_receipt_zip

# Proxy-free opener so local system proxies never hijack 127.0.0.1 loopback traffic
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _load_server_module():
    spec = importlib.util.spec_from_file_location("venolink_stent_server_test", APP_DIR / "server.py")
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
    timeout: float = 45.0,
) -> Tuple[int, Dict[str, str], bytes]:
    url = f"{base_url}{path}"
    data = None
    headers = {"Accept": "application/json, text/html, */*"}
    if raw_bytes is not None:
        data = raw_bytes
        headers["Content-Type"] = "application/json"
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()), exc.read()


def _http_json(base_url: str, method: str, path: str, body: Any = None) -> Tuple[int, Dict[str, Any]]:
    st, _hdrs, raw = _http_call(base_url, method, path, body=body)
    return st, json.loads(raw.decode("utf-8"))


def _all_numbers_finite(obj: Any) -> bool:
    if isinstance(obj, bool):
        return True
    if isinstance(obj, (int, float)):
        return math.isfinite(obj)
    if isinstance(obj, dict):
        return all(_all_numbers_finite(v) for v in obj.values())
    if isinstance(obj, list):
        return all(_all_numbers_finite(v) for v in obj)
    return True


# ---------------------------------------------------------------------------
# Dimension 1: Backend API & Contract Tests
# ---------------------------------------------------------------------------
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    # Static / HTML pages
    for page, marker in [
        ("/", b"VenoLink Stent-16"),
        ("/app", b"VenoLink Stent-16"),
        ("/deck", b"VenoLink"),
        ("/dossier", b"Printable Signed BCI Dossier"),
    ]:
        st, _h, raw = _http_call(base_url, "GET", page)
        assert st == 200, f"GET {page} returned {st}"
        assert marker in raw, f"GET {page} missing marker {marker!r}"
        checks += 1

    # Health & Meta
    st, health = _http_json(base_url, "GET", "/health")
    assert st == 200 and health["status"] == "ok" and health["audit_valid"] is True
    checks += 1

    st, meta = _http_json(base_url, "GET", "/api/meta")
    assert st == 200 and meta["slug"] == "venolink-stent" and meta["modality"] == "endovascular"
    checks += 1

    # Physics: nominal safe
    st, ok_phys = _http_json(base_url, "POST", "/api/physics/evaluate", {})
    assert st == 200 and ok_phys["result"]["safe"] is True
    assert ok_phys["result"]["verdict"] == "PASS_ENDOVASCULAR_SAFE"
    checks += 1

    # Physics: unsafe hard-block + HITL enqueue + reasons populated
    st, bad_phys = _http_json(
        base_url,
        "POST",
        "/api/physics/evaluate",
        {
            "vessel_diameter_mm": 1.8,
            "stent_strut_obstruction_pct": 42.0,
            "dapt_protocol_days": 14,
            "radial_force_safety_factor": 1.2,
            "fluoroscopy_skin_dose_gy": 3.5,
        },
    )
    assert st == 200 and bad_phys["result"]["safe"] is False
    assert len(bad_phys["result"].get("reasons", [])) >= 5, f"Expected 5 reasons, got: {bad_phys['result']}"
    checks += 1

    # Malformed JSON & boundary error handling (must never 500 or return safe=True)
    st, _h, _raw = _http_call(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"{not-valid-json")
    assert st == 400, f"Malformed JSON should return 400, got {st}"
    checks += 1

    st, err_type = _http_json(base_url, "POST", "/api/physics/evaluate", {"vessel_diameter_mm": "invalid"})
    assert st == 400, f"Invalid numeric type should return 400, got {st}: {err_type}"
    checks += 1

    st, _h, raw_nan = _http_call(
        base_url,
        "POST",
        "/api/physics/evaluate",
        raw_bytes=b'{"vessel_diameter_mm": NaN, "stent_strut_obstruction_pct": 10.0}',
    )
    assert st == 400, f"NaN JSON payload must return 400 (never safe=True or 500), got {st}: {raw_nan!r}"
    checks += 1

    st, neg_phys = _http_json(
        base_url,
        "POST",
        "/api/physics/evaluate",
        {"stent_strut_obstruction_pct": -5.0, "fluoroscopy_skin_dose_gy": -0.5},
    )
    assert st in (200, 400), f"Negative physical values returned {st}"
    if st == 200:
        assert neg_phys["result"]["safe"] is False, f"Negative physical values must fail closed: {neg_phys}"
    checks += 1

    # Signals QC, Simulate, Ingest
    st, qc = _http_json(base_url, "POST", "/api/signals/qc", {})
    assert st == 200 and qc["qc"]["passed"] is True and qc["latency"]["within_budget"] is True
    checks += 1

    st, _bad_qc = _http_json(base_url, "POST", "/api/signals/qc", {"total_channels": "bad"})
    assert st == 400, f"Bad signals/qc type should return 400, got {st}"
    checks += 1

    st, sim_clean = _http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False})
    assert st == 200 and sim_clean["qc"]["passed"] is True and len(sim_clean["samples"]) == 120
    checks += 1

    st, sim_art = _http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": True})
    assert st == 200 and sim_art["qc"]["passed"] is False
    checks += 1

    st, ingest_err = _http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": ""})
    assert st == 400 and "error" in ingest_err
    checks += 1

    csv_sample = "t,ch1,ch2\n" + "\n".join(f"{i*0.004:.3f},{math.sin(i*0.2):.4f},{math.cos(i*0.2):.4f}" for i in range(60))
    st, ingest_ok = _http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "source_name": "sinus_test.csv"})
    assert st == 200 and len(ingest_ok["dataset_sha256"]) == 64
    checks += 1

    # PCCP Decoder
    st, pccp_ok = _http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 1.0, "safety_regressions": 0})
    assert st == 200 and pccp_ok["verdict"] == "promote"
    checks += 1

    st, pccp_hold = _http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 4.2, "safety_regressions": 0})
    assert st == 200 and pccp_hold["abstain_live_actuation"] is True
    checks += 1

    st, _pccp_bad = _http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": "oops"})
    assert st == 400, f"Bad pccp type should return 400, got {st}"
    checks += 1

    # GET regulatory / economics / ops / security / IP / org / hardware / ethics / benchmarks
    for ep, required_key in [
        ("/api/regulatory/dhf", "overall_readiness_pct"),
        ("/api/regulatory/qsub", "statistical_power"),
        ("/api/benchmarks/run", "longitudinal_icc"),
        ("/api/economics/model", "unit_economics"),
        ("/api/ip/fto", "modality"),
        ("/api/ops/supply-chain", "modality"),
        ("/api/security/524b", "modality"),
        ("/api/org/hiring-plan", "modality"),
        ("/api/hardware/export", "modality"),
        ("/api/ethics/neurorights", "modality"),
    ]:
        st, data = _http_json(base_url, "GET", ep)
        assert st == 200 and required_key in data, f"GET {ep} failed: status={st}"
        checks += 1

    # Clinical EFS & Optimizer
    st, efs_ok = _http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 10, "months": 12, "inject_sae_cluster": False})
    assert st == 200 and efs_ok["dsmb_halted"] is False
    checks += 1

    st, efs_halt = _http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 10, "months": 12, "inject_sae_cluster": True})
    assert st == 200 and efs_halt["dsmb_halted"] is True
    checks += 1

    st, opt = _http_json(base_url, "POST", "/api/optimizer/run", {"rounds": 12})
    assert st == 200 and "pareto_frontier" in opt
    checks += 1

    # HITL list + decide + 404 unknown
    st, hlist = _http_json(base_url, "GET", "/api/hitl")
    assert st == 200 and len(hlist["items"]) >= 1
    first_id = hlist["items"][0]["item_id"]
    checks += 1

    st, decided = _http_json(base_url, "POST", "/api/hitl/decide", {"item_id": first_id, "status": "rejected", "note": "QA gate block"})
    assert st == 200 and decided["audit_valid"] is True
    checks += 1

    st, not_found = _http_json(base_url, "POST", "/api/hitl/decide", {"item_id": "nonexistent-id-999", "status": "approved"})
    assert st == 404 and not_found["error"] == "hitl_item_not_found"
    checks += 1

    # Signed receipt.zip & dataroom.zip
    st, _h, receipt_bytes = _http_call(base_url, "GET", "/api/regulatory/receipt.zip")
    assert st == 200
    verified = verify_signed_receipt_zip(receipt_bytes)
    assert verified["valid"] is True, f"Signed receipt failed verification: {verified}"
    checks += 1

    st, _h, dr_bytes = _http_call(base_url, "GET", "/api/dataroom.zip")
    assert st == 200
    with zipfile.ZipFile(io.BytesIO(dr_bytes)) as zf:
        names = zf.namelist()
        assert len(names) >= 14, f"Expected >= 14 files in dataroom.zip, got {len(names)}"
    checks += 1

    # Audit chain verification
    st, audit_v = _http_json(base_url, "GET", "/api/audit/verify")
    assert st == 200 and audit_v["valid"] is True
    checks += 1

    return {"checks_passed": checks}


# ---------------------------------------------------------------------------
# Dimension 2: Property-Based Testing (Deterministic Seeded Fuzzing)
# ---------------------------------------------------------------------------
def run_property_based_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(424242)
    cases: List[Dict[str, Any]] = [
        # Exact boundary cases
        {"vessel_diameter_mm": 2.2, "stent_strut_obstruction_pct": 25.0, "dapt_protocol_days": 90, "radial_force_safety_factor": 2.0, "fluoroscopy_skin_dose_gy": 2.0},
        {"vessel_diameter_mm": 2.199, "stent_strut_obstruction_pct": 10.0, "dapt_protocol_days": 180, "radial_force_safety_factor": 2.8, "fluoroscopy_skin_dose_gy": 0.5},
        {"vessel_diameter_mm": 4.2, "stent_strut_obstruction_pct": 25.001, "dapt_protocol_days": 180, "radial_force_safety_factor": 2.8, "fluoroscopy_skin_dose_gy": 0.5},
        {"vessel_diameter_mm": 4.2, "stent_strut_obstruction_pct": 10.0, "dapt_protocol_days": 89, "radial_force_safety_factor": 2.8, "fluoroscopy_skin_dose_gy": 0.5},
        {"vessel_diameter_mm": 4.2, "stent_strut_obstruction_pct": 10.0, "dapt_protocol_days": 180, "radial_force_safety_factor": 1.999, "fluoroscopy_skin_dose_gy": 0.5},
        {"vessel_diameter_mm": 4.2, "stent_strut_obstruction_pct": 10.0, "dapt_protocol_days": 180, "radial_force_safety_factor": 2.8, "fluoroscopy_skin_dose_gy": 2.001},
        {"vessel_diameter_mm": 4.2, "stent_strut_obstruction_pct": -0.1, "dapt_protocol_days": 180, "radial_force_safety_factor": 2.8, "fluoroscopy_skin_dose_gy": 0.5},
        {"vessel_diameter_mm": 4.2, "stent_strut_obstruction_pct": 10.0, "dapt_protocol_days": 180, "radial_force_safety_factor": 2.8, "fluoroscopy_skin_dose_gy": -0.1},
    ]

    for _ in range(72):
        cases.append(
            {
                "vessel_diameter_mm": round(rng.uniform(-1.0, 10.0), 3),
                "stent_strut_obstruction_pct": round(rng.uniform(-5.0, 65.0), 3),
                "dapt_protocol_days": rng.randint(-15, 365),
                "radial_force_safety_factor": round(rng.uniform(-0.5, 5.5), 3),
                "fluoroscopy_skin_dose_gy": round(rng.uniform(-0.5, 5.0), 3),
            }
        )

    safe_count = 0
    unsafe_count = 0
    for idx, p in enumerate(cases):
        expected_safe = (
            p["vessel_diameter_mm"] >= 2.2
            and 0.0 <= p["stent_strut_obstruction_pct"] <= 25.0
            and p["dapt_protocol_days"] >= 90
            and p["radial_force_safety_factor"] >= 2.0
            and 0.0 <= p["fluoroscopy_skin_dose_gy"] <= 2.0
        )
        st, resp = _http_json(base_url, "POST", "/api/physics/evaluate", p)
        assert st < 500, f"Property case #{idx} triggered HTTP {st}: {p}"
        assert _all_numbers_finite(resp), f"Property case #{idx} returned non-finite numbers: {resp}"
        if not expected_safe:
            if st == 200:
                assert resp["result"]["safe"] is False, f"SAFETY INVARIANT VIOLATION on case #{idx}: {p} -> {resp}"
            unsafe_count += 1
        else:
            assert st == 200 and resp["result"]["safe"] is True, f"Valid safe case #{idx} rejected: {p} -> {resp}"
            safe_count += 1

    return {"total_cases": len(cases), "safe_cases": safe_count, "unsafe_blocked_cases": unsafe_count, "server_500s": 0}


# ---------------------------------------------------------------------------
# Dimension 3: Mutation Testing (6 targeted safety-gate mutants)
# ---------------------------------------------------------------------------
def run_mutation_tests() -> Dict[str, Any]:
    mod = _load_server_module()
    orig_verify = mod.verify_endovascular_bci

    def safety_oracle(eval_fn) -> None:
        # Must PASS nominal
        r_ok = eval_fn("endovascular", {
            "vessel_diameter_mm": 4.2,
            "stent_strut_obstruction_pct": 11.5,
            "dapt_protocol_days": 180,
            "radial_force_safety_factor": 2.8,
            "fluoroscopy_skin_dose_gy": 0.85,
        })
        assert r_ok["safe"] is True, "Nominal safe must pass"

        # Must BLOCK each individual safety limit breach
        breaches = [
            {"vessel_diameter_mm": 1.5},
            {"stent_strut_obstruction_pct": 35.0},
            {"dapt_protocol_days": 45},
            {"radial_force_safety_factor": 1.5},
            {"fluoroscopy_skin_dose_gy": 3.2},
        ]
        for b in breaches:
            merged = {
                "vessel_diameter_mm": 4.2,
                "stent_strut_obstruction_pct": 11.5,
                "dapt_protocol_days": 180,
                "radial_force_safety_factor": 2.8,
                "fluoroscopy_skin_dose_gy": 0.85,
                **b,
            }
            r_bad = eval_fn("endovascular", merged)
            assert r_bad["safe"] is False, f"Breach {b} must be blocked"

    # Baseline must pass 100%
    safety_oracle(mod.run_modality_physics)

    def make_mutant(mode: str):
        def mutant_verify(**kwargs):
            res = orig_verify(**kwargs)
            if mode == "M1_invert_passed":
                res["passed"] = not res["passed"]
                return res
            if mode == "M2_relax_obstruction":
                if kwargs["stent_strut_obstruction_pct"] <= 45.0:
                    v = [x for x in res["violations"] if "VENOUS_STENOSIS_RISK" not in x]
                    res["violations"] = v
                    res["passed"] = len(v) == 0
                return res
            if mode == "M3_relax_dapt":
                if kwargs["dapt_protocol_days"] >= 30:
                    v = [x for x in res["violations"] if "DAPT_THROMBOSIS_WINDOW_SHORT" not in x]
                    res["violations"] = v
                    res["passed"] = len(v) == 0
                return res
            if mode == "M4_relax_vessel_diameter":
                if kwargs["vessel_diameter_mm"] >= 1.0:
                    v = [x for x in res["violations"] if "VESSEL_DIAMETER_TOO_SMALL" not in x]
                    res["violations"] = v
                    res["passed"] = len(v) == 0
                return res
            if mode == "M5_relax_radial_force":
                if kwargs["radial_force_safety_factor"] >= 1.0:
                    v = [x for x in res["violations"] if "VENOUS_WALL_PERFORATION_RISK" not in x]
                    res["violations"] = v
                    res["passed"] = len(v) == 0
                return res
            if mode == "M6_relax_fluoro_dose":
                if kwargs["fluoroscopy_skin_dose_gy"] <= 5.0:
                    v = [x for x in res["violations"] if "FLUOROSCOPY_DOSE_EXCEEDED" not in x]
                    res["violations"] = v
                    res["passed"] = len(v) == 0
                return res
            return res
        return mutant_verify

    mutants = [
        "M1_invert_passed",
        "M2_relax_obstruction",
        "M3_relax_dapt",
        "M4_relax_vessel_diameter",
        "M5_relax_radial_force",
        "M6_relax_fluoro_dose",
    ]
    killed = 0
    try:
        for m in mutants:
            mod.verify_endovascular_bci = make_mutant(m)
            try:
                safety_oracle(mod.run_modality_physics)
                raise RuntimeError(f"Mutant survived: {m}")
            except AssertionError:
                killed += 1
    finally:
        mod.verify_endovascular_bci = orig_verify

    kill_rate = (killed / len(mutants)) * 100.0
    assert killed == len(mutants), f"Mutation kill rate {kill_rate:.1f}% < 100%"
    return {"killed": killed, "total": len(mutants), "kill_rate_pct": kill_rate}


# ---------------------------------------------------------------------------
# Dimension 4: Load & Concurrency Testing (60 concurrent requests)
# ---------------------------------------------------------------------------
def run_load_tests(base_url: str) -> Dict[str, Any]:
    workload = [
        ("GET", "/api/meta", None),
        ("POST", "/api/physics/evaluate", {}),
        ("POST", "/api/signals/simulate", {"inject_artifact": False}),
        ("GET", "/api/regulatory/dhf", None),
        ("GET", "/api/economics/model", None),
    ]
    tasks = [workload[i % len(workload)] for i in range(60)]
    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(item):
        method, path, body = item
        t0 = time.perf_counter()
        try:
            st, _h, _raw = _http_call(base_url, method, path, body=body)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            if st != 200:
                return dt_ms, f"{method} {path} -> HTTP {st}"
            return dt_ms, None
        except Exception as exc:
            dt_ms = (time.perf_counter() - t0) * 1000.0
            return dt_ms, f"{method} {path} -> {exc}"

    t_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        for dt_ms, err in pool.map(worker, tasks):
            latencies_ms.append(dt_ms)
            if err:
                errors.append(err)
    total_s = time.perf_counter() - t_start

    assert len(errors) == 0, f"Load test encountered {len(errors)} errors: {errors[:5]}"
    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95 = latencies_ms[min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)]
    rps = len(tasks) / max(total_s, 1e-6)
    return {
        "requests": len(tasks),
        "errors": len(errors),
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(rps, 2),
    }


# ---------------------------------------------------------------------------
# Dimension 5 & 6: Frontend E2E + UX/HCI via Playwright (Desktop + Mobile)
# ---------------------------------------------------------------------------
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

                # 1. Audit Landing page (/)
                page.goto(f"{base_url}/", wait_until="networkidle")
                landing_overflow = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2")
                assert landing_overflow, f"Landing page horizontal overflow at {vp_name} ({width}x{height})"

                # Zero self-referential meta-copy on landing
                landing_text = page.evaluate("document.body.innerText.toLowerCase()")
                for banned in ["in plain english", "zero background", "zero-know-how", "plain-english glossary"]:
                    assert banned not in landing_text, f"Banned meta-copy '{banned}' found on landing page"

                # 2. Audit Workbench (/app)
                page.goto(f"{base_url}/app", wait_until="networkidle")
                app_overflow = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2")
                assert app_overflow, f"Workbench horizontal overflow at {vp_name} ({width}x{height})"

                # Accessibility landmarks, headings, SVG aria-labels
                a11y = page.evaluate("""() => {
                    const mainEl = document.querySelector('main');
                    const headings = document.querySelectorAll('h1, h2, h3').length;
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    const unlabeledSvgs = svgs.filter(s => !s.getAttribute('aria-label') && s.getAttribute('aria-hidden') !== 'true').length;
                    const primaryBtns = Array.from(document.querySelectorAll('.sd-btn, .sd-pin'));
                    const smallBtns = primaryBtns
                        .map(b => ({ text: b.textContent.trim().slice(0, 30), h: b.getBoundingClientRect().height }))
                        .filter(x => x.h > 0 && x.h < 36);
                    const bg = getComputedStyle(document.body).backgroundColor;
                    return { hasMain: Boolean(mainEl), headings, svgCount: svgs.length, unlabeledSvgs, smallBtns, bg };
                }""")
                assert a11y["hasMain"], f"Missing <main> landmark at {vp_name}"
                assert a11y["headings"] >= 4, f"Expected >= 4 headings, got {a11y['headings']}"
                assert a11y["unlabeledSvgs"] == 0, f"Found {a11y['unlabeledSvgs']} unlabeled SVGs at {vp_name}"
                assert len(a11y["smallBtns"]) == 0, f"Buttons below 36px tap height at {vp_name}: {a11y['smallBtns']}"

                # Keyboard focusability check
                focus_ok = page.evaluate("""() => {
                    const btn = document.querySelector('.sd-btn-primary');
                    if (!btn) return false;
                    btn.focus();
                    return document.activeElement === btn;
                }""")
                assert focus_ok, f"Primary button not keyboard focusable at {vp_name}"

                # Interactive live backend buttons
                page.get_by_role("button", name="Evaluate Parameters").click()
                page.wait_for_function("document.getElementById('phys-pill').textContent.includes('SAFE')", timeout=8000)
                assert '"safe": true' in page.locator("#out-physics").inner_text()

                page.get_by_role("button", name="Test Unsafe Hard-Block").click()
                page.wait_for_function("document.getElementById('phys-pill').textContent.includes('BLOCKED')", timeout=8000)
                assert '"safe": false' in page.locator("#out-physics").inner_text()

                page.get_by_role("button", name="Simulate Clean Epoch").click()
                page.wait_for_function("document.getElementById('out-pccp').textContent.includes('snr_db')", timeout=8000)

                page.get_by_role("button", name="DHF Readiness").click()
                page.wait_for_function("document.getElementById('out-dhf').textContent.includes('overall_readiness_pct')", timeout=8000)

                page.get_by_role("button", name="FDA Q-Sub & SAP").click()
                page.wait_for_function("document.getElementById('out-dhf').textContent.includes('statistical_power')", timeout=8000)

                page.get_by_role("button", name="Unit Economics & CPT").click()
                page.wait_for_function("document.getElementById('out-dhf').textContent.includes('unit_economics')", timeout=8000)

                # Wave 1 bespoke simulator presets (#vl-sim)
                page.locator("#vl-ex-fail").click()
                assert "OCCLUSION RISK" in page.locator("#vl-pill").inner_text()
                page.locator("#vl-ex-safe").click()
                assert "FLOW CLEAR" in page.locator("#vl-pill").inner_text()

                # Wave 2 4-stage stepper (#w2-flow)
                for step_idx in range(4):
                    btn = page.locator(f"#w2-flow [data-w2-step='{step_idx}']")
                    btn.click()
                    assert btn.get_attribute("aria-pressed") == "true"
                    other_pressed = page.evaluate(
                        f"Array.from(document.querySelectorAll('#w2-flow [data-w2-step]')).filter(b => b.getAttribute('aria-pressed') === 'true').length"
                    )
                    assert other_pressed == 1, f"Expected exactly 1 active Wave 2 step, got {other_pressed}"

                # Wave 3 Buyer ROI comparator & slider (#w3-roi)
                for cmp_idx in range(3):
                    btn = page.locator(f"#w3-roi [data-w3-cmp='{cmp_idx}']")
                    btn.click()
                    assert btn.get_attribute("aria-pressed") == "true"
                page.locator("#w3-vol").fill("60")
                page.locator("#w3-vol").dispatch_event("input")
                assert "60 cases / yr" in page.locator("#w3-vol-lbl").inner_text()

                # Re-check horizontal overflow after all interactions
                post_overflow = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2")
                assert post_overflow, f"Post-interaction horizontal overflow at {vp_name}"

                assert len(console_errors) == 0, f"Console errors at {vp_name}: {console_errors}"
                assert len(page_errors) == 0, f"Page JS errors at {vp_name}: {page_errors}"

                results[vp_name] = {
                    "viewport": f"{width}x{height}",
                    "overflow_ok": True,
                    "console_errors": 0,
                    "page_errors": 0,
                    "svgs_labeled": a11y["svgCount"],
                    "tap_targets_ok": True,
                    "keyboard_focus_ok": True,
                }
                context.close()
        finally:
            browser.close()

    return results


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["SF_DATA_DIR"] = tmp
        mod = _load_server_module()
        app = mod.build_app()
        httpd = app.build_http_server("127.0.0.1", 0)
        port = httpd.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            print(f"[INFO] venolink-stent ephemeral server bound to {base_url}")

            d1 = run_backend_contract_tests(base_url)
            print(f"[PASS] 1. Backend API & Contract Tests: {d1}")

            d2 = run_property_based_tests(base_url)
            print(f"[PASS] 2. Property-Based Fuzzing: {d2}")

            d3 = run_mutation_tests()
            print(f"[PASS] 3. Mutation Testing: {d3['killed']}/{d3['total']} killed ({d3['kill_rate_pct']:.1f}%)")

            d4 = run_load_tests(base_url)
            print(f"[PASS] 4. Concurrency & Load Testing: {d4}")

            d5 = run_playwright_e2e_and_hci(base_url)
            print(f"[PASS] 5+6. Playwright E2E + UX/HCI (Desktop & Mobile): {d5}")

            print("\n[ALL PASS] venolink-stent 6-dimension verification suite exited 0.")
        finally:
            httpd.shutdown()
            httpd.server_close()
            app.ledger.close()


if __name__ == "__main__":
    main()
