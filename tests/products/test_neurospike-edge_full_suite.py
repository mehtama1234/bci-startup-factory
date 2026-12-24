"""Complete 6-Dimension QA Verification Suite for neurospike-edge.

Dimensions covered:
  1. Backend API & Contract Tests (every route + adversarial payloads + backlog check)
  2. Property-Based Fuzzing (75 deterministic seeded cases, fail-closed invariants)
  3. Mutation Testing (6 targeted mutants, 100.0% kill score)
  4. Load & Concurrency Testing (60 concurrent requests, 20 workers, 0% errors, p50/p95/req/s)
  5. Frontend E2E via Playwright (Desktop 1440x900 & Mobile 390x844)
  6. UX / HCI & Accessibility Audit (0px overflow, landmarks, headings, ARIA, tap targets, Tab focus, House Design tokens, zero meta-copy)
"""
from __future__ import annotations

import hashlib
import hmac
import json
import math
import random
import statistics
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import importlib.util

SERVER_PATH = REPO_ROOT / "products" / "neurospike-edge" / "server.py"
_spec = importlib.util.spec_from_file_location("neurospike_edge_server", SERVER_PATH)
assert _spec and _spec.loader
srv_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(srv_mod)

# Always bypass local proxies for loopback traffic
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, str], bytes]:
    hdrs = dict(headers or {})
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=hdrs, method=method)
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers.items()), err.read()


def http_json(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, Any]]:
    st, _, raw = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers, timeout=timeout)
    return st, json.loads(raw.decode("utf-8"))


def start_ephemeral_server(tmp_dir: Path):
    srv = srv_mod.build_server(host="127.0.0.1", port=0, data_dir=tmp_dir)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}", t


def stop_ephemeral_server(srv) -> None:
    srv.shutdown()
    srv.server_close()


# ============================================================================
# DIMENSION 1: BACKEND API & CONTRACT TESTS
# ============================================================================
def run_dimension_1_backend_contracts(base_url: str, srv) -> Dict[str, Any]:
    checks = 0

    # Socket backlog hardening check
    assert getattr(srv, "request_queue_size", 0) >= 128, f"Expected backlog >= 128, got {srv.request_queue_size}"
    checks += 1

    # Filename header injection sanitization check
    sanitized = srv_mod._sanitize_filename("report.json\r\nX-Injected: evil/..\\bad\"")
    assert "\r" not in sanitized and "\n" not in sanitized and "/" not in sanitized and "\\" not in sanitized
    checks += 1

    # GET / and /app
    for p in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", p)
        assert st == 200, f"GET {p} -> {st}"
        assert b"NeuroSpike" in raw
        checks += 1

    # GET /api/healthz & /api/pricing & OPTIONS
    st, data = http_json(base_url, "GET", "/api/healthz")
    assert st == 200 and data["status"] == "ok" and data["product"] == "neurospike-edge"
    checks += 1

    st, data = http_json(base_url, "GET", "/api/pricing")
    assert st == 200 and data["ok"] is True and len(data["tiers"]) == 2
    checks += 1

    st, _, _ = http_req(base_url, "OPTIONS", "/api/edge/compile")
    assert st == 204
    checks += 1

    # Auth: register, duplicate register, login, bad login, token
    email = "qa_engineer@neurospike.test"
    st, reg = http_json(base_url, "POST", "/api/auth/register", {"email": email, "password": "StrongPassword123!", "role": "engineer"})
    assert st == 201 and reg["ok"] is True and reg.get("token")
    checks += 1

    st, dup = http_json(base_url, "POST", "/api/auth/register", {"email": email, "password": "StrongPassword123!"})
    assert st == 409 and dup["ok"] is False
    checks += 1

    st, login_bad = http_json(base_url, "POST", "/api/auth/login", {"email": email, "password": "WrongPassword!"})
    assert st == 401 and login_bad["ok"] is False
    checks += 1

    st, login_ok = http_json(base_url, "POST", "/api/auth/login", {"email": email, "password": "StrongPassword123!"})
    assert st == 200 and login_ok["ok"] is True and login_ok.get("token")
    checks += 1

    st, tok_res = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "qa-tenant-1", "actor": "qa-actor", "role": "engineer"})
    assert st == 201 and tok_res["ok"] is True and tok_res.get("token")
    auth_hdr = {"Authorization": f"Bearer {tok_res['token']}"}
    checks += 1

    # Billing checkout & webhook signature verification
    st, chk = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "edge_pro", "email": email})
    assert st == 201 and chk["ok"] is True and chk["checkout_session_id"].startswith("cs_live_")
    checks += 1

    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, wh_bad = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad_sig"})
    assert st == 400 and wh_bad["ok"] is False
    checks += 1

    wh_secret = "whsec_dev_neurospike-edge"
    valid_sig = hmac.new(wh_secret.encode("utf-8"), wh_payload, hashlib.sha256).hexdigest()
    st, wh_ok = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": valid_sig})
    assert st == 200 and wh_ok["ok"] is True and wh_ok["received"] is True
    checks += 1

    # Unauthenticated compile -> 401
    st, unauth = http_json(base_url, "POST", "/api/edge/compile", {"probe_name": "P1", "channel_count": 1536})
    assert st == 401 and unauth["ok"] is False
    checks += 1

    # Authenticated compile: PASS (Implant 1536), FAIL (Implant 10000), PASS (Wearable 10000), PASS (Bedside 10000)
    st, res_pass = http_json(base_url, "POST", "/api/edge/compile", {"probe_name": "Example-probe-1536", "channel_count": 1536, "target_silicon": "IMPLANT_22NM_FDSOI"}, headers=auth_hdr)
    assert st == 200 and res_pass["ok"] is True and res_pass["edge_ready"] is True and len(res_pass["receipt_sha256"]) == 64
    checks += 1

    st, res_fail = http_json(base_url, "POST", "/api/edge/compile", {"probe_name": "Overlimit-10000", "channel_count": 10000, "target_silicon": "IMPLANT_22NM_FDSOI"}, headers=auth_hdr)
    assert st == 200 and res_fail["ok"] is True and res_fail["edge_ready"] is False
    assert any("EDGE_SRAM_OVERFLOW" in v for v in res_fail["edge_nfm"]["violations"])
    checks += 1

    for chip in ("WEARABLE_NPU_5NM", "BEDSIDE_ICU_GPU"):
        st, res_c = http_json(base_url, "POST", "/api/edge/compile", {"probe_name": f"Probe-{chip}", "channel_count": 10000, "target_silicon": chip}, headers=auth_hdr)
        assert st == 200 and res_c["ok"] is True and res_c["edge_ready"] is True
        checks += 1

    # Optional gates: INT2_TERNARY accuracy failure + spike sorting ISI failure
    st, res_q = http_json(base_url, "POST", "/api/edge/compile", {"probe_name": "Q-Test", "channel_count": 1024, "quantization": "INT2_TERNARY"}, headers=auth_hdr)
    assert st == 200 and res_q["edge_ready"] is False and res_q["edge_nfm"]["accuracy_retention"]["passed"] is False
    checks += 1

    st, res_s = http_json(base_url, "POST", "/api/edge/compile", {"probe_name": "ISI-Fail", "channel_count": 1024, "isi_violation_pct": 4.2}, headers=auth_hdr)
    assert st == 200 and res_s["edge_ready"] is False and res_s["spike_sorting"]["passed"] is False
    checks += 1

    # Enterprise routes: usage, keys (create/list/auth/revoke), runs history & verify, webhooks, subscription, 404, purge
    st, usage = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    assert st == 200 and usage["ok"] is True
    checks += 1

    st, k_new = http_json(base_url, "POST", "/api/keys", {"label": "CI Key"}, headers=auth_hdr)
    assert st == 201 and k_new["ok"] is True and k_new["key"]["api_key"].startswith("nf_live_")
    api_key = k_new["key"]["api_key"]
    key_id = k_new["key"]["key_id"]
    checks += 1

    st, k_list = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key})
    assert st == 200 and len(k_list["keys"]) >= 1
    checks += 1

    st, k_del = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    assert st == 200 and k_del["revoked"] is True
    checks += 1

    st, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    assert st == 200 and hist["count"] >= 4
    run_id = hist["runs"][0]["run_id"]
    checks += 1

    st, ver = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    assert st == 200 and ver["ok"] is True and ver.get("integrity_valid") is True
    checks += 1

    st, ver_404 = http_json(base_url, "GET", "/api/runs/nonexistent_run/verify", headers=auth_hdr)
    assert st == 404
    checks += 1

    st, wh_cr = http_json(base_url, "POST", "/api/webhooks", {"url": "https://hooks.example.com/neurospike"}, headers=auth_hdr)
    assert st == 201 and wh_cr["ok"] is True
    wid = wh_cr["webhook"]["webhook_id"]
    checks += 1

    st, wh_ls = http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    assert st == 200 and len(wh_ls["webhooks"]) >= 1
    checks += 1

    st, wh_ts = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wid}, headers=auth_hdr)
    assert st == 200 and wh_ts["ok"] is True
    checks += 1

    st, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    assert st == 200 and sub["ok"] is True
    checks += 1

    st, nf = http_json(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    assert st == 404
    checks += 1

    # Adversarial payloads: 0 HTTP 500s, strict 400 rejection
    raw_bad_payloads = [
        b"[]",
        b'"just a string"',
        b"null",
        b"true",
        b"12345",
        b"{malformed json",
        b'{"channel_count": NaN}',
        b'{"channel_count": Infinity}',
        b'{"channel_count": -Infinity}',
        b'{"distilled_params_millions": NaN}',
    ]
    for raw_b in raw_bad_payloads:
        st, err_d = http_json(base_url, "POST", "/api/edge/compile", raw_bytes=raw_b, headers=auth_hdr)
        assert st == 400 and err_d["ok"] is False, f"Expected 400 for {raw_b!r}, got {st}: {err_d}"
        checks += 1
        # Also test non-dict JSON on public /api/auth/token
        st2, err_d2 = http_json(base_url, "POST", "/api/auth/token", raw_bytes=raw_b)
        assert st2 == 400 and err_d2["ok"] is False, f"Expected 400 on /api/auth/token for {raw_b!r}, got {st2}"
        checks += 1

    semantic_bad_payloads = [
        {"channel_count": True},
        {"channel_count": False},
        {"channel_count": 0},
        {"channel_count": -1536},
        {"channel_count": 1536.5},
        {"channel_count": "1536"},
        {"channel_count": 2_000_000},
        {"probe_name": ""},
        {"probe_name": "   "},
        {"probe_name": "X" * 81},
        {"probe_name": "bad\r\nname"},
        {"probe_name": 12345},
        {"target_silicon": "UNKNOWN_SILICON"},
        {"target_silicon": ""},
        {"target_silicon": 42},
        {"quantization": "INT1_MAGIC"},
        {"distilled_params_millions": -5.0},
        {"distilled_params_millions": True},
        {"isi_violation_pct": -0.5},
        {"unit_presence_ratio": 1.5},
        {"frame_window_ms": 0},
    ]
    for payload in semantic_bad_payloads:
        st, err_d = http_json(base_url, "POST", "/api/edge/compile", body=payload, headers=auth_hdr)
        assert st == 400 and err_d["ok"] is False, f"Expected 400 for {payload!r}, got {st}: {err_d}"
        checks += 1

    # Purge tenant data
    st, purge = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    assert st == 200 and purge["ok"] is True
    checks += 1

    return {"passed": True, "checks": checks}


# ============================================================================
# DIMENSION 2: PROPERTY-BASED FUZZING (75 DETERMINISTIC SEEDED CASES)
# ============================================================================
def run_dimension_2_property_fuzzing(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260417)
    st, tok_res = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "fuzz-tenant", "actor": "fuzzer", "role": "engineer"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_res['token']}"}

    valid_silicons = ["IMPLANT_22NM_FDSOI", "WEARABLE_NPU_5NM", "BEDSIDE_ICU_GPU"]
    valid_quants = ["FP16", "INT8", "INT4", "INT2_TERNARY"]
    total_cases = 75
    valid_cases = 0
    rejected_cases = 0

    for i in range(total_cases):
        inject_invalid = (i % 3 == 0)
        if inject_invalid:
            kind = i % 6
            if kind == 0:
                payload = {"probe_name": f"fuzz-{i}", "channel_count": rng.choice([-100, -1, 0, True, False, 1_500_000, 12.5])}
            elif kind == 3:
                payload = {"probe_name": f"fuzz-{i}", "channel_count": 1024, "target_silicon": rng.choice(["", "FAKE_CHIP", 999, None])}
            else:
                payload = {"probe_name": rng.choice(["", "   ", "P" * 95]), "channel_count": 512}
            st, res = http_json(base_url, "POST", "/api/edge/compile", body=payload, headers=auth_hdr)
            assert st == 400 and res.get("ok") is False, f"Fuzz invalid case {i} failed open! st={st} payload={payload}"
            rejected_cases += 1
        else:
            ch = rng.choice([1, 64, 512, 1536, 9830, 9831, 10000, 25000, rng.randint(1, 50000)])
            si = rng.choice(valid_silicons)
            q = rng.choice(valid_quants)
            params_m = round(rng.uniform(0.5, 40.0), 2)
            isi = round(rng.uniform(0.0, 4.0), 2)
            pres = round(rng.uniform(0.5, 1.0), 2)
            drift = round(rng.uniform(0.0, 30.0), 2)
            dma = round(rng.choice([0.0, 0.0, 0.0, 0.05, 0.5]), 3)
            payload = {
                "probe_name": f"FuzzProbe-{i}",
                "channel_count": ch,
                "target_silicon": si,
                "quantization": q,
                "distilled_params_millions": params_m,
                "isi_violation_pct": isi,
                "unit_presence_ratio": pres,
                "residual_drift_um": drift,
                "dma_packet_drop_pct": dma,
            }
            st, res = http_json(base_url, "POST", "/api/edge/compile", body=payload, headers=auth_hdr)
            assert st == 200 and res.get("ok") is True, f"Fuzz valid case {i} failed: st={st} res={res}"
            assert srv_mod._all_finite(res), f"Non-finite value in response for case {i}"

            m = res["edge_nfm"]["memory_budget"]
            c = res["edge_nfm"]["compute_and_power"]
            a = res["edge_nfm"]["accuracy_retention"]
            s = res["spike_sorting"]
            should_fail = (
                m["total_sram_mb"] > m["silicon_sram_limit_mb"]
                or c["inference_latency_ms"] > 20.0
                or c["inference_power_mw"] > c["max_power_mw"]
                or c["coupled_delta_t_c"] > 2.0
                or a["quantization_drop_pct"] > 3.0
                or isi > 1.5
                or pres < 0.85
                or drift > 15.0
                or dma > 0.01
            )
            if should_fail:
                assert res["edge_ready"] is False, f"FAIL-OPEN detected on case {i}: payload={payload}"
            else:
                assert res["edge_ready"] is True, f"Unexpected fail on safe case {i}: payload={payload} res={res}"
            valid_cases += 1

    return {"passed": True, "total_cases": total_cases, "valid_cases": valid_cases, "rejected_cases": rejected_cases, "http_500s": 0}


# ============================================================================
# DIMENSION 3: MUTATION TESTING (6 TARGETED MUTANTS, 100.0% KILL SCORE)
# ============================================================================
def _mutation_oracle(eval_fn) -> None:
    # 1. Safe case must pass
    r_ok = eval_fn({"probe_name": "OracleSafe", "channel_count": 1536, "target_silicon": "IMPLANT_22NM_FDSOI"})
    assert r_ok["edge_ready"] is True

    # 2. SRAM overflow case must fail closed
    r_sram = eval_fn({"probe_name": "OracleOverflow", "channel_count": 10000, "target_silicon": "IMPLANT_22NM_FDSOI"})
    assert r_sram["edge_ready"] is False

    # 3. Boolean channel_count must raise ValueError
    try:
        eval_fn({"probe_name": "BoolTest", "channel_count": True})
        raise AssertionError("Mutant survived: bool channel_count was accepted")
    except ValueError:
        pass

    # 4. Negative channel_count must raise ValueError
    try:
        eval_fn({"probe_name": "NegTest", "channel_count": -10})
        raise AssertionError("Mutant survived: negative channel_count was accepted")
    except ValueError:
        pass

    # 5. NaN float must raise ValueError
    try:
        eval_fn({"probe_name": "NaNTest", "channel_count": 1024, "distilled_params_millions": float("nan")})
        raise AssertionError("Mutant survived: NaN float was accepted")
    except ValueError:
        pass

    # 6. Unknown target_silicon must raise ValueError (never fail open to default)
    try:
        eval_fn({"probe_name": "SiTest", "channel_count": 1024, "target_silicon": "UNLISTED_CHIP_99"})
        raise AssertionError("Mutant survived: unknown target_silicon was accepted")
    except ValueError:
        pass


def run_dimension_3_mutation_testing() -> Dict[str, Any]:
    # Verify unmutated code passes oracle
    _mutation_oracle(srv_mod.evaluate_neurospike_edge)

    mutants = []

    # M1: Negate edge_ready
    def m1_gate_negation(body):
        res = srv_mod.evaluate_neurospike_edge(body)
        res["edge_ready"] = not res["edge_ready"]
        return res
    mutants.append(("M1_gate_negation", m1_gate_negation))

    # M2: Bypass SRAM budget check in edge_ready
    def m2_sram_bypass(body):
        res = srv_mod.evaluate_neurospike_edge(body)
        if res["spike_sorting"]["passed"] and res["edge_nfm"]["compute_and_power"]["passed"] and res["edge_nfm"]["accuracy_retention"]["passed"]:
            res["edge_ready"] = True
        return res
    mutants.append(("M2_sram_threshold_bypass", m2_sram_bypass))

    # M3: Allow bool in _validate_int
    def m3_allow_bool(body):
        orig = srv_mod._validate_int
        def _mut_int(val, field, min_val, max_val):
            if not isinstance(val, int) or val < min_val or val > max_val:
                raise ValueError(f"invalid_{field}")
            return int(val)
        srv_mod._validate_int = _mut_int
        try:
            return srv_mod.evaluate_neurospike_edge(body)
        finally:
            srv_mod._validate_int = orig
    mutants.append(("M3_allow_bool_channels", m3_allow_bool))

    # M4: Allow negative channels
    def m4_allow_negative(body):
        orig_min = srv_mod.MIN_CHANNELS
        srv_mod.MIN_CHANNELS = -1000
        try:
            return srv_mod.evaluate_neurospike_edge(body)
        finally:
            srv_mod.MIN_CHANNELS = orig_min
    mutants.append(("M4_allow_negative_channels", m4_allow_negative))

    # M5: Skip NaN finite check in _validate_float
    def m5_allow_nan(body):
        orig = srv_mod._validate_float
        def _mut_float(val, field, min_val, max_val):
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                raise ValueError(f"invalid_{field}")
            fval = float(val)
            if fval < min_val or fval > max_val:
                raise ValueError(f"invalid_{field}")
            return fval
        srv_mod._validate_float = _mut_float
        try:
            return srv_mod.evaluate_neurospike_edge(body)
        finally:
            srv_mod._validate_float = orig
    mutants.append(("M5_allow_nan_float", m5_allow_nan))

    # M6: Allow unknown silicon (fail-open to IMPLANT default)
    def m6_unknown_silicon(body):
        orig = srv_mod.ALLOWED_SILICON
        srv_mod.ALLOWED_SILICON = orig | frozenset({"UNLISTED_CHIP_99"})
        try:
            return srv_mod.evaluate_neurospike_edge(body)
        finally:
            srv_mod.ALLOWED_SILICON = orig
    mutants.append(("M6_unknown_silicon_fallback", m6_unknown_silicon))

    killed = 0
    survived: List[str] = []
    for name, fn in mutants:
        try:
            _mutation_oracle(fn)
            survived.append(name)
        except AssertionError:
            killed += 1

    kill_pct = (killed / len(mutants)) * 100.0
    assert killed == len(mutants), f"Mutants survived: {survived}"
    return {"passed": True, "killed": killed, "total": len(mutants), "kill_score_pct": round(kill_pct, 1)}


# ============================================================================
# DIMENSION 4: LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS, 20 WORKERS)
# ============================================================================
def run_dimension_4_load_concurrency(base_url: str) -> Dict[str, Any]:
    st, tok_res = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "load-tenant", "actor": "load-runner", "role": "engineer"})
    assert st == 201
    auth_hdr = {"Authorization": f"Bearer {tok_res['token']}"}

    n_requests = 60
    max_workers = 20
    latencies_ms: List[float] = []
    errors: List[str] = []

    def _one_req(idx: int) -> Tuple[bool, float, str]:
        t0 = time.perf_counter()
        try:
            ch = 1536 if idx % 2 == 0 else 10000
            st_c, data = http_json(
                base_url,
                "POST",
                "/api/edge/compile",
                body={"probe_name": f"LoadProbe-{idx}", "channel_count": ch, "target_silicon": "IMPLANT_22NM_FDSOI"},
                headers=auth_hdr,
                timeout=15.0,
            )
            dt = (time.perf_counter() - t0) * 1000.0
            if st_c != 200 or not data.get("ok"):
                return False, dt, f"status={st_c}"
            return True, dt, ""
        except Exception as exc:
            dt = (time.perf_counter() - t0) * 1000.0
            return False, dt, repr(exc)

    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futs = [ex.submit(_one_req, i) for i in range(n_requests)]
        for f in as_completed(futs):
            ok, dt, err = f.result()
            latencies_ms.append(dt)
            if not ok:
                errors.append(err)
    total_s = max(time.perf_counter() - t_start, 1e-6)

    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95_idx = min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)
    p95 = latencies_ms[p95_idx]
    rps = n_requests / total_s
    error_rate = (len(errors) / n_requests) * 100.0

    assert len(errors) == 0, f"Load test errors ({len(errors)}/{n_requests}): {errors[:5]}"
    return {
        "passed": True,
        "requests": n_requests,
        "workers": max_workers,
        "error_rate_pct": round(error_rate, 2),
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(rps, 2),
    }


# ============================================================================
# DIMENSIONS 5 & 6: PLAYWRIGHT E2E + UX / HCI & ACCESSIBILITY AUDIT
# ============================================================================
def run_dimensions_5_and_6_playwright(base_url: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    from playwright.sync_api import sync_playwright

    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]
    e2e_report: Dict[str, Any] = {"passed": True, "viewports": {}}
    hci_report: Dict[str, Any] = {"passed": True, "viewports": {}}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for label, vw, vh in viewports:
                context = browser.new_context(viewport={"width": vw, "height": vh})
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda exc: page_errors.append(str(exc)))

                page.goto(base_url, wait_until="networkidle")

                # 1. Check initial zero overflow
                ov_init = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert ov_init <= 2, f"[{label}] Initial horizontal overflow: {ov_init}px"

                # 2. Check landmarks, headings, meta-copy, House Design tokens
                audit = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const hs = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName.slice(1), 10));
                    const h1Count = hs.filter(x => x === 1).length;
                    let skippedHeading = false;
                    for (let i = 1; i < hs.length; i++) {
                        if (hs[i] > hs[i - 1] + 1) skippedHeading = true;
                    }
                    const cs = getComputedStyle(document.documentElement);
                    const tokens = {
                        paper: cs.getPropertyValue('--paper').trim().toLowerCase(),
                        card: cs.getPropertyValue('--card').trim().toLowerCase(),
                        espresso: cs.getPropertyValue('--espresso').trim().toLowerCase(),
                        ink: cs.getPropertyValue('--ink').trim().toLowerCase(),
                        rust: cs.getPropertyValue('--rust').trim().toLowerCase(),
                    };
                    const visibleText = (document.body.innerText || '').toLowerCase();
                    const metaPhrases = ['in plain english', 'zero background', 'no jargon', 'cliches'];
                    const foundMeta = metaPhrases.filter(ph => visibleText.includes(ph));
                    return { mains, h1Count, skippedHeading, tokens, foundMeta };
                }""")
                assert audit["mains"] == 1, f"[{label}] Expected 1 <main>, got {audit['mains']}"
                assert audit["h1Count"] == 1, f"[{label}] Expected 1 <h1>, got {audit['h1Count']}"
                assert audit["skippedHeading"] is False, f"[{label}] Skipped heading level detected"
                assert not audit["foundMeta"], f"[{label}] Forbidden meta-copy found: {audit['foundMeta']}"
                assert audit["tokens"]["paper"] == "#f4ede1", f"[{label}] Bad --paper: {audit['tokens']}"
                assert audit["tokens"]["card"] == "#fbf8f2", f"[{label}] Bad --card: {audit['tokens']}"
                assert audit["tokens"]["espresso"] == "#2a1f19", f"[{label}] Bad --espresso: {audit['tokens']}"
                assert audit["tokens"]["ink"] == "#211a16", f"[{label}] Bad --ink: {audit['tokens']}"
                assert audit["tokens"]["rust"] == "#9b4019", f"[{label}] Bad --rust: {audit['tokens']}"

                # 3. Validation error check
                page.fill("#probe", "")
                page.fill("#channels", "0")
                page.click("#runBtn")
                assert page.locator("#probe-err").inner_text().strip() != ""
                assert page.locator("#ch-err").inner_text().strip() != ""
                assert page.locator("#probe").get_attribute("aria-invalid") == "true"

                # 4. Safe preset & run check
                page.click("#resetBtn")
                assert page.locator("#probe").input_value() == "Example-probe-1536"
                page.click("#runBtn")
                page.locator(".verdict").wait_for(state="visible", timeout=10000)
                verdict_txt = page.locator(".verdict").inner_text()
                assert "should fit" in verdict_txt, f"[{label}] Unexpected passing verdict: {verdict_txt}"
                assert page.locator("#rulerSvg svg.ruler").count() == 1

                # 5. Interactive ruler slider drag & redraw
                page.locator("#drag").evaluate("""el => {
                    el.value = '9900';
                    el.dispatchEvent(new Event('input', { bubbles: true }));
                }""")
                assert "Projection, not a run" in page.locator("#rulerPill").inner_text()
                assert page.locator("#checkN").is_disabled() is False
                page.click("#backN")
                assert page.locator("#checkN").is_disabled() is True

                # 6. Failing preset & run check
                page.click("#failPresetBtn")
                assert page.locator("#channels").input_value() == "10000"
                page.click("#runBtn")
                page.locator(".verdict.bad").wait_for(state="visible", timeout=10000)
                fail_txt = page.locator(".verdict.bad").inner_text()
                assert "does not fit" in fail_txt, f"[{label}] Unexpected failing verdict: {fail_txt}"

                # 7. Export JSON & Print controls
                page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed += 1; }; }")
                page.click("#printBtn")
                assert page.evaluate("() => window.__printed") == 1
                page.click("#exportBtn")
                assert "Exported JSON" in page.locator("#copyMsg").inner_text()

                # 8. Theme toggle
                before_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                page.click("#themeBtn")
                after_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                assert after_theme != before_theme
                page.click("#themeBtn")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == before_theme

                # 9. Post-interaction overflow, SVG aria-labels, tap targets >= 36px, keyboard Tab focusability
                ov_after = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert ov_after <= 2, f"[{label}] Post-run horizontal overflow: {ov_after}px"

                hci_post = page.evaluate("""() => {
                    const svgs = Array.from(document.querySelectorAll('svg:not(.sr)'));
                    const missingAria = svgs.filter(s => !s.getAttribute('aria-label') && !s.getAttribute('aria-labelledby')).length;
                    const btns = Array.from(document.querySelectorAll('button.btn, button.bar-btn')).filter(b => b.offsetParent !== null);
                    const minBtnH = btns.reduce((acc, b) => Math.min(acc, b.getBoundingClientRect().height), 999);
                    return { svgCount: svgs.length, missingAria, btnCount: btns.length, minBtnH: Math.round(minBtnH * 10) / 10 };
                }""")
                assert hci_post["svgCount"] >= 2 and hci_post["missingAria"] == 0, f"[{label}] SVG ARIA failure: {hci_post}"
                assert hci_post["minBtnH"] >= 36.0, f"[{label}] Tap target too small: {hci_post}"

                # Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_tags = set()
                for _ in range(8):
                    tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                    if tag:
                        focused_tags.add(tag)
                    page.keyboard.press("Tab")
                assert len(focused_tags.intersection({"A", "BUTTON", "INPUT", "SELECT"})) >= 2, f"[{label}] Weak Tab focus: {focused_tags}"

                assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{label}] Page errors: {page_errors}"

                e2e_report["viewports"][label] = {
                    "viewport": f"{vw}x{vh}",
                    "console_errors": 0,
                    "page_errors": 0,
                    "workflows_passed": True,
                }
                hci_report["viewports"][label] = {
                    "overflow_px": max(0, ov_init, ov_after),
                    "main_landmarks": audit["mains"],
                    "h1_count": audit["h1Count"],
                    "svg_aria_ok": True,
                    "min_tap_target_px": hci_post["minBtnH"],
                    "tab_focus_ok": True,
                    "house_tokens_ok": True,
                    "meta_copy_violations": 0,
                }
                context.close()
        finally:
            browser.close()

    return e2e_report, hci_report


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="neurospike_edge_qa_") as td:
        srv, base_url, _ = start_ephemeral_server(Path(td))
        try:
            print("=== Running 6-Dimension QA Suite for neurospike-edge ===")
            d1 = run_dimension_1_backend_contracts(base_url, srv)
            print(f"[PASS] D1 Backend API & Contracts: {d1['checks']} checks passed, 0 HTTP 500s")

            d2 = run_dimension_2_property_fuzzing(base_url)
            print(f"[PASS] D2 Property-Based Fuzzing: {d2['total_cases']} cases ({d2['valid_cases']} valid, {d2['rejected_cases']} rejected), 0 HTTP 500s")

            d3 = run_dimension_3_mutation_testing()
            print(f"[PASS] D3 Mutation Testing: {d3['killed']}/{d3['total']} killed ({d3['kill_score_pct']}%)")

            d4 = run_dimension_4_load_concurrency(base_url)
            print(f"[PASS] D4 Load & Concurrency: {d4['requests']} reqs / {d4['workers']} workers, {d4['error_rate_pct']}% errors, p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_sec']} req/s")

            d5, d6 = run_dimensions_5_and_6_playwright(base_url)
            print(f"[PASS] D5 Playwright E2E (Desktop+Mobile): {json.dumps(d5['viewports'])}")
            print(f"[PASS] D6 UX / HCI & A11y Audit: {json.dumps(d6['viewports'])}")
            print("=== ALL 6 DIMENSIONS PASSED 100% ===")
            return 0
        finally:
            stop_ephemeral_server(srv)


if __name__ == "__main__":
    raise SystemExit(main())
