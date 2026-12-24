"""Full 6-Dimension QA, Security, Load & HCI Test Suite for NeuroSafety Bench.

Covers:
  1. Backend API & Contract Tests (every GET/POST/DELETE route, auth/billing/webhook/export,
     malformed JSON, non-dict JSON, NaN/Inf/bool/negative/oversized, header injection, 0 HTTP 500s)
  2. Property-Based Fuzzing (70 deterministic seeded cases verifying fail-closed invariants,
     finite bounded outputs, and 0 HTTP 500s)
  3. Mutation Testing (6 targeted gate/threshold/negation/NaN/bool/negative mutants -> 100.0% kill score)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(max_workers=20),
     request_queue_size >= 128, 0% error rate, p50/p95 & req/s)
  5. Frontend E2E Playwright Workflows (Desktop 1440x900 + Mobile 390x844)
  6. UX / HCI & Accessibility Audit (0 console/page errors, 0px horizontal overflow, <main>,
     1 <h1> with no skipped levels, aria-label on visible SVGs, >= 36px tap targets,
     keyboard Tab focusability, Claude House Design Style tokens, zero meta-copy)

Run directly:
    python tests/products/test_neurosafety-bench_full_suite.py
"""
from __future__ import annotations

import hashlib
import hmac
import importlib.util
import io
import json
import math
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
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

SERVER_PATH = FACTORY_ROOT / "products" / "neurosafety-bench" / "server.py"
INDEX_PATH = FACTORY_ROOT / "products" / "neurosafety-bench" / "index.html"

_spec = importlib.util.spec_from_file_location("neurosafety_bench_server", SERVER_PATH)
assert _spec is not None and _spec.loader is not None
nsb_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nsb_mod)

# Always bypass local HTTP proxies for 127.0.0.1 loopback traffic
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

PASS_CSV = (
    "timestamp_s,rf_tip_delta_t_c,skin_temp_c,coil_delta_t_c,strain_pct\n"
    "0,0.12,37.1,0.15,0.14\n"
    "60,0.68,37.8,0.74,0.19\n"
    "120,1.04,38.3,1.12,0.22\n"
    "180,1.18,38.6,1.24,0.21\n"
)

FAIL_CSV = (
    "timestamp_s,rf_tip_delta_t_c,skin_temp_c,coil_delta_t_c,strain_pct\n"
    "0,0.20,37.2,0.20,0.15\n"
    "60,1.40,39.5,1.10,0.24\n"
    "120,2.35,41.6,1.70,0.31\n"
    "180,2.60,42.1,1.90,0.33\n"
)


def http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 15.0,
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
        with _OPENER.open(req, timeout=timeout) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()


def assert_all_finite(obj: Any, path: str = "$") -> None:
    if isinstance(obj, bool) or obj is None or isinstance(obj, str):
        return
    if isinstance(obj, (int, float)):
        assert math.isfinite(obj), f"Non-finite number at {path}: {obj!r}"
        return
    if isinstance(obj, list):
        for idx, item in enumerate(obj):
            assert_all_finite(item, f"{path}[{idx}]")
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            assert_all_finite(v, f"{path}.{k}")


def get_token(base_url: str, tenant_id: str = "nsb_test_tenant", actor: str = "qa@nsb.io") -> str:
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": tenant_id, "actor": actor, "role": "founder"},
    )
    assert st == 201, f"Expected 201 for token, got {st}: {raw}"
    data = json.loads(raw)
    assert data.get("token"), "Missing token"
    return str(data["token"])


def run_backend_api_tests(base_url: str, srv: Any) -> Dict[str, Any]:
    print("\n=== [1/6] Backend API & Contract Tests ===")
    checks = 0

    # Socket backlog check
    assert getattr(srv, "request_queue_size", 0) >= 128, (
        f"Expected request_queue_size >= 128, got {getattr(srv, 'request_queue_size', None)}"
    )
    checks += 1

    # Public routes
    for path in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", path)
        assert st == 200, f"GET {path} failed: {st}"
        assert "text/html" in hdrs.get("content-type", "")
        assert b"NeuroSafety" in raw
        checks += 1

    st, _, raw = http_req(base_url, "GET", "/api/healthz")
    assert st == 200
    hz = json.loads(raw)
    assert hz["status"] == "ok" and hz["product"] == "neurosafety-bench"
    checks += 1

    st, _, raw = http_req(base_url, "GET", "/api/pricing")
    assert st == 200
    pr = json.loads(raw)
    assert pr["ok"] is True and len(pr["tiers"]) >= 2
    checks += 1

    st, _, _ = http_req(base_url, "OPTIONS", "/api/safety/verify")
    assert st == 204
    checks += 1

    # Auth: register, duplicate register, login, bad login
    email = "qa_engineer@neurosafety.test"
    pwd = "SafePassword123!"
    st, _, raw = http_req(base_url, "POST", "/api/auth/register", {"email": email, "password": pwd})
    assert st == 201, f"register failed: {st} {raw}"
    reg = json.loads(raw)
    assert reg["ok"] is True and reg.get("token")
    checks += 1

    st, _, _ = http_req(base_url, "POST", "/api/auth/register", {"email": email, "password": pwd})
    assert st == 409, f"duplicate register expected 409, got {st}"
    checks += 1

    st, _, _ = http_req(base_url, "POST", "/api/auth/register", {"email": "bad", "password": "123"})
    assert st == 400
    checks += 1

    st, _, raw = http_req(base_url, "POST", "/api/auth/login", {"email": email, "password": pwd})
    assert st == 200
    tok = json.loads(raw)["token"]
    auth_hdr = {"Authorization": f"Bearer {tok}"}
    checks += 1

    st, _, _ = http_req(base_url, "POST", "/api/auth/login", {"email": email, "password": "WrongPassword!"})
    assert st == 401
    checks += 1

    # Billing checkout & webhook signature verification
    st, _, raw = http_req(base_url, "POST", "/api/billing/checkout", {"plan_id": "safety_pro", "email": email})
    assert st == 201 and json.loads(raw)["ok"] is True
    checks += 1

    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, _, _ = http_req(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad_sig"})
    assert st == 400
    checks += 1

    wh_secret = "whsec_dev_neurosafety-bench"
    good_sig = hmac.new(wh_secret.encode("utf-8"), wh_payload, hashlib.sha256).hexdigest()
    st, _, raw = http_req(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": good_sig})
    assert st == 200 and json.loads(raw)["received"] is True
    checks += 1

    # Unauthenticated rejection
    for method, path in [
        ("POST", "/api/safety/verify"),
        ("POST", "/api/safety/upload-benchlog"),
        ("GET", "/api/safety/export.pdf"),
        ("GET", "/api/safety/export.zip"),
        ("GET", "/api/usage"),
    ]:
        st, _, _ = http_req(base_url, method, path, {} if method == "POST" else None)
        assert st == 401, f"Expected 401 for unauthenticated {method} {path}, got {st}"
        checks += 1

    # Unknown route -> 404
    st, _, _ = http_req(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    assert st == 404
    checks += 1

    # Export before any runs -> 404
    for exp_path in ("/api/safety/export.pdf", "/api/safety/export.zip"):
        st, _, _ = http_req(base_url, "GET", exp_path, headers=auth_hdr)
        assert st == 404, f"Expected 404 before any runs on {exp_path}, got {st}"
        checks += 1

    # Valid passing /api/safety/verify
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/safety/verify",
        {
            "device_name": "CortiLead-300",
            "field_strength_tesla": 3.0,
            "conductor_material": "MP35N_COIL",
            "rf_tip_delta_t_c": 1.15,
            "skin_surface_temp_c": 38.6,
            "implant_coil_delta_t_c": 1.25,
            "peak_cyclic_strain_pct": 0.22,
            "target_service_years": 10,
        },
        headers=auth_hdr,
    )
    assert st == 200, f"Valid verify failed: {st} {raw}"
    res = json.loads(raw)
    assert res["ok"] is True and res["hardware_safe"] is True
    assert len(res["receipt_sha256"]) == 64
    assert_all_finite(res)
    checks += 1

    # Exact boundary pass (rf=2.0, skin=41.0, coil=2.0, strain=0.325 for MP35N 10yr -> SF=2.0)
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/safety/verify",
        {
            "device_name": "BoundaryPass",
            "field_strength_tesla": 1.5,
            "conductor_material": "MP35N_COIL",
            "rf_tip_delta_t_c": 2.0,
            "skin_surface_temp_c": 41.0,
            "implant_coil_delta_t_c": 2.0,
            "peak_cyclic_strain_pct": 0.325,
            "target_service_years": 10,
        },
        headers=auth_hdr,
    )
    assert st == 200 and json.loads(raw)["hardware_safe"] is True
    checks += 1

    # Individual failing gates
    fail_cases = [
        {"rf_tip_delta_t_c": 2.01},
        {"skin_surface_temp_c": 41.01},
        {"implant_coil_delta_t_c": 2.01},
        {"peak_cyclic_strain_pct": 0.33},
        {"conductor_material": "PT_IR_WIRE", "peak_cyclic_strain_pct": 0.21},
        {"target_service_years": 20, "peak_cyclic_strain_pct": 0.28},
    ]
    for fc in fail_cases:
        payload = {
            "device_name": "GateFailTest",
            "field_strength_tesla": 3.0,
            "conductor_material": "MP35N_COIL",
            "rf_tip_delta_t_c": 1.0,
            "skin_surface_temp_c": 38.0,
            "implant_coil_delta_t_c": 1.0,
            "peak_cyclic_strain_pct": 0.20,
            "target_service_years": 10,
        }
        payload.update(fc)
        st, _, raw = http_req(base_url, "POST", "/api/safety/verify", payload, headers=auth_hdr)
        assert st == 200, f"Expected 200 for failing gate {fc}, got {st}: {raw}"
        d = json.loads(raw)
        assert d["hardware_safe"] is False, f"Gate failed open for {fc}: {d}"
        checks += 1

    # Adversarial /api/safety/verify payloads -> MUST be 400 (NEVER 500, NEVER fail open)
    adversarial_verify_raw = [
        b"{malformed_json",
        b"[]",
        b'"just_a_string"',
        b"null",
        b"true",
        b"12345",
        b'{"rf_tip_delta_t_c": NaN}',
        b'{"rf_tip_delta_t_c": Infinity}',
        b'{"rf_tip_delta_t_c": -Infinity}',
        b'{"skin_surface_temp_c": NaN}',
        b'{"implant_coil_delta_t_c": NaN}',
        b'{"peak_cyclic_strain_pct": NaN}',
        b'{"field_strength_tesla": Infinity}',
    ]
    for raw_b in adversarial_verify_raw:
        st, _, resp_b = http_req(base_url, "POST", "/api/safety/verify", raw_bytes=raw_b, headers=auth_hdr)
        assert st == 400, f"Expected 400 for raw {raw_b!r}, got {st}: {resp_b}"
        checks += 1

    adversarial_verify_dicts = [
        {"rf_tip_delta_t_c": True},
        {"rf_tip_delta_t_c": False},
        {"rf_tip_delta_t_c": -0.5},
        {"rf_tip_delta_t_c": "not_a_number"},
        {"rf_tip_delta_t_c": None},
        {"rf_tip_delta_t_c": 999.0},
        {"skin_surface_temp_c": -10.0},
        {"skin_surface_temp_c": True},
        {"implant_coil_delta_t_c": -1.0},
        {"peak_cyclic_strain_pct": 0.0},
        {"peak_cyclic_strain_pct": -0.2},
        {"peak_cyclic_strain_pct": True},
        {"target_service_years": True},
        {"target_service_years": 0},
        {"target_service_years": -5},
        {"target_service_years": 10.5},
        {"target_service_years": 500},
        {"field_strength_tesla": 0.0},
        {"field_strength_tesla": -3.0},
        {"field_strength_tesla": 50.0},
        {"conductor_material": "UNOBTAINIUM"},
        {"conductor_material": 123},
        {"device_name": ""},
        {"device_name": "   "},
        {"device_name": "A" * 200},
        {"device_name": "evil\r\nX-Injected: 1"},
        {"device_name": ["not", "a", "string"]},
    ]
    for bad_d in adversarial_verify_dicts:
        st, _, resp_b = http_req(base_url, "POST", "/api/safety/verify", bad_d, headers=auth_hdr)
        assert st == 400, f"Expected 400 for {bad_d!r}, got {st}: {resp_b}"
        checks += 1

    # /api/safety/upload-benchlog passing & failing
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/safety/upload-benchlog",
        {"filename": "pass.csv", "device_name": "BenchPass", "bench_csv": PASS_CSV},
        headers=auth_hdr,
    )
    assert st == 200
    up_pass = json.loads(raw)
    assert up_pass["ok"] is True and up_pass["hardware_safe"] is True
    assert up_pass["bench_telemetry"]["sample_count"] == 4
    checks += 1

    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/safety/upload-benchlog",
        {"filename": "fail.csv", "device_name": "BenchFail", "bench_csv": FAIL_CSV},
        headers=auth_hdr,
    )
    assert st == 200
    up_fail = json.loads(raw)
    assert up_fail["ok"] is True and up_fail["hardware_safe"] is False
    checks += 1

    # Adversarial /api/safety/upload-benchlog payloads -> MUST be 400
    for raw_b in (b"[]", b'"str"', b"null", b"true", b"{bad"):
        st, _, resp_b = http_req(base_url, "POST", "/api/safety/upload-benchlog", raw_bytes=raw_b, headers=auth_hdr)
        assert st == 400, f"Expected 400 for upload raw {raw_b!r}, got {st}: {resp_b}"
        checks += 1

    adversarial_uploads = [
        {},
        {"bench_csv": ""},
        {"bench_csv": 12345},
        {"bench_csv": ["a,b"]},
        {"bench_csv": "rf_tip_delta_t_c,skin_temp_c\n"},
        {"bench_csv": "foo,bar\n1,2\n"},
        {"bench_csv": "rf_tip_delta_t_c,skin_temp_c\nNaN,38.0\n"},
        {"bench_csv": "rf_tip_delta_t_c,skin_temp_c\nInfinity,38.0\n"},
        {"bench_csv": "rf_tip_delta_t_c,skin_temp_c\n-1.5,38.0\n"},
        {"bench_csv": "rf_tip_delta_t_c,skin_temp_c\nabc,38.0\n"},
        {"bench_csv": "rf_tip_delta_t_c,skin_temp_c\n1.0,38.0\n", "device_name": "bad\r\nheader"},
        {"bench_csv": "rf_tip_delta_t_c,skin_temp_c\n1.0,38.0\n", "filename": "bad\nfile.csv"},
        {"bench_csv": "rf_tip_delta_t_c\n" + ("1.0\n" * 50001)},
    ]
    for bad_u in adversarial_uploads:
        st, _, resp_b = http_req(base_url, "POST", "/api/safety/upload-benchlog", bad_u, headers=auth_hdr)
        assert st == 400, f"Expected 400 for upload {list(bad_u.keys())}, got {st}: {resp_b}"
        checks += 1

    # Header injection / filename sanitization on export.pdf & export.zip
    st, _, raw = http_req(
        base_url,
        "POST",
        "/api/safety/verify",
        {
            "device_name": 'Implant "Evil"; ../../etc/passwd',
            "field_strength_tesla": 3.0,
            "conductor_material": "MP35N_COIL",
            "rf_tip_delta_t_c": 1.1,
            "skin_surface_temp_c": 38.0,
            "implant_coil_delta_t_c": 1.1,
            "peak_cyclic_strain_pct": 0.2,
            "target_service_years": 10,
        },
        headers=auth_hdr,
    )
    assert st == 200
    checks += 1

    st, hdrs, pdf_bytes = http_req(base_url, "GET", "/api/safety/export.pdf", headers=auth_hdr)
    assert st == 200 and pdf_bytes.startswith(b"%PDF-")
    cd_pdf = hdrs.get("content-disposition", "")
    m_pdf = re.search(r'filename="([^"]+)"', cd_pdf)
    assert m_pdf is not None, f"Missing filename in Content-Disposition: {cd_pdf}"
    assert re.fullmatch(r"[a-z0-9_.-]+", m_pdf.group(1)), f"Unsafe PDF filename: {m_pdf.group(1)!r}"
    assert ".." not in m_pdf.group(1)
    checks += 1

    st, hdrs, zip_bytes = http_req(base_url, "GET", "/api/safety/export.zip", headers=auth_hdr)
    assert st == 200
    cd_zip = hdrs.get("content-disposition", "")
    m_zip = re.search(r'filename="([^"]+)"', cd_zip)
    assert m_zip is not None and re.fullmatch(r"[a-z0-9_.-]+", m_zip.group(1))
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        names = zf.namelist()
        assert len(names) >= 2, f"Expected >=2 files in ZIP bundle, got {names}"
    checks += 1

    # Shared enterprise SaaS endpoints: keys, usage, history, receipt verify, webhooks, subscription, purge
    st, _, raw = http_req(base_url, "POST", "/api/keys", {"label": "CI Key"}, headers=auth_hdr)
    assert st == 201
    key_obj = json.loads(raw)["key"]
    api_key_hdr = {"X-API-Key": key_obj["api_key"]}
    checks += 1

    st, _, raw = http_req(base_url, "GET", "/api/keys", headers=api_key_hdr)
    assert st == 200 and len(json.loads(raw)["keys"]) >= 1
    checks += 1

    st, _, raw = http_req(base_url, "GET", "/api/usage", headers=api_key_hdr)
    assert st == 200 and json.loads(raw)["ok"] is True
    checks += 1

    st, _, raw = http_req(base_url, "GET", "/api/runs/history", headers=api_key_hdr)
    assert st == 200
    runs = json.loads(raw)["runs"]
    assert len(runs) >= 1
    run_id = runs[0]["run_id"]
    checks += 1

    st, _, raw = http_req(base_url, "GET", f"/api/runs/{run_id}/verify", headers=api_key_hdr)
    assert st == 200 and json.loads(raw)["ok"] is True
    checks += 1

    st, _, _ = http_req(base_url, "GET", "/api/runs/nonexistent_run/verify", headers=api_key_hdr)
    assert st == 404
    checks += 1

    st, _, raw = http_req(base_url, "POST", "/api/webhooks", {"url": "https://example.com/hook"}, headers=auth_hdr)
    assert st == 201
    wh_id = json.loads(raw)["webhook"]["webhook_id"]
    checks += 1

    st, _, raw = http_req(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    assert st == 200 and len(json.loads(raw)["webhooks"]) >= 1
    checks += 1

    st, _, raw = http_req(base_url, "POST", "/api/webhooks/test", {"webhook_id": wh_id}, headers=auth_hdr)
    assert st == 200 and json.loads(raw)["ok"] is True
    checks += 1

    st, _, raw = http_req(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    assert st == 200 and json.loads(raw)["ok"] is True
    checks += 1

    st, _, raw = http_req(base_url, "DELETE", f"/api/keys/{key_obj['key_id']}", headers=auth_hdr)
    assert st == 200 and json.loads(raw)["revoked"] is True
    checks += 1

    st, _, _ = http_req(base_url, "DELETE", "/api/keys/nonexistent_key", headers=auth_hdr)
    assert st == 404
    checks += 1

    st, _, raw = http_req(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    assert st == 200 and json.loads(raw)["ok"] is True
    checks += 1

    print(f"  PASS: {checks} backend API & contract assertions passed (0 HTTP 500s).")
    return {"checks": checks}


def run_property_based_tests(base_url: str) -> Dict[str, Any]:
    print("\n=== [2/6] Property-Based Fuzzing (70 deterministic seeded cases) ===")
    rng = random.Random(20261224)
    tok = get_token(base_url, tenant_id="nsb_prop_tenant")
    auth_hdr = {"Authorization": f"Bearer {tok}"}

    materials = ["MP35N_COIL", "PT_IR_WIRE", "POLYIMIDE_THIN_FILM", "LCP_FLEX"]
    endurance_map = {"MP35N_COIL": 0.65, "PT_IR_WIRE": 0.40, "POLYIMIDE_THIN_FILM": 1.20, "LCP_FLEX": 1.05}

    total_cases = 70
    verify_cases = 35
    upload_cases = 25
    adversarial_cases = 10

    # 35 randomized /api/safety/verify cases
    for i in range(verify_cases):
        mat = rng.choice(materials)
        years = rng.randint(1, 30)
        field_t = rng.choice([1.5, 3.0, 7.0])
        rf = round(rng.uniform(0.0, 4.5), 3)
        skin = round(rng.uniform(34.0, 45.0), 2)
        coil = round(rng.uniform(0.0, 4.0), 3)
        strain = round(rng.uniform(0.05, 0.90), 3)

        st, _, raw = http_req(
            base_url,
            "POST",
            "/api/safety/verify",
            {
                "device_name": f"PropDev-{i}",
                "field_strength_tesla": field_t,
                "conductor_material": mat,
                "rf_tip_delta_t_c": rf,
                "skin_surface_temp_c": skin,
                "implant_coil_delta_t_c": coil,
                "peak_cyclic_strain_pct": strain,
                "target_service_years": years,
            },
            headers=auth_hdr,
        )
        assert st == 200, f"Property verify case {i} returned {st}: {raw}"
        d = json.loads(raw)
        assert_all_finite(d)
        assert len(d["receipt_sha256"]) == 64

        derate = 1.0 if years <= 10 else max(0.75, 1.0 - 0.02 * (years - 10))
        eff_end = endurance_map[mat] * derate
        expected_sf = round(eff_end / max(1e-4, strain), 2)
        expected_safe = (rf <= 2.0) and (skin <= 41.0) and (coil <= 2.0) and (expected_sf >= 2.0)
        assert d["hardware_safe"] is expected_safe, (
            f"Invariant mismatch at case {i}: rf={rf}, skin={skin}, coil={coil}, strain={strain}, "
            f"mat={mat}, yr={years}, expected={expected_safe}, got={d['hardware_safe']}"
        )

    # 25 randomized /api/safety/upload-benchlog CSV cases
    for i in range(upload_cases):
        n_rows = rng.randint(1, 8)
        lines = ["timestamp_s,rf_tip_delta_t_c,skin_temp_c,coil_delta_t_c,strain_pct"]
        max_rf, max_skin, max_coil, max_strain = 0.0, 37.0, 0.0, 0.0
        for r in range(n_rows):
            rf = round(rng.uniform(0.0, 3.5), 3)
            skin = round(rng.uniform(36.0, 44.0), 2)
            coil = round(rng.uniform(0.0, 3.5), 3)
            strain = round(rng.uniform(0.05, 0.50), 3)
            max_rf = max(max_rf, rf)
            max_skin = max(max_skin, skin)
            max_coil = max(max_coil, coil)
            max_strain = max(max_strain, strain)
            lines.append(f"{r*30},{rf},{skin},{coil},{strain}")
        csv_text = "\n".join(lines)
        st, _, raw = http_req(
            base_url,
            "POST",
            "/api/safety/upload-benchlog",
            {"filename": f"prop_{i}.csv", "device_name": f"PropLog-{i}", "bench_csv": csv_text},
            headers=auth_hdr,
        )
        assert st == 200, f"Property upload case {i} returned {st}: {raw}"
        d = json.loads(raw)
        assert_all_finite(d)
        assert d["bench_telemetry"]["sample_count"] == n_rows
        expected_sf = round(0.65 / max(1e-4, round(max_strain, 3)), 2)
        expected_safe = (
            max_rf <= 2.0
            and max_skin <= 41.0
            and max_coil <= 2.0
            and max_strain <= 0.35
            and expected_sf >= 2.0
        )
        assert d["hardware_safe"] is expected_safe, (
            f"Upload invariant mismatch at case {i}: max=({max_rf},{max_skin},{max_coil},{max_strain}) "
            f"expected={expected_safe} got={d['hardware_safe']}"
        )

    # 10 randomized adversarial fuzz cases (must NEVER return 500 or fail open)
    bad_tokens = [float("nan"), float("inf"), float("-inf"), -1.5, True, False, None, "bad"]
    for i in range(adversarial_cases):
        key = rng.choice(["rf_tip_delta_t_c", "skin_surface_temp_c", "implant_coil_delta_t_c", "peak_cyclic_strain_pct", "target_service_years"])
        val = rng.choice(bad_tokens)
        payload = {
            "device_name": f"AdvProp-{i}",
            "field_strength_tesla": 3.0,
            "conductor_material": "MP35N_COIL",
            "rf_tip_delta_t_c": 1.0,
            "skin_surface_temp_c": 38.0,
            "implant_coil_delta_t_c": 1.0,
            "peak_cyclic_strain_pct": 0.2,
            "target_service_years": 10,
        }
        payload[key] = val
        st, _, raw = http_req(base_url, "POST", "/api/safety/verify", payload, headers=auth_hdr)
        assert st == 400, f"Adversarial property case {i} ({key}={val!r}) returned {st}: {raw}"

    print(f"  PASS: {total_cases}/{total_cases} property-based fuzz cases passed (0 HTTP 500s, 0 fail-open).")
    return {"cases": total_cases}


def run_mutation_tests() -> Dict[str, Any]:
    print("\n=== [3/6] Mutation Testing (6 targeted mutants) ===")

    def oracle() -> None:
        # 1. Passing baseline
        ok_res = nsb_mod.evaluate_safety_suite(
            device_name="OracleDev",
            field_strength_tesla=3.0,
            conductor_material="MP35N_COIL",
            rf_tip_delta_t_c=1.1,
            skin_surface_temp_c=38.5,
            implant_coil_delta_t_c=1.2,
            peak_cyclic_strain_pct=0.20,
            target_service_years=10,
        )
        assert ok_res["hardware_safe"] is True

        # 2. RF heating > 2.0 C must fail in CSV and suite
        rf_csv = nsb_mod._parse_benchlog_csv("rf_tip_delta_t_c,skin_temp_c,coil_delta_t_c,strain_pct\n2.5,38.0,1.0,0.20\n")
        assert rf_csv["passed"] is False, "RF > 2.0 C failed open in CSV"
        rf_suite = nsb_mod.evaluate_safety_suite(
            device_name="OracleDev",
            field_strength_tesla=3.0,
            conductor_material="MP35N_COIL",
            rf_tip_delta_t_c=2.5,
            skin_surface_temp_c=38.0,
            implant_coil_delta_t_c=1.0,
            peak_cyclic_strain_pct=0.20,
            target_service_years=10,
        )
        assert rf_suite["hardware_safe"] is False, "RF > 2.0 C failed open in suite"

        # 3. Skin temp > 41.0 C must fail in CSV
        skin_csv = nsb_mod._parse_benchlog_csv("rf_tip_delta_t_c,skin_temp_c,coil_delta_t_c,strain_pct\n1.0,42.5,1.0,0.20\n")
        assert skin_csv["passed"] is False, "Skin > 41.0 C failed open in CSV"

        # 4. Coil delta T > 2.0 C must fail in CSV
        coil_csv = nsb_mod._parse_benchlog_csv("rf_tip_delta_t_c,skin_temp_c,coil_delta_t_c,strain_pct\n1.0,38.0,2.5,0.20\n")
        assert coil_csv["passed"] is False, "Coil > 2.0 C failed open in CSV"

        # 5. NaN must raise ValueError (fail-closed)
        try:
            nsb_mod.evaluate_safety_suite(
                device_name="OracleDev",
                field_strength_tesla=3.0,
                conductor_material="MP35N_COIL",
                rf_tip_delta_t_c=float("nan"),
                skin_surface_temp_c=38.0,
                implant_coil_delta_t_c=1.0,
                peak_cyclic_strain_pct=0.20,
                target_service_years=10,
            )
            raise AssertionError("NaN failed open!")
        except ValueError:
            pass

        # 6. Boolean and negative must raise ValueError (fail-closed)
        for bad_val in (True, -1.0):
            try:
                nsb_mod.evaluate_safety_suite(
                    device_name="OracleDev",
                    field_strength_tesla=3.0,
                    conductor_material="MP35N_COIL",
                    rf_tip_delta_t_c=bad_val,  # type: ignore[arg-type]
                    skin_surface_temp_c=38.0,
                    implant_coil_delta_t_c=1.0,
                    peak_cyclic_strain_pct=0.20,
                    target_service_years=10,
                )
                raise AssertionError(f"Invalid value {bad_val!r} failed open!")
            except ValueError:
                pass

    # Verify baseline oracle passes
    oracle()

    orig_rf_lim = nsb_mod.RF_TIP_LIMIT_C
    orig_skin_lim = nsb_mod.SKIN_TEMP_LIMIT_C
    orig_coil_lim = nsb_mod.COIL_DELTA_T_LIMIT_C
    orig_eval = nsb_mod.evaluate_safety_suite
    orig_val_float = nsb_mod._validate_finite_float

    mutants = [
        ("M1_rf_threshold_relaxed", lambda: setattr(nsb_mod, "RF_TIP_LIMIT_C", 3.5)),
        ("M2_skin_threshold_relaxed", lambda: setattr(nsb_mod, "SKIN_TEMP_LIMIT_C", 45.0)),
        ("M3_coil_threshold_relaxed", lambda: setattr(nsb_mod, "COIL_DELTA_T_LIMIT_C", 4.0)),
        (
            "M4_gate_negation_and_to_or",
            lambda: setattr(
                nsb_mod,
                "evaluate_safety_suite",
                lambda **kw: {
                    **(r := orig_eval(**kw)),
                    "hardware_safe": bool(r["mri_rf"]["passed"] or r["lead_fatigue"]["passed"] or r["wireless_charging"]["passed"]),
                },
            ),
        ),
        (
            "M5_nan_fail_open",
            lambda: setattr(
                nsb_mod,
                "_validate_finite_float",
                lambda val, field, *, min_val, max_val, min_exclusive=False: float(val)
                if isinstance(val, float) and math.isnan(val)
                else orig_val_float(val, field, min_val=min_val, max_val=max_val, min_exclusive=min_exclusive),
            ),
        ),
        (
            "M6_bool_and_negative_accepted",
            lambda: setattr(
                nsb_mod,
                "_validate_finite_float",
                lambda val, field, *, min_val, max_val, min_exclusive=False: float(val)
                if isinstance(val, bool) or (isinstance(val, (int, float)) and val < 0)
                else orig_val_float(val, field, min_val=min_val, max_val=max_val, min_exclusive=min_exclusive),
            ),
        ),
    ]

    killed = 0
    for name, apply_mut in mutants:
        try:
            apply_mut()
            try:
                oracle()
                print(f"  SURVIVED: {name}")
            except AssertionError:
                killed += 1
                print(f"  KILLED:   {name}")
        finally:
            nsb_mod.RF_TIP_LIMIT_C = orig_rf_lim
            nsb_mod.SKIN_TEMP_LIMIT_C = orig_skin_lim
            nsb_mod.COIL_DELTA_T_LIMIT_C = orig_coil_lim
            nsb_mod.evaluate_safety_suite = orig_eval
            nsb_mod._validate_finite_float = orig_val_float

    kill_pct = (killed / len(mutants)) * 100.0
    assert killed == len(mutants), f"Mutation kill score {kill_pct:.1f}% < 100.0%"
    print(f"  PASS: Mutation kill score = {killed}/{len(mutants)} ({kill_pct:.1f}%).")
    return {"killed": killed, "total": len(mutants), "kill_pct": kill_pct}


def run_load_tests(base_url: str) -> Dict[str, Any]:
    print("\n=== [4/6] Load & Concurrency Testing (60 concurrent requests, 20 workers) ===")
    tok = get_token(base_url, tenant_id="nsb_load_tenant")
    auth_hdr = {"Authorization": f"Bearer {tok}"}

    total_reqs = 60
    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(idx: int) -> Tuple[float, str | None]:
        t0 = time.perf_counter()
        try:
            kind = idx % 3
            if kind == 0:
                st, _, raw = http_req(
                    base_url,
                    "POST",
                    "/api/safety/verify",
                    {
                        "device_name": f"LoadDev-{idx}",
                        "field_strength_tesla": 3.0,
                        "conductor_material": "MP35N_COIL",
                        "rf_tip_delta_t_c": 1.1,
                        "skin_surface_temp_c": 38.5,
                        "implant_coil_delta_t_c": 1.2,
                        "peak_cyclic_strain_pct": 0.21,
                        "target_service_years": 10,
                    },
                    headers=auth_hdr,
                )
            elif kind == 1:
                st, _, raw = http_req(
                    base_url,
                    "POST",
                    "/api/safety/upload-benchlog",
                    {"filename": f"load_{idx}.csv", "device_name": f"LoadLog-{idx}", "bench_csv": PASS_CSV},
                    headers=auth_hdr,
                )
            else:
                st, _, raw = http_req(base_url, "GET", "/api/healthz")
            dt_ms = (time.perf_counter() - t0) * 1000.0
            if st != 200:
                return dt_ms, f"req {idx} status={st} body={raw[:120]!r}"
            json.loads(raw)
            return dt_ms, None
        except Exception as exc:
            dt_ms = (time.perf_counter() - t0) * 1000.0
            return dt_ms, f"req {idx} exc={exc!r}"

    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(worker, i) for i in range(total_reqs)]
        for f in as_completed(futs):
            dt_ms, err = f.result()
            latencies_ms.append(dt_ms)
            if err:
                errors.append(err)
    wall_s = max(1e-6, time.perf_counter() - t_start)

    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95 = latencies_ms[min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)]
    rps = total_reqs / wall_s
    err_rate = (len(errors) / total_reqs) * 100.0

    assert len(errors) == 0, f"Load test errors ({len(errors)}/{total_reqs}): {errors[:5]}"
    print(f"  PASS: {total_reqs} requests, 0% error rate, p50={p50:.1f}ms, p95={p95:.1f}ms, throughput={rps:.1f} req/s.")
    return {"requests": total_reqs, "error_rate_pct": err_rate, "p50_ms": round(p50, 1), "p95_ms": round(p95, 1), "req_per_s": round(rps, 1)}


def run_frontend_e2e_and_hci_tests(base_url: str) -> Dict[str, Any]:
    print("\n=== [5/6 & 6/6] Frontend E2E & UX/HCI Accessibility Audit (Desktop 1440x900 + Mobile 390x844) ===")
    from playwright.sync_api import sync_playwright

    # Static source checks: Claude House Design Style tokens + zero self-referential meta-copy
    html_src = INDEX_PATH.read_text(encoding="utf-8")
    for token in ("#f4ede1", "#fbf8f2", "#2a1f19", "#211a16", "#9b4019"):
        assert token in html_src.lower(), f"Missing House Design Style token {token}"
    forbidden_meta = ["in plain english", "zero background", "no jargon", "no cliches", "ai-generated"]
    lower_html = html_src.lower()
    for phrase in forbidden_meta:
        assert phrase not in lower_html, f"Found forbidden self-referential meta-copy: {phrase!r}"

    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]
    metrics: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for label, vw, vh in viewports:
                context = browser.new_context(viewport={"width": vw, "height": vh}, accept_downloads=True)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url, wait_until="networkidle")
                page.wait_for_function("() => !document.getElementById('runBtn').disabled", timeout=10000)

                # Initial overflow check
                overflow_init = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_init <= 2, f"[{label}] Initial horizontal overflow: {overflow_init}px"

                # HCI & A11y static DOM checks
                a11y = page.evaluate(
                    """() => {
                        const mains = document.querySelectorAll('main').length;
                        const h1s = document.querySelectorAll('h1').length;
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => Number(h.tagName.slice(1)));
                        let skipped = false;
                        for (let i = 1; i < headings.length; i++) {
                            if (headings[i] - headings[i - 1] > 1) skipped = true;
                        }
                        const visibleSvgs = Array.from(document.querySelectorAll('svg')).filter(s => {
                            if (s.getAttribute('aria-hidden') === 'true') return false;
                            const r = s.getBoundingClientRect();
                            return r.width > 0 && r.height > 0;
                        });
                        const unlabeledSvgs = visibleSvgs.filter(s => !(s.getAttribute('aria-label') || '').trim()).length;
                        const primaryBtns = Array.from(document.querySelectorAll('button')).filter(b => {
                            const r = b.getBoundingClientRect();
                            return r.width > 0 && r.height > 0;
                        });
                        const minBtnH = primaryBtns.reduce((acc, b) => Math.min(acc, b.getBoundingClientRect().height), 999);
                        return { mains, h1s, skipped, visibleSvgCount: visibleSvgs.length, unlabeledSvgs, minBtnH };
                    }"""
                )
                assert a11y["mains"] == 1, f"[{label}] Expected 1 <main>, got {a11y['mains']}"
                assert a11y["h1s"] == 1, f"[{label}] Expected 1 <h1>, got {a11y['h1s']}"
                assert not a11y["skipped"], f"[{label}] Skipped heading level detected"
                assert a11y["visibleSvgCount"] >= 5, f"[{label}] Expected >=5 visible SVGs (mark + 4 rulers), got {a11y['visibleSvgCount']}"
                assert a11y["unlabeledSvgs"] == 0, f"[{label}] Found {a11y['unlabeledSvgs']} visible SVGs missing aria-label"
                assert a11y["minBtnH"] >= 36.0, f"[{label}] Button tap target height {a11y['minBtnH']}px < 36px"

                # Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_tags = []
                for _ in range(5):
                    focused_tags.append(page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''"))
                    page.keyboard.press("Tab")
                assert any(t in ("A", "BUTTON", "INPUT") for t in focused_tags), f"[{label}] Tab did not focus interactive controls: {focused_tags}"

                # Workflow 1: Failing preset -> Run -> Verify Hold verdict
                page.click("#failSample")
                page.click("#runBtn")
                page.wait_for_selector("#results .verdict.hold", timeout=10000)
                verdict_txt = page.inner_text("#results .verdict")
                assert "Hold:" in verdict_txt, f"[{label}] Expected Hold verdict, got: {verdict_txt}"
                assert int(page.inner_text("#cOverFig")) >= 1

                # Overflow check AFTER results table & raw JSON rendered
                overflow_after = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert overflow_after <= 2, f"[{label}] Post-run horizontal overflow: {overflow_after}px"

                # Workflow 2: Row replay slider interaction -> SVG redraw
                page.locator("#rowSlider").evaluate("el => { el.value = '1'; el.dispatchEvent(new Event('input', { bubbles: true })); }")
                assert "rows 1 to 1" in page.inner_text("#rackMode").lower()

                # Workflow 3: Passing preset -> Run -> Verify Pass verdict & export controls
                page.click("#resetSample")
                page.click("#runBtn")
                page.wait_for_selector("#results .verdict.ok", timeout=10000)
                assert page.inner_text("#cOverFig") == "0"
                assert not page.is_disabled("#pdfBtn")
                assert not page.is_disabled("#zipBtn")

                # Trigger PDF & ZIP downloads
                with page.expect_download(timeout=10000) as dl_pdf_info:
                    page.click("#pdfBtn")
                assert dl_pdf_info.value.suggested_filename.endswith(".pdf")
                with page.expect_download(timeout=10000) as dl_zip_info:
                    page.click("#zipBtn")
                assert dl_zip_info.value.suggested_filename.endswith(".zip")

                # Workflow 4: Manual typed peak values -> validation error -> fix -> Pass
                page.click("label.choice:has(input[value='manual'])")
                page.fill("#mRf", "-5")
                page.click("#runBtn")
                assert page.get_attribute("#mRf", "aria-invalid") == "true"
                assert len(page.inner_text("#mRfErr").strip()) > 0

                page.fill("#mRf", "1.10")
                page.fill("#mSkin", "38.2")
                page.fill("#mCoil", "1.15")
                page.fill("#mStrain", "0.20")
                page.fill("#mYears", "10")
                page.click("#runBtn")
                page.wait_for_selector("#results .verdict.ok", timeout=10000)

                # Workflow 5: Theme toggle & Print control
                theme_before = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                page.click("#themeBtn")
                theme_after = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                assert theme_before != theme_after, f"[{label}] Theme toggle did not change data-theme"
                page.click("#themeBtn")

                page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
                page.click("#printBtn")
                assert page.evaluate("() => window.__printed === true"), f"[{label}] Print button did not invoke window.print()"

                assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{label}] Page errors: {page_errors}"

                metrics[label] = {
                    "viewport": f"{vw}x{vh}",
                    "overflow_init_px": max(0, overflow_init),
                    "overflow_after_px": max(0, overflow_after),
                    "min_button_height_px": round(a11y["minBtnH"], 1),
                    "visible_svgs": a11y["visibleSvgCount"],
                    "console_errors": 0,
                    "page_errors": 0,
                }
                print(
                    f"  PASS [{label} {vw}x{vh}]: 0 console/page errors, overflow={max(0, overflow_init)}/{max(0, overflow_after)}px, "
                    f"min_btn={a11y['minBtnH']:.1f}px, svgs={a11y['visibleSvgCount']} (all labeled)."
                )
                context.close()
        finally:
            browser.close()

    return metrics


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="nsb_qa_") as tmpdir:
        srv = nsb_mod.build_server(host="127.0.0.1", port=0, data_dir=Path(tmpdir))
        port = srv.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            m1 = run_backend_api_tests(base_url, srv)
            m2 = run_property_based_tests(base_url)
            m3 = run_mutation_tests()
            m4 = run_load_tests(base_url)
            m56 = run_frontend_e2e_and_hci_tests(base_url)
        finally:
            srv.shutdown()
            srv.server_close()

    summary = {
        "product": "neurosafety-bench",
        "backend_api": m1,
        "property_based": m2,
        "mutation_testing": m3,
        "load_concurrency": m4,
        "frontend_e2e_hci": m56,
    }
    print("\n=== ALL 6 DIMENSIONS PASSED (100%) ===")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
