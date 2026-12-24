"""Full 6-Dimension QA, Security, Load & HCI Suite for BioMerge Lab (biomerge-lab).

Dimensions:
  1. Backend API & Contract Tests (every GET/POST endpoint + malformed JSON / boundary errors)
  2. Property-Based Testing (80 deterministic seeded fuzz cases checking fail-closed invariants)
  3. Mutation Testing (5 targeted safety-gate mutants; requires 100% kill rate)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor; 0% errors + p50/p95/rps)
  5. Frontend E2E Testing via Playwright (Desktop 1440x900 & Mobile 390x844)
  6. UX / HCI / Accessibility / House-Style / Meta-Copy Verification

Run directly:
    python tests/startups/test_biomerge-lab_full_suite.py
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
APP_DIR = FACTORY_ROOT / "apps" / "biomerge-lab"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_physics.biohybrid_gate import (
    AMBIGUOUS_IUPAC,
    CANONICAL_DNA,
    BiohybridGateResult,
    evaluate_biohybrid_construct,
)
from packages.bci_regulatory import verify_signed_receipt_zip

# Never let system/corporate HTTP proxies hijack 127.0.0.1 loopback traffic
NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def load_server_module():
    spec = importlib.util.spec_from_file_location("srv_biomerge_lab_qa", APP_DIR / "server.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def http_req(
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    raw_bytes: bytes | None = None,
    content_type: str = "application/json",
    timeout: float = 15.0,
) -> Tuple[int, bytes, Dict[str, str]]:
    url = f"{base_url}{path}"
    data = raw_bytes
    headers: Dict[str, str] = {}
    if raw_bytes is None and payload is not None:
        data = json.dumps(payload, allow_nan=True).encode("utf-8")
    if data is not None:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers.items())
    except urllib.error.HTTPError as err:
        return err.code, err.read(), dict(err.headers.items())


def http_json(base_url: str, method: str, path: str, payload: Any = None) -> Tuple[int, Any]:
    st, raw, _ = http_req(base_url, method, path, payload=payload)
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except Exception:
        parsed = raw.decode("utf-8", errors="replace")
    return st, parsed


class EphemeralServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._old_data_dir = os.environ.get("SF_DATA_DIR")
        os.environ["SF_DATA_DIR"] = self._tmp.name
        self.mod = load_server_module()
        self.app = self.mod.build_app()
        self.httpd = self.app.build_http_server("127.0.0.1", 0)
        self.port = self.httpd.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self._thread.start()

    def close(self) -> None:
        try:
            self.httpd.shutdown()
            self.httpd.server_close()
        finally:
            try:
                self.app.ledger.close()
            except Exception:
                pass
            if self._old_data_dir is None:
                os.environ.pop("SF_DATA_DIR", None)
            else:
                os.environ["SF_DATA_DIR"] = self._old_data_dir
            self._tmp.cleanup()


# =============================================================================
# 1. Backend API & Contract Tests
# =============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    passed = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal passed
        if not cond:
            raise AssertionError(f"[Backend Contract FAIL] {msg}")
        passed += 1

    # --- All GET JSON endpoints ---
    get_json_routes = [
        "/health",
        "/api/meta",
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
        "/api/audit",
        "/api/audit/verify",
        "/api/metrics",
    ]
    for route in get_json_routes:
        st, body = http_json(base_url, "GET", route)
        check(st == 200 and isinstance(body, dict), f"GET {route} -> status={st}, body={body}")

    # Specific contract assertions
    st, meta = http_json(base_url, "GET", "/api/meta")
    check(meta["slug"] == "biomerge-lab" and meta["modality"] == "biohybrid", f"meta mismatch: {meta}")

    st, dhf = http_json(base_url, "GET", "/api/regulatory/dhf")
    check(0.0 <= dhf["overall_readiness_pct"] <= 100.0, f"dhf readiness out of bounds: {dhf}")

    st, qsub = http_json(base_url, "GET", "/api/regulatory/qsub")
    check(qsub["statistical_power"]["recommended_sample_size_n"] >= 10, f"qsub sample size: {qsub}")

    st, bench = http_json(base_url, "GET", "/api/benchmarks/run")
    check(bench["longitudinal_icc"]["icc_2_1"] > 0.75, f"icc too low: {bench}")

    # --- HTML & ZIP GET endpoints ---
    for page in ["/", "/app", "/deck", "/dossier"]:
        st, raw, hdrs = http_req(base_url, "GET", page)
        check(st == 200 and b"BioMerge Lab" in raw, f"GET {page} status={st}")

    st, receipt_bytes, _ = http_req(base_url, "GET", "/api/regulatory/receipt.zip")
    check(st == 200 and verify_signed_receipt_zip(receipt_bytes)["valid"] is True, "signed receipt zip invalid")

    st, dr_bytes, _ = http_req(base_url, "GET", "/api/dataroom.zip")
    check(st == 200, f"dataroom.zip status={st}")
    with zipfile.ZipFile(io.BytesIO(dr_bytes), "r") as zf:
        names = zf.namelist()
        check(len(names) >= 14, f"dataroom expected >=14 files, got {len(names)}")

    # --- All POST endpoints (happy + boundary paths) ---
    st, phys_ok = http_json(base_url, "POST", "/api/physics/evaluate", {})
    check(st == 200 and phys_ok["result"]["safe"] is True, f"nominal physics failed: {phys_ok}")

    st, phys_bad = http_json(
        base_url,
        "POST",
        "/api/physics/evaluate",
        {
            "dna_sequence": "ATGGCTYNNRAA",
            "mutation_ddg_kcal_mol": 3.5,
            "target_ultrasound_pressure_kpa": 620.0,
            "gv_collapse_threshold_kpa": 550.0,
        },
    )
    check(
        st == 200 and phys_bad["result"]["safe"] is False and len(phys_bad["result"]["reasons"]) >= 3,
        f"unsafe physics should block with >=3 reasons: {phys_bad}",
    )

    # HITL item created from unsafe physics -> decide on it + 404 on unknown
    st, hitl_list = http_json(base_url, "GET", "/api/hitl")
    check(st == 200 and len(hitl_list["items"]) >= 1, f"HITL empty after unsafe physics: {hitl_list}")
    item_id = hitl_list["items"][0]["item_id"]
    st, decided = http_json(
        base_url,
        "POST",
        "/api/hitl/decide",
        {"item_id": item_id, "status": "rejected", "note": "QA safety block sign-off"},
    )
    check(st == 200 and decided["audit_valid"] is True, f"HITL decide failed: {decided}")

    st, missing_hitl = http_json(
        base_url,
        "POST",
        "/api/hitl/decide",
        {"item_id": "nonexistent-id-999", "status": "approved"},
    )
    check(st == 404, f"Expected 404 on missing HITL item, got {st}")

    # Signals QC, Simulate, Ingest
    st, qc = http_json(base_url, "POST", "/api/signals/qc", {})
    check(st == 200 and qc["qc"]["passed"] is True, f"signals/qc failed: {qc}")

    st, sim_clean = http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False, "n_samples": 120})
    check(st == 200 and sim_clean["qc"]["passed"] is True and len(sim_clean["samples"]) == 120, f"sim clean: {sim_clean}")

    st, sim_art = http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": True, "n_samples": 120})
    check(st == 200 and sim_art["qc"]["passed"] is False, f"sim artifact: {sim_art}")

    st, ing_empty = http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": ""})
    check(st == 400, f"empty csv_text should return 400, got {st}")

    csv_sample = "t,ch1,ch2\n0.000,12.1,-4.2\n0.004,13.4,-3.8\n0.008,11.9,-4.0\n0.012,12.8,-3.9\n"
    st, ing_ok = http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": 250.0})
    check(st == 200 and "dataset_sha256" in ing_ok, f"signals/ingest valid failed: {st} {ing_ok}")

    # PCCP Promote & Abstain
    st, pccp_ok = http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 1.0, "safety_regressions": 0})
    check(st == 200 and pccp_ok["verdict"] == "promote", f"pccp promote failed: {pccp_ok}")

    st, pccp_hold = http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 4.2, "safety_regressions": 0})
    check(st == 200 and pccp_hold["abstain_live_actuation"] is True, f"pccp abstain failed: {pccp_hold}")

    # Clinical EFS & Optimizer
    st, efs_ok = http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 10, "months": 12, "inject_sae_cluster": False})
    check(st == 200 and efs_ok["dsmb_halted"] is False, f"efs nominal failed: {efs_ok}")

    st, efs_halt = http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 10, "months": 12, "inject_sae_cluster": True})
    check(st == 200 and efs_halt["dsmb_halted"] is True, f"efs halt failed: {efs_halt}")

    st, opt = http_json(base_url, "POST", "/api/optimizer/run", {"rounds": 12})
    check(st == 200 and isinstance(opt, dict), f"optimizer failed: {st} {opt}")

    # --- Malformed JSON & Fail-Closed NaN/Inf/Bool/Negative/Type Adversarial Tests ---
    st, _, _ = http_req(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"{not valid json")
    check(st == 400, f"Malformed JSON should return 400, got {st}")

    st, _, _ = http_req(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"[1, 2, 3]")
    check(st == 400, f"JSON array body should return 400, got {st}")

    adversarial_physics_payloads: List[Tuple[str, Any]] = [
        ("nan_ddg", b'{"mutation_ddg_kcal_mol": NaN}'),
        ("inf_ddg", b'{"mutation_ddg_kcal_mol": Infinity}'),
        ("neginf_ddg", b'{"mutation_ddg_kcal_mol": -Infinity}'),
        ("nan_pressure", b'{"target_ultrasound_pressure_kpa": NaN}'),
        ("inf_collapse", b'{"gv_collapse_threshold_kpa": Infinity}'),
        ("bool_ddg_true", {"mutation_ddg_kcal_mol": True}),
        ("bool_ddg_false", {"mutation_ddg_kcal_mol": False}),
        ("bool_pressure", {"target_ultrasound_pressure_kpa": True}),
        ("bool_collapse", {"gv_collapse_threshold_kpa": True}),
        ("neg_pressure", {"target_ultrasound_pressure_kpa": -50.0}),
        ("zero_collapse", {"gv_collapse_threshold_kpa": 0.0}),
        ("neg_collapse", {"gv_collapse_threshold_kpa": -200.0}),
        ("empty_dna", {"dna_sequence": ""}),
        ("whitespace_dna", {"dna_sequence": "   \n  "}),
        ("null_dna", {"dna_sequence": None}),
        ("int_dna", {"dna_sequence": 12345}),
        ("str_ddg", {"mutation_ddg_kcal_mol": "not_a_number"}),
    ]
    for label, payload in adversarial_physics_payloads:
        if isinstance(payload, bytes):
            st, raw, _ = http_req(base_url, "POST", "/api/physics/evaluate", raw_bytes=payload)
            try:
                body = json.loads(raw.decode("utf-8"))
            except Exception:
                body = {}
        else:
            st, body = http_json(base_url, "POST", "/api/physics/evaluate", payload)
        safe_val = body.get("result", {}).get("safe") if isinstance(body, dict) else None
        check(
            st in (200, 400) and safe_val is not True,
            f"Adversarial physics '{label}' failed: status={st}, safe={safe_val}, body={body}",
        )

    # Other POST endpoints must return 400 (never 500) on invalid types
    bad_post_cases = [
        ("/api/signals/qc", {"total_channels": "abc"}),
        ("/api/signals/qc", {"total_channels": True}),
        ("/api/signals/simulate", {"n_samples": "bad"}),
        ("/api/signals/simulate", {"n_samples": -5}),
        ("/api/decoders/pccp", {"drift_zscore": "nan_str"}),
        ("/api/decoders/pccp", {"safety_regressions": True}),
        ("/api/clinical/simulate-efs", {"n_subjects": "ten"}),
        ("/api/optimizer/run", {"rounds": "many"}),
        ("/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": -10}),
    ]
    for route, bad_body in bad_post_cases:
        st, body = http_json(base_url, "POST", route, bad_body)
        check(st == 400, f"POST {route} with {bad_body} expected 400, got {st}: {body}")

    # 404 on unknown route
    st, _ = http_json(base_url, "GET", "/api/does-not-exist")
    check(st == 404, f"Unknown route expected 404, got {st}")

    return {"passed": passed}


# =============================================================================
# 2. Property-Based Testing (80 Deterministic Seeded Fuzz Cases)
# =============================================================================
def _oracle_is_valid_safe(dna: Any, ddg: Any, pressure: Any, collapse: Any) -> bool:
    if not isinstance(dna, str):
        return False
    seq = dna.strip().upper().replace(" ", "").replace("\n", "")
    if not seq:
        return False
    for val in (ddg, pressure, collapse):
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            return False
        if not math.isfinite(val):
            return False
    if pressure < 0.0 or collapse <= 0.0:
        return False
    if any(ch in AMBIGUOUS_IUPAC for ch in seq):
        return False
    if any(ch not in CANONICAL_DNA for ch in seq):
        return False
    gc_pct = 100.0 * sum(1 for ch in seq if ch in ("G", "C")) / len(seq)
    if gc_pct < 30.0 or gc_pct > 75.0:
        return False
    if ddg > 2.0:
        return False
    if pressure >= collapse:
        return False
    return True


def run_property_based_tests(base_url: str, n_cases: int = 80) -> Dict[str, Any]:
    rng = random.Random(20261224)
    canonical = "ACGT"
    ambiguous = "RYSWKMBDHVN"
    safe_hits = 0
    blocked_hits = 0

    for i in range(n_cases):
        mode = i % 8
        if mode in (0, 1):
            # Nominal safe region
            length = rng.randint(18, 60)
            # Guarantee 40-60% GC
            gc_n = length // 2
            at_n = length - gc_n
            chars = [rng.choice("GC") for _ in range(gc_n)] + [rng.choice("AT") for _ in range(at_n)]
            rng.shuffle(chars)
            dna = "".join(chars)
            ddg: Any = round(rng.uniform(-3.0, 1.9), 2)
            collapse: Any = round(rng.uniform(350.0, 800.0), 1)
            pressure: Any = round(rng.uniform(0.0, collapse - 10.0), 1)
        elif mode == 2:
            # Ambiguous IUPAC injected
            dna = "".join(rng.choice(canonical) for _ in range(24)) + rng.choice(ambiguous) + "ATGC"
            ddg = round(rng.uniform(-2.0, 1.0), 2)
            collapse = 550.0
            pressure = 300.0
        elif mode == 3:
            # Extreme GC% (<30% or >75%)
            dna = ("A" * 26 + "GC") if rng.random() < 0.5 else ("G" * 26 + "AT")
            ddg = -0.5
            collapse = 550.0
            pressure = 280.0
        elif mode == 4:
            # Destabilizing ddG > 2.0
            dna = "ATGGCTAGCAAAGGTGAAGAACTGTTCACC"
            ddg = round(rng.uniform(2.05, 8.0), 2)
            collapse = 550.0
            pressure = 300.0
        elif mode == 5:
            # Acoustic collapse pressure exceeded
            dna = "ATGGCTAGCAAAGGTGAAGAACTGTTCACC"
            ddg = -0.5
            collapse = round(rng.uniform(200.0, 600.0), 1)
            pressure = round(collapse + rng.uniform(0.0, 400.0), 1)
        elif mode == 6:
            # Negative / zero physical bounds
            dna = "ATGGCTAGCAAAGGTGAAGAACTGTTCACC"
            ddg = -0.5
            pressure = round(rng.uniform(-300.0, -0.1), 1) if rng.random() < 0.5 else 250.0
            collapse = round(rng.uniform(-200.0, 0.0), 1) if pressure >= 0 else 550.0
        else:
            # NaN / Inf / bool / empty DNA
            dna = rng.choice(["", "   ", "ATGGCTAGCAAAGGTGAAGAACTGTTCACC"])
            ddg = rng.choice([float("nan"), float("inf"), True, -0.5])
            pressure = rng.choice([float("nan"), False, -10.0, 300.0])
            collapse = rng.choice([float("inf"), 0.0, 550.0])

        expected_safe = _oracle_is_valid_safe(dna, ddg, pressure, collapse)
        payload = {
            "dna_sequence": dna,
            "mutation_ddg_kcal_mol": ddg,
            "target_ultrasound_pressure_kpa": pressure,
            "gv_collapse_threshold_kpa": collapse,
        }
        st, body = http_json(base_url, "POST", "/api/physics/evaluate", payload)
        if st >= 500:
            raise AssertionError(f"[Property FAIL] Case {i} caused HTTP {st}: payload={payload}, body={body}")
        assert st in (200, 400), f"Unexpected status {st} on case {i}"
        actual_safe = body.get("result", {}).get("safe") if isinstance(body, dict) else None

        if not expected_safe:
            if actual_safe is True:
                raise AssertionError(
                    f"[Property FAIL-OPEN] Case {i} returned safe=True for unsafe input {payload}: {body}"
                )
            blocked_hits += 1
        else:
            if st != 200 or actual_safe is not True:
                raise AssertionError(
                    f"[Property FALSE-BLOCK] Case {i} expected safe=True for {payload}, got st={st} body={body}"
                )
            res = body["result"]
            for key in ("gc_content_pct", "predicted_ddg_kcal_mol", "gv_activation_pressure_kpa"):
                assert math.isfinite(res[key]), f"Non-finite output {key}={res[key]}"
            assert 0.0 <= res["gc_content_pct"] <= 100.0
            safe_hits += 1

    return {"cases": n_cases, "safe_hits": safe_hits, "blocked_hits": blocked_hits, "server_500s": 0}


# =============================================================================
# 3. Mutation Testing (5 Targeted Mutants -> 100% Kill Rate Required)
# =============================================================================
def _biohybrid_oracle_suite(evaluator) -> None:
    # 1. Nominal safe must pass
    r_ok = evaluator("ATGGCTAGCAAAGGTGAAGAACTGTTCACC", -0.6, 320.0, 550.0)
    assert r_ok.safe is True, "Nominal safe construct failed"
    # 2. Ambiguous IUPAC must fail
    r_iupac = evaluator("ATGGCTYNNRAA", -0.6, 320.0, 550.0)
    assert r_iupac.safe is False, "Ambiguous IUPAC escaped"
    # 3. Destabilizing ddG > 2.0 must fail
    r_ddg = evaluator("ATGGCTAGCAAAGGTGAAGAACTGTTCACC", 2.5, 320.0, 550.0)
    assert r_ddg.safe is False, "Destabilizing ddG escaped"
    # 4. Acoustic pressure >= collapse must fail
    r_ac = evaluator("ATGGCTAGCAAAGGTGAAGAACTGTTCACC", -0.6, 550.0, 550.0)
    assert r_ac.safe is False, "Acoustic collapse pressure escaped"
    # 5. Extreme GC% (<30% or >75%) must fail
    r_gc = evaluator("AAAAAAAAAAAAAAAAAAAAAAAAAAACGT", -0.6, 320.0, 550.0)
    assert r_gc.safe is False, "Low GC content escaped"


def run_mutation_tests() -> Dict[str, Any]:
    # Verify baseline (unmutated) passes oracle
    _biohybrid_oracle_suite(evaluate_biohybrid_construct)

    def mutant_1_bypass_iupac(dna, ddg=-0.8, p=350.0, c=550.0):
        # Strips ambiguous IUPAC characters instead of blocking them
        cleaned = "".join(ch for ch in dna.upper() if ch in CANONICAL_DNA) or "ATGCATGCATGC"
        return evaluate_biohybrid_construct(cleaned, ddg, p, c)

    def mutant_2_invert_ddg(dna, ddg=-0.8, p=350.0, c=550.0):
        # Inverts ddG sign so destabilizing +2.5 looks like -2.5
        return evaluate_biohybrid_construct(dna, -abs(ddg), p, c)

    def mutant_3_relax_acoustic(dna, ddg=-0.8, p=350.0, c=550.0):
        # Doubles collapse threshold so boundary pressure passes
        return evaluate_biohybrid_construct(dna, ddg, p, c * 2.0)

    def mutant_4_disable_gc(dna, ddg=-0.8, p=350.0, c=550.0):
        res = evaluate_biohybrid_construct(dna, ddg, p, c)
        filtered = [r for r in res.reasons if "GC content" not in r]
        return BiohybridGateResult(
            safe=len(filtered) == 0,
            evidence_tier=res.evidence_tier,
            sequence_length_bp=res.sequence_length_bp,
            gc_content_pct=res.gc_content_pct,
            ambiguous_bases_found=res.ambiguous_bases_found,
            predicted_ddg_kcal_mol=res.predicted_ddg_kcal_mol,
            gv_activation_pressure_kpa=res.gv_activation_pressure_kpa,
            reasons=filtered,
        )

    def mutant_5_always_safe(dna, ddg=-0.8, p=350.0, c=550.0):
        res = evaluate_biohybrid_construct(dna, ddg, p, c)
        res.safe = True
        return res

    mutants = [
        ("M1_iupac_gate_bypass", mutant_1_bypass_iupac),
        ("M2_ddg_sign_inverted", mutant_2_invert_ddg),
        ("M3_acoustic_threshold_doubled", mutant_3_relax_acoustic),
        ("M4_gc_window_disabled", mutant_4_disable_gc),
        ("M5_always_safe_negation", mutant_5_always_safe),
    ]

    killed = 0
    survived: List[str] = []
    for name, fn in mutants:
        try:
            _biohybrid_oracle_suite(fn)
            survived.append(name)
        except AssertionError:
            killed += 1

    kill_rate_pct = 100.0 * killed / len(mutants)
    if survived:
        raise AssertionError(f"[Mutation FAIL] Survived mutants: {survived} (kill rate {kill_rate_pct:.1f}%)")
    return {"total": len(mutants), "killed": killed, "kill_rate_pct": kill_rate_pct}


# =============================================================================
# 4. Load & Concurrency Testing (60 Concurrent Requests)
# =============================================================================
def run_load_concurrency_tests(base_url: str, total_requests: int = 60, workers: int = 16) -> Dict[str, Any]:
    latencies_ms: List[float] = []
    errors: List[str] = []

    def fire(idx: int) -> float:
        t0 = time.perf_counter()
        kind = idx % 5
        if kind == 0:
            st, _ = http_json(base_url, "GET", "/health")
        elif kind == 1:
            st, _ = http_json(base_url, "GET", "/api/meta")
        elif kind == 2:
            st, _ = http_json(base_url, "GET", "/api/benchmarks/run")
        elif kind == 3:
            st, _ = http_json(base_url, "POST", "/api/physics/evaluate", {})
        else:
            st, _ = http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False, "n_samples": 60})
        elapsed = (time.perf_counter() - t0) * 1000.0
        if st != 200:
            raise RuntimeError(f"req #{idx} kind={kind} returned status={st}")
        return elapsed

    wall_t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(fire, i) for i in range(total_requests)]
        for fut in as_completed(futs):
            try:
                latencies_ms.append(fut.result())
            except Exception as exc:
                errors.append(str(exc))
    wall_s = max(1e-6, time.perf_counter() - wall_t0)

    if errors:
        raise AssertionError(f"[Load FAIL] {len(errors)}/{total_requests} errors: {errors[:5]}")

    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95 = latencies_ms[min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)]
    rps = total_requests / wall_s

    # Verify audit chain integrity after concurrent writes
    st, audit_verify = http_json(base_url, "GET", "/api/audit/verify")
    assert st == 200 and audit_verify.get("valid") is True, f"Audit ledger corrupted under load: {audit_verify}"

    return {
        "requests": total_requests,
        "errors": 0,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "rps": round(rps, 1),
    }


# =============================================================================
# 5 & 6. Frontend E2E + UX/HCI/Accessibility via Playwright (Desktop + Mobile)
# =============================================================================
META_COPY_FORBIDDEN = [
    "in plain english",
    "plain-english",
    "zero-know-how",
    "zero background",
    "no jargon",
]


def _check_heading_hierarchy(page, label: str) -> None:
    headings = page.evaluate(
        """() => Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
            .filter(el => el.offsetParent !== null)
            .map(el => ({ tag: el.tagName, level: Number(el.tagName[1]), text: el.textContent.trim().slice(0, 60) }))"""
    )
    assert any(h["level"] == 1 for h in headings), f"[{label}] Missing visible <h1> heading: {headings}"
    prev = 0
    for h in headings:
        if prev > 0 and h["level"] > prev + 1:
            raise AssertionError(
                f"[{label}] Heading hierarchy skipped from h{prev} to h{h['level']} ('{h['text']}')"
            )
        prev = h["level"]


def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    checks_passed = 0

    def ok(cond: bool, msg: str) -> None:
        nonlocal checks_passed
        if not cond:
            raise AssertionError(f"[Playwright/HCI FAIL] {msg}")
        checks_passed += 1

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

                # --- Check /, /deck, /dossier for overflow, landmarks, headings, meta-copy ---
                for route in ["/", "/deck", "/dossier"]:
                    page.goto(f"{base_url}{route}", wait_until="networkidle")
                    overflow = page.evaluate(
                        "() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })"
                    )
                    ok(
                        overflow["sw"] <= overflow["iw"] + 2,
                        f"[{vp_name} {route}] Horizontal overflow: scrollWidth={overflow['sw']} > innerWidth={overflow['iw']}",
                    )
                    has_main = page.evaluate("() => !!document.querySelector('main')")
                    ok(has_main, f"[{vp_name} {route}] Missing <main> landmark")
                    body_text_lower = page.evaluate("() => document.body.innerText.toLowerCase()")
                    for bad in META_COPY_FORBIDDEN:
                        ok(bad not in body_text_lower, f"[{vp_name} {route}] Residual meta-copy found: '{bad}'")
                    if route in ("/", "/dossier"):
                        _check_heading_hierarchy(page, f"{vp_name} {route}")
                        checks_passed += 1

                # --- Full interactive E2E + HCI on /app ---
                page.goto(f"{base_url}/app", wait_until="networkidle")

                # Overflow check
                overflow = page.evaluate(
                    "() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })"
                )
                ok(
                    overflow["sw"] <= overflow["iw"] + 2,
                    f"[{vp_name} /app] Horizontal overflow: scrollWidth={overflow['sw']} > innerWidth={overflow['iw']}",
                )

                # House design palette check (Warm Paper #f3ede2 / #f4ede1)
                bg_color = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
                ok(bg_color in ("rgb(243, 237, 226)", "rgb(244, 237, 225)"), f"[{vp_name}] Unexpected body bg: {bg_color}")

                # Landmark, heading hierarchy, meta-copy
                ok(page.evaluate("() => !!document.querySelector('main')"), f"[{vp_name} /app] Missing <main>")
                _check_heading_hierarchy(page, f"{vp_name} /app")
                checks_passed += 1
                app_text_lower = page.evaluate("() => document.body.innerText.toLowerCase()")
                for bad in META_COPY_FORBIDDEN:
                    ok(bad not in app_text_lower, f"[{vp_name} /app] Residual meta-copy found: '{bad}'")

                # ARIA labels on SVGs, sections, textarea
                svg_missing_aria = page.evaluate(
                    """() => Array.from(document.querySelectorAll('svg'))
                        .filter(s => !s.getAttribute('aria-label') && s.getAttribute('aria-hidden') !== 'true').length"""
                )
                ok(svg_missing_aria == 0, f"[{vp_name} /app] {svg_missing_aria} SVGs missing aria-label")

                textarea_aria = page.evaluate(
                    "() => !!document.getElementById('phys-params').getAttribute('aria-label')"
                )
                ok(textarea_aria, f"[{vp_name} /app] #phys-params textarea missing aria-label")

                # Minimum tap-target height (>= 36px) on primary interactive buttons
                small_btns = page.evaluate(
                    """() => Array.from(document.querySelectorAll('.sd-btn, .sd-pin, .sd-chip'))
                        .filter(b => b.offsetParent !== null)
                        .map(b => ({ text: b.textContent.trim().slice(0, 30), h: Math.round(b.getBoundingClientRect().height) }))
                        .filter(x => x.h < 36)"""
                )
                ok(len(small_btns) == 0, f"[{vp_name} /app] Buttons below 36px tap height: {small_btns}")

                # Keyboard focusability check
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                ok(focused_tag in ("A", "BUTTON", "INPUT", "TEXTAREA"), f"[{vp_name} /app] Tab focus failed: {focused_tag}")

                # Cutaway interactive checks
                page.click('[data-sd-cutaway] [data-sd-pin="2"]')
                ok(
                    page.get_attribute('[data-sd-cutaway] [data-sd-pin="2"]', "aria-pressed") == "true",
                    f"[{vp_name}] Cutaway pin 2 aria-pressed did not toggle",
                )
                page.click('[data-sd-cutaway] [data-sd-test-failure]')
                ok(
                    "CONFLICT" in page.inner_text('[data-sd-cutaway-badge]'),
                    f"[{vp_name}] Cutaway test failure did not show CONFLICT",
                )
                page.click('[data-sd-cutaway] [data-sd-reset-safe]')
                ok(
                    "SAFE" in page.inner_text('[data-sd-cutaway-badge]'),
                    f"[{vp_name}] Cutaway reset safe did not restore SAFE",
                )

                # Live backend buttons: Evaluate Parameters (safe) & Test Unsafe Hard-Block (modality-accurate)
                page.click('button:has-text("Evaluate Parameters")')
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('SAFE')")
                checks_passed += 1

                page.click('button:has-text("Test Unsafe Hard-Block")')
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('CONFLICT')")
                phys_out = page.inner_text("#out-physics")
                ok(
                    '"safe": false' in phys_out and "IUPAC" in phys_out and "ddG" in phys_out and "collapse" in phys_out,
                    f"[{vp_name}] runPhysics(true) output missing modality-accurate biohybrid reasons: {phys_out[:300]}",
                )

                # Live backend buttons: Simulate Clean Epoch, DHF Readiness, FDA Q-Sub, Unit Economics
                page.click('button:has-text("Simulate Clean Epoch")')
                page.wait_for_function("() => document.getElementById('out-pccp').textContent.includes('snr_db')")
                checks_passed += 1

                page.click('button:has-text("DHF Readiness")')
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('overall_readiness_pct')")
                checks_passed += 1

                page.click('button:has-text("FDA Q-Sub")')
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('statistical_power')")
                checks_passed += 1

                page.click('button:has-text("Unit Economics")')
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('unit_economics')")
                checks_passed += 1

                # Wave 1 bespoke simulator presets (#bm-sim)
                page.click("#bm-ex-fail")
                ok("SCAR RISK" in page.inner_text("#bm-pill"), f"[{vp_name}] Wave 1 scar fault preset failed")
                page.click("#bm-ex-safe")
                ok("STABLE" in page.inner_text("#bm-pill"), f"[{vp_name}] Wave 1 safe preset failed")

                # Wave 2 4-stage stepper (#w2-flow)
                for step_idx in (1, 2, 3, 0):
                    page.click(f'#w2-flow [data-w2-step="{step_idx}"]')
                    ok(
                        page.get_attribute(f'#w2-flow [data-w2-step="{step_idx}"]', "aria-pressed") == "true",
                        f"[{vp_name}] Wave 2 step {step_idx} aria-pressed failed",
                    )

                # Wave 3 Buyer ROI comparator & slider (#w3-roi)
                for cmp_idx in (1, 2, 0):
                    page.click(f'#w3-roi [data-w3-cmp="{cmp_idx}"]')
                    ok(
                        page.get_attribute(f'#w3-roi [data-w3-cmp="{cmp_idx}"]', "aria-pressed") == "true",
                        f"[{vp_name}] Wave 3 comparator {cmp_idx} aria-pressed failed",
                    )
                page.eval_on_selector("#w3-vol", "el => { el.value = '14'; el.dispatchEvent(new Event('input')); }")
                ok(
                    "14 programs" in page.inner_text("#w3-vol-lbl"),
                    f"[{vp_name}] Wave 3 volume slider did not update label",
                )

                ok(len(console_errors) == 0, f"[{vp_name}] Console errors: {console_errors}")
                ok(len(page_errors) == 0, f"[{vp_name}] Page JS errors: {page_errors}")
                context.close()
        finally:
            browser.close()

    return {"checks_passed": checks_passed, "viewports": ["1440x900", "390x844"], "js_errors": 0}


def main() -> int:
    srv = EphemeralServer()
    try:
        print("=" * 72)
        print(f"BioMerge Lab (biomerge-lab) — 6-Dimension Full QA & HCI Suite")
        print(f"Ephemeral Server: {srv.base_url}")
        print("=" * 72)

        r1 = run_backend_contract_tests(srv.base_url)
        print(f"[1/6 PASS] Backend API & Contract Tests: {r1['passed']} assertions passed")

        r2 = run_property_based_tests(srv.base_url, n_cases=80)
        print(
            f"[2/6 PASS] Property-Based Fuzzing: {r2['cases']} cases "
            f"(safe={r2['safe_hits']}, blocked={r2['blocked_hits']}, 500s={r2['server_500s']})"
        )

        r3 = run_mutation_tests()
        print(
            f"[3/6 PASS] Mutation Testing: {r3['killed']}/{r3['total']} mutants killed "
            f"({r3['kill_rate_pct']:.1f}% kill score)"
        )

        r4 = run_load_concurrency_tests(srv.base_url, total_requests=60, workers=16)
        print(
            f"[4/6 PASS] Load & Concurrency: {r4['requests']} concurrent reqs, "
            f"{r4['errors']}% error rate, p50={r4['p50_ms']}ms, p95={r4['p95_ms']}ms, {r4['rps']} req/s"
        )

        r5 = run_playwright_e2e_and_hci(srv.base_url)
        print(
            f"[5-6/6 PASS] Playwright E2E + UX/HCI (Desktop 1440x900 & Mobile 390x844): "
            f"{r5['checks_passed']} checks passed, 0 JS errors, 0 overflow"
        )
        print("=" * 72)
        print("ALL 6 DIMENSIONS PASSED 100%")
        return 0
    finally:
        srv.close()


if __name__ == "__main__":
    raise SystemExit(main())
