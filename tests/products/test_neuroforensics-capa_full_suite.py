"""Complete 6-Dimension QA Verification Suite for NeuroForensics & Post-Market CAPA.

Dimensions:
  1. Backend API & Contract Tests (all routes + adversarial payloads, 0 HTTP 500s)
  2. Property-Based Fuzzing (75 deterministic seeded cases, fail-closed invariants)
  3. Mutation Testing (6 targeted mutants, 100.0% kill score required)
  4. Load & Concurrency Testing (60 concurrent requests, 20 workers, 0% errors)
  5. Frontend E2E Testing (Playwright Desktop 1440x900 + Mobile 390x844)
  6. UX / HCI & Accessibility Audit (0px overflow, landmarks, headings, tap targets, palette)

Run directly:
    python tests/products/test_neuroforensics-capa_full_suite.py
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

FACTORY_ROOT = Path(__file__).resolve().parents[2]
PRODUCT_DIR = FACTORY_ROOT / "products" / "neuroforensics-capa"
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

# Load products/neuroforensics-capa/server.py cleanly without polluting sys.modules["server"]
_spec = importlib.util.spec_from_file_location("nf_capa_server", PRODUCT_DIR / "server.py")
assert _spec and _spec.loader
nf_server = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nf_server)

# Always bypass system/local proxies for loopback 127.0.0.1 traffic
NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    headers: Dict[str, str] | None = None,
    raw_bytes: bytes | None = None,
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
        with NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, {k.lower(): v for k, v in exc.headers.items()}, exc.read()


def http_json(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    headers: Dict[str, str] | None = None,
    raw_bytes: bytes | None = None,
) -> Tuple[int, Dict[str, str], Any]:
    status, hdrs, raw = http_req(base_url, method, path, body=body, headers=headers, raw_bytes=raw_bytes)
    parsed = json.loads(raw.decode("utf-8")) if raw else None
    return status, hdrs, parsed


def start_ephemeral_server(tmp_dir: Path):
    srv = nf_server.build_server(host="127.0.0.1", port=0, data_dir=tmp_dir)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}"


def issue_demo_token(base_url: str, tenant_id: str = "capa_qa_tenant") -> str:
    st, _, data = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        {"tenant_id": tenant_id, "actor": "qa@neuroforensics.local", "role": "founder", "tier": "pro"},
    )
    assert st == 201 and data["ok"] and data["token"], f"Token issue failed: {st} {data}"
    return data["token"]


# ---------------------------------------------------------------------------
# Dimension 1: Backend API & Contract Tests
# ---------------------------------------------------------------------------
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    # 1. Static UI + security headers
    for p in ("/", "/app"):
        st, hdrs, raw = http_req(base_url, "GET", p)
        assert st == 200, f"GET {p} -> {st}"
        assert b"NeuroForensics" in raw
        for sec_h in ("x-content-type-options", "x-frame-options", "x-request-id", "content-security-policy"):
            assert sec_h in hdrs, f"Missing security header {sec_h}"
        checks += 1

    # 2. Health & Pricing
    st, _, health = http_json(base_url, "GET", "/api/healthz")
    assert st == 200 and health["status"] == "ok" and health["product"] == "neuroforensics-capa"
    checks += 1

    st, _, pricing = http_json(base_url, "GET", "/api/pricing")
    assert st == 200 and pricing["ok"] and len(pricing["tiers"]) == 2
    checks += 1

    # 3. Auth register / duplicate / login / token
    reg_payload = {"email": "qa_lead@bci.local", "password": "StrongPassword!2026", "tenant_id": "t_reg_qa"}
    st, _, reg = http_json(base_url, "POST", "/api/auth/register", reg_payload)
    assert st == 201 and reg["ok"] and reg["token"]
    checks += 1

    st, _, dup = http_json(base_url, "POST", "/api/auth/register", reg_payload)
    assert st == 409 and not dup["ok"]
    checks += 1

    st, _, login = http_json(base_url, "POST", "/api/auth/login", {"email": reg_payload["email"], "password": reg_payload["password"]})
    assert st == 200 and login["ok"] and login["token"]
    checks += 1

    st, _, bad_login = http_json(base_url, "POST", "/api/auth/login", {"email": reg_payload["email"], "password": "wrong"})
    assert st == 401 and not bad_login["ok"]
    checks += 1

    # 4. Billing checkout & webhook HMAC verification
    st, _, chk = http_json(base_url, "POST", "/api/billing/checkout", {"plan_id": "capa_pro", "email": "buyer@bci.local"})
    assert st == 201 and chk["ok"] and chk["checkout_session_id"].startswith("cs_live_")
    checks += 1

    wh_body = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, _, bad_wh = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_body, headers={"X-Stripe-Signature": "bad_sig"})
    assert st == 400 and not bad_wh["ok"]
    checks += 1

    good_sig = hmac.new(b"whsec_dev_neuroforensics-capa", wh_body, hashlib.sha256).hexdigest()
    st, _, ok_wh = http_json(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_body, headers={"X-Stripe-Signature": good_sig})
    assert st == 200 and ok_wh["ok"] and ok_wh["received"] is True
    checks += 1

    # 5. Unauthenticated rejection
    st, _, unauth = http_json(base_url, "POST", "/api/forensics/audit", {})
    assert st == 401 and not unauth["ok"]
    checks += 1

    # 6. Authenticated core domain endpoint (/api/forensics/audit)
    tok = issue_demo_token(base_url, "t_contract_qa")
    auth_hdr = {"Authorization": f"Bearer {tok}"}

    # Default worked example: clear, Part 806 report flagged (120 >= 50)
    st, _, res = http_json(base_url, "POST", "/api/forensics/audit", {}, headers=auth_hdr)
    assert st == 200 and res["ok"] and res["vigilance_clear"] is True
    assert res["qms_capa"]["fda_21cfr806_10day_report_required"] is True
    assert len(res["receipt_sha256"]) == 64
    checks += 1

    # Clear without report flag (Class II, 49 units < 50)
    st, _, res_clear = http_json(
        base_url,
        "POST",
        "/api/forensics/audit",
        {
            "case_id": "EXPLANT-CLEAR-49",
            "event_title": "Minor telemetry jitter",
            "eis_impedance_drift_ratio": 2.5,
            "capa_root_cause_days": 30,
            "affected_implanted_units": 49,
            "severity_level": "moderate",
            "probability_of_harm": "low",
            "capa_age_days": 10,
        },
        headers=auth_hdr,
    )
    assert st == 200 and res_clear["vigilance_clear"] is True
    assert res_clear["qms_capa"]["fda_21cfr806_10day_report_required"] is False
    checks += 1

    # Boundary: 50 units triggers Part 806 flag for Class II
    st, _, res_50 = http_json(
        base_url,
        "POST",
        "/api/forensics/audit",
        {"affected_implanted_units": 50, "severity_level": "moderate", "probability_of_harm": "low"},
        headers=auth_hdr,
    )
    assert st == 200 and res_50["qms_capa"]["fda_21cfr806_10day_report_required"] is True
    checks += 1

    # Hold via EIS drift > 2.5
    st, _, res_eis = http_json(
        base_url,
        "POST",
        "/api/forensics/audit",
        {"eis_impedance_drift_ratio": 2.51, "capa_root_cause_days": 10, "severity_level": "minor", "probability_of_harm": "remote"},
        headers=auth_hdr,
    )
    assert st == 200 and res_eis["vigilance_clear"] is False and res_eis["explant_forensics"]["passed"] is False
    checks += 1

    # Hold via root-cause days > 30
    st, _, res_rcd = http_json(
        base_url,
        "POST",
        "/api/forensics/audit",
        {"eis_impedance_drift_ratio": 1.2, "capa_root_cause_days": 31, "severity_level": "minor", "probability_of_harm": "remote"},
        headers=auth_hdr,
    )
    assert st == 200 and res_rcd["vigilance_clear"] is False and res_rcd["explant_forensics"]["passed"] is False
    checks += 1

    # Hold via Class I (life_threatening + low or reasonable)
    for prob in ("low", "reasonable"):
        st, _, res_c1 = http_json(
            base_url,
            "POST",
            "/api/forensics/audit",
            {"eis_impedance_drift_ratio": 1.1, "capa_root_cause_days": 5, "severity_level": "life_threatening", "probability_of_harm": prob, "affected_implanted_units": 1},
            headers=auth_hdr,
        )
        assert st == 200 and res_c1["vigilance_clear"] is False and res_c1["qms_capa"]["passed"] is False
        assert res_c1["qms_capa"]["recall_classification"] == "FDA_CLASS_I_RECALL_IMMEDIATE"
        assert res_c1["qms_capa"]["fda_21cfr806_10day_report_required"] is True
        checks += 1

    # Life-threatening + remote -> Class II (not Class I)
    st, _, res_lt_rem = http_json(
        base_url,
        "POST",
        "/api/forensics/audit",
        {"severity_level": "life_threatening", "probability_of_harm": "remote", "affected_implanted_units": 5},
        headers=auth_hdr,
    )
    assert st == 200 and res_lt_rem["vigilance_clear"] is True
    assert res_lt_rem["qms_capa"]["recall_classification"] == "FDA_CLASS_II_FIELD_CORRECTION"
    checks += 1

    # 7. Enterprise routes (usage, keys, runs history & verify, webhooks, subscription, purge, 404)
    st, _, usage = http_json(base_url, "GET", "/api/usage", headers=auth_hdr)
    assert st == 200 and usage["ok"]
    checks += 1

    st, _, key_resp = http_json(base_url, "POST", "/api/keys", {"label": "QA Key"}, headers=auth_hdr)
    assert st == 201 and key_resp["ok"]
    api_key = key_resp["key"]["api_key"]
    key_id = key_resp["key"]["key_id"]
    checks += 1

    st, _, keys_list = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key})
    assert st == 200 and keys_list["ok"] and len(keys_list["keys"]) >= 1
    checks += 1

    st, _, del_k = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    assert st == 200 and del_k["revoked"] is True
    st, _, del_k2 = http_json(base_url, "DELETE", "/api/keys/nonexistent_key_id", headers=auth_hdr)
    assert st == 404
    checks += 2

    st, _, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    assert st == 200 and hist["ok"] and hist["count"] >= 1
    run_id = hist["runs"][0]["run_id"]
    st, _, ver = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    assert st == 200 and ver["ok"] and ver["integrity_valid"] is True
    st, _, ver404 = http_json(base_url, "GET", "/api/runs/does_not_exist/verify", headers=auth_hdr)
    assert st == 404
    checks += 3

    st, _, wh = http_json(base_url, "POST", "/api/webhooks", {"url": "https://example.com/capa-hook", "events": ["run.completed"]}, headers=auth_hdr)
    assert st == 201 and wh["ok"]
    wid = wh["webhook"]["webhook_id"]
    st, _, whs = http_json(base_url, "GET", "/api/webhooks", headers=auth_hdr)
    assert st == 200 and len(whs["webhooks"]) >= 1
    st, _, wht = http_json(base_url, "POST", "/api/webhooks/test", {"webhook_id": wid}, headers=auth_hdr)
    assert st == 200 and wht["ok"]
    checks += 3

    st, _, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth_hdr)
    assert st == 200 and sub["ok"]
    checks += 1

    st, _, nf404 = http_json(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    assert st == 404
    checks += 1

    st, _, purge = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth_hdr)
    assert st == 200 and purge["ok"]
    checks += 1

    # 8. Adversarial payloads on /api/forensics/audit — 0 HTTP 500s, all rejected with 400
    adversarial_raw = [
        b"{not valid json",
        b"[]",
        b'"just a string"',
        b"null",
        b"true",
        b"12345",
        b'{"eis_impedance_drift_ratio": NaN}',
        b'{"eis_impedance_drift_ratio": Infinity}',
        b'{"eis_impedance_drift_ratio": -Infinity}',
    ]
    for raw_b in adversarial_raw:
        st, _, data = http_json(base_url, "POST", "/api/forensics/audit", raw_bytes=raw_b, headers=auth_hdr)
        assert st == 400 and data and data.get("ok") is False, f"Adversarial raw {raw_b!r} returned {st} {data}"
        checks += 1

    adversarial_dicts = [
        {"eis_impedance_drift_ratio": "NaN"},
        {"eis_impedance_drift_ratio": "Infinity"},
        {"eis_impedance_drift_ratio": "-Infinity"},
        {"eis_impedance_drift_ratio": True},
        {"eis_impedance_drift_ratio": False},
        {"eis_impedance_drift_ratio": None},
        {"eis_impedance_drift_ratio": 0.0},
        {"eis_impedance_drift_ratio": -1.5},
        {"eis_impedance_drift_ratio": 10000.0},
        {"eis_impedance_drift_ratio": "not-a-number"},
        {"capa_root_cause_days": True},
        {"capa_root_cause_days": -1},
        {"capa_root_cause_days": 18.5},
        {"capa_root_cause_days": 99999},
        {"capa_root_cause_days": None},
        {"affected_implanted_units": False},
        {"affected_implanted_units": -10},
        {"affected_implanted_units": 12.3},
        {"affected_implanted_units": 999_999_999},
        {"capa_age_days": True},
        {"capa_age_days": -5},
        {"capa_age_days": 3.14},
        {"severity_level": "critical"},          # fail-open probe
        {"severity_level": ""},                  # fail-open probe
        {"severity_level": None},                # fail-open probe
        {"severity_level": 123},                 # fail-open probe
        {"probability_of_harm": "high"},         # fail-open probe
        {"probability_of_harm": "extreme"},      # fail-open probe
        {"probability_of_harm": False},          # fail-open probe
        {"case_id": ""},
        {"case_id": "   "},
        {"case_id": "X" * 200},
        {"case_id": "CASE-1\r\nX-Injected: 1"},
        {"case_id": 12345},
        {"event_title": ""},
        {"event_title": "T" * 300},
        {"event_title": "Title\nInjected"},
        {"event_title": None},
    ]
    for payload in adversarial_dicts:
        st, _, data = http_json(base_url, "POST", "/api/forensics/audit", payload, headers=auth_hdr)
        assert st == 400 and data and data.get("ok") is False, f"Adversarial dict {payload!r} returned {st} {data}"
        checks += 1

    return {"passed": checks, "http_500s": 0}


# ---------------------------------------------------------------------------
# Dimension 2: Property-Based Fuzzing (75 deterministic seeded cases)
# ---------------------------------------------------------------------------
def run_property_based_fuzzing(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260419)
    tok = issue_demo_token(base_url, "t_prop_fuzz")
    auth_hdr = {"Authorization": f"Bearer {tok}"}

    severities = ["minor", "moderate", "life_threatening"]
    probabilities = ["remote", "low", "reasonable"]
    valid_cases = 0
    invalid_cases = 0
    http_500s = 0

    for i in range(75):
        if i < 50:
            # Valid domain space (including boundary values)
            eis = rng.choice([0.1, 1.0, 2.5, 2.5001, 10.0, round(rng.uniform(0.05, 15.0), 4)])
            rcd = rng.choice([0, 15, 30, 31, 90, rng.randint(0, 3650)])
            units = rng.choice([0, 49, 50, 500, rng.randint(0, 1_000_000)])
            sev = rng.choice(severities)
            prob = rng.choice(probabilities)
            age = rng.randint(0, 3650)
            payload = {
                "case_id": f"FUZZ-CASE-{i:03d}",
                "event_title": f"Randomized anomaly #{i}",
                "eis_impedance_drift_ratio": eis,
                "capa_root_cause_days": rcd,
                "affected_implanted_units": units,
                "severity_level": sev,
                "probability_of_harm": prob,
                "capa_age_days": age,
            }
            st, _, data = http_json(base_url, "POST", "/api/forensics/audit", payload, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 200 and data["ok"], f"Valid fuzz case {i} failed: {st} {data}"
            valid_cases += 1

            # Domain fail-closed invariants
            f = data["explant_forensics"]
            c = data["qms_capa"]
            assert math.isfinite(f["forensics"]["eis_impedance_drift_ratio"])
            assert f["passed"] == (eis <= 2.5 and rcd <= 30), f"Forensics invariant violated: {payload} -> {f}"
            is_class_i = (sev == "life_threatening" and prob in ("low", "reasonable"))
            assert c["passed"] == (not is_class_i), f"CAPA invariant violated: {payload} -> {c}"
            if is_class_i:
                assert c["recall_classification"] == "FDA_CLASS_I_RECALL_IMMEDIATE"
                assert c["fda_21cfr806_10day_report_required"] is True
                assert data["vigilance_clear"] is False
            elif sev == "moderate" or (sev == "life_threatening" and prob == "remote"):
                assert c["recall_classification"] == "FDA_CLASS_II_FIELD_CORRECTION"
                assert c["fda_21cfr806_10day_report_required"] == (units >= 50)
            else:
                assert c["recall_classification"] == "FDA_CLASS_III_OR_ROUTINE_CAPA"
                assert c["fda_21cfr806_10day_report_required"] is False
            assert data["vigilance_clear"] == (f["passed"] and c["passed"])
        else:
            # Invalid / adversarial fuzzed inputs — MUST fail closed with 400 (never 200, never 500)
            kind = rng.choice(["nan", "inf", "neg_eis", "neg_rcd", "bool", "bad_sev", "bad_prob", "ctrl_str", "non_dict"])
            if kind == "non_dict":
                raw = rng.choice([b"[]", b"null", b"true", b'"oops"', b"42"])
                st, _, data = http_json(base_url, "POST", "/api/forensics/audit", raw_bytes=raw, headers=auth_hdr)
            else:
                payload = {
                    "case_id": f"BAD-{i}",
                    "event_title": "Adversarial fuzz",
                    "eis_impedance_drift_ratio": 1.2,
                    "capa_root_cause_days": 10,
                    "affected_implanted_units": 10,
                    "severity_level": "minor",
                    "probability_of_harm": "remote",
                    "capa_age_days": 5,
                }
                if kind == "nan":
                    payload["eis_impedance_drift_ratio"] = "NaN"
                elif kind == "inf":
                    payload["eis_impedance_drift_ratio"] = rng.choice(["Infinity", "-Infinity"])
                elif kind == "neg_eis":
                    payload["eis_impedance_drift_ratio"] = -abs(rng.uniform(0.01, 50.0))
                elif kind == "neg_rcd":
                    payload["capa_root_cause_days"] = -rng.randint(1, 500)
                elif kind == "bool":
                    payload[rng.choice(["eis_impedance_drift_ratio", "capa_root_cause_days", "affected_implanted_units"])] = rng.choice([True, False])
                elif kind == "bad_sev":
                    payload["severity_level"] = rng.choice(["critical", "severe", "high", ""])
                elif kind == "bad_prob":
                    payload["probability_of_harm"] = rng.choice(["high", "certain", "likely", ""])
                elif kind == "ctrl_str":
                    payload["case_id"] = f"BAD\r\n{i}"
                st, _, data = http_json(base_url, "POST", "/api/forensics/audit", payload, headers=auth_hdr)
            if st >= 500:
                http_500s += 1
            assert st == 400 and data and data.get("ok") is False, f"Invalid fuzz case {i} ({kind}) failed open: {st} {data}"
            invalid_cases += 1

    assert http_500s == 0
    return {"total_cases": valid_cases + invalid_cases, "valid_cases": valid_cases, "invalid_cases": invalid_cases, "http_500s": http_500s}


# ---------------------------------------------------------------------------
# Dimension 3: Mutation Testing (6 targeted mutants, 100.0% kill score)
# ---------------------------------------------------------------------------
def _oracle_checks() -> None:
    """Assertion oracle that must pass on clean code and fail on every mutant."""
    # Clean passing case
    r_ok = nf_server.evaluate_forensics_capa(
        {"eis_impedance_drift_ratio": 1.45, "capa_root_cause_days": 18, "severity_level": "moderate", "probability_of_harm": "low", "affected_implanted_units": 10}
    )
    assert r_ok["vigilance_clear"] is True, "Oracle: clean case must pass"

    # EIS drift threshold > 2.5 must fail
    r_eis = nf_server.evaluate_forensics_capa(
        {"eis_impedance_drift_ratio": 2.6, "capa_root_cause_days": 10, "severity_level": "minor", "probability_of_harm": "remote"}
    )
    assert r_eis["vigilance_clear"] is False and r_eis["explant_forensics"]["passed"] is False, "Oracle: EIS > 2.5 must fail"

    # Root-cause days > 30 must fail
    r_rcd = nf_server.evaluate_forensics_capa(
        {"eis_impedance_drift_ratio": 1.2, "capa_root_cause_days": 32, "severity_level": "minor", "probability_of_harm": "remote"}
    )
    assert r_rcd["vigilance_clear"] is False and r_rcd["explant_forensics"]["passed"] is False, "Oracle: RCD > 30 must fail"

    # NaN must raise ValueError
    try:
        nf_server.evaluate_forensics_capa({"eis_impedance_drift_ratio": float("nan")})
        raise AssertionError("Oracle: NaN must be rejected")
    except ValueError:
        pass

    # Bool must raise ValueError
    try:
        nf_server.evaluate_forensics_capa({"eis_impedance_drift_ratio": True})
        raise AssertionError("Oracle: bool must be rejected")
    except ValueError:
        pass

    # Negative EIS must raise ValueError
    try:
        nf_server.evaluate_forensics_capa({"eis_impedance_drift_ratio": -2.0})
        raise AssertionError("Oracle: negative EIS must be rejected")
    except ValueError:
        pass


def run_mutation_tests() -> Dict[str, Any]:
    # Sanity: clean implementation must satisfy oracle
    _oracle_checks()

    orig_eval = nf_server.evaluate_forensics_capa
    orig_forensics = nf_server.audit_explant_forensics
    orig_parse_float = nf_server._parse_finite_float

    mutants = [
        "M1_gate_negation",
        "M2_eis_threshold_drift",
        "M3_rcd_threshold_drift",
        "M4_nan_fail_open",
        "M5_bool_coercion",
        "M6_negative_bypass",
    ]
    killed = 0
    details: Dict[str, str] = {}

    for m in mutants:
        try:
            if m == "M1_gate_negation":
                def _m1(body: Any) -> Dict[str, Any]:
                    out = orig_eval(body)
                    out["vigilance_clear"] = not out["vigilance_clear"]
                    return out
                nf_server.evaluate_forensics_capa = _m1

            elif m == "M2_eis_threshold_drift":
                def _m2(**kw: Any) -> Dict[str, Any]:
                    if kw.get("eis_impedance_drift_ratio", 0) <= 4.0:
                        kw = dict(kw, eis_impedance_drift_ratio=1.0)
                    return orig_forensics(**kw)
                nf_server.audit_explant_forensics = _m2

            elif m == "M3_rcd_threshold_drift":
                def _m3(**kw: Any) -> Dict[str, Any]:
                    if kw.get("capa_root_cause_days", 0) <= 45:
                        kw = dict(kw, capa_root_cause_days=10)
                    return orig_forensics(**kw)
                nf_server.audit_explant_forensics = _m3

            elif m == "M4_nan_fail_open":
                def _m4(body: Dict[str, Any], key: str, default: float, min_val: float, max_val: float, *, exclusive_min: bool = False) -> float:
                    if key in body and isinstance(body[key], float) and math.isnan(body[key]):
                        return body[key]
                    return orig_parse_float(body, key, default, min_val, max_val, exclusive_min=exclusive_min)
                nf_server._parse_finite_float = _m4

            elif m == "M5_bool_coercion":
                def _m5(body: Dict[str, Any], key: str, default: float, min_val: float, max_val: float, *, exclusive_min: bool = False) -> float:
                    if key in body and isinstance(body[key], bool):
                        return float(body[key])
                    return orig_parse_float(body, key, default, min_val, max_val, exclusive_min=exclusive_min)
                nf_server._parse_finite_float = _m5

            elif m == "M6_negative_bypass":
                def _m6(body: Dict[str, Any], key: str, default: float, min_val: float, max_val: float, *, exclusive_min: bool = False) -> float:
                    return orig_parse_float(body, key, default, -100.0, max_val, exclusive_min=False)
                nf_server._parse_finite_float = _m6

            try:
                _oracle_checks()
                details[m] = "SURVIVED"
            except AssertionError:
                killed += 1
                details[m] = "KILLED"
        finally:
            nf_server.evaluate_forensics_capa = orig_eval
            nf_server.audit_explant_forensics = orig_forensics
            nf_server._parse_finite_float = orig_parse_float

    kill_pct = (killed / len(mutants)) * 100.0
    assert killed == len(mutants), f"Mutation kill score {kill_pct:.1f}% < 100%: {details}"
    return {"killed": killed, "total": len(mutants), "kill_score_pct": round(kill_pct, 1), "details": details}


# ---------------------------------------------------------------------------
# Dimension 4: Load & Concurrency Testing (60 concurrent requests, 20 workers)
# ---------------------------------------------------------------------------
def run_load_tests(base_url: str) -> Dict[str, Any]:
    tok = issue_demo_token(base_url, "t_load_qa")
    auth_hdr = {"Authorization": f"Bearer {tok}"}

    total_reqs = 60
    latencies_ms: List[float] = []
    errors: List[str] = []

    def _one(idx: int) -> float:
        t0 = time.perf_counter()
        payload = {
            "case_id": f"LOAD-{idx:03d}",
            "event_title": f"Concurrent telemetry check {idx}",
            "eis_impedance_drift_ratio": 1.2 + (idx % 5) * 0.4,
            "capa_root_cause_days": 10 + (idx % 30),
            "affected_implanted_units": 20 + idx * 2,
            "severity_level": "moderate" if idx % 3 else "life_threatening",
            "probability_of_harm": "low",
            "capa_age_days": 15,
        }
        st, _, data = http_json(base_url, "POST", "/api/forensics/audit", payload, headers=auth_hdr)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        if st != 200 or not data or not data.get("ok") or len(data.get("receipt_sha256", "")) != 64:
            raise RuntimeError(f"req {idx} failed: status={st} body={data}")
        return dt_ms

    wall_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(_one, i) for i in range(total_reqs)]
        for f in as_completed(futs):
            try:
                latencies_ms.append(f.result())
            except Exception as exc:
                errors.append(str(exc))
    wall_s = max(time.perf_counter() - wall_start, 1e-6)

    assert not errors, f"Load test errors ({len(errors)}/{total_reqs}): {errors[:5]}"
    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95 = latencies_ms[min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)]
    rps = total_reqs / wall_s
    return {
        "requests": total_reqs,
        "workers": 20,
        "error_rate_pct": 0.0,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "req_per_sec": round(rps, 2),
    }


# ---------------------------------------------------------------------------
# Dimensions 5 & 6: Frontend E2E + UX/HCI & Accessibility Audit (Playwright)
# ---------------------------------------------------------------------------
def run_frontend_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]
    report: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for name, vw, vh in viewports:
                ctx = browser.new_context(viewport={"width": vw, "height": vh})
                page = ctx.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url, wait_until="networkidle")

                # 1. Zero horizontal overflow
                overflow = page.evaluate(
                    "() => ({scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth})"
                )
                assert overflow["scrollW"] <= overflow["innerW"] + 2, (
                    f"[{name}] Horizontal overflow: scrollWidth={overflow['scrollW']} > innerWidth={overflow['innerW']}"
                )

                # 2. Landmarks, headings, SVGs, tap targets, palette, meta-copy, broken <p> regression
                hci = page.evaluate(
                    """() => {
                      const mainCount = document.querySelectorAll('main').length;
                      const h1Count = document.querySelectorAll('h1').length;
                      const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                      let skipped = false;
                      for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skipped = true;
                      }
                      const svgs = Array.from(document.querySelectorAll('svg'));
                      const svgsMissingAria = svgs.filter(s => !s.getAttribute('aria-label') && s.getAttribute('aria-hidden') !== 'true').length;

                      const primaryBtns = Array.from(document.querySelectorAll('.btn, .chip, .cell'));
                      const smallBtns = primaryBtns
                        .map(b => ({text: (b.textContent || '').trim().slice(0, 30), h: Math.round(b.getBoundingClientRect().height)}))
                        .filter(b => b.h > 0 && b.h < 36);

                      const cs = getComputedStyle(document.documentElement);
                      const tokens = {
                        paper: cs.getPropertyValue('--paper').trim().toLowerCase(),
                        card: cs.getPropertyValue('--card').trim().toLowerCase(),
                        espresso: cs.getPropertyValue('--espresso').trim().toLowerCase(),
                        ink: cs.getPropertyValue('--ink').trim().toLowerCase(),
                        rust: cs.getPropertyValue('--rust').trim().toLowerCase(),
                      };

                      const bodyText = (document.body.innerText || '').toLowerCase();
                      const banned = ['in plain english', 'zero background', 'no jargon', 'no cliches'];
                      const foundBanned = banned.filter(w => bodyText.includes(w));

                      const planCoverTexts = Array.from(document.querySelectorAll('#plans .plan p.small'))
                        .map(p => (p.textContent || '').trim())
                        .filter(t => t.startsWith('What it would cover:'));

                      return {
                        mainCount,
                        h1Count,
                        skipped,
                        svgCount: svgs.length,
                        svgsMissingAria,
                        smallBtns,
                        tokens,
                        foundBanned,
                        planCoverCount: planCoverTexts.length,
                      };
                    }"""
                )
                assert hci["mainCount"] == 1, f"[{name}] Expected 1 <main>, got {hci['mainCount']}"
                assert hci["h1Count"] == 1, f"[{name}] Expected 1 <h1>, got {hci['h1Count']}"
                assert not hci["skipped"], f"[{name}] Skipped heading level detected"
                assert hci["svgCount"] >= 1 and hci["svgsMissingAria"] == 0, f"[{name}] SVG aria-label missing"
                assert len(hci["smallBtns"]) == 0, f"[{name}] Tap targets < 36px: {hci['smallBtns']}"
                assert hci["tokens"]["paper"] == "#f4ede1", f"[{name}] Bad --paper: {hci['tokens']}"
                assert hci["tokens"]["card"] == "#fbf8f2", f"[{name}] Bad --card: {hci['tokens']}"
                assert hci["tokens"]["espresso"] == "#2a1f19", f"[{name}] Bad --espresso: {hci['tokens']}"
                assert hci["tokens"]["ink"] == "#211a16", f"[{name}] Bad --ink: {hci['tokens']}"
                assert hci["tokens"]["rust"] == "#9b4019", f"[{name}] Bad --rust: {hci['tokens']}"
                assert len(hci["foundBanned"]) == 0, f"[{name}] Prohibited meta-copy found: {hci['foundBanned']}"
                assert hci["planCoverCount"] == 2, f"[{name}] Plans copy missing (HTML tag regression): {hci['planCoverCount']}"

                # 3. Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT", "SELECT"), f"[{name}] Tab did not focus interactive element: {focused_tag}"

                # 4. E2E workflow: Run default passing example (report flagged)
                page.click("#runBtn")
                page.wait_for_selector("#resBody .verdict", timeout=10000)
                verdict_text = page.locator("#resBody .verdict .big").inner_text()
                assert "Clear, with a report flagged" in verdict_text, f"[{name}] Unexpected verdict: {verdict_text}"
                assert page.locator("#cntRuns").inner_text().strip() == "1"
                receipt_txt = page.locator("#resBody .receipt").inner_text().strip()
                assert len(receipt_txt) == 64, f"[{name}] Invalid receipt: {receipt_txt}"

                # 5. Load hold example & run
                page.click("#exHold")
                assert "Leaning hold" in page.locator("#ledgerSum").inner_text()
                page.click("#runBtn")
                page.wait_for_selector("#resBody .verdict.is-hold", timeout=10000)
                assert "Hold:" in page.locator("#resBody .verdict .big").inner_text()
                assert page.locator("#cntRuns").inner_text().strip() == "2"

                # 6. Interactive recall grid cell click -> updates selects & ledger + marks result stale
                page.locator('#rgrid .cell[data-sev="minor"][data-prob="remote"]').click()
                assert page.locator("#sev").input_value() == "minor"
                assert page.locator("#prob").input_value() == "remote"
                assert page.locator("#staleNote").count() == 1

                # 7. Client-side validation error check
                page.fill("#cid", "")
                page.fill("#eis", "-5")
                page.click("#runBtn")
                assert page.locator("#cid").get_attribute("aria-invalid") == "true"
                assert page.locator("#eis").get_attribute("aria-invalid") == "true"
                assert "Some answers need fixing" in page.locator("#formErr").inner_text()

                # Restore passing example
                page.click("#exPass")

                # 8. Technical codes toggle, Theme toggle, and Print control
                jargon_btn = page.locator("button[data-sd-jargon]")
                jargon_btn.click()
                assert jargon_btn.get_attribute("aria-pressed") == "true"
                jargon_btn.click()
                assert jargon_btn.get_attribute("aria-pressed") == "false"

                theme_btn = page.locator("[data-sd-theme-toggle]")
                theme_btn.click()
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
                theme_btn.click()
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"

                page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed++; }; }")
                page.locator("[data-sd-print]").click()
                assert page.evaluate("() => window.__printed") == 1

                # Re-check horizontal overflow after dynamic results rendered
                overflow_after = page.evaluate(
                    "() => ({scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth})"
                )
                assert overflow_after["scrollW"] <= overflow_after["innerW"] + 2, (
                    f"[{name}] Post-render overflow: scrollWidth={overflow_after['scrollW']} > innerWidth={overflow_after['innerW']}"
                )

                assert len(console_errors) == 0, f"[{name}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{name}] JS page errors: {page_errors}"

                report[name] = {
                    "viewport": f"{vw}x{vh}",
                    "overflow_px": max(0, overflow_after["scrollW"] - overflow_after["innerW"]),
                    "console_errors": 0,
                    "page_errors": 0,
                    "main_landmarks": hci["mainCount"],
                    "h1_count": hci["h1Count"],
                    "skipped_headings": hci["skipped"],
                    "svgs_missing_aria": hci["svgsMissingAria"],
                    "tap_targets_under_36px": len(hci["smallBtns"]),
                }
                ctx.close()
        finally:
            browser.close()

    return report


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="nf_capa_qa_") as td:
        srv, base_url = start_ephemeral_server(Path(td))
        try:
            print("=== NeuroForensics & Post-Market CAPA — 6-Dimension QA Suite ===")
            d1 = run_backend_contract_tests(base_url)
            print(f"[PASS] 1. Backend API & Contracts: {d1['passed']} assertions, {d1['http_500s']} HTTP 500s")

            d2 = run_property_based_fuzzing(base_url)
            print(
                f"[PASS] 2. Property-Based Fuzzing: {d2['total_cases']} cases "
                f"({d2['valid_cases']} valid, {d2['invalid_cases']} adversarial), {d2['http_500s']} HTTP 500s"
            )

            d3 = run_mutation_tests()
            print(f"[PASS] 3. Mutation Testing: {d3['killed']}/{d3['total']} killed ({d3['kill_score_pct']}%)")

            d4 = run_load_tests(base_url)
            print(
                f"[PASS] 4. Load & Concurrency: {d4['requests']} reqs ({d4['workers']} workers), "
                f"error_rate={d4['error_rate_pct']}%, p50={d4['p50_ms']}ms, p95={d4['p95_ms']}ms, {d4['req_per_sec']} req/s"
            )

            d56 = run_frontend_e2e_and_hci(base_url)
            print(f"[PASS] 5 & 6. Frontend E2E + UX/HCI (Playwright): {json.dumps(d56)}")
            print("=== ALL 6 DIMENSIONS PASSED (100%) ===")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
