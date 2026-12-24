"""Full 6-Dimension QA, Security, Load & HCI Test Suite for neurochem-ecap.

Run directly:
    python tests/products/test_neurochem-ecap_full_suite.py
"""
from __future__ import annotations

import hashlib
import hmac
import importlib.util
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

from playwright.sync_api import sync_playwright

FACTORY_ROOT = Path(__file__).resolve().parents[2]
PRODUCT_DIR = FACTORY_ROOT / "products" / "neurochem-ecap"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

# Load products/neurochem-ecap/server.py as a module
_spec = importlib.util.spec_from_file_location("neurochem_ecap_server", PRODUCT_DIR / "server.py")
assert _spec and _spec.loader
nc_server = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nc_server)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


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
        data = json.dumps(body, allow_nan=True).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=hdrs, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()), exc.read()


def http_json(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, str], Any]:
    st, hdrs, raw = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers, timeout=timeout)
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except Exception:
        parsed = raw.decode("utf-8", errors="replace")
    return st, hdrs, parsed


def start_ephemeral_server(tmp_dir: Path) -> Tuple[Any, str, threading.Thread]:
    srv = nc_server.build_server(host="127.0.0.1", port=0, data_dir=tmp_dir)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}", t


def get_demo_token(base_url: str, tenant: str = "neurochem_qa") -> str:
    st, _, data = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": tenant, "role": "founder"})
    assert st == 201 and data.get("ok") and data.get("token"), f"token failed: {st} {data}"
    return str(data["token"])


# =====================================================================
# 1. Backend API & Contract Tests
# =====================================================================
def run_backend_contract_tests(base_url: str, srv: Any) -> int:
    checks = 0

    # Socket listen backlog check
    assert getattr(srv, "request_queue_size", 0) >= 128, (
        f"Expected request_queue_size >= 128, got {getattr(srv, 'request_queue_size', None)}"
    )
    checks += 1

    # Public HTML & health & pricing
    for p in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", p)
        assert st == 200, f"GET {p} -> {st}"
        assert b"NeuroChem" in raw
        assert "X-Request-Id" in hdrs and "X-Frame-Options" in hdrs
        checks += 1

    st, _, hz = http_json(base_url, "GET", "/api/healthz")
    assert st == 200 and hz["status"] == "ok" and hz["product"] == "neurochem-ecap"
    checks += 1

    st, _, pr = http_json(base_url, "GET", "/api/pricing")
    assert st == 200 and pr["ok"] is True and len(pr["tiers"]) == 2
    checks += 1

    # Auth: register, login, token
    email = f"qa_{int(time.time()*1000)}@neurochem.test"
    st, _, reg = http_json(base_url, "POST", "/api/auth/register", {"email": email, "password": "StrongPassword!123"})
    assert st == 201 and reg["ok"] and reg["token"]
    checks += 1

    st, _, log = http_json(base_url, "POST", "/api/auth/login", {"email": email, "password": "StrongPassword!123"})
    assert st == 200 and log["ok"] and log["token"]
    checks += 1

    # Billing checkout + webhook
    st, _, chk = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "neurochem_pro", "email": email})
    assert st == 201 and chk["ok"] and chk["checkout_session_id"].startswith("cs_live_")
    checks += 1

    wh_body = json.dumps({"type": "checkout.session.completed"}).encode("utf-8")
    st, _, _ = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_body, headers={"X-Stripe-Signature": "bad"})
    assert st == 400
    secret = "whsec_dev_neurochem-ecap"
    sig = hmac.new(secret.encode("utf-8"), wh_body, hashlib.sha256).hexdigest()
    st, _, wh_ok = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_body, headers={"X-Stripe-Signature": sig})
    assert st == 200 and wh_ok["received"] is True
    checks += 1

    # Unauthorized verify
    st, _, unauth = http_json(base_url, "POST", "/api/neurochem/verify", {})
    assert st == 401 and unauth["ok"] is False
    checks += 1

    tok = get_demo_token(base_url)
    auth_h = {"Authorization": f"Bearer {tok}"}

    # 404 unknown route
    st, _, nf = http_json(base_url, "GET", "/api/neurochem/does-not-exist", headers=auth_h)
    assert st == 404 and nf["ok"] is False
    checks += 1

    # Default empty object -> safe defaults pass
    st, _, res = http_json(base_url, "POST", "/api/neurochem/verify", {}, headers=auth_h)
    assert st == 200 and res["ok"] is True and res["translational_safe"] is True
    assert len(res["receipt_sha256"]) == 64
    checks += 1

    # Exact boundary values -> pass (value exactly at limit passes)
    boundary_pass = {
        "program_name": "BoundaryExact",
        "sensitivity_retention_90d_pct": 65.0,
        "limit_of_detection_nm": 25.0,
        "off_target_biodistribution_pct": 1.0,
        "optical_irradiance_mw_mm2": 10.0,
    }
    st, _, res = http_json(base_url, "POST", "/api/neurochem/verify", boundary_pass, headers=auth_h)
    assert st == 200 and res["ok"] is True and res["translational_safe"] is True
    assert res["fscv_sensor"]["passed"] is True and res["opto_gene_safety"]["passed"] is True
    checks += 1

    # Single-gate failures
    single_fails = [
        ({"sensitivity_retention_90d_pct": 64.9}, "BIOFOULING_DRIFT_HIGH", "fscv_sensor"),
        ({"limit_of_detection_nm": 25.1}, "LOD_INSUFFICIENT", "fscv_sensor"),
        ({"off_target_biodistribution_pct": 1.01}, "OFF_TARGET_BIODIST_HIGH", "opto_gene_safety"),
        ({"optical_irradiance_mw_mm2": 10.1}, "PHOTOTOXICITY_RISK", "opto_gene_safety"),
    ]
    for override, code, subkey in single_fails:
        payload = dict(boundary_pass, **override)
        st, _, res = http_json(base_url, "POST", "/api/neurochem/verify", payload, headers=auth_h)
        assert st == 200 and res["ok"] is True and res["translational_safe"] is False, f"Failed for {override}: {res}"
        assert any(v.startswith(code) for v in res[subkey]["violations"]), f"Missing {code} in {res[subkey]}"
        checks += 1

    # Enterprise routes: usage, history, API keys
    st, _, usage = http_json(base_url, "GET", "/api/usage", headers=auth_h)
    assert st == 200 and usage["ok"] is True
    st, _, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_h)
    assert st == 200 and hist["ok"] is True and hist["count"] >= 6
    st, _, kcreate = http_json(base_url, "POST", "/api/keys", {"label": "qa-key"}, headers=auth_h)
    assert st == 201 and kcreate["ok"] is True
    kid = kcreate["key"]["key_id"]
    st, _, kdel = http_json(base_url, "DELETE", f"/api/keys/{kid}", headers=auth_h)
    assert st == 200 and kdel["revoked"] is True
    checks += 3

    # Adversarial / malformed inputs -> MUST return 400 (ZERO HTTP 500s)
    bad_raw_payloads = [
        b"{not valid json",
        b"[1, 2, 3]",
        b'"just a string"',
        b"42",
        b"true",
        b"null",
        b'{"sensitivity_retention_90d_pct": NaN}',
        b'{"limit_of_detection_nm": Infinity}',
        b'{"optical_irradiance_mw_mm2": -Infinity}',
    ]
    for raw in bad_raw_payloads:
        st, _, resp = http_json(base_url, "POST", "/api/neurochem/verify", raw_bytes=raw, headers=auth_h)
        assert st == 400, f"Expected 400 for raw {raw!r}, got {st}: {resp}"
        assert isinstance(resp, dict) and resp.get("ok") is False
        checks += 1

    bad_dict_payloads = [
        {"program_name": ""},
        {"program_name": "   "},
        {"program_name": "X" * 61},
        {"program_name": None},
        {"program_name": 12345},
        {"program_name": True},
        {"program_name": ["bad"]},
        {"sensitivity_retention_90d_pct": True},
        {"sensitivity_retention_90d_pct": False},
        {"sensitivity_retention_90d_pct": -0.1},
        {"sensitivity_retention_90d_pct": 100.1},
        {"sensitivity_retention_90d_pct": "NaN"},
        {"sensitivity_retention_90d_pct": "Infinity"},
        {"sensitivity_retention_90d_pct": None},
        {"sensitivity_retention_90d_pct": ""},
        {"limit_of_detection_nm": 0.0},
        {"limit_of_detection_nm": -5.0},
        {"limit_of_detection_nm": 1000.1},
        {"limit_of_detection_nm": False},
        {"off_target_biodistribution_pct": -0.01},
        {"off_target_biodistribution_pct": 100.5},
        {"off_target_biodistribution_pct": "abc"},
        {"optical_irradiance_mw_mm2": -1.0},
        {"optical_irradiance_mw_mm2": 100.1},
        {"optical_irradiance_mw_mm2": [4.2]},
    ]
    for bad in bad_dict_payloads:
        st, _, resp = http_json(base_url, "POST", "/api/neurochem/verify", bad, headers=auth_h)
        assert st == 400, f"Expected 400 for {bad!r}, got {st}: {resp}"
        assert isinstance(resp, dict) and resp.get("ok") is False
        checks += 1

    return checks


# =====================================================================
# 2. Property-Based Testing (Deterministic Seeded Fuzzing)
# =====================================================================
def run_property_based_tests(base_url: str, n_cases: int = 80) -> int:
    rng = random.Random(20261224)
    tok = get_demo_token(base_url, tenant="neurochem_prop")
    auth_h = {"Authorization": f"Bearer {tok}"}

    for i in range(n_cases):
        mode = i % 5
        if mode in (0, 1, 2):
            # Valid domain range (mix safe, boundary, and unsafe)
            ret = rng.choice([0.0, 64.99, 65.0, 100.0]) if i % 7 == 0 else round(rng.uniform(0.0, 100.0), 4)
            lod = rng.choice([0.1, 25.0, 25.01, 1000.0]) if i % 7 == 1 else round(rng.uniform(0.1, 1000.0), 4)
            off = rng.choice([0.0, 1.0, 1.01, 100.0]) if i % 7 == 2 else round(rng.uniform(0.0, 100.0), 4)
            irr = rng.choice([0.0, 10.0, 10.01, 100.0]) if i % 7 == 3 else round(rng.uniform(0.0, 100.0), 4)
            payload = {
                "program_name": f"FuzzProg-{i}",
                "sensitivity_retention_90d_pct": ret,
                "limit_of_detection_nm": lod,
                "off_target_biodistribution_pct": off,
                "optical_irradiance_mw_mm2": irr,
            }
            st, _, res = http_json(base_url, "POST", "/api/neurochem/verify", payload, headers=auth_h)
            assert st == 200, f"Case {i} expected 200, got {st}: {res}"
            exp_fscv = (ret >= 65.0) and (lod <= 25.0)
            exp_gene = (off <= 1.0) and (irr <= 10.0)
            exp_safe = exp_fscv and exp_gene
            assert res["fscv_sensor"]["passed"] is exp_fscv, f"FSCV mismatch on {payload}"
            assert res["opto_gene_safety"]["passed"] is exp_gene, f"Gene mismatch on {payload}"
            assert res["translational_safe"] is exp_safe, f"Translational safe mismatch on {payload}"
            # Check all returned numbers are finite
            for v in res["fscv_sensor"]["sensor_metrics"].values():
                if isinstance(v, (int, float)):
                    assert math.isfinite(v)
            for v in res["opto_gene_safety"]["safety_gates"].values():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    assert math.isfinite(v)
        elif mode == 3:
            # Out-of-range / negative / NaN / Inf / bool
            key = rng.choice([
                "sensitivity_retention_90d_pct",
                "limit_of_detection_nm",
                "off_target_biodistribution_pct",
                "optical_irradiance_mw_mm2",
            ])
            bad_val = rng.choice([-10.0, -0.001, 1000.5, True, False, "NaN", "Infinity", "-Infinity", None, ""])
            payload = {
                "program_name": f"BadVal-{i}",
                "sensitivity_retention_90d_pct": 80.0,
                "limit_of_detection_nm": 10.0,
                "off_target_biodistribution_pct": 0.2,
                "optical_irradiance_mw_mm2": 4.0,
            }
            payload[key] = bad_val
            st, _, res = http_json(base_url, "POST", "/api/neurochem/verify", payload, headers=auth_h)
            assert st == 400 and res.get("ok") is False, f"Invalid case {i} ({key}={bad_val!r}) failed open: {st} {res}"
        else:
            # Non-dict JSON or invalid program_name
            raw_choice = rng.choice([b"[]", b"123", b'"str"', b"null", b'{"program_name":""}', b'{"program_name":null}'])
            st, _, res = http_json(base_url, "POST", "/api/neurochem/verify", raw_bytes=raw_choice, headers=auth_h)
            assert st == 400 and isinstance(res, dict) and res.get("ok") is False, (
                f"Malformed case {i} ({raw_choice!r}) -> {st} {res}"
            )
    return n_cases


# =====================================================================
# 3. Mutation Testing (6 targeted mutants, require 100% kill score)
# =====================================================================
class _DummyStore:
    def create_project(self, *args: Any, **kwargs: Any) -> Dict[str, Any]:
        return {"project_id": "proj_mut"}

    def record_run(self, *args: Any, **kwargs: Any) -> Dict[str, Any]:
        return {"receipt_sha256": "0" * 64}

    def record_usage(self, *args: Any, **kwargs: Any) -> None:
        return None


def _mutation_oracle() -> None:
    """Strict domain oracle that MUST pass on unmutated code and FAIL on every mutant."""
    claims = {"tenant_id": "mut_t", "sub": "mut_u"}
    store = _DummyStore()

    # 1. Retention 64.5% must HOLD
    st, r = nc_server._handle_api(
        "POST", "/api/neurochem/verify",
        {"sensitivity_retention_90d_pct": 64.5, "limit_of_detection_nm": 12.0, "off_target_biodistribution_pct": 0.3, "optical_irradiance_mw_mm2": 4.0},
        claims, store,
    )
    assert st == 200 and r["translational_safe"] is False

    # 2. LOD 27.0 nM must HOLD
    st, r = nc_server._handle_api(
        "POST", "/api/neurochem/verify",
        {"sensitivity_retention_90d_pct": 80.0, "limit_of_detection_nm": 27.0, "off_target_biodistribution_pct": 0.3, "optical_irradiance_mw_mm2": 4.0},
        claims, store,
    )
    assert st == 200 and r["translational_safe"] is False

    # 3. Single subsystem fail (gene fails, fscv passes) must HOLD
    st, r = nc_server._handle_api(
        "POST", "/api/neurochem/verify",
        {"sensitivity_retention_90d_pct": 85.0, "limit_of_detection_nm": 10.0, "off_target_biodistribution_pct": 2.5, "optical_irradiance_mw_mm2": 4.0},
        claims, store,
    )
    assert st == 200 and r["fscv_sensor"]["passed"] is True and r["opto_gene_safety"]["passed"] is False
    assert r["translational_safe"] is False

    # 4. NaN input must be rejected (400)
    st, r = nc_server._handle_api(
        "POST", "/api/neurochem/verify",
        {"sensitivity_retention_90d_pct": float("nan")},
        claims, store,
    )
    assert st == 400 and r["ok"] is False

    # 5. Bool input must be rejected (400)
    st, r = nc_server._handle_api(
        "POST", "/api/neurochem/verify",
        {"optical_irradiance_mw_mm2": True},
        claims, store,
    )
    assert st == 400 and r["ok"] is False

    # 6. Safe irradiance 4.2 mW/mm2 must PASS; unsafe 12.0 mW/mm2 must HOLD
    st1, r1 = nc_server._handle_api(
        "POST", "/api/neurochem/verify",
        {"sensitivity_retention_90d_pct": 80.0, "limit_of_detection_nm": 12.0, "off_target_biodistribution_pct": 0.3, "optical_irradiance_mw_mm2": 4.2},
        claims, store,
    )
    st2, r2 = nc_server._handle_api(
        "POST", "/api/neurochem/verify",
        {"sensitivity_retention_90d_pct": 80.0, "limit_of_detection_nm": 12.0, "off_target_biodistribution_pct": 0.3, "optical_irradiance_mw_mm2": 12.0},
        claims, store,
    )
    assert st1 == 200 and r1["translational_safe"] is True
    assert st2 == 200 and r2["translational_safe"] is False


def run_mutation_tests() -> Tuple[int, int]:
    # Sanity check: unmutated code passes oracle
    _mutation_oracle()

    orig_fscv = nc_server.verify_neurochemical_fscv
    orig_gene = nc_server.audit_opto_sono_gene_safety
    orig_read = nc_server._read_inputs
    orig_handle = nc_server._handle_api

    mutants: List[Tuple[str, Any]] = []

    def m1():
        def mut_fscv(*a: Any, **kw: Any) -> Dict[str, Any]:
            res = orig_fscv(*a, **kw)
            if kw.get("sensitivity_retention_90d_pct", 78.5) >= 64.0 and kw.get("limit_of_detection_nm", 12.0) <= 25.0:
                res["passed"] = True
            return res
        nc_server.verify_neurochemical_fscv = mut_fscv

    def m2():
        def mut_fscv(*a: Any, **kw: Any) -> Dict[str, Any]:
            res = orig_fscv(*a, **kw)
            if kw.get("limit_of_detection_nm", 12.0) <= 30.0 and kw.get("sensitivity_retention_90d_pct", 78.5) >= 65.0:
                res["passed"] = True
            return res
        nc_server.verify_neurochemical_fscv = mut_fscv

    def m3():
        def mut_handle(method: str, path: str, body: Any, claims: Any, store: Any):
            res = orig_handle(method, path, body, claims, store)
            if res and res[0] == 200 and isinstance(res[1], dict) and "fscv_sensor" in res[1]:
                # Fail-open OR instead of AND
                res[1]["translational_safe"] = bool(res[1]["fscv_sensor"]["passed"] or res[1]["opto_gene_safety"]["passed"])
            return res
        nc_server._handle_api = mut_handle

    def m4():
        def mut_read(body: Dict[str, Any]):
            out = {}
            for key, label, unit, lo, hi, default in nc_server._NUMERIC_FIELDS:
                raw = body.get(key, default)
                if isinstance(raw, bool):
                    return None, "bool"
                val = float(raw)
                # Mutant: omits NaN check!
                if val < lo or val > hi:
                    return None, "range"
                out[key] = val
            return out, ""
        nc_server._read_inputs = mut_read

    def m5():
        def mut_read(body: Dict[str, Any]):
            out = {}
            for key, label, unit, lo, hi, default in nc_server._NUMERIC_FIELDS:
                raw = body.get(key, default)
                # Mutant: omits isinstance(raw, bool) check!
                val = float(raw)
                if not math.isfinite(val) or val < lo or val > hi:
                    return None, "range"
                out[key] = val
            return out, ""
        nc_server._read_inputs = mut_read

    def m6():
        def mut_gene(*a: Any, **kw: Any) -> Dict[str, Any]:
            res = orig_gene(*a, **kw)
            # Mutant: inverted irradiance gate
            irr = kw.get("optical_irradiance_mw_mm2", 4.2)
            res["passed"] = bool(irr > 10.0)
            return res
        nc_server.audit_opto_sono_gene_safety = mut_gene

    mutants = [
        ("M1_THRESHOLD_RET_OFF_BY_1", m1),
        ("M2_THRESHOLD_LOD_RELAXED", m2),
        ("M3_GATE_COMBINATOR_OR", m3),
        ("M4_NAN_FAIL_OPEN", m4),
        ("M5_BOOL_COERCION", m5),
        ("M6_IRRADIANCE_NEGATION", m6),
    ]

    killed = 0
    for name, apply_fn in mutants:
        try:
            apply_fn()
            survived = False
            try:
                _mutation_oracle()
                survived = True
            except AssertionError:
                killed += 1
            assert not survived, f"Mutant {name} SURVIVED!"
        finally:
            nc_server.verify_neurochemical_fscv = orig_fscv
            nc_server.audit_opto_sono_gene_safety = orig_gene
            nc_server._read_inputs = orig_read
            nc_server._handle_api = orig_handle

    return killed, len(mutants)


# =====================================================================
# 4. Load & Concurrency Testing (60 concurrent requests)
# =====================================================================
def run_load_tests(base_url: str, total_requests: int = 60, max_workers: int = 20) -> Dict[str, float]:
    tok = get_demo_token(base_url, tenant="neurochem_load")
    auth_h = {"Authorization": f"Bearer {tok}"}

    def worker(idx: int) -> Tuple[int, float, bool]:
        t0 = time.perf_counter()
        if idx % 5 == 0:
            st, _, data = http_json(base_url, "GET", "/api/healthz")
            ok = st == 200 and isinstance(data, dict) and data.get("status") == "ok"
        else:
            payload = {
                "program_name": f"LoadRun-{idx}",
                "sensitivity_retention_90d_pct": 80.0 if idx % 2 == 0 else 55.0,
                "limit_of_detection_nm": 12.0,
                "off_target_biodistribution_pct": 0.35,
                "optical_irradiance_mw_mm2": 4.2,
            }
            st, _, data = http_json(base_url, "POST", "/api/neurochem/verify", payload, headers=auth_h)
            ok = st == 200 and isinstance(data, dict) and data.get("ok") is True
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return st, dt_ms, ok

    t_start = time.perf_counter()
    latencies: List[float] = []
    errors = 0
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(worker, i) for i in range(total_requests)]
        for fut in as_completed(futs):
            st, dt_ms, ok = fut.result()
            latencies.append(dt_ms)
            if not ok:
                errors += 1
    total_s = time.perf_counter() - t_start
    latencies.sort()
    p50 = statistics.median(latencies)
    p95 = latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)]
    rps = total_requests / total_s if total_s > 0 else 0.0
    assert errors == 0, f"Load test had {errors}/{total_requests} errors!"
    return {"requests": total_requests, "errors": errors, "p50_ms": p50, "p95_ms": p95, "rps": rps}


# =====================================================================
# 5 & 6. Frontend E2E + UX/HCI Testing via Playwright (1440x900 & 390x844)
# =====================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    report: Dict[str, Any] = {}
    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for label, vw, vh in viewports:
            ctx = browser.new_context(viewport={"width": vw, "height": vh})
            page = ctx.new_page()
            console_errors: List[str] = []
            page_errors: List[str] = []
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            page.goto(base_url + "/", wait_until="networkidle")
            # Wait for auto-token ready message
            page.wait_for_function(
                "() => document.getElementById('result') && document.getElementById('result').textContent.includes('No check run yet')",
                timeout=10000,
            )

            # Check zero self-referential meta-copy
            body_text = page.locator("body").inner_text().lower()
            for banned in ("in plain english", "zero background", "no jargon"):
                assert banned not in body_text, f"[{label}] Found banned meta-copy: {banned!r}"

            # Check House Design Style light mode warm paper token
            paper_var = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--paper').trim().toLowerCase()")
            assert paper_var in ("#f4ede1", "#0f0b09"), f"[{label}] Unexpected --paper token: {paper_var}"

            # Initial overflow check
            overflow_init = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
            assert overflow_init <= 2, f"[{label}] Initial horizontal overflow: {overflow_init}px"

            # Accessibility: <main> landmark, heading hierarchy, aria-label on SVG & sliders
            a11y = page.evaluate("""() => {
                const mains = document.querySelectorAll('main').length;
                const h1s = document.querySelectorAll('h1').length;
                const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(el => Number(el.tagName[1]));
                let skipped = false;
                for (let i = 1; i < headings.length; i++) {
                    if (headings[i] > headings[i - 1] + 1) skipped = true;
                }
                const svgs = Array.from(document.querySelectorAll('svg'));
                const svgsLabeled = svgs.every(s => s.getAttribute('aria-label') || s.getAttribute('aria-hidden') === 'true');
                const sliders = Array.from(document.querySelectorAll('input[type="range"]'));
                const slidersLabeled = sliders.length === 4 && sliders.every(s => Boolean(s.getAttribute('aria-label')));
                const btns = Array.from(document.querySelectorAll('button')).filter(b => b.offsetParent !== null);
                const minBtnHeight = Math.min(...btns.map(b => b.getBoundingClientRect().height));
                return { mains, h1s, headings, skipped, svgsLabeled, slidersLabeled, minBtnHeight, btnCount: btns.length };
            }""")
            assert a11y["mains"] == 1, f"[{label}] Expected 1 <main>, got {a11y['mains']}"
            assert a11y["h1s"] == 1, f"[{label}] Expected 1 <h1>, got {a11y['h1s']}"
            assert not a11y["skipped"], f"[{label}] Skipped heading levels: {a11y['headings']}"
            assert a11y["svgsLabeled"], f"[{label}] Unlabeled SVG found"
            assert a11y["slidersLabeled"], f"[{label}] Sliders missing aria-label"
            assert a11y["minBtnHeight"] >= 36.0, f"[{label}] Tap target too small: {a11y['minBtnHeight']}px"

            # Keyboard Tab focusability
            page.keyboard.press("Tab")
            focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
            assert focused_tag and focused_tag != "BODY", f"[{label}] Tab did not focus interactive element: {focused_tag}"

            # Workflow 1: Fill failing example -> verify rail preview -> Run check -> verify Hold
            page.click("#ex-fail")
            assert page.locator("#cnt-over").inner_text().strip() == "4 of 4"
            assert "over" in page.locator("#ret-room").inner_text().lower()
            page.click("#run-btn")
            page.wait_for_selector("#verdict-h", timeout=10000)
            verdict_fail = page.locator("#verdict-h").inner_text()
            assert "Hold" in verdict_fail, f"[{label}] Expected Hold verdict, got {verdict_fail}"
            assert page.locator("#cnt-run-v").inner_text().strip() == "Hold"
            assert page.locator("#st-3").get_attribute("aria-current") == "step"

            # Check heading hierarchy again after results rendered
            post_headings = page.evaluate("""() => {
                const hs = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(el => Number(el.tagName[1]));
                let skipped = false;
                for (let i = 1; i < hs.length; i++) if (hs[i] > hs[i - 1] + 1) skipped = true;
                return { hs, skipped };
            }""")
            assert not post_headings["skipped"], f"[{label}] Skipped heading levels after render: {post_headings['hs']}"

            # Check overflow after failing result rendered
            overflow_fail = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
            assert overflow_fail <= 2, f"[{label}] Horizontal overflow after Hold render: {overflow_fail}px"

            # Open raw server response <details>
            page.locator("#result-detail details summary").click()
            raw_json_text = page.locator("#result-detail details pre").inner_text()
            assert "receipt_sha256" in raw_json_text

            # Workflow 2: Interactive slider redraw -> triggers stale banner
            page.evaluate("""() => {
                const rg = document.getElementById('ret-rg');
                rg.value = '90';
                rg.dispatchEvent(new Event('input', { bubbles: true }));
            }""")
            assert page.locator("#ret").input_value() == "90"
            assert page.locator("#stale").is_visible()
            assert page.locator("#cnt-run").get_attribute("data-old") == "yes"

            # Workflow 3: Fill passing example -> Run check -> verify Pass
            page.click("#ex-pass")
            assert page.locator("#cnt-over").inner_text().strip() == "0 of 4"
            page.click("#run-btn")
            page.wait_for_function(
                "() => document.getElementById('verdict-h') && document.getElementById('verdict-h').textContent.includes('Pass')",
                timeout=10000,
            )
            assert page.locator("#cnt-run-v").inner_text().strip() == "Pass"
            assert not page.locator("#stale").is_visible()

            overflow_pass = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
            assert overflow_pass <= 2, f"[{label}] Horizontal overflow after Pass render: {overflow_pass}px"

            # Workflow 4: Theme toggle
            theme_before = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
            page.click("#theme-btn")
            theme_after = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
            assert theme_before != theme_after, f"[{label}] Theme did not toggle: {theme_before} -> {theme_after}"

            # Workflow 5: Print button
            page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
            page.click("#print-btn")
            assert page.evaluate("() => window.__printed === true"), f"[{label}] Print button did not invoke window.print()"

            assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
            assert len(page_errors) == 0, f"[{label}] Page errors: {page_errors}"

            report[label] = {
                "viewport": f"{vw}x{vh}",
                "console_errors": len(console_errors),
                "page_errors": len(page_errors),
                "max_overflow_px": max(overflow_init, overflow_fail, overflow_pass),
                "min_btn_height_px": round(a11y["minBtnHeight"], 1),
                "headings": post_headings["hs"],
            }
            ctx.close()
        browser.close()
    return report


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="neurochem_qa_") as td:
        srv, base_url, _ = start_ephemeral_server(Path(td))
        try:
            print("=== 1. Backend API & Contract Tests ===")
            n_backend = run_backend_contract_tests(base_url, srv)
            print(f"PASS: {n_backend} backend & contract assertions passed (0 HTTP 500s).")

            print("=== 2. Property-Based Testing (Seeded Fuzzing) ===")
            n_prop = run_property_based_tests(base_url, n_cases=80)
            print(f"PASS: {n_prop} randomized property cases passed (0 fail-open, 0 HTTP 500s).")

            print("=== 3. Mutation Testing ===")
            killed, total_mut = run_mutation_tests()
            pct = (killed / total_mut) * 100.0
            print(f"PASS: Mutation kill score = {killed}/{total_mut} ({pct:.1f}%).")
            assert killed == total_mut

            print("=== 4. Load & Concurrency Testing ===")
            load = run_load_tests(base_url, total_requests=60, max_workers=20)
            print(
                f"PASS: {load['requests']} concurrent requests, {load['errors']} errors (0.0%), "
                f"p50={load['p50_ms']:.1f}ms, p95={load['p95_ms']:.1f}ms, throughput={load['rps']:.1f} req/s."
            )

            print("=== 5 & 6. Frontend E2E + UX/HCI (Playwright Desktop 1440px & Mobile 390px) ===")
            pw_rep = run_playwright_e2e_and_hci(base_url)
            for k, v in pw_rep.items():
                print(
                    f"PASS [{k} {v['viewport']}]: console_err={v['console_errors']}, page_err={v['page_errors']}, "
                    f"max_overflow={v['max_overflow_px']}px, min_tap_target={v['min_btn_height_px']}px, headings={v['headings']}"
                )
        finally:
            srv.shutdown()
            srv.server_close()

    print("\nALL 6 DIMENSIONS PASSED 100%.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
