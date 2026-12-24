"""Reusable 6-Dimension + OWASP QA Harness for Any NeuroForge Startup.

Any startup can invoke `run_full_6dim_suite(...)` in ~30 lines to get:
  1. Backend API, Contract, Security Headers, Agent Discovery, Leads/Events & Adversarial 400s
  2. Deterministic Seeded Property-Based Fuzzing (72 cases)
  3. Targeted Mutation Testing (100% kill score required)
  4. Concurrent Load Testing (60 requests @ 20 workers, 0% error rate)
  5. Playwright E2E (Desktop 1440x900 & Mobile 390x844, 0 console/page errors)
  6. UX / HCI & Accessibility Audit (0px overflow, <main>, 1 <h1>, SVG aria-label, >=36px targets, Tab focus)
"""
from __future__ import annotations

import concurrent.futures
import json
import math
import os
import random
import shutil
import tempfile
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple


_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


@dataclass
class MutantSpec:
    name: str
    eval_fn: Callable[[Dict[str, Any]], Tuple[int, Dict[str, Any]]]
    trigger_payload: Dict[str, Any]
    expected_status: int
    expected_passed: Optional[bool] = None


def _http(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    headers: Optional[Dict[str, str]] = None,
    raw_bytes: Optional[bytes] = None,
) -> Tuple[int, Dict[str, str], bytes]:
    hdrs = dict(headers or {})
    data: Optional[bytes] = raw_bytes
    if raw_bytes is None and body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=hdrs, method=method)
    try:
        with _OPENER.open(req, timeout=20) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, {k.lower(): v for k, v in err.headers.items()}, err.read()


def run_full_6dim_suite(
    *,
    slug: str,
    build_server_fn: Callable[..., Any],
    endpoint: str,
    pass_payload: Dict[str, Any],
    fail_payload: Dict[str, Any],
    fuzz_generator: Callable[[random.Random, int], Tuple[Dict[str, Any], bool]],
    mutants: List[MutantSpec],
    verdict_key: str = "passed",
    requires_auth: bool = True,
    seed: int = 20261224,
) -> Dict[str, Any]:
    tmp_dir = Path(tempfile.mkdtemp(prefix=f"nf_qa_{slug}_"))
    srv = build_server_fn(host="127.0.0.1", port=0, data_dir=tmp_dir)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"

    try:
        # 1. Backend API, Contract, Security Headers, Agent Discovery & Adversarial 400s
        d1_checks = 0
        st, hdrs, raw = _http(base, "GET", "/api/healthz")
        assert st == 200, f"healthz failed: {st}"
        for h in ("x-content-type-options", "x-frame-options", "strict-transport-security", "content-security-policy"):
            assert h in hdrs, f"Missing security header {h}"
        d1_checks += 5

        for pub in ("/", "/metrics", "/llms.txt", "/.well-known/agent.json", "/openapi.json", "/api/pricing"):
            st, _, _ = _http(base, "GET", pub)
            assert st == 200, f"{pub} returned {st}"
            d1_checks += 1

        # Auth token if required
        auth_hdrs: Dict[str, str] = {}
        if requires_auth:
            st, _, _ = _http(base, "POST", endpoint, pass_payload)
            assert st == 401, f"Expected 401 without auth, got {st}"
            st, _, raw = _http(base, "POST", "/api/auth/token", {"tenant_id": f"{slug}_qa", "actor": f"qa@{slug}.io"})
            assert st == 201
            tok_data = json.loads(raw.decode("utf-8"))
            tok = tok_data.get("token") or tok_data.get("access_token")
            assert tok, f"No token in /api/auth/token response: {tok_data}"
            auth_hdrs = {"Authorization": f"Bearer {tok}"}
            d1_checks += 2

        # Valid PASS & HOLD payloads
        st, _, raw = _http(base, "POST", endpoint, pass_payload, headers=auth_hdrs)
        assert st == 200, f"pass_payload failed: {st} {raw}"
        res_pass = json.loads(raw.decode("utf-8"))
        assert res_pass.get(verdict_key) is True, f"Expected {verdict_key}=True, got {res_pass}"

        st, _, raw = _http(base, "POST", endpoint, fail_payload, headers=auth_hdrs)
        assert st == 200, f"fail_payload failed: {st} {raw}"
        res_fail = json.loads(raw.decode("utf-8"))
        assert res_fail.get(verdict_key) is False, f"Expected {verdict_key}=False, got {res_fail}"
        d1_checks += 2

        # Non-dict JSON & non-finite JSON constants -> 400 (0 HTTP 500s)
        for bad_raw in (b"[]", b'"str"', b"null", b"true", b"123", b'{"x": NaN}', b'{"x": Infinity}', b"{bad"):
            st, _, _ = _http(base, "POST", endpoint, raw_bytes=bad_raw, headers={**auth_hdrs, "Content-Type": "application/json"})
            assert st == 400, f"Adversarial raw {bad_raw!r} returned {st}"
            d1_checks += 1

        # Leads & Events
        st, _, raw = _http(base, "POST", "/api/leads", {"email": "qa@hospital.org", "role": "engineer", "consent": True})
        assert st == 201
        st, _, raw = _http(base, "GET", "/api/leads/summary")
        assert st == 200 and b"qa@hospital.org" not in raw
        d1_checks += 2

        # 2. Property-Based Fuzzing (72 deterministic seeded cases)
        rng = random.Random(seed)
        fuzz_ok = 0
        for i in range(72):
            payload, expect_valid = fuzz_generator(rng, i)
            st, _, raw = _http(base, "POST", endpoint, payload, headers=auth_hdrs)
            assert st != 500, f"HTTP 500 on fuzz case {i}: {payload}"
            if expect_valid:
                assert st == 200, f"Expected 200 on valid fuzz case {i}, got {st}: {raw}"
                data = json.loads(raw.decode("utf-8"))
                assert isinstance(data.get(verdict_key), bool)
            else:
                assert st == 400, f"Expected 400 on invalid fuzz case {i}, got {st}: {payload}"
            fuzz_ok += 1

        # 3. Mutation Testing (100% kill score required)
        killed = 0
        for m in mutants:
            mst, mdata = m.eval_fn(m.trigger_payload)
            is_killed = (mst != m.expected_status) or (
                m.expected_passed is not None and mdata.get(verdict_key) != m.expected_passed
            )
            assert is_killed, f"Mutant survived: {m.name} (got status={mst}, data={mdata})"
            killed += 1
        assert killed == len(mutants) and killed >= 6, f"Expected >=6 mutants killed, got {killed}/{len(mutants)}"

        # 4. Concurrent Load Testing (60 requests @ 20 workers, 0% error rate)
        latencies: List[float] = []
        errors = 0

        def _one_load(_i: int) -> Tuple[int, float]:
            t0 = time.perf_counter()
            s, _, _ = _http(base, "POST", endpoint, pass_payload, headers=auth_hdrs)
            return s, (time.perf_counter() - t0) * 1000.0

        lt0 = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=20) as ex:
            for s, ms in ex.map(_one_load, range(60)):
                if s != 200:
                    errors += 1
                latencies.append(ms)
        elapsed_load = max(0.001, time.perf_counter() - lt0)
        latencies.sort()
        assert errors == 0, f"Load test had {errors}/60 errors"
        load_stats = {
            "requests": 60,
            "errors": errors,
            "p50_ms": round(latencies[29], 2),
            "p95_ms": round(latencies[56], 2),
            "req_per_sec": round(60.0 / elapsed_load, 2),
        }

        # 5 & 6. Playwright E2E + UX/HCI & Accessibility Audit (Desktop 1440x900 & Mobile 390x844)
        from playwright.sync_api import sync_playwright

        hci_results: Dict[str, Any] = {}
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            for label, vp in (("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})):
                ctx = browser.new_context(viewport=vp)
                page = ctx.new_page()
                console_errs: List[str] = []
                page_errs: List[str] = []
                page.on("console", lambda m: console_errs.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errs.append(str(e)))
                page.goto(base + "/", wait_until="networkidle")

                # Click Run Check, Fail Preset, Pass Preset, Theme Toggle
                page.click("#runBtn")
                page.wait_for_selector("#verdictBox:not([hidden])", timeout=10000)
                page.click("#failPresetBtn")
                page.click("#runBtn")
                page.wait_for_selector("#verdictBox.hold", timeout=10000)
                page.click("#passPresetBtn")
                page.click("#runBtn")
                page.wait_for_function("() => !document.querySelector('#verdictBox').classList.contains('hold')", timeout=10000)
                page.click("#themeToggleBtn")

                # HCI + A11y audit
                metrics = page.evaluate(
                    """() => {
                        const sw = document.documentElement.scrollWidth;
                        const cw = document.documentElement.clientWidth;
                        const mains = document.querySelectorAll('main').length;
                        const h1s = document.querySelectorAll('h1').length;
                        const svgs = Array.from(document.querySelectorAll('svg'));
                        const unlabeledSvgs = svgs.filter(s => !s.getAttribute('aria-label') && !s.getAttribute('aria-labelledby')).length;
                        const btns = Array.from(document.querySelectorAll('button')).filter(b => b.offsetParent !== null);
                        const minBtnH = btns.length ? Math.min(...btns.map(b => b.getBoundingClientRect().height)) : 44;
                        return { overflow: Math.max(0, sw - cw), mains, h1s, svgs: svgs.length, unlabeledSvgs, minBtnH: Math.round(minBtnH) };
                    }"""
                )
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert len(console_errs) == 0, f"[{label}] console errors: {console_errs}"
                assert len(page_errs) == 0, f"[{label}] page errors: {page_errs}"
                assert metrics["overflow"] == 0, f"[{label}] horizontal overflow: {metrics['overflow']}px"
                assert metrics["mains"] == 1 and metrics["h1s"] == 1, f"[{label}] landmark/h1 failure: {metrics}"
                assert metrics["unlabeledSvgs"] == 0, f"[{label}] unlabeled SVGs: {metrics}"
                assert metrics["minBtnH"] >= 36, f"[{label}] small button target: {metrics['minBtnH']}px"
                assert focused_tag in ("A", "BUTTON", "INPUT", "SELECT"), f"[{label}] Tab focus failed: {focused_tag}"
                hci_results[label] = {**metrics, "console_errors": 0, "page_errors": 0, "tab_focus": focused_tag}
                ctx.close()
            browser.close()

        return {
            "status": "PASS",
            "slug": slug,
            "dim1_backend_checks": d1_checks,
            "dim2_property_fuzz": fuzz_ok,
            "dim3_mutants_killed": f"{killed}/{len(mutants)} (100.0%)",
            "dim4_load": load_stats,
            "dim5_6_playwright_hci": hci_results,
        }
    finally:
        srv.shutdown()
        srv.server_close()
        shutil.rmtree(tmp_dir, ignore_errors=True)
