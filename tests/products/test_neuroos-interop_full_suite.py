"""Complete 6-Dimension QA Verification Suite for NeuroOS Universal Interop Hub (`neuroos-interop`).

Dimensions:
  1. Backend API & Contract Tests (all GET/POST/DELETE/OPTIONS routes + adversarial payloads)
  2. Property-Based Fuzzing (75 deterministic seeded randomized cases)
  3. Mutation Testing (6 targeted gate/threshold/negation/NaN/bool/negative mutants, 100% kill target)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor(max_workers=20))
  5. Frontend E2E via Playwright (Desktop 1440x900 & Mobile 390x844)
  6. UX / HCI & Accessibility Audit (overflow, landmarks, headings, ARIA, tap targets, keyboard, design tokens)

Run directly:
    python tests/products/test_neuroos-interop_full_suite.py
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

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SERVER_PATH = REPO_ROOT / "products" / "neuroos-interop" / "server.py"
INDEX_PATH = REPO_ROOT / "products" / "neuroos-interop" / "index.html"


def _load_server_module():
    spec = importlib.util.spec_from_file_location("neuroos_interop_server", SERVER_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Loopback-only opener that bypasses any system HTTP/HTTPS proxy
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
    url = f"{base_url}{path}"
    hdrs: Dict[str, str] = {}
    if headers:
        hdrs.update(headers)
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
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
) -> Tuple[int, Dict[str, Any]]:
    st, _, raw = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers)
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except Exception:
        parsed = {"_raw": raw.decode("utf-8", errors="replace")}
    return st, parsed


class EphemeralServer:
    def __init__(self, mod):
        self._mod = mod
        self._tmp = tempfile.TemporaryDirectory(prefix="neuroos_interop_qa_")
        self.srv = mod.build_server(host="127.0.0.1", port=0, data_dir=Path(self._tmp.name))
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def __enter__(self) -> "EphemeralServer":
        self._thread.start()
        # Wait briefly until healthz responds
        for _ in range(40):
            try:
                st, _ = http_json(self.base_url, "GET", "/api/healthz")
                if st == 200:
                    return self
            except Exception:
                time.sleep(0.05)
        raise RuntimeError("Ephemeral server did not become ready")

    def __exit__(self, exc_type, exc, tb) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=5)
        self._tmp.cleanup()


def get_auth_headers(base_url: str, tenant: str = "qa_tenant_interop") -> Dict[str, str]:
    st, data = http_json(
        base_url,
        "POST",
        "/api/auth/token",
        body={"tenant_id": tenant, "actor": "qa@neuroos.demo", "role": "founder"},
    )
    assert st == 201 and data.get("token"), f"Token issuance failed: {st} {data}"
    return {"Authorization": f"Bearer {data['token']}"}


# =============================================================================
# DIMENSION 1: Backend API & Contract Tests
# =============================================================================
def run_backend_contract_tests(base_url: str, srv) -> int:
    checks = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal checks
        assert cond, msg
        checks += 1

    # Socket backlog hardened
    check(getattr(srv, "request_queue_size", 0) >= 128, "request_queue_size must be >= 128")

    # Static UI & health & pricing & OPTIONS
    st, hdrs, body = http_req(base_url, "GET", "/")
    check(st == 200 and b"NeuroOS" in body, f"GET / failed: {st}")
    check("X-Request-Id" in hdrs or "x-request-id" in {k.lower() for k in hdrs}, "Missing X-Request-Id")

    st, _, body = http_req(base_url, "GET", "/app")
    check(st == 200 and b"NeuroOS" in body, f"GET /app failed: {st}")

    st, _, _ = http_req(base_url, "OPTIONS", "/api/interop/certify")
    check(st == 204, f"OPTIONS failed: {st}")

    st, data = http_json(base_url, "GET", "/api/healthz")
    check(st == 200 and data.get("status") == "ok" and data.get("product") == "neuroos-interop", f"healthz: {data}")

    st, data = http_json(base_url, "GET", "/api/pricing")
    check(st == 200 and data.get("ok") is True and len(data.get("tiers", [])) == 2, f"pricing: {data}")

    # Auth register / duplicate / login / invalid login
    reg_email = "founder_interop@example.com"
    st, reg = http_json(
        base_url,
        "POST",
        "/api/auth/register",
        body={"email": reg_email, "password": "StrongPassword123!", "tenant_id": "reg_tenant"},
    )
    check(st == 201 and reg.get("ok") is True and bool(reg.get("token")), f"register: {st} {reg}")

    st, dup = http_json(
        base_url,
        "POST",
        "/api/auth/register",
        body={"email": reg_email, "password": "StrongPassword123!", "tenant_id": "reg_tenant"},
    )
    check(st == 409 and dup.get("ok") is False, f"duplicate register: {st} {dup}")

    st, login_ok = http_json(
        base_url,
        "POST",
        "/api/auth/login",
        body={"email": reg_email, "password": "StrongPassword123!"},
    )
    check(st == 200 and login_ok.get("ok") is True and bool(login_ok.get("token")), f"login ok: {st}")

    st, login_bad = http_json(
        base_url,
        "POST",
        "/api/auth/login",
        body={"email": reg_email, "password": "WrongPassword!"},
    )
    check(st == 401 and login_bad.get("ok") is False, f"login bad: {st}")

    # Unauthenticated certify -> 401
    st, unauth = http_json(base_url, "POST", "/api/interop/certify", body={"os_bridge_name": "B1"})
    check(st == 401 and unauth.get("ok") is False, f"unauth certify: {st}")

    auth = get_auth_headers(base_url, "contract_tenant")

    # Certify PASS (default + explicit)
    st, res = http_json(
        base_url,
        "POST",
        "/api/interop/certify",
        body={
            "os_bridge_name": "Example-Bridge-A",
            "lsl_clock_jitter_ms": 0.35,
            "hid_bridge_latency_ms": 8.2,
            "supported_os_targets": 4,
        },
        headers=auth,
    )
    check(
        st == 200
        and res.get("ok") is True
        and res.get("interop_certified") is True
        and len(str(res.get("receipt_sha256", ""))) == 64
        and res["neural_os_interop"]["verdict"] == "NEURAL_OS_INTEROP_PASS",
        f"PASS certify failed: {st} {res}",
    )

    # Exact boundary PASS (1.0 ms jitter, 15.0 ms latency, 1 OS target)
    st, res_b = http_json(
        base_url,
        "POST",
        "/api/interop/certify",
        body={
            "os_bridge_name": "Boundary-Bridge",
            "lsl_clock_jitter_ms": 1.0,
            "hid_bridge_latency_ms": 15.0,
            "supported_os_targets": 1,
        },
        headers=auth,
    )
    check(st == 200 and res_b.get("interop_certified") is True, f"Boundary PASS failed: {res_b}")

    # High jitter HOLD
    st, res_j = http_json(
        base_url,
        "POST",
        "/api/interop/certify",
        body={"os_bridge_name": "HighJitter", "lsl_clock_jitter_ms": 1.05, "hid_bridge_latency_ms": 8.0},
        headers=auth,
    )
    check(
        st == 200
        and res_j.get("interop_certified") is False
        and any("LSL_JITTER_HIGH" in v for v in res_j["neural_os_interop"]["violations"]),
        f"High jitter HOLD failed: {res_j}",
    )

    # High latency HOLD
    st, res_l = http_json(
        base_url,
        "POST",
        "/api/interop/certify",
        body={"os_bridge_name": "HighLat", "lsl_clock_jitter_ms": 0.2, "hid_bridge_latency_ms": 15.1},
        headers=auth,
    )
    check(
        st == 200
        and res_l.get("interop_certified") is False
        and any("HID_LATENCY_HIGH" in v for v in res_l["neural_os_interop"]["violations"]),
        f"High latency HOLD failed: {res_l}",
    )

    # Safety booleans fail-closed HOLD
    st, res_s = http_json(
        base_url,
        "POST",
        "/api/interop/certify",
        body={
            "os_bridge_name": "UnsafeBridge",
            "lsl_clock_jitter_ms": 0.2,
            "hid_bridge_latency_ms": 5.0,
            "ieee_p2731_compliant": False,
            "raw_stream_sandbox_blocked": False,
            "offline_fallback_verified": False,
        },
        headers=auth,
    )
    v_str = " ".join(res_s.get("neural_os_interop", {}).get("violations", []))
    check(
        st == 200
        and res_s.get("interop_certified") is False
        and "IEEE_P2731_NONCOMPLIANT" in v_str
        and "SANDBOX_LEAK_RISK" in v_str
        and "CLOUD_DEPENDENCY_RISK" in v_str,
        f"Safety flags fail-closed failed: {res_s}",
    )

    # Enterprise routes: usage, API keys, runs history & verify, webhooks, billing, purge
    st, usage = http_json(base_url, "GET", "/api/usage", headers=auth)
    check(st == 200 and usage.get("ok") is True, f"usage: {st} {usage}")

    st, key_res = http_json(base_url, "POST", "/api/keys", body={"label": "QA Key"}, headers=auth)
    check(st == 201 and key_res.get("ok") is True, f"create key: {st} {key_res}")
    api_key_val = key_res["key"]["api_key"]
    key_id = key_res["key"]["key_id"]

    st, keys_list = http_json(base_url, "GET", "/api/keys", headers={"X-API-Key": api_key_val})
    check(st == 200 and len(keys_list.get("keys", [])) >= 1, f"list keys via X-API-Key: {st}")

    st, del_k = http_json(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth)
    check(st == 200 and del_k.get("revoked") is True, f"delete key: {st}")

    st, del_404 = http_json(base_url, "DELETE", "/api/keys/nonexistent_key", headers=auth)
    check(st == 404, f"delete missing key: {st}")

    st, hist = http_json(base_url, "GET", "/api/runs/history", headers=auth)
    check(st == 200 and hist.get("count", 0) >= 1, f"runs history: {st} {hist}")
    run_id = hist["runs"][0]["run_id"]

    st, ver = http_json(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth)
    check(st == 200 and ver.get("ok") is True, f"verify run: {st} {ver}")

    st, ver_404 = http_json(base_url, "GET", "/api/runs/no_such_run/verify", headers=auth)
    check(st == 404, f"verify missing run: {st}")

    st, wh = http_json(
        base_url,
        "POST",
        "/api/webhooks",
        body={"url": "https://hooks.example.com/neuroos", "events": ["run.completed"]},
        headers=auth,
    )
    check(st == 201 and wh.get("ok") is True, f"create webhook: {st} {wh}")
    wh_id = wh["webhook"]["webhook_id"]

    st, wh_list = http_json(base_url, "GET", "/api/webhooks", headers=auth)
    check(st == 200 and len(wh_list.get("webhooks", [])) >= 1, f"list webhooks: {st}")

    st, wh_test = http_json(base_url, "POST", "/api/webhooks/test", body={"webhook_id": wh_id}, headers=auth)
    check(st == 200 and wh_test.get("ok") is True, f"test webhook: {st}")

    st, wh_404 = http_json(base_url, "POST", "/api/webhooks/test", body={"webhook_id": "missing"}, headers=auth)
    check(st == 404, f"test missing webhook: {st}")

    st, sub = http_json(base_url, "GET", "/api/billing/subscription", headers=auth)
    check(st == 200 and sub.get("ok") is True, f"subscription: {st}")

    st, co = http_json(base_url, "POST", "/api/billing/checkout", body={"plan_id": "os_interop_pro", "email": "a@b.com"})
    check(st == 201 and co.get("ok") is True, f"checkout: {st}")

    wh_payload = json.dumps({"type": "checkout.session.completed"}).encode("utf-8")
    sig = hmac.new(b"whsec_dev_neuroos-interop", wh_payload, hashlib.sha256).hexdigest()
    st, bw_ok = http_json(
        base_url,
        "POST",
        "/api/billing/webhook",
        raw_bytes=wh_payload,
        headers={"X-Stripe-Signature": sig},
    )
    check(st == 200 and bw_ok.get("received") is True, f"billing webhook valid: {st} {bw_ok}")

    st, bw_bad = http_json(
        base_url,
        "POST",
        "/api/billing/webhook",
        raw_bytes=wh_payload,
        headers={"X-Stripe-Signature": "bad_sig"},
    )
    check(st == 400 and bw_bad.get("ok") is False, f"billing webhook bad sig: {st}")

    st, nf = http_json(base_url, "GET", "/api/unknown/route", headers=auth)
    check(st == 404 and nf.get("ok") is False, f"unknown route: {st}")

    # Adversarial payloads (must NEVER return 500; must return 400 or 413)
    adversarial_raw: List[Tuple[str, bytes, Dict[str, str] | None]] = [
        ("/api/interop/certify", b"{not valid json", auth),
        ("/api/interop/certify", b"[]", auth),
        ("/api/interop/certify", b'"just a string"', auth),
        ("/api/interop/certify", b"null", auth),
        ("/api/interop/certify", b"true", auth),
        ("/api/interop/certify", b"12345", auth),
        ("/api/auth/token", b"[]", None),
        ("/api/billing/checkout", b"null", None),
        ("/api/interop/certify", b'{"lsl_clock_jitter_ms": NaN}', auth),
        ("/api/interop/certify", b'{"lsl_clock_jitter_ms": Infinity}', auth),
        ("/api/interop/certify", b'{"hid_bridge_latency_ms": -Infinity}', auth),
        ("/api/interop/certify", b'{"lsl_clock_jitter_ms": true}', auth),
        ("/api/interop/certify", b'{"hid_bridge_latency_ms": false}', auth),
        ("/api/interop/certify", b'{"supported_os_targets": true}', auth),
        ("/api/interop/certify", b'{"lsl_clock_jitter_ms": -0.01}', auth),
        ("/api/interop/certify", b'{"hid_bridge_latency_ms": -5.0}', auth),
        ("/api/interop/certify", b'{"supported_os_targets": 0}', auth),
        ("/api/interop/certify", b'{"supported_os_targets": -3}', auth),
        ("/api/interop/certify", b'{"supported_os_targets": 21}', auth),
        ("/api/interop/certify", b'{"supported_os_targets": 4.5}', auth),
        ("/api/interop/certify", b'{"lsl_clock_jitter_ms": "abc"}', auth),
        ("/api/interop/certify", b'{"hid_bridge_latency_ms": null}', auth),
        ("/api/interop/certify", b'{"os_bridge_name": ""}', auth),
        ("/api/interop/certify", b'{"os_bridge_name": "   "}', auth),
        ("/api/interop/certify", b'{"os_bridge_name": 123}', auth),
        ("/api/interop/certify", json.dumps({"os_bridge_name": "A" * 121}).encode("utf-8"), auth),
        ("/api/interop/certify", json.dumps({"os_bridge_name": "Bridge\r\nX-Header: bad"}).encode("utf-8"), auth),
        ("/api/interop/certify", b'{"lsl_clock_jitter_ms": 999999}', auth),
        ("/api/interop/certify", b'{"hid_bridge_latency_ms": 999999}', auth),
        ("/api/interop/certify", b'{"ieee_p2731_compliant": "yes"}', auth),
        ("/api/interop/certify", b'{"raw_stream_sandbox_blocked": 1}', auth),
        ("/api/interop/certify", b'{"offline_fallback_verified": null}', auth),
    ]
    for path, payload, hdrs in adversarial_raw:
        st, resp = http_json(base_url, "POST", path, raw_bytes=payload, headers=hdrs)
        check(
            st == 400 and resp.get("ok") is False,
            f"Adversarial {path} {payload[:40]!r} expected 400, got {st} {resp}",
        )

    # Oversized body (> 1 MiB) -> 413
    oversized = b'{"os_bridge_name":"' + (b"x" * (1_048_576 + 128)) + b'"}'
    st, resp = http_json(base_url, "POST", "/api/interop/certify", raw_bytes=oversized, headers=auth)
    check(st == 413 and resp.get("ok") is False, f"Oversized expected 413, got {st}")

    # Purge tenant data
    st, purged = http_json(base_url, "DELETE", "/api/tenant/purge", headers=auth)
    check(st == 200 and purged.get("ok") is True, f"purge: {st} {purged}")

    return checks


# =============================================================================
# DIMENSION 2: Property-Based Fuzzing (75 deterministic seeded cases)
# =============================================================================
def run_property_fuzzing(base_url: str, n_cases: int = 75) -> Dict[str, int]:
    rng = random.Random(20260420)
    auth = get_auth_headers(base_url, "fuzz_tenant")
    stats = {"total": 0, "valid_pass": 0, "valid_hold": 0, "rejected_400": 0, "server_500": 0}

    for i in range(n_cases):
        stats["total"] += 1
        mode = i % 5
        if mode in (0, 1, 2):
            # Valid finite inputs across pass/boundary/hold regions
            if mode == 0:
                jitter = round(rng.uniform(0.0, 1.0), 4)
                latency = round(rng.uniform(0.0, 15.0), 4)
                ieee = True
                sandbox = True
                offline = True
            elif mode == 1:
                jitter = round(rng.uniform(0.0, 5.0), 4)
                latency = round(rng.uniform(0.0, 40.0), 4)
                ieee = rng.choice([True, True, False])
                sandbox = rng.choice([True, True, False])
                offline = rng.choice([True, True, False])
            else:
                jitter = rng.choice([0.0, 1.0, 1.0001, round(rng.uniform(1.01, 500.0), 3)])
                latency = rng.choice([0.0, 15.0, 15.001, round(rng.uniform(15.01, 5000.0), 3)])
                ieee = rng.choice([True, False])
                sandbox = rng.choice([True, False])
                offline = rng.choice([True, False])

            os_targets = rng.randint(1, 20)
            payload = {
                "os_bridge_name": f"Fuzz-Bridge-{i}",
                "lsl_clock_jitter_ms": jitter,
                "hid_bridge_latency_ms": latency,
                "supported_os_targets": os_targets,
                "ieee_p2731_compliant": ieee,
                "raw_stream_sandbox_blocked": sandbox,
                "offline_fallback_verified": offline,
            }
            st, resp = http_json(base_url, "POST", "/api/interop/certify", body=payload, headers=auth)
            if st >= 500:
                stats["server_500"] += 1
            assert st == 200, f"Fuzz valid case #{i} failed: {st} {resp}"
            expected_pass = (jitter <= 1.0) and (latency <= 15.0) and ieee and sandbox and offline
            actual_pass = resp.get("interop_certified")
            assert actual_pass is expected_pass, (
                f"Gate invariant mismatch case #{i}: payload={payload} expected={expected_pass} actual={actual_pass}"
            )
            checks_obj = resp["neural_os_interop"]["interop_checks"]
            assert math.isfinite(checks_obj["lsl_clock_jitter_ms"])
            assert math.isfinite(checks_obj["hid_bridge_latency_ms"])
            assert len(str(resp.get("receipt_sha256", ""))) == 64
            if actual_pass:
                stats["valid_pass"] += 1
            else:
                stats["valid_hold"] += 1
        else:
            # Adversarial / invalid inputs must fail closed with 400 and NEVER 500 or 200
            kind = rng.choice(["neg_jit", "neg_lat", "bool_jit", "nan_raw", "inf_raw", "bad_os", "bad_name", "non_dict"])
            if kind == "neg_jit":
                raw = json.dumps({"lsl_clock_jitter_ms": -rng.uniform(0.001, 100.0)}).encode("utf-8")
            elif kind == "neg_lat":
                raw = json.dumps({"hid_bridge_latency_ms": -rng.uniform(0.001, 100.0)}).encode("utf-8")
            elif kind == "bool_jit":
                raw = json.dumps({"lsl_clock_jitter_ms": rng.choice([True, False])}).encode("utf-8")
            elif kind == "nan_raw":
                raw = b'{"lsl_clock_jitter_ms": NaN, "hid_bridge_latency_ms": 5.0}'
            elif kind == "inf_raw":
                raw = rng.choice([b'{"hid_bridge_latency_ms": Infinity}', b'{"lsl_clock_jitter_ms": -Infinity}'])
            elif kind == "bad_os":
                raw = json.dumps({"supported_os_targets": rng.choice([0, -2, 25, 3.5, True, "4"])}).encode("utf-8")
            elif kind == "bad_name":
                raw = json.dumps({"os_bridge_name": rng.choice(["", "   ", 42, "A" * 150, "X\nY"])}).encode("utf-8")
            else:
                raw = rng.choice([b"[]", b"null", b'"str"', b"false"])

            st, resp = http_json(base_url, "POST", "/api/interop/certify", raw_bytes=raw, headers=auth)
            if st >= 500:
                stats["server_500"] += 1
            assert st == 400 and resp.get("ok") is False, f"Fuzz invalid case #{i} ({kind}) expected 400, got {st} {resp}"
            stats["rejected_400"] += 1

    assert stats["server_500"] == 0, f"Property fuzzing triggered {stats['server_500']} HTTP 500s"
    return stats


# =============================================================================
# DIMENSION 3: Mutation Testing (6 targeted mutants, 100.0% kill target)
# =============================================================================
def run_mutation_tests(mod) -> Tuple[int, int, List[str]]:
    def oracle() -> None:
        # 1. Valid pass
        st, d = mod.evaluate_interop_payload(
            {"os_bridge_name": "Safe", "lsl_clock_jitter_ms": 0.5, "hid_bridge_latency_ms": 10.0, "supported_os_targets": 4}
        )
        assert st == 200 and d["interop_certified"] is True
        # 2. Jitter slightly over 1.0 must HOLD
        st, d = mod.evaluate_interop_payload({"lsl_clock_jitter_ms": 1.2, "hid_bridge_latency_ms": 8.0})
        assert st == 200 and d["interop_certified"] is False
        # 3. Latency slightly over 15.0 must HOLD
        st, d = mod.evaluate_interop_payload({"lsl_clock_jitter_ms": 0.3, "hid_bridge_latency_ms": 18.0})
        assert st == 200 and d["interop_certified"] is False
        # 4. NaN must be rejected (400)
        st, d = mod.evaluate_interop_payload({"lsl_clock_jitter_ms": float("nan"), "hid_bridge_latency_ms": 8.0})
        assert st == 400 and d.get("ok") is False
        # 5. Bool must be rejected (400)
        st, d = mod.evaluate_interop_payload({"lsl_clock_jitter_ms": True, "hid_bridge_latency_ms": 8.0})
        assert st == 400 and d.get("ok") is False
        # 6. Negative must be rejected (400)
        st, d = mod.evaluate_interop_payload({"lsl_clock_jitter_ms": -1.0, "hid_bridge_latency_ms": 8.0})
        assert st == 400 and d.get("ok") is False

    # Baseline must pass
    oracle()

    orig_audit = mod.audit_neural_os_interop
    orig_float = mod._parse_finite_nonneg_float

    mutants = [
        (
            "M1_JITTER_THRESHOLD_RELAXED",
            lambda: setattr(
                mod,
                "audit_neural_os_interop",
                lambda **kw: orig_audit(**{**kw, "lsl_clock_jitter_ms": min(kw["lsl_clock_jitter_ms"], 0.9) if kw["lsl_clock_jitter_ms"] <= 2.0 else kw["lsl_clock_jitter_ms"]}),
            ),
        ),
        (
            "M2_LATENCY_THRESHOLD_RELAXED",
            lambda: setattr(
                mod,
                "audit_neural_os_interop",
                lambda **kw: orig_audit(**{**kw, "hid_bridge_latency_ms": min(kw["hid_bridge_latency_ms"], 14.0) if kw["hid_bridge_latency_ms"] <= 25.0 else kw["hid_bridge_latency_ms"]}),
            ),
        ),
        (
            "M3_GATE_ALWAYS_PASS",
            lambda: setattr(
                mod,
                "audit_neural_os_interop",
                lambda **kw: {**orig_audit(**kw), "passed": True, "verdict": "NEURAL_OS_INTEROP_PASS"},
            ),
        ),
        (
            "M4_NAN_FAIL_OPEN",
            lambda: setattr(
                mod,
                "_parse_finite_nonneg_float",
                lambda body, key, default, max_val: float(body.get(key, default))
                if isinstance(body.get(key, default), float) and math.isnan(body.get(key, default))
                else orig_float(body, key, default, max_val),
            ),
        ),
        (
            "M5_BOOL_COERCION",
            lambda: setattr(
                mod,
                "_parse_finite_nonneg_float",
                lambda body, key, default, max_val: float(body[key])
                if isinstance(body.get(key), bool)
                else orig_float(body, key, default, max_val),
            ),
        ),
        (
            "M6_NEGATIVE_FAIL_OPEN",
            lambda: setattr(
                mod,
                "_parse_finite_nonneg_float",
                lambda body, key, default, max_val: float(body[key])
                if isinstance(body.get(key), (int, float)) and not isinstance(body.get(key), bool) and body[key] < 0
                else orig_float(body, key, default, max_val),
            ),
        ),
    ]

    killed = 0
    details: List[str] = []
    for name, apply_mutant in mutants:
        try:
            apply_mutant()
            try:
                oracle()
                details.append(f"SURVIVED: {name}")
            except AssertionError:
                killed += 1
                details.append(f"KILLED: {name}")
        finally:
            mod.audit_neural_os_interop = orig_audit
            mod._parse_finite_nonneg_float = orig_float

    assert killed == len(mutants), f"Mutation kill score < 100%: {killed}/{len(mutants)} ({details})"
    return killed, len(mutants), details


# =============================================================================
# DIMENSION 4: Load & Concurrency Testing (60 concurrent requests, 20 workers)
# =============================================================================
def run_load_test(base_url: str, total_requests: int = 60, max_workers: int = 20) -> Dict[str, float]:
    auth = get_auth_headers(base_url, "load_tenant")

    def worker(idx: int) -> Tuple[int, float]:
        t0 = time.perf_counter()
        st, data = http_json(
            base_url,
            "POST",
            "/api/interop/certify",
            body={
                "os_bridge_name": f"Load-Bridge-{idx}",
                "lsl_clock_jitter_ms": 0.35 if idx % 2 == 0 else 1.5,
                "hid_bridge_latency_ms": 8.2 if idx % 2 == 0 else 20.0,
                "supported_os_targets": 4,
            },
            headers=auth,
        )
        dt_ms = (time.perf_counter() - t0) * 1000.0
        assert st == 200 and data.get("ok") is True, f"Load req {idx} failed: {st} {data}"
        return st, dt_ms

    t_start = time.perf_counter()
    latencies: List[float] = []
    errors = 0
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(worker, i) for i in range(total_requests)]
        for fut in as_completed(futs):
            try:
                _, dt_ms = fut.result()
                latencies.append(dt_ms)
            except Exception:
                errors += 1
    total_s = time.perf_counter() - t_start
    latencies.sort()
    p50 = statistics.median(latencies) if latencies else 0.0
    p95_idx = min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)
    p95 = latencies[p95_idx] if latencies else 0.0
    rps = total_requests / total_s if total_s > 0 else 0.0
    assert errors == 0, f"Load test error rate non-zero: {errors}/{total_requests}"
    return {
        "requests": total_requests,
        "errors": errors,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "rps": round(rps, 2),
    }


# =============================================================================
# DIMENSIONS 5 & 6: Playwright E2E + UX/HCI & Accessibility Audit
# =============================================================================
def run_frontend_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    # Static House Design Style & zero meta-copy checks on index.html
    html_text = INDEX_PATH.read_text(encoding="utf-8")
    for token in ("#f4ede1", "#fbf8f2", "#2a1f19", "#211a16", "#9b4019"):
        assert token in html_text, f"Missing House Design Style token {token} in index.html"
    lower_html = html_text.lower()
    for banned in ("in plain english", "zero background", "no jargon", "no cliches"):
        assert banned not in lower_html, f"Found banned self-referential meta-copy: {banned!r}"

    summary: Dict[str, Any] = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for label, viewport in (("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})):
                context = browser.new_context(viewport=viewport, accept_downloads=True)
                page = context.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url, wait_until="networkidle")

                # Stub window.print so clicking print button can be verified without blocking
                page.evaluate("() => { window.__printCalled = 0; window.print = () => { window.__printCalled += 1; }; }")

                # 1. Zero horizontal overflow
                overflow = page.evaluate(
                    "() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})"
                )
                assert overflow["sw"] <= overflow["iw"] + 2, f"{label} horizontal overflow: {overflow}"

                # 2. Landmarks & heading hierarchy
                hci = page.evaluate(
                    """() => {
                        const mains = document.querySelectorAll('main').length;
                        const hs = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6'))
                            .map(el => Number(el.tagName.slice(1)));
                        const h1Count = hs.filter(x => x === 1).length;
                        let skipped = false;
                        for (let i = 1; i < hs.length; i++) {
                            if (hs[i] > hs[i - 1] + 1) skipped = true;
                        }
                        const svgs = Array.from(document.querySelectorAll('svg'));
                        const unlabeledSvgs = svgs.filter(s => !s.getAttribute('aria-label') && !s.getAttribute('aria-labelledby')).length;
                        const btnIds = ['run', 'ex-pass', 'ex-fail', 'theme-toggle', 'print-btn'];
                        const minTap = Math.min(...btnIds.map(id => {
                            const el = document.getElementById(id);
                            return el ? el.getBoundingClientRect().height : 0;
                        }));
                        return {mains, h1Count, skipped, svgCount: svgs.length, unlabeledSvgs, minTap};
                    }"""
                )
                assert hci["mains"] == 1, f"{label} expected 1 <main>, got {hci['mains']}"
                assert hci["h1Count"] == 1, f"{label} expected 1 <h1>, got {hci['h1Count']}"
                assert not hci["skipped"], f"{label} skipped heading level detected"
                assert hci["svgCount"] >= 3 and hci["unlabeledSvgs"] == 0, f"{label} SVG aria check failed: {hci}"
                assert hci["minTap"] >= 36, f"{label} tap target < 36px: {hci['minTap']}"

                # 3. Keyboard Tab focusability
                page.keyboard.press("Tab")
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT"), f"{label} keyboard focus failed: {focused_tag}"

                # 4. Theme toggle
                page.click("#theme-toggle")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "dark"
                assert page.get_attribute("#theme-toggle", "aria-pressed") == "true"
                page.click("#theme-toggle")
                assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == "light"

                # 5. Print control
                page.click("#print-btn")
                assert page.evaluate("() => window.__printCalled") == 1

                # 6. Slider interaction updates input + ruler preview
                page.locator("#lat-r").fill("20")
                page.locator("#lat-r").dispatch_event("input")
                assert "Over" in page.locator("#lat-say").inner_text()

                # 7. Failing preset -> Run check -> HOLD verdict
                page.click("#ex-fail")
                assert page.input_value("#br") == "Slow-Test-Bridge"
                page.click("#run")
                page.wait_for_selector(".verdict.hold", timeout=8000)
                assert "Over our working limits" in page.locator("#result").inner_text()
                assert page.locator("#runs-n").inner_text().strip() == "1"

                # 8. Passing preset -> stale banner -> Run check -> PASS verdict + JSON download
                page.click("#ex-pass")
                assert page.locator("#stale").is_visible()
                page.click("#run")
                page.wait_for_selector(".verdict.partly", timeout=8000)
                assert "Pass on timing; safety not checked" in page.locator("#result").inner_text()
                assert page.locator("#runs-n").inner_text().strip() == "2"

                with page.expect_download() as dl_info:
                    page.click("#download-json")
                dl = dl_info.value
                assert dl.suggested_filename.endswith(".json")

                # 9. Re-check overflow after result rendered (especially on mobile)
                overflow_after = page.evaluate(
                    "() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})"
                )
                assert overflow_after["sw"] <= overflow_after["iw"] + 2, f"{label} overflow after render: {overflow_after}"

                # 10. Client-side validation error workflow
                page.fill("#br", "")
                page.fill("#jit", "-5")
                page.click("#run")
                assert page.get_attribute("#br", "aria-invalid") == "true"
                assert page.get_attribute("#jit", "aria-invalid") == "true"
                assert "Some fields need fixing first" in page.locator("#result").inner_text()

                assert len(console_errors) == 0, f"{label} console errors: {console_errors}"
                assert len(page_errors) == 0, f"{label} page errors: {page_errors}"

                summary[label] = {
                    "overflow_px": max(0, overflow_after["sw"] - overflow_after["iw"]),
                    "min_tap_px": round(hci["minTap"], 1),
                    "svg_count": hci["svgCount"],
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                }
                context.close()
        finally:
            browser.close()
    return summary


def main() -> int:
    mod = _load_server_module()
    print("=== NeuroOS Universal Interop Hub (neuroos-interop) 6-Dimension QA Suite ===")
    with EphemeralServer(mod) as env:
        # 1. Backend API & Contract Tests
        contract_checks = run_backend_contract_tests(env.base_url, env.srv)
        print(f"[PASS] 1. Backend API & Contract Tests: {contract_checks} assertions passed (0 HTTP 500s)")

        # 2. Property-Based Fuzzing
        fuzz_stats = run_property_fuzzing(env.base_url, n_cases=75)
        print(
            f"[PASS] 2. Property-Based Fuzzing: {fuzz_stats['total']} cases "
            f"(pass={fuzz_stats['valid_pass']}, hold={fuzz_stats['valid_hold']}, "
            f"rejected_400={fuzz_stats['rejected_400']}, server_500={fuzz_stats['server_500']})"
        )

        # 3. Mutation Testing
        killed, total_m, m_details = run_mutation_tests(mod)
        pct = (killed / total_m) * 100.0
        print(f"[PASS] 3. Mutation Testing: {killed}/{total_m} killed ({pct:.1f}%) — {', '.join(m_details)}")

        # 4. Load & Concurrency Testing
        load = run_load_test(env.base_url, total_requests=60, max_workers=20)
        print(
            f"[PASS] 4. Load & Concurrency: {load['requests']} reqs, errors={load['errors']} (0.0%), "
            f"p50={load['p50_ms']}ms, p95={load['p95_ms']}ms, throughput={load['rps']} req/s"
        )

        # 5 & 6. Frontend E2E + UX/HCI & Accessibility
        ui = run_frontend_e2e_and_hci(env.base_url)
        print(
            f"[PASS] 5&6. Playwright E2E + UX/HCI: desktop={ui['desktop']} mobile={ui['mobile']}"
        )

    print("=== ALL 6 QA DIMENSIONS PASSED (100%) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
