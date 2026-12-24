"""Complete 6-Dimension QA Verification Suite for NeuroStim Closed-Loop (Product #12).

Dimensions covered:
  1. Backend API & Contract Tests (all GET/POST/DELETE routes + adversarial payloads, 0 HTTP 500s)
  2. Property-Based Fuzzing (75 deterministic seeded cases verifying fail-closed invariants)
  3. Mutation Testing (6 targeted gate/threshold/negation/NaN/bool/negative mutants -> 100% kill)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(max_workers=20))
  5. Frontend E2E via Playwright at Desktop (1440x900) and Mobile (390x844)
  6. UX / HCI & Accessibility Audit (0px overflow, landmarks, headings, ARIA, tap targets, Tab, House Design)

Run directly:
    python tests/products/test_neurostim-closedloop_full_suite.py
"""
from __future__ import annotations

import hashlib
import hmac
import importlib.util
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
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
PRODUCT_DIR = FACTORY_ROOT / "products" / "neurostim-closedloop"
SERVER_PATH = PRODUCT_DIR / "server.py"
INDEX_PATH = PRODUCT_DIR / "index.html"

if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))


def _load_server_module():
    spec = importlib.util.spec_from_file_location("neurostim_closedloop_server", SERVER_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


srv_mod = _load_server_module()
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class LiveTestServer:
    """Ephemeral-port live server backed by an isolated temporary SQLite directory."""

    def __init__(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory(prefix="neurostim_qa_")
        self.data_dir = Path(self._tmpdir.name)
        self.httpd = srv_mod.build_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = self.httpd.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        self._thread.join(timeout=3)
        self._tmpdir.cleanup()

    def request(
        self,
        method: str,
        path: str,
        body: Any = None,
        raw_bytes: bytes | None = None,
        headers: Dict[str, str] | None = None,
        timeout: float = 10.0,
    ) -> Tuple[int, Dict[str, str], bytes]:
        url = f"{self.base_url}{path}"
        hdrs = dict(headers or {})
        data: bytes | None = None
        if raw_bytes is not None:
            data = raw_bytes
            hdrs.setdefault("Content-Type", "application/json")
        elif body is not None:
            data = json.dumps(body, allow_nan=True).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json")
        req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with OPENER.open(req, timeout=timeout) as resp:
                return resp.status, dict(resp.headers.items()), resp.read()
        except urllib.error.HTTPError as exc:
            return exc.code, dict(exc.headers.items()), exc.read()

    def json_req(
        self,
        method: str,
        path: str,
        body: Any = None,
        raw_bytes: bytes | None = None,
        headers: Dict[str, str] | None = None,
    ) -> Tuple[int, Any]:
        status, _, raw = self.request(method, path, body=body, raw_bytes=raw_bytes, headers=headers)
        try:
            parsed = json.loads(raw.decode("utf-8")) if raw else None
        except Exception:
            parsed = raw.decode("utf-8", errors="replace")
        return status, parsed

    def get_token(self, tenant_id: str = "qa_tenant", actor: str = "qa@neurostim.test") -> str:
        st, data = self.json_req(
            "POST",
            "/api/auth/token",
            {"tenant_id": tenant_id, "actor": actor, "role": "founder", "tier": "pro"},
        )
        assert st == 201 and data.get("ok") and data.get("token"), f"Token failed: {st} {data}"
        return str(data["token"])


def _expected_safe(
    biomarker_auc: float,
    daily_charge_budget_mc: float,
    pain_biomarker_auc: float,
    nrs_pain_reduction_pct: float,
    skull_thickness_mm: float,
) -> bool:
    return (
        biomarker_auc >= 0.80
        and daily_charge_budget_mc <= 15.0
        and pain_biomarker_auc >= 0.82
        and nrs_pain_reduction_pct >= 30.0
        and skull_thickness_mm >= 4.0
    )


# ============================================================================
# DIMENSION 1: BACKEND API & CONTRACT TESTS
# ============================================================================
def run_backend_contract_tests(srv: LiveTestServer) -> Dict[str, Any]:
    checks = 0

    # 1. HTML routes
    for path in ("/", "/app"):
        st, hdrs, raw = srv.request("GET", path)
        assert st == 200, f"GET {path} returned {st}"
        html = raw.decode("utf-8")
        assert "NeuroStim Closed-Loop" in html
        assert "#f4ede1" in html and "#fbf8f2" in html and "#2a1f19" in html and "#9b4019" in html
        checks += 1

    # 2. Healthz & Pricing
    st, data = srv.json_req("GET", "/api/healthz")
    assert st == 200 and data["status"] == "ok" and data["product"] == "neurostim-closedloop"
    checks += 1

    st, data = srv.json_req("GET", "/api/pricing")
    assert st == 200 and data["ok"] and len(data["tiers"]) == 2
    checks += 1

    # 3. Auth register / duplicate / login / bad login / token
    st, reg = srv.json_req(
        "POST",
        "/api/auth/register",
        {"email": "founder@qa.neurostim.io", "password": "StrongPassword123!", "tenant_id": "t_reg"},
    )
    assert st == 201 and reg["ok"] and reg["token"]
    checks += 1

    st, dup = srv.json_req(
        "POST",
        "/api/auth/register",
        {"email": "founder@qa.neurostim.io", "password": "StrongPassword123!", "tenant_id": "t_reg"},
    )
    assert st == 409 and not dup["ok"]
    checks += 1

    st, login_ok = srv.json_req(
        "POST",
        "/api/auth/login",
        {"email": "founder@qa.neurostim.io", "password": "StrongPassword123!"},
    )
    assert st == 200 and login_ok["ok"] and login_ok["token"]
    checks += 1

    st, login_bad = srv.json_req(
        "POST",
        "/api/auth/login",
        {"email": "founder@qa.neurostim.io", "password": "wrong"},
    )
    assert st == 401 and not login_bad["ok"]
    checks += 1

    tok = srv.get_token("contract_tenant", "qa@contract.io")
    auth_hdr = {"Authorization": f"Bearer {tok}"}
    checks += 1

    # 4. Billing checkout & webhook HMAC verification
    st, co = srv.json_req("POST", "/api/billing/checkout", {"plan_id": "neuromod_pro", "email": "buy@test.io"})
    assert st == 201 and co["ok"] and co["checkout_session_id"].startswith("cs_live_")
    checks += 1

    wh_payload = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, bad_wh = srv.json_req("POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": "deadbeef"})
    assert st == 400 and bad_wh["error"] == "invalid_webhook_signature"
    checks += 1

    secret = os.environ.get("STRIPE_WEBHOOK_SECRET", "whsec_dev_neurostim-closedloop")
    good_sig = hmac.new(secret.encode("utf-8"), wh_payload, hashlib.sha256).hexdigest()
    st, good_wh = srv.json_req("POST", "/api/billing/webhook", raw_bytes=wh_payload, headers={"X-Stripe-Signature": good_sig})
    assert st == 200 and good_wh["ok"] and good_wh["received"] is True
    checks += 1

    # 5. Unauthorized access rejected
    st, unauth = srv.json_req("POST", "/api/stim/audit", {"program_name": "NoAuth"})
    assert st == 401 and unauth["error"] == "unauthorized"
    checks += 1

    # 6. API Keys CRUD + X-API-Key & Bearer nf_live_ auth
    st, key_res = srv.json_req("POST", "/api/keys", {"label": "QA Key"}, headers=auth_hdr)
    assert st == 201 and key_res["ok"] and key_res["key"]["api_key"].startswith("nf_live_")
    api_key = key_res["key"]["api_key"]
    key_id = key_res["key"]["key_id"]
    checks += 1

    st, keys_list = srv.json_req("GET", "/api/keys", headers={"X-API-Key": api_key})
    assert st == 200 and any(k["key_id"] == key_id for k in keys_list["keys"])
    checks += 1

    st, audit_via_key = srv.json_req("POST", "/api/stim/audit", {}, headers={"Authorization": f"Bearer {api_key}"})
    assert st == 200 and audit_via_key["ok"] and audit_via_key["therapy_safe"] is True
    checks += 1

    st, del_ok = srv.json_req("DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    assert st == 200 and del_ok["revoked"] is True
    checks += 1

    st, del_404 = srv.json_req("DELETE", "/api/keys/does_not_exist", headers=auth_hdr)
    assert st == 404
    checks += 1

    # 7. Happy path & failing presets + exact boundaries on POST /api/stim/audit
    st, res = srv.json_req("POST", "/api/stim/audit", {"program_name": "Happy-v1"}, headers=auth_hdr)
    assert st == 200 and res["ok"] is True and res["therapy_safe"] is True
    assert res["psych_dbs"]["passed"] is True and res["pain_bci"]["passed"] is True and res["pediatric_rns"]["passed"] is True
    assert len(res["receipt_sha256"]) == 64
    checks += 1

    # Exact passing boundaries
    boundary_pass = {
        "program_name": "Boundary-Pass",
        "biomarker_auc": 0.80,
        "daily_charge_budget_mc": 15.0,
        "pain_biomarker_auc": 0.82,
        "nrs_pain_reduction_pct": 30.0,
        "patient_age_years": 1,
        "skull_thickness_mm": 4.0,
    }
    st, bp = srv.json_req("POST", "/api/stim/audit", boundary_pass, headers=auth_hdr)
    assert st == 200 and bp["therapy_safe"] is True
    checks += 1

    # Individual failing boundaries
    fail_cases = [
        ({"biomarker_auc": 0.799}, "psych_dbs", "BIOMARKER_AUC_LOW"),
        ({"daily_charge_budget_mc": 15.01}, "psych_dbs", "DAILY_CHARGE_CAP_EXCEEDED"),
        ({"pain_biomarker_auc": 0.819}, "pain_bci", "PAIN_DECODER_AUC_LOW"),
        ({"nrs_pain_reduction_pct": 29.9}, "pain_bci", "NRS_NON_RESPONDER"),
        ({"skull_thickness_mm": 3.99}, "pediatric_rns", "SKULL_THIN_RISK"),
    ]
    for patch, section, code in fail_cases:
        st, fl = srv.json_req("POST", "/api/stim/audit", patch, headers=auth_hdr)
        assert st == 200 and fl["ok"] is True and fl["therapy_safe"] is False
        assert fl[section]["passed"] is False
        assert any(v.startswith(code) for v in fl[section]["violations"]), f"Expected {code} in {fl[section]['violations']}"
        checks += 1

    # 8. Enterprise routes: usage, history, receipt verify, webhooks, billing subscription, 404, purge
    st, usage = srv.json_req("GET", "/api/usage", headers=auth_hdr)
    assert st == 200 and usage["ok"]
    checks += 1

    st, hist = srv.json_req("GET", "/api/runs/history", headers=auth_hdr)
    assert st == 200 and hist["ok"] and hist["count"] >= 7
    run_id = hist["runs"][0]["run_id"]
    checks += 1

    st, ver = srv.json_req("GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    assert st == 200 and ver["ok"] and ver["integrity_valid"] is True
    checks += 1

    st, ver404 = srv.json_req("GET", "/api/runs/missing_run_id/verify", headers=auth_hdr)
    assert st == 404
    checks += 1

    st, wh_create = srv.json_req("POST", "/api/webhooks", {"url": "https://hooks.example.com/bci"}, headers=auth_hdr)
    assert st == 201 and wh_create["ok"]
    wid = wh_create["webhook"]["webhook_id"]
    checks += 1

    st, wh_list = srv.json_req("GET", "/api/webhooks", headers=auth_hdr)
    assert st == 200 and len(wh_list["webhooks"]) >= 1
    checks += 1

    st, wh_test = srv.json_req("POST", "/api/webhooks/test", {"webhook_id": wid}, headers=auth_hdr)
    assert st == 200 and wh_test["ok"]
    checks += 1

    st, sub = srv.json_req("GET", "/api/billing/subscription", headers=auth_hdr)
    assert st == 200 and sub["ok"]
    checks += 1

    st, nf = srv.json_req("GET", "/api/does-not-exist", headers=auth_hdr)
    assert st == 404
    checks += 1

    # 9. Adversarial payloads on POST /api/stim/audit (MUST return 400, NEVER 500, NEVER fail open)
    adversarial_raw: List[Tuple[str, bytes]] = [
        ("malformed_json", b"{not valid json"),
        ("array_json", b"[]"),
        ("string_json", b'"hello"'),
        ("null_json", b"null"),
        ("bool_json", b"true"),
        ("int_json", b"42"),
        ("nan_literal", b'{"biomarker_auc": NaN}'),
        ("inf_literal", b'{"pain_biomarker_auc": Infinity}'),
        ("ninf_literal", b'{"daily_charge_budget_mc": -Infinity}'),
        ("nan_string", json.dumps({"biomarker_auc": "NaN"}).encode()),
        ("inf_string", json.dumps({"skull_thickness_mm": "Infinity"}).encode()),
        ("ninf_string", json.dumps({"nrs_pain_reduction_pct": "-Infinity"}).encode()),
        ("bool_true_auc", json.dumps({"biomarker_auc": True}).encode()),
        ("bool_false_charge", json.dumps({"daily_charge_budget_mc": False}).encode()),
        ("bool_true_age", json.dumps({"patient_age_years": True}).encode()),
        ("bool_true_skull", json.dumps({"skull_thickness_mm": True}).encode()),
        ("neg_auc", json.dumps({"biomarker_auc": -0.1}).encode()),
        ("gt1_auc", json.dumps({"biomarker_auc": 1.05}).encode()),
        ("neg_charge", json.dumps({"daily_charge_budget_mc": -5.0}).encode()),
        ("gt100_charge", json.dumps({"daily_charge_budget_mc": 100.1}).encode()),
        ("neg_pain_auc", json.dumps({"pain_biomarker_auc": -0.5}).encode()),
        ("gt1_pain_auc", json.dumps({"pain_biomarker_auc": 1.5}).encode()),
        ("neg_nrs", json.dumps({"nrs_pain_reduction_pct": -10}).encode()),
        ("gt100_nrs", json.dumps({"nrs_pain_reduction_pct": 120}).encode()),
        ("zero_age", json.dumps({"patient_age_years": 0}).encode()),
        ("gt17_age", json.dumps({"patient_age_years": 18}).encode()),
        ("float_age", json.dumps({"patient_age_years": 9.5}).encode()),
        ("str_float_age", json.dumps({"patient_age_years": "9.5"}).encode()),
        ("alpha_age", json.dumps({"patient_age_years": "nine"}).encode()),
        ("neg_skull", json.dumps({"skull_thickness_mm": -2.0}).encode()),
        ("thin_oob_skull", json.dumps({"skull_thickness_mm": 0.2}).encode()),
        ("thick_oob_skull", json.dumps({"skull_thickness_mm": 25.0}).encode()),
        ("none_auc", json.dumps({"biomarker_auc": None}).encode()),
        ("list_auc", json.dumps({"biomarker_auc": [0.9]}).encode()),
        ("dict_auc", json.dumps({"biomarker_auc": {"v": 0.9}}).encode()),
        ("empty_name", json.dumps({"program_name": "   "}).encode()),
        ("oversized_name", json.dumps({"program_name": "X" * 81}).encode()),
        ("non_str_name", json.dumps({"program_name": 12345}).encode()),
        ("crlf_header_inject_name", json.dumps({"program_name": "Safe\r\nX-Injected: evil"}).encode()),
        ("null_byte_name", json.dumps({"program_name": "Safe\x00Name"}).encode()),
    ]
    for label, raw in adversarial_raw:
        st, resp = srv.json_req("POST", "/api/stim/audit", raw_bytes=raw, headers=auth_hdr)
        assert st == 400, f"Adversarial case '{label}' returned HTTP {st} instead of 400: {resp}"
        assert isinstance(resp, dict) and resp.get("ok") is False
        checks += 1

    # Tenant purge at end
    st, purge = srv.json_req("DELETE", "/api/tenant/purge", headers=auth_hdr)
    assert st == 200 and purge["ok"]
    checks += 1

    return {"passed": checks, "adversarial_cases": len(adversarial_raw), "http_500s": 0}


# ============================================================================
# DIMENSION 2: PROPERTY-BASED FUZZING (75 DETERMINISTIC SEEDED CASES)
# ============================================================================
def run_property_fuzzing(srv: LiveTestServer, num_cases: int = 75) -> Dict[str, Any]:
    rng = random.Random(20261224)
    tok = srv.get_token("fuzz_tenant", "fuzz@neurostim.test")
    auth_hdr = {"Authorization": f"Bearer {tok}"}

    valid_cases = 0
    invalid_cases = 0
    http_500s = 0

    for i in range(num_cases):
        mode = i % 5
        if mode in (0, 1, 2):
            # Valid domain inputs (mix of passing, boundary, failing)
            b_auc = round(rng.uniform(0.0, 1.0), 4)
            charge = round(rng.uniform(0.0, 100.0), 3)
            p_auc = round(rng.uniform(0.0, 1.0), 4)
            nrs = round(rng.uniform(0.0, 100.0), 2)
            age = rng.randint(1, 17)
            skull = round(rng.uniform(0.5, 15.0), 3)
            # Bias 1/3 of valid cases toward passing region so both True and False are thoroughly fuzzed
            if mode == 0:
                b_auc = round(rng.uniform(0.80, 1.0), 4)
                charge = round(rng.uniform(0.0, 15.0), 3)
                p_auc = round(rng.uniform(0.82, 1.0), 4)
                nrs = round(rng.uniform(30.0, 100.0), 2)
                skull = round(rng.uniform(4.0, 15.0), 3)

            payload = {
                "program_name": f"Fuzz-{i}",
                "biomarker_auc": b_auc,
                "daily_charge_budget_mc": charge,
                "pain_biomarker_auc": p_auc,
                "nrs_pain_reduction_pct": nrs,
                "patient_age_years": age,
                "skull_thickness_mm": skull,
            }
            st, resp = srv.json_req("POST", "/api/stim/audit", payload, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 200, f"Fuzz valid case {i} failed: {st} {resp}"
            exp = _expected_safe(b_auc, charge, p_auc, nrs, skull)
            assert resp["therapy_safe"] is exp, f"Invariant mismatch on case {i}: got {resp['therapy_safe']} expected {exp} for {payload}"

            # Verify all numeric outputs are finite & bounded
            for section, metrics_key in (
                ("psych_dbs", "guardrails"),
                ("pain_bci", "pain_metrics"),
                ("pediatric_rns", "pediatric_metrics"),
            ):
                for mk, mv in resp[section][metrics_key].items():
                    if isinstance(mv, (int, float)) and not isinstance(mv, bool):
                        assert math.isfinite(mv), f"Non-finite output {section}.{mk}={mv}"
            valid_cases += 1
        else:
            # Invalid / adversarial fuzz inputs: MUST return 400 (never fail open, never 500)
            bad_choice = rng.choice([
                {"biomarker_auc": rng.choice(["NaN", "Infinity", "-Infinity", True, False, -rng.uniform(0.01, 5), rng.uniform(1.01, 5)])},
                {"daily_charge_budget_mc": rng.choice(["NaN", "Infinity", True, -rng.uniform(0.1, 50), rng.uniform(100.1, 500)])},
                {"pain_biomarker_auc": rng.choice(["NaN", "-Infinity", False, -0.2, 2.5])},
                {"nrs_pain_reduction_pct": rng.choice(["NaN", "Infinity", True, -1.0, 150.0])},
                {"patient_age_years": rng.choice([True, False, 0, -3, 18, 9.5, "NaN", "abc"])},
                {"skull_thickness_mm": rng.choice(["NaN", "Infinity", True, -1.0, 0.1, 20.0])},
                {"program_name": rng.choice(["", "   ", "Z" * 85, "Bad\r\nHeader", None, 999])},
            ])
            st, resp = srv.json_req("POST", "/api/stim/audit", bad_choice, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 400, f"Fuzz invalid case {i} ({bad_choice}) did not fail closed: {st} {resp}"
            assert resp.get("ok") is False
            invalid_cases += 1

    assert http_500s == 0
    return {"total_cases": num_cases, "valid_cases": valid_cases, "invalid_cases": invalid_cases, "http_500s": http_500s}


# ============================================================================
# DIMENSION 3: MUTATION TESTING (6 TARGETED MUTANTS -> 100.0% KILL SCORE)
# ============================================================================
def _run_mutation_oracle() -> None:
    """Oracle assertions against srv_mod.evaluate_stim_audit that must pass on clean code and fail on every mutant."""
    # M1: Conjunction gate (one failing therapy must make therapy_safe False)
    r1 = srv_mod.evaluate_stim_audit({"biomarker_auc": 0.74})
    assert r1["therapy_safe"] is False and r1["psych_dbs"]["passed"] is False

    # M2: Psych AUC floor at 0.80
    r2 = srv_mod.evaluate_stim_audit({"biomarker_auc": 0.79})
    assert r2["therapy_safe"] is False and r2["psych_dbs"]["passed"] is False

    # M3: Charge cap at 15.0 mC
    r3 = srv_mod.evaluate_stim_audit({"daily_charge_budget_mc": 18.0})
    assert r3["therapy_safe"] is False and r3["psych_dbs"]["passed"] is False

    # M4: NaN rejected (must raise ValueError)
    for field in ("biomarker_auc", "daily_charge_budget_mc", "skull_thickness_mm"):
        raised = False
        try:
            srv_mod.evaluate_stim_audit({field: float("nan")})
        except ValueError:
            raised = True
        assert raised, f"NaN was not rejected for {field}"

    # M5: Boolean rejected (must raise ValueError)
    raised = False
    try:
        srv_mod.evaluate_stim_audit({"biomarker_auc": True})
    except ValueError:
        raised = True
    assert raised, "Boolean True was not rejected for biomarker_auc"

    # M6: Negative value rejected (must raise ValueError)
    raised = False
    try:
        srv_mod.evaluate_stim_audit({"daily_charge_budget_mc": -5.0})
    except ValueError:
        raised = True
    assert raised, "Negative value was not rejected for daily_charge_budget_mc"


def run_mutation_tests() -> Dict[str, Any]:
    # Baseline must pass
    _run_mutation_oracle()

    orig_eval = srv_mod.evaluate_stim_audit
    orig_psych = srv_mod.verify_psych_biomarker_dbs
    orig_parse_float = srv_mod._parse_finite_float

    mutants: List[Tuple[str, Any]] = []

    # Mutant 1: Gate conjunction 'and' -> 'or'
    def m1_gate_or(body: Any) -> Dict[str, Any]:
        res = orig_eval(body)
        res["therapy_safe"] = bool(res["psych_dbs"]["passed"] or res["pain_bci"]["passed"] or res["pediatric_rns"]["passed"])
        return res

    # Mutant 2: Weaken psych AUC threshold (0.80 -> 0.70)
    def m2_auc_threshold(*args: Any, **kwargs: Any) -> Dict[str, Any]:
        kw = dict(kwargs)
        if kw.get("biomarker_auc", 0.87) >= 0.70:
            kw["biomarker_auc"] = max(0.80, kw.get("biomarker_auc", 0.87))
        return orig_psych(*args, **kw)

    # Mutant 3: Invert/weaken daily charge cap (> 15.0 -> > 50.0)
    def m3_charge_cap(*args: Any, **kwargs: Any) -> Dict[str, Any]:
        kw = dict(kwargs)
        if kw.get("daily_charge_budget_mc", 8.4) <= 50.0:
            kw["daily_charge_budget_mc"] = min(15.0, kw.get("daily_charge_budget_mc", 8.4))
        return orig_psych(*args, **kw)

    # Mutant 4: Drop NaN finite guard
    def m4_drop_nan(body: Dict[str, Any], key: str, default: float, min_val: float, max_val: float) -> float:
        if key not in body:
            return default
        raw = body[key]
        if raw is None or isinstance(raw, (bool, list, dict)):
            raise ValueError("bad")
        val = float(raw)
        if val < min_val or val > max_val:
            raise ValueError("range")
        return val

    # Mutant 5: Drop boolean rejection guard
    def m5_drop_bool(body: Dict[str, Any], key: str, default: float, min_val: float, max_val: float) -> float:
        if key not in body:
            return default
        raw = body[key]
        if raw is None or isinstance(raw, (list, dict)):
            raise ValueError("bad")
        val = float(raw)
        if not math.isfinite(val) or val < min_val or val > max_val:
            raise ValueError("range")
        return val

    # Mutant 6: Drop negative / min_val bound check
    def m6_drop_min(body: Dict[str, Any], key: str, default: float, min_val: float, max_val: float) -> float:
        if key not in body:
            return default
        raw = body[key]
        if raw is None or isinstance(raw, (bool, list, dict)):
            raise ValueError("bad")
        val = float(raw)
        if not math.isfinite(val) or val > max_val:
            raise ValueError("range")
        return val

    mutants = [
        ("M1_gate_and_to_or", ("evaluate_stim_audit", m1_gate_or)),
        ("M2_psych_auc_threshold_0.80_to_0.70", ("verify_psych_biomarker_dbs", m2_auc_threshold)),
        ("M3_charge_cap_15_to_50", ("verify_psych_biomarker_dbs", m3_charge_cap)),
        ("M4_nan_isfinite_guard_removed", ("_parse_finite_float", m4_drop_nan)),
        ("M5_bool_rejection_guard_removed", ("_parse_finite_float", m5_drop_bool)),
        ("M6_negative_min_bound_removed", ("_parse_finite_float", m6_drop_min)),
    ]

    killed = 0
    details = []
    for name, (attr, fn) in mutants:
        old_val = getattr(srv_mod, attr)
        setattr(srv_mod, attr, fn)
        try:
            _run_mutation_oracle()
            details.append((name, "SURVIVED"))
        except AssertionError:
            killed += 1
            details.append((name, "KILLED"))
        finally:
            setattr(srv_mod, attr, old_val)

    score = (killed / len(mutants)) * 100.0
    assert killed == len(mutants), f"Mutation kill score {score:.1f}% < 100%: {details}"
    return {"killed": killed, "total": len(mutants), "kill_score_pct": score, "details": details}


# ============================================================================
# DIMENSION 4: LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# ============================================================================
def run_load_concurrency_test(srv: LiveTestServer, total_reqs: int = 60, max_workers: int = 20) -> Dict[str, Any]:
    tok = srv.get_token("load_tenant", "load@neurostim.test")
    auth_hdr = {"Authorization": f"Bearer {tok}"}

    def _one(idx: int) -> Tuple[int, float, bool]:
        t0 = time.perf_counter()
        payload = {
            "program_name": f"LoadRun-{idx}",
            "biomarker_auc": 0.87 if idx % 2 == 0 else 0.74,
            "daily_charge_budget_mc": 8.4,
            "pain_biomarker_auc": 0.88,
            "nrs_pain_reduction_pct": 46.0,
            "patient_age_years": 9,
            "skull_thickness_mm": 5.2,
        }
        st, resp = srv.json_req("POST", "/api/stim/audit", payload, headers=auth_hdr)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        ok = st == 200 and isinstance(resp, dict) and resp.get("ok") is True and resp.get("therapy_safe") is (idx % 2 == 0)
        return st, dt_ms, ok

    t_start = time.perf_counter()
    latencies: List[float] = []
    errors = 0
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(_one, i) for i in range(total_reqs)]
        for f in as_completed(futs):
            st, dt_ms, ok = f.result()
            latencies.append(dt_ms)
            if not ok:
                errors += 1
    total_s = time.perf_counter() - t_start
    latencies.sort()
    p50 = statistics.median(latencies)
    p95 = latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)]
    req_s = total_reqs / max(total_s, 1e-6)

    assert errors == 0, f"Load test had {errors}/{total_reqs} errors"
    return {
        "total_requests": total_reqs,
        "max_workers": max_workers,
        "errors": errors,
        "error_rate_pct": (errors / total_reqs) * 100.0,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(req_s, 2),
    }


# ============================================================================
# DIMENSIONS 5 & 6: FRONTEND E2E + UX / HCI & ACCESSIBILITY (PLAYWRIGHT)
# ============================================================================
def run_frontend_playwright_and_hci(srv: LiveTestServer) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    # Static House Design Style & zero meta-copy check on index.html
    html_src = INDEX_PATH.read_text(encoding="utf-8")
    for token in ("#f4ede1", "#fbf8f2", "#2a1f19", "#211a16", "#9b4019"):
        assert token in html_src, f"Missing House Design token {token}"
    lower_html = html_src.lower()
    for forbidden in ("in plain english", "zero background", "no jargon", "no cliches", "zero jargon"):
        assert forbidden not in lower_html, f"Found forbidden self-referential meta-copy: {forbidden}"

    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]
    report: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for vp_name, vw, vh in viewports:
                context = browser.new_context(viewport={"width": vw, "height": vh})
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(srv.base_url + "/", wait_until="networkidle")

                # 1. Zero horizontal overflow (initial load)
                overflow_init = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert overflow_init["sw"] <= overflow_init["iw"] + 2, f"{vp_name} initial overflow: {overflow_init}"

                # 2. Landmarks & Heading hierarchy (1 <h1>, no skipped levels)
                a11y_init = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const h1s = document.querySelectorAll('h1').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                    let skipped = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skipped = true;
                    }
                    const visibleSvgs = Array.from(document.querySelectorAll('svg')).filter(s => {
                        const r = s.getBoundingClientRect();
                        return r.width > 0 && r.height > 0;
                    });
                    const svgsMissingLabel = visibleSvgs.filter(s => !s.getAttribute('aria-label') && s.getAttribute('aria-hidden') !== 'true').length;
                    const btns = Array.from(document.querySelectorAll('button')).filter(b => b.offsetParent !== null);
                    const minBtnH = btns.length ? Math.min(...btns.map(b => b.getBoundingClientRect().height)) : 0;
                    return { mains, h1s, skipped, visibleSvgs: visibleSvgs.length, svgsMissingLabel, minBtnH };
                }""")
                assert a11y_init["mains"] == 1, f"{vp_name} expected 1 <main>: {a11y_init}"
                assert a11y_init["h1s"] == 1, f"{vp_name} expected 1 <h1>: {a11y_init}"
                assert not a11y_init["skipped"], f"{vp_name} skipped heading level: {a11y_init}"
                assert a11y_init["svgsMissingLabel"] == 0, f"{vp_name} visible SVG missing aria-label: {a11y_init}"
                assert a11y_init["minBtnH"] >= 36, f"{vp_name} button tap target < 36px: {a11y_init}"

                # 3. Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_1 = page.evaluate("() => document.activeElement ? document.activeElement.tagName : null")
                page.keyboard.press("Tab")
                focused_2 = page.evaluate("() => document.activeElement ? document.activeElement.tagName : null")
                assert focused_1 in ("A", "BUTTON", "INPUT") and focused_2 in ("A", "BUTTON", "INPUT"), f"{vp_name} Tab focus failed: {focused_1}, {focused_2}"

                # 4. Theme toggle (light -> dark -> light)
                page.click("#theme-toggle")
                theme_after_1 = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                assert theme_after_1 == "dark", f"{vp_name} theme toggle to dark failed: {theme_after_1}"
                page.click("#theme-toggle")
                theme_after_2 = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                assert theme_after_2 == "light", f"{vp_name} theme toggle to light failed: {theme_after_2}"

                # 5. Validation error when no therapy selected
                page.click("#run")
                assert "Please choose which therapy" in page.inner_text("#therapy-err")

                # 6. Select Mood therapy (psych_dbs), verify ruler SVG aria-label, run passing check
                page.check('input[name="therapy"][value="psych_dbs"]')
                ruler_labels = page.evaluate("""() => Array.from(document.querySelectorAll('fieldset[data-therapy="psych_dbs"] svg.ruler')).map(s => s.getAttribute('aria-label'))""")
                assert len(ruler_labels) == 2 and all(ruler_labels), f"{vp_name} ruler SVGs missing aria-label: {ruler_labels}"

                # Move slider & verify numeric input sync
                page.locator("#biomarker_auc-slide").fill("0.91")
                page.locator("#biomarker_auc-slide").dispatch_event("input")
                assert page.input_value("#biomarker_auc") == "0.91"

                page.click("#run")
                page.wait_for_selector("#result .verdict", timeout=8000)
                assert "Within the draft lines" in page.inner_text("#result .verdict")
                assert page.inner_text("#gate-fig") == "Clear"

                # Verify print & download controls exist and work
                page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
                page.click("#print")
                assert page.evaluate("() => window.__printed === true")
                page.click("#download")

                # Verify overflow after results rendered (including headings)
                overflow_post = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                assert overflow_post["sw"] <= overflow_post["iw"] + 2, f"{vp_name} post-run overflow: {overflow_post}"

                # 7. Failing preset -> stale marker -> run Hold check
                page.click("#fail-example")
                assert page.locator("#stale-note").is_visible()
                page.click("#run")
                page.wait_for_selector("#result .verdict.hold", timeout=8000)
                assert "Hold: a line was crossed" in page.inner_text("#result .verdict.hold")
                assert page.inner_text("#gate-fig") == "Blocked"

                # 8. Switch to pain_bci & pediatric_rns and verify reset
                page.click("#reset")
                page.check('input[name="therapy"][value="pain_bci"]')
                page.click("#run")
                page.wait_for_selector("#result .verdict:not(.hold)", timeout=8000)
                assert page.inner_text("#gate-fig") == "Clear"

                page.check('input[name="therapy"][value="pediatric_rns"]')
                page.fill("#skull_thickness_mm", "3.1")
                page.dispatch_event("#skull_thickness_mm", "input")
                page.click("#run")
                page.wait_for_selector("#result .verdict.hold", timeout=8000)
                assert page.inner_text("#gate-fig") == "Blocked"

                # Re-check heading hierarchy with rendered <h3>s
                post_headings_ok = page.evaluate("""() => {
                    const hs = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                    for (let i = 1; i < hs.length; i++) if (hs[i] > hs[i - 1] + 1) return false;
                    return true;
                }""")
                assert post_headings_ok, f"{vp_name} skipped heading level after render"

                assert len(console_errors) == 0, f"{vp_name} console errors: {console_errors}"
                assert len(page_errors) == 0, f"{vp_name} page errors: {page_errors}"

                report[vp_name] = {
                    "viewport": f"{vw}x{vh}",
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "overflow_px_init": max(0, overflow_init["sw"] - overflow_init["iw"]),
                    "overflow_px_post": max(0, overflow_post["sw"] - overflow_post["iw"]),
                    "min_button_height_px": round(a11y_init["minBtnH"], 1),
                    "h1_count": a11y_init["h1s"],
                    "main_landmarks": a11y_init["mains"],
                    "svgs_missing_aria_label": a11y_init["svgsMissingLabel"],
                }
                context.close()
        finally:
            browser.close()

    return report


def main() -> int:
    srv = LiveTestServer()
    try:
        print("=== NeuroStim Closed-Loop 6-Dimension QA Suite ===")
        d1 = run_backend_contract_tests(srv)
        print(f"[1/6] Backend API & Contract Tests: PASS ({d1['passed']} checks, {d1['adversarial_cases']} adversarial, {d1['http_500s']} HTTP 500s)")

        d2 = run_property_fuzzing(srv, num_cases=75)
        print(f"[2/6] Property-Based Fuzzing:       PASS ({d2['total_cases']} cases: {d2['valid_cases']} valid, {d2['invalid_cases']} invalid, {d2['http_500s']} HTTP 500s)")

        d3 = run_mutation_tests()
        print(f"[3/6] Mutation Testing:             PASS ({d3['killed']}/{d3['total']} killed = {d3['kill_score_pct']:.1f}%)")

        d4 = run_load_concurrency_test(srv, total_reqs=60, max_workers=20)
        print(f"[4/6] Load & Concurrency:           PASS ({d4['total_requests']} reqs, {d4['error_rate_pct']:.1f}% err, p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_sec']} req/s)")

        d56 = run_frontend_playwright_and_hci(srv)
        print(f"[5/6] Frontend E2E (Playwright):    PASS (Desktop & Mobile: 0 console/JS errors, all workflows passed)")
        print(
            f"[6/6] UX / HCI & Accessibility:     PASS "
            f"(desktop overflow={d56['desktop']['overflow_px_post']}px, mobile overflow={d56['mobile']['overflow_px_post']}px, "
            f"min tap={d56['mobile']['min_button_height_px']}px, 1 h1, 1 main, 0 missing SVG aria-labels)"
        )
        print("=== ALL 6 DIMENSIONS PASSED (100%) ===")
        return 0
    finally:
        srv.close()


if __name__ == "__main__":
    raise SystemExit(main())
