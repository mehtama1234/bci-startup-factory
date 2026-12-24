"""Comprehensive 6-dimension QA, Security, Load, and HCI E2E Suite for sonofocus-os."""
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
APP_DIR = FACTORY_ROOT / "apps" / "sonofocus-os"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_regulatory import verify_signed_receipt_zip

# Loopback opener bypassing any local HTTP proxies
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

META_COPY_RE = re.compile(
    r"(plain[\s-]english|zero[\s-]know[\s-]how|zero[\s-]background|no[\s-]jargon|clich[eé]s)",
    re.IGNORECASE,
)


def _load_server_module():
    spec = importlib.util.spec_from_file_location("srv_sonofocus_os_suite", APP_DIR / "server.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, bytes, Dict[str, str]]:
    url = f"{base_url}{path}"
    req_headers = {"Accept": "*/*"}
    if headers:
        req_headers.update(headers)
    data = None
    if raw_bytes is not None:
        data = raw_bytes
        req_headers.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = json.dumps(body, allow_nan=True).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers.items())
    except urllib.error.HTTPError as err:
        return err.code, err.read(), dict(err.headers.items())


def _http_json(base_url: str, method: str, path: str, body: Any = None) -> Tuple[int, Any]:
    st, raw, _ = _http_req(base_url, method, path, body=body)
    return st, json.loads(raw.decode("utf-8"))


# ---------------------------------------------------------------------------
# 1. Backend API & Contract Tests
# ---------------------------------------------------------------------------
def run_backend_contract_tests(base_url: str) -> int:
    checks = 0

    # HTML pages
    for page, marker in [
        ("/", b"SonoFocus OS"),
        ("/app", b"SonoFocus OS"),
        ("/deck", b"SonoFocus OS"),
        ("/dossier", b"Printable Signed BCI Dossier"),
    ]:
        st, raw, _ = _http_req(base_url, "GET", page)
        assert st == 200 and marker in raw, f"GET {page} failed: status={st}"
        checks += 1

    # Meta
    st, meta = _http_json(base_url, "GET", "/api/meta")
    assert st == 200 and meta["slug"] == "sonofocus-os" and meta["modality"] == "tfus"
    checks += 1

    # Physics nominal (safe) and unsafe (hard-blocked)
    st, ok = _http_json(base_url, "POST", "/api/physics/evaluate", {})
    assert st == 200 and ok["result"]["safe"] is True, f"Nominal physics failed: {ok}"
    checks += 1

    st, bad = _http_json(
        base_url,
        "POST",
        "/api/physics/evaluate",
        {"frequency_mhz": 0.5, "free_field_pnp_mpa": 6.0, "duty_cycle_pct": 50.0, "skull_thickness_mm": 6.5, "pulse_duration_s": 2.0},
    )
    assert st == 200 and bad["result"]["safe"] is False and len(bad["result"]["reasons"]) >= 1
    checks += 1

    # Physics fail-closed boundary & malformed values (NaN, Inf, bool, string, negative, zero)
    bad_physics_payloads = [
        {"frequency_mhz": float("nan")},
        {"free_field_pnp_mpa": float("nan")},
        {"skull_thickness_mm": float("nan")},
        {"pulse_duration_s": float("nan")},
        {"frequency_mhz": float("inf")},
        {"free_field_pnp_mpa": float("inf")},
        {"duty_cycle_pct": float("nan")},
        {"frequency_mhz": True},
        {"free_field_pnp_mpa": False},
        {"frequency_mhz": "not-a-number"},
        {"frequency_mhz": -0.5},
        {"frequency_mhz": 0.0},
        {"free_field_pnp_mpa": -1.0},
        {"duty_cycle_pct": 0.0},
        {"duty_cycle_pct": 120.0},
        {"skull_thickness_mm": -5.0},
        {"pulse_duration_s": -1.0},
    ]
    for p in bad_physics_payloads:
        st, resp = _http_json(base_url, "POST", "/api/physics/evaluate", p)
        assert st == 400, f"Expected 400 for invalid physics payload {p}, got {st}: {resp}"
        assert resp.get("safe") is False, f"Invalid physics payload must return safe=False: {p} -> {resp}"
        checks += 1

    # Signals QC (valid + invalid)
    st, qc = _http_json(base_url, "POST", "/api/signals/qc", {})
    assert st == 200 and qc["qc"]["passed"] is True and qc["latency"]["within_budget"] is True
    checks += 1
    st, qc_bad = _http_json(base_url, "POST", "/api/signals/qc", {"total_channels": -4, "cardiac_snr_db": float("nan")})
    assert st == 400, f"Expected 400 for invalid signals/qc, got {st}: {qc_bad}"
    checks += 1

    # Signals simulate (clean, artifact, invalid)
    st, sim_ok = _http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False, "n_samples": 120})
    assert st == 200 and sim_ok["qc"]["passed"] is True and len(sim_ok["samples"]) == 120
    checks += 1
    st, sim_bad = _http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": True})
    assert st == 200 and sim_bad["qc"]["passed"] is False
    checks += 1
    st, sim_err = _http_json(base_url, "POST", "/api/signals/simulate", {"n_samples": -10})
    assert st == 400, f"Expected 400 for invalid n_samples, got {st}"
    checks += 1

    # Signals ingest (valid CSV, empty CSV, invalid rate)
    csv_sample = "t,ch1,ch2\n0.000,1.2,-0.5\n0.004,1.5,-0.3\n0.008,0.9,0.2\n0.012,1.1,-0.1\n"
    st, ing = _http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": 250.0})
    assert st == 200 and "dataset_sha256" in ing
    checks += 1
    st, ing_empty = _http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": ""})
    assert st == 400
    checks += 1
    st, ing_bad_sr = _http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": -100})
    assert st == 400
    checks += 1

    # PCCP decoder (promote, high-drift abstain, NaN fail-closed)
    st, prom = _http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 1.0, "safety_regressions": 0})
    assert st == 200 and prom["verdict"] == "promote"
    checks += 1
    st, hold = _http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 4.2, "safety_regressions": 0})
    assert st == 200 and hold["abstain_live_actuation"] is True
    checks += 1
    st, pccp_nan = _http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": float("nan")})
    assert st == 400, f"NaN drift_zscore must be rejected with 400, got {st}: {pccp_nan}"
    checks += 1

    # Regulatory, benchmarks, economics, IP, ops, security, org, hardware, ethics
    for ep, key in [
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
        st, payload = _http_json(base_url, "GET", ep)
        assert st == 200 and key in payload, f"GET {ep} failed: {st} {payload}"
        checks += 1

    # Clinical EFS & Optimizer
    st, efs_ok = _http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 10, "months": 12, "inject_sae_cluster": False})
    assert st == 200 and efs_ok["dsmb_halted"] is False
    checks += 1
    st, efs_halt = _http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 10, "months": 12, "inject_sae_cluster": True})
    assert st == 200 and efs_halt["dsmb_halted"] is True
    checks += 1
    st, efs_bad = _http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": -5})
    assert st == 400
    checks += 1

    st, opt = _http_json(base_url, "POST", "/api/optimizer/run", {"rounds": 12})
    assert st == 200 and "pareto_frontier" in opt
    checks += 1
    st, opt_bad = _http_json(base_url, "POST", "/api/optimizer/run", {"rounds": -1})
    assert st == 400
    checks += 1

    # HITL list & decide + 404 + invalid status
    st, hlist = _http_json(base_url, "GET", "/api/hitl")
    assert st == 200 and len(hlist["items"]) >= 1
    item_id = hlist["items"][0]["item_id"]
    st, dec = _http_json(base_url, "POST", "/api/hitl/decide", {"item_id": item_id, "status": "rejected", "note": "QA test signoff"})
    assert st == 200 and dec["audit_valid"] is True
    checks += 1
    st, dec404 = _http_json(base_url, "POST", "/api/hitl/decide", {"item_id": "nonexistent-id-xyz", "status": "approved"})
    assert st == 404
    checks += 1
    st, dec400 = _http_json(base_url, "POST", "/api/hitl/decide", {"item_id": item_id, "status": "invalid_state"})
    assert st == 400
    checks += 1

    # Signed receipt zip & 14-doc dataroom zip
    st, receipt_bytes, _ = _http_req(base_url, "GET", "/api/regulatory/receipt.zip")
    assert st == 200
    verified = verify_signed_receipt_zip(receipt_bytes)
    assert verified["valid"] is True, f"Signed receipt invalid: {verified}"
    checks += 1

    st, dr_bytes, _ = _http_req(base_url, "GET", "/api/dataroom.zip")
    assert st == 200
    with zipfile.ZipFile(io.BytesIO(dr_bytes), "r") as zf:
        names = zf.namelist()
        assert len(names) >= 14, f"Expected >= 14 files in dataroom.zip, got {len(names)}"
    checks += 1

    # Malformed JSON / non-object JSON / 404 route
    st, _, _ = _http_req(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"{malformed json")
    assert st == 400
    checks += 1
    st, _, _ = _http_req(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"[1, 2, 3]")
    assert st == 400
    checks += 1
    st, _, _ = _http_req(base_url, "GET", "/api/does-not-exist")
    assert st == 404
    checks += 1

    return checks


# ---------------------------------------------------------------------------
# 2. Property-Based Testing (70 deterministic seeded fuzz cases)
# ---------------------------------------------------------------------------
def _tfus_oracle_unsafe(
    frequency_mhz: float,
    free_field_pnp_mpa: float,
    duty_cycle_pct: float,
    skull_thickness_mm: float,
    pulse_duration_s: float,
) -> bool:
    attenuation_db = 13.0 * (skull_thickness_mm / 10.0) * (frequency_mhz ** 1.1)
    transmission_ratio = 10.0 ** (-attenuation_db / 20.0)
    derated_pnp = free_field_pnp_mpa * transmission_ratio
    mi = derated_pnp / math.sqrt(frequency_mhz)
    brain_z = 1.55
    isppa = ((derated_pnp ** 2) / (2.0 * brain_z)) * 100.0
    ispta = isppa * (duty_cycle_pct / 100.0) * 1000.0
    absorbed = max(0.0, 1.0 - transmission_ratio ** 2)
    free_ispta = ((free_field_pnp_mpa ** 2) / (2.0 * brain_z)) * 100.0 * (duty_cycle_pct / 100.0)
    skull_dt = free_ispta * absorbed * min(pulse_duration_s, 10.0) * 0.42
    return (mi > 1.9) or (ispta > 720.0) or (skull_dt > 2.0)


def run_property_based_tests(base_url: str) -> int:
    rng = random.Random(20261224)
    total_cases = 0

    # 55 randomized valid-domain cases
    for _ in range(55):
        payload = {
            "frequency_mhz": round(rng.uniform(0.15, 2.5), 3),
            "free_field_pnp_mpa": round(rng.uniform(0.1, 14.0), 3),
            "duty_cycle_pct": round(rng.uniform(0.5, 100.0), 2),
            "skull_thickness_mm": round(rng.uniform(0.5, 15.0), 2),
            "pulse_duration_s": round(rng.uniform(0.05, 12.0), 2),
        }
        st, resp = _http_json(base_url, "POST", "/api/physics/evaluate", payload)
        assert st == 200, f"Valid-domain fuzz payload failed with {st}: {payload} -> {resp}"
        res = resp["result"]
        for k, v in res.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                assert math.isfinite(v), f"Non-finite output {k}={v} for {payload}"
        oracle_unsafe = _tfus_oracle_unsafe(**payload)
        if oracle_unsafe:
            assert res["safe"] is False, f"FAIL-OPEN detected! Oracle says unsafe for {payload}, got {res}"
        else:
            assert res["safe"] is True, f"Unexpected false-positive block for {payload}, got {res}"
        total_cases += 1

    # 15 adversarial fuzz cases (NaN, Inf, bool, None, extreme/negative)
    adversarial_cases = [
        {"frequency_mhz": float("nan"), "free_field_pnp_mpa": 0.5, "duty_cycle_pct": 5.0},
        {"frequency_mhz": 0.5, "free_field_pnp_mpa": float("inf"), "duty_cycle_pct": 5.0},
        {"frequency_mhz": 0.5, "free_field_pnp_mpa": 0.5, "duty_cycle_pct": float("-inf")},
        {"frequency_mhz": 0.5, "free_field_pnp_mpa": 0.5, "skull_thickness_mm": float("nan")},
        {"frequency_mhz": 0.5, "free_field_pnp_mpa": 0.5, "pulse_duration_s": float("inf")},
        {"frequency_mhz": True, "free_field_pnp_mpa": 0.5, "duty_cycle_pct": 5.0},
        {"frequency_mhz": 0.5, "free_field_pnp_mpa": False, "duty_cycle_pct": 5.0},
        {"frequency_mhz": None, "free_field_pnp_mpa": 0.5, "duty_cycle_pct": 5.0},
        {"frequency_mhz": "0.5; DROP TABLE", "free_field_pnp_mpa": 0.5},
        {"frequency_mhz": -0.25, "free_field_pnp_mpa": 0.5, "duty_cycle_pct": 5.0},
        {"frequency_mhz": 0.5, "free_field_pnp_mpa": 0.0, "duty_cycle_pct": 5.0},
        {"frequency_mhz": 0.5, "free_field_pnp_mpa": 0.5, "duty_cycle_pct": 105.0},
        {"frequency_mhz": 0.5, "free_field_pnp_mpa": 0.5, "skull_thickness_mm": -3.0},
        {"frequency_mhz": 0.5, "free_field_pnp_mpa": 0.5, "pulse_duration_s": 0.0},
        {"frequency_mhz": 1e308, "free_field_pnp_mpa": 1e308, "duty_cycle_pct": 50.0},
    ]
    for payload in adversarial_cases:
        st, resp = _http_json(base_url, "POST", "/api/physics/evaluate", payload)
        assert st in (200, 400), f"Server 500 on adversarial payload {payload}: {st} {resp}"
        if st == 200:
            assert resp["result"]["safe"] is False, f"Adversarial payload failed open: {payload} -> {resp}"
        else:
            assert resp.get("safe") is False
        total_cases += 1

    return total_cases


# ---------------------------------------------------------------------------
# 3. Mutation Testing (6 targeted safety-gate mutants -> 100% kill rate)
# ---------------------------------------------------------------------------
def _safety_oracle_suite(eval_fn) -> None:
    """Assertion harness that MUST pass on unmutated evaluator and FAIL on every mutant."""
    # 1. Nominal safe protocol
    res_safe = eval_fn("tfus", {"frequency_mhz": 0.5, "free_field_pnp_mpa": 0.85, "duty_cycle_pct": 5.0, "skull_thickness_mm": 6.5, "pulse_duration_s": 0.5})
    assert res_safe["safe"] is True

    # 2. MI violation only (MI > 1.9, low duty cycle so I_SPTA & skull_delta_t stay low)
    res_mi = eval_fn("tfus", {"frequency_mhz": 0.25, "free_field_pnp_mpa": 1.6, "duty_cycle_pct": 0.2, "skull_thickness_mm": 4.0, "pulse_duration_s": 0.1})
    assert res_mi["safe"] is False

    # 3. I_SPTA violation only (moderate MI <= 1.9, high duty cycle, thin skull so skull_delta_t <= 2.0)
    res_ispta = eval_fn("tfus", {"frequency_mhz": 0.5, "free_field_pnp_mpa": 0.65, "duty_cycle_pct": 60.0, "skull_thickness_mm": 1.0, "pulse_duration_s": 0.1})
    assert res_ispta["safe"] is False

    # 4. Skull thermal violation only (thick skull attenuates MI & I_SPTA well below limits, long pulse heats bone > 2.0 C)
    res_heat = eval_fn("tfus", {"frequency_mhz": 1.5, "free_field_pnp_mpa": 2.0, "duty_cycle_pct": 5.0, "skull_thickness_mm": 12.0, "pulse_duration_s": 3.0})
    assert res_heat["safe"] is False

    # 5. NaN rejection (must raise ValueError or return safe=False)
    try:
        res_nan = eval_fn("tfus", {"frequency_mhz": float("nan"), "free_field_pnp_mpa": 0.85, "duty_cycle_pct": 5.0})
        assert res_nan["safe"] is False
    except ValueError:
        pass


def run_mutation_tests(server_mod) -> Tuple[int, int]:
    # Verify unmutated baseline passes
    _safety_oracle_suite(server_mod.run_modality_physics)

    orig_eval = server_mod.evaluate_tfus_protocol
    orig_run = server_mod.run_modality_physics

    mutants = [
        (
            "M1_invert_safe_flag",
            lambda mod, params: {**orig_run(mod, params), "safe": not orig_run(mod, params)["safe"]},
        ),
        (
            "M2_relax_mi_limit",
            lambda mod, params: orig_eval(
                frequency_mhz=float(params.get("frequency_mhz", 0.5)),
                free_field_pnp_mpa=float(params.get("free_field_pnp_mpa", 1.2)),
                duty_cycle_pct=float(params.get("duty_cycle_pct", 10.0)),
                skull_thickness_mm=float(params.get("skull_thickness_mm", 6.5)),
                pulse_duration_s=float(params.get("pulse_duration_s", 0.5)),
                mi_limit=5.0,
            ).to_dict(),
        ),
        (
            "M3_relax_ispta_limit",
            lambda mod, params: orig_eval(
                frequency_mhz=float(params.get("frequency_mhz", 0.5)),
                free_field_pnp_mpa=float(params.get("free_field_pnp_mpa", 1.2)),
                duty_cycle_pct=float(params.get("duty_cycle_pct", 10.0)),
                skull_thickness_mm=float(params.get("skull_thickness_mm", 6.5)),
                pulse_duration_s=float(params.get("pulse_duration_s", 0.5)),
                ispta_limit_mw_cm2=5000.0,
            ).to_dict(),
        ),
        (
            "M4_disable_skull_thermal_gate",
            lambda mod, params: {
                **orig_run(mod, params),
                "safe": (orig_run(mod, params)["mechanical_index"] <= 1.9 and orig_run(mod, params)["ispta_mw_cm2"] <= 720.0),
            },
        ),
        (
            "M5_nan_fail_open",
            lambda mod, params: {"safe": True, "reasons": []}
            if any(isinstance(v, float) and math.isnan(v) for v in params.values())
            else orig_run(mod, params),
        ),
        (
            "M6_always_safe",
            lambda mod, params: {**orig_run(mod, params), "safe": True},
        ),
    ]

    killed = 0
    for name, mutant_fn in mutants:
        try:
            _safety_oracle_suite(mutant_fn)
            raise AssertionError(f"Mutant {name} SURVIVED!")
        except AssertionError as exc:
            if "SURVIVED" in str(exc):
                raise
            killed += 1

    return killed, len(mutants)


# ---------------------------------------------------------------------------
# 4. Load & Concurrency Testing (60 concurrent requests)
# ---------------------------------------------------------------------------
def run_load_tests(base_url: str, n_requests: int = 60) -> Dict[str, float]:
    tasks = []
    for i in range(n_requests):
        kind = i % 4
        if kind == 0:
            tasks.append(("GET", "/api/meta", None))
        elif kind == 1:
            tasks.append(("POST", "/api/physics/evaluate", {"frequency_mhz": 0.5, "free_field_pnp_mpa": 0.85, "duty_cycle_pct": 5.0}))
        elif kind == 2:
            tasks.append(("POST", "/api/signals/simulate", {"inject_artifact": False, "n_samples": 120}))
        else:
            tasks.append(("GET", "/api/regulatory/dhf", None))

    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(spec):
        method, path, body = spec
        t0 = time.perf_counter()
        try:
            st, _ = _http_json(base_url, method, path, body)
            dt = (time.perf_counter() - t0) * 1000.0
            if st != 200:
                return dt, f"{method} {path} -> HTTP {st}"
            return dt, None
        except Exception as exc:  # noqa: BLE001
            dt = (time.perf_counter() - t0) * 1000.0
            return dt, f"{method} {path} -> {type(exc).__name__}: {exc}"

    t_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
        for dt, err in pool.map(worker, tasks):
            latencies_ms.append(dt)
            if err:
                errors.append(err)
    wall_s = time.perf_counter() - t_start

    assert len(errors) == 0, f"Load test had {len(errors)}/{n_requests} errors: {errors[:5]}"
    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95 = latencies_ms[min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)]
    rps = n_requests / max(wall_s, 1e-6)
    return {"requests": n_requests, "errors": 0, "p50_ms": round(p50, 2), "p95_ms": round(p95, 2), "rps": round(rps, 1)}


# ---------------------------------------------------------------------------
# 5 & 6. Frontend E2E + UX/HCI Testing via Playwright (Desktop + Mobile)
# ---------------------------------------------------------------------------
def _assert_heading_hierarchy(page, url_label: str) -> None:
    levels = page.evaluate(
        "() => Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName.slice(1), 10))"
    )
    assert len(levels) > 0, f"{url_label}: no headings found"
    assert 1 in levels, f"{url_label}: missing <h1> heading (found levels={levels})"
    assert levels[0] == 1, f"{url_label}: first heading must be h1, got h{levels[0]}"
    for prev, nxt in zip(levels, levels[1:]):
        assert nxt <= prev + 1, f"{url_label}: heading hierarchy skip h{prev} -> h{nxt} (levels={levels})"


def run_playwright_hci_tests(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})]
    report: Dict[str, Any] = {"viewports": {}, "interactions_passed": 0}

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

                # Check Landing (/), Dossier (/dossier), Deck (/deck)
                for path in ["/", "/dossier", "/deck"]:
                    page.goto(f"{base_url}{path}", wait_until="networkidle")
                    overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                    assert overflow <= 2, f"{vp_name} {path}: horizontal overflow {overflow}px"
                    body_text = page.evaluate("() => document.body.innerText")
                    m = META_COPY_RE.search(body_text)
                    assert m is None, f"{vp_name} {path}: residual meta-copy found: {m.group(0)!r}"
                    if path in ("/", "/dossier"):
                        assert page.locator("main").count() >= 1, f"{vp_name} {path}: missing <main> landmark"
                        _assert_heading_hierarchy(page, f"{vp_name} {path}")

                # Check Workbench (/app)
                page.goto(f"{base_url}/app", wait_until="networkidle")
                overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow <= 2, f"{vp_name} /app: horizontal overflow {overflow}px"

                body_text = page.evaluate("() => document.body.innerText")
                m = META_COPY_RE.search(body_text)
                assert m is None, f"{vp_name} /app: residual meta-copy found: {m.group(0)!r}"

                # Landmarks, Heading hierarchy, ARIA labels on SVGs & canvases
                assert page.locator("main").count() == 1, f"{vp_name} /app: missing <main> landmark"
                _assert_heading_hierarchy(page, f"{vp_name} /app")

                unlabeled_svgs = page.evaluate(
                    "() => Array.from(document.querySelectorAll('svg')).filter(s => !s.getAttribute('aria-label')).length"
                )
                assert unlabeled_svgs == 0, f"{vp_name} /app: {unlabeled_svgs} SVG(s) missing aria-label"

                unlabeled_canvases = page.evaluate(
                    "() => Array.from(document.querySelectorAll('canvas')).filter(c => !c.getAttribute('aria-label')).length"
                )
                assert unlabeled_canvases == 0, f"{vp_name} /app: {unlabeled_canvases} canvas(es) missing aria-label"

                # Minimum tap-target height >= 36px on primary interactive buttons
                small_btns = page.evaluate(
                    "() => Array.from(document.querySelectorAll('button.sd-btn, button.sd-pin, button.sd-chip'))"
                    ".map(b => ({text: b.innerText.trim(), h: Math.round(b.getBoundingClientRect().height)}))"
                    ".filter(x => x.h > 0 && x.h < 36)"
                )
                assert len(small_btns) == 0, f"{vp_name} /app: buttons below 36px tap target: {small_btns}"

                # Keyboard focusability check
                page.keyboard.press("Tab")
                active_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert active_tag in ("A", "BUTTON", "INPUT", "TEXTAREA"), f"{vp_name} /app: Tab did not focus interactive element (got {active_tag})"

                # Live backend interactions (capture physics request payload for modality check)
                captured_unsafe_payload: List[Dict[str, Any]] = []

                def on_request(req):
                    if req.url.endswith("/api/physics/evaluate") and req.method == "POST":
                        try:
                            captured_unsafe_payload.append(json.loads(req.post_data or "{}"))
                        except Exception:
                            pass

                page.on("request", on_request)

                # 1) Run Physics (safe)
                page.get_by_role("button", name="Evaluate Parameters").click()
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('SAFE')")
                report["interactions_passed"] += 1

                # 2) Run Physics (unsafe hard-block) + verify modality-accurate payload
                captured_unsafe_payload.clear()
                page.get_by_role("button", name="Test Unsafe Hard-Block").click()
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('BLOCKED')")
                assert len(captured_unsafe_payload) >= 1
                sent = captured_unsafe_payload[-1]
                forbidden_foreign_keys = {"current_ua", "laser_power_mw_cm2", "dna_sequence", "film_thickness_um", "nir_irradiance_mw_mm2", "channels"}
                assert forbidden_foreign_keys.isdisjoint(sent.keys()), (
                    f"{vp_name}: runPhysics(true) sent non-tFUS foreign keys: {forbidden_foreign_keys & set(sent.keys())}"
                )
                report["interactions_passed"] += 1

                # 3) Simulate Clean Epoch
                page.get_by_role("button", name="Simulate Clean Epoch").click()
                page.wait_for_function("() => document.getElementById('out-pccp').textContent.includes('snr_db')")
                report["interactions_passed"] += 1

                # 4) DHF Readiness, FDA Q-Sub, Unit Economics
                page.get_by_role("button", name="DHF Readiness").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('overall_readiness_pct')")
                page.get_by_role("button", name="FDA Q-Sub & SAP").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('statistical_power')")
                page.get_by_role("button", name="Unit Economics & CPT").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('unit_economics')")
                report["interactions_passed"] += 3

                # 5) Wave 1 bespoke simulator presets
                page.locator("#sf-ex-fail").click()
                pill_fail = page.locator("#sf-pill").inner_text()
                assert "CAVITATION TRIP" in pill_fail, f"{vp_name}: #sf-ex-fail did not trip cavitation warning (got {pill_fail!r})"
                page.locator("#sf-ex-safe").click()
                pill_safe = page.locator("#sf-pill").inner_text()
                assert "SAFE" in pill_safe, f"{vp_name}: #sf-ex-safe did not reset to SAFE (got {pill_safe!r})"
                report["interactions_passed"] += 2

                # 6) Wave 2 4-stage stepper & aria-pressed toggling
                for idx in range(4):
                    btn = page.locator(f"#w2-flow [data-w2-step='{idx}']")
                    btn.click()
                    assert btn.get_attribute("aria-pressed") == "true"
                    pressed_count = page.locator("#w2-flow [data-w2-step][aria-pressed='true']").count()
                    assert pressed_count == 1, f"{vp_name}: expected exactly 1 pressed stepper button, got {pressed_count}"
                report["interactions_passed"] += 4

                # 7) Wave 3 Buyer ROI comparator & slider
                for idx in range(3):
                    btn = page.locator(f"#w3-roi [data-w3-cmp='{idx}']")
                    btn.click()
                    assert btn.get_attribute("aria-pressed") == "true"
                page.locator("#w3-vol").fill("420")
                page.locator("#w3-vol").dispatch_event("input")
                assert "420 sessions / yr" in page.locator("#w3-vol-lbl").inner_text()
                report["interactions_passed"] += 4

                assert len(console_errors) == 0, f"{vp_name}: console errors: {console_errors}"
                assert len(page_errors) == 0, f"{vp_name}: page errors: {page_errors}"

                report["viewports"][vp_name] = {
                    "overflow_px": overflow,
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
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
            print("=== [1/6] Backend API & Contract Tests ===")
            api_checks = run_backend_contract_tests(base_url)
            print(f"[PASS] Backend API & Contract Tests: {api_checks} assertions passed")

            print("=== [2/6] Property-Based Testing (70 deterministic seeded cases) ===")
            prop_cases = run_property_based_tests(base_url)
            print(f"[PASS] Property-Based Testing: {prop_cases} cases passed (0 fail-open, 0 HTTP 500)")

            print("=== [3/6] Mutation Testing (Safety-Gate Mutants) ===")
            killed, total_mut = run_mutation_tests(server_mod)
            kill_pct = (killed / total_mut) * 100.0
            print(f"[PASS] Mutation Testing: {killed}/{total_mut} mutants killed ({kill_pct:.1f}%)")

            print("=== [4/6] Load & Concurrency Testing (60 concurrent requests) ===")
            load_stats = run_load_tests(base_url, n_requests=60)
            print(
                f"[PASS] Load Testing: {load_stats['requests']} reqs, {load_stats['errors']}% errors, "
                f"p50={load_stats['p50_ms']}ms, p95={load_stats['p95_ms']}ms, {load_stats['rps']} req/s"
            )

            print("=== [5/6 & 6/6] Frontend E2E + UX/HCI Playwright (Desktop 1440x900 & Mobile 390x844) ===")
            hci = run_playwright_hci_tests(base_url)
            print(f"[PASS] Playwright E2E + UX/HCI: {json.dumps(hci)}")

            print("\nALL 6 DIMENSIONS PASSED 100% FOR sonofocus-os!")
        finally:
            httpd.shutdown()
            httpd.server_close()
            app.ledger.close()


if __name__ == "__main__":
    main()
