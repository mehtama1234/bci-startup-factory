"""Comprehensive 6-Dimension QA Verification Suite for NeuroTrial Ops (products/neurotrial-ops).

Covers:
  1. Backend API & Contract Tests (all GET/POST/DELETE/OPTIONS routes + adversarial inputs)
  2. Property-Based Fuzzing (72 deterministic seeded cases, fail-closed invariants, 0 HTTP 500s)
  3. Mutation Testing (6 targeted gate/threshold/NaN/bool/negative mutants, 100.0% kill score)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(max_workers=20))
  5. Frontend E2E via Playwright (Desktop 1440x900 & Mobile 390x844)
  6. UX / HCI & Accessibility Audit (0px overflow, landmarks, headings, ARIA, tap targets, palette)

Run directly:
    python tests/products/test_neurotrial-ops_full_suite.py
"""
from __future__ import annotations

import concurrent.futures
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
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SERVER_PATH = REPO_ROOT / "products" / "neurotrial-ops" / "server.py"
INDEX_PATH = REPO_ROOT / "products" / "neurotrial-ops" / "index.html"


def _load_server_module():
    spec = importlib.util.spec_from_file_location("neurotrial_ops_server", SERVER_PATH)
    assert spec and spec.loader, f"Unable to load {SERVER_PATH}"
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


srv_mod = _load_server_module()
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class LiveTestServer:
    """Context manager launching NeuroTrial Ops on an ephemeral loopback port with temp SQLite dir."""

    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="neurotrial_qa_")
        self.data_dir = Path(self._tmp.name)
        self.srv = srv_mod.build_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def __enter__(self) -> "LiveTestServer":
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=5)
        self._tmp.cleanup()


def http_req(
    base_url: str,
    method: str,
    path: str,
    *,
    body: Any = None,
    raw_bytes: Optional[bytes] = None,
    headers: Optional[Dict[str, str]] = None,
    timeout: float = 15.0,
) -> Tuple[int, Dict[str, str], bytes]:
    hdrs = dict(headers or {})
    data: Optional[bytes] = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=hdrs, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers.items()), err.read()


def http_json(
    base_url: str,
    method: str,
    path: str,
    *,
    body: Any = None,
    raw_bytes: Optional[bytes] = None,
    headers: Optional[Dict[str, str]] = None,
) -> Tuple[int, Dict[str, str], Any]:
    status, hdrs, raw = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers)
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except Exception:
        parsed = raw.decode("utf-8", errors="replace")
    return status, hdrs, parsed


def make_csv(rows: List[Tuple[str, str, str, str]]) -> str:
    lines = ["subject_id,site_id,arm,eligible"]
    for sid, site, arm, elig in rows:
        lines.append(f"{sid},{site},{arm},{elig}")
    return "\n".join(lines)


# =============================================================================
# 1. BACKEND API & CONTRACT TESTS
# =============================================================================
def run_backend_contract_tests() -> Dict[str, Any]:
    passed = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal passed
        if not cond:
            raise AssertionError(f"[Backend Contract FAIL] {msg}")
        passed += 1

    with LiveTestServer() as ts:
        # Socket backlog check
        check(ts.srv.request_queue_size == 128, f"Expected request_queue_size=128, got {ts.srv.request_queue_size}")

        # Static HTML routes
        for route in ("/", "/app"):
            st, hdrs, raw = http_req(ts.base_url, "GET", route)
            check(st == 200, f"GET {route} expected 200, got {st}")
            text = raw.decode("utf-8")
            check("NeuroTrial Ops" in text and "#f4ede1" in text, f"GET {route} missing expected HTML/palette")
            check("X-Content-Type-Options" in hdrs or "x-content-type-options" in {k.lower() for k in hdrs}, "Missing security headers")

        # OPTIONS preflight
        st, _, _ = http_req(ts.base_url, "OPTIONS", "/api/trial/orchestrate")
        check(st == 204, f"OPTIONS expected 204, got {st}")

        # Healthz & Pricing
        st, _, d = http_json(ts.base_url, "GET", "/api/healthz")
        check(st == 200 and d["status"] == "ok" and d["product"] == "neurotrial-ops", f"healthz failed: {st} {d}")

        st, _, d = http_json(ts.base_url, "GET", "/api/pricing")
        check(st == 200 and d["ok"] and len(d["tiers"]) == 2, f"pricing failed: {st} {d}")

        # Auth register / duplicate / invalid / login / token
        st, _, d = http_json(ts.base_url, "POST", "/api/auth/register", body={"email": "bad-email", "password": "password123"})
        check(st == 400 and not d["ok"], f"invalid email should 400: {st} {d}")

        st, _, d = http_json(ts.base_url, "POST", "/api/auth/register", body={"email": "qa@example.com", "password": "short"})
        check(st == 400 and not d["ok"], f"short password should 400: {st} {d}")

        st, _, d = http_json(ts.base_url, "POST", "/api/auth/register", body={"email": "qa@example.com", "password": "Password123!"})
        check(st == 201 and d["ok"] and "token" in d, f"register failed: {st} {d}")
        tok = d["token"]
        auth = {"Authorization": f"Bearer {tok}"}

        st, _, d = http_json(ts.base_url, "POST", "/api/auth/register", body={"email": "qa@example.com", "password": "Password123!"})
        check(st == 409 and d.get("error") == "email_already_registered", f"duplicate register should 409: {st} {d}")

        st, _, d = http_json(ts.base_url, "POST", "/api/auth/login", body={"email": "qa@example.com", "password": "wrongpassword"})
        check(st == 401 and not d["ok"], f"bad login should 401: {st} {d}")

        st, _, d = http_json(ts.base_url, "POST", "/api/auth/login", body={"email": "qa@example.com", "password": "Password123!"})
        check(st == 200 and d["ok"] and "token" in d, f"valid login failed: {st} {d}")

        st, _, d = http_json(ts.base_url, "POST", "/api/auth/token", body={"tenant_id": "t_demo", "actor": "a@example.com"})
        check(st == 201 and d["ok"] and "token" in d, f"auth/token failed: {st} {d}")

        # Billing checkout & webhook
        st, _, d = http_json(ts.base_url, "POST", "/api/billing/checkout", body={"plan_id": "trialops_pro", "email": "qa@example.com"})
        check(st == 201 and d["ok"] and d["checkout_session_id"].startswith("cs_live_"), f"billing checkout failed: {st} {d}")

        wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
        st, _, _ = http_json(ts.base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "bad"})
        check(st == 400, f"bad webhook sig should 400, got {st}")

        sig = hmac.new(b"whsec_dev_neurotrial-ops", wh_payload, hashlib.sha256).hexdigest()
        st, _, d = http_json(ts.base_url, "POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": sig})
        check(st == 200 and d["ok"] and d["received"], f"valid webhook failed: {st} {d}")

        # Unauthenticated rejection
        for m, p in [
            ("POST", "/api/trial/orchestrate"),
            ("POST", "/api/trial/upload-cohort"),
            ("GET", "/api/trial/export.pdf"),
            ("GET", "/api/trial/export.zip"),
            ("GET", "/api/runs/history"),
        ]:
            st, _, _ = http_json(ts.base_url, m, p, body={} if m == "POST" else None)
            check(st == 401, f"Unauth {m} {p} expected 401, got {st}")

        # Export before any runs -> 404
        for exp_p in ("/api/trial/export.pdf", "/api/trial/export.zip"):
            st, _, d = http_json(ts.base_url, "GET", exp_p, headers=auth)
            check(st == 404 and d.get("error") == "no_trial_runs_to_export", f"empty export {exp_p} expected 404, got {st} {d}")

        # Enterprise API keys, usage, webhooks, subscription
        st, _, d = http_json(ts.base_url, "POST", "/api/keys", body={"label": "QA Key"}, headers=auth)
        check(st == 201 and d["ok"], f"create key failed: {st} {d}")
        api_key_secret = d["key"]["api_key"]
        api_key_id = d["key"]["key_id"]

        st, _, d = http_json(ts.base_url, "GET", "/api/keys", headers={"X-API-Key": api_key_secret})
        check(st == 200 and d["ok"] and len(d["keys"]) == 1, f"list keys via X-API-Key failed: {st} {d}")

        st, _, d = http_json(ts.base_url, "DELETE", f"/api/keys/{api_key_id}", headers=auth)
        check(st == 200 and d["revoked"], f"revoke key failed: {st} {d}")

        st, _, _ = http_json(ts.base_url, "DELETE", "/api/keys/nonexistent", headers=auth)
        check(st == 404, f"revoke unknown key expected 404, got {st}")

        st, _, d = http_json(ts.base_url, "GET", "/api/usage", headers=auth)
        check(st == 200 and d["ok"], f"usage failed: {st} {d}")

        st, _, d = http_json(ts.base_url, "GET", "/api/billing/subscription", headers=auth)
        check(st == 200 and d["ok"], f"subscription failed: {st} {d}")

        st, _, d = http_json(ts.base_url, "POST", "/api/webhooks", body={"url": "https://example.com/hook"}, headers=auth)
        check(st == 201 and d["ok"], f"create webhook failed: {st} {d}")
        wh_id = d["webhook"]["webhook_id"]

        st, _, d = http_json(ts.base_url, "GET", "/api/webhooks", headers=auth)
        check(st == 200 and len(d["webhooks"]) == 1, f"list webhooks failed: {st} {d}")

        st, _, d = http_json(ts.base_url, "POST", "/api/webhooks/test", body={"webhook_id": wh_id}, headers=auth)
        check(st == 200 and d["ok"], f"test webhook failed: {st} {d}")

        st, _, _ = http_json(ts.base_url, "POST", "/api/webhooks/test", body={"webhook_id": "missing"}, headers=auth)
        check(st == 404, f"missing webhook test expected 404, got {st}")

        # Orchestrate: passing run
        st, _, d = http_json(
            ts.base_url,
            "POST",
            "/api/trial/orchestrate",
            body={
                "trial_name": "CortiSense Pivotal",
                "target_enrollment": 40,
                "clinical_sites": 8,
                "target_lpi_months": 18,
                "days_from_fpi_to_registration": 7,
                "lay_summary_fk_grade": 7.8,
                "enrolled_commercial_patients": 240,
                "followup_retention_5yr_pct": 89.5,
                "explant_free_survival_5yr_pct": 94.2,
            },
            headers=auth,
        )
        check(st == 200 and d["ok"] and d["trial_ready"] is True, f"passing orchestrate failed: {st} {d}")

        # Orchestrate: failing enrollment / CTgov / RWE
        st, _, d = http_json(
            ts.base_url,
            "POST",
            "/api/trial/orchestrate",
            body={"trial_name": "Slow Trial", "target_enrollment": 120, "clinical_sites": 2, "target_lpi_months": 12},
            headers=auth,
        )
        check(st == 200 and d["ok"] and d["trial_ready"] is False and d["enrollment"]["passed"] is False, f"failing enrollment failed: {st} {d}")

        st, _, d = http_json(
            ts.base_url,
            "POST",
            "/api/trial/orchestrate",
            body={"days_from_fpi_to_registration": 30, "lay_summary_fk_grade": 11.2},
            headers=auth,
        )
        check(st == 200 and d["trial_ready"] is False and d["ctgov_prs"]["passed"] is False, f"failing ctgov failed: {st} {d}")

        st, _, d = http_json(
            ts.base_url,
            "POST",
            "/api/trial/orchestrate",
            body={"followup_retention_5yr_pct": 79.0, "explant_free_survival_5yr_pct": 85.0},
            headers=auth,
        )
        check(st == 200 and d["trial_ready"] is False and d["rwe_522"]["passed"] is False, f"failing rwe failed: {st} {d}")

        # Upload cohort: passing, failing (>45%), BOM-prefixed, 0-eligible
        pass_rows = [(f"SUB-{i:03d}", f"SITE-0{(i % 8) + 1}", "Active", "true" if i % 7 != 0 else "false") for i in range(1, 33)]
        st, _, d = http_json(
            ts.base_url,
            "POST",
            "/api/trial/upload-cohort",
            body={"filename": "example_cohort.csv", "trial_name": "Upload Pass", "cohort_csv": "\ufeff" + make_csv(pass_rows)},
            headers=auth,
        )
        check(st == 200 and d["ok"] and d["trial_ready"] is True and d["cohort_qc"]["passed"] is True, f"upload pass failed: {st} {d}")

        fail_rows = [(f"SUB-{i:03d}", f"SITE-0{(i % 8) + 1}", "Active", "true" if i % 2 == 0 else "false") for i in range(1, 33)]
        st, _, d = http_json(
            ts.base_url,
            "POST",
            "/api/trial/upload-cohort",
            body={"filename": "bad.csv", "trial_name": "Upload Fail", "cohort_csv": make_csv(fail_rows)},
            headers=auth,
        )
        check(st == 200 and d["ok"] and d["trial_ready"] is False and d["cohort_qc"]["passed"] is False, f"upload fail check: {st} {d}")

        zero_rows = [(f"SUB-{i:03d}", "SITE-01", "Active", "no") for i in range(1, 11)]
        st, _, d = http_json(
            ts.base_url,
            "POST",
            "/api/trial/upload-cohort",
            body={"filename": "zero.csv", "cohort_csv": make_csv(zero_rows)},
            headers=auth,
        )
        check(st == 200 and d["cohort_qc"]["eligible_subjects"] == 0 and d["cohort_qc"]["passed"] is False and d["trial_ready"] is False, f"zero eligible failed: {st} {d}")

        # Runs history & verify
        st, _, hist = http_json(ts.base_url, "GET", "/api/runs/history", headers=auth)
        check(st == 200 and hist["ok"] and hist["count"] >= 7, f"history failed: {st} {hist}")
        run_id = hist["runs"][0]["run_id"]
        st, _, ver = http_json(ts.base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth)
        check(st == 200 and ver["ok"] and ver.get("integrity_valid") is True, f"verify run failed: {st} {ver}")
        st, _, _ = http_json(ts.base_url, "GET", "/api/runs/nonexistent/verify", headers=auth)
        check(st == 404, f"verify missing run expected 404, got {st}")

        # Header injection & filename sanitization tests
        st, _, d = http_json(
            ts.base_url,
            "POST",
            "/api/trial/orchestrate",
            body={"trial_name": "Evil\r\nX-Injected: pwned"},
            headers=auth,
        )
        check(st == 400 and not d["ok"], f"CRLF in trial_name must be rejected 400, got {st} {d}")

        st, _, d = http_json(
            ts.base_url,
            "POST",
            "/api/trial/orchestrate",
            body={"trial_name": 'Trial "../secret"; filename="evil.exe"'},
            headers=auth,
        )
        check(st == 200 and d["ok"], f"special chars in trial_name should succeed and sanitize on export: {st} {d}")

        st, hdrs, pdf_bytes = http_req(ts.base_url, "GET", "/api/trial/export.pdf", headers=auth)
        cd = hdrs.get("Content-Disposition") or hdrs.get("content-disposition") or ""
        check(st == 200 and pdf_bytes.startswith(b"%PDF"), f"PDF export invalid: {st}")
        check(".." not in cd and "/" not in cd and "\\" not in cd and "\r" not in cd and "\n" not in cd, f"Unsafe Content-Disposition: {cd}")
        check(re.match(r'^attachment; filename="neurotrial_[a-z0-9_-]+_readiness\.pdf"$', cd) is not None, f"Unexpected PDF Content-Disposition: {cd}")

        st, hdrs, zip_bytes = http_req(ts.base_url, "GET", "/api/trial/export.zip", headers=auth)
        cd_z = hdrs.get("Content-Disposition") or hdrs.get("content-disposition") or ""
        check(st == 200 and zipfile.is_zipfile(io.BytesIO(zip_bytes)), f"ZIP export invalid: {st}")
        check(re.match(r'^attachment; filename="neurotrial_[a-z0-9_-]+_report_and_data\.zip"$', cd_z) is not None, f"Unexpected ZIP Content-Disposition: {cd_z}")

        # Adversarial payloads (0 HTTP 500s, all 400)
        adversarial_raw = [
            b"{broken json",
            b"[]",
            b'"just a string"',
            b"null",
            b"true",
            b"12345",
            b'{"lay_summary_fk_grade": NaN}',
            b'{"followup_retention_5yr_pct": NaN}',
            b'{"explant_free_survival_5yr_pct": Infinity}',
            b'{"lay_summary_fk_grade": -Infinity}',
            b'{"target_enrollment": true}',
            b'{"clinical_sites": false}',
            b'{"days_from_fpi_to_registration": false}',
            b'{"days_from_fpi_to_registration": -5}',
            b'{"target_enrollment": -10}',
            b'{"target_enrollment": 40.5}',
            b'{"clinical_sites": 0}',
            b'{"clinical_sites": 999999}',
            b'{"target_lpi_months": 0}',
            b'{"followup_retention_5yr_pct": 150.0}',
            b'{"explant_free_survival_5yr_pct": -1.0}',
            b'{"enrolled_commercial_patients": -5}',
            b'{"lay_summary_fk_grade": "NaN"}',
            b'{"followup_retention_5yr_pct": "Infinity"}',
            json.dumps({"trial_name": "A" * 250}).encode("utf-8"),
            json.dumps({"trial_name": ""}).encode("utf-8"),
            json.dumps({"trial_name": 12345}).encode("utf-8"),
        ]
        for payload in adversarial_raw:
            st, _, d = http_json(ts.base_url, "POST", "/api/trial/orchestrate", raw_bytes=payload, headers=auth)
            check(st == 400, f"Adversarial orchestrate payload {payload[:60]!r} expected 400, got {st} {d}")

        adversarial_upload = [
            b"[]",
            b'"str"',
            b"null",
            b"true",
            b"{}",
            b'{"cohort_csv": ""}',
            b'{"cohort_csv": "   "}',
            b'{"cohort_csv": 12345}',
            b'{"cohort_csv": true}',
            b'{"cohort_csv": "subject_id,site_id,eligible"}',
            json.dumps({"cohort_csv": "subject_id,eligible\nSUB-1,true\x00"}).encode("utf-8"),
            json.dumps({"cohort_csv": "a,b\n" + ("1,2\n" * 600000)}).encode("utf-8"),
            json.dumps({"filename": "bad\r\nname.csv", "cohort_csv": "site_id,eligible\nS1,true"}).encode("utf-8"),
        ]
        for payload in adversarial_upload:
            st, _, d = http_json(ts.base_url, "POST", "/api/trial/upload-cohort", raw_bytes=payload, headers=auth)
            check(st == 400, f"Adversarial upload payload {payload[:60]!r} expected 400, got {st} {d}")

        # Unknown route & tenant purge
        st, _, _ = http_json(ts.base_url, "GET", "/api/unknown/route", headers=auth)
        check(st == 404, f"Unknown route expected 404, got {st}")

        st, _, d = http_json(ts.base_url, "DELETE", "/api/tenant/purge", headers=auth)
        check(st == 200 and d["ok"], f"tenant purge failed: {st} {d}")

    return {"passed": passed, "status": "PASS"}


# =============================================================================
# 2. PROPERTY-BASED FUZZING (72 deterministic seeded cases)
# =============================================================================
def run_property_fuzzing() -> Dict[str, Any]:
    rng = random.Random(20260405)
    total_cases = 72
    http_500s = 0
    valid_200s = 0
    rejected_400s = 0

    with LiveTestServer() as ts:
        st, _, d = http_json(ts.base_url, "POST", "/api/auth/token", body={"tenant_id": "fuzz_t", "actor": "fuzz@example.com"})
        assert st == 201
        auth = {"Authorization": f"Bearer {d['token']}"}

        # 48 orchestrate cases (32 valid randomized, 16 adversarial randomized)
        for i in range(48):
            if i < 32:
                payload = {
                    "trial_name": f"Fuzz Trial {i}",
                    "target_enrollment": rng.randint(5, 500),
                    "clinical_sites": rng.randint(1, 60),
                    "target_lpi_months": rng.randint(1, 48),
                    "days_from_fpi_to_registration": rng.randint(0, 365),
                    "lay_summary_fk_grade": round(rng.uniform(1.0, 20.0), 2),
                    "enrolled_commercial_patients": rng.randint(0, 100000),
                    "followup_retention_5yr_pct": round(rng.uniform(0.0, 100.0), 2),
                    "explant_free_survival_5yr_pct": round(rng.uniform(0.0, 100.0), 2),
                }
                st, _, res = http_json(ts.base_url, "POST", "/api/trial/orchestrate", body=payload, headers=auth)
                if st >= 500:
                    http_500s += 1
                assert st == 200, f"Valid fuzz case {i} expected 200, got {st}: {res}"
                valid_200s += 1

                # Gate invariants
                e_ok = res["enrollment"]["passed"]
                g_ok = res["ctgov_prs"]["passed"]
                w_ok = res["rwe_522"]["passed"]
                assert res["trial_ready"] == bool(e_ok and g_ok and w_ok), f"Gate conjunction violated on case {i}"

                # Never fail open on any statutory/safety threshold
                if payload["days_from_fpi_to_registration"] > 21 or payload["lay_summary_fk_grade"] > 9.0:
                    assert g_ok is False and res["trial_ready"] is False, f"CT.gov failed open on case {i}: {payload}"
                if payload["followup_retention_5yr_pct"] < 85.0 or payload["explant_free_survival_5yr_pct"] < 90.0:
                    assert w_ok is False and res["trial_ready"] is False, f"RWE failed open on case {i}: {payload}"
                if res["enrollment"]["projected_lpi_month"] > payload["target_lpi_months"]:
                    assert e_ok is False and res["trial_ready"] is False, f"Enrollment failed open on case {i}"

                # Finite & bounded outputs
                assert 1 <= res["enrollment"]["projected_lpi_month"] <= 48
                assert res["enrollment"]["months_slip"] >= 0
                assert math.isfinite(res["rwe_522"]["surveillance"]["real_world_to_pivotal_sae_ratio"])
            else:
                # Adversarial fuzzing: inject NaN, Inf, bool, negative, out-of-range
                choice = i % 8
                if choice == 0:
                    raw = b'{"lay_summary_fk_grade": NaN, "days_from_fpi_to_registration": 5}'
                elif choice == 1:
                    raw = b'{"followup_retention_5yr_pct": Infinity}'
                elif choice == 2:
                    raw = b'{"explant_free_survival_5yr_pct": -Infinity}'
                elif choice == 3:
                    raw = json.dumps({"target_enrollment": rng.choice([True, False])}).encode()
                elif choice == 4:
                    raw = json.dumps({"days_from_fpi_to_registration": -rng.randint(1, 500)}).encode()
                elif choice == 5:
                    raw = json.dumps({"clinical_sites": rng.choice([-5, 0, 61, 5000])}).encode()
                elif choice == 6:
                    raw = json.dumps({"followup_retention_5yr_pct": rng.uniform(100.1, 500.0)}).encode()
                else:
                    raw = json.dumps({"lay_summary_fk_grade": rng.uniform(-50.0, 0.9)}).encode()
                st, _, res = http_json(ts.base_url, "POST", "/api/trial/orchestrate", raw_bytes=raw, headers=auth)
                if st >= 500:
                    http_500s += 1
                assert st == 400, f"Adversarial fuzz {i} expected 400, got {st}: {res}"
                rejected_400s += 1

        # 24 randomized cohort CSV cases
        for i in range(24):
            n_rows = rng.randint(5, 80)
            p_elig = rng.uniform(0.0, 1.0)
            n_sites = rng.randint(1, 12)
            rows = []
            elig_count = 0
            for r in range(n_rows):
                is_ok = rng.random() < p_elig
                if is_ok:
                    elig_count += 1
                rows.append((f"S-{r}", f"SITE-{rng.randint(1, n_sites):02d}", rng.choice(["Active", "Control"]), "yes" if is_ok else "no"))
            st, _, res = http_json(
                ts.base_url,
                "POST",
                "/api/trial/upload-cohort",
                body={"filename": f"fuzz_{i}.csv", "cohort_csv": make_csv(rows)},
                headers=auth,
            )
            if st >= 500:
                http_500s += 1
            assert st == 200, f"CSV fuzz {i} expected 200, got {st}: {res}"
            valid_200s += 1
            qc = res["cohort_qc"]
            assert qc["screened_subjects"] == n_rows
            assert qc["eligible_subjects"] == elig_count
            assert 0.0 <= qc["screen_fail_rate_pct"] <= 100.0 and math.isfinite(qc["screen_fail_rate_pct"])
            expected_qc_pass = (elig_count > 0) and (qc["screen_fail_rate_pct"] <= 45.0)
            assert qc["passed"] is expected_qc_pass, f"Cohort QC mismatch on CSV fuzz {i}"
            assert res["trial_ready"] == bool(
                qc["passed"] and res["enrollment"]["passed"] and res["ctgov_prs"]["passed"] and res["rwe_522"]["passed"]
            )
            if not expected_qc_pass:
                assert res["trial_ready"] is False, f"Cohort QC failed open on CSV fuzz {i}"

    assert http_500s == 0, f"Property fuzzing observed {http_500s} HTTP 500s"
    return {
        "cases": total_cases,
        "valid_200s": valid_200s,
        "rejected_400s": rejected_400s,
        "http_500s": http_500s,
        "status": "PASS",
    }


# =============================================================================
# 3. MUTATION TESTING (6 targeted mutants, 100.0% kill score)
# =============================================================================
def _domain_oracle() -> None:
    """Strict domain oracle that must pass on unmutated code and fail on every mutant."""
    # 1. Failing RWE must fail overall trial_ready (catches OR conjunction mutant)
    res = srv_mod.evaluate_trial_orchestration({"followup_retention_5yr_pct": 70.0})
    assert res["rwe_522"]["passed"] is False and res["trial_ready"] is False, "RWE failure must fail trial_ready"

    # 2. High screen-fail CSV (60% fail) must fail cohort_qc (catches threshold weakening mutant)
    rows_60 = [(f"S{i}", "SITE-01", "Active", "yes" if i < 4 else "no") for i in range(10)]
    res_c = srv_mod.evaluate_cohort_upload({"cohort_csv": make_csv(rows_60)})
    assert res_c["cohort_qc"]["passed"] is False and res_c["trial_ready"] is False, "60% screen fail must fail"

    # 3. Zero-eligible CSV must fail cohort_qc (catches eligible > 0 removal mutant)
    rows_0 = [(f"S{i}", "SITE-01", "Active", "no") for i in range(5)]
    res_z = srv_mod.evaluate_cohort_upload({"cohort_csv": make_csv(rows_0)})
    assert res_z["cohort_qc"]["eligible_subjects"] == 0 and res_z["cohort_qc"]["passed"] is False, "0 eligible must fail"

    # 4. NaN float must raise ValueError (catches finiteness bypass mutant)
    nan_rejected = False
    try:
        srv_mod.evaluate_trial_orchestration({"lay_summary_fk_grade": float("nan")})
    except ValueError:
        nan_rejected = True
    assert nan_rejected, "NaN lay_summary_fk_grade must be rejected"

    # 5. Bool in int field must raise ValueError (catches bool coercion mutant)
    bool_rejected = False
    try:
        srv_mod.evaluate_trial_orchestration({"days_from_fpi_to_registration": False})
    except ValueError:
        bool_rejected = True
    assert bool_rejected, "Boolean days_from_fpi_to_registration must be rejected"

    # 6. Negative value in int field must raise ValueError (catches negative lower-bound bypass mutant)
    neg_rejected = False
    try:
        srv_mod.evaluate_trial_orchestration({"days_from_fpi_to_registration": -10})
    except ValueError:
        neg_rejected = True
    assert neg_rejected, "Negative days_from_fpi_to_registration must be rejected"


def run_mutation_tests() -> Dict[str, Any]:
    # Baseline must pass
    _domain_oracle()

    orig_eval_orch = srv_mod.evaluate_trial_orchestration
    orig_parse_csv = srv_mod._parse_cohort_csv
    orig_parse_float = srv_mod._parse_float_field
    orig_parse_int = srv_mod._parse_int_field

    def m1_gate_or(body: Dict[str, Any]) -> Dict[str, Any]:
        out = orig_eval_orch(body)
        out["trial_ready"] = bool(out["enrollment"]["passed"] or out["ctgov_prs"]["passed"] or out["rwe_522"]["passed"])
        return out

    def m2_screen_threshold(csv_text: str) -> Dict[str, Any]:
        out = orig_parse_csv(csv_text)
        out["passed"] = out["eligible_subjects"] > 0 and out["screen_fail_rate_pct"] <= 80.0
        return out

    def m3_zero_eligible(csv_text: str) -> Dict[str, Any]:
        out = orig_parse_csv(csv_text)
        out["passed"] = True if out["eligible_subjects"] == 0 else out["passed"]
        return out

    def m4_nan_bypass(body: Dict[str, Any], key: str, default: float, *, lo: float, hi: float) -> float:
        if key in body and isinstance(body[key], float) and math.isnan(body[key]):
            return body[key]
        return orig_parse_float(body, key, default, lo=lo, hi=hi)

    def m5_bool_bypass(body: Dict[str, Any], key: str, default: int, *, lo: int, hi: int) -> int:
        if key in body and isinstance(body[key], bool):
            return int(body[key])
        return orig_parse_int(body, key, default, lo=lo, hi=hi)

    def m6_negative_bypass(body: Dict[str, Any], key: str, default: int, *, lo: int, hi: int) -> int:
        if key in body and isinstance(body[key], int) and not isinstance(body[key], bool) and body[key] < 0:
            return body[key]
        return orig_parse_int(body, key, default, lo=lo, hi=hi)

    mutants = [
        ("M1_gate_conjunction_or", "evaluate_trial_orchestration", m1_gate_or, orig_eval_orch),
        ("M2_screen_fail_threshold_80", "_parse_cohort_csv", m2_screen_threshold, orig_parse_csv),
        ("M3_zero_eligible_bypass", "_parse_cohort_csv", m3_zero_eligible, orig_parse_csv),
        ("M4_nan_finiteness_bypass", "_parse_float_field", m4_nan_bypass, orig_parse_float),
        ("M5_bool_coercion_bypass", "_parse_int_field", m5_bool_bypass, orig_parse_int),
        ("M6_negative_bound_bypass", "_parse_int_field", m6_negative_bypass, orig_parse_int),
    ]

    killed = 0
    details: List[str] = []
    for name, attr, mutant_fn, orig_fn in mutants:
        setattr(srv_mod, attr, mutant_fn)
        try:
            _domain_oracle()
            survived = True
        except AssertionError:
            survived = False
            killed += 1
        finally:
            setattr(srv_mod, attr, orig_fn)
        details.append(f"{name}:{'SURVIVED' if survived else 'KILLED'}")

    score = 100.0 * killed / len(mutants)
    assert killed == len(mutants), f"Mutation kill score {score:.1f}% < 100%: {details}"
    return {
        "killed": killed,
        "total": len(mutants),
        "kill_score_pct": round(score, 1),
        "details": details,
        "status": "PASS",
    }


# =============================================================================
# 4. LOAD & CONCURRENCY TESTING (60 concurrent requests, 20 workers)
# =============================================================================
def run_load_concurrency_tests() -> Dict[str, Any]:
    total_reqs = 60
    max_workers = 20

    with LiveTestServer() as ts:
        st, _, d = http_json(ts.base_url, "POST", "/api/auth/token", body={"tenant_id": "load_t", "actor": "load@example.com"})
        assert st == 201
        auth = {"Authorization": f"Bearer {d['token']}"}
        sample_csv = make_csv([(f"SUB-{i:03d}", f"SITE-0{(i % 8) + 1}", "Active", "yes") for i in range(1, 25)])

        def worker(idx: int) -> Tuple[int, float]:
            t0 = time.perf_counter()
            mod = idx % 4
            if mod == 0:
                code, _, _ = http_json(ts.base_url, "GET", "/api/healthz")
            elif mod == 1:
                code, _, _ = http_json(
                    ts.base_url,
                    "POST",
                    "/api/trial/orchestrate",
                    body={"trial_name": f"Load Trial {idx}", "target_enrollment": 40, "clinical_sites": 8},
                    headers=auth,
                )
            elif mod == 2:
                code, _, _ = http_json(
                    ts.base_url,
                    "POST",
                    "/api/trial/upload-cohort",
                    body={"filename": f"load_{idx}.csv", "cohort_csv": sample_csv},
                    headers=auth,
                )
            else:
                code, _, _ = http_json(ts.base_url, "GET", "/api/runs/history", headers=auth)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            return code, dt_ms

        t_start = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
            results = list(pool.map(worker, range(total_reqs)))
        elapsed = time.perf_counter() - t_start

    codes = [c for c, _ in results]
    latencies = sorted(ms for _, ms in results)
    errors = sum(1 for c in codes if c != 200)
    err_rate = 100.0 * errors / total_reqs
    p50 = statistics.median(latencies)
    p95 = latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)]
    rps = total_reqs / max(elapsed, 1e-6)

    assert errors == 0, f"Load test had {errors}/{total_reqs} non-200 responses: {codes}"
    return {
        "requests": total_reqs,
        "workers": max_workers,
        "error_rate_pct": round(err_rate, 2),
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(rps, 2),
        "status": "PASS",
    }


# =============================================================================
# 5 & 6. FRONTEND E2E + UX/HCI & ACCESSIBILITY AUDIT (Playwright)
# =============================================================================
def run_playwright_e2e_and_hci() -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [
        ("desktop", {"width": 1440, "height": 900}),
        ("mobile", {"width": 390, "height": 844}),
    ]
    report: Dict[str, Any] = {}

    with LiveTestServer() as ts:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            try:
                for label, vp in viewports:
                    ctx = browser.new_context(viewport=vp, accept_downloads=True)
                    page = ctx.new_page()
                    console_errors: List[str] = []
                    page_errors: List[str] = []
                    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                    page.on("pageerror", lambda e: page_errors.append(str(e)))

                    page.goto(f"{ts.base_url}/", wait_until="networkidle")
                    page.wait_for_function(
                        "() => document.getElementById('auth-status').textContent.includes('shared demo workspace')",
                        timeout=10000,
                    )

                    # Initial overflow check
                    ov_init = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
                    assert ov_init["sw"] <= ov_init["iw"] + 2, f"[{label}] Initial horizontal overflow: {ov_init}"

                    # Landmark, heading hierarchy, ARIA, palette, meta-copy checks
                    audit = page.evaluate(
                        """() => {
                        const mainCount = document.querySelectorAll('main').length;
                        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6'))
                          .map(h => parseInt(h.tagName.slice(1), 10));
                        const h1Count = headings.filter(n => n === 1).length;
                        let skipped = false;
                        for (let i = 1; i < headings.length; i++) {
                          if (headings[i] > headings[i - 1] + 1) skipped = true;
                        }
                        const imgSvgs = Array.from(document.querySelectorAll('svg[role="img"]'));
                        const svgsWithAria = imgSvgs.every(s => !!(s.getAttribute('aria-label') || s.getAttribute('aria-labelledby')));
                        const visibleBtns = Array.from(document.querySelectorAll('button.btn')).filter(b => b.offsetParent !== null);
                        const minBtnH = visibleBtns.reduce((m, b) => Math.min(m, b.getBoundingClientRect().height), 999);
                        const cs = getComputedStyle(document.documentElement);
                        const tokens = {
                          paper: cs.getPropertyValue('--paper').trim().toLowerCase(),
                          card: cs.getPropertyValue('--card').trim().toLowerCase(),
                          espresso: cs.getPropertyValue('--espresso').trim().toLowerCase(),
                          ink: cs.getPropertyValue('--ink').trim().toLowerCase(),
                          rust: cs.getPropertyValue('--rust').trim().toLowerCase(),
                        };
                        const hasHatch = !!document.getElementById('nt-hatch');
                        const bodyText = document.body.innerText.toLowerCase();
                        const metaPhrases = ['in plain english', 'zero background', 'no jargon', 'cliches'];
                        const foundMeta = metaPhrases.filter(p => bodyText.includes(p));
                        return { mainCount, h1Count, skipped, imgSvgCount: imgSvgs.length, svgsWithAria, minBtnH, tokens, hasHatch, foundMeta };
                    }"""
                    )
                    assert audit["mainCount"] == 1, f"[{label}] Expected 1 <main>, got {audit['mainCount']}"
                    assert audit["h1Count"] == 1, f"[{label}] Expected 1 <h1>, got {audit['h1Count']}"
                    assert not audit["skipped"], f"[{label}] Skipped heading levels detected"
                    assert audit["imgSvgCount"] >= 2 and audit["svgsWithAria"], f"[{label}] Missing SVG aria-label: {audit}"
                    assert audit["minBtnH"] >= 36, f"[{label}] Button tap target too small: {audit['minBtnH']}px"
                    assert audit["tokens"]["paper"] == "#f4ede1", f"[{label}] Unexpected --paper: {audit['tokens']}"
                    assert audit["tokens"]["card"] == "#fbf8f2", f"[{label}] Unexpected --card: {audit['tokens']}"
                    assert audit["tokens"]["espresso"] == "#2a1f19", f"[{label}] Unexpected --espresso: {audit['tokens']}"
                    assert audit["tokens"]["ink"] == "#211a16", f"[{label}] Unexpected --ink: {audit['tokens']}"
                    assert audit["tokens"]["rust"] == "#9b4019", f"[{label}] Unexpected --rust: {audit['tokens']}"
                    assert audit["hasHatch"], f"[{label}] Missing diagonal hatch pattern #nt-hatch"
                    assert len(audit["foundMeta"]) == 0, f"[{label}] Found banned meta-copy: {audit['foundMeta']}"

                    # Keyboard Tab focusability
                    page.keyboard.press("Tab")
                    focused_tag = page.evaluate("() => document.activeElement && document.activeElement.tagName")
                    assert focused_tag in ("A", "BUTTON", "INPUT", "SUMMARY"), f"[{label}] Tab did not focus interactive element: {focused_tag}"

                    # Workflow 1: Run passing example list
                    page.click("#runBtn")
                    page.wait_for_function("() => document.querySelector('#resultBody .verdict') !== null", timeout=10000)
                    verdict_pass = page.inner_text("#resultBody .verdict h3")
                    assert "Pass" in verdict_pass, f"[{label}] Expected Pass verdict, got: {verdict_pass}"
                    assert page.locator("#climbSvg path.c-run").count() == 1, f"[{label}] Enrollment climb SVG not drawn"
                    assert page.inner_text("#cLastFig") != "Not run", f"[{label}] Count row did not update"

                    # Scrub enrollment climb month slider
                    before_read = page.inner_text("#climbRead")
                    page.eval_on_selector("#climbMonth", "el => { el.value = '6'; el.dispatchEvent(new Event('input', {bubbles:true})); }")
                    after_read = page.inner_text("#climbRead")
                    assert "month 6" in after_read.lower() and after_read != before_read, f"[{label}] Climb slider did not update readout"

                    # Workflow 2: Failing preset ("sample_bad") -> Hold verdict + previous run dashed comparison
                    page.click('input[name="src"][value="sample_bad"]')
                    page.click("#runBtn")
                    page.wait_for_function("() => document.querySelector('#resultBody .verdict.hold') !== null", timeout=10000)
                    verdict_hold = page.inner_text("#resultBody .verdict h3")
                    assert "Hold" in verdict_hold, f"[{label}] Expected Hold verdict, got: {verdict_hold}"
                    assert page.locator("#climbSvg path.c-prev").count() == 1, f"[{label}] Previous run dashed line missing"

                    # Workflow 3: Planning form validation error + live submit
                    page.click("#plan details summary")
                    page.fill("#p_target", "1")
                    page.click("#planBtn")
                    err_txt = page.inner_text("#p_target-err")
                    assert "5 to 500" in err_txt, f"[{label}] Expected range validation error, got: {err_txt}"
                    assert page.get_attribute("#p_target", "aria-invalid") == "true"

                    page.fill("#p_target", "40")
                    page.fill("#p_reg", "30")
                    page.click("#planBtn")
                    page.wait_for_function(
                        "() => document.querySelector('#resultBody .verdict.hold') && document.querySelector('#resultBody .verdict h3').textContent.includes('public trial listing')",
                        timeout=10000,
                    )

                    # Workflow 4: Downloads (PDF & ZIP)
                    with page.expect_download(timeout=10000) as dl_pdf_info:
                        page.click("#pdfBtn")
                    assert dl_pdf_info.value.suggested_filename.endswith(".pdf")
                    page.wait_for_function("() => document.getElementById('dlStatus').textContent.includes('Done:')", timeout=10000)
                    assert "someone else" not in page.inner_text("#dlStatus"), f"[{label}] Spurious filename mismatch warning: {page.inner_text('#dlStatus')}"

                    with page.expect_download(timeout=10000) as dl_zip_info:
                        page.click("#zipBtn")
                    assert dl_zip_info.value.suggested_filename.endswith(".zip")

                    # Workflow 5: Theme toggle & Print control
                    page.click("[data-sd-theme-toggle]")
                    t1 = page.get_attribute("html", "data-theme")
                    page.click("[data-sd-theme-toggle]")
                    t2 = page.get_attribute("html", "data-theme")
                    assert {t1, t2} == {"dark", "light"}, f"[{label}] Theme toggle failed: {t1} -> {t2}"

                    page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
                    page.click("[data-sd-print]")
                    assert page.evaluate("() => window.__printed === true"), f"[{label}] Print button did not invoke window.print"

                    # Post-interaction overflow check
                    ov_after = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
                    assert ov_after["sw"] <= ov_after["iw"] + 2, f"[{label}] Post-interaction horizontal overflow: {ov_after}"

                    assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
                    assert len(page_errors) == 0, f"[{label}] Page errors: {page_errors}"

                    report[label] = {
                        "viewport": f"{vp['width']}x{vp['height']}",
                        "console_errors": len(console_errors),
                        "page_errors": len(page_errors),
                        "overflow_init_px": max(0, ov_init["sw"] - ov_init["iw"]),
                        "overflow_after_px": max(0, ov_after["sw"] - ov_after["iw"]),
                        "min_btn_height_px": round(audit["minBtnH"], 1),
                        "status": "PASS",
                    }
                    ctx.close()
            finally:
                browser.close()

    return report


def main() -> int:
    print("=== NeuroTrial Ops 6-Dimension QA Verification Suite ===")
    t0 = time.perf_counter()

    r_backend = run_backend_contract_tests()
    print(f"[1/6 Backend API & Contract]  PASS ({r_backend['passed']} assertions)")

    r_prop = run_property_fuzzing()
    print(
        f"[2/6 Property-Based Fuzzing]  PASS ({r_prop['cases']} cases: "
        f"{r_prop['valid_200s']} valid 200s, {r_prop['rejected_400s']} fail-closed 400s, {r_prop['http_500s']} HTTP 500s)"
    )

    r_mut = run_mutation_tests()
    print(
        f"[3/6 Mutation Testing]        PASS ({r_mut['killed']}/{r_mut['total']} killed, "
        f"{r_mut['kill_score_pct']}% kill score)"
    )

    r_load = run_load_concurrency_tests()
    print(
        f"[4/6 Load & Concurrency]      PASS ({r_load['requests']} reqs @ {r_load['workers']} workers, "
        f"{r_load['error_rate_pct']}% err, p50={r_load['p50_ms']}ms, p95={r_load['p95_ms']}ms, {r_load['req_per_sec']} req/s)"
    )

    r_ui = run_playwright_e2e_and_hci()
    for vp_name, vp_data in r_ui.items():
        print(
            f"[5-6/6 Playwright {vp_name:7s}]   PASS ({vp_data['viewport']}, "
            f"console_err={vp_data['console_errors']}, page_err={vp_data['page_errors']}, "
            f"overflow={vp_data['overflow_init_px']}/{vp_data['overflow_after_px']}px, "
            f"min_btn={vp_data['min_btn_height_px']}px)"
        )

    elapsed = time.perf_counter() - t0
    print(f"=== ALL 6 DIMENSIONS PASSED in {elapsed:.2f}s ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
