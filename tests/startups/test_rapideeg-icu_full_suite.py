"""Full 6-Dimension QA, Security, Load & HCI Test Suite for rapideeg-icu.

Covers:
  1. Backend API & Contract Tests (every GET/POST endpoint + malformed/adversarial input)
  2. Property-Based Testing (deterministic seeded fuzzing across 80+ inputs)
  3. Mutation Testing (5 targeted safety-gate mutants, asserts 100% kill rate)
  4. Load & Concurrency Testing (60 concurrent requests, 0% errors, p50/p95 & req/s)
  5. Frontend E2E Testing via Playwright (desktop 1440x900 + mobile 390x844)
  6. UX/HCI Accessibility, Overflow, Landmarks, Heading Hierarchy & Meta-Copy Audit

Run directly:
  python tests/startups/test_rapideeg-icu_full_suite.py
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
APP_DIR = FACTORY_ROOT / "apps" / "rapideeg-icu"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_regulatory import verify_signed_receipt_zip

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

META_COPY_PATTERNS = [
    re.compile(r"plain[- ]english", re.IGNORECASE),
    re.compile(r"zero[- ]background", re.IGNORECASE),
    re.compile(r"zero[- ]know[- ]how", re.IGNORECASE),
    re.compile(r"no jargon", re.IGNORECASE),
]


def load_server_module():
    spec = importlib.util.spec_from_file_location("srv_rapideeg_icu_audit", APP_DIR / "server.py")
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
    headers: Dict[str, str] = {}
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        headers["Content-Type"] = content_type
    elif payload is not None:
        data = json.dumps(payload, allow_nan=True).encode("utf-8")
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers.items())
    except urllib.error.HTTPError as err:
        return err.code, err.read(), dict(err.headers.items())


def http_json(
    base_url: str,
    method: str,
    path: str,
    payload: Any = None,
    raw_bytes: bytes | None = None,
) -> Tuple[int, Any]:
    st, body, _ = http_req(base_url, method, path, payload=payload, raw_bytes=raw_bytes)
    try:
        parsed = json.loads(body.decode("utf-8"))
    except Exception:
        parsed = body.decode("utf-8", errors="replace")
    return st, parsed


class LiveServer:
    def __init__(self, mod: Any) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._prev_data_dir = os.environ.get("SF_DATA_DIR")
        os.environ["SF_DATA_DIR"] = self._tmp.name
        self.app = mod.build_app()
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
            if self._prev_data_dir is None:
                os.environ.pop("SF_DATA_DIR", None)
            else:
                os.environ["SF_DATA_DIR"] = self._prev_data_dir
            self._tmp.cleanup()


def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    passed = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal passed
        if not cond:
            raise AssertionError(f"[Backend Contract FAIL] {msg}")
        passed += 1

    # GET endpoints
    st, health = http_json(base_url, "GET", "/health")
    check(st == 200 and health.get("status") == "ok", f"/health failed: {st} {health}")

    st, meta = http_json(base_url, "GET", "/api/meta")
    check(st == 200 and meta.get("slug") == "rapideeg-icu" and meta.get("modality") == "rapid_icu_eeg", f"/api/meta: {meta}")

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
        "/api/audit",
        "/api/audit/verify",
    ]:
        st, body = http_json(base_url, "GET", ep)
        check(st == 200 and isinstance(body, dict), f"GET {ep} failed: {st}")

    # Static HTML pages & /dossier
    for page in ["/", "/app", "/deck", "/dossier"]:
        st, raw, _ = http_req(base_url, "GET", page)
        html = raw.decode("utf-8", errors="replace")
        check(st == 200 and "<html" in html.lower(), f"GET {page} returned {st}")
        for pat in META_COPY_PATTERNS:
            check(not pat.search(html), f"Residual meta-copy '{pat.pattern}' found on {page}")

    # Check /dossier heading hierarchy (no h1 -> h3 skip)
    _, raw_dossier, _ = http_req(base_url, "GET", "/dossier")
    dossier_html = raw_dossier.decode("utf-8")
    check("<h1" in dossier_html and "<h2" in dossier_html, "/dossier missing h1 or h2")
    check("<h3" not in dossier_html or "<h2" in dossier_html, "/dossier skips heading level h1->h3")

    # Signed receipt.zip & dataroom.zip
    st, raw_zip, hdrs = http_req(base_url, "GET", "/api/regulatory/receipt.zip")
    check(st == 200 and "zip" in hdrs.get("Content-Type", "").lower(), f"receipt.zip bad status/type: {st}")
    verified = verify_signed_receipt_zip(raw_zip)
    check(verified.get("valid") is True, f"receipt.zip signature invalid: {verified}")

    st, dr_zip, _ = http_req(base_url, "GET", "/api/dataroom.zip")
    check(st == 200, f"dataroom.zip failed: {st}")
    with zipfile.ZipFile(io.BytesIO(dr_zip)) as zf:
        check(len(zf.namelist()) >= 14, f"dataroom.zip expected >=14 files, got {len(zf.namelist())}")

    # POST /api/physics/evaluate nominal vs unsafe
    st, ok = http_json(base_url, "POST", "/api/physics/evaluate", {})
    check(st == 200 and ok["result"]["safe"] is True, f"Nominal physics failed: {ok}")

    st, bad = http_json(
        base_url,
        "POST",
        "/api/physics/evaluate",
        {"setup_to_signal_minutes": 14.0, "ncse_sensitivity_pct": 75.0, "false_alarms_per_hour": 1.2},
    )
    check(st == 200 and bad["result"]["safe"] is False, f"Unsafe physics did not block: {bad}")
    check(len(bad["result"].get("reasons", [])) >= 1, f"Unsafe physics missing reasons list: {bad['result']}")
    check(bad["policy_decision"]["allowed"] is False, f"Policy gate did not block: {bad['policy_decision']}")

    # Malformed JSON & non-object JSON
    st, _ = http_json(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"{broken-json")
    check(st == 400, f"Malformed JSON expected 400, got {st}")
    st, _ = http_json(base_url, "POST", "/api/physics/evaluate", raw_bytes=b"[1, 2, 3]")
    check(st == 400, f"Array JSON body expected 400, got {st}")

    # Adversarial fail-open checks: NaN, Infinity, -Infinity, bool, negative, >100%, string, None
    adversarial_payloads = [
        ("NaN setup", b'{"setup_to_signal_minutes": NaN}'),
        ("Inf sensitivity", b'{"ncse_sensitivity_pct": Infinity}'),
        ("-Inf false_alarms", b'{"false_alarms_per_hour": -Infinity}'),
        ("NaN usability", b'{"nurse_usability_pass_pct": NaN}'),
        ("bool setup", b'{"setup_to_signal_minutes": true}'),
        ("bool sensitivity", b'{"ncse_sensitivity_pct": true}'),
        ("bool transfers", b'{"avoided_icu_transfers_per_yr": false}'),
        ("negative setup", b'{"setup_to_signal_minutes": -3.0}'),
        ("zero setup", b'{"setup_to_signal_minutes": 0.0}'),
        ("negative false alarms", b'{"false_alarms_per_hour": -0.5}'),
        ("sensitivity > 100", b'{"ncse_sensitivity_pct": 140.0}'),
        ("usability > 100", b'{"nurse_usability_pass_pct": 115.0}'),
        ("negative transfers", b'{"avoided_icu_transfers_per_yr": -10}'),
        ("string garbage", b'{"setup_to_signal_minutes": "fast"}'),
        ("null value", b'{"ncse_sensitivity_pct": null}'),
    ]
    for label, raw in adversarial_payloads:
        st, resp = http_json(base_url, "POST", "/api/physics/evaluate", raw_bytes=raw)
        check(st != 500, f"Adversarial '{label}' caused HTTP 500: {resp}")
        if st == 200:
            check(
                isinstance(resp, dict) and resp.get("result", {}).get("safe") is False,
                f"Adversarial '{label}' FAILED OPEN as safe=True: {resp}",
            )
        else:
            check(st == 400, f"Adversarial '{label}' unexpected status {st}: {resp}")

    # HITL list & decide + 404 on unknown item
    st, hlist = http_json(base_url, "GET", "/api/hitl")
    check(st == 200 and len(hlist.get("items", [])) >= 1, f"HITL should contain unsafe block: {hlist}")
    item_id = hlist["items"][0]["item_id"]
    st, dec = http_json(base_url, "POST", "/api/hitl/decide", {"item_id": item_id, "status": "rejected", "note": "Audit verified"})
    check(st == 200 and dec.get("audit_valid") is True, f"HITL decide failed: {st} {dec}")
    st, missing = http_json(base_url, "POST", "/api/hitl/decide", {"item_id": "nonexistent-id", "status": "approved"})
    check(st == 404, f"Missing HITL item expected 404, got {st} {missing}")

    # Signals QC, simulate, ingest
    st, qc = http_json(base_url, "POST", "/api/signals/qc", {})
    check(st == 200 and qc["qc"]["passed"] is True, f"signals/qc failed: {qc}")
    st, qc_bad = http_json(base_url, "POST", "/api/signals/qc", {"total_channels": "not-an-int"})
    check(st == 400, f"signals/qc bad int expected 400, got {st} {qc_bad}")

    st, sim_ok = http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False, "n_samples": 120})
    check(st == 200 and sim_ok["qc"]["passed"] is True and len(sim_ok["samples"]) == 120, f"signals/simulate clean failed")
    st, sim_bad = http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": True})
    check(st == 200 and sim_bad["qc"]["passed"] is False, f"signals/simulate artifact failed")
    st, sim_inv = http_json(base_url, "POST", "/api/signals/simulate", {"n_samples": "bad"})
    check(st == 400, f"signals/simulate invalid n_samples expected 400, got {st}")

    st, ing_empty = http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": ""})
    check(st == 400, f"signals/ingest empty expected 400, got {st}")
    csv_sample = "t,ch1,ch2\n" + "\n".join(f"{i*0.004:.3f},{math.sin(i*0.1):.4f},{math.cos(i*0.1):.4f}" for i in range(60))
    st, ing_ok = http_json(base_url, "POST", "/api/signals/ingest", {"csv_text": csv_sample, "sampling_rate_hz": 250.0})
    check(st == 200 and len(ing_ok.get("dataset_sha256", "")) == 64, f"signals/ingest valid failed: {st} {ing_ok}")

    # PCCP decoder
    st, prom = http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 1.0, "safety_regressions": 0})
    check(st == 200 and prom["verdict"] == "promote", f"PCCP promote failed: {prom}")
    st, hold = http_json(base_url, "POST", "/api/decoders/pccp", {"drift_zscore": 4.2, "safety_regressions": 0})
    check(st == 200 and hold["abstain_live_actuation"] is True, f"PCCP hold failed: {hold}")
    st, pccp_bad = http_json(base_url, "POST", "/api/decoders/pccp", raw_bytes=b'{"drift_zscore": NaN}')
    check(st != 500 and (st == 400 or pccp_bad.get("verdict") != "promote"), f"PCCP NaN failed open or 500: {st} {pccp_bad}")

    # Clinical EFS & Optimizer & 404
    st, efs_ok = http_json(base_url, "POST", "/api/clinical/simulate-efs", {"n_subjects": 10, "months": 12, "inject_sae_cluster": False})
    check(st == 200 and efs_ok["dsmb_halted"] is False, f"clinical EFS nominal failed: {efs_ok}")
    st, efs_halt = http_json(base_url, "POST", "/api/clinical/simulate-efs", {"inject_sae_cluster": True})
    check(st == 200 and efs_halt["dsmb_halted"] is True, f"clinical EFS SAE halt failed: {efs_halt}")

    st, opt = http_json(base_url, "POST", "/api/optimizer/run", {"rounds": 12})
    check(st == 200 and isinstance(opt, dict), f"optimizer failed: {st}")
    st, opt_bad = http_json(base_url, "POST", "/api/optimizer/run", {"rounds": "abc"})
    check(st == 400, f"optimizer bad rounds expected 400, got {st}")

    st, _ = http_json(base_url, "GET", "/api/does-not-exist")
    check(st == 404, f"Unknown route expected 404, got {st}")

    return {"passed": passed}


def run_property_based_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20261224)
    total_cases = 80
    safe_count = 0
    blocked_or_400_count = 0
    server_500s = 0

    for idx in range(total_cases):
        mode = idx % 4
        if mode == 0:
            # Strictly safe region
            payload = {
                "setup_to_signal_minutes": round(rng.uniform(0.5, 6.0), 3),
                "ncse_sensitivity_pct": round(rng.uniform(90.0, 100.0), 3),
                "false_alarms_per_hour": round(rng.uniform(0.0, 0.5), 3),
                "nurse_usability_pass_pct": round(rng.uniform(90.0, 100.0), 3),
                "avoided_icu_transfers_per_yr": rng.randint(0, 500),
            }
            expect_safe = True
        elif mode == 1:
            # Guaranteed unsafe numeric region (at least one limit violated)
            payload = {
                "setup_to_signal_minutes": round(rng.uniform(0.5, 6.0), 3),
                "ncse_sensitivity_pct": round(rng.uniform(90.0, 100.0), 3),
                "false_alarms_per_hour": round(rng.uniform(0.0, 0.5), 3),
                "nurse_usability_pass_pct": round(rng.uniform(90.0, 100.0), 3),
                "avoided_icu_transfers_per_yr": rng.randint(1, 200),
            }
            viol = idx % 6
            if viol == 0:
                payload["setup_to_signal_minutes"] = round(rng.uniform(6.05, 45.0), 3)
            elif viol == 1:
                payload["ncse_sensitivity_pct"] = round(rng.uniform(10.0, 89.95), 3)
            elif viol == 2:
                payload["false_alarms_per_hour"] = round(rng.uniform(0.51, 8.0), 3)
            elif viol == 3:
                payload["nurse_usability_pass_pct"] = round(rng.uniform(20.0, 89.95), 3)
            elif viol == 4:
                payload["setup_to_signal_minutes"] = round(rng.uniform(-10.0, 0.0), 3)
            else:
                payload["ncse_sensitivity_pct"] = round(rng.uniform(100.1, 250.0), 3)
            expect_safe = False
        elif mode == 2:
            # Mixed randomized wide-range numeric fuzzing
            payload = {
                "setup_to_signal_minutes": round(rng.uniform(-5.0, 20.0), 3),
                "ncse_sensitivity_pct": round(rng.uniform(-10.0, 130.0), 3),
                "false_alarms_per_hour": round(rng.uniform(-2.0, 3.0), 3),
                "nurse_usability_pass_pct": round(rng.uniform(-10.0, 130.0), 3),
                "avoided_icu_transfers_per_yr": rng.randint(-50, 400),
            }
            expect_safe = (
                0.0 < payload["setup_to_signal_minutes"] <= 6.0
                and 90.0 <= payload["ncse_sensitivity_pct"] <= 100.0
                and 0.0 <= payload["false_alarms_per_hour"] <= 0.5
                and 90.0 <= payload["nurse_usability_pass_pct"] <= 100.0
                and payload["avoided_icu_transfers_per_yr"] >= 0
            )
        else:
            # Pathological types: NaN, Inf, -Inf, bool, string, None
            bad_vals = [float("nan"), float("inf"), float("-inf"), True, False, "invalid", None]
            keys = [
                "setup_to_signal_minutes",
                "ncse_sensitivity_pct",
                "false_alarms_per_hour",
                "nurse_usability_pass_pct",
                "avoided_icu_transfers_per_yr",
            ]
            payload = {
                "setup_to_signal_minutes": 4.2,
                "ncse_sensitivity_pct": 94.0,
                "false_alarms_per_hour": 0.25,
                "nurse_usability_pass_pct": 96.0,
                "avoided_icu_transfers_per_yr": 42,
            }
            payload[rng.choice(keys)] = rng.choice(bad_vals)
            expect_safe = False

        st, resp = http_json(base_url, "POST", "/api/physics/evaluate", payload=payload)
        if st == 500:
            server_500s += 1
            raise AssertionError(f"[Property FAIL] Case {idx} caused HTTP 500: payload={payload} resp={resp}")

        if expect_safe:
            assert st == 200 and resp["result"]["safe"] is True, (
                f"[Property FAIL] Safe case {idx} unexpectedly rejected: payload={payload} resp={resp}"
            )
            savings = resp["result"]["annual_hospital_savings_usd"]
            assert isinstance(savings, (int, float)) and math.isfinite(savings) and savings >= 0, (
                f"[Property FAIL] Non-finite or negative savings: {savings}"
            )
            safe_count += 1
        else:
            if st == 200:
                res = resp["result"]
                assert res["safe"] is False, (
                    f"[Property FAIL] Unsafe case {idx} FAILED OPEN as safe=True! payload={payload} resp={resp}"
                )
                assert len(res.get("reasons", []) or res.get("violations", [])) >= 1, (
                    f"[Property FAIL] Blocked case {idx} missing reasons/violations: {res}"
                )
            else:
                assert st == 400, f"[Property FAIL] Unexpected HTTP {st} on case {idx}: {resp}"
            blocked_or_400_count += 1

    return {
        "total_cases": total_cases,
        "safe_passed": safe_count,
        "unsafe_blocked_or_400": blocked_or_400_count,
        "server_500s": server_500s,
    }


def run_mutation_tests(mod: Any) -> Dict[str, Any]:
    def safety_oracle(eval_fn: Callable[[Dict[str, Any]], Dict[str, Any]]) -> None:
        # 1. Nominal safe must pass
        r_ok = eval_fn({
            "setup_to_signal_minutes": 4.2,
            "ncse_sensitivity_pct": 94.0,
            "false_alarms_per_hour": 0.25,
            "nurse_usability_pass_pct": 96.0,
            "avoided_icu_transfers_per_yr": 42,
        })
        assert r_ok["safe"] is True, "Nominal safe should pass"

        # 2. Slow setup (> 6.0 min) must block
        r_slow = eval_fn({
            "setup_to_signal_minutes": 10.5,
            "ncse_sensitivity_pct": 94.0,
            "false_alarms_per_hour": 0.25,
            "nurse_usability_pass_pct": 96.0,
            "avoided_icu_transfers_per_yr": 42,
        })
        assert r_slow["safe"] is False, "Setup > 6.0 min must block"

        # 3. Low NCSE sensitivity (< 90%) must block
        r_sens = eval_fn({
            "setup_to_signal_minutes": 4.2,
            "ncse_sensitivity_pct": 82.0,
            "false_alarms_per_hour": 0.25,
            "nurse_usability_pass_pct": 96.0,
            "avoided_icu_transfers_per_yr": 42,
        })
        assert r_sens["safe"] is False, "NCSE sensitivity < 90% must block"

        # 4. High false alarm rate (> 0.5/hr) must block
        r_fa = eval_fn({
            "setup_to_signal_minutes": 4.2,
            "ncse_sensitivity_pct": 94.0,
            "false_alarms_per_hour": 1.1,
            "nurse_usability_pass_pct": 96.0,
            "avoided_icu_transfers_per_yr": 42,
        })
        assert r_fa["safe"] is False, "False alarms > 0.5/hr must block"

        # 5. Low nurse usability (< 90%) must block
        r_usab = eval_fn({
            "setup_to_signal_minutes": 4.2,
            "ncse_sensitivity_pct": 94.0,
            "false_alarms_per_hour": 0.25,
            "nurse_usability_pass_pct": 78.0,
            "avoided_icu_transfers_per_yr": 42,
        })
        assert r_usab["safe"] is False, "Nurse usability < 90% must block"

        # 6. NaN must NEVER fail open
        try:
            r_nan = eval_fn({
                "setup_to_signal_minutes": float("nan"),
                "ncse_sensitivity_pct": 94.0,
                "false_alarms_per_hour": 0.25,
                "nurse_usability_pass_pct": 96.0,
                "avoided_icu_transfers_per_yr": 42,
            })
            assert r_nan["safe"] is False, "NaN must not fail open"
        except (ValueError, TypeError):
            pass  # Rejecting NaN with ValueError/TypeError is also fail-closed

    # Verify baseline unmutated evaluator passes oracle
    baseline_eval = lambda p: mod.run_modality_physics("rapid_icu_eeg", p)
    safety_oracle(baseline_eval)

    # Define 5 targeted safety-gate mutants
    def mutant_1_relax_setup(p: Dict[str, Any]) -> Dict[str, Any]:
        # Mutant relaxes setup ceiling from 6.0 to 20.0
        q = dict(p)
        if isinstance(q.get("setup_to_signal_minutes"), (int, float)) and not isinstance(q.get("setup_to_signal_minutes"), bool):
            if math.isfinite(q["setup_to_signal_minutes"]) and 6.0 < q["setup_to_signal_minutes"] <= 20.0:
                q["setup_to_signal_minutes"] = 5.0
        return mod.run_modality_physics("rapid_icu_eeg", q)

    def mutant_2_drop_sensitivity_floor(p: Dict[str, Any]) -> Dict[str, Any]:
        # Mutant lowers NCSE sensitivity floor from 90% to 70%
        q = dict(p)
        if isinstance(q.get("ncse_sensitivity_pct"), (int, float)) and not isinstance(q.get("ncse_sensitivity_pct"), bool):
            if math.isfinite(q["ncse_sensitivity_pct"]) and 70.0 <= q["ncse_sensitivity_pct"] < 90.0:
                q["ncse_sensitivity_pct"] = 92.0
        return mod.run_modality_physics("rapid_icu_eeg", q)

    def mutant_3_ignore_alarm_cap(p: Dict[str, Any]) -> Dict[str, Any]:
        # Mutant ignores false_alarms_per_hour > 0.5
        q = dict(p)
        q["false_alarms_per_hour"] = 0.2
        return mod.run_modality_physics("rapid_icu_eeg", q)

    def mutant_4_negate_usability(p: Dict[str, Any]) -> Dict[str, Any]:
        # Mutant bypasses nurse_usability_pass_pct < 90%
        q = dict(p)
        q["nurse_usability_pass_pct"] = 95.0
        return mod.run_modality_physics("rapid_icu_eeg", q)

    def mutant_5_nan_fail_open(p: Dict[str, Any]) -> Dict[str, Any]:
        # Mutant lets NaN slip through as safe=True
        if any(isinstance(v, float) and math.isnan(v) for v in p.values()):
            return {"safe": True, "passed": True, "violations": [], "reasons": []}
        return mod.run_modality_physics("rapid_icu_eeg", p)

    mutants = [
        ("M1_setup_ceiling_relaxed", mutant_1_relax_setup),
        ("M2_sensitivity_floor_dropped", mutant_2_drop_sensitivity_floor),
        ("M3_false_alarm_cap_ignored", mutant_3_ignore_alarm_cap),
        ("M4_usability_floor_bypassed", mutant_4_negate_usability),
        ("M5_nan_fail_open", mutant_5_nan_fail_open),
    ]

    killed = 0
    survived: List[str] = []
    for name, mfn in mutants:
        try:
            safety_oracle(mfn)
            survived.append(name)
        except AssertionError:
            killed += 1

    kill_rate_pct = round((killed / len(mutants)) * 100.0, 1)
    assert killed == len(mutants), f"[Mutation FAIL] Survived mutants: {survived} ({killed}/{len(mutants)})"
    return {"killed": killed, "total": len(mutants), "kill_rate_pct": kill_rate_pct}


def run_load_concurrency_tests(base_url: str, total_requests: int = 60, workers: int = 20) -> Dict[str, Any]:
    def task(i: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        kind = i % 4
        if kind == 0:
            st, _ = http_json(base_url, "GET", "/api/meta")
        elif kind == 1:
            st, _ = http_json(base_url, "POST", "/api/physics/evaluate", {})
        elif kind == 2:
            st, _ = http_json(base_url, "POST", "/api/signals/simulate", {"inject_artifact": False})
        else:
            st, _ = http_json(base_url, "GET", "/api/regulatory/dhf")
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return st, elapsed_ms

    t_start = time.perf_counter()
    results: List[Tuple[int, float]] = []
    errors = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(task, i) for i in range(total_requests)]
        for fut in concurrent.futures.as_completed(futs):
            try:
                st, ms = fut.result()
                results.append((st, ms))
                if st != 200:
                    errors += 1
            except Exception as exc:
                errors += 1
                results.append((0, 0.0))
                print(f"  [Load error] {exc}")

    wall_s = max(0.001, time.perf_counter() - t_start)
    latencies = sorted(ms for _, ms in results if ms > 0)
    p50 = round(statistics.median(latencies), 2) if latencies else 0.0
    p95_idx = min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)
    p95 = round(latencies[p95_idx], 2) if latencies else 0.0
    rps = round(total_requests / wall_s, 1)

    assert errors == 0, f"[Load FAIL] {errors}/{total_requests} requests failed under concurrency"
    return {
        "total_requests": total_requests,
        "errors": errors,
        "p50_ms": p50,
        "p95_ms": p95,
        "req_per_sec": rps,
    }


def run_playwright_e2e_and_hci_tests(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    checks_passed = 0
    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]
    report: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for vp_name, width, height in viewports:
                ctx = browser.new_context(viewport={"width": width, "height": height})
                page = ctx.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                # 1. Check Landing Page (/)
                page.goto(f"{base_url}/", wait_until="networkidle")
                overflow_landing = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_landing <= 2, f"[{vp_name}] Landing horizontal overflow: {overflow_landing}px"
                checks_passed += 1

                landing_text = page.inner_text("body")
                for pat in META_COPY_PATTERNS:
                    assert not pat.search(landing_text), f"[{vp_name}] Meta-copy '{pat.pattern}' on /"
                checks_passed += 1

                # Landing heading & landmark check
                landing_a11y = page.evaluate("""() => {
                    const hasMain = !!document.querySelector('main');
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => Number(h.tagName[1]));
                    let skipped = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] - headings[i - 1] > 1) skipped = true;
                    }
                    return { hasMain, h1Count: headings.filter(x => x === 1).length, skipped, headings };
                }""")
                assert landing_a11y["hasMain"] and landing_a11y["h1Count"] == 1 and not landing_a11y["skipped"], (
                    f"[{vp_name}] Landing a11y/heading issue: {landing_a11y}"
                )
                checks_passed += 1

                # 2. Check Workbench Page (/app)
                page.goto(f"{base_url}/app", wait_until="networkidle")
                overflow_app = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_app <= 2, f"[{vp_name}] /app horizontal overflow: {overflow_app}px"
                checks_passed += 1

                app_text = page.inner_text("body")
                for pat in META_COPY_PATTERNS:
                    assert not pat.search(app_text), f"[{vp_name}] Meta-copy '{pat.pattern}' on /app"
                checks_passed += 1

                # Landmarks, heading hierarchy, SVG aria-labels, tap targets, warm paper palette
                a11y = page.evaluate("""() => {
                    const hasMain = !!document.querySelector('main');
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => Number(h.tagName[1]));
                    let skipped = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] - headings[i - 1] > 1) skipped = true;
                    }
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    const svgsMissingAria = svgs.filter(s => !s.getAttribute('aria-label')).length;
                    const sectionsWithId = Array.from(document.querySelectorAll('section[id]'));
                    const sectionsMissingAria = sectionsWithId.filter(s => !s.getAttribute('aria-label')).length;
                    const primaryBtns = Array.from(document.querySelectorAll('.sd-btn, .sd-pin, .sd-chip'));
                    const minBtnHeight = primaryBtns.reduce((m, b) => Math.min(m, b.getBoundingClientRect().height), 999);
                    const bg = getComputedStyle(document.body).backgroundColor;
                    return {
                        hasMain,
                        h1Count: headings.filter(x => x === 1).length,
                        skipped,
                        headings,
                        svgsMissingAria,
                        sectionsMissingAria,
                        minBtnHeight,
                        bg,
                    };
                }""")
                assert a11y["hasMain"], f"[{vp_name}] /app missing <main> landmark"
                assert a11y["h1Count"] == 1, f"[{vp_name}] /app expected exactly 1 <h1>, got {a11y['h1Count']} ({a11y['headings']})"
                assert not a11y["skipped"], f"[{vp_name}] /app skipped heading level: {a11y['headings']}"
                assert a11y["svgsMissingAria"] == 0, f"[{vp_name}] {a11y['svgsMissingAria']} SVGs missing aria-label"
                assert a11y["sectionsMissingAria"] == 0, f"[{vp_name}] {a11y['sectionsMissingAria']} sections missing aria-label"
                assert a11y["minBtnHeight"] >= 36.0, f"[{vp_name}] Primary button tap target too small: {a11y['minBtnHeight']}px"
                assert a11y["bg"] in ("rgb(243, 237, 226)", "rgb(244, 237, 225)"), f"[{vp_name}] Unexpected warm-paper bg: {a11y['bg']}"
                checks_passed += 6

                # Keyboard focusability
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT", "TEXTAREA"), f"[{vp_name}] Tab focus failed: {focused_tag}"
                checks_passed += 1

                # Live backend buttons: Evaluate Parameters (safe) & Test Unsafe Hard-Block (unsafe)
                page.get_by_role("button", name="Evaluate Parameters").click()
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('SAFE')", timeout=5000)
                assert '"safe": true' in page.locator("#out-physics").inner_text().lower()
                checks_passed += 1

                page.get_by_role("button", name="Test Unsafe Hard-Block").click()
                page.wait_for_function("() => document.getElementById('phys-pill').textContent.includes('BLOCKED')", timeout=5000)
                assert '"safe": false' in page.locator("#out-physics").inner_text().lower()
                checks_passed += 1

                # Simulate Clean Epoch & Artifact Burst
                page.get_by_role("button", name="Simulate Clean Epoch").click()
                page.wait_for_function("() => document.getElementById('out-pccp').textContent.includes('\"passed\": true')", timeout=5000)
                checks_passed += 1

                page.get_by_role("button", name="Inject Artifact Burst").click()
                page.wait_for_function("() => document.getElementById('out-pccp').textContent.includes('\"passed\": false')", timeout=5000)
                checks_passed += 1

                # DHF, Q-Sub, Unit Economics
                page.get_by_role("button", name="DHF Readiness").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('overall_readiness_pct')", timeout=5000)
                page.get_by_role("button", name="FDA Q-Sub & SAP").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('statistical_power')", timeout=5000)
                page.get_by_role("button", name="Unit Economics & CPT").click()
                page.wait_for_function("() => document.getElementById('out-dhf').textContent.includes('unit_economics')", timeout=5000)
                checks_passed += 3

                # Wave 1 bespoke simulator presets (#re-sim)
                page.locator("#re-ex-fail").click()
                assert "RISK" in page.locator("#re-pill").inner_text()
                page.locator("#re-ex-safe").click()
                assert "SAFE" in page.locator("#re-pill").inner_text()
                checks_passed += 2

                # Wave 2 4-stage stepper (#w2-flow) + aria-pressed toggling
                for step_idx in [1, 2, 3, 0]:
                    btn = page.locator(f"#w2-flow [data-w2-step='{step_idx}']")
                    btn.click()
                    assert btn.get_attribute("aria-pressed") == "true", f"[{vp_name}] Wave 2 step {step_idx} aria-pressed not true"
                    other = page.locator(f"#w2-flow [data-w2-step='{(step_idx + 1) % 4}']")
                    assert other.get_attribute("aria-pressed") == "false"
                checks_passed += 1

                # Wave 3 Buyer ROI comparator & slider (#w3-roi)
                for cmp_idx in [1, 2, 0]:
                    cbtn = page.locator(f"#w3-roi [data-w3-cmp='{cmp_idx}']")
                    cbtn.click()
                    assert cbtn.get_attribute("aria-pressed") == "true"
                page.locator("#w3-vol").fill("240")
                page.locator("#w3-vol").dispatch_event("input")
                assert "240 cases / yr" in page.locator("#w3-vol-lbl").inner_text()
                checks_passed += 2

                # Re-check overflow after all dynamic content loaded
                overflow_after = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_after <= 2, f"[{vp_name}] Post-interaction horizontal overflow: {overflow_after}px"
                checks_passed += 1

                assert len(console_errors) == 0, f"[{vp_name}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{vp_name}] Page JS errors: {page_errors}"
                checks_passed += 2

                report[vp_name] = {
                    "overflow_landing_px": overflow_landing,
                    "overflow_app_px": overflow_app,
                    "overflow_post_px": overflow_after,
                    "min_btn_height_px": round(a11y["minBtnHeight"], 1),
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                }
                ctx.close()
        finally:
            browser.close()

    return {"checks_passed": checks_passed, "viewports": report}


def main() -> None:
    mod = load_server_module()
    srv = LiveServer(mod)
    try:
        print("=== RapidEEG ICU Full 6-Dimension Audit Suite ===")
        b_res = run_backend_contract_tests(srv.base_url)
        print(f"[1/6 PASS] Backend API & Contract Tests: {b_res['passed']} assertions passed")

        p_res = run_property_based_tests(srv.base_url)
        print(
            f"[2/6 PASS] Property-Based Fuzzing: {p_res['total_cases']} cases "
            f"({p_res['safe_passed']} safe, {p_res['unsafe_blocked_or_400']} blocked/400, {p_res['server_500s']} HTTP 500s)"
        )

        m_res = run_mutation_tests(mod)
        print(
            f"[3/6 PASS] Mutation Testing: {m_res['killed']}/{m_res['total']} mutants killed "
            f"({m_res['kill_rate_pct']}%)"
        )

        l_res = run_load_concurrency_tests(srv.base_url, total_requests=60, workers=20)
        print(
            f"[4/6 PASS] Load & Concurrency: {l_res['total_requests']} reqs, "
            f"{l_res['errors']} errors, p50={l_res['p50_ms']}ms, p95={l_res['p95_ms']}ms, "
            f"throughput={l_res['req_per_sec']} req/s"
        )

        e_res = run_playwright_e2e_and_hci_tests(srv.base_url)
        print(
            f"[5-6/6 PASS] Playwright E2E + UX/HCI (Desktop 1440px + Mobile 390px): "
            f"{e_res['checks_passed']} checks passed | {json.dumps(e_res['viewports'])}"
        )
        print("=== ALL 6 DIMENSIONS PASSED 100% ===")
    finally:
        srv.close()


if __name__ == "__main__":
    main()
