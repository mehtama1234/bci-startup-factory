"""Complete 6-Dimension QA Verification Suite for VenoLink Clinical Suite.

Dimensions covered:
  1. Backend API & Contract Tests (every route + adversarial payloads + header injection)
  2. Property-Based Fuzzing (72 deterministic seeded cases, fail-closed invariants)
  3. Mutation Testing (6 targeted mutants, 100.0% kill score required)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(max_workers=20))
  5. Frontend E2E (Playwright at Desktop 1440x900 and Mobile 390x844)
  6. UX / HCI & Accessibility Audit (overflow, landmarks, headings, ARIA, tap targets, Tab, House Design Style)
"""
from __future__ import annotations

import hashlib
import hmac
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
PRODUCT_DIR = FACTORY_ROOT / "products" / "venolink-clinical-suite"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

import importlib.util

_spec = importlib.util.spec_from_file_location("venolink_server", PRODUCT_DIR / "server.py")
assert _spec and _spec.loader
venolink_server = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(venolink_server)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

SAMPLE_SAFE_CSV = "\n".join([
    "segment_id,vessel_name,lumen_diameter_mm,tortuosity_deg,stenosis_pct",
    "SEG-1,SSS_Anterior_Motor,3.4,18.0,8.0",
    "SEG-2,SSS_Mid_Motor,4.1,24.0,12.0",
    "SEG-3,SSS_Posterior_Motor,4.6,22.0,6.0",
    "SEG-4,Transverse_Sinus_Entry,5.2,35.0,10.0",
])


def http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Dict[str, str], bytes]:
    url = base_url + path
    hdrs = dict(headers or {})
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers.items()), e.read()


def http_json(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
) -> Tuple[int, Dict[str, str], Any]:
    st, hdrs, raw = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers)
    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else None
    except Exception:
        parsed = raw.decode("utf-8", errors="replace")
    return st, hdrs, parsed


def start_ephemeral_server(tmp_dir: Path):
    srv = venolink_server.build_server(host="127.0.0.1", port=0, data_dir=tmp_dir)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}", t


def get_token(base_url: str, tenant_id: str = "veno_test_tenant", actor: str = "qa@venolink.example") -> str:
    st, _, d = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": tenant_id, "actor": actor, "role": "founder"})
    assert st == 201 and d.get("token"), f"Token failed: {st} {d}"
    return d["token"]


# =====================================================================
# DIMENSION 1: BACKEND API & CONTRACT TESTS
# =====================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal checks
        assert cond, msg
        checks += 1

    # Public routes
    for path in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", path)
        check(st == 200, f"GET {path} expected 200, got {st}")
        check(b"VenoLink" in raw, f"GET {path} missing VenoLink content")

    st, hdrs, _ = http_req(base_url, "OPTIONS", "/api/healthz")
    check(st == 204, f"OPTIONS expected 204, got {st}")

    st, _, d = http_json(base_url, "GET", "/api/healthz")
    check(st == 200 and d.get("status") == "ok" and d.get("product") == "venolink-clinical-suite", f"healthz bad: {st} {d}")

    st, _, d = http_json(base_url, "GET", "/api/pricing")
    check(st == 200 and d.get("ok") and len(d.get("tiers", [])) >= 2, f"pricing bad: {st} {d}")

    # Auth register / login / duplicate / invalid
    st, _, d = http_json(base_url, "POST", "/api/auth/register", {"email": "doc@hospital.org", "password": "short"})
    check(st == 400 and not d.get("ok"), f"weak password should 400: {st} {d}")

    st, _, d = http_json(base_url, "POST", "/api/auth/register", {"email": "doc@hospital.org", "password": "StrongPassword123!"})
    check(st == 201 and d.get("ok") and d.get("token"), f"register should 201: {st} {d}")

    st, _, d = http_json(base_url, "POST", "/api/auth/register", {"email": "doc@hospital.org", "password": "StrongPassword123!"})
    check(st == 409 and d.get("error") == "email_already_registered", f"duplicate should 409: {st} {d}")

    st, _, d = http_json(base_url, "POST", "/api/auth/login", {"email": "doc@hospital.org", "password": "WrongPassword!"})
    check(st == 401 and d.get("error") == "invalid_credentials", f"bad login should 401: {st} {d}")

    st, _, d = http_json(base_url, "POST", "/api/auth/login", {"email": "doc@hospital.org", "password": "StrongPassword123!"})
    check(st == 200 and d.get("token"), f"good login should 200: {st} {d}")

    # Billing checkout + webhook HMAC
    st, _, d = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "venolink_pilot", "email": "buyer@hosp.org"})
    check(st == 201 and d.get("ok") and d.get("checkout_session_id"), f"checkout bad: {st} {d}")

    wh_payload = json.dumps({"type": "checkout.session.completed"}).encode("utf-8")
    st, _, d = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad_sig"})
    check(st == 400 and d.get("error") == "invalid_webhook_signature", f"bad webhook sig should 400: {st} {d}")

    good_sig = hmac.new(b"whsec_dev_venolink-clinical-suite", wh_payload, hashlib.sha256).hexdigest()
    st, _, d = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": good_sig})
    check(st == 200 and d.get("received") is True, f"valid webhook sig should 200: {st} {d}")

    # Unauthenticated access rejected
    st, _, d = http_json(base_url, "POST", "/api/venolink/verify", {})
    check(st == 401, f"unauth verify should 401: {st}")
    st, _, d = http_json(base_url, "GET", "/api/venolink/export.pdf")
    check(st == 401, f"unauth export should 401: {st}")

    # Fresh tenant token
    tok = get_token(base_url, tenant_id="veno_contract_t1")
    auth = {"Authorization": f"Bearer {tok}"}

    # Unknown route -> 404
    st, _, d = http_json(base_url, "GET", "/api/venolink/does-not-exist", headers=auth)
    check(st == 404, f"unknown route should 404: {st}")

    # Export before any run -> 404
    st, _, d = http_json(base_url, "GET", "/api/venolink/export.pdf", headers=auth)
    check(st == 404 and d.get("error") == "no_venolink_runs_to_export", f"empty export.pdf should 404: {st} {d}")
    st, _, d = http_json(base_url, "GET", "/api/venolink/export.zip", headers=auth)
    check(st == 404 and d.get("error") == "no_venolink_runs_to_export", f"empty export.zip should 404: {st} {d}")

    # Enterprise API keys, webhooks, subscription, usage
    st, _, d = http_json(base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=auth)
    check(st == 201 and d.get("key", {}).get("api_key", "").startswith("nf_live_"), f"create key bad: {st} {d}")
    api_key_secret = d["key"]["api_key"]
    key_id = d["key"]["key_id"]

    st, _, d = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key_secret})
    check(st == 200 and len(d.get("keys", [])) >= 1, f"list keys via X-API-Key bad: {st} {d}")

    st, _, d = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth)
    check(st == 200 and d.get("revoked") is True, f"revoke key bad: {st} {d}")
    st, _, d = http_json(base_url, "DELETE", "/api/keys/nonexistent_key_id", headers=auth)
    check(st == 404, f"revoke missing key should 404: {st}")

    st, _, d = http_json(base_url, "POST", "/api/webhooks", {"url": "https://example.org/hook"}, headers=auth)
    check(st == 201 and d.get("webhook", {}).get("webhook_id"), f"create webhook bad: {st} {d}")
    wid = d["webhook"]["webhook_id"]
    st, _, d = http_json(base_url, "GET", "/api/webhooks", headers=auth)
    check(st == 200 and len(d.get("webhooks", [])) >= 1, f"list webhooks bad: {st} {d}")
    st, _, d = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wid}, headers=auth)
    check(st == 200 and d.get("ok"), f"test webhook bad: {st} {d}")
    st, _, d = http_json(base_url, "GET", "/api/billing/subscription", headers=auth)
    check(st == 200 and d.get("ok"), f"subscription bad: {st} {d}")

    # POST /api/venolink/verify - passing, boundary, failing
    st, _, d = http_json(base_url, "POST", "/api/venolink/verify", {"peak_cyclic_strain_pct": 0.22, "rf_tip_delta_t_c": 1.15}, headers=auth)
    check(st == 200 and d["clinical_ready"] is True and d["lead_fatigue_10yr"]["passed"] is True and d["mri_3t_rf"]["passed"] is True, f"verify safe bad: {st} {d}")
    check(d["e2e_readiness"]["placeholder"] is True and d["e2e_readiness"]["ready"] is False, "e2e placeholder must not claim ready")

    st, _, d = http_json(base_url, "POST", "/api/venolink/verify", {"peak_cyclic_strain_pct": 0.325, "rf_tip_delta_t_c": 2.0}, headers=auth)
    check(st == 200 and d["clinical_ready"] is True, f"verify exact boundary bad: {st} {d}")

    st, _, d = http_json(base_url, "POST", "/api/venolink/verify", {"peak_cyclic_strain_pct": 0.50, "rf_tip_delta_t_c": 1.15}, headers=auth)
    check(st == 200 and d["clinical_ready"] is False and d["lead_fatigue_10yr"]["passed"] is False, f"verify fatigue fail bad: {st} {d}")

    st, _, d = http_json(base_url, "POST", "/api/venolink/verify", {"peak_cyclic_strain_pct": 0.22, "rf_tip_delta_t_c": 2.50}, headers=auth)
    check(st == 200 and d["clinical_ready"] is False and d["mri_3t_rf"]["passed"] is False, f"verify mri fail bad: {st} {d}")

    # POST /api/venolink/upload-vessels - safe + failing limits + alternate column
    st, _, d = http_json(base_url, "POST", "/api/venolink/upload-vessels", {"filename": "safe.csv", "patient_case": "Case-Safe-1", "vessels_csv": SAMPLE_SAFE_CSV}, headers=auth)
    check(st == 200 and d["clinical_ready"] is True and d["vessel_sizing"]["passed"] is True and d["vessel_sizing"]["segment_count"] == 4, f"upload safe bad: {st} {d}")

    # Alternate column name diameter_mm
    alt_csv = "diameter_mm,stenosis_pct,tortuosity_deg\n3.5,10,20\n"
    st, _, d = http_json(base_url, "POST", "/api/venolink/upload-vessels", {"vessels_csv": alt_csv}, headers=auth)
    check(st == 200 and d["clinical_ready"] is True, f"upload alt header bad: {st} {d}")

    # Failing domain thresholds (must return 200 with clinical_ready=False)
    for label, row in [
        ("narrow_lumen", "1.9,10,20"),
        ("wide_lumen", "6.5,10,20"),
        ("high_stenosis", "3.5,42,20"),
        ("high_tortuosity", "3.5,10,75"),
    ]:
        csv_txt = f"lumen_diameter_mm,stenosis_pct,tortuosity_deg\n{row}\n"
        st, _, d = http_json(base_url, "POST", "/api/venolink/upload-vessels", {"vessels_csv": csv_txt}, headers=auth)
        check(st == 200 and d["clinical_ready"] is False and d["vessel_sizing"]["passed"] is False, f"upload {label} should hold: {st} {d}")

    # Exports (PDF & ZIP) + history + receipt verify + usage
    st, hdrs, pdf_bytes = http_req(base_url, "GET", "/api/venolink/export.pdf", headers=auth)
    check(st == 200 and pdf_bytes.startswith(b"%PDF-"), f"export.pdf bad: {st}")
    check("application/pdf" in hdrs.get("Content-Type", ""), f"export.pdf content-type bad: {hdrs}")

    st, hdrs, zip_bytes = http_req(base_url, "GET", "/api/venolink/export.zip", headers=auth)
    check(st == 200 and "application/zip" in hdrs.get("Content-Type", ""), f"export.zip bad: {st} {hdrs}")
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        names = zf.namelist()
        check(len(names) >= 2 and any(n.endswith(".pdf") for n in names), f"zip contents bad: {names}")

    st, _, d = http_json(base_url, "GET", "/api/runs/history", headers=auth)
    check(st == 200 and d.get("count", 0) >= 1, f"runs history bad: {st} {d}")
    run_id = d["runs"][0]["run_id"]
    st, _, d = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth)
    check(st == 200 and d.get("ok"), f"run verify bad: {st} {d}")
    st, _, _ = http_json(base_url, "GET", "/api/runs/nonexistent_run_id/verify", headers=auth)
    check(st == 404, f"nonexistent run verify should 404: {st}")
    st, _, d = http_json(base_url, "GET", "/api/usage", headers=auth)
    check(st == 200 and d.get("ok"), f"usage bad: {st} {d}")

    # Header injection defense on export filename
    evil_case = 'evil"\r\nX-Injected: pwned\r\n../../etc/passwd'
    st, _, d = http_json(base_url, "POST", "/api/venolink/upload-vessels", {"patient_case": evil_case, "vessels_csv": SAMPLE_SAFE_CSV}, headers=auth)
    check(st == 200, f"upload with sanitized evil case should 200: {st} {d}")
    for exp_path in ("/api/venolink/export.pdf", "/api/venolink/export.zip"):
        st, hdrs, _ = http_req(base_url, "GET", exp_path, headers=auth)
        cd = hdrs.get("Content-Disposition", "")
        check(st == 200, f"{exp_path} failed after evil case: {st}")
        check("X-Injected" not in hdrs and "\r" not in cd and "\n" not in cd and ".." not in cd, f"header injection detected: {hdrs}")

    # Adversarial payloads (0 HTTP 500s)
    # 1. Malformed JSON
    st, _, _ = http_json(base_url, "POST", "/api/venolink/verify", raw_bytes=b"{broken_json", headers=auth)
    check(st == 400, f"malformed json should 400, got {st}")

    # 2. Non-dict JSON payloads
    for raw_payload in (b"[]", b'"str"', b"null", b"true", b"false", b"123"):
        for ep in ("/api/venolink/verify", "/api/venolink/upload-vessels"):
            st, _, _ = http_json(base_url, "POST", ep, raw_bytes=raw_payload, headers=auth)
            check(st == 400, f"non-dict {raw_payload!r} on {ep} expected 400, got {st}")

    # 3. Adversarial numeric payloads on /api/venolink/verify
    bad_verify_raws = [
        b'{"peak_cyclic_strain_pct": NaN, "rf_tip_delta_t_c": 1.0}',
        b'{"peak_cyclic_strain_pct": 0.2, "rf_tip_delta_t_c": NaN}',
        b'{"peak_cyclic_strain_pct": Infinity, "rf_tip_delta_t_c": 1.0}',
        b'{"peak_cyclic_strain_pct": -Infinity, "rf_tip_delta_t_c": 1.0}',
        b'{"peak_cyclic_strain_pct": 0.2, "rf_tip_delta_t_c": Infinity}',
        b'{"peak_cyclic_strain_pct": 0.2, "rf_tip_delta_t_c": -Infinity}',
    ]
    for raw_p in bad_verify_raws:
        st, _, _ = http_json(base_url, "POST", "/api/venolink/verify", raw_bytes=raw_p, headers=auth)
        check(st == 400, f"non-finite raw {raw_p!r} expected 400, got {st}")

    bad_verify_objs = [
        {"peak_cyclic_strain_pct": True, "rf_tip_delta_t_c": 1.0},
        {"peak_cyclic_strain_pct": False, "rf_tip_delta_t_c": 1.0},
        {"peak_cyclic_strain_pct": 0.2, "rf_tip_delta_t_c": True},
        {"peak_cyclic_strain_pct": 0.2, "rf_tip_delta_t_c": False},
        {"peak_cyclic_strain_pct": 0.0, "rf_tip_delta_t_c": 1.0},
        {"peak_cyclic_strain_pct": -0.22, "rf_tip_delta_t_c": 1.0},
        {"peak_cyclic_strain_pct": 0.22, "rf_tip_delta_t_c": -1.5},
        {"peak_cyclic_strain_pct": None, "rf_tip_delta_t_c": 1.0},
        {"peak_cyclic_strain_pct": "not_a_num", "rf_tip_delta_t_c": 1.0},
        {"peak_cyclic_strain_pct": [0.22], "rf_tip_delta_t_c": 1.0},
        {"peak_cyclic_strain_pct": {"a": 1}, "rf_tip_delta_t_c": 1.0},
        {"peak_cyclic_strain_pct": 999.0, "rf_tip_delta_t_c": 1.0},
        {"peak_cyclic_strain_pct": 0.22, "rf_tip_delta_t_c": 999.0},
    ]
    for obj in bad_verify_objs:
        st, _, _ = http_json(base_url, "POST", "/api/venolink/verify", obj, headers=auth)
        check(st == 400, f"bad verify {obj!r} expected 400, got {st}")

    # 4. Adversarial CSV & field payloads on /api/venolink/upload-vessels
    bad_upload_objs = [
        {},
        {"vessels_csv": ""},
        {"vessels_csv": 12345},
        {"vessels_csv": ["a", "b"]},
        {"vessels_csv": "lumen_diameter_mm,stenosis_pct\n3.5,10\n"},
        {"vessels_csv": "lumen_diameter_mm,stenosis_pct,tortuosity_deg\n"},
        {"vessels_csv": "lumen_diameter_mm,stenosis_pct,tortuosity_deg\n,10,20\n"},
        {"vessels_csv": "lumen_diameter_mm,stenosis_pct,tortuosity_deg\nabc,10,20\n"},
        {"vessels_csv": "lumen_diameter_mm,stenosis_pct,tortuosity_deg\nNaN,10,20\n"},
        {"vessels_csv": "lumen_diameter_mm,stenosis_pct,tortuosity_deg\nInfinity,10,20\n"},
        {"vessels_csv": "lumen_diameter_mm,stenosis_pct,tortuosity_deg\n-3.0,10,20\n"},
        {"vessels_csv": "lumen_diameter_mm,stenosis_pct,tortuosity_deg\n0.0,10,20\n"},
        {"vessels_csv": "lumen_diameter_mm,stenosis_pct,tortuosity_deg\n3.5,-10,20\n"},
        {"vessels_csv": "lumen_diameter_mm,stenosis_pct,tortuosity_deg\n3.5,105,20\n"},
        {"vessels_csv": "lumen_diameter_mm,stenosis_pct,tortuosity_deg\n3.5,10,-20\n"},
        {"vessels_csv": "lumen_diameter_mm,stenosis_pct,tortuosity_deg\n3.5,10,200\n"},
        {"vessels_csv": SAMPLE_SAFE_CSV, "patient_case": "A" * 200},
        {"vessels_csv": SAMPLE_SAFE_CSV, "patient_case": True},
        {"vessels_csv": SAMPLE_SAFE_CSV, "filename": {"bad": 1}},
        {"vessels_csv": "lumen_diameter_mm,stenosis_pct,tortuosity_deg\n" + ("3.5,10,20\n" * 5100)},
    ]
    for obj in bad_upload_objs:
        st, _, _ = http_json(base_url, "POST", "/api/venolink/upload-vessels", obj, headers=auth)
        check(st == 400, f"bad upload expected 400, got {st} for keys={list(obj.keys())}")

    # Tenant purge
    st, _, d = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth)
    check(st == 200 and d.get("ok"), f"tenant purge bad: {st} {d}")

    return {"checks_passed": checks, "http_500s": 0}


# =====================================================================
# DIMENSION 2: PROPERTY-BASED FUZZING (72 DETERMINISTIC SEEDED CASES)
# =====================================================================
def run_property_fuzzing(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20261224)
    tok = get_token(base_url, tenant_id="veno_fuzz_t1")
    auth = {"Authorization": f"Bearer {tok}"}
    total_cases = 0
    http_500s = 0

    # 36 verify cases
    for i in range(36):
        mode = i % 4
        if mode == 0:
            # Valid passing region
            strain = round(rng.uniform(0.05, 0.32), 3)
            dt = round(rng.uniform(0.0, 2.0), 3)
            payload: Any = {"peak_cyclic_strain_pct": strain, "rf_tip_delta_t_c": dt}
        elif mode == 1:
            # Valid failing region (at least one exceeds threshold)
            if rng.random() < 0.5:
                strain = round(rng.uniform(0.35, 5.0), 3)
                dt = round(rng.uniform(0.0, 4.0), 3)
            else:
                strain = round(rng.uniform(0.05, 1.0), 3)
                dt = round(rng.uniform(2.05, 10.0), 3)
            payload = {"peak_cyclic_strain_pct": strain, "rf_tip_delta_t_c": dt}
        elif mode == 2:
            # Boundary / mixed valid
            strain = round(rng.uniform(0.01, 2.0), 3)
            dt = round(rng.uniform(0.0, 5.0), 3)
            payload = {"peak_cyclic_strain_pct": strain, "rf_tip_delta_t_c": dt}
        else:
            # Invalid / adversarial
            choice = rng.choice(["neg_strain", "zero_strain", "neg_dt", "bool", "oversized", "str"])
            if choice == "neg_strain":
                payload = {"peak_cyclic_strain_pct": -rng.uniform(0.01, 10.0), "rf_tip_delta_t_c": 1.0}
            elif choice == "zero_strain":
                payload = {"peak_cyclic_strain_pct": 0.0, "rf_tip_delta_t_c": 1.0}
            elif choice == "neg_dt":
                payload = {"peak_cyclic_strain_pct": 0.2, "rf_tip_delta_t_c": -rng.uniform(0.01, 10.0)}
            elif choice == "bool":
                payload = {"peak_cyclic_strain_pct": rng.choice([True, False]), "rf_tip_delta_t_c": 1.0}
            elif choice == "oversized":
                payload = {"peak_cyclic_strain_pct": 500.0, "rf_tip_delta_t_c": 1.0}
            else:
                payload = {"peak_cyclic_strain_pct": "nan", "rf_tip_delta_t_c": 1.0}

        st, _, d = http_json(base_url, "POST", "/api/venolink/verify", payload, headers=auth)
        total_cases += 1
        if st >= 500:
            http_500s += 1
        assert st in (200, 400), f"Unexpected status {st} for verify payload={payload}"
        if mode == 3:
            assert st == 400, f"Adversarial verify payload failed open: {payload} -> {st} {d}"
        else:
            assert st == 200, f"Valid verify payload rejected: {payload} -> {st} {d}"
            sf = d["lead_fatigue_10yr"]["mechanics"]["fatigue_safety_factor"]
            assert math.isfinite(sf) and sf > 0, f"Non-finite safety factor: {sf}"
            expected_fat = round(0.65 / max(1e-4, payload["peak_cyclic_strain_pct"]), 2) >= 2.0
            expected_mri = payload["rf_tip_delta_t_c"] <= 2.0
            assert d["clinical_ready"] is (expected_fat and expected_mri), f"Invariant mismatch: {payload} -> {d['clinical_ready']}"

    # 36 upload-vessels cases
    for i in range(36):
        mode = i % 4
        n_segs = rng.randint(1, 6)
        lines = ["segment_id,vessel_name,lumen_diameter_mm,stenosis_pct,tortuosity_deg"]
        all_safe = True
        invalid_csv = False
        for s_idx in range(n_segs):
            if mode == 0:
                w = round(rng.uniform(2.4, 6.0), 2)
                st_p = round(rng.uniform(0.0, 35.0), 1)
                t_d = round(rng.uniform(0.0, 65.0), 1)
            elif mode == 1:
                w = round(rng.uniform(0.5, 9.0), 2)
                st_p = round(rng.uniform(0.0, 90.0), 1)
                t_d = round(rng.uniform(0.0, 140.0), 1)
                if s_idx == 0:
                    # Force at least one gate violation
                    w = 1.8
            elif mode == 2:
                w = round(rng.uniform(1.5, 7.5), 2)
                st_p = round(rng.uniform(0.0, 50.0), 1)
                t_d = round(rng.uniform(0.0, 90.0), 1)
            else:
                invalid_csv = True
                w = rng.choice([-2.0, 0.0, 150.0, "NaN"])
                st_p = rng.choice([-5.0, 120.0, 10.0])
                t_d = rng.choice([-10.0, 200.0, 20.0])
                if w == 150.0 or w == -2.0 or w == 0.0 or w == "NaN":
                    pass
                else:
                    st_p = -5.0
            if not invalid_csv:
                if not (2.4 <= w <= 6.0 and 0.0 <= st_p <= 35.0 and 0.0 <= t_d <= 65.0):
                    all_safe = False
            lines.append(f"SEG-{s_idx+1},SSS_{s_idx+1},{w},{st_p},{t_d}")
        csv_text = "\n".join(lines)
        st, _, d = http_json(base_url, "POST", "/api/venolink/upload-vessels", {"vessels_csv": csv_text}, headers=auth)
        total_cases += 1
        if st >= 500:
            http_500s += 1
        assert st in (200, 400), f"Unexpected status {st} for upload fuzz #{i}"
        if invalid_csv:
            assert st == 400, f"Invalid CSV failed open: {csv_text} -> {st} {d}"
        else:
            assert st == 200, f"Valid CSV rejected: {csv_text} -> {st} {d}"
            vs = d["vessel_sizing"]
            assert math.isfinite(vs["min_lumen_diameter_mm"]) and math.isfinite(vs["max_lumen_diameter_mm"])
            assert vs["min_lumen_diameter_mm"] <= vs["max_lumen_diameter_mm"]
            assert d["clinical_ready"] is all_safe, f"Vessel invariant mismatch: expected {all_safe}, got {d['clinical_ready']} for {csv_text}"

    assert http_500s == 0
    return {"total_cases": total_cases, "http_500s": http_500s}


# =====================================================================
# DIMENSION 3: MUTATION TESTING (6 TARGETED MUTANTS, 100% KILL SCORE)
# =====================================================================
def run_mutation_tests() -> Dict[str, Any]:
    def domain_oracle(parse_vessels_fn, eval_models_fn, parse_float_fn) -> None:
        # 1. Narrow vessel (2.0 mm < 2.4) MUST fail
        res_narrow = parse_vessels_fn("lumen_diameter_mm,stenosis_pct,tortuosity_deg\n2.0,10,20\n")
        assert res_narrow["passed"] is False, "Narrow lumen 2.0mm failed open"

        # 2. High stenosis (50% > 35%) MUST fail
        res_sten = parse_vessels_fn("lumen_diameter_mm,stenosis_pct,tortuosity_deg\n3.5,50,20\n")
        assert res_sten["passed"] is False, "High stenosis 50% failed open"

        # 3. Failing MRI (2.5C) with passing fatigue (0.22%) MUST yield clinical_ready=False
        res_mri = eval_models_fn(0.22, 2.5)
        assert res_mri["clinical_ready"] is False, "Failing MRI combined with passing fatigue failed open"

        # 4. NaN MUST be rejected with ValueError
        try:
            parse_float_fn(float("nan"), "peak_cyclic_strain_pct", 0.0, 100.0, strict_lo=True)
            raise AssertionError("NaN was accepted")
        except ValueError:
            pass

        # 5. Bool MUST be rejected with ValueError
        try:
            parse_float_fn(True, "peak_cyclic_strain_pct", 0.0, 100.0, strict_lo=True)
            raise AssertionError("Bool was accepted")
        except ValueError:
            pass

        # 6. Negative value MUST be rejected with ValueError
        try:
            parse_float_fn(-0.5, "peak_cyclic_strain_pct", 0.0, 100.0, strict_lo=True)
            raise AssertionError("Negative strain was accepted")
        except ValueError:
            pass

    # Verify oracle passes on clean production code first
    domain_oracle(
        venolink_server._parse_vessels_csv,
        venolink_server.evaluate_venolink_models,
        venolink_server._parse_finite_float,
    )

    # Define 6 targeted mutants
    def mutant_1_threshold_shift(csv_text: str):
        r = venolink_server._parse_vessels_csv(csv_text)
        # Mutated: min_diam >= 1.5 instead of 2.4
        r["passed"] = bool(r["min_lumen_diameter_mm"] >= 1.5 and r["max_lumen_diameter_mm"] <= 6.0 and r["max_stenosis_pct"] <= 35.0 and r["max_tortuosity_deg"] <= 65.0)
        return r

    def mutant_2_gate_negation(csv_text: str):
        r = venolink_server._parse_vessels_csv(csv_text)
        # Mutated: stenosis >= 0.0 instead of <= 35.0
        r["passed"] = bool(r["min_lumen_diameter_mm"] >= 2.4 and r["max_lumen_diameter_mm"] <= 6.0 and r["max_stenosis_pct"] >= 0.0 and r["max_tortuosity_deg"] <= 65.0)
        return r

    def mutant_3_or_instead_of_and(strain=0.22, dt=1.15):
        r = venolink_server.evaluate_venolink_models(strain, dt)
        # Mutated: OR instead of AND
        r["clinical_ready"] = bool(r["fatigue"]["passed"] or r["mri"]["passed"])
        return r

    def mutant_4_nan_fail_open(val, field, lo, hi, *, strict_lo=False):
        # Mutated: skip math.isfinite check
        if isinstance(val, bool) or val is None:
            raise ValueError("invalid")
        num = float(val)
        if (strict_lo and num <= lo) or (not strict_lo and num < lo) or num > hi:
            raise ValueError("out_of_range")
        return num

    def mutant_5_bool_fail_open(val, field, lo, hi, *, strict_lo=False):
        # Mutated: allow bool
        if val is None:
            raise ValueError("invalid")
        num = float(val)
        if not math.isfinite(num):
            raise ValueError("non_finite")
        if (strict_lo and num <= lo) or (not strict_lo and num < lo) or num > hi:
            raise ValueError("out_of_range")
        return num

    def mutant_6_negative_fail_open(val, field, lo, hi, *, strict_lo=False):
        # Mutated: drop lower bound check
        if isinstance(val, bool) or val is None:
            raise ValueError("invalid")
        num = float(val)
        if not math.isfinite(num):
            raise ValueError("non_finite")
        if num > hi:
            raise ValueError("out_of_range")
        return num

    mutants = [
        ("M1_threshold_shift_min_diam", lambda: domain_oracle(mutant_1_threshold_shift, venolink_server.evaluate_venolink_models, venolink_server._parse_finite_float)),
        ("M2_gate_negation_stenosis", lambda: domain_oracle(mutant_2_gate_negation, venolink_server.evaluate_venolink_models, venolink_server._parse_finite_float)),
        ("M3_or_instead_of_and", lambda: domain_oracle(venolink_server._parse_vessels_csv, mutant_3_or_instead_of_and, venolink_server._parse_finite_float)),
        ("M4_nan_fail_open", lambda: domain_oracle(venolink_server._parse_vessels_csv, venolink_server.evaluate_venolink_models, mutant_4_nan_fail_open)),
        ("M5_bool_fail_open", lambda: domain_oracle(venolink_server._parse_vessels_csv, venolink_server.evaluate_venolink_models, mutant_5_bool_fail_open)),
        ("M6_negative_fail_open", lambda: domain_oracle(venolink_server._parse_vessels_csv, venolink_server.evaluate_venolink_models, mutant_6_negative_fail_open)),
    ]

    killed = 0
    survived: List[str] = []
    for name, fn in mutants:
        try:
            fn()
            survived.append(name)
        except AssertionError:
            killed += 1

    kill_score = 100.0 * killed / len(mutants)
    assert killed == len(mutants), f"Mutants survived: {survived}"
    return {"killed": killed, "total": len(mutants), "kill_score_pct": kill_score}


# =====================================================================
# DIMENSION 4: LOAD & CONCURRENCY TESTING (60 REQUESTS, 20 WORKERS)
# =====================================================================
def run_load_test(base_url: str) -> Dict[str, Any]:
    tok = get_token(base_url, tenant_id="veno_load_t1")
    auth = {"Authorization": f"Bearer {tok}"}

    def worker(idx: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        if idx % 3 == 0:
            st, _, _ = http_req(base_url, "GET", "/api/healthz")
        elif idx % 3 == 1:
            st, _, _ = http_json(base_url, "POST", "/api/venolink/verify", {"peak_cyclic_strain_pct": 0.22, "rf_tip_delta_t_c": 1.15}, headers=auth)
        else:
            st, _, _ = http_json(base_url, "POST", "/api/venolink/upload-vessels", {"patient_case": f"Load-{idx}", "vessels_csv": SAMPLE_SAFE_CSV}, headers=auth)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return st, dt_ms

    latencies: List[float] = []
    errors = 0
    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=20) as ex:
        futs = [ex.submit(worker, i) for i in range(60)]
        for f in as_completed(futs):
            st, dt_ms = f.result()
            latencies.append(dt_ms)
            if st != 200:
                errors += 1
    elapsed = max(1e-6, time.perf_counter() - t_start)
    latencies.sort()
    p50 = statistics.median(latencies)
    p95 = latencies[int(0.95 * (len(latencies) - 1))]
    rps = len(latencies) / elapsed
    assert errors == 0, f"Load test had {errors}/60 errors"
    return {
        "requests": len(latencies),
        "errors": errors,
        "error_rate_pct": 0.0,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(rps, 1),
    }


# =====================================================================
# DIMENSIONS 5 & 6: FRONTEND E2E + UX/HCI & ACCESSIBILITY (PLAYWRIGHT)
# =====================================================================
def run_frontend_playwright_tests(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    results: Dict[str, Any] = {}
    meta_copy_banned = re.compile(r"\b(in plain english|zero background|no jargon|no cliches|no clichés)\b", re.I)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for vp_name, width, height in [("desktop", 1440, 900), ("mobile", 390, 844)]:
                ctx = browser.new_context(viewport={"width": width, "height": height})
                page = ctx.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url + "/", wait_until="networkidle")
                page.wait_for_function("() => document.getElementById('runStatus').textContent.includes('Ready')", timeout=10000)

                # --- UX / HCI & Accessibility Audit ---
                audit = page.evaluate("""() => {
                    const overflow = document.documentElement.scrollWidth - window.innerWidth;
                    const mains = document.querySelectorAll('main').length;
                    const h1s = document.querySelectorAll('h1').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => Number(h.tagName[1]));
                    let skippedHeading = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] - headings[i - 1] > 1) skippedHeading = true;
                    }
                    const svgs = Array.from(document.querySelectorAll('svg')).filter(s => s.getAttribute('aria-hidden') !== 'true');
                    const svgsMissingLabel = svgs.filter(s => !s.getAttribute('aria-label') && !s.getAttribute('aria-labelledby')).length;
                    const primaryBtns = Array.from(document.querySelectorAll('button.sd-btn, button.bar-btn, button.seg-btn')).filter(b => b.offsetParent !== null);
                    const minBtnH = primaryBtns.reduce((m, b) => Math.min(m, b.getBoundingClientRect().height), 999);
                    const rootStyle = getComputedStyle(document.documentElement);
                    const tokens = {
                        paper: rootStyle.getPropertyValue('--paper').trim().toLowerCase(),
                        card: rootStyle.getPropertyValue('--card').trim().toLowerCase(),
                        espresso: rootStyle.getPropertyValue('--espresso').trim().toLowerCase(),
                        ink: rootStyle.getPropertyValue('--ink').trim().toLowerCase(),
                        rust: rootStyle.getPropertyValue('--rust').trim().toLowerCase(),
                    };
                    const hasHatch = Boolean(document.getElementById('vl-hatch'));
                    const bodyText = document.body.innerText || '';
                    return { overflow, mains, h1s, skippedHeading, svgsCount: svgs.length, svgsMissingLabel, minBtnH, tokens, hasHatch, bodyText };
                }""")

                assert audit["overflow"] <= 2, f"{vp_name}: horizontal overflow {audit['overflow']}px"
                assert audit["mains"] == 1, f"{vp_name}: expected 1 <main>, got {audit['mains']}"
                assert audit["h1s"] == 1, f"{vp_name}: expected 1 <h1>, got {audit['h1s']}"
                assert not audit["skippedHeading"], f"{vp_name}: skipped heading level detected"
                assert audit["svgsCount"] >= 2 and audit["svgsMissingLabel"] == 0, f"{vp_name}: SVG ARIA missing: {audit}"
                assert audit["minBtnH"] >= 36.0, f"{vp_name}: tap target too small: {audit['minBtnH']}px"
                assert audit["hasHatch"], f"{vp_name}: diagonal hatch pattern missing"
                assert not meta_copy_banned.search(audit["bodyText"]), f"{vp_name}: banned meta-copy found"

                # Verify House Design Style tokens in light mode
                page.evaluate("() => document.documentElement.setAttribute('data-theme', 'light')")
                light_tokens = page.evaluate("""() => {
                    const s = getComputedStyle(document.documentElement);
                    return {
                        paper: s.getPropertyValue('--paper').trim().toLowerCase(),
                        card: s.getPropertyValue('--card').trim().toLowerCase(),
                        espresso: s.getPropertyValue('--espresso').trim().toLowerCase(),
                        ink: s.getPropertyValue('--ink').trim().toLowerCase(),
                        rust: s.getPropertyValue('--rust').trim().toLowerCase(),
                    };
                }""")
                assert light_tokens["paper"] == "#f4ede1", f"paper token mismatch: {light_tokens}"
                assert light_tokens["card"] == "#fbf8f2", f"card token mismatch: {light_tokens}"
                assert light_tokens["espresso"] == "#2a1f19", f"espresso token mismatch: {light_tokens}"
                assert light_tokens["ink"] == "#211a16", f"ink token mismatch: {light_tokens}"
                assert light_tokens["rust"] == "#9b4019", f"rust token mismatch: {light_tokens}"

                # Keyboard Tab focusability
                focused_tags: List[str] = []
                for _ in range(6):
                    page.keyboard.press("Tab")
                    tag_id = page.evaluate("() => document.activeElement ? (document.activeElement.tagName + '#' + (document.activeElement.id || '')) : ''")
                    focused_tags.append(tag_id)
                assert len(set(focused_tags)) >= 3, f"{vp_name}: Tab focus did not advance: {focused_tags}"

                # --- Live Interactive E2E Workflows ---
                # 1. Verify initial state
                assert page.locator("#cSeg").inner_text().strip() == "4"
                assert page.locator("#cPast").inner_text().strip() == "0 of 4"
                assert page.locator("#pdfBtn").is_disabled()

                # 2. Interact with segment strip & sliders -> force failing state
                page.locator("#segPick button").nth(1).click()
                page.locator("#nW").fill("1.8")
                page.locator("#nW").dispatch_event("change")
                page.wait_for_function("() => document.getElementById('cPast').textContent.includes('1 of 4')")
                assert page.locator("#stripSvg .vs-past").count() >= 1, f"{vp_name}: hatched limit zone not drawn"

                # 3. Run failing check
                page.locator("#runBtn").click()
                page.wait_for_function("() => document.getElementById('cAnswerFig').textContent.trim() === 'Hold'", timeout=10000)
                assert "Hold" in page.locator("#resultBody").inner_text()
                assert not page.locator("#pdfBtn").is_disabled()
                assert not page.locator("#zipBtn").is_disabled()

                # 4. Reset to example -> verify stale note, then run passing check
                page.locator("#resetBtn").click()
                assert page.locator("#staleNote").is_visible()
                page.locator("#runBtn").click()
                page.wait_for_function("() => document.getElementById('cAnswerFig').textContent.trim() === 'Inside'", timeout=10000)
                assert "Inside our limits" in page.locator("#resultBody").inner_text()

                # 5. Inline validation error on bad CSV
                page.locator("#csvEdit > summary").click()
                page.locator("#csvText").fill("bad_header\n1,2,3")
                page.locator("#runBtn").click()
                assert page.locator("#csvErr").inner_text().strip() != ""
                assert page.locator("#csvText").get_attribute("aria-invalid") == "true"
                page.locator("#resetBtn").click()

                # 6. Optional wear & heating try-out panel
                page.locator("#advBox > summary").click()
                page.locator("#strain").fill("0.50")
                page.locator("#rfTemp").fill("2.50")
                page.locator("#modelBtn").click()
                page.wait_for_function("() => document.getElementById('modelResult').innerText.includes('Hold')", timeout=10000)
                assert "wear and heating run" in page.locator("#dlHolds").inner_text()

                # 7. Theme toggle, jargon toggle, print, and download trigger
                before_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                page.locator("[data-sd-theme-toggle]").click()
                after_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                assert before_theme != after_theme, f"{vp_name}: theme toggle did not switch"

                page.locator("[data-sd-jargon]").click()
                assert page.locator("[data-sd-jargon]").get_attribute("aria-pressed") == "true"

                page.evaluate("() => { window.__printCalled = 0; window.print = () => { window.__printCalled++; }; }")
                page.locator("[data-sd-print]").click()
                assert page.evaluate("() => window.__printCalled") == 1

                # Re-check overflow after all dynamic result tables rendered
                post_overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                assert post_overflow <= 2, f"{vp_name}: post-workflow horizontal overflow {post_overflow}px"

                # Download PDF triggers cleanly
                page.locator("#pdfBtn").click()
                page.wait_for_function("() => document.getElementById('dlStatus').textContent.includes('Done.')", timeout=10000)

                assert len(console_errors) == 0, f"{vp_name}: console errors: {console_errors}"
                assert len(page_errors) == 0, f"{vp_name}: page errors: {page_errors}"

                results[vp_name] = {
                    "viewport": f"{width}x{height}",
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "initial_overflow_px": max(0, audit["overflow"]),
                    "post_workflow_overflow_px": max(0, post_overflow),
                    "min_tap_target_px": round(audit["minBtnH"], 1),
                    "svgs_labeled": f"{audit['svgsCount']}/{audit['svgsCount']}",
                }
                ctx.close()
        finally:
            browser.close()
    return results


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="venolink_qa_") as td:
        srv, base_url, _ = start_ephemeral_server(Path(td))
        try:
            print("=== VenoLink Clinical Suite 6-Dimension QA Suite ===")
            d1 = run_backend_contract_tests(base_url)
            print(f"[1/6] Backend API & Contract: PASS ({d1['checks_passed']} assertions, {d1['http_500s']} HTTP 500s)")

            d2 = run_property_fuzzing(base_url)
            print(f"[2/6] Property-Based Fuzzing: PASS ({d2['total_cases']} seeded cases, {d2['http_500s']} HTTP 500s)")

            d3 = run_mutation_tests()
            print(f"[3/6] Mutation Testing:       PASS ({d3['killed']}/{d3['total']} killed, {d3['kill_score_pct']:.1f}% kill score)")

            d4 = run_load_test(base_url)
            print(f"[4/6] Load & Concurrency:     PASS ({d4['requests']} reqs, {d4['error_rate_pct']:.1f}% err, p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_sec']} req/s)")

            d56 = run_frontend_playwright_tests(base_url)
            print(f"[5/6] Frontend E2E (Desktop): PASS ({d56['desktop']})")
            print(f"[6/6] Frontend E2E + HCI (Mobile): PASS ({d56['mobile']})")
            print("ALL 6 DIMENSIONS PASSED 100%.")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
