"""Comprehensive 6-Dimension QA, Security, Property, Mutation, Load & Playwright HCI Suite
for Standalone Product: neuroreimburse-pro (NeuroReimburse & Payer OS).

Run directly:
    python tests/products/test_neuroreimburse-pro_full_suite.py
"""
from __future__ import annotations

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

from products._shared_saas import build_standalone_product_server  # noqa: F401
import importlib.util

# Load products/neuroreimburse-pro/server.py as a module (directory has a hyphen)
_SERVER_PATH = FACTORY_ROOT / "products" / "neuroreimburse-pro" / "server.py"
_spec = importlib.util.spec_from_file_location("neuroreimburse_pro_server", _SERVER_PATH)
assert _spec and _spec.loader
nr_server = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nr_server)


# Always bypass local system proxies for 127.0.0.1 loopback traffic
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

SAMPLE_SAFE_CSV = "\n".join([
    "claim_id,cpt_code,icd10_code,payer,billed_usd,paid_usd,status",
    "CLM-101,61867,G12.21,Medicare_MAC,44500,42100,approved",
    "CLM-102,61867,G12.21,Medicare_MAC,44500,42100,approved",
    "CLM-103,95970,G12.21,UnitedHealthcare,3800,3420,approved",
    "CLM-104,61867,G82.50,Anthem_BCBS,44500,41800,approved",
    "CLM-105,61867,G82.50,Cigna,44500,0,denied",
    "CLM-106,95970,G82.50,Medicare_MAC,3800,3650,approved",
])

SAMPLE_HIGH_DENIAL_CSV = "\n".join([
    "claim_id,cpt_code,icd10_code,payer,billed_usd,paid_usd,status",
    "CLM-201,61867,G12.21,Medicare_MAC,44500,42100,approved",
    "CLM-202,61867,G12.21,Aetna,44500,0,denied",
    "CLM-203,95970,G12.21,UnitedHealthcare,3800,0,denied",
    'CLM-204,61867,G82.50,"Blue Cross, Inc.",44500,0,denied',
    "CLM-205,61867,G82.50,Cigna,44500,41200,approved",
    "CLM-206,95970,G82.50,Medicare_MAC,3800,3650,approved",
])

SAMPLE_ZERO_PAID_CSV = "\n".join([
    "claim_id,cpt_code,payer,billed_usd,paid_usd,status",
    "CLM-301,61867,Medicare_MAC,44500,0,approved",
    "CLM-302,61867,Cigna,44500,0,approved",
])


def _http_raw(
    base_url: str,
    method: str,
    path: str,
    raw_body: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 15.0,
) -> Tuple[int, Dict[str, str], bytes]:
    req_headers = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(
        f"{base_url}{path}",
        data=raw_body,
        headers=req_headers,
        method=method,
    )
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()), exc.read()


def _http_json(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    token: str | None = None,
    timeout: float = 15.0,
) -> Tuple[int, Dict[str, str], Any]:
    headers: Dict[str, str] = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    raw = json.dumps(body).encode("utf-8") if body is not None else None
    st, hdrs, data = _http_raw(base_url, method, path, raw_body=raw, headers=headers, timeout=timeout)
    try:
        parsed = json.loads(data.decode("utf-8"))
    except Exception:
        parsed = data.decode("utf-8", errors="replace")
    return st, hdrs, parsed


def _get_token(base_url: str, tenant_id: str = "t_nr_suite") -> str:
    st, _, d = _http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": tenant_id, "actor": "qa@neuroreimburse.test", "role": "founder"},
    )
    assert st == 201 and d.get("token"), f"Token issue failed: {st} {d}"
    return str(d["token"])


class LiveServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="nr_pro_suite_")
        self.data_dir = Path(self._tmp.name)
        self.srv = nr_server.build_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=5.0)
        self._tmp.cleanup()


# ============================================================================
# DIMENSION 1: BACKEND API & CONTRACT TESTS
# ============================================================================
def run_backend_api_contract_tests(base_url: str, srv: Any) -> Dict[str, Any]:
    checks = 0

    # Verify queue size hardening
    assert getattr(srv, "request_queue_size", 0) >= 128, (
        f"Expected request_queue_size >= 128, got {getattr(srv, 'request_queue_size', None)}"
    )
    checks += 1

    # 1. Public UI & meta endpoints
    for p in ("/", "/app"):
        st, hdrs, raw = _http_raw(base_url, "GET", p)
        assert st == 200, f"GET {p} returned {st}"
        assert b"NeuroReimburse" in raw, f"GET {p} missing NeuroReimburse title"
        checks += 1

    st, _, d = _http_json(base_url, "GET", "/api/healthz")
    assert st == 200 and d.get("status") == "ok" and d.get("product") == "neuroreimburse-pro"
    checks += 1

    st, _, d = _http_json(base_url, "GET", "/api/pricing")
    assert st == 200 and d.get("ok") is True and len(d.get("tiers", [])) == 2
    checks += 1

    # 2. Auth guards (401 without token)
    for m, p, b in [
        ("POST", "/api/reimburse/model", {}),
        ("POST", "/api/reimburse/upload-claims", {"claims_csv": SAMPLE_SAFE_CSV}),
        ("GET", "/api/reimburse/export.pdf", None),
        ("GET", "/api/reimburse/export.zip", None),
    ]:
        st, _, _ = _http_json(base_url, m, p, b)
        assert st == 401, f"Unauthenticated {m} {p} expected 401, got {st}"
        checks += 1

    # 3. Register & login flow
    st, _, reg = _http_json(
        base_url,
        "POST",
        "/api/auth/register",
        {"email": "coder@hospital.org", "password": "strongpassword123"},
    )
    assert st == 201 and reg.get("token"), f"Register failed: {st} {reg}"
    checks += 1

    st, _, log = _http_json(
        base_url,
        "POST",
        "/api/auth/login",
        {"email": "coder@hospital.org", "password": "strongpassword123"},
    )
    assert st == 200 and log.get("token"), f"Login failed: {st} {log}"
    checks += 1

    tok = _get_token(base_url, "tenant_contract_fresh")

    # 4. Export before any run -> 404
    for ep in ("/api/reimburse/export.pdf", "/api/reimburse/export.zip"):
        st, _, d = _http_json(base_url, "GET", ep, token=tok)
        assert st == 404 and d.get("ok") is False, f"Expected 404 on {ep}, got {st} {d}"
        checks += 1

    # 5. POST /api/reimburse/model happy & fail paths
    st, _, d = _http_json(
        base_url,
        "POST",
        "/api/reimburse/model",
        {
            "device_name": "VenoLink Stent-16",
            "fda_breakthrough_designated": True,
            "existing_cpt_category_i": True,
            "device_asp_usd": 34000.0,
            "ms_drg_base_payment_usd": 42000.0,
            "prior_auth_denial_rate_pct": 18.0,
            "regions_included": 4,
        },
        token=tok,
    )
    assert st == 200 and d["ok"] is True and d["market_access_ready"] is True
    assert d["payer_coding"]["passed"] is True
    checks += 1

    # Underwater DRG
    st, _, d = _http_json(
        base_url,
        "POST",
        "/api/reimburse/model",
        {
            "device_name": "Underwater Implant",
            "fda_breakthrough_designated": False,
            "existing_cpt_category_i": True,
            "device_asp_usd": 46000.0,
            "ms_drg_base_payment_usd": 42000.0,
            "prior_auth_denial_rate_pct": 10.0,
        },
        token=tok,
    )
    assert st == 200 and d["market_access_ready"] is False
    assert any("UNDERWATER_DRG" in v for v in d["payer_coding"]["violations"])
    checks += 1

    # Valley of death (no Cat I CPT and no Breakthrough/TCET)
    st, _, d = _http_json(
        base_url,
        "POST",
        "/api/reimburse/model",
        {
            "device_name": "NoCode Lead",
            "fda_breakthrough_designated": False,
            "existing_cpt_category_i": False,
            "device_asp_usd": 10000.0,
            "ms_drg_base_payment_usd": 42000.0,
            "prior_auth_denial_rate_pct": 10.0,
        },
        token=tok,
    )
    assert st == 200 and d["market_access_ready"] is False
    assert any("REIMBURSEMENT_VALLEY_OF_DEATH" in v for v in d["payer_coding"]["violations"])
    checks += 1

    # High prior auth denial > 35%
    st, _, d = _http_json(
        base_url,
        "POST",
        "/api/reimburse/model",
        {
            "device_name": "HighDenial Lead",
            "device_asp_usd": 20000.0,
            "ms_drg_base_payment_usd": 42000.0,
            "prior_auth_denial_rate_pct": 42.0,
        },
        token=tok,
    )
    assert st == 200 and d["market_access_ready"] is False
    assert any("PRIOR_AUTH_BOTTLENECK" in v for v in d["payer_coding"]["violations"])
    checks += 1

    # 6. POST /api/reimburse/upload-claims happy & fail paths
    st, _, d = _http_json(
        base_url,
        "POST",
        "/api/reimburse/upload-claims",
        {
            "filename": "safe_batch.csv",
            "device_name": "DBS Lead Safe",
            "claims_csv": SAMPLE_SAFE_CSV,
            "device_asp_usd": 34000,
            "ms_drg_base_payment_usd": 42000,
        },
        token=tok,
    )
    assert st == 200 and d["ok"] is True and d["market_access_ready"] is True
    assert d["claims_audit"]["claim_count"] == 6 and d["claims_audit"]["denied_claims"] == 1
    assert d["claims_audit"]["passed"] is True
    checks += 1

    st, _, d = _http_json(
        base_url,
        "POST",
        "/api/reimburse/upload-claims",
        {
            "filename": "high_denial.csv",
            "device_name": "DBS Lead High Denial",
            "claims_csv": SAMPLE_HIGH_DENIAL_CSV,
        },
        token=tok,
    )
    assert st == 200 and d["market_access_ready"] is False and d["claims_audit"]["passed"] is False
    assert d["claims_audit"]["denied_claims"] == 3 and d["claims_audit"]["denial_rate_pct"] == 50.0
    checks += 1

    st, _, d = _http_json(
        base_url,
        "POST",
        "/api/reimburse/upload-claims",
        {"claims_csv": SAMPLE_ZERO_PAID_CSV},
        token=tok,
    )
    assert st == 200 and d["market_access_ready"] is False and d["claims_audit"]["passed"] is False
    checks += 1

    # 7. Export PDF & ZIP + Filename Sanitization against CRLF / Path Traversal / Quotes
    evil_name = '../../../etc/passwd"\r\nX-Injected: evil; <script>alert(1)</script>'
    st, _, d = _http_json(
        base_url,
        "POST",
        "/api/reimburse/upload-claims",
        {"device_name": evil_name, "claims_csv": SAMPLE_SAFE_CSV},
        token=tok,
    )
    assert st == 200 and d["ok"] is True
    checks += 1

    auth_hdr = {"Authorization": f"Bearer {tok}"}
    st, hdrs, pdf_bytes = _http_raw(base_url, "GET", "/api/reimburse/export.pdf", headers=auth_hdr)
    assert st == 200 and pdf_bytes.startswith(b"%PDF"), f"Invalid PDF export: {st}"
    cd_pdf = hdrs.get("Content-Disposition", "")
    assert "X-Injected" not in hdrs, "CRLF header injection occurred!"
    m_pdf = re.match(r'^attachment; filename="([a-z0-9_.-]+)"$', cd_pdf)
    assert m_pdf and ".." not in m_pdf.group(1) and m_pdf.group(1).endswith(".pdf"), f"Unsanitized PDF filename: {cd_pdf!r}"
    checks += 1

    st, hdrs, zip_bytes = _http_raw(base_url, "GET", "/api/reimburse/export.zip", headers=auth_hdr)
    assert st == 200 and zip_bytes.startswith(b"PK"), f"Invalid ZIP export: {st}"
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        assert len(zf.namelist()) >= 2, f"ZIP archive unexpectedly sparse: {zf.namelist()}"
    cd_zip = hdrs.get("Content-Disposition", "")
    m_zip = re.match(r'^attachment; filename="([a-z0-9_.-]+)"$', cd_zip)
    assert m_zip and ".." not in m_zip.group(1) and m_zip.group(1).endswith(".zip"), f"Unsanitized ZIP filename: {cd_zip!r}"
    checks += 1

    # 8. Adversarial & Malformed Payloads — ZERO HTTP 500s, ZERO fail-open!
    # Malformed JSON syntax
    for ep in ("/api/reimburse/model", "/api/reimburse/upload-claims"):
        st, _, _ = _http_raw(base_url, "POST", ep, raw_body=b"{not-valid-json", headers=auth_hdr)
        assert st == 400, f"Malformed JSON on {ep} expected 400, got {st}"
        checks += 1

    # Non-dict JSON payloads (list, string, int, bool, null)
    for raw_payload in (b"[]", b'"hello"', b"123", b"true", b"null"):
        for ep in ("/api/reimburse/model", "/api/reimburse/upload-claims"):
            st, _, _ = _http_raw(base_url, "POST", ep, raw_body=raw_payload, headers=auth_hdr)
            assert st == 400, f"Non-dict JSON {raw_payload!r} on {ep} expected 400, got {st}"
            checks += 1

    # NaN / Infinity / bool / negative / out-of-range on /api/reimburse/model
    bad_model_raws = [
        b'{"device_asp_usd": NaN}',
        b'{"device_asp_usd": Infinity}',
        b'{"device_asp_usd": -Infinity}',
        b'{"ms_drg_base_payment_usd": NaN}',
        b'{"ms_drg_base_payment_usd": Infinity}',
        b'{"prior_auth_denial_rate_pct": NaN}',
        b'{"prior_auth_denial_rate_pct": Infinity}',
        b'{"device_asp_usd": "nan"}',
        b'{"device_asp_usd": "inf"}',
        b'{"device_asp_usd": true}',
        b'{"device_asp_usd": false}',
        b'{"ms_drg_base_payment_usd": true}',
        b'{"prior_auth_denial_rate_pct": false}',
        b'{"regions_included": true}',
        b'{"regions_included": 0}',
        b'{"regions_included": -3}',
        b'{"regions_included": 2.5}',
        b'{"regions_included": "abc"}',
        b'{"device_asp_usd": -5000}',
        b'{"device_asp_usd": 0}',
        b'{"ms_drg_base_payment_usd": -1}',
        b'{"prior_auth_denial_rate_pct": -5}',
        b'{"prior_auth_denial_rate_pct": 105}',
        b'{"fda_breakthrough_designated": "false"}',
        b'{"existing_cpt_category_i": "false"}',
    ]
    for raw_payload in bad_model_raws:
        st, _, body_out = _http_raw(base_url, "POST", "/api/reimburse/model", raw_body=raw_payload, headers=auth_hdr)
        assert st == 400, f"Bad model payload {raw_payload!r} expected 400, got {st}: {body_out!r}"
        checks += 1

    # Adversarial / invalid inputs on /api/reimburse/upload-claims
    bad_upload_payloads: List[bytes] = [
        b"{}",
        b'{"claims_csv": ""}',
        b'{"claims_csv": "   "}',
        b'{"claims_csv": 12345}',
        b'{"claims_csv": ["a,b"]}',
        b'{"claims_csv": "claim_id,billed_usd,paid_usd,status\\n"}',
        b'{"claims_csv": "claim_id,billed_usd,paid_usd,status\\nC1,nan,1000,approved"}',
        b'{"claims_csv": "claim_id,billed_usd,paid_usd,status\\nC1,1000,inf,approved"}',
        b'{"claims_csv": "claim_id,billed_usd,paid_usd,status\\nC1,-500,100,approved"}',
        b'{"claims_csv": "claim_id,billed_usd,paid_usd,status\\nC1,500,-10,approved"}',
        b'{"claims_csv": "claim_id,billed_usd,paid_usd,status\\nC1,abc,100,approved"}',
        json.dumps({"claims_csv": SAMPLE_SAFE_CSV, "device_asp_usd": -100}).encode("utf-8"),
        json.dumps({"claims_csv": SAMPLE_SAFE_CSV, "device_asp_usd": True}).encode("utf-8"),
        json.dumps({"claims_csv": SAMPLE_SAFE_CSV, "ms_drg_base_payment_usd": -50}).encode("utf-8"),
        b'{"claims_csv": "claim_id,billed_usd,paid_usd,status\\nC1,44500,42000,approved", "device_asp_usd": NaN}',
    ]
    for raw_payload in bad_upload_payloads:
        st, _, body_out = _http_raw(base_url, "POST", "/api/reimburse/upload-claims", raw_body=raw_payload, headers=auth_hdr)
        assert st == 400, f"Bad upload payload {raw_payload!r} expected 400, got {st}: {body_out!r}"
        checks += 1

    return {"passed": True, "checks": checks}


# ============================================================================
# DIMENSION 2: PROPERTY-BASED TESTING (DETERMINISTIC SEEDED FUZZING)
# ============================================================================
def run_property_based_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260401)
    tok = _get_token(base_url, "tenant_prop_fuzz")
    model_cases = 40
    upload_cases = 40

    # Part A: 40 randomized /api/reimburse/model cases
    for i in range(model_cases):
        asp = rng.choice([-1000.0, 0.0, rng.uniform(500.0, 120000.0)])
        drg = rng.choice([-500.0, 0.0, rng.uniform(1000.0, 100000.0)])
        denial = rng.choice([-2.0, 110.0, rng.uniform(0.0, 100.0)])
        bt = rng.choice([True, False])
        cat1 = rng.choice([True, False])
        regions = rng.choice([0, 1, 2, 4, 6])

        st, _, d = _http_json(
            base_url,
            "POST",
            "/api/reimburse/model",
            {
                "device_name": f"FuzzDev-{i}",
                "device_asp_usd": asp,
                "ms_drg_base_payment_usd": drg,
                "prior_auth_denial_rate_pct": denial,
                "fda_breakthrough_designated": bt,
                "existing_cpt_category_i": cat1,
                "regions_included": regions,
            },
            token=tok,
        )
        assert st != 500, f"Property fuzz model case {i} caused HTTP 500: {d}"
        invalid_domain = (asp <= 0.0) or (drg < 0.0) or (denial < 0.0 or denial > 100.0) or (regions < 1)
        if invalid_domain:
            assert st == 400, f"Invalid model input should return 400, got {st} ({asp=}, {drg=}, {denial=}, {regions=})"
        else:
            assert st == 200 and d["ok"] is True, f"Valid model input failed: {st} {d}"
            pc = d["payer_coding"]
            for k in ("cms_ntap_max_addon_usd", "total_hospital_reimb_usd", "hospital_headroom_usd", "prior_auth_denial_rate_pct"):
                assert math.isfinite(float(pc[k])), f"Non-finite output {k}={pc[k]}"
            # Gate invariants: never fail open
            if pc["hospital_headroom_usd"] < 5000.0:
                assert pc["passed"] is False and d["market_access_ready"] is False
            if denial > 35.0:
                assert pc["passed"] is False and d["market_access_ready"] is False
            if not cat1 and not bt:
                assert pc["passed"] is False and d["market_access_ready"] is False

    # Part B: 40 randomized /api/reimburse/upload-claims cases
    for i in range(upload_cases):
        n_rows = rng.randint(1, 20)
        lines = ["claim_id,cpt_code,payer,billed_usd,paid_usd,status"]
        has_negative = False
        for r_idx in range(n_rows):
            status = rng.choice(["approved", "approved", "approved", "denied", "rejected", ""])
            billed = round(rng.uniform(-500.0, 60000.0), 2) if rng.random() < 0.06 else round(rng.uniform(100.0, 60000.0), 2)
            paid = 0.0 if ("den" in status or "reject" in status) else round(rng.uniform(0.0, max(0.0, billed)), 2)
            if billed < 0 or paid < 0:
                has_negative = True
            lines.append(f"C-{i}-{r_idx},61867,Medicare_MAC,{billed},{paid},{status}")
        csv_txt = "\n".join(lines)
        asp = round(rng.uniform(10000.0, 60000.0), 2)
        drg = round(rng.uniform(15000.0, 70000.0), 2)
        st, _, d = _http_json(
            base_url,
            "POST",
            "/api/reimburse/upload-claims",
            {"device_name": f"FuzzBatch-{i}", "claims_csv": csv_txt, "device_asp_usd": asp, "ms_drg_base_payment_usd": drg},
            token=tok,
        )
        assert st != 500, f"Property fuzz upload case {i} caused HTTP 500: {d}"
        if has_negative:
            assert st == 400, f"Negative claim amount should return 400, got {st}"
        else:
            assert st == 200 and d["ok"] is True, f"Valid upload failed: {st} {d}"
            ca = d["claims_audit"]
            pc = d["payer_coding"]
            assert 0.0 <= ca["denial_rate_pct"] <= 100.0
            assert math.isfinite(ca["total_billed_usd"]) and ca["total_billed_usd"] >= 0.0
            assert math.isfinite(ca["total_paid_usd"]) and ca["total_paid_usd"] >= 0.0
            assert math.isfinite(ca["net_realization_pct"])
            if ca["denial_rate_pct"] > 25.0 or ca["total_paid_usd"] <= 0.0:
                assert ca["passed"] is False and d["market_access_ready"] is False
            if pc["hospital_headroom_usd"] < 5000.0:
                assert pc["passed"] is False and d["market_access_ready"] is False

    return {"passed": True, "cases": model_cases + upload_cases}


# ============================================================================
# DIMENSION 3: MUTATION TESTING (100% KILL SCORE)
# ============================================================================
def _mutation_oracle(store: Any) -> None:
    """Strict gate invariant oracle that must PASS on the real implementation and FAIL on every mutant."""
    claims = {"tenant_id": "mut_tenant", "sub": "mut_actor"}

    # 1. High denial CSV (50%) must NOT pass
    st, d = nr_server._handle_api(
        "POST",
        "/api/reimburse/upload-claims",
        {"claims_csv": SAMPLE_HIGH_DENIAL_CSV, "device_asp_usd": 34000, "ms_drg_base_payment_usd": 42000},
        claims,
        store,
    )
    assert st == 200 and d["claims_audit"]["passed"] is False and d["market_access_ready"] is False, (
        "Oracle failed: 50% denial batch passed!"
    )

    # 2. Zero-paid CSV must NOT pass
    st, d = nr_server._handle_api(
        "POST",
        "/api/reimburse/upload-claims",
        {"claims_csv": SAMPLE_ZERO_PAID_CSV, "device_asp_usd": 34000, "ms_drg_base_payment_usd": 42000},
        claims,
        store,
    )
    assert st == 200 and d["claims_audit"]["passed"] is False and d["market_access_ready"] is False, (
        "Oracle failed: $0 paid batch passed!"
    )

    # 3. Underwater DRG must NOT pass
    st, d = nr_server._handle_api(
        "POST",
        "/api/reimburse/model",
        {
            "fda_breakthrough_designated": False,
            "existing_cpt_category_i": True,
            "device_asp_usd": 46000.0,
            "ms_drg_base_payment_usd": 42000.0,
            "prior_auth_denial_rate_pct": 10.0,
        },
        claims,
        store,
    )
    assert st == 200 and d["payer_coding"]["passed"] is False and d["market_access_ready"] is False, (
        "Oracle failed: Underwater DRG passed!"
    )

    # 4. Prior auth bottleneck > 35% must NOT pass
    st, d = nr_server._handle_api(
        "POST",
        "/api/reimburse/model",
        {
            "fda_breakthrough_designated": True,
            "existing_cpt_category_i": True,
            "device_asp_usd": 20000.0,
            "ms_drg_base_payment_usd": 42000.0,
            "prior_auth_denial_rate_pct": 42.0,
        },
        claims,
        store,
    )
    assert st == 200 and d["payer_coding"]["passed"] is False and d["market_access_ready"] is False, (
        "Oracle failed: 42% prior-auth denial passed!"
    )

    # 5. NaN ASP must be rejected with 400 (never fail open)
    st, d = nr_server._handle_api(
        "POST",
        "/api/reimburse/model",
        {"device_asp_usd": float("nan"), "ms_drg_base_payment_usd": 42000.0},
        claims,
        store,
    )
    assert st == 400 and d.get("ok") is False, f"Oracle failed: NaN ASP was not rejected (st={st}, d={d})!"

    # 6. Combined gate: safe claims + underwater DRG must NOT be market_access_ready
    st, d = nr_server._handle_api(
        "POST",
        "/api/reimburse/upload-claims",
        {"claims_csv": SAMPLE_SAFE_CSV, "device_asp_usd": 90000.0, "ms_drg_base_payment_usd": 42000.0},
        claims,
        store,
    )
    assert st == 200 and d["claims_audit"]["passed"] is True and d["market_access_ready"] is False, (
        "Oracle failed: safe claims + underwater DRG passed market_access_ready!"
    )


def run_mutation_tests() -> Dict[str, Any]:
    from packages.bci_storage import SQLiteProjectStore

    tmp = tempfile.TemporaryDirectory(prefix="nr_pro_mut_")
    store = SQLiteProjectStore(db_path=Path(tmp.name) / "mut.sqlite3")
    try:
        # Baseline must pass
        _mutation_oracle(store)

        orig_parse = nr_server._parse_claims_csv
        orig_model = nr_server.model_payer_coding_and_lcd
        orig_float = getattr(nr_server, "_parse_finite_float", None)

        mutants: List[Tuple[str, Any]] = []

        # M1: Relax denial rate cap from 25% to 60%
        def _m1_parse(csv_text: str) -> Dict[str, Any]:
            res = orig_parse(csv_text)
            res["passed"] = res["denial_rate_pct"] <= 60.0 and res["total_paid_usd"] > 0
            return res

        mutants.append(("M1_RELAX_DENIAL_CAP_60PCT", ("_parse_claims_csv", _m1_parse)))

        # M2: Bypass zero-paid guard
        def _m2_parse(csv_text: str) -> Dict[str, Any]:
            res = orig_parse(csv_text)
            res["passed"] = res["denial_rate_pct"] <= 25.0
            return res

        mutants.append(("M2_BYPASS_ZERO_PAID_GUARD", ("_parse_claims_csv", _m2_parse)))

        # M3: Drop $5,000 hospital headroom floor
        def _m3_model(**kw: Any) -> Dict[str, Any]:
            res = orig_model(**kw)
            res["violations"] = [v for v in res["violations"] if not v.startswith("UNDERWATER_DRG")]
            res["passed"] = len(res["violations"]) == 0
            return res

        mutants.append(("M3_DROP_5K_HEADROOM_FLOOR", ("model_payer_coding_and_lcd", _m3_model)))

        # M4: Disable >35% prior-auth bottleneck check
        def _m4_model(**kw: Any) -> Dict[str, Any]:
            res = orig_model(**kw)
            res["violations"] = [v for v in res["violations"] if not v.startswith("PRIOR_AUTH_BOTTLENECK")]
            res["passed"] = len(res["violations"]) == 0
            return res

        mutants.append(("M4_DISABLE_PRIOR_AUTH_35PCT", ("model_payer_coding_and_lcd", _m4_model)))

        # M5: NaN fail-open bypass in numeric parser
        if orig_float is not None:
            def _m5_float(val: Any, name: str, **kw: Any) -> float:
                if isinstance(val, float) and math.isnan(val):
                    return val
                return orig_float(val, name, **kw)

            mutants.append(("M5_NAN_FAIL_OPEN_BYPASS", ("_parse_finite_float", _m5_float)))
        else:
            mutants.append(("M5_NAN_FAIL_OPEN_BYPASS", ("_parse_claims_csv", orig_parse)))

        # M6: Negate/force-pass payer_coding on upload combined gate
        def _m6_model(**kw: Any) -> Dict[str, Any]:
            res = orig_model(**kw)
            res["passed"] = True
            return res

        mutants.append(("M6_FORCE_PASS_PAYER_GATE", ("model_payer_coding_and_lcd", _m6_model)))

        killed = 0
        details: List[str] = []
        for name, (attr, fn) in mutants:
            orig_val = getattr(nr_server, attr)
            setattr(nr_server, attr, fn)
            try:
                _mutation_oracle(store)
                details.append(f"{name}: SURVIVED")
            except AssertionError:
                killed += 1
                details.append(f"{name}: KILLED")
            finally:
                setattr(nr_server, attr, orig_val)

        total = len(mutants)
        score = round(100.0 * killed / total, 1)
        assert killed == total, f"Mutation testing did not reach 100%: {killed}/{total} -> {details}"
        return {"passed": True, "killed": killed, "total": total, "kill_score_pct": score, "details": details}
    finally:
        store.close()
        tmp.cleanup()


# ============================================================================
# DIMENSION 4: LOAD & CONCURRENCY TESTING
# ============================================================================
def run_load_concurrency_tests(base_url: str, total_requests: int = 60, workers: int = 20) -> Dict[str, Any]:
    tok = _get_token(base_url, "tenant_load_test")
    # Seed one run so export.pdf is ready immediately
    st, _, _ = _http_json(
        base_url,
        "POST",
        "/api/reimburse/upload-claims",
        {"device_name": "LoadSeed", "claims_csv": SAMPLE_SAFE_CSV},
        token=tok,
    )
    assert st == 200

    def _one_req(idx: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        mod = idx % 4
        if mod == 0:
            code, _, _ = _http_json(
                base_url,
                "POST",
                "/api/reimburse/upload-claims",
                {"device_name": f"LoadBatch-{idx}", "claims_csv": SAMPLE_SAFE_CSV},
                token=tok,
            )
        elif mod == 1:
            code, _, _ = _http_json(
                base_url,
                "POST",
                "/api/reimburse/model",
                {"device_name": f"LoadModel-{idx}", "device_asp_usd": 34000.0, "ms_drg_base_payment_usd": 42000.0},
                token=tok,
            )
        elif mod == 2:
            code, _, _ = _http_raw(base_url, "GET", "/api/reimburse/export.pdf", headers={"Authorization": f"Bearer {tok}"})
        else:
            code, _, _ = _http_json(base_url, "GET", "/api/healthz")
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return code, dt_ms

    latencies: List[float] = []
    errors: List[str] = []
    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_one_req, i) for i in range(total_requests)]
        for f in as_completed(futs):
            try:
                code, dt = f.result()
                latencies.append(dt)
                if code != 200:
                    errors.append(f"HTTP {code}")
            except Exception as exc:
                errors.append(repr(exc))
    wall_s = max(1e-6, time.perf_counter() - t_start)

    assert len(errors) == 0, f"Load test had {len(errors)}/{total_requests} errors: {errors[:5]}"
    latencies.sort()
    p50 = round(statistics.median(latencies), 2)
    p95 = round(latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)], 2)
    rps = round(total_requests / wall_s, 1)
    return {"passed": True, "requests": total_requests, "errors": 0, "p50_ms": p50, "p95_ms": p95, "req_per_s": rps}


# ============================================================================
# DIMENSIONS 5 & 6: PLAYWRIGHT FRONTEND E2E + UX/HCI (DESKTOP 1440 & MOBILE 390)
# ============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]
    results: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for label, vw, vh in viewports:
                context = browser.new_context(viewport={"width": vw, "height": vh})
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []

                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url + "/", wait_until="networkidle")
                page.wait_for_selector("#ledger li.claim")

                # 1. Zero horizontal overflow
                overflow = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert overflow["sw"] <= overflow["iw"] + 2, (
                    f"[{label}] Horizontal overflow: scrollWidth={overflow['sw']} > innerWidth={overflow['iw']}"
                )

                # 2. Accessibility & HCI audit: landmarks, heading hierarchy, SVG aria-labels, tap targets
                hci = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName.slice(1), 10));
                    const h1Count = headings.filter(l => l === 1).length;
                    let skipped = [];
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skipped.push([headings[i - 1], headings[i]]);
                    }
                    const svgs = Array.from(document.querySelectorAll('svg')).filter(s => s.getAttribute('aria-hidden') !== 'true');
                    const missingSvgAria = svgs.filter(s => !s.getAttribute('aria-label') && !s.getAttribute('aria-labelledby')).map(s => s.id || s.className.baseVal);
                    const primaryBtns = Array.from(document.querySelectorAll('button.btn, button.chip')).filter(b => {
                        const r = b.getBoundingClientRect();
                        return r.width > 0 && r.height > 0;
                    });
                    const smallBtns = primaryBtns.filter(b => b.getBoundingClientRect().height < 36).map(b => ({
                        id: b.id || b.textContent.trim(),
                        h: Math.round(b.getBoundingClientRect().height)
                    }));
                    return { mains, h1Count, skipped, missingSvgAria, btnCount: primaryBtns.length, smallBtns };
                }""")
                assert hci["mains"] == 1, f"[{label}] Expected 1 <main>, got {hci['mains']}"
                assert hci["h1Count"] == 1, f"[{label}] Expected 1 <h1>, got {hci['h1Count']}"
                assert not hci["skipped"], f"[{label}] Skipped heading levels: {hci['skipped']}"
                assert not hci["missingSvgAria"], f"[{label}] Visible SVGs missing aria-label/labelledby: {hci['missingSvgAria']}"
                assert not hci["smallBtns"], f"[{label}] Buttons under 36px height: {hci['smallBtns']}"

                # 3. Keyboard Tab focusability
                page.keyboard.press("Tab")
                active_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert active_tag not in ("", "BODY", "HTML"), f"[{label}] Tab did not focus an interactive control: {active_tag}"

                # 4. Interactive Denial Line ledger preview toggle
                denied_btn = page.locator("#ledger li[data-state='denied'] button.claim__body").first
                denied_btn.click()
                assert page.locator("#clearPreview").is_visible(), f"[{label}] Clear preview button not shown after appeal preview"
                page.locator("#clearPreview").click()
                assert not page.locator("#clearPreview").is_visible(), f"[{label}] Clear preview button did not hide"

                # 5. Live Claims Batch Check: High-denial preset -> Check claims -> Hold verdict
                page.locator("#highSample").click()
                assert "50%" in page.locator("#cDeniedFig").inner_text()
                page.locator("#runBtn").click()
                page.wait_for_selector("#result .verdict.hold", timeout=10000)
                verdict_txt = page.locator("#result .verdict").inner_text()
                assert "Hold: denial rate above the 25% example limit" in verdict_txt, f"[{label}] Unexpected hold verdict: {verdict_txt}"
                assert not page.locator("#pdfBtn").is_disabled(), f"[{label}] PDF button stayed disabled after run"
                assert not page.locator("#zipBtn").is_disabled(), f"[{label}] ZIP button stayed disabled after run"

                # Re-check horizontal overflow after result & denied table render
                overflow_after = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert overflow_after["sw"] <= overflow_after["iw"] + 2, (
                    f"[{label}] Horizontal overflow after result render: {overflow_after}"
                )

                # 6. Safe preset -> stale banner -> Check claims -> Pass verdict
                page.locator("#resetSample").click()
                assert page.locator("#staleNote").is_visible(), f"[{label}] Stale banner did not appear"
                page.locator("#runBtn").click()
                page.wait_for_function(
                    "() => document.querySelector('#result .verdict') && !document.querySelector('#result .verdict').classList.contains('hold')",
                    timeout=10000,
                )
                pass_txt = page.locator("#result .verdict").inner_text()
                assert "Passed the prototype's example checks" in pass_txt

                # 7. Hospital Margin Simulator (#rp2-sim) presets, slider & SVG redraw
                page.locator("#rp2-ex-fail").click()
                assert "UNDERWATER" in page.locator("#rp2-pill").inner_text()
                assert "NET MARGIN: -$2,000" in (page.locator("#rp2-svg").text_content() or "")

                page.locator("#rp2-ex-safe").click()
                assert "VAC POSITIVE" in page.locator("#rp2-pill").inner_text()
                assert "NET MARGIN: +$18,000" in (page.locator("#rp2-svg").text_content() or "")

                page.locator("#rp2-asp").fill("40000")
                page.locator("#rp2-asp").dispatch_event("input")
                assert "$40,000" in page.locator("#rp2-asp-lbl").inner_text()

                # 8. Theme toggle & Print control
                theme_btn = page.locator("[data-sd-theme-toggle]").first
                before_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme') || ''")
                theme_btn.click()
                after_theme = page.evaluate("() => document.documentElement.getAttribute('data-theme') || ''")
                assert after_theme in ("dark", "light") and after_theme != before_theme, f"[{label}] Theme toggle failed"

                page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
                page.locator("[data-sd-print]").first.click()
                assert page.evaluate("() => window.__printed === true"), f"[{label}] Print button did not call window.print()"

                # 9. Download PDF trigger check
                page.locator("#pdfBtn").click()
                page.wait_for_function("() => document.getElementById('dlStatus').textContent.includes('downloading')", timeout=10000)

                assert not console_errors, f"[{label}] Console errors: {console_errors}"
                assert not page_errors, f"[{label}] Page JS errors: {page_errors}"

                results[label] = {
                    "viewport": f"{vw}x{vh}",
                    "overflow_px": max(0, overflow_after["sw"] - overflow_after["iw"]),
                    "buttons_checked": hci["btnCount"],
                    "console_errors": 0,
                    "page_errors": 0,
                }
                context.close()
        finally:
            browser.close()

    return {"passed": True, "viewports": results}


def main() -> int:
    live = LiveServer()
    try:
        print("=== neuroreimburse-pro 6-Dimension Full Audit Suite ===")
        d1 = run_backend_api_contract_tests(live.base_url, live.srv)
        print(f"[PASS] 1. Backend API & Contract: {d1['checks']} assertions passed (0 HTTP 500s)")

        d2 = run_property_based_tests(live.base_url)
        print(f"[PASS] 2. Property-Based Fuzzing: {d2['cases']} randomized cases passed (0 fail-open, 0 HTTP 500s)")

        d3 = run_mutation_tests()
        print(f"[PASS] 3. Mutation Testing: {d3['killed']}/{d3['total']} killed ({d3['kill_score_pct']}%)")

        d4 = run_load_concurrency_tests(live.base_url, total_requests=60, workers=20)
        print(
            f"[PASS] 4. Load & Concurrency: {d4['requests']} concurrent reqs, "
            f"{d4['errors']}% error rate, p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_s']} req/s"
        )

        d5 = run_playwright_e2e_and_hci(live.base_url)
        for vp, info in d5["viewports"].items():
            print(
                f"[PASS] 5/6. Playwright E2E + HCI ({vp} {info['viewport']}): "
                f"overflow={info['overflow_px']}px, buttons>=36px ({info['buttons_checked']}), "
                f"console_err={info['console_errors']}, page_err={info['page_errors']}"
            )
        print("=== ALL 6 DIMENSIONS PASSED (100%) ===")
        return 0
    finally:
        live.close()


if __name__ == "__main__":
    raise SystemExit(main())
