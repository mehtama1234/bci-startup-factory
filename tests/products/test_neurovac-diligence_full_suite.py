"""Complete 6-Dimension QA Verification Suite for NeuroVAC & Diligence Desk (neurovac-diligence).

Runnable directly via:
    python tests/products/test_neurovac-diligence_full_suite.py

Covers:
  1. Backend API & Contract Tests (all routes + adversarial/injection payloads)
  2. Property-Based Fuzzing (72 deterministic seeded cases, fail-closed invariants)
  3. Mutation Testing (6 targeted gate/threshold/NaN/bool/negative mutants, 100% kill target)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(max_workers=20))
  5. Frontend E2E (Playwright) at Desktop (1440x900) and Mobile (390x844)
  6. UX / HCI & Accessibility Audit (overflow, landmarks, headings, ARIA, tap targets, Tab, House Style)
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import hmac
import io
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
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

import importlib.util

_SERVER_PATH = FACTORY_ROOT / "products" / "neurovac-diligence" / "server.py"
_SPEC = importlib.util.spec_from_file_location("neurovac_diligence_server", _SERVER_PATH)
assert _SPEC is not None and _SPEC.loader is not None
nv_server = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(nv_server)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

VALID_CAP_TABLE_CSV = "\n".join([
    "shareholder,class,shares,investment_usd",
    "Dr. A. Patel (Founder),Common,4200000,0",
    "Dr. M. Chen (Founder),Common,2800000,0",
    "Example Series A Fund,Series A Preferred,2000000,18000000",
    "Example Seed Fund,Seed Preferred,1000000,6000000",
])

LOW_FOUNDER_CAP_TABLE_CSV = "\n".join([
    "shareholder,class,shares,investment_usd",
    "Dr. A. Patel (Founder),Common,1000000,0",
    "Mega VC Fund,Series A Preferred,9000000,25000000",
])


def _http(
    base_url: str,
    method: str,
    path: str,
    *,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 15.0,
) -> Tuple[int, Dict[str, str], bytes]:
    url = base_url.rstrip("/") + path
    hdrs: Dict[str, str] = {}
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs["Content-Type"] = "application/json"
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers.items()), err.read()


def _http_json(
    base_url: str,
    method: str,
    path: str,
    *,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
) -> Tuple[int, Dict[str, str], Any]:
    st, hdrs, raw = _http(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers)
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except Exception:
        parsed = raw.decode("utf-8", errors="replace")
    return st, hdrs, parsed


def _start_ephemeral_server(tmp_dir: Path) -> Tuple[Any, threading.Thread, str]:
    srv = nv_server.build_server(host="127.0.0.1", port=0, data_dir=tmp_dir)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    return srv, thread, f"http://127.0.0.1:{port}"


# ==============================================================================
# DIMENSION 1: BACKEND API & CONTRACT TESTS
# ==============================================================================
def run_dim1_backend_api_tests(base_url: str, srv: Any) -> Dict[str, Any]:
    checks = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal checks
        if not cond:
            raise AssertionError(f"[Dim1 Backend] FAILED: {msg}")
        checks += 1

    # 1. Socket backlog hardening
    check(getattr(srv, "request_queue_size", 0) >= 128, f"request_queue_size={getattr(srv, 'request_queue_size', 0)} < 128")

    # 2. Public GET routes
    st, hdrs, raw = _http(base_url, "GET", "/")
    check(st == 200 and b"NeuroVAC" in raw, f"GET / status={st}")
    st, _, raw = _http(base_url, "GET", "/app")
    check(st == 200 and b"NeuroVAC" in raw, f"GET /app status={st}")
    st, _, data = _http_json(base_url, "GET", "/api/healthz")
    check(st == 200 and data.get("status") == "ok" and data.get("product") == "neurovac-diligence", f"healthz={data}")
    st, _, data = _http_json(base_url, "GET", "/api/pricing")
    check(st == 200 and data.get("ok") is True and len(data.get("tiers", [])) >= 2, f"pricing={data}")

    # 3. Auth lifecycle
    st, _, _ = _http_json(base_url, "POST", "/api/diligence/evaluate", body={})
    check(st == 401, f"unauthenticated evaluate should be 401, got {st}")

    st, _, data = _http_json(base_url, "POST", "/api/auth/register", body={"email": "qa@neurovac.test", "password": "short"})
    check(st == 400 and data.get("ok") is False, f"short password register should be 400, got {st} {data}")

    st, _, reg = _http_json(base_url, "POST", "/api/auth/register", body={"email": "qa@neurovac.test", "password": "StrongPassword123!"})
    check(st == 201 and reg.get("ok") is True and bool(reg.get("token")), f"register failed: {st} {reg}")
    tok = reg["token"]
    auth_h = {"Authorization": f"Bearer {tok}"}

    st, _, dup = _http_json(base_url, "POST", "/api/auth/register", body={"email": "qa@neurovac.test", "password": "StrongPassword123!"})
    check(st == 409 and dup.get("error") == "email_already_registered", f"duplicate register should be 409, got {st} {dup}")

    st, _, _ = _http_json(base_url, "POST", "/api/auth/login", body={"email": "qa@neurovac.test", "password": "WrongPassword!"})
    check(st == 401, f"bad login should be 401, got {st}")

    st, _, log = _http_json(base_url, "POST", "/api/auth/login", body={"email": "qa@neurovac.test", "password": "StrongPassword123!"})
    check(st == 200 and bool(log.get("token")), f"valid login failed: {st} {log}")

    st, _, demo_tok = _http_json(base_url, "POST", "/api/auth/token", body={"tenant_id": "vac_qa_demo", "actor": "demo@neurovac.test"})
    check(st == 201 and bool(demo_tok.get("token")), f"token issue failed: {st} {demo_tok}")

    # 4. Billing & Webhook routes
    st, _, chk = _http_json(base_url, "POST", "/api/billing/checkout", body={"plan_id": "diligence_founder", "email": "qa@neurovac.test"})
    check(st == 201 and chk.get("ok") is True and "checkout_session_id" in chk, f"checkout failed: {st} {chk}")

    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, _, _ = _http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad_sig"})
    check(st == 400, f"invalid webhook sig should be 400, got {st}")

    secret = "whsec_dev_neurovac-diligence"
    good_sig = hmac.new(secret.encode("utf-8"), wh_payload, hashlib.sha256).hexdigest()
    st, _, wh_ok = _http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": good_sig})
    check(st == 200 and wh_ok.get("received") is True, f"valid webhook failed: {st} {wh_ok}")

    st, _, sub = _http_json(base_url, "GET", "/api/billing/subscription", headers=auth_h)
    check(st == 200 and sub.get("ok") is True, f"subscription failed: {st} {sub}")

    # 5. Export before any run -> 404
    st, _, _ = _http_json(base_url, "GET", "/api/diligence/export.pdf", headers=auth_h)
    check(st == 404, f"export.pdf before run should be 404, got {st}")
    st, _, _ = _http_json(base_url, "GET", "/api/diligence/export.zip", headers=auth_h)
    check(st == 404, f"export.zip before run should be 404, got {st}")

    # 6. Product route: /api/diligence/evaluate (passing & failing)
    st, _, ev_pass = _http_json(
        base_url, "POST", "/api/diligence/evaluate", headers=auth_h,
        body={"startup_name": "VenoLink Stent-16", "modality": "endovascular", "available_cash_usd_m": 28.0, "non_dilutive_grants_usd_m": 7.5, "device_asp_usd": 38000.0},
    )
    check(st == 200 and ev_pass.get("ok") is True and ev_pass.get("investable") is True, f"evaluate passing failed: {st} {ev_pass}")

    st, _, ev_fail_hosp = _http_json(
        base_url, "POST", "/api/diligence/evaluate", headers=auth_h,
        body={"startup_name": "HighPrice Device", "available_cash_usd_m": 28.0, "non_dilutive_grants_usd_m": 7.5, "device_asp_usd": 60000.0},
    )
    check(st == 200 and ev_fail_hosp.get("investable") is False and ev_fail_hosp["hospital_coe"]["passed"] is False, f"evaluate failing ASP failed: {st} {ev_fail_hosp}")

    st, _, ev_fail_run = _http_json(
        base_url, "POST", "/api/diligence/evaluate", headers=auth_h,
        body={"startup_name": "LowCash Co", "available_cash_usd_m": 5.0, "non_dilutive_grants_usd_m": 0.5, "device_asp_usd": 38000.0},
    )
    check(st == 200 and ev_fail_run.get("investable") is False and ev_fail_run["venture_runway"]["passed"] is False, f"evaluate failing runway failed: {st} {ev_fail_run}")

    # 7. Product route: /api/diligence/upload-dataroom (CSV pass/fail, JSON pass/fail, JSON string)
    st, _, up_csv_ok = _http_json(
        base_url, "POST", "/api/diligence/upload-dataroom", headers=auth_h,
        body={"filename": "captable.csv", "cap_table_csv": VALID_CAP_TABLE_CSV, "startup_name": "VenoLink QA", "available_cash_usd_m": 28.0, "non_dilutive_grants_usd_m": 7.5, "device_asp_usd": 38000.0},
    )
    check(st == 200 and up_csv_ok.get("investable") is True and up_csv_ok["upload_analysis"]["founder_common_pct"] == 70.0, f"CSV pass failed: {st} {up_csv_ok}")

    st, _, up_csv_fail = _http_json(
        base_url, "POST", "/api/diligence/upload-dataroom", headers=auth_h,
        body={"filename": "diluted.csv", "cap_table_csv": LOW_FOUNDER_CAP_TABLE_CSV, "available_cash_usd_m": 28.0, "non_dilutive_grants_usd_m": 7.5, "device_asp_usd": 38000.0},
    )
    check(st == 200 and up_csv_fail.get("investable") is False and up_csv_fail["upload_analysis"]["passed"] is False, f"CSV fail gate did not block: {st} {up_csv_fail}")

    st, _, up_json_ok = _http_json(
        base_url, "POST", "/api/diligence/upload-dataroom", headers=auth_h,
        body={"filename": "summary.json", "dataroom_json": {"startup_name": "CortiFlow", "modality": "ecog", "available_cash_usd_m": 28.0, "monthly_burn_usd_m": 1.1, "non_dilutive_grants_usd_m": 8.0, "device_asp_usd": 38000.0}},
    )
    check(st == 200 and up_json_ok.get("investable") is True and up_json_ok["upload_analysis"]["passed"] is True, f"JSON pass failed: {st} {up_json_ok}")

    st, _, up_json_str = _http_json(
        base_url, "POST", "/api/diligence/upload-dataroom", headers=auth_h,
        body={"filename": "summary_str.json", "dataroom_json": json.dumps({"startup_name": "ShortRunway", "available_cash_usd_m": 6.0, "monthly_burn_usd_m": 1.5, "non_dilutive_grants_usd_m": 1.0, "device_asp_usd": 38000.0})},
    )
    check(st == 200 and up_json_str.get("investable") is False and up_json_str["upload_analysis"]["passed"] is False, f"JSON string fail failed: {st} {up_json_str}")

    # 8. Export PDF & ZIP after run
    st, hdrs, pdf_bytes = _http(base_url, "GET", "/api/diligence/export.pdf", headers=auth_h)
    check(st == 200 and pdf_bytes.startswith(b"%PDF"), f"export.pdf invalid: st={st} head={pdf_bytes[:16]!r}")
    check("application/pdf" in hdrs.get("Content-Type", ""), f"pdf content-type={hdrs.get('Content-Type')}")

    st, hdrs, zip_bytes = _http(base_url, "GET", "/api/diligence/export.zip", headers=auth_h)
    check(st == 200 and zip_bytes[:2] == b"PK", f"export.zip invalid: st={st}")
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        names = zf.namelist()
        check("EXECUTIVE_SUMMARY.md" in names, f"ZIP missing EXECUTIVE_SUMMARY.md: {names}")

    # 9. Header injection in export filename
    evil_name = 'Evil"\r\nX-Injected: pwned; /../etc/passwd'
    st, _, ev_inj = _http_json(
        base_url, "POST", "/api/diligence/evaluate", headers=auth_h,
        body={"startup_name": evil_name, "available_cash_usd_m": 28.0, "non_dilutive_grants_usd_m": 7.5, "device_asp_usd": 38000.0},
    )
    check(st == 200, f"header injection setup failed: {st} {ev_inj}")
    for ep in ("/api/diligence/export.pdf", "/api/diligence/export.zip"):
        st, hdrs, _ = _http(base_url, "GET", ep, headers=auth_h)
        cd = hdrs.get("Content-Disposition", "")
        check(st == 200, f"{ep} after evil name returned {st}")
        check("\r" not in cd and "\n" not in cd and ".." not in cd and "/" not in cd and "X-Injected" not in hdrs, f"Header injection leaked in {ep}: cd={cd!r}")

    # 10. Enterprise routes (API keys, webhooks, runs history/verify, usage, unknown 404, purge)
    st, _, k_res = _http_json(base_url, "POST", "/api/keys", headers=auth_h, body={"label": "QA Key"})
    check(st == 201 and bool(k_res["key"]["api_key"]), f"POST /api/keys failed: {st} {k_res}")
    api_key = k_res["key"]["api_key"]
    key_id = k_res["key"]["key_id"]

    st, _, k_list = _http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key})
    check(st == 200 and len(k_list["keys"]) >= 1, f"GET /api/keys via X-API-Key failed: {st} {k_list}")

    st, _, k_del = _http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_h)
    check(st == 200 and k_del.get("revoked") is True, f"DELETE /api/keys failed: {st} {k_del}")

    st, _, wh_c = _http_json(base_url, "POST", "/api/webhooks", headers=auth_h, body={"url": "https://hooks.example.com/nv"})
    check(st == 201 and bool(wh_c["webhook"]["webhook_id"]), f"POST /api/webhooks failed: {st} {wh_c}")
    wid = wh_c["webhook"]["webhook_id"]
    st, _, wh_l = _http_json(base_url, "GET", "/api/webhooks", headers=auth_h)
    check(st == 200 and len(wh_l["webhooks"]) >= 1, f"GET /api/webhooks failed: {st}")
    st, _, wh_t = _http_json(base_url, "POST", "/api/webhooks/test", headers=auth_h, body={"webhook_id": wid})
    check(st == 200 and bool(wh_t.get("signature_header")), f"POST /api/webhooks/test failed: {st} {wh_t}")

    st, _, usage = _http_json(base_url, "GET", "/api/usage", headers=auth_h)
    check(st == 200 and usage.get("ok") is True, f"GET /api/usage failed: {st}")

    st, _, hist = _http_json(base_url, "GET", "/api/runs/history", headers=auth_h)
    check(st == 200 and hist.get("count", 0) >= 1, f"GET /api/runs/history failed: {st} {hist}")
    run_id = hist["runs"][0]["run_id"]
    st, _, ver = _http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_h)
    check(st == 200 and ver.get("integrity_valid") is True, f"GET /api/runs/<id>/verify failed: {st} {ver}")

    st, _, _ = _http_json(base_url, "GET", "/api/nonexistent", headers=auth_h)
    check(st == 404, f"unknown route should be 404, got {st}")

    # 11. Adversarial payloads (MUST return 400, NEVER 500, NEVER fail open)
    adversarial_raw: List[Tuple[str, bytes, str]] = [
        ("/api/diligence/evaluate", b"{malformed json", "malformed_json_eval"),
        ("/api/diligence/upload-dataroom", b"{malformed json", "malformed_json_upload"),
        ("/api/diligence/evaluate", b"[]", "list_json_eval"),
        ("/api/diligence/evaluate", b'"str"', "str_json_eval"),
        ("/api/diligence/evaluate", b"null", "null_json_eval"),
        ("/api/diligence/evaluate", b"true", "bool_json_eval"),
        ("/api/diligence/upload-dataroom", b"[]", "list_json_upload"),
        ("/api/diligence/upload-dataroom", b'"str"', "str_json_upload"),
        ("/api/diligence/upload-dataroom", b"null", "null_json_upload"),
        ("/api/diligence/upload-dataroom", b"true", "bool_json_upload"),
        ("/api/diligence/evaluate", b'{"available_cash_usd_m": NaN}', "nan_cash_eval"),
        ("/api/diligence/evaluate", b'{"non_dilutive_grants_usd_m": NaN}', "nan_grants_eval"),
        ("/api/diligence/evaluate", b'{"device_asp_usd": Infinity}', "inf_asp_eval"),
        ("/api/diligence/evaluate", b'{"available_cash_usd_m": -Infinity}', "neginf_cash_eval"),
        ("/api/diligence/upload-dataroom", b'{"dataroom_json": {"available_cash_usd_m": NaN}}', "nan_cash_upload"),
        ("/api/diligence/upload-dataroom", b'{"dataroom_json": {"monthly_burn_usd_m": Infinity}}', "inf_burn_upload"),
        ("/api/diligence/upload-dataroom", b'{"dataroom_json": {"device_asp_usd": -Infinity}}', "neginf_asp_upload"),
    ]
    for path, payload, label in adversarial_raw:
        st, _, resp = _http_json(base_url, "POST", path, raw_bytes=payload, headers=auth_h)
        check(st == 400, f"adversarial {label}: expected 400, got {st} ({resp})")

    adversarial_objs: List[Tuple[str, Dict[str, Any], str]] = [
        ("/api/diligence/evaluate", {"available_cash_usd_m": True}, "bool_cash_eval"),
        ("/api/diligence/evaluate", {"device_asp_usd": False}, "bool_asp_eval"),
        ("/api/diligence/evaluate", {"non_dilutive_grants_usd_m": True}, "bool_grants_eval"),
        ("/api/diligence/evaluate", {"available_cash_usd_m": -5.0}, "neg_cash_eval"),
        ("/api/diligence/evaluate", {"available_cash_usd_m": 0.0}, "zero_cash_eval"),
        ("/api/diligence/evaluate", {"non_dilutive_grants_usd_m": -1.0}, "neg_grants_eval"),
        ("/api/diligence/evaluate", {"device_asp_usd": -38000.0}, "neg_asp_eval"),
        ("/api/diligence/evaluate", {"monthly_burn_usd_m": 0.0}, "zero_burn_eval"),
        ("/api/diligence/evaluate", {"startup_name": "A" * 500}, "oversized_name_eval"),
        ("/api/diligence/evaluate", {"available_cash_usd_m": "not_a_number"}, "str_num_eval"),
        ("/api/diligence/upload-dataroom", {}, "empty_upload"),
        ("/api/diligence/upload-dataroom", {"cap_table_csv": ""}, "empty_csv_upload"),
        ("/api/diligence/upload-dataroom", {"cap_table_csv": 12345}, "int_csv_upload"),
        ("/api/diligence/upload-dataroom", {"cap_table_csv": "shareholder,class\nAlice,Common"}, "missing_shares_col"),
        ("/api/diligence/upload-dataroom", {"cap_table_csv": "shareholder,class,shares,investment_usd\nAlice,Common,-500,0"}, "neg_shares_csv"),
        ("/api/diligence/upload-dataroom", {"cap_table_csv": "shareholder,class,shares,investment_usd\nAlice,Common,NaN,0"}, "nan_shares_csv"),
        ("/api/diligence/upload-dataroom", {"cap_table_csv": "shareholder,class,shares,investment_usd\nAlice,Common,Infinity,0"}, "inf_shares_csv"),
        ("/api/diligence/upload-dataroom", {"cap_table_csv": VALID_CAP_TABLE_CSV, "available_cash_usd_m": True}, "bool_cash_csv_upload"),
        ("/api/diligence/upload-dataroom", {"cap_table_csv": VALID_CAP_TABLE_CSV, "device_asp_usd": -100}, "neg_asp_csv_upload"),
        ("/api/diligence/upload-dataroom", {"cap_table_csv": "x" * 2_000_050}, "oversized_csv_upload"),
        ("/api/diligence/upload-dataroom", {"dataroom_json": {"available_cash_usd_m": -10}}, "neg_cash_json_upload"),
        ("/api/diligence/upload-dataroom", {"dataroom_json": {"monthly_burn_usd_m": 0}}, "zero_burn_json_upload"),
        ("/api/diligence/upload-dataroom", {"dataroom_json": {"non_dilutive_grants_usd_m": True}}, "bool_grants_json_upload"),
        ("/api/diligence/upload-dataroom", {"dataroom_json": ["not", "a", "dict"]}, "list_dataroom_json"),
    ]
    for path, payload, label in adversarial_objs:
        st, _, resp = _http_json(base_url, "POST", path, body=payload, headers=auth_h)
        check(st == 400, f"adversarial {label}: expected 400, got {st} ({resp})")

    # 12. Tenant purge
    st, _, prg = _http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_h)
    check(st == 200 and prg.get("ok") is True, f"DELETE /api/tenant/purge failed: {st} {prg}")

    return {"passed": True, "checks": checks}


# ==============================================================================
# DIMENSION 2: PROPERTY-BASED FUZZING (72 DETERMINISTIC SEEDED CASES)
# ==============================================================================
def run_dim2_property_fuzzing(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260417)
    st, _, tok_res = _http_json(base_url, "POST", "/api/auth/token", body={"tenant_id": "fuzz_tenant", "actor": "fuzz@neurovac.test"})
    assert st == 201 and tok_res.get("token")
    auth_h = {"Authorization": f"Bearer {tok_res['token']}"}

    modalities = ["endovascular", "intracortical", "ecog", "wireless_me", "tfus", "rapid_icu_eeg", "custom_mod"]
    total_cases = 72
    http_500s = 0
    valid_200s = 0
    rejected_400s = 0

    for i in range(total_cases):
        kind = i % 3
        inject_bad = (i % 5 == 0)

        if kind == 0:
            # /api/diligence/evaluate
            cash = rng.choice([-5.0, 0.0, True, "nan", "inf"]) if inject_bad else round(rng.uniform(0.5, 120.0), 2)
            grants = rng.choice([-2.0, False]) if (inject_bad and i % 2 == 0) else round(rng.uniform(0.0, 40.0), 2)
            asp = rng.choice([-1000.0, 0.0, "inf"]) if (inject_bad and i % 2 == 1) else round(rng.uniform(5000.0, 90000.0), 1)
            burn = round(rng.uniform(0.1, 4.0), 2)
            body = {
                "startup_name": f"FuzzEval-{i}",
                "modality": rng.choice(modalities),
                "available_cash_usd_m": cash,
                "non_dilutive_grants_usd_m": grants,
                "device_asp_usd": asp,
                "monthly_burn_usd_m": burn,
            }
            st, _, res = _http_json(base_url, "POST", "/api/diligence/evaluate", headers=auth_h, body=body)
        elif kind == 1:
            # /api/diligence/upload-dataroom (CAP_TABLE_CSV)
            if inject_bad:
                csv_txt = rng.choice([
                    "shareholder,class,shares,investment_usd\nFounder,Common,-100,0",
                    "shareholder,class,shares,investment_usd\nFounder,Common,NaN,0",
                    "shareholder,class,shares,investment_usd\nFounder,Common,0,0",
                ])
            else:
                f_shares = rng.randint(100_000, 9_000_000)
                v_shares = rng.randint(100_000, 9_000_000)
                csv_txt = (
                    "shareholder,class,shares,investment_usd\n"
                    f"Dr. Founder,Common,{f_shares},0\n"
                    f"Venture LP,Series A Preferred,{v_shares},{rng.randint(1_000_000, 30_000_000)}"
                )
            body = {
                "filename": f"fuzz_{i}.csv",
                "cap_table_csv": csv_txt,
                "startup_name": f"FuzzCSV-{i}",
                "modality": rng.choice(modalities),
                "available_cash_usd_m": round(rng.uniform(1.0, 80.0), 2),
                "non_dilutive_grants_usd_m": round(rng.uniform(0.0, 30.0), 2),
                "device_asp_usd": round(rng.uniform(10000.0, 80000.0), 1),
            }
            st, _, res = _http_json(base_url, "POST", "/api/diligence/upload-dataroom", headers=auth_h, body=body)
        else:
            # /api/diligence/upload-dataroom (DATAROOM_JSON)
            if inject_bad:
                dr = {
                    "startup_name": f"FuzzBadJSON-{i}",
                    "available_cash_usd_m": rng.choice([-1.0, 0.0, True, "NaN"]),
                    "monthly_burn_usd_m": rng.choice([0.0, -0.5, 1.0]),
                    "non_dilutive_grants_usd_m": rng.choice([-3.0, 5.0]),
                    "device_asp_usd": 38000.0,
                }
            else:
                dr = {
                    "startup_name": f"FuzzJSON-{i}",
                    "modality": rng.choice(modalities),
                    "available_cash_usd_m": round(rng.uniform(1.0, 80.0), 2),
                    "monthly_burn_usd_m": round(rng.uniform(0.1, 5.0), 2),
                    "non_dilutive_grants_usd_m": round(rng.uniform(0.0, 30.0), 2),
                    "device_asp_usd": round(rng.uniform(10000.0, 80000.0), 1),
                }
            st, _, res = _http_json(base_url, "POST", "/api/diligence/upload-dataroom", headers=auth_h, body={"filename": f"fuzz_{i}.json", "dataroom_json": dr})

        if st >= 500:
            http_500s += 1
        elif st == 400:
            rejected_400s += 1
        elif st == 200:
            if inject_bad:
                raise AssertionError(f"[Dim2 Fuzz] Case {i} with bad input failed open with HTTP 200: {res}")
            valid_200s += 1
            # Verify bounded finite outputs and fail-closed gate invariant
            coe = res["hospital_coe"]
            vc = res["venture_runway"]
            mc = res["monte_carlo"]
            up = res.get("upload_analysis")
            up_ok = True if up is None else bool(up["passed"])
            expected_investable = bool(up_ok and coe["passed"] and vc["passed"])
            if res["investable"] is not expected_investable:
                raise AssertionError(f"[Dim2 Fuzz] Gate invariant violated on case {i}: got {res['investable']} expected {expected_investable}")
            for metric_val in (
                coe["economics"]["hospital_margin_per_case_usd"],
                coe["economics"]["coe_breakeven_cases_per_yr"],
                coe["economics"]["manufacturer_gross_margin_pct"],
                vc["capital_model"]["runway_months"],
                vc["capital_model"]["milestone_buffer_months"],
                vc["capital_model"]["non_dilutive_share_pct"],
                mc["prob_reach_fih_within_runway_pct"],
            ):
                if not isinstance(metric_val, (int, float)) or not math.isfinite(float(metric_val)):
                    raise AssertionError(f"[Dim2 Fuzz] Non-finite output on case {i}: {metric_val!r}")
            if not (0.0 <= mc["prob_reach_fih_within_runway_pct"] <= 100.0):
                raise AssertionError(f"[Dim2 Fuzz] Probability out of [0,100]: {mc['prob_reach_fih_within_runway_pct']}")
        else:
            raise AssertionError(f"[Dim2 Fuzz] Unexpected status {st} on case {i}: {res}")

    if http_500s != 0:
        raise AssertionError(f"[Dim2 Fuzz] Encountered {http_500s} HTTP 500 errors")

    return {
        "passed": True,
        "total_cases": total_cases,
        "valid_200s": valid_200s,
        "rejected_400s": rejected_400s,
        "http_500s": http_500s,
    }


# ==============================================================================
# DIMENSION 3: MUTATION TESTING (6 TARGETED MUTANTS, 100.0% KILL SCORE)
# ==============================================================================
def _mutation_oracle() -> None:
    """Strict specification oracle that must pass on the real code and fail on every mutant."""
    # 1. Gate conjunction: if any gate is False, _compute_investable MUST be False
    good_coe = {"passed": True, "economics": {"hospital_margin_per_case_usd": 7000.0, "coe_breakeven_cases_per_yr": 6.9, "manufacturer_gross_margin_pct": 66.3}}
    good_vc = {"passed": True, "capital_model": {"runway_months": 31.1, "milestone_buffer_months": 11.1, "non_dilutive_share_pct": 25.4}}
    bad_coe = {**good_coe, "passed": False}
    assert nv_server._compute_investable(True, good_coe, good_vc) is True
    assert nv_server._compute_investable(False, good_coe, good_vc) is False
    assert nv_server._compute_investable(True, bad_coe, good_vc) is False

    # 2. Cap-table 20% founder/common threshold
    up_low = nv_server._parse_cap_table_csv(LOW_FOUNDER_CAP_TABLE_CSV)
    assert up_low["founder_common_pct"] == 10.0 and up_low["passed"] is False

    # 3. Dataroom 18-month runway threshold
    dr_short = nv_server._parse_dataroom_json({"available_cash_usd_m": 10.0, "monthly_burn_usd_m": 1.0, "non_dilutive_grants_usd_m": 2.0, "device_asp_usd": 38000.0})
    assert dr_short["implied_runway_months"] == 12.0 and dr_short["passed"] is False

    # 4. NaN / Inf rejection
    for bad_val in (float("nan"), float("inf"), float("-inf")):
        try:
            nv_server._parse_finite_float(bad_val, "x", strictly_positive=True)
            raise AssertionError(f"Expected ValueError for {bad_val}")
        except ValueError:
            pass

    # 5. Boolean rejection
    for bad_bool in (True, False):
        try:
            nv_server._parse_finite_float(bad_bool, "x", min_val=0.0)
            raise AssertionError(f"Expected ValueError for bool {bad_bool}")
        except ValueError:
            pass

    # 6. Negative / non-positive rejection
    try:
        nv_server._parse_finite_float(-5.0, "x", strictly_positive=True)
        raise AssertionError("Expected ValueError for negative number")
    except ValueError:
        pass


def run_dim3_mutation_testing() -> Dict[str, Any]:
    # Verify oracle passes on clean code first
    _mutation_oracle()

    mutants = [
        (
            "M1_gate_negation_or_logic",
            lambda: setattr(nv_server, "_compute_investable", lambda u, c, v: bool(u or c.get("passed") or v.get("passed"))),
            lambda orig: setattr(nv_server, "_compute_investable", orig),
            nv_server._compute_investable,
        ),
        (
            "M2_captable_threshold_lowered_to_5pct",
            lambda: setattr(nv_server, "CAP_TABLE_FOUNDER_MIN_PCT", 5.0),
            lambda orig: setattr(nv_server, "CAP_TABLE_FOUNDER_MIN_PCT", orig),
            nv_server.CAP_TABLE_FOUNDER_MIN_PCT,
        ),
        (
            "M3_dataroom_runway_threshold_lowered_to_6mo",
            lambda: setattr(nv_server, "DATAROOM_RUNWAY_MIN_MONTHS", 6.0),
            lambda orig: setattr(nv_server, "DATAROOM_RUNWAY_MIN_MONTHS", orig),
            nv_server.DATAROOM_RUNWAY_MIN_MONTHS,
        ),
        (
            "M4_nan_finite_check_removed",
            lambda: setattr(nv_server, "_parse_finite_float", lambda val, field, **kw: float(val)),
            lambda orig: setattr(nv_server, "_parse_finite_float", orig),
            nv_server._parse_finite_float,
        ),
        (
            "M5_bool_check_removed",
            lambda: setattr(
                nv_server,
                "_parse_finite_float",
                lambda val, field, *, min_val=None, max_val=None, strictly_positive=False: (
                    float(val) if math.isfinite(float(val)) and (not strictly_positive or float(val) > 0) else (_ for _ in ()).throw(ValueError("bad"))
                ),
            ),
            lambda orig: setattr(nv_server, "_parse_finite_float", orig),
            nv_server._parse_finite_float,
        ),
        (
            "M6_negative_positive_check_removed",
            lambda: setattr(
                nv_server,
                "_parse_finite_float",
                lambda val, field, **kw: (
                    (_ for _ in ()).throw(ValueError("bool")) if isinstance(val, bool)
                    else (float(val) if math.isfinite(float(val)) else (_ for _ in ()).throw(ValueError("nan")))
                ),
            ),
            lambda orig: setattr(nv_server, "_parse_finite_float", orig),
            nv_server._parse_finite_float,
        ),
    ]

    killed = 0
    details: List[str] = []
    for name, apply_mut, restore_mut, orig in mutants:
        apply_mut()
        try:
            _mutation_oracle()
            details.append(f"SURVIVED: {name}")
        except AssertionError:
            killed += 1
            details.append(f"KILLED: {name}")
        finally:
            restore_mut(orig)

    kill_pct = round(100.0 * killed / len(mutants), 1)
    if killed != len(mutants):
        raise AssertionError(f"[Dim3 Mutation] Kill score {kill_pct}% ({killed}/{len(mutants)}): {details}")

    return {"passed": True, "killed": killed, "total": len(mutants), "kill_pct": kill_pct, "details": details}


# ==============================================================================
# DIMENSION 4: LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# ==============================================================================
def run_dim4_load_concurrency(base_url: str) -> Dict[str, Any]:
    st, _, tok_res = _http_json(base_url, "POST", "/api/auth/token", body={"tenant_id": "load_tenant", "actor": "load@neurovac.test"})
    assert st == 201 and tok_res.get("token")
    auth_h = {"Authorization": f"Bearer {tok_res['token']}"}

    n_requests = 60
    max_workers = 20

    def _worker(idx: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        if idx % 3 == 0:
            code, _, _ = _http_json(
                base_url, "POST", "/api/diligence/evaluate", headers=auth_h,
                body={"startup_name": f"LoadCo-{idx}", "available_cash_usd_m": 28.0, "non_dilutive_grants_usd_m": 7.5, "device_asp_usd": 38000.0},
            )
        elif idx % 3 == 1:
            code, _, _ = _http_json(
                base_url, "POST", "/api/diligence/upload-dataroom", headers=auth_h,
                body={"filename": f"load_{idx}.csv", "cap_table_csv": VALID_CAP_TABLE_CSV, "startup_name": f"LoadCSV-{idx}"},
            )
        else:
            code, _, _ = _http_json(base_url, "GET", "/api/healthz")
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return code, dt_ms

    t_start = time.perf_counter()
    results: List[Tuple[int, float]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(_worker, i) for i in range(n_requests)]
        for f in concurrent.futures.as_completed(futs):
            results.append(f.result())
    total_s = time.perf_counter() - t_start

    errors = [code for code, _ in results if code != 200]
    latencies = sorted(ms for _, ms in results)
    p50 = round(statistics.median(latencies), 2)
    p95 = round(latencies[min(len(latencies) - 1, int(0.95 * len(latencies)))], 2)
    req_per_s = round(n_requests / max(total_s, 1e-6), 1)
    error_rate_pct = round(100.0 * len(errors) / n_requests, 2)

    if errors:
        raise AssertionError(f"[Dim4 Load] {len(errors)}/{n_requests} failed (codes={errors[:10]})")

    return {
        "passed": True,
        "requests": n_requests,
        "workers": max_workers,
        "error_rate_pct": error_rate_pct,
        "p50_ms": p50,
        "p95_ms": p95,
        "req_per_s": req_per_s,
    }


# ==============================================================================
# DIMENSIONS 5 & 6: PLAYWRIGHT E2E + UX / HCI & ACCESSIBILITY AUDIT
# ==============================================================================
def run_dim5_and_dim6_playwright(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    banned_meta = ["in plain english", "zero background", "no jargon", "cliche", "cliché"]
    e2e_checks = 0
    hci_checks = 0
    overflow_desktop = 0
    overflow_mobile = 0

    def _audit_hci(page: Any, label: str) -> int:
        nonlocal hci_checks
        metrics = page.evaluate("""() => {
            const overflow = document.documentElement.scrollWidth - window.innerWidth;
            const mains = document.querySelectorAll('main').length;
            const h1s = document.querySelectorAll('h1').length;
            const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
            let skippedHeading = false;
            for (let i = 1; i < headings.length; i++) {
                if (headings[i] > headings[i - 1] + 1) skippedHeading = true;
            }
            const visibleSvgs = Array.from(document.querySelectorAll('svg')).filter(s => {
                const style = getComputedStyle(s);
                return s.getAttribute('aria-hidden') !== 'true' && !s.hidden && style.display !== 'none' && s.getBoundingClientRect().width > 0;
            });
            const unlabeledSvgs = visibleSvgs.filter(s => !(s.getAttribute('aria-label') || s.getAttribute('aria-labelledby'))).length;
            const primaryBtns = Array.from(document.querySelectorAll('button.btn, button.chip')).filter(b => {
                const r = b.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
            });
            const smallBtns = primaryBtns.filter(b => b.getBoundingClientRect().height < 36).map(b => ({text: b.textContent.trim(), h: b.getBoundingClientRect().height}));
            const cs = getComputedStyle(document.documentElement);
            const tokens = {
                paper: cs.getPropertyValue('--paper').trim().toLowerCase(),
                card: cs.getPropertyValue('--card').trim().toLowerCase(),
                espresso: cs.getPropertyValue('--espresso').trim().toLowerCase(),
                ink: cs.getPropertyValue('--ink').trim().toLowerCase(),
                rust: cs.getPropertyValue('--rust').trim().toLowerCase(),
            };
            const bodyText = (document.body.innerText || '').toLowerCase();
            return {overflow, mains, h1s, skippedHeading, visibleSvgs: visibleSvgs.length, unlabeledSvgs, smallBtns, tokens, bodyText};
        }""")

        if metrics["overflow"] > 2:
            raise AssertionError(f"[Dim6 HCI {label}] Horizontal overflow: {metrics['overflow']}px")
        hci_checks += 1
        if metrics["mains"] != 1:
            raise AssertionError(f"[Dim6 HCI {label}] Expected 1 <main>, found {metrics['mains']}")
        hci_checks += 1
        if metrics["h1s"] != 1:
            raise AssertionError(f"[Dim6 HCI {label}] Expected 1 <h1>, found {metrics['h1s']}")
        hci_checks += 1
        if metrics["skippedHeading"]:
            raise AssertionError(f"[Dim6 HCI {label}] Skipped heading level detected")
        hci_checks += 1
        if metrics["visibleSvgs"] < 2 or metrics["unlabeledSvgs"] != 0:
            raise AssertionError(f"[Dim6 HCI {label}] SVG ARIA failure: visible={metrics['visibleSvgs']} unlabeled={metrics['unlabeledSvgs']}")
        hci_checks += 1
        if metrics["smallBtns"]:
            raise AssertionError(f"[Dim6 HCI {label}] Buttons under 36px height: {metrics['smallBtns']}")
        hci_checks += 1
        for phrase in banned_meta:
            if phrase in metrics["bodyText"]:
                raise AssertionError(f"[Dim6 HCI {label}] Self-referential meta-copy found: {phrase!r}")
        hci_checks += 1

        # Verify House Design Style tokens in light theme
        if page.evaluate("() => document.documentElement.getAttribute('data-theme')") != "dark":
            toks = metrics["tokens"]
            assert toks["paper"] == "#f4ede1", f"paper token={toks['paper']}"
            assert toks["card"] == "#fbf8f2", f"card token={toks['card']}"
            assert toks["espresso"] == "#2a1f19", f"espresso token={toks['espresso']}"
            assert toks["ink"] == "#211a16", f"ink token={toks['ink']}"
            assert toks["rust"] == "#9b4019", f"rust token={toks['rust']}"
            hci_checks += 1

        return int(metrics["overflow"])

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # ---- DESKTOP (1440x900) ----
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, color_scheme="light")
        page = ctx.new_page()
        console_errs: List[str] = []
        page_errs: List[str] = []
        page.on("console", lambda m: console_errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errs.append(str(e)))

        page.goto(base_url + "/", wait_until="networkidle")
        page.wait_for_function("() => document.getElementById('auth-status').textContent.includes('shared demo')")
        e2e_checks += 1

        overflow_desktop = _audit_hci(page, "desktop_initial")

        # Keyboard Tab focusability
        page.keyboard.press("Tab")
        first_focus = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
        page.keyboard.press("Tab")
        second_focus = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
        assert first_focus in ("A", "BUTTON", "INPUT") and second_focus in ("A", "BUTTON", "INPUT"), f"Tab focus failed: {first_focus} -> {second_focus}"
        hci_checks += 1

        # Verify runway ruler SVG drawn
        assert page.locator("#rrSvg rect").count() >= 1, "Runway ruler SVG did not draw"
        e2e_checks += 1

        # Passing workflow (default example cap table)
        page.click("#runBtn")
        page.wait_for_selector("#verdict")
        verdict_txt = page.locator("#verdict").inner_text()
        assert "Worth a closer look" in verdict_txt, f"Expected passing verdict, got: {verdict_txt}"
        assert not page.locator("#pdfBtn").is_disabled(), "PDF button stayed disabled"
        assert not page.locator("#zipBtn").is_disabled(), "ZIP button stayed disabled"
        e2e_checks += 1

        # Audit overflow after results render
        overflow_desktop = max(overflow_desktop, _audit_hci(page, "desktop_after_result"))

        # Test PDF & ZIP download controls (verify download completes without error)
        with page.expect_download():
            page.click("#pdfBtn")
        page.wait_for_function("() => document.getElementById('dlStatus').textContent.includes('downloading')")
        with page.expect_download():
            page.click("#zipBtn")
        page.wait_for_function("() => document.getElementById('dlStatus').textContent.includes('downloading')")
        e2e_checks += 1

        # Slider interaction -> stale banner appears & cash input syncs
        page.locator("#cashR").fill("45")
        page.locator("#cashR").dispatch_event("input")
        assert page.locator("#cash").input_value() == "45", "Slider did not sync #cash input"
        assert not page.locator("#stale").is_hidden(), "Stale banner did not appear after slider change"
        e2e_checks += 1

        # Failing workflow: switch to JSON cash mode with failing numbers
        page.click('input[name="mode"][value="json"]')
        page.fill("#cash", "5")
        page.fill("#burn", "2")
        page.fill("#grants", "0")
        page.fill("#asp", "60000")
        page.click("#runBtn")
        page.wait_for_function("() => document.getElementById('verdict') && document.getElementById('verdict').classList.contains('is-hold')")
        hold_txt = page.locator("#verdict").inner_text()
        assert "Hold: issues to ask about" in hold_txt, f"Expected Hold verdict, got: {hold_txt}"
        e2e_checks += 1

        # Validation error check (empty startup name)
        page.fill("#startupName", "")
        page.click("#runBtn")
        assert page.locator("#startupName").get_attribute("aria-invalid") == "true", "Missing aria-invalid on empty startupName"
        assert "Enter a startup name" in page.locator("#name-err").inner_text()
        e2e_checks += 1

        # Restore example button
        page.click("#loadExample")
        assert page.locator("#startupName").input_value() == "VenoLink Stent-16 (example)"
        e2e_checks += 1

        # Theme toggle & Print control
        page.click("[data-sd-theme-toggle]")
        assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
        page.click("[data-sd-theme-toggle]")
        assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"
        page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
        page.click("[data-sd-print]")
        assert page.evaluate("() => window.__printed === true"), "Print button did not call window.print()"
        e2e_checks += 1

        assert not console_errs, f"Desktop console errors: {console_errs}"
        assert not page_errs, f"Desktop page errors: {page_errs}"
        ctx.close()

        # ---- MOBILE (390x844) ----
        m_ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme="light")
        m_page = m_ctx.new_page()
        m_console_errs: List[str] = []
        m_page_errs: List[str] = []
        m_page.on("console", lambda m: m_console_errs.append(m.text) if m.type == "error" else None)
        m_page.on("pageerror", lambda e: m_page_errs.append(str(e)))

        m_page.goto(base_url + "/", wait_until="networkidle")
        m_page.wait_for_function("() => document.getElementById('auth-status').textContent.includes('shared demo')")
        overflow_mobile = _audit_hci(m_page, "mobile_initial")

        m_page.click("#runBtn")
        m_page.wait_for_selector("#verdict")
        assert "Worth a closer look" in m_page.locator("#verdict").inner_text()
        overflow_mobile = max(overflow_mobile, _audit_hci(m_page, "mobile_after_result"))
        e2e_checks += 1

        assert not m_console_errs, f"Mobile console errors: {m_console_errs}"
        assert not m_page_errs, f"Mobile page errors: {m_page_errs}"
        m_ctx.close()
        browser.close()

    return {
        "passed": True,
        "e2e_checks": e2e_checks,
        "hci_checks": hci_checks,
        "overflow_desktop_px": overflow_desktop,
        "overflow_mobile_px": overflow_mobile,
        "console_errors": 0,
        "page_errors": 0,
    }


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="nv_qa_") as tmp:
        srv, _thread, base_url = _start_ephemeral_server(Path(tmp))
        try:
            d1 = run_dim1_backend_api_tests(base_url, srv)
            print(f"[PASS] Dim 1 Backend API & Contract: {d1['checks']} assertions passed, 0 HTTP 500s")

            d2 = run_dim2_property_fuzzing(base_url)
            print(f"[PASS] Dim 2 Property-Based Fuzzing: {d2['total_cases']} cases ({d2['valid_200s']} valid 200s, {d2['rejected_400s']} fail-closed 400s, {d2['http_500s']} HTTP 500s)")

            d3 = run_dim3_mutation_testing()
            print(f"[PASS] Dim 3 Mutation Testing: {d3['killed']}/{d3['total']} killed ({d3['kill_pct']}%)")

            d4 = run_dim4_load_concurrency(base_url)
            print(f"[PASS] Dim 4 Load & Concurrency: {d4['requests']} reqs ({d4['workers']} workers) | err={d4['error_rate_pct']}% | p50={d4['p50_ms']}ms | p95={d4['p95_ms']}ms | {d4['req_per_s']} req/s")

            d56 = run_dim5_and_dim6_playwright(base_url)
            print(f"[PASS] Dim 5 Playwright E2E (1440x900 & 390x844): {d56['e2e_checks']} workflows passed | console_err=0 | page_err=0")
            print(f"[PASS] Dim 6 UX / HCI & Accessibility: {d56['hci_checks']} checks passed | desktop_overflow={d56['overflow_desktop_px']}px | mobile_overflow={d56['overflow_mobile_px']}px")
        finally:
            srv.shutdown()
            srv.server_close()

    print("\nALL 6 DIMENSIONS PASSED (100% PASS) for neurovac-diligence.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
