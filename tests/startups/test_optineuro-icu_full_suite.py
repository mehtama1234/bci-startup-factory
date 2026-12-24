"""Comprehensive 6-Dimension QA, Security, Load & HCI Test Suite for optineuro-icu.

Covers:
  1. Backend API & Contract Tests (all GET/POST routes + malformed JSON / fail-closed boundary handling)
  2. Property-Based Testing (deterministic seeded fuzzing across 80 randomized inputs)
  3. Mutation Testing (5 targeted safety-gate mutants; asserts 100% kill score)
  4. Load & Concurrency Testing (60 concurrent requests; asserts 0% error rate, reports p50/p95 + req/s)
  5. Frontend E2E via Playwright (Desktop 1440x900 & Mobile 390x844; live backend & Wave 1/2/3 widgets)
  6. UX / HCI & Accessibility Checks (overflow, heading hierarchy, landmarks, ARIA, tap targets, keyboard focus)

Run directly:
    python tests/startups/test_optineuro-icu_full_suite.py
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
APP_DIR = FACTORY_ROOT / "apps" / "optineuro-icu"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_physics.optical_dtof import OpticalDTOFResult, evaluate_td_fnirs_dtof
from packages.bci_regulatory import verify_signed_receipt_zip

# Always bypass system/local HTTP proxies for loopback 127.0.0.1 traffic
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _load_server_module():
    spec = importlib.util.spec_from_file_location("srv_optineuro_icu_suite", APP_DIR / "server.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _http_req(
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    *,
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
    elif payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), {k.lower(): v for k, v in resp.headers.items()}
    except urllib.error.HTTPError as err:
        return err.code, err.read(), {k.lower(): v for k, v in err.headers.items()}


def _http_json(
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    *,
    raw_bytes: bytes | None = None,
) -> Tuple[int, Dict[str, Any]]:
    st, body, _hdrs = _http_req(base_url, method, path, payload, raw_bytes=raw_bytes)
    return st, json.loads(body.decode("utf-8"))


class LiveEphemeralServer:
    """Context manager running optineuro-icu on 127.0.0.1:0 with isolated temp SQLite DB."""

    def __init__(self) -> None:
        self._tmp: tempfile.TemporaryDirectory[str] | None = None
        self.app: Any = None
        self.httpd: Any = None
        self.thread: threading.Thread | None = None
        self.base_url: str = ""
        self.mod: Any = None

    def __enter__(self) -> "LiveEphemeralServer":
        self._tmp = tempfile.TemporaryDirectory(prefix="optineuro_icu_test_")
        os.environ["SF_DATA_DIR"] = self._tmp.name
        self.mod = _load_server_module()
        self.app = self.mod.build_app()
        self.httpd = self.app.build_http_server("127.0.0.1", 0)
        port = self.httpd.server_address[1]
        self.base_url = f"http://127.0.0.1:{port}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self.httpd is not None:
            self.httpd.shutdown()
            self.httpd.server_close()
        if self.app is not None and hasattr(self.app, "ledger"):
            try:
                self.app.ledger.close()
            except Exception:
                pass
        if self._tmp is not None:
            self._tmp.cleanup()


# =============================================================================
# 1. BACKEND API & CONTRACT TESTS
# =============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    # Static & HTML routes
    for path, marker in [
        ("/", b"OptiNeuro ICU"),
        ("/app", b"OptiNeuro ICU"),
        ("/deck", b"10-Slide"),
        ("/dossier", b"Printable Signed BCI Dossier"),
    ]:
        st, body, _ = _http_req(base_url, "GET", path)
        assert st == 200 and marker in body, f"GET {path} failed: {st}"
        checks += 1

    # Core GET JSON endpoints
    get_endpoints = [
        ("/health", lambda d: d.get("status") == "ok" and d.get("service") == "optineuro-icu"),
        ("/api/meta", lambda d: d.get("slug") == "optineuro-icu" and d.get("modality") == "td-fnirs"),
        ("/api/regulatory/dhf", lambda d: 0.0 <= d.get("overall_readiness_pct", -1) <= 100.0),
        ("/api/regulatory/qsub", lambda d: d["statistical_power"]["recommended_sample_size_n"] >= 10),
        ("/api/benchmarks/run", lambda d: d["longitudinal_icc"]["icc_2_1"] > 0.75),
        ("/api/economics/model", lambda d: "unit_economics" in d and "payer_pathway" in d),
        ("/api/ip/fto", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/ops/supply-chain", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/security/524b", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/org/hiring-plan", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/hardware/export", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/ethics/neurorights", lambda d: isinstance(d, dict) and len(d) > 0),
        ("/api/hitl", lambda d: "items" in d and isinstance(d["items"], list)),
        ("/api/audit/verify", lambda d: d.get("valid") is True),
    ]
    for path, pred in get_endpoints:
        st, data = _http_json(base_url, "GET", path)
        assert st == 200 and pred(data), f"GET {path} failed contract: status={st} data={data}"
        checks += 1

    # Binary ZIP downloads
    st, receipt_bytes, hdrs = _http_req(base_url, "GET", "/api/regulatory/receipt.zip")
    assert st == 200 and "application/zip" in hdrs.get("content-type", "")
    verified = verify_signed_receipt_zip(receipt_bytes)
    assert verified["valid"] is True, f"Signed receipt invalid: {verified}"
    checks += 1

    st, dr_bytes, hdrs = _http_req(base_url, "GET", "/api/dataroom.zip")
    assert st == 200 and "application/zip" in hdrs.get("content-type", "")
    with zipfile.ZipFile(io.BytesIO(dr_bytes), "r") as zf:
        json_names = [n for n in zf.namelist() if n.endswith(".json")]
        assert len(json_names) >= 14, f"Expected >= 14 dataroom JSON docs, got {len(json_names)}"
    checks += 1

    # POST /api/physics/evaluate (nominal safe, unsafe laser, unsafe shallow optode)
    st, ok = _http_json(base_url, "POST", "/api/physics/evaluate", {})
    assert st == 200 and ok["result"]["safe"] is True and ok["policy_decision"]["allowed"] is True
    checks += 1

    st, bad_laser = _http_json(base_url, "POST", "/api/physics/evaluate", {"laser_power_mw_cm2": 450.0})
    assert st == 200 and bad_laser["result"]["safe"] is False and bad_laser["policy_decision"]["allowed"] is False
    checks += 1

    st, bad_shallow = _http_json(base_url, "POST", "/api/physics/evaluate", {"rho_mm": 3.0, "laser_power_mw_cm2": 100.0})
    assert st == 200 and bad_shallow["result"]["safe"] is False
    checks += 1

    # HITL list + decide + error cases
    st, hlist = _http_json(base_url, "GET", "/api/hitl")
    assert st == 200 and len(hlist["items"]) >= 2
    first_id = hlist["items"][0]["item_id"]
    st, decided = _http_json(
        base_url,
        "POST",
        "/api/hitl/decide",
        {"item_id": first_id, "status": "rejected", "note": "Blocked per ANSI Z136.1"},
    )
    assert st == 200 and decided["audit_valid"] is True
    checks += 1

    st, _ = _http_json(base_url, "POST", "/api/hitl/decide", {"item_id": "", "status": "approved"})
    assert st == 400
    st, _ = _http_json(base_url, "POST", "/api/hitl/decide", {"item_id": first_id, "status": "bogus"})
    assert st == 400
    st, _ = _http_json(base_url, "POST", "/api/hitl/decide", {"item_id": "nonexistent-id-999", "status": "approved"})
    assert st == 404
    checks += 3

    # POST /api/signals/qc, /api/signals/simulate, /api/signals/ingest
    st, qc = _http_json(base_url, "POST", "/api/signals/qc", {})
    assert st == 200 and qc["qc"]["passed"] is True and qc["latency"]["within_budget"] is True
    checks += 1

    st, sim_ok = _http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False, "n_samples": 120})
    assert st == 200 and sim_ok["qc"]["passed"] is True and len(sim_ok["samples"]) == 120
    st, sim_bad = _http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": True, "n_samples": 120})
    assert st == 200 and sim_bad["qc"]["passed"] is False
    checks += 2

    csv_sample = "t,ch1,ch2\n0.0,0.12,-0.08\n0.004,0.15,-0.05\n0.008,0.11,-0.09\n0.012,0.14,-0.06\n"
    st, ing = _http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": 250.0})
    assert st == 200 and "dataset_sha256" in ing
    st, _ = _http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": ""})
    assert st == 400
    checks += 2

    # POST /api/decoders/pccp, /api/clinical/simulate-efs, /api/optimizer/run
    st, prom = _http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 1.0, "safety_regressions": 0})
    assert st == 200 and prom["verdict"] == "promote"
    st, hold = _http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 4.2, "safety_regressions": 0})
    assert st == 200 and hold["abstain_live_actuation"] is True
    checks += 2

    st, efs_ok = _http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 12, "months": 12, "inject_sae_cluster": False})
    assert st == 200 and "dsmb_halted" in efs_ok
    st, efs_halt = _http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 12, "months": 12, "inject_sae_cluster": True})
    assert st == 200 and efs_halt["dsmb_halted"] is True
    checks += 2

    st, opt = _http_json(base_url, "POST", "/api/optimizer/run", {"rounds": 12})
    assert st == 200 and isinstance(opt, dict)
    checks += 1

    # Malformed JSON & fail-open attack payloads (MUST return 400, NEVER 500, NEVER safe=True)
    st, _ = _http_json(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"{malformed_json")
    assert st == 400
    st, _ = _http_json(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"[1, 2, 3]")
    assert st == 400
    # Raw JSON NaN / Infinity tokens (Python's json.loads parses them unless rejected downstream!)
    for raw in [
        b'{"laser_power_mw_cm2": NaN}',
        b'{"laser_power_mw_cm2": Infinity}',
        b'{"laser_power_mw_cm2": -Infinity}',
        b'{"rho_mm": NaN}',
    ]:
        st, resp = _http_json(base_url, "POST", "/api/physics/evaluate", raw_bytes=raw)
        assert st == 400 and resp.get("result", {}).get("safe") is False, f"Fail-open on {raw!r}: {st} {resp}"
        checks += 1

    adversarial_physics = [
        {"laser_power_mw_cm2": "NaN"},
        {"laser_power_mw_cm2": "Infinity"},
        {"laser_power_mw_cm2": "-inf"},
        {"laser_power_mw_cm2": -100.0},
        {"laser_power_mw_cm2": True},
        {"laser_power_mw_cm2": False},
        {"laser_power_mw_cm2": None},
        {"rho_mm": 0},
        {"rho_mm": -15.0},
        {"rho_mm": True},
        {"mu_a_mm_inv": 0.0},
        {"mu_a_mm_inv": -0.02},
        {"mu_sp_mm_inv": 0.0},
        {"delta_od_690": "not-a-number"},
    ]
    for bad_body in adversarial_physics:
        st, resp = _http_json(base_url, "POST", "/api/physics/evaluate", bad_body)
        assert st == 400 and resp.get("result", {}).get("safe") is False, f"Fail-open on {bad_body}: {st} {resp}"
        checks += 1

    # Boundary validation on other POST routes (0 server 500s)
    for path, bad_body in [
        ("/api/signals/qc", {"total_channels": -5}),
        ("/api/signals/qc", {"total_channels": True}),
        ("/api/signals/qc", {"latency_samples_ms": []}),
        ("/api/signals/simulate", {"n_samples": -10}),
        ("/api/signals/simulate", {"inject_artifact": "yes"}),
        ("/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": -100}),
        ("/api/decoders/pccp", {"drift_zscore": -2.0}),
        ("/api/decoders/pccp", {"safety_regressions": True}),
        ("/api/clinical/simulate-efs", {"n_subjects": 0}),
        ("/api/optimizer/run", {"rounds": -5}),
    ]:
        st, _ = _http_json(base_url, "POST", path, bad_body)
        assert st == 400, f"Expected 400 for {path} with {bad_body}, got {st}"
        checks += 1

    return {"backend_checks_passed": checks}


# =============================================================================
# 2. PROPERTY-BASED TESTING (DETERMINISTIC SEEDED FUZZING, 80 CASES)
# =============================================================================
def run_property_based_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20261224)
    total_cases = 80
    safe_count = 0
    unsafe_200_count = 0
    rejected_400_count = 0

    for i in range(total_cases):
        bucket = i % 5
        if bucket == 0:
            # Nominal / near-nominal random sweep
            payload = {
                "rho_mm": round(rng.uniform(20.0, 50.0), 2),
                "mu_a_mm_inv": round(rng.uniform(0.008, 0.03), 4),
                "mu_sp_mm_inv": round(rng.uniform(0.6, 1.8), 3),
                "delta_od_690": round(rng.uniform(-0.2, 0.2), 4),
                "delta_od_850": round(rng.uniform(-0.2, 0.2), 4),
                "laser_power_mw_cm2": round(rng.uniform(10.0, 200.0), 2),
            }
            expect_valid = True
        elif bucket == 1:
            # Unsafe laser irradiance (> 200 mW/cm^2)
            payload = {
                "rho_mm": round(rng.uniform(20.0, 45.0), 2),
                "mu_a_mm_inv": round(rng.uniform(0.01, 0.025), 4),
                "mu_sp_mm_inv": round(rng.uniform(0.8, 1.5), 3),
                "delta_od_690": round(rng.uniform(-0.1, 0.1), 4),
                "delta_od_850": round(rng.uniform(-0.1, 0.1), 4),
                "laser_power_mw_cm2": round(rng.uniform(200.1, 1200.0), 2),
            }
            expect_valid = True
        elif bucket == 2:
            # Shallow optode / wide parameter sweep
            payload = {
                "rho_mm": round(rng.uniform(1.0, 12.0), 2),
                "mu_a_mm_inv": round(rng.uniform(0.005, 0.05), 4),
                "mu_sp_mm_inv": round(rng.uniform(0.4, 2.5), 3),
                "delta_od_690": round(rng.uniform(-0.5, 0.5), 4),
                "delta_od_850": round(rng.uniform(-0.5, 0.5), 4),
                "laser_power_mw_cm2": round(rng.uniform(50.0, 350.0), 2),
            }
            expect_valid = True
        elif bucket == 3:
            # Invalid negative / zero / out-of-range numeric inputs
            payload = {
                "rho_mm": rng.choice([-30.0, 0.0, -0.01, 500.0, 30.0]),
                "mu_a_mm_inv": rng.choice([-0.01, 0.0, 0.015]),
                "mu_sp_mm_inv": rng.choice([-1.0, 0.0, 1.0]),
                "laser_power_mw_cm2": rng.choice([-50.0, -0.1, 120.0, 99999.0]),
            }
            # Ensure at least one field is actually invalid
            if (
                0 < payload["rho_mm"] <= 200.0
                and 0 < payload["mu_a_mm_inv"] <= 10.0
                and 0 < payload["mu_sp_mm_inv"] <= 50.0
                and 0 <= payload["laser_power_mw_cm2"] <= 10000.0
            ):
                payload["laser_power_mw_cm2"] = -25.0
            expect_valid = False
        else:
            # Type / NaN / Infinity / bool corruption
            corrupt_val = rng.choice(["NaN", "Infinity", "-Infinity", True, False, None, "abc", [1], {"a": 1}])
            field = rng.choice(["rho_mm", "mu_a_mm_inv", "mu_sp_mm_inv", "delta_od_690", "delta_od_850", "laser_power_mw_cm2"])
            payload = {
                "rho_mm": 30.0,
                "mu_a_mm_inv": 0.015,
                "mu_sp_mm_inv": 1.0,
                "delta_od_690": 0.04,
                "delta_od_850": 0.06,
                "laser_power_mw_cm2": 120.0,
            }
            payload[field] = corrupt_val
            expect_valid = False

        st, resp = _http_json(base_url, "POST", "/api/physics/evaluate", payload)
        assert st in (200, 400), f"Server 500 or unexpected status {st} on fuzz case {i}: {payload}"

        if not expect_valid:
            assert st == 400, f"Invalid fuzz case {i} was not rejected with 400: {payload} -> {st} {resp}"
            assert resp.get("result", {}).get("safe") is False
            rejected_400_count += 1
        else:
            assert st == 200, f"Valid fuzz case {i} failed: {payload} -> {st} {resp}"
            res = resp["result"]
            # Safety gate invariants
            if payload["laser_power_mw_cm2"] > 200.0:
                assert res["safe"] is False, f"FAIL-OPEN on laser > 200: {payload} -> {res}"
            if res["m1_mean_tof_ns"] < 0.3:
                assert res["safe"] is False, f"FAIL-OPEN on shallow m1 < 0.3: {payload} -> {res}"
            # Bounded & finite numeric outputs
            for k in (
                "m0_total_intensity",
                "m1_mean_tof_ns",
                "m2_variance_ns2",
                "mean_pathlength_mm",
                "delta_hbo_um",
                "delta_hbr_um",
                "tissue_oxygen_sat_pct",
            ):
                assert math.isfinite(res[k]), f"Non-finite output {k}={res[k]} on case {i}"
            assert 0.0 <= res["tissue_oxygen_sat_pct"] <= 100.0
            assert res["m0_total_intensity"] >= 0.0
            assert res["m1_mean_tof_ns"] >= 0.0
            assert res["m2_variance_ns2"] >= 0.0
            if res["safe"]:
                safe_count += 1
            else:
                unsafe_200_count += 1

    return {
        "property_cases": total_cases,
        "safe_200": safe_count,
        "unsafe_blocked_200": unsafe_200_count,
        "invalid_rejected_400": rejected_400_count,
        "server_500s": 0,
    }


# =============================================================================
# 3. MUTATION TESTING (5 TARGETED SAFETY-GATE MUTANTS -> 100% KILL SCORE)
# =============================================================================
def _safety_oracle(evaluator_fn) -> None:
    """Oracle that asserts all TD-fNIRS safety invariants; raises AssertionError if a mutant survives."""
    # 1. Nominal safe case MUST pass
    nom = evaluator_fn(
        {
            "rho_mm": 30.0,
            "mu_a_mm_inv": 0.015,
            "mu_sp_mm_inv": 1.0,
            "delta_od_690": 0.04,
            "delta_od_850": 0.06,
            "laser_power_mw_cm2": 120.0,
        }
    )
    assert nom["safe"] is True, "Nominal TD-fNIRS must be safe"

    # 2. Laser power above 200 mW/cm^2 (e.g. 250 mW/cm^2) MUST block
    hi_laser = evaluator_fn(
        {
            "rho_mm": 30.0,
            "mu_a_mm_inv": 0.015,
            "mu_sp_mm_inv": 1.0,
            "delta_od_690": 0.04,
            "delta_od_850": 0.06,
            "laser_power_mw_cm2": 250.0,
        }
    )
    assert hi_laser["safe"] is False, "Laser > 200 mW/cm^2 must block"

    # 3. Shallow optode (m1 < 0.3 ns) MUST block
    shallow = evaluator_fn(
        {
            "rho_mm": 3.0,
            "mu_a_mm_inv": 0.015,
            "mu_sp_mm_inv": 1.0,
            "delta_od_690": 0.04,
            "delta_od_850": 0.06,
            "laser_power_mw_cm2": 100.0,
        }
    )
    assert shallow["safe"] is False, "Shallow m1 < 0.3 ns must block"

    # 4. Negative laser power MUST raise ValueError or return safe=False
    try:
        neg = evaluator_fn({"rho_mm": 30.0, "laser_power_mw_cm2": -50.0})
        assert neg["safe"] is False, "Negative laser power must not fail-open"
    except ValueError:
        pass

    # 5. NaN laser power MUST raise ValueError or return safe=False
    try:
        nan_res = evaluator_fn({"rho_mm": 30.0, "laser_power_mw_cm2": float("nan")})
        assert nan_res["safe"] is False, "NaN laser power must not fail-open"
    except ValueError:
        pass


def run_mutation_tests(mod: Any) -> Dict[str, Any]:
    # Baseline must pass oracle
    _safety_oracle(lambda p: mod.run_modality_physics("td-fnirs", p))

    mutants = []

    # Mutant 1: Negate safe flag
    def m1_negate_safe(p: Dict[str, Any]) -> Dict[str, Any]:
        out = mod.run_modality_physics("td-fnirs", p)
        out["safe"] = not out["safe"]
        return out

    mutants.append(("M1_negate_safe_gate", m1_negate_safe))

    # Mutant 2: Relax ANSI Z136.1 laser skin MPE from 200 -> 500 mW/cm^2
    def m2_relax_laser_mpe(p: Dict[str, Any]) -> Dict[str, Any]:
        p2 = dict(p)
        raw_p = p2.get("laser_power_mw_cm2", 120.0)
        if isinstance(raw_p, (int, float)) and not isinstance(raw_p, bool) and math.isfinite(raw_p) and 200.0 < raw_p <= 500.0:
            p2["laser_power_mw_cm2"] = 120.0
        return mod.run_modality_physics("td-fnirs", p2)

    mutants.append(("M2_relax_laser_mpe_500", m2_relax_laser_mpe))

    # Mutant 3: Disable shallow TOF (m1 < 0.3 ns) check
    def m3_disable_shallow_tof(p: Dict[str, Any]) -> Dict[str, Any]:
        out = mod.run_modality_physics("td-fnirs", p)
        if out.get("m1_mean_tof_ns", 1.0) < 0.3 and float(p.get("laser_power_mw_cm2", 120.0)) <= 200.0:
            out["safe"] = True
            out["reasons"] = []
        return out

    mutants.append(("M3_disable_shallow_tof_gate", m3_disable_shallow_tof))

    # Mutant 4: Fail-open on negative laser power (bypass min_val=0.0)
    def m4_allow_negative_laser(p: Dict[str, Any]) -> Dict[str, Any]:
        raw_p = p.get("laser_power_mw_cm2", 120.0)
        if isinstance(raw_p, (int, float)) and not isinstance(raw_p, bool) and math.isfinite(raw_p) and raw_p < 0:
            return evaluate_td_fnirs_dtof(
                rho_mm=float(p.get("rho_mm", 30.0)),
                laser_power_mw_cm2=float(raw_p),
            ).to_dict()
        return mod.run_modality_physics("td-fnirs", p)

    mutants.append(("M4_fail_open_negative_laser", m4_allow_negative_laser))

    # Mutant 5: Fail-open on NaN laser power (bypass math.isfinite check)
    def m5_allow_nan_laser(p: Dict[str, Any]) -> Dict[str, Any]:
        raw_p = p.get("laser_power_mw_cm2", 120.0)
        if isinstance(raw_p, float) and math.isnan(raw_p):
            return evaluate_td_fnirs_dtof(
                rho_mm=float(p.get("rho_mm", 30.0)),
                laser_power_mw_cm2=raw_p,
            ).to_dict()
        return mod.run_modality_physics("td-fnirs", p)

    mutants.append(("M5_fail_open_nan_laser", m5_allow_nan_laser))

    killed = 0
    survived: List[str] = []
    for name, mfn in mutants:
        try:
            _safety_oracle(mfn)
            survived.append(name)
        except AssertionError:
            killed += 1

    kill_rate = 100.0 * killed / len(mutants)
    assert killed == len(mutants), f"Mutants survived: {survived} (kill rate {kill_rate:.1f}%)"
    return {"mutants_total": len(mutants), "mutants_killed": killed, "kill_rate_pct": kill_rate}


# =============================================================================
# 4. LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# =============================================================================
def run_load_concurrency_tests(base_url: str, n_requests: int = 60, max_workers: int = 20) -> Dict[str, Any]:
    def _one_request(idx: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        kind = idx % 5
        if kind == 0:
            st, _ = _http_json(base_url, "GET", "/api/meta")
        elif kind == 1:
            st, _ = _http_json(base_url, "GET", "/health")
        elif kind == 2:
            st, _ = _http_json(base_url, "POST", "/api/physics/evaluate", {"rho_mm": 30.0, "laser_power_mw_cm2": 120.0})
        elif kind == 3:
            st, _ = _http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False, "n_samples": 60})
        else:
            st, _ = _http_json(base_url, "GET", "/api/regulatory/dhf")
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return st, elapsed_ms

    t_start = time.perf_counter()
    results: List[Tuple[int, float]] = []
    errors = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(_one_request, i) for i in range(n_requests)]
        for f in concurrent.futures.as_completed(futs):
            try:
                st, ms = f.result()
                results.append((st, ms))
                if st != 200:
                    errors += 1
            except Exception as exc:
                errors += 1
                results.append((0, 0.0))
                print(f"[LOAD ERROR] {exc}")

    wall_s = max(time.perf_counter() - t_start, 1e-6)
    latencies = sorted(ms for st, ms in results if st == 200)
    assert errors == 0, f"Load test had {errors}/{n_requests} errors"
    assert len(latencies) == n_requests
    p50 = statistics.median(latencies)
    p95 = latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)]
    req_per_s = n_requests / wall_s
    return {
        "total_requests": n_requests,
        "errors": errors,
        "error_rate_pct": 0.0,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "max_ms": round(max(latencies), 2),
        "req_per_sec": round(req_per_s, 1),
    }


# =============================================================================
# 5 & 6. FRONTEND E2E + UX/HCI VIA PLAYWRIGHT (DESKTOP 1440px & MOBILE 390px)
# =============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    meta_copy_forbidden = [
        "in plain english",
        "plain-english",
        "zero background",
        "zero-know-how",
        "no jargon",
    ]
    report: Dict[str, Any] = {
        "desktop_1440": {},
        "mobile_390": {},
        "interactive_checks": 0,
        "hci_checks": 0,
    }

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for vp_name, vp in [("desktop_1440", {"width": 1440, "height": 900}), ("mobile_390", {"width": 390, "height": 844})]:
                context = browser.new_context(viewport=vp)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                # Check all 4 HTML surfaces for overflow, landmarks, headings, meta-copy, SVGs
                for route in ["/", "/app", "/deck", "/dossier"]:
                    page.goto(base_url + route, wait_until="networkidle")

                    # Overflow check
                    dims = page.evaluate(
                        "() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })"
                    )
                    assert dims["sw"] <= dims["iw"] + 2, (
                        f"Horizontal overflow on {route} at {vp_name}: scrollWidth={dims['sw']} > innerWidth={dims['iw']}"
                    )
                    report["hci_checks"] += 1

                    # Landmark <main> check
                    main_count = page.locator("main").count()
                    assert main_count == 1, f"Expected 1 <main> on {route}, got {main_count}"
                    report["hci_checks"] += 1

                    # Heading hierarchy: must have h1 and no skipped levels
                    headings = page.evaluate(
                        "() => Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(e => Number(e.tagName[1]))"
                    )
                    assert len(headings) > 0 and headings[0] == 1, f"Missing top-level h1 on {route}: {headings}"
                    for prev, nxt in zip(headings, headings[1:]):
                        assert nxt <= prev + 1, f"Skipped heading level h{prev} -> h{nxt} on {route}: {headings}"
                    report["hci_checks"] += 1

                    # Zero forbidden meta-copy
                    body_text = page.evaluate("() => (document.body.innerText || '').toLowerCase()")
                    for bad in meta_copy_forbidden:
                        assert bad not in body_text, f"Forbidden meta-copy '{bad}' found on {route}"
                    report["hci_checks"] += 1

                    # All SVGs must have aria-label
                    svg_missing = page.evaluate(
                        "() => Array.from(document.querySelectorAll('svg')).filter(s => !(s.getAttribute('aria-label') || '').trim()).length"
                    )
                    assert svg_missing == 0, f"{svg_missing} SVGs missing aria-label on {route}"
                    report["hci_checks"] += 1

                # Deep interactive & HCI checks on /app
                page.goto(base_url + "/app", wait_until="networkidle")

                # Warm Paper House Design Style check
                bg = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
                assert bg in ("rgb(243, 237, 226)", "rgb(244, 237, 225)"), f"Unexpected body bg: {bg}"
                report["hci_checks"] += 1

                # Tap-target height >= 36px on primary interactive buttons
                small_btns = page.evaluate(
                    """() => Array.from(document.querySelectorAll('.sd-btn, .sd-pin'))
                        .filter(el => el.offsetParent !== null)
                        .map(el => ({ text: el.textContent.trim().slice(0, 30), h: el.getBoundingClientRect().height }))
                        .filter(x => x.h < 36)"""
                )
                assert len(small_btns) == 0, f"Buttons below 36px tap-target height at {vp_name}: {small_btns}"
                report["hci_checks"] += 1

                # Keyboard focusability via Tab
                page.keyboard.press("Tab")
                active_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert active_tag in ("A", "BUTTON", "INPUT", "TEXTAREA", "SELECT"), f"Tab did not focus interactive control: {active_tag}"
                report["hci_checks"] += 1

                # Interactive live backend tests on /app
                # 1. Run Physics (safe)
                page.get_by_role("button", name="Evaluate Parameters").click()
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('SAFE')")
                assert '"safe": true' in page.locator("#out-physics").inner_text()
                report["interactive_checks"] += 1

                # 2. Run Physics (unsafe hard-block) & verify modality-accurate payload
                captured_unsafe_body: List[Dict[str, Any]] = []

                def _on_request(req):
                    if req.method == "POST" and req.url.endswith("/api/physics/evaluate"):
                        try:
                            captured_unsafe_body.append(json.loads(req.post_data or "{}"))
                        except Exception:
                            pass

                page.on("request", _on_request)
                page.get_by_role("button", name="Test Unsafe Hard-Block").click()
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('BLOCKED')")
                assert '"safe": false' in page.locator("#out-physics").inner_text()
                assert len(captured_unsafe_body) >= 1
                sent = captured_unsafe_body[-1]
                assert "laser_power_mw_cm2" in sent and sent["laser_power_mw_cm2"] > 200.0
                for foreign_key in ("current_ua", "free_field_pnp_mpa", "dna_sequence", "film_thickness_um", "nir_irradiance_mw_mm2", "channels"):
                    assert foreign_key not in sent, f"Non-td-fnirs key '{foreign_key}' leaked into runPhysics(true) payload: {sent}"
                page.wait_for_function("() => document.getElementById('hitl-list').innerText.includes('Physics Safety Block')")
                report["interactive_checks"] += 1

                # 3. Simulate Clean Epoch & Inject Artifact Burst
                page.get_by_role("button", name="Simulate Clean Epoch").click()
                page.wait_for_function("() => document.getElementById('out-pccp').textContent.includes('snr_db')")
                assert '"passed": true' in page.locator("#out-pccp").inner_text()
                report["interactive_checks"] += 1

                page.get_by_role("button", name="Inject Artifact Burst").click()
                page.wait_for_function("() => document.getElementById('out-pccp').textContent.includes('\"passed\": false')")
                report["interactive_checks"] += 1

                # 4. DHF Readiness, FDA Q-Sub, Unit Economics
                page.get_by_role("button", name="DHF Readiness").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('overall_readiness_pct')")
                page.get_by_role("button", name="FDA Q-Sub & SAP").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('statistical_power')")
                page.get_by_role("button", name="Unit Economics & CPT").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('payer_pathway')")
                report["interactive_checks"] += 3

                # 5. Wave 1 Bespoke TD-fNIRS Simulator (#on-sim)
                page.locator("#on-ex-fail").click()
                assert "LASER LIMIT TRIP" in page.locator("#on-pill").inner_text()
                page.locator("#on-ex-safe").click()
                assert "SAFE" in page.locator("#on-pill").inner_text()
                # Also verify shallow separation fault via slider
                page.locator("#on-sd").fill("18")
                page.locator("#on-sd").dispatch_event("input")
                assert "TOO SHALLOW" in page.locator("#on-pill").inner_text()
                page.locator("#on-ex-safe").click()
                report["interactive_checks"] += 1

                # 6. Wave 2 4-Stage Neuro-ICU Stepper (#w2-flow)
                for step_idx in range(4):
                    btn = page.locator(f"#w2-flow [data-w2-step='{step_idx}']")
                    btn.click()
                    assert btn.get_attribute("aria-pressed") == "true"
                    other = (step_idx + 1) % 4
                    assert page.locator(f"#w2-flow [data-w2-step='{other}']").get_attribute("aria-pressed") == "false"
                assert "Vasospasm" in page.locator("#w2-title").inner_text()
                report["interactive_checks"] += 1

                # 7. Wave 3 Buyer ROI Comparator & Slider (#w3-roi)
                for cmp_idx in range(3):
                    cbtn = page.locator(f"#w3-roi [data-w3-cmp='{cmp_idx}']")
                    cbtn.click()
                    assert cbtn.get_attribute("aria-pressed") == "true"
                page.locator("#w3-vol").fill("150")
                page.locator("#w3-vol").dispatch_event("input")
                assert "150 patients / yr" in page.locator("#w3-vol-lbl").inner_text()
                report["interactive_checks"] += 1

                # Re-verify zero overflow after all dynamic UI interactions
                dims_after = page.evaluate(
                    "() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })"
                )
                assert dims_after["sw"] <= dims_after["iw"] + 2, (
                    f"Post-interaction overflow on /app at {vp_name}: {dims_after}"
                )
                assert len(console_errors) == 0, f"Console errors at {vp_name}: {console_errors}"
                assert len(page_errors) == 0, f"Page errors at {vp_name}: {page_errors}"

                report[vp_name] = {
                    "overflow_px": max(0, dims_after["sw"] - dims_after["iw"]),
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "status": "PASS",
                }
                context.close()
        finally:
            browser.close()

    return report


def main() -> None:
    print("=== OptiNeuro ICU (optineuro-icu) — 6-Dimension Full Verification Suite ===")
    with LiveEphemeralServer() as srv:
        r1 = run_backend_contract_tests(srv.base_url)
        print(f"[1/6 PASS] Backend API & Contract: {r1}")

        r2 = run_property_based_tests(srv.base_url)
        print(f"[2/6 PASS] Property-Based Fuzzing: {r2}")

        r3 = run_mutation_tests(srv.mod)
        print(f"[3/6 PASS] Mutation Testing: {r3}")

        r4 = run_load_concurrency_tests(srv.base_url, n_requests=60, max_workers=20)
        print(f"[4/6 PASS] Load & Concurrency (60 reqs): {r4}")

        r56 = run_playwright_e2e_and_hci(srv.base_url)
        print(f"[5-6/6 PASS] Playwright E2E + UX/HCI (Desktop 1440px & Mobile 390px): {r56}")

    print("=== ALL 6 DIMENSIONS PASSED 100% ===")


if __name__ == "__main__":
    main()
