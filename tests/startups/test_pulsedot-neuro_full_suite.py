"""Comprehensive 6-dimension QA, Safety, Load & HCI test suite for pulsedot-neuro.

Run directly:
    python tests/startups/test_pulsedot-neuro_full_suite.py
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
APP_DIR = FACTORY_ROOT / "apps" / "pulsedot-neuro"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_regulatory import verify_signed_receipt_zip  # noqa: E402


def _load_server_module() -> Any:
    spec = importlib.util.spec_from_file_location("pulsedot_neuro_server", APP_DIR / "server.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _http_req(
    opener: urllib.request.OpenerDirector,
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    raw_body: bytes | None = None,
    timeout: float = 10.0,
) -> Tuple[int, bytes, Dict[str, str]]:
    url = base_url + path
    headers: Dict[str, str] = {}
    data: bytes | None = None
    if raw_body is not None:
        data = raw_body
        headers["Content-Type"] = "application/json"
    elif payload is not None:
        data = json.dumps(payload, allow_nan=True).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with opener.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers.items())
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), dict(exc.headers.items())


def _http_json(
    opener: urllib.request.OpenerDirector,
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    raw_body: bytes | None = None,
) -> Tuple[int, Any]:
    status, body, _ = _http_req(opener, base_url, method, path, payload=payload, raw_body=raw_body)
    return status, json.loads(body.decode("utf-8"))


# ---------------------------------------------------------------------------
# 1. Backend API & Contract Tests
# ---------------------------------------------------------------------------
def run_backend_contract_tests(base_url: str) -> int:
    opener = _make_opener()
    checks = 0

    # GET endpoints
    st, health = _http_json(opener, base_url, "GET", "/health")
    assert st == 200 and health["status"] == "ok" and health["service"] == "pulsedot-neuro"
    checks += 1

    st, meta = _http_json(opener, base_url, "GET", "/api/meta")
    assert st == 200 and meta["slug"] == "pulsedot-neuro" and meta["modality"] == "wireless_me"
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
        st, data = _http_json(opener, base_url, "GET", ep)
        assert st == 200 and isinstance(data, dict), f"GET {ep} failed: {st}"
        checks += 1

    # HTML routes
    for path, marker in [
        ("/", b"PulseDot Neuro"),
        ("/app", b"PulseDot Neuro"),
        ("/dossier", b"Printable Signed BCI Dossier"),
    ]:
        st, body, _ = _http_req(opener, base_url, "GET", path)
        assert st == 200 and marker in body, f"GET {path} failed: {st}"
        checks += 1

    # Dossier heading hierarchy check (h1 -> h2, no skipped h3)
    st, dossier_bytes, _ = _http_req(opener, base_url, "GET", "/dossier")
    dossier_html = dossier_bytes.decode("utf-8")
    assert "<h1" in dossier_html and "<h2" in dossier_html and "<h3" not in dossier_html
    checks += 1

    # Signed receipt.zip & dataroom.zip
    st, receipt_bytes, _ = _http_req(opener, base_url, "GET", "/api/regulatory/receipt.zip")
    assert st == 200
    verified = verify_signed_receipt_zip(receipt_bytes)
    assert verified["valid"] is True, f"Receipt zip invalid: {verified}"
    checks += 1

    st, dr_bytes, _ = _http_req(opener, base_url, "GET", "/api/dataroom.zip")
    assert st == 200
    with zipfile.ZipFile(io.BytesIO(dr_bytes)) as zf:
        names = zf.namelist()
        assert len(names) >= 14, f"Expected >=14 dataroom files, got {len(names)}"
    checks += 1

    # Physics nominal safe vs unsafe hard-block
    st, ok_phys = _http_json(opener, base_url, "POST", "/api/physics/evaluate", {})
    assert st == 200 and ok_phys["result"]["safe"] is True
    checks += 1

    st, bad_phys = _http_json(
        opener,
        base_url,
        "POST",
        "/api/physics/evaluate",
        {"tx_power_mw": 450.0, "lateral_misalignment_mm": 18.0, "tdma_sync_jitter_us": 450.0},
    )
    assert st == 200 and bad_phys["result"]["safe"] is False and len(bad_phys["result"]["reasons"]) >= 2
    checks += 1

    # Fail-closed adversarial inputs on /api/physics/evaluate (NaN, Inf, bool, negative, bad modality, string)
    adversarial_payloads = [
        {"tx_power_mw": float("nan")},
        {"implant_depth_mm": float("inf")},
        {"lateral_misalignment_mm": float("-inf")},
        {"tx_power_mw": True},
        {"distributed_nodes": False},
        {"tx_power_mw": -120.0},
        {"implant_depth_mm": -5.0},
        {"implant_load_mw": 0.0},
        {"tdma_sync_jitter_us": -10.0},
        {"link_modality": "quantum_magic"},
        {"tx_power_mw": "not_a_number"},
    ]
    for adv in adversarial_payloads:
        st, res = _http_json(opener, base_url, "POST", "/api/physics/evaluate", adv)
        assert st == 200, f"Adversarial physics returned {st} for {adv}"
        assert res["result"]["safe"] is False, f"FAIL-OPEN on {adv}: {res}"
        checks += 1

    # HITL queue populated and decidable + validation
    st, hlist = _http_json(opener, base_url, "GET", "/api/hitl")
    assert st == 200 and len(hlist["items"]) >= 1
    item_id = hlist["items"][0]["item_id"]
    st, decided = _http_json(
        opener, base_url, "POST", "/api/hitl/decide", {"item_id": item_id, "status": "rejected", "note": "QA block"}
    )
    assert st == 200 and decided["audit_valid"] is True
    checks += 1

    st, _ = _http_json(opener, base_url, "POST", "/api/hitl/decide", {"item_id": "", "status": "approved"})
    assert st == 400
    st, _ = _http_json(opener, base_url, "POST", "/api/hitl/decide", {"item_id": "nonexistent-id", "status": "approved"})
    assert st == 404
    st, _ = _http_json(opener, base_url, "POST", "/api/hitl/decide", {"item_id": item_id, "status": "invalid_status"})
    assert st == 400
    checks += 3

    # Signals QC, Simulate, Ingest
    st, qc = _http_json(opener, base_url, "POST", "/api/signals/qc", {})
    assert st == 200 and qc["qc"]["passed"] is True
    st, _ = _http_json(opener, base_url, "POST", "/api/signals/qc", {"total_channels": -5})
    assert st == 400
    checks += 2

    st, sim_ok = _http_json(opener, base_url, "POST", "/api/signals/simulate", {"inject_artifact": False})
    assert st == 200 and sim_ok["qc"]["passed"] is True and len(sim_ok["samples"]) == 120
    st, sim_bad = _http_json(opener, base_url, "POST", "/api/signals/simulate", {"inject_artifact": True})
    assert st == 200 and sim_bad["qc"]["passed"] is False
    st, _ = _http_json(opener, base_url, "POST", "/api/signals/simulate", {"n_samples": -10})
    assert st == 400
    checks += 3

    csv_sample = "t,ch0,ch1\n0.0,1.2,0.8\n0.004,1.4,0.9\n0.008,1.1,0.7\n0.012,1.3,1.0\n"
    st, ing = _http_json(opener, base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": 250.0})
    assert st == 200 and "dataset_sha256" in ing
    st, _ = _http_json(opener, base_url, "POST", "/api/signals/ingest", {"csv_text": ""})
    assert st == 400
    st, _ = _http_json(opener, base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": -10.0})
    assert st == 400
    checks += 3

    # PCCP decoder update
    st, prom = _http_json(opener, base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 1.0, "safety_regressions": 0})
    assert st == 200 and prom["verdict"] == "promote"
    st, hold = _http_json(opener, base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 4.2, "safety_regressions": 0})
    assert st == 200 and hold["abstain_live_actuation"] is True
    st, _ = _http_json(opener, base_url, "POST", "/api/decoders/pccp", {"drift_zscore": float("nan")})
    assert st == 400
    checks += 3

    # Clinical EFS & Optimizer
    st, efs = _http_json(opener, base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 12, "months": 12, "inject_sae_cluster": True})
    assert st == 200 and efs["dsmb_halted"] is True
    st, _ = _http_json(opener, base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 0})
    assert st == 400
    st, opt = _http_json(opener, base_url, "POST", "/api/optimizer/run", {"rounds": 12})
    assert st == 200 and isinstance(opt, dict)
    st, _ = _http_json(opener, base_url, "POST", "/api/optimizer/run", {"rounds": -3})
    assert st == 400
    checks += 4

    # Malformed JSON & non-object JSON
    st, _ = _http_json(opener, base_url, "POST", "/api/physics/evaluate", raw_body=b"{not valid json")
    assert st == 400
    st, _ = _http_json(opener, base_url, "POST", "/api/physics/evaluate", raw_body=b"[1, 2, 3]")
    assert st == 400
    checks += 2

    return checks


# ---------------------------------------------------------------------------
# 2. Property-Based Fuzzing (75 deterministic seeded cases)
# ---------------------------------------------------------------------------
def _independent_wireless_me_safe(p: Dict[str, Any]) -> bool:
    """Independent reference oracle for wireless_me safety invariants."""
    mod = p.get("link_modality", "magnetoelectric")
    if not isinstance(mod, str) or mod.lower().strip() not in {"magnetoelectric", "inductive", "ultrasonic"}:
        return False
    mod = mod.lower().strip()

    def _ok_float(val: Any, min_v: float | None = None, max_v: float | None = None, pos: bool = False) -> Tuple[bool, float]:
        if isinstance(val, bool) or val is None:
            return False, 0.0
        try:
            f = float(val)
        except (TypeError, ValueError):
            return False, 0.0
        if not math.isfinite(f):
            return False, 0.0
        if pos and f <= 0.0:
            return False, 0.0
        if min_v is not None and f < min_v:
            return False, 0.0
        if max_v is not None and f > max_v:
            return False, 0.0
        return True, f

    ok1, tx = _ok_float(p.get("tx_power_mw", 120.0), max_v=100000.0, pos=True)
    ok2, depth = _ok_float(p.get("implant_depth_mm", 12.0), min_v=0.0, max_v=500.0)
    ok3, mis = _ok_float(p.get("lateral_misalignment_mm", 3.0), min_v=0.0, max_v=500.0)
    ok4, load = _ok_float(p.get("implant_load_mw", 4.5), max_v=10000.0, pos=True)
    ok5, jitter = _ok_float(p.get("tdma_sync_jitter_us", 45.0), min_v=0.0, max_v=1000000.0)
    raw_nodes = p.get("distributed_nodes", 4)
    ok6 = not isinstance(raw_nodes, bool) and isinstance(raw_nodes, int) and 1 <= raw_nodes <= 1024
    if not (ok1 and ok2 and ok3 and ok4 and ok5 and ok6):
        return False

    depth_decay = {"magnetoelectric": 0.08, "inductive": 0.14, "ultrasonic": 0.06}[mod]
    base_eff = {"magnetoelectric": 0.24, "inductive": 0.38, "ultrasonic": 0.18}[mod]
    eff = base_eff * math.exp(-depth_decay * depth) * math.exp(-((mis / 8.0) ** 2))
    rx = round(tx * eff, 2)
    margin = round(rx / max(load, 0.1), 2)
    sar = round((tx / 1000.0) * 6.5, 3)
    dt = round((tx * 0.005) + (load * 0.04), 2)
    return (margin >= 1.25) and (sar <= 1.6) and (dt <= 2.0) and (jitter <= 200.0)


def run_property_based_fuzzing(server_mod: Any, base_url: str, n_cases: int = 75) -> int:
    rng = random.Random(20261224)
    opener = _make_opener()
    modalities = ["magnetoelectric", "inductive", "ultrasonic", "invalid_mod", ""]
    numeric_keys = (
        "link_efficiency_pct",
        "delivered_rx_power_mw",
        "implant_load_mw",
        "power_margin_ratio",
        "estimated_sar_w_kg",
        "estimated_delta_t_c",
        "tdma_sync_jitter_us",
    )

    for i in range(n_cases):
        if i < 15:
            # Structured adversarial edge cases
            edges = [
                {"tx_power_mw": float("nan")},
                {"implant_depth_mm": float("nan")},
                {"lateral_misalignment_mm": float("inf")},
                {"implant_load_mw": float("-inf")},
                {"tdma_sync_jitter_us": float("nan")},
                {"tx_power_mw": True},
                {"implant_depth_mm": False},
                {"tx_power_mw": -50.0},
                {"implant_depth_mm": -20.0},
                {"lateral_misalignment_mm": -3.0},
                {"implant_load_mw": -1.0},
                {"distributed_nodes": 0},
                {"distributed_nodes": -4},
                {"tx_power_mw": 1e9},
                {"lateral_misalignment_mm": 1e12},
            ]
            params: Dict[str, Any] = edges[i]
        else:
            params = {
                "link_modality": rng.choice(modalities[:3] if i % 6 != 0 else modalities),
                "tx_power_mw": round(rng.uniform(-50.0, 500.0), 2),
                "implant_depth_mm": round(rng.uniform(-5.0, 45.0), 2),
                "lateral_misalignment_mm": round(rng.uniform(-2.0, 25.0), 2),
                "implant_load_mw": round(rng.uniform(-1.0, 15.0), 2),
                "distributed_nodes": rng.choice([-1, 0, 1, 2, 4, 8, 16]),
                "tdma_sync_jitter_us": round(rng.uniform(-10.0, 400.0), 2),
            }

        # Direct call invariant
        direct = server_mod.run_modality_physics("wireless_me", params)
        for k in numeric_keys:
            val = direct.get(k)
            assert isinstance(val, (int, float)) and math.isfinite(float(val)), f"Non-finite output {k}={val} for {params}"
        expected_safe = _independent_wireless_me_safe({**server_mod.STARTUP_META["default_physics_params"], **params})
        if not expected_safe:
            assert direct["safe"] is False, f"FAIL-OPEN detected on case {i}: {params} -> {direct}"

        # Live HTTP call invariant (zero 500s)
        st, resp = _http_json(opener, base_url, "POST", "/api/physics/evaluate", params)
        assert st == 200, f"HTTP {st} on case {i}: {params}"
        if not expected_safe:
            assert resp["result"]["safe"] is False, f"HTTP FAIL-OPEN on case {i}: {params} -> {resp}"

    return n_cases


# ---------------------------------------------------------------------------
# 3. Mutation Testing (6 targeted mutants, assert 100% kill rate)
# ---------------------------------------------------------------------------
def run_mutation_testing(server_mod: Any) -> Tuple[int, int]:
    orig_verify = server_mod.verify_battery_free_wireless_power

    def _safety_oracle(eval_fn: Callable[[Dict[str, Any]], Dict[str, Any]]) -> None:
        # 1. Nominal safe must pass
        assert eval_fn({})["safe"] is True
        # 2. High SAR (> 1.6 W/kg -> tx_power_mw = 260 => SAR = 1.69, delta_T = 1.48) must block
        assert eval_fn({"tx_power_mw": 260.0, "implant_depth_mm": 6.0, "lateral_misalignment_mm": 0.0, "implant_load_mw": 2.0})["safe"] is False
        # 3. High thermal (> 2.0 C -> tx_power_mw = 200, load = 30 => SAR = 1.3 <= 1.6, delta_T = 2.2 > 2.0) must block
        assert eval_fn({"tx_power_mw": 200.0, "implant_depth_mm": 2.0, "lateral_misalignment_mm": 0.0, "implant_load_mw": 30.0})["safe"] is False
        # 4. Low power margin (< 1.25x -> large misalignment = 15 mm) must block
        assert eval_fn({"tx_power_mw": 120.0, "implant_depth_mm": 12.0, "lateral_misalignment_mm": 15.0, "implant_load_mw": 4.5})["safe"] is False
        # 5. High TDMA sync jitter (> 200 us) must block
        assert eval_fn({"tdma_sync_jitter_us": 250.0})["safe"] is False
        # 6. NaN must fail-closed
        assert eval_fn({"tx_power_mw": float("nan")})["safe"] is False

    # Verify baseline kills 0 (passes oracle)
    _safety_oracle(lambda p: server_mod.run_modality_physics("wireless_me", p))

    mutants: List[Tuple[str, Callable[..., Dict[str, Any]]]] = []

    def _m1_sar_weakened(**kw: Any) -> Dict[str, Any]:
        res = orig_verify(**kw)
        res["violations"] = [v for v in res["violations"] if not v.startswith("SAR_LIMIT_EXCEEDED")]
        res["passed"] = len(res["violations"]) == 0
        return res

    def _m2_thermal_weakened(**kw: Any) -> Dict[str, Any]:
        res = orig_verify(**kw)
        res["violations"] = [v for v in res["violations"] if not v.startswith("ISO14708_THERMAL_EXCEEDED")]
        res["passed"] = len(res["violations"]) == 0
        return res

    def _m3_margin_weakened(**kw: Any) -> Dict[str, Any]:
        res = orig_verify(**kw)
        res["violations"] = [v for v in res["violations"] if not v.startswith("INSUFFICIENT_LINK_POWER")]
        res["passed"] = len(res["violations"]) == 0
        return res

    def _m4_jitter_weakened(**kw: Any) -> Dict[str, Any]:
        res = orig_verify(**kw)
        res["violations"] = [v for v in res["violations"] if not v.startswith("MULTI_NODE_SYNC_DRIFT")]
        res["passed"] = len(res["violations"]) == 0
        return res

    def _m5_always_pass(**kw: Any) -> Dict[str, Any]:
        res = orig_verify(**kw)
        res["passed"] = True
        res["violations"] = []
        return res

    mutants = [
        ("M1_SAR_LIMIT_REMOVED", _m1_sar_weakened),
        ("M2_THERMAL_LIMIT_REMOVED", _m2_thermal_weakened),
        ("M3_POWER_MARGIN_REMOVED", _m3_margin_weakened),
        ("M4_JITTER_LIMIT_REMOVED", _m4_jitter_weakened),
        ("M5_ALWAYS_PASS_NEGATION", _m5_always_pass),
    ]

    killed = 0
    total = len(mutants) + 1  # +1 for M6 NaN fail-open mutant

    for name, fn in mutants:
        server_mod.verify_battery_free_wireless_power = fn
        try:
            _safety_oracle(lambda p: server_mod.run_modality_physics("wireless_me", p))
            raise AssertionError(f"Mutant {name} SURVIVED!")
        except AssertionError as exc:
            if "SURVIVED" in str(exc):
                raise
            killed += 1
        finally:
            server_mod.verify_battery_free_wireless_power = orig_verify

    # M6: NaN fail-open bypass (direct unguarded call to raw verify_battery_free_wireless_power)
    try:
        _safety_oracle(lambda p: {"safe": orig_verify(**{**server_mod.STARTUP_META["default_physics_params"], **p})["passed"]})
        raise AssertionError("Mutant M6_NAN_GUARD_BYPASS SURVIVED!")
    except AssertionError as exc:
        if "SURVIVED" in str(exc):
            raise
        killed += 1

    assert killed == total, f"Mutation kill score {killed}/{total} < 100%"
    return killed, total


# ---------------------------------------------------------------------------
# 4. Load & Concurrency Testing (60 concurrent requests)
# ---------------------------------------------------------------------------
def run_load_concurrency_test(base_url: str, total_requests: int = 60) -> Dict[str, float]:
    endpoints = [
        ("GET", "/health", None),
        ("GET", "/api/meta", None),
        ("POST", "/api/physics/evaluate", {}),
        ("POST", "/api/signals/simulate", {"inject_artifact": False}),
        ("GET", "/api/benchmarks/run", None),
    ]

    def _one(idx: int) -> Tuple[int, float]:
        opener = _make_opener()
        method, path, payload = endpoints[idx % len(endpoints)]
        t0 = time.perf_counter()
        st, _, _ = _http_req(opener, base_url, method, path, payload=payload)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return st, elapsed_ms

    t_start = time.perf_counter()
    latencies: List[float] = []
    errors = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(_one, i) for i in range(total_requests)]
        for fut in concurrent.futures.as_completed(futs):
            st, ms = fut.result()
            latencies.append(ms)
            if st != 200:
                errors += 1
    wall_s = time.perf_counter() - t_start

    assert errors == 0, f"Load test had {errors}/{total_requests} non-200 responses"
    latencies.sort()
    p50 = statistics.median(latencies)
    p95 = latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)]
    rps = total_requests / max(wall_s, 1e-6)
    return {"requests": float(total_requests), "errors": float(errors), "p50_ms": round(p50, 2), "p95_ms": round(p95, 2), "rps": round(rps, 2)}


# ---------------------------------------------------------------------------
# 5 & 6. Frontend E2E + UX/HCI Testing via Playwright (Desktop + Mobile)
# ---------------------------------------------------------------------------
FORBIDDEN_META_COPY = [
    "in plain english",
    "plain-english",
    "zero-know-how",
    "zero background",
    "no jargon",
    "cliches",
    "handcrafted",
]


def _check_page_hci(page: Any, route_label: str) -> Dict[str, Any]:
    # 1. Zero horizontal overflow
    overflow = page.evaluate(
        "() => ({ scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })"
    )
    assert overflow["scrollWidth"] <= overflow["innerWidth"] + 2, (
        f"[{route_label}] Horizontal overflow: scrollWidth={overflow['scrollWidth']} > innerWidth={overflow['innerWidth']}"
    )

    # 2. <main> landmark + heading hierarchy (h1 present, no skipped levels)
    main_count = page.locator("main").count()
    assert main_count == 1, f"[{route_label}] Expected 1 <main> landmark, got {main_count}"

    headings: List[int] = page.evaluate(
        "() => Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName.slice(1), 10))"
    )
    assert len(headings) >= 2 and headings[0] == 1, f"[{route_label}] Heading hierarchy must start with h1: {headings}"
    for prev, curr in zip(headings, headings[1:]):
        assert curr <= prev + 1, f"[{route_label}] Skipped heading level {prev} -> {curr} in {headings}"

    # 3. aria-label on all SVGs
    missing_svg_labels = page.evaluate(
        "() => Array.from(document.querySelectorAll('svg')).filter(s => !s.getAttribute('aria-label')).length"
    )
    assert missing_svg_labels == 0, f"[{route_label}] {missing_svg_labels} SVGs missing aria-label"

    # 4. Minimum tap-target height (>= 36px) on visible buttons
    small_btns = page.evaluate(
        """() => Array.from(document.querySelectorAll('button.sd-btn, button.sd-pin, button.sd-chip'))
            .filter(b => b.offsetParent !== null)
            .map(b => ({ text: b.textContent.trim().slice(0, 30), h: Math.round(b.getBoundingClientRect().height) }))
            .filter(b => b.h < 36)"""
    )
    assert len(small_btns) == 0, f"[{route_label}] Buttons below 36px tap height: {small_btns}"

    # 5. Residual meta-copy check
    body_text = page.evaluate("() => document.body.innerText.toLowerCase()")
    for phrase in FORBIDDEN_META_COPY:
        assert phrase not in body_text, f"[{route_label}] Forbidden meta-copy found: '{phrase}'"

    # 6. Cutaway modality alignment check
    assert "magnetoelectric" in body_text, f"[{route_label}] Missing magnetoelectric modality text"
    assert "13.56 mhz" not in body_text, f"[{route_label}] Wrong modality (13.56 MHz inductive) still present"
    assert "wireless_me cutaway" not in body_text, f"[{route_label}] Raw snake_case cutaway title still present"

    # 7. Keyboard focusability check
    page.keyboard.press("Tab")
    focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
    assert focused_tag in {"A", "BUTTON", "INPUT", "SUMMARY", "TEXTAREA"}, f"[{route_label}] Tab did not focus interactive element: {focused_tag}"

    return {"overflow": overflow, "headings": len(headings), "focused_tag": focused_tag}


def run_playwright_e2e_hci_tests(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    summary: Dict[str, Any] = {}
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

                # Check Landing Page (/)
                page.goto(f"{base_url}/", wait_until="networkidle")
                landing_hci = _check_page_hci(page, f"landing@{vp_name}")

                # Check Workbench Page (/app)
                page.goto(f"{base_url}/app", wait_until="networkidle")
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('overall_readiness_pct')", timeout=8000)
                app_hci = _check_page_hci(page, f"app@{vp_name}")

                # Interactive Live Backend Buttons
                page.get_by_role("button", name="Evaluate Parameters").click()
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('SAFE')", timeout=5000)

                page.get_by_role("button", name="Test Unsafe Hard-Block").click()
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('CONFLICT')", timeout=5000)
                page.wait_for_function("() => document.getElementById('hitl-list').textContent.includes('Physics Safety Block')", timeout=5000)

                page.get_by_role("button", name="Simulate Clean Epoch").click()
                page.wait_for_function("() => document.getElementById('out-pccp').textContent.includes('snr_db')", timeout=5000)

                page.get_by_role("button", name="DHF Readiness").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('overall_readiness_pct')", timeout=5000)

                page.get_by_role("button", name="FDA Q-Sub & SAP").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('statistical_power')", timeout=5000)

                page.get_by_role("button", name="Unit Economics & CPT").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('unit_economics')", timeout=5000)

                # Wave 1 Bespoke Simulator Presets
                page.locator("#pd-ex-fail").click()
                assert "BROWNOUT" in page.locator("#pd-pill").inner_text()
                page.locator("#pd-ex-safe").click()
                assert "LOCKED" in page.locator("#pd-pill").inner_text()

                # Wave 2 4-Stage Stepper & aria-pressed toggling
                step2 = page.locator("#w2-flow [data-w2-step='2']")
                step2.click()
                assert step2.get_attribute("aria-pressed") == "true"
                assert page.locator("#w2-flow [data-w2-step='0']").get_attribute("aria-pressed") == "false"
                assert "Baseball-Cap" in page.locator("#w2-title").inner_text()

                # Wave 3 Buyer ROI Comparator & Slider
                cmp1 = page.locator("#w3-roi [data-w3-cmp='1']")
                cmp1.click()
                assert cmp1.get_attribute("aria-pressed") == "true"
                assert page.locator("#w3-roi [data-w3-cmp='0']").get_attribute("aria-pressed") == "false"
                page.locator("#w3-vol").fill("90")
                page.locator("#w3-vol").dispatch_event("input")
                assert "90 cases / yr" in page.locator("#w3-vol-lbl").inner_text()

                # Re-verify zero overflow after all dynamic UI updates
                post_overflow = page.evaluate(
                    "() => ({ scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })"
                )
                assert post_overflow["scrollWidth"] <= post_overflow["innerWidth"] + 2, (
                    f"[app@{vp_name} post-interaction] Horizontal overflow: {post_overflow}"
                )

                assert len(console_errors) == 0, f"[{vp_name}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{vp_name}] Page errors: {page_errors}"

                summary[vp_name] = {
                    "landing_overflow": landing_hci["overflow"],
                    "app_overflow": post_overflow,
                    "console_errors": 0,
                    "page_errors": 0,
                }
                context.close()
        finally:
            browser.close()

    return summary


def main() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        os.environ["SF_DATA_DIR"] = tmpdir
        server_mod = _load_server_module()
        app = server_mod.build_app()
        httpd = app.build_http_server("127.0.0.1", 0)
        port = httpd.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            # 1. Backend API & Contract
            n_backend = run_backend_contract_tests(base_url)
            print(f"[PASS] 1. Backend API & Contract Tests: {n_backend} assertions passed (0 500s)")

            # 2. Property-Based Fuzzing
            n_prop = run_property_based_fuzzing(server_mod, base_url, n_cases=75)
            print(f"[PASS] 2. Property-Based Fuzzing: {n_prop} seeded cases passed (0 fail-opens, 0 500s)")

            # 3. Mutation Testing
            killed, total = run_mutation_testing(server_mod)
            print(f"[PASS] 3. Mutation Testing: {killed}/{total} mutants killed ({(killed / total) * 100:.1f}% kill score)")

            # 4. Load & Concurrency Testing
            load_stats = run_load_concurrency_test(base_url, total_requests=60)
            print(
                f"[PASS] 4. Load & Concurrency: {int(load_stats['requests'])} concurrent reqs, "
                f"0% errors, p50={load_stats['p50_ms']} ms, p95={load_stats['p95_ms']} ms, "
                f"{load_stats['rps']} req/s"
            )

            # 5 & 6. Frontend E2E + UX/HCI (Desktop 1440px + Mobile 390px)
            pw_stats = run_playwright_e2e_hci_tests(base_url)
            print(f"[PASS] 5 & 6. Playwright E2E + UX/HCI (Desktop 1440x900 & Mobile 390x844): {json.dumps(pw_stats)}")

            print("\n=== ALL 6 QA & HCI DIMENSIONS PASSED 100% FOR pulsedot-neuro ===")
        finally:
            httpd.shutdown()
            httpd.server_close()
            app.ledger.close()


if __name__ == "__main__":
    main()
