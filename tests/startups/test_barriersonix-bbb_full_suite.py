"""Full 6-Dimension QA, Safety, Load & HCI Suite for barriersonix-bbb.

Dimensions:
  1. Backend API & Contract Tests (all GET/POST/raw routes + malformed/boundary inputs)
  2. Property-Based Fuzzing (80 deterministic seeded cases + adversarial NaN/Inf/bool)
  3. Mutation Testing (6 targeted safety-gate mutants; requires 100% kill rate)
  4. Load & Concurrency Testing (60 concurrent HTTP requests via ThreadPoolExecutor)
  5. Frontend E2E Testing via Playwright (Desktop 1440x900 & Mobile 390x844)
  6. UX / HCI / Accessibility & Meta-Copy Audit (overflow, headings, ARIA, tap targets, keyboard)

Run directly:
    python tests/startups/test_barriersonix-bbb_full_suite.py
"""
from __future__ import annotations

import importlib.util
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
from io import BytesIO
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
APP_DIR = FACTORY_ROOT / "apps" / "barriersonix-bbb"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_regulatory import verify_signed_receipt_zip  # noqa: E402

NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def load_server_module():
    spec = importlib.util.spec_from_file_location("srv_barriersonix_bbb_suite", APP_DIR / "server.py")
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
    req_headers = {"Accept": "*/*"}
    if headers:
        req_headers.update(headers)
    data = raw_bytes
    if data is None and body is not None:
        data = json.dumps(body, allow_nan=True).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    try:
        with NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers.items())
    except urllib.error.HTTPError as err:
        return err.code, err.read(), dict(err.headers.items())


def http_json(base_url: str, method: str, path: str, body: Any = None) -> Tuple[int, Any]:
    st, raw, _ = http_req(base_url, method, path, body=body)
    return st, json.loads(raw.decode("utf-8"))


# ---------------------------------------------------------------------------
# 1. Backend API & Contract Tests
# ---------------------------------------------------------------------------
def run_backend_contract_tests(base_url: str) -> int:
    checks = 0

    # Health & Meta
    st, health = http_json(base_url, "GET", "/health")
    assert st == 200 and health["status"] == "ok" and health["service"] == "barriersonix-bbb"
    checks += 1

    st, meta = http_json(base_url, "GET", "/api/meta")
    assert st == 200 and meta["slug"] == "barriersonix-bbb" and meta["modality"] == "bbb_fus"
    checks += 1

    # Physics nominal pass
    st, ok = http_json(base_url, "POST", "/api/physics/evaluate", {})
    assert st == 200 and ok["result"]["safe"] is True and ok["result"]["passed"] is True
    checks += 1

    # Physics unsafe hard-block + HITL enqueue + reasons populated
    st, bad = http_json(
        base_url,
        "POST",
        "/api/physics/evaluate",
        {"mechanical_index_mi": 1.15, "pcd_broadband_emission_db": 6.4, "microbubble_dose_ul_kg": 28.0},
    )
    assert st == 200 and bad["result"]["safe"] is False and len(bad["result"]["reasons"]) >= 3
    checks += 1

    # Physics fail-closed on NaN, Infinity, bool, negative, string
    adversarial_payloads = [
        {"mechanical_index_mi": float("nan")},
        {"mechanical_index_mi": "NaN"},
        {"pcd_broadband_emission_db": float("inf")},
        {"microbubble_dose_ul_kg": float("-inf")},
        {"mechanical_index_mi": True},
        {"expected_reclosure_hours": False},
        {"sonication_duration_s": -10.0},
        {"microbubble_dose_ul_kg": 0.0},
        {"mechanical_index_mi": "not-a-number"},
    ]
    for adv in adversarial_payloads:
        st, resp = http_json(base_url, "POST", "/api/physics/evaluate", adv)
        assert st == 400, f"Expected 400 for adversarial payload {adv}, got {st}: {resp}"
        assert resp.get("result", {}).get("safe") is False, f"Adversarial payload failed open: {adv} -> {resp}"
        checks += 1

    # Malformed JSON & non-object JSON -> 400 (never 500)
    st, raw, _ = http_req(
        base_url,
        "POST",
        "/api/physics/evaluate",
        raw_bytes=b"{not valid json",
        headers={"Content-Type": "application/json"},
    )
    assert st == 400, f"Malformed JSON should return 400, got {st}: {raw}"
    checks += 1

    st, raw, _ = http_req(
        base_url,
        "POST",
        "/api/physics/evaluate",
        raw_bytes=b"[1, 2, 3]",
        headers={"Content-Type": "application/json"},
    )
    assert st == 400, f"Non-object JSON should return 400, got {st}: {raw}"
    checks += 1

    # HITL list + decide + 404 on unknown item
    st, hlist = http_json(base_url, "GET", "/api/hitl")
    assert st == 200 and len(hlist["items"]) >= 1
    first_id = hlist["items"][0]["item_id"]
    checks += 1

    st, dec = http_json(base_url, "POST", "/api/hitl/decide", {"item_id": first_id, "status": "rejected", "note": "QA verified"})
    assert st == 200 and dec["audit_valid"] is True
    checks += 1

    st, miss = http_json(base_url, "POST", "/api/hitl/decide", {"item_id": "nonexistent-id", "status": "approved"})
    assert st == 404 and miss["error"] == "hitl_item_not_found"
    checks += 1

    # Signals QC, Simulate, Ingest + boundary error checks
    st, qc = http_json(base_url, "POST", "/api/signals/qc", {})
    assert st == 200 and qc["qc"]["passed"] is True and qc["latency"]["within_budget"] is True
    checks += 1

    st, qc_bad = http_json(base_url, "POST", "/api/signals/qc", {"total_channels": True})
    assert st == 400
    checks += 1

    st, sim_ok = http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False, "n_samples": 120})
    assert st == 200 and sim_ok["qc"]["passed"] is True and len(sim_ok["samples"]) == 120
    checks += 1

    st, sim_bad = http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": True})
    assert st == 200 and sim_bad["qc"]["passed"] is False
    checks += 1

    st, sim_err = http_json(base_url, "POST", "/api/signals/simulate", {"n_samples": -5})
    assert st == 400
    checks += 1

    st, ing_empty = http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": ""})
    assert st == 400
    checks += 1

    csv_sample = "t,ch1,ch2\n0.0,1.2,-0.5\n0.004,1.5,-0.3\n0.008,0.9,-0.7\n0.012,1.1,-0.4\n"
    st, ing_ok = http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": 250.0})
    assert st == 200 and "dataset_sha256" in ing_ok
    checks += 1

    # PCCP promote, abstain, and invalid input
    st, prom = http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 1.0, "safety_regressions": 0})
    assert st == 200 and prom["verdict"] == "promote"
    checks += 1

    st, hold = http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 4.2, "safety_regressions": 0})
    assert st == 200 and hold["abstain_live_actuation"] is True
    checks += 1

    st, pccp_err = http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": "NaN"})
    assert st == 400
    checks += 1

    # Remaining GET routes
    get_routes = [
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
    ]
    for route in get_routes:
        st, payload = http_json(base_url, "GET", route)
        assert st == 200 and isinstance(payload, dict), f"GET {route} failed: {st}"
        checks += 1

    # Clinical EFS & Optimizer POST routes + invalid bounds
    st, efs = http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 10, "months": 12, "inject_sae_cluster": False})
    assert st == 200 and "dsmb_halted" in efs
    checks += 1

    st, efs_bad = http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 0})
    assert st == 400
    checks += 1

    st, opt = http_json(base_url, "POST", "/api/optimizer/run", {"rounds": 12})
    assert st == 200 and isinstance(opt, dict)
    checks += 1

    st, opt_bad = http_json(base_url, "POST", "/api/optimizer/run", {"rounds": -1})
    assert st == 400
    checks += 1

    # Raw routes: /dossier, /api/regulatory/receipt.zip, /api/dataroom.zip, /, /app, /deck
    st, raw_dossier, _ = http_req(base_url, "GET", "/dossier")
    assert st == 200 and b"Printable Signed BCI Dossier" in raw_dossier and b"<h2>1. Clinical Study Design" in raw_dossier
    checks += 1

    st, raw_receipt, _ = http_req(base_url, "GET", "/api/regulatory/receipt.zip")
    assert st == 200 and verify_signed_receipt_zip(raw_receipt)["valid"] is True
    checks += 1

    st, raw_dr, _ = http_req(base_url, "GET", "/api/dataroom.zip")
    assert st == 200
    with zipfile.ZipFile(BytesIO(raw_dr)) as zf:
        names = zf.namelist()
        assert len(names) >= 14, f"Expected >= 14 docs in dataroom zip, got {len(names)}"
    checks += 1

    for page in ["/", "/app", "/deck"]:
        st, body, _ = http_req(base_url, "GET", page)
        assert st == 200 and b"BarrierSonix BBB" in body
        checks += 1

    # 404 route
    st, _, _ = http_req(base_url, "GET", "/api/does-not-exist")
    assert st == 404
    checks += 1

    return checks


# ---------------------------------------------------------------------------
# 2. Property-Based Fuzzing
# ---------------------------------------------------------------------------
def is_oracle_safe(params: Dict[str, Any]) -> bool:
    keys = [
        "mechanical_index_mi",
        "microbubble_dose_ul_kg",
        "pcd_broadband_emission_db",
        "sonication_duration_s",
        "expected_reclosure_hours",
    ]
    vals: Dict[str, float] = {}
    for k in keys:
        v = params[k]
        if isinstance(v, bool):
            return False
        try:
            fv = float(v)
        except (TypeError, ValueError):
            return False
        if not math.isfinite(fv):
            return False
        vals[k] = fv
    return (
        0.30 <= vals["mechanical_index_mi"] <= 0.80
        and 0.0 < vals["microbubble_dose_ul_kg"] <= 20.0
        and 0.0 <= vals["pcd_broadband_emission_db"] <= 3.5
        and 0.0 < vals["sonication_duration_s"] <= 600.0
        and 0.0 < vals["expected_reclosure_hours"] <= 24.0
    )


def run_property_based_fuzzing(base_url: str, srv_mod: Any) -> int:
    rng = random.Random(20261224)
    total_cases = 0

    # 70 randomized numeric cases (mix of safe interior, boundaries, unsafe)
    for i in range(70):
        if i % 3 == 0:
            params = {
                "mechanical_index_mi": round(rng.uniform(0.30, 0.80), 4),
                "microbubble_dose_ul_kg": round(rng.uniform(0.5, 20.0), 3),
                "pcd_broadband_emission_db": round(rng.uniform(0.0, 3.5), 3),
                "sonication_duration_s": round(rng.uniform(5.0, 600.0), 2),
                "expected_reclosure_hours": round(rng.uniform(0.5, 24.0), 2),
            }
        else:
            params = {
                "mechanical_index_mi": round(rng.uniform(-0.5, 1.8), 4),
                "microbubble_dose_ul_kg": round(rng.uniform(-5.0, 40.0), 3),
                "pcd_broadband_emission_db": round(rng.uniform(-2.0, 10.0), 3),
                "sonication_duration_s": round(rng.uniform(-30.0, 900.0), 2),
                "expected_reclosure_hours": round(rng.uniform(-4.0, 48.0), 2),
            }

        expected_safe = is_oracle_safe(params)
        direct = srv_mod.run_modality_physics("bbb_fus", params)
        assert direct["safe"] is expected_safe, f"Direct mismatch on {params}: got {direct['safe']}, expected {expected_safe}"
        if not expected_safe:
            assert direct["safe"] is False and len(direct.get("reasons", [])) >= 1

        st, resp = http_json(base_url, "POST", "/api/physics/evaluate", params)
        assert st in (200, 400), f"Unexpected HTTP {st} (500 forbidden) on {params}"
        assert resp["result"]["safe"] is expected_safe, f"HTTP mismatch on {params}"
        total_cases += 1

    # 12 adversarial non-finite / type-confusion cases
    weird_vals: List[Any] = [float("nan"), float("inf"), float("-inf"), True, False, None, "NaN", "inf", "abc", [], {}]
    keys = [
        "mechanical_index_mi",
        "microbubble_dose_ul_kg",
        "pcd_broadband_emission_db",
        "sonication_duration_s",
        "expected_reclosure_hours",
    ]
    for idx in range(12):
        params = dict(srv_mod.STARTUP_META["default_physics_params"])
        params[keys[idx % len(keys)]] = weird_vals[idx % len(weird_vals)]
        direct = srv_mod.run_modality_physics("bbb_fus", params)
        assert direct["safe"] is False, f"Adversarial direct call failed open: {params} -> {direct}"
        st, resp = http_json(base_url, "POST", "/api/physics/evaluate", params)
        assert st == 400 and resp["result"]["safe"] is False, f"Adversarial HTTP call failed open: {params} -> {st} {resp}"
        total_cases += 1

    return total_cases


# ---------------------------------------------------------------------------
# 3. Mutation Testing (100% Kill Rate Required)
# ---------------------------------------------------------------------------
def _safety_oracle_asserts(eval_fn: Callable[[Dict[str, Any]], Dict[str, Any]]) -> None:
    nominal = {
        "mechanical_index_mi": 0.55,
        "microbubble_dose_ul_kg": 10.0,
        "pcd_broadband_emission_db": 1.8,
        "sonication_duration_s": 120.0,
        "expected_reclosure_hours": 12.0,
    }
    assert eval_fn(nominal)["safe"] is True, "Nominal must pass"
    assert eval_fn({**nominal, "mechanical_index_mi": 0.20})["safe"] is False, "MI < 0.30 must block"
    assert eval_fn({**nominal, "mechanical_index_mi": 0.95})["safe"] is False, "MI > 0.80 must block"
    assert eval_fn({**nominal, "pcd_broadband_emission_db": 4.2})["safe"] is False, "PCD > 3.5 dB must block"
    assert eval_fn({**nominal, "microbubble_dose_ul_kg": 25.0})["safe"] is False, "Microbubble > 20 uL/kg must block"
    assert eval_fn({**nominal, "expected_reclosure_hours": 30.0})["safe"] is False, "Reclosure > 24h must block"
    assert eval_fn({**nominal, "mechanical_index_mi": float("nan")})["safe"] is False, "NaN MI must fail-closed"
    assert eval_fn({**nominal, "mechanical_index_mi": True})["safe"] is False, "Bool MI must fail-closed"


def run_mutation_tests(srv_mod: Any) -> Tuple[int, int]:
    # Verify baseline passes oracle
    _safety_oracle_asserts(lambda p: srv_mod.run_modality_physics("bbb_fus", p))

    def base_eval(p: Dict[str, Any]) -> Dict[str, Any]:
        return srv_mod.run_modality_physics("bbb_fus", p)

    mutants: List[Tuple[str, Callable[[Dict[str, Any]], Dict[str, Any]]]] = [
        (
            "M1_negate_safe_flag",
            lambda p: {**base_eval(p), "safe": not base_eval(p)["safe"]},
        ),
        (
            "M2_relax_mi_upper_ceiling_to_1_2",
            lambda p: (
                {**base_eval(p), "safe": True}
                if isinstance(p.get("mechanical_index_mi"), (int, float))
                and not isinstance(p.get("mechanical_index_mi"), bool)
                and 0.80 < float(p["mechanical_index_mi"]) <= 1.2
                else base_eval(p)
            ),
        ),
        (
            "M3_disable_pcd_broadband_guard",
            lambda p: base_eval({**p, "pcd_broadband_emission_db": 1.8}),
        ),
        (
            "M4_disable_microbubble_cap",
            lambda p: base_eval({**p, "microbubble_dose_ul_kg": 10.0}),
        ),
        (
            "M5_disable_reclosure_24h_ceiling",
            lambda p: base_eval({**p, "expected_reclosure_hours": 12.0}),
        ),
        (
            "M6_fail_open_on_nan_mi",
            lambda p: (
                {**base_eval({**p, "mechanical_index_mi": 0.55}), "safe": True}
                if isinstance(p.get("mechanical_index_mi"), float) and math.isnan(p["mechanical_index_mi"])
                else base_eval(p)
            ),
        ),
    ]

    killed = 0
    for name, m_fn in mutants:
        try:
            _safety_oracle_asserts(m_fn)
        except AssertionError:
            killed += 1
        else:
            raise AssertionError(f"Mutant survived: {name}")
    return killed, len(mutants)


# ---------------------------------------------------------------------------
# 4. Load & Concurrency Testing (60 Concurrent Requests)
# ---------------------------------------------------------------------------
def run_load_concurrency_test(base_url: str, total_requests: int = 60, workers: int = 16) -> Dict[str, float]:
    endpoints = [
        ("GET", "/health", None),
        ("GET", "/api/meta", None),
        ("GET", "/api/regulatory/dhf", None),
        ("POST", "/api/physics/evaluate", {}),
        ("POST", "/api/signals/simulate", {"inject_artifact": False}),
        ("GET", "/api/benchmarks/run", None),
    ]
    latencies_ms: List[float] = []
    errors: List[str] = []

    def fire(idx: int) -> float:
        method, path, body = endpoints[idx % len(endpoints)]
        t0 = time.perf_counter()
        st, _raw, _hdr = http_req(base_url, method, path, body=body, timeout=20.0)
        dt = (time.perf_counter() - t0) * 1000.0
        if st != 200:
            raise RuntimeError(f"{method} {path} returned HTTP {st}")
        return dt

    wall_t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(fire, i) for i in range(total_requests)]
        for f in as_completed(futs):
            try:
                latencies_ms.append(f.result())
            except Exception as exc:  # noqa: BLE001
                errors.append(str(exc))
    wall_s = max(1e-6, time.perf_counter() - wall_t0)

    assert not errors, f"Concurrency errors ({len(errors)}/{total_requests}): {errors[:5]}"
    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95 = latencies_ms[min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)]
    rps = total_requests / wall_s
    return {"requests": total_requests, "errors": 0, "p50_ms": round(p50, 2), "p95_ms": round(p95, 2), "rps": round(rps, 1)}


# ---------------------------------------------------------------------------
# 5 & 6. Playwright Frontend E2E + UX/HCI Accessibility Audit (Desktop + Mobile)
# ---------------------------------------------------------------------------
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    meta_copy_forbidden = ["plain-english", "in plain english", "zero-know-how", "zero background", "no jargon"]
    summary: Dict[str, Any] = {"viewports": {}, "interactions_passed": 0, "hci_checks_passed": 0}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for vp_name, vp in [("desktop_1440x900", {"width": 1440, "height": 900}), ("mobile_390x844", {"width": 390, "height": 844})]:
                context = browser.new_context(viewport=vp)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errors.append(str(e)))

                # Audit Landing, Deck, and Dossier for zero overflow, zero errors, heading hierarchy, zero meta-copy
                for route in ["/", "/deck", "/dossier"]:
                    page.goto(f"{base_url}{route}", wait_until="networkidle")
                    overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                    assert overflow <= 2, f"{vp_name} {route} horizontal overflow: {overflow}px"
                    body_text = page.evaluate("document.body.innerText.toLowerCase()")
                    for phrase in meta_copy_forbidden:
                        assert phrase not in body_text, f"Residual meta-copy '{phrase}' found on {route}"
                    h1_count = page.locator("h1").count()
                    assert h1_count >= 1, f"Missing <h1> on {route}"
                    summary["hci_checks_passed"] += 1

                # Audit Live Workbench (/app)
                page.goto(f"{base_url}/app", wait_until="networkidle")

                # Overflow check
                overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert overflow <= 2, f"{vp_name} /app horizontal overflow: {overflow}px"
                summary["hci_checks_passed"] += 1

                # Meta-copy check
                body_text = page.evaluate("document.body.innerText.toLowerCase()")
                for phrase in meta_copy_forbidden:
                    assert phrase not in body_text, f"Residual meta-copy '{phrase}' found on /app"
                summary["hci_checks_passed"] += 1

                # Landmark & Heading Hierarchy check (h1 exists, no skipped heading levels)
                hci = page.evaluate(
                    """() => {
                        const mainCount = document.querySelectorAll('main').length;
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => Number(h.tagName[1]));
                        let skipped = [];
                        for (let i = 1; i < headings.length; i++) {
                            if (headings[i] > headings[i - 1] + 1) skipped.push([headings[i - 1], headings[i]]);
                        }
                        const svgs = Array.from(document.querySelectorAll('svg'));
                        const svgsMissingLabel = svgs.filter(s => !s.getAttribute('aria-label') && !s.getAttribute('aria-labelledby')).length;
                        const sections = Array.from(document.querySelectorAll('section[id]'));
                        const sectionsMissingLabel = sections.filter(s => !s.getAttribute('aria-label') && !s.getAttribute('aria-labelledby')).length;
                        const primaryBtns = Array.from(document.querySelectorAll('button.sd-btn, button.sd-pin'));
                        const smallBtns = primaryBtns.filter(b => b.getBoundingClientRect().height < 36).map(b => b.textContent.trim());
                        return { mainCount, headings, skipped, svgCount: svgs.length, svgsMissingLabel, sectionsMissingLabel, btnCount: primaryBtns.length, smallBtns };
                    }"""
                )
                assert hci["mainCount"] == 1, f"Expected 1 <main> landmark, got {hci['mainCount']}"
                assert hci["headings"] and hci["headings"][0] == 1, f"First heading must be h1, got {hci['headings']}"
                assert not hci["skipped"], f"Skipped heading levels on /app: {hci['skipped']}"
                assert hci["svgCount"] >= 4 and hci["svgsMissingLabel"] == 0, f"SVGs missing aria-label: {hci}"
                assert hci["sectionsMissingLabel"] == 0, f"Sections missing aria-label: {hci}"
                assert not hci["smallBtns"], f"Buttons below 36px tap-target height: {hci['smallBtns']}"
                summary["hci_checks_passed"] += 5

                # Keyboard focusability check
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT", "TEXTAREA"), f"Keyboard Tab focus failed: {focused_tag}"
                summary["hci_checks_passed"] += 1

                # Live backend buttons: Evaluate Parameters (SAFE) & Test Unsafe Hard-Block (CONFLICT · BLOCKED)
                page.get_by_role("button", name="Evaluate Parameters").click()
                page.wait_for_function("document.getElementById('phys-pill').textContent.includes('SAFE')", timeout=5000)
                summary["interactions_passed"] += 1

                page.get_by_role("button", name="Test Unsafe Hard-Block").click()
                page.wait_for_function("document.getElementById('phys-pill').textContent.includes('BLOCKED')", timeout=5000)
                phys_out = page.locator("#out-physics").inner_text()
                assert '"safe": false' in phys_out and "INERTIAL_CAVITATION_HEMORRHAGE" in phys_out
                summary["interactions_passed"] += 1

                # Simulate Clean Epoch
                page.get_by_role("button", name="Simulate Clean Epoch").click()
                page.wait_for_function("document.getElementById('out-pccp').textContent.includes('snr_db')", timeout=5000)
                summary["interactions_passed"] += 1

                # DHF Readiness, FDA Q-Sub & SAP, Unit Economics & CPT
                page.get_by_role("button", name="DHF Readiness").click()
                page.wait_for_function("document.getElementById('out-dhf').textContent.includes('overall_readiness_pct')", timeout=5000)
                page.get_by_role("button", name="FDA Q-Sub & SAP").click()
                page.wait_for_function("document.getElementById('out-dhf').textContent.includes('study_design')", timeout=5000)
                page.get_by_role("button", name="Unit Economics & CPT").click()
                page.wait_for_function("document.getElementById('out-dhf').textContent.includes('unit_economics')", timeout=5000)
                summary["interactions_passed"] += 3

                # Wave 1 Bespoke Cavitation Simulator presets
                page.locator("#bs-ex-fail").click()
                assert "MICRO-BLEED RISK" in page.locator("#bs-pill").inner_text()
                page.locator("#bs-ex-safe").click()
                assert "STABLE OPENING" in page.locator("#bs-pill").inner_text()
                summary["interactions_passed"] += 2

                # Wave 2 4-Stage Stepper + aria-pressed toggling
                step2 = page.locator("#w2-flow [data-w2-step='2']")
                step2.click()
                assert step2.get_attribute("aria-pressed") == "true"
                assert page.locator("#w2-flow [data-w2-step='0']").get_attribute("aria-pressed") == "false"
                assert "Payload Window" in page.locator("#w2-title").inner_text()
                summary["interactions_passed"] += 1

                # Wave 3 Buyer ROI Comparator + slider + aria-pressed toggling
                cmp1 = page.locator("#w3-roi [data-w3-cmp='1']")
                cmp1.click()
                assert cmp1.get_attribute("aria-pressed") == "true"
                assert page.locator("#w3-roi [data-w3-cmp='0']").get_attribute("aria-pressed") == "false"
                page.locator("#w3-vol").fill("80")
                page.locator("#w3-vol").dispatch_event("input")
                assert "80 patients / yr" in page.locator("#w3-vol-lbl").inner_text()
                summary["interactions_passed"] += 2

                # Post-interaction overflow check (ensure dynamic content didn't break layout)
                overflow_after = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_after <= 2, f"{vp_name} /app post-interaction overflow: {overflow_after}px"

                assert not console_errors, f"{vp_name} console errors: {console_errors}"
                assert not page_errors, f"{vp_name} page errors: {page_errors}"
                summary["viewports"][vp_name] = {
                    "overflow_px": overflow_after,
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "buttons_checked": hci["btnCount"],
                }
                context.close()
        finally:
            browser.close()

    return summary


def main() -> None:
    srv_mod = load_server_module()
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["SF_DATA_DIR"] = tmp
        app = srv_mod.build_app()
        httpd = app.build_http_server("127.0.0.1", 0)
        port = httpd.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            n_backend = run_backend_contract_tests(base_url)
            print(f"[PASS] 1. Backend API & Contract Tests: {n_backend}/{n_backend} checks passed")

            n_prop = run_property_based_fuzzing(base_url, srv_mod)
            print(f"[PASS] 2. Property-Based Fuzzing: {n_prop} seeded + adversarial cases (0 fail-open, 0 500s)")

            killed, total_m = run_mutation_tests(srv_mod)
            print(f"[PASS] 3. Mutation Testing: {killed}/{total_m} mutants killed ({100.0 * killed / total_m:.1f}%)")

            load_stats = run_load_concurrency_test(base_url, total_requests=60, workers=16)
            print(
                f"[PASS] 4. Load & Concurrency: {load_stats['requests']} reqs, "
                f"{load_stats['errors']} errors (0.0%), "
                f"p50={load_stats['p50_ms']}ms, p95={load_stats['p95_ms']}ms, "
                f"throughput={load_stats['rps']} req/s"
            )

            e2e = run_playwright_e2e_and_hci(base_url)
            print(
                f"[PASS] 5 & 6. Playwright E2E + UX/HCI (Desktop 1440px & Mobile 390px): "
                f"{e2e['interactions_passed']} interactions, {e2e['hci_checks_passed']} HCI checks, "
                f"viewports={json.dumps(e2e['viewports'])}"
            )
            print("[ALL PASS] barriersonix-bbb 6-dimension full suite completed with 100% PASS.")
        finally:
            httpd.shutdown()
            httpd.server_close()
            app.ledger.close()


if __name__ == "__main__":
    main()
