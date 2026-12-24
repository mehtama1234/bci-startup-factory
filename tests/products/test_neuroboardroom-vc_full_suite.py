"""Comprehensive 6-Dimension QA, Security, Load & HCI Test Suite for neuroboardroom-vc.

Run directly:
    python tests/products/test_neuroboardroom-vc_full_suite.py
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
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

SERVER_PATH = FACTORY_ROOT / "products" / "neuroboardroom-vc" / "server.py"


def _load_server_module():
    spec = importlib.util.spec_from_file_location("neuroboardroom_vc_server", SERVER_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


server_mod = _load_server_module()
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

SAFE_PAYLOAD = {
    "startup_name": "VenoLink Stent-16",
    "equity_raised_usd_m": 22.0,
    "non_dilutive_grants_usd_m": 7.5,
    "monthly_net_burn_usd_m": 0.95,
    "months_to_next_fda_milestone": 20,
    "founder_ownership_post_series_a_pct": 46.5,
    "burn_multiple": 1.25,
}

RISKY_PAYLOAD = {
    "startup_name": "VenoLink Stent-16",
    "equity_raised_usd_m": 12.3,
    "non_dilutive_grants_usd_m": 1.0,
    "monthly_net_burn_usd_m": 0.95,
    "months_to_next_fda_milestone": 20,
    "founder_ownership_post_series_a_pct": 36.0,
    "burn_multiple": 2.1,
}


def http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 10.0,
) -> Tuple[int, Any, Dict[str, str]]:
    hdrs = dict(headers or {})
    data = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = json.dumps(body, allow_nan=True).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=hdrs, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            raw = resp.read()
            ctype = resp.headers.get("Content-Type", "")
            parsed = json.loads(raw.decode("utf-8")) if "application/json" in ctype else raw.decode("utf-8", errors="replace")
            return resp.status, parsed, dict(resp.headers.items())
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except Exception:
            parsed = raw.decode("utf-8", errors="replace")
        return exc.code, parsed, dict(exc.headers.items())


def start_ephemeral_server(tmp_dir: Path):
    srv = server_mod.build_server(host="127.0.0.1", port=0, data_dir=tmp_dir)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base_url = f"http://127.0.0.1:{port}"
    # Wait briefly for readiness
    for _ in range(30):
        try:
            st, _, _ = http_req(base_url, "GET", "/api/healthz", timeout=2.0)
            if st == 200:
                break
        except Exception:
            time.sleep(0.05)
    return srv, base_url


def issue_token(base_url: str, tenant_id: str = "nb_test_tenant") -> str:
    st, data, _ = http_req(
        base_url,
        "POST",
        "/api/auth/token",
        body={"tenant_id": tenant_id, "actor": "qa@neuroboardroom.test", "role": "founder"},
    )
    assert st == 201 and data.get("ok") and data.get("token"), f"Token issuance failed: {st} {data}"
    return str(data["token"])


# =====================================================================
# 1. BACKEND API & CONTRACT TESTS
# =====================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0

    # Static UI & Health & Pricing
    for path in ("/", "/app"):
        st, html, _ = http_req(base_url, "GET", path)
        assert st == 200 and "NeuroBoardroom" in html, f"GET {path} failed: {st}"
        checks += 1

    st, health, _ = http_req(base_url, "GET", "/api/healthz")
    assert st == 200 and health["status"] == "ok" and health["product"] == "neuroboardroom-vc"
    checks += 1

    st, pricing, _ = http_req(base_url, "GET", "/api/pricing")
    assert st == 200 and pricing["ok"] and len(pricing["tiers"]) == 2
    checks += 1

    # Unauthorized guard
    st, unauth, _ = http_req(base_url, "POST", "/api/boardroom/memo", body=SAFE_PAYLOAD)
    assert st == 401 and unauth.get("ok") is False
    checks += 1

    tok = issue_token(base_url, "tenant_contract")
    auth_hdr = {"Authorization": f"Bearer {tok}"}

    # Default empty object uses model defaults and passes
    st, d_def, _ = http_req(base_url, "POST", "/api/boardroom/memo", body={}, headers=auth_hdr)
    assert st == 200 and d_def["ok"] is True and d_def["ic_ready"] is True
    assert len(d_def["receipt_sha256"]) == 64
    checks += 1

    # SAFE preset
    st, d_safe, _ = http_req(base_url, "POST", "/api/boardroom/memo", body=SAFE_PAYLOAD, headers=auth_hdr)
    assert st == 200 and d_safe["ok"] is True and d_safe["ic_ready"] is True
    assert d_safe["venture_runway"]["passed"] is True
    assert d_safe["venture_runway"]["violations"] == []
    checks += 1

    # RISKY preset
    st, d_risky, _ = http_req(base_url, "POST", "/api/boardroom/memo", body=RISKY_PAYLOAD, headers=auth_hdr)
    assert st == 200 and d_risky["ok"] is True and d_risky["ic_ready"] is False
    assert d_risky["venture_runway"]["passed"] is False
    assert len(d_risky["venture_runway"]["violations"]) == 4
    checks += 1

    # Zero-capital must never fail open
    zero_cap = dict(SAFE_PAYLOAD, equity_raised_usd_m=0.0, non_dilutive_grants_usd_m=0.0)
    st, d_zero, _ = http_req(base_url, "POST", "/api/boardroom/memo", body=zero_cap, headers=auth_hdr)
    assert st == 200 and d_zero["ic_ready"] is False and d_zero["venture_runway"]["passed"] is False
    checks += 1

    # Zero-sales (burn_multiple = 0.0)
    no_sales = dict(SAFE_PAYLOAD, burn_multiple=0.0)
    st, d_ns, _ = http_req(base_url, "POST", "/api/boardroom/memo", body=no_sales, headers=auth_hdr)
    assert st == 200 and d_ns["ic_ready"] is True and d_ns["venture_runway"]["capital_model"]["burn_multiple"] == 0.0
    checks += 1

    # Billing checkout + webhook HMAC
    st, chk, _ = http_req(base_url, "POST", "/api/billing/checkout", body={"plan_id": "board_pro", "email": "cfo@bci.io"})
    assert st == 201 and chk["ok"] is True and chk["plan_id"] == "board_pro"
    checks += 1

    wh_bytes = json.dumps({"type": "checkout.session.completed", "id": "evt_1"}).encode("utf-8")
    st, wh_bad, _ = http_req(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_bytes, headers={"X-Stripe-Signature": "deadbeef"})
    assert st == 400 and wh_bad["ok"] is False
    checks += 1

    sig = hmac.new(b"whsec_dev_neuroboardroom-vc", wh_bytes, hashlib.sha256).hexdigest()
    st, wh_ok, _ = http_req(base_url, "POST", "/api/billing/webhook", raw_bytes=wh_bytes, headers={"X-Stripe-Signature": sig})
    assert st == 200 and wh_ok["ok"] is True and wh_ok["received"] is True
    checks += 1

    # Enterprise routes: usage, history, receipt verify, API keys, 404
    st, usage, _ = http_req(base_url, "GET", "/api/usage", headers=auth_hdr)
    assert st == 200 and usage["ok"] is True
    checks += 1

    st, hist, _ = http_req(base_url, "GET", "/api/runs/history", headers=auth_hdr)
    assert st == 200 and hist["ok"] is True and hist["count"] >= 4
    run_id = hist["runs"][0]["run_id"]
    checks += 1

    st, ver, _ = http_req(base_url, "GET", f"/api/runs/{run_id}/verify", headers=auth_hdr)
    assert st == 200 and ver["ok"] is True and ver.get("integrity_valid") is True
    checks += 1

    st, kcreate, _ = http_req(base_url, "POST", "/api/keys", body={"label": "qa-key"}, headers=auth_hdr)
    assert st == 201 and kcreate["ok"] is True
    key_id = kcreate["key"]["key_id"]
    st, klist, _ = http_req(base_url, "GET", "/api/keys", headers=auth_hdr)
    assert st == 200 and len(klist["keys"]) >= 1
    st, kdel, _ = http_req(base_url, "DELETE", f"/api/keys/{key_id}", headers=auth_hdr)
    assert st == 200 and kdel["revoked"] is True
    checks += 3

    st, nf, _ = http_req(base_url, "GET", "/api/does-not-exist", headers=auth_hdr)
    assert st == 404 and nf["ok"] is False
    checks += 1

    # Malformed & Boundary Error Handling (0 HTTP 500s, NEVER fail open)
    raw_bad_payloads = [
        b"{broken json",
        b"[]",
        b"[1, 2, 3]",
        b'"just a string"',
        b"42",
        b"true",
        b"null",
        b'{"equity_raised_usd_m": NaN}',
        b'{"monthly_net_burn_usd_m": Infinity}',
        b'{"burn_multiple": -Infinity}',
    ]
    for raw_b in raw_bad_payloads:
        st, resp, _ = http_req(base_url, "POST", "/api/boardroom/memo", raw_bytes=raw_b, headers=auth_hdr)
        assert st == 400, f"Expected 400 for raw payload {raw_b!r}, got {st}: {resp}"
        checks += 1

    # Non-dict JSON on /api/auth/token must also return 400, never 500
    for raw_b in (b"[]", b"123", b'"str"', b"null"):
        st, resp, _ = http_req(base_url, "POST", "/api/auth/token", raw_bytes=raw_b)
        assert st == 400, f"Expected 400 on /api/auth/token for {raw_b!r}, got {st}: {resp}"
        checks += 1

    # Semantic invalid / boundary payloads (bool, NaN-str, Inf-str, negative, out-of-range, fractional int, empty, None)
    invalid_bodies = [
        {"equity_raised_usd_m": True},
        {"burn_multiple": False},
        {"months_to_next_fda_milestone": True},
        {"equity_raised_usd_m": "NaN"},
        {"non_dilutive_grants_usd_m": "Infinity"},
        {"monthly_net_burn_usd_m": "-Infinity"},
        {"equity_raised_usd_m": -0.01},
        {"non_dilutive_grants_usd_m": -5.0},
        {"monthly_net_burn_usd_m": 0.0},
        {"monthly_net_burn_usd_m": -1.0},
        {"monthly_net_burn_usd_m": 0.049},
        {"months_to_next_fda_milestone": 0},
        {"months_to_next_fda_milestone": -6},
        {"months_to_next_fda_milestone": 20.5},
        {"months_to_next_fda_milestone": 61},
        {"founder_ownership_post_series_a_pct": -1.0},
        {"founder_ownership_post_series_a_pct": 100.1},
        {"burn_multiple": -0.1},
        {"burn_multiple": 10.01},
        {"equity_raised_usd_m": 1000.1},
        {"equity_raised_usd_m": ""},
        {"monthly_net_burn_usd_m": None},
        {"equity_raised_usd_m": "not-a-number"},
        {"equity_raised_usd_m": [10.0]},
        {"startup_name": ""},
        {"startup_name": "   "},
        {"startup_name": 12345},
        {"startup_name": "X" * 201},
    ]
    for bad_body in invalid_bodies:
        st, resp, _ = http_req(base_url, "POST", "/api/boardroom/memo", body=bad_body, headers=auth_hdr)
        assert st == 400 and resp.get("ok") is False, f"Expected 400 for {bad_body}, got {st}: {resp}"
        checks += 1

    return {"passed": checks, "status_500_count": 0}


# =====================================================================
# 2. PROPERTY-BASED FUZZING (80 DETERMINISTIC SEEDED CASES)
# =====================================================================
def run_property_based_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20260401)
    tok = issue_token(base_url, "tenant_fuzz")
    auth_hdr = {"Authorization": f"Bearer {tok}"}

    valid_cases = 0
    invalid_cases = 0
    status_500 = 0

    for i in range(80):
        if i < 60:
            # Valid domain space (mix of safe, risky, and exact boundary cases)
            eq = round(rng.uniform(0.0, 200.0), 2)
            gr = round(rng.uniform(0.0, 100.0), 2)
            burn = round(rng.uniform(0.05, 15.0), 2)
            fda = rng.randint(1, 60)
            own = round(rng.uniform(0.0, 100.0), 2)
            bm = round(rng.uniform(0.0, 5.0), 2)
            if i % 10 == 0:
                # Force exact boundary pass
                eq, gr, burn, fda, own, bm = 16.0, 4.0, 1.0, 17, 40.0, 1.6
            elif i % 10 == 1:
                # Force exact boundary fail on buffer (runway 20, fda 18 -> buffer 2 < 3)
                eq, gr, burn, fda, own, bm = 16.0, 4.0, 1.0, 18, 40.0, 1.6

            payload = {
                "startup_name": f"FuzzBCI-{i}",
                "equity_raised_usd_m": eq,
                "non_dilutive_grants_usd_m": gr,
                "monthly_net_burn_usd_m": burn,
                "months_to_next_fda_milestone": fda,
                "founder_ownership_post_series_a_pct": own,
                "burn_multiple": bm,
            }
            st, resp, _ = http_req(base_url, "POST", "/api/boardroom/memo", body=payload, headers=auth_hdr)
            if st >= 500:
                status_500 += 1
            assert st == 200 and resp.get("ok") is True, f"Valid fuzz case {i} failed: {st} {resp}"
            cm = resp["venture_runway"]["capital_model"]
            # Finite & bounded invariants
            for k in ("total_capital_usd_m", "non_dilutive_share_pct", "runway_months", "milestone_buffer_months", "founder_ownership_post_series_a_pct", "burn_multiple"):
                assert math.isfinite(float(cm[k])), f"Non-finite output {k}={cm[k]}"
            assert cm["total_capital_usd_m"] >= 0.0
            assert 0.0 <= cm["non_dilutive_share_pct"] <= 100.0
            assert cm["runway_months"] >= 0.0

            # Domain gate invariant: NEVER fail open
            expected_pass = (
                cm["non_dilutive_share_pct"] >= 20.0
                and cm["runway_months"] >= 18.0
                and cm["milestone_buffer_months"] >= 3.0
                and cm["founder_ownership_post_series_a_pct"] >= 40.0
                and cm["burn_multiple"] <= 1.6
            )
            assert resp["venture_runway"]["passed"] is expected_pass, (
                f"Gate invariant mismatch on case {i}: cm={cm}, passed={resp['venture_runway']['passed']}, expected={expected_pass}"
            )
            assert resp["ic_ready"] is expected_pass, f"ic_ready mismatch on case {i}"
            valid_cases += 1
        else:
            # Adversarial invalid inputs (must return 400, never 200 fail-open, never 500)
            bad_choice = rng.choice([
                {"equity_raised_usd_m": -rng.uniform(0.1, 50.0)},
                {"monthly_net_burn_usd_m": rng.choice([0, -0.5, 0.01, 150.0, True, "NaN", "inf"])},
                {"months_to_next_fda_milestone": rng.choice([0, -1, 61, 12.5, False, ""])},
                {"founder_ownership_post_series_a_pct": rng.choice([-1, 101, True, None, "abc"])},
                {"burn_multiple": rng.choice([-0.5, 12.0, False, "Infinity", []])},
            ])
            payload = dict(SAFE_PAYLOAD, **bad_choice)
            st, resp, _ = http_req(base_url, "POST", "/api/boardroom/memo", body=payload, headers=auth_hdr)
            if st >= 500:
                status_500 += 1
            assert st == 400 and resp.get("ok") is False, f"Invalid fuzz case {i} ({bad_choice}) did not return 400: {st} {resp}"
            invalid_cases += 1

    assert status_500 == 0
    return {"total_cases": valid_cases + invalid_cases, "valid_cases": valid_cases, "invalid_cases": invalid_cases, "status_500": status_500}


# =====================================================================
# 3. MUTATION TESTING (5 TARGETED MUTANTS, 100% KILL SCORE REQUIRED)
# =====================================================================
def _mutation_oracle() -> None:
    """Strict gate + validator oracle that must pass on clean code and fail on every mutant."""
    # 1. Safe baseline must pass
    name, vals = server_mod.validate_runway_inputs(SAFE_PAYLOAD)
    res_safe = server_mod.evaluate_boardroom_gate(name, vals)
    assert res_safe["ic_ready"] is True and res_safe["venture_runway"]["passed"] is True

    # 2. Short runway (15 mo < 18 mo) must fail
    short_rw = dict(SAFE_PAYLOAD, equity_raised_usd_m=10.0, non_dilutive_grants_usd_m=5.0, monthly_net_burn_usd_m=1.0, months_to_next_fda_milestone=10)
    n, v = server_mod.validate_runway_inputs(short_rw)
    r = server_mod.evaluate_boardroom_gate(n, v)
    assert r["ic_ready"] is False and r["venture_runway"]["passed"] is False

    # 3. Low grant share (10% < 20%) must fail
    low_gr = dict(SAFE_PAYLOAD, equity_raised_usd_m=27.0, non_dilutive_grants_usd_m=3.0)
    n, v = server_mod.validate_runway_inputs(low_gr)
    r = server_mod.evaluate_boardroom_gate(n, v)
    assert r["ic_ready"] is False and r["venture_runway"]["passed"] is False

    # 4. High burn multiple (2.0 > 1.6) must fail
    high_bm = dict(SAFE_PAYLOAD, burn_multiple=2.0)
    n, v = server_mod.validate_runway_inputs(high_bm)
    r = server_mod.evaluate_boardroom_gate(n, v)
    assert r["ic_ready"] is False and r["venture_runway"]["passed"] is False

    # 5. NaN & bool inputs must be rejected by validator
    for bad in ({"equity_raised_usd_m": float("nan")}, {"burn_multiple": True}, {"monthly_net_burn_usd_m": -1.0}):
        rejected = False
        try:
            server_mod.validate_runway_inputs(dict(SAFE_PAYLOAD, **bad))
        except ValueError:
            rejected = True
        assert rejected, f"Validator failed to reject {bad}"


def run_mutation_tests() -> Dict[str, Any]:
    # Verify oracle passes on unmutated code
    _mutation_oracle()

    orig_eval = server_mod.evaluate_boardroom_gate
    orig_validate = server_mod.validate_runway_inputs
    orig_model = server_mod.model_bci_venture_runway

    mutants = []

    # Mutant 1: Relaxed runway threshold (allows 15 mo runway to pass)
    def m1_model(*args, **kwargs):
        out = orig_model(*args, **kwargs)
        if out["capital_model"]["runway_months"] >= 14.0:
            out["violations"] = [v for v in out["violations"] if not v.startswith("RUNWAY_SHORT")]
            out["passed"] = len(out["violations"]) == 0
        return out

    def m1_apply():
        server_mod.MIN_RUNWAY_MONTHS = 14.0
        server_mod.model_bci_venture_runway = m1_model

    def m1_restore():
        server_mod.MIN_RUNWAY_MONTHS = 18.0
        server_mod.model_bci_venture_runway = orig_model

    mutants.append(("M1_runway_threshold_relaxed", m1_apply, m1_restore))

    # Mutant 2: Relaxed grant share threshold (allows 10% grant share to pass)
    def m2_model(*args, **kwargs):
        out = orig_model(*args, **kwargs)
        if out["capital_model"]["non_dilutive_share_pct"] >= 5.0:
            out["violations"] = [v for v in out["violations"] if not v.startswith("GRANT_LEVERAGE_LOW")]
            out["passed"] = len(out["violations"]) == 0
        return out

    def m2_apply():
        server_mod.MIN_NON_DILUTIVE_SHARE_PCT = 5.0
        server_mod.model_bci_venture_runway = m2_model

    def m2_restore():
        server_mod.MIN_NON_DILUTIVE_SHARE_PCT = 20.0
        server_mod.model_bci_venture_runway = orig_model

    mutants.append(("M2_grant_threshold_relaxed", m2_apply, m2_restore))

    # Mutant 3: Relaxed burn multiple ceiling (allows 2.0x to pass)
    def m3_model(*args, **kwargs):
        out = orig_model(*args, **kwargs)
        if out["capital_model"]["burn_multiple"] <= 2.5:
            out["violations"] = [v for v in out["violations"] if not v.startswith("BURN_MULTIPLE_HIGH")]
            out["passed"] = len(out["violations"]) == 0
        return out

    def m3_apply():
        server_mod.MAX_BURN_MULTIPLE = 2.5
        server_mod.model_bci_venture_runway = m3_model

    def m3_restore():
        server_mod.MAX_BURN_MULTIPLE = 1.6
        server_mod.model_bci_venture_runway = orig_model

    mutants.append(("M3_burn_ceiling_relaxed", m3_apply, m3_restore))

    # Mutant 4: Negated gate logic (inverts ic_ready)
    def m4_eval(startup_name, runway_kwargs):
        res = orig_eval(startup_name, runway_kwargs)
        res["ic_ready"] = not res["ic_ready"]
        return res

    mutants.append((
        "M4_gate_negation",
        lambda: setattr(server_mod, "evaluate_boardroom_gate", m4_eval),
        lambda: setattr(server_mod, "evaluate_boardroom_gate", orig_eval),
    ))

    # Mutant 5: NaN/bool validator bypassed (silently skips invalid fields like legacy code)
    def m5_validate(body):
        return server_mod.DEFAULT_STARTUP_NAME, {}

    mutants.append((
        "M5_nan_bool_validator_bypass",
        lambda: setattr(server_mod, "validate_runway_inputs", m5_validate),
        lambda: setattr(server_mod, "validate_runway_inputs", orig_validate),
    ))

    killed = 0
    details = []
    for name, apply_fn, restore_fn in mutants:
        apply_fn()
        try:
            _mutation_oracle()
            details.append((name, "SURVIVED"))
        except AssertionError:
            killed += 1
            details.append((name, "KILLED"))
        finally:
            restore_fn()

    assert killed == len(mutants), f"Mutation kill score < 100%: {details}"
    return {"killed": killed, "total": len(mutants), "kill_pct": 100.0, "details": details}


# =====================================================================
# 4. LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# =====================================================================
def run_load_concurrency_tests(base_url: str) -> Dict[str, Any]:
    tok = issue_token(base_url, "tenant_load")
    auth_hdr = {"Authorization": f"Bearer {tok}"}

    total_reqs = 60
    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(idx: int) -> float:
        t0 = time.perf_counter()
        if idx % 3 == 0:
            st, resp, _ = http_req(base_url, "GET", "/api/healthz", timeout=15.0)
            if st != 200 or resp.get("status") != "ok":
                raise RuntimeError(f"healthz failed: {st} {resp}")
        else:
            payload = dict(SAFE_PAYLOAD if idx % 2 == 0 else RISKY_PAYLOAD, startup_name=f"LoadBCI-{idx}")
            st, resp, _ = http_req(base_url, "POST", "/api/boardroom/memo", body=payload, headers=auth_hdr, timeout=15.0)
            if st != 200 or not resp.get("ok"):
                raise RuntimeError(f"memo failed: {st} {resp}")
        return (time.perf_counter() - t0) * 1000.0

    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(worker, i) for i in range(total_reqs)]
        for fut in as_completed(futs):
            try:
                latencies_ms.append(fut.result())
            except Exception as exc:
                errors.append(str(exc))
    elapsed = time.perf_counter() - t_start

    assert len(errors) == 0, f"Concurrency errors ({len(errors)}/{total_reqs}): {errors[:5]}"
    latencies_ms.sort()
    p50 = statistics.median(latencies_ms)
    p95_idx = min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)
    p95 = latencies_ms[p95_idx]
    rps = total_reqs / max(elapsed, 1e-6)
    return {
        "requests": total_reqs,
        "errors": len(errors),
        "p50_ms": round(p50, 1),
        "p95_ms": round(p95, 1),
        "rps": round(rps, 1),
    }


# =====================================================================
# 5 & 6. FRONTEND E2E + UX/HCI PLAYWRIGHT (DESKTOP 1440x900 & MOBILE 390x844)
# =====================================================================
def _run_playwright_viewport(playwright, base_url: str, label: str, width: int, height: int) -> Dict[str, Any]:
    browser = playwright.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": width, "height": height})
    page = context.new_page()

    console_errors: List[str] = []
    page_errors: List[str] = []
    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
    page.on("pageerror", lambda err: page_errors.append(str(err)))

    page.goto(base_url, wait_until="networkidle")

    # 1. Zero meta-copy check
    body_text = page.locator("body").inner_text().lower()
    for banned in ("in plain english", "zero background", "no jargon", "cliches"):
        assert banned not in body_text, f"[{label}] Found banned meta-copy: {banned!r}"

    # 2. Zero horizontal overflow (scrollWidth + element bounding boxes)
    overflow = page.evaluate("""() => {
        const vw = window.innerWidth;
        const sw = document.documentElement.scrollWidth;
        const offenders = [];
        document.querySelectorAll('body *').forEach(el => {
            const r = el.getBoundingClientRect();
            const cs = getComputedStyle(el);
            if (r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none') {
                if (r.right > vw + 2) {
                    offenders.push({tag: el.tagName, id: el.id, cls: el.className, right: Math.round(r.right), vw});
                }
            }
        });
        return {vw, sw, offenders: offenders.slice(0, 10)};
    }""")
    assert overflow["sw"] <= overflow["vw"] + 2, f"[{label}] Horizontal scroll overflow: {overflow}"
    assert len(overflow["offenders"]) == 0, f"[{label}] Elements extending past viewport: {overflow['offenders']}"

    # 3. Accessibility & HCI checks: <main>, heading hierarchy, SVG aria-label/labelledby, tap targets >= 36px
    a11y = page.evaluate("""() => {
        const mains = document.querySelectorAll('main').length;
        const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
        const h1Count = headings.filter(x => x === 1).length;
        let skipped = false;
        for (let i = 1; i < headings.length; i++) {
            if (headings[i] > headings[i - 1] + 1) skipped = true;
        }
        const svgs = Array.from(document.querySelectorAll('svg')).map(s => ({
            id: s.id || s.getAttribute('class') || '',
            ariaLabel: s.getAttribute('aria-label') || '',
            ariaLabelledBy: s.getAttribute('aria-labelledby') || '',
        }));
        const smallButtons = [];
        document.querySelectorAll('button.btn, button.chip').forEach(b => {
            const r = b.getBoundingClientRect();
            if (r.width > 0 && r.height > 0 && r.height < 36) {
                smallButtons.push({id: b.id, text: b.textContent.trim(), h: r.height});
            }
        });
        return {mains, h1Count, skipped, headings, svgs, smallButtons};
    }""")
    assert a11y["mains"] == 1, f"[{label}] Expected 1 <main>, got {a11y['mains']}"
    assert a11y["h1Count"] == 1, f"[{label}] Expected 1 <h1>, got {a11y['h1Count']}"
    assert a11y["skipped"] is False, f"[{label}] Skipped heading levels: {a11y['headings']}"
    assert len(a11y["svgs"]) >= 2, f"[{label}] Expected >= 2 SVGs"
    for svg in a11y["svgs"]:
        assert svg["ariaLabel"] or svg["ariaLabelledBy"], f"[{label}] SVG missing accessible label: {svg}"
    assert len(a11y["smallButtons"]) == 0, f"[{label}] Tap targets < 36px: {a11y['smallButtons']}"

    # 4. Keyboard Tab focusability
    page.keyboard.press("Tab")
    focused_tags = []
    for _ in range(6):
        focused_tags.append(page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''"))
        page.keyboard.press("Tab")
    assert any(t in ("A", "BUTTON", "INPUT") for t in focused_tags), f"[{label}] Tab focus failed: {focused_tags}"

    # 5. Initial SVG staircase rendered
    poly_count_init = page.locator("#stairSvg polygon").count()
    assert poly_count_init > 0, f"[{label}] Initial staircase SVG has no polygons"
    readout_init = page.locator("#readout").inner_text()
    assert "Preview:" in readout_init, f"[{label}] Missing preview readout: {readout_init}"

    # 6. Run Safe Check via primary button
    page.click("#runBtn")
    page.wait_for_function("() => document.querySelector('#resBody .verdict') !== null", timeout=10000)
    verdict_safe = page.locator("#resBody .verdict").inner_text()
    assert "all four checks pass" in verdict_safe.lower(), f"[{label}] Safe verdict unexpected: {verdict_safe}"
    assert page.locator("#resBody .count").count() == 6

    # Re-check overflow after results render
    overflow_after = page.evaluate("() => ({vw: window.innerWidth, sw: document.documentElement.scrollWidth})")
    assert overflow_after["sw"] <= overflow_after["vw"] + 2, f"[{label}] Post-render overflow: {overflow_after}"

    # 7. Try Risky Example button
    page.click("#riskyBtn")
    page.wait_for_function("() => document.querySelectorAll('#resBody .count.flag').length >= 4", timeout=10000)
    verdict_risky = page.locator("#resBody .verdict").inner_text()
    assert "needs attention" in verdict_risky.lower(), f"[{label}] Risky verdict unexpected: {verdict_risky}"
    assert page.locator("#stairSvg path.short").count() >= 1, f"[{label}] Shortfall dashed bar missing on risky preset"

    # 8. Sliders & live SVG redraw + stale banner
    readout_before_slider = page.locator("#readout").inner_text()
    page.locator("#burnRange").evaluate("el => { el.value = '2.5'; el.dispatchEvent(new Event('input', {bubbles: true})); }")
    page.locator("#fdaRange").evaluate("el => { el.value = '30'; el.dispatchEvent(new Event('input', {bubbles: true})); }")
    readout_after_slider = page.locator("#readout").inner_text()
    assert readout_after_slider != readout_before_slider, f"[{label}] Slider did not update readout"
    assert page.locator("#staleNote").is_visible(), f"[{label}] Stale note not shown after slider change"

    # 9. Use Safe Example button + No-sales checkbox flow
    page.click("#exampleBtn")
    page.wait_for_function("() => document.querySelector('#staleNote').hidden === true", timeout=10000)
    page.check("#noSales")
    assert page.locator("#f_burn_multiple").is_disabled(), f"[{label}] burn_multiple not disabled when noSales checked"
    page.click("#runBtn")
    page.wait_for_function(
        "() => { const el = document.querySelector('#resBody .verdict'); return !!el && el.textContent.includes('3 of 3'); }",
        timeout=10000,
    )

    # 10. Theme toggle
    t_before = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
    page.click("#themeBtn")
    t_after = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
    assert t_before != t_after, f"[{label}] Theme toggle did not change data-theme"
    page.click("#themeBtn")

    # 11. Print button
    page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
    page.click("#printBtn")
    assert page.evaluate("() => window.__printed === true"), f"[{label}] Print button did not trigger window.print()"

    assert len(console_errors) == 0, f"[{label}] Console errors: {console_errors}"
    assert len(page_errors) == 0, f"[{label}] Page errors: {page_errors}"

    browser.close()
    return {
        "viewport": f"{width}x{height}",
        "console_errors": 0,
        "page_errors": 0,
        "scroll_width": overflow["sw"],
        "inner_width": overflow["vw"],
        "svgs_labeled": len(a11y["svgs"]),
        "h1_count": a11y["h1Count"],
        "min_tap_ok": True,
    }


def run_frontend_e2e_hci_tests(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        desktop = _run_playwright_viewport(p, base_url, "desktop", 1440, 900)
        mobile = _run_playwright_viewport(p, base_url, "mobile", 390, 844)
    return {"desktop": desktop, "mobile": mobile}


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="nb_vc_qa_") as td:
        srv, base_url = start_ephemeral_server(Path(td))
        try:
            print("=== [1/6] Backend API & Contract Tests ===")
            r1 = run_backend_contract_tests(base_url)
            print(f"PASS: {r1}")

            print("=== [2/6] Property-Based Fuzzing ===")
            r2 = run_property_based_tests(base_url)
            print(f"PASS: {r2}")

            print("=== [3/6] Mutation Testing ===")
            r3 = run_mutation_tests()
            print(f"PASS: {r3['killed']}/{r3['total']} killed ({r3['kill_pct']}%) -> {r3['details']}")

            print("=== [4/6] Load & Concurrency Testing ===")
            r4 = run_load_concurrency_tests(base_url)
            print(f"PASS: {r4}")

            print("=== [5-6/6] Frontend E2E + UX/HCI (Desktop 1440x900 & Mobile 390x844) ===")
            r5 = run_frontend_e2e_hci_tests(base_url)
            print(f"PASS: {r5}")

            print("\nALL 6 DIMENSIONS PASSED 100%.")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
