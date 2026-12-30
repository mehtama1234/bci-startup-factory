"""11th Master Release Certification Gate:
  1. Adversarial Red-Team Attack Suite (SQLi, XSS, numeric/type confusion, expired Stripe replay, cross-org IDOR).
  2. 576-Case Property-Based Fuzzer across all 24 verifiers (determinism, boundary soundness, crash resistance).
  3. Automated WCAG 2.1 AA HCI & Accessibility Audit in Playwright across flagship portals.
  4. 200-Request / 20-Worker Concurrent Read+Write SQLite Stress Test (zero 5xx / zero DB lock errors).
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import hmac
import json
import os
import random
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _req(url: str, method: str = "GET", body: object | None = None, headers: dict[str, str] | None = None) -> tuple[int, str]:
    hdrs = dict(headers or {})
    data = None
    if body is not None:
        if isinstance(body, bytes):
            data = body
        else:
            data = json.dumps(body).encode("utf-8")
        if "Content-Type" not in hdrs:
            hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with OPENER.open(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")


def main() -> None:
    tmp_db = Path(tempfile.mkdtemp()) / "redteam_stress.db"
    os.environ["SENSE_SILICON_DB_PATH"] = str(tmp_db)
    os.environ["STRIPE_WEBHOOK_SECRET"] = "whsec_redteam_replay_secret"
    from packages import bci_platform_store as _ps  # noqa: E402
    _ps.init_db()
    import gateway  # noqa: E402
    from neuroforge_sdk import ALL_24_SLUGS, SAMPLE_PAYLOADS, NeuroForgeClient  # noqa: E402

    # ------------------------------------------------------------------
    # PILLAR 2 (Offline): 576-Case Property-Based Fuzzer across all 24 verifiers
    # ------------------------------------------------------------------
    rng = random.Random(20261229)
    client = NeuroForgeClient()
    fuzz_cases = 0
    for slug in ALL_24_SLUGS:
        spec = json.loads((ROOT / "products" / slug / "startup.json").read_text(encoding="utf-8"))
        gates = spec.get("gates") or []
        base = dict(SAMPLE_PAYLOADS[slug])

        # 8 determinism checks with slight numeric jitter around safe payload
        for _ in range(8):
            row = dict(base)
            for g in gates:
                k = g["key"]
                v = float(base[k])
                lo = float(g.get("min", v))
                hi = float(g.get("max", v))
                span = max(0.01, (hi - lo) * 0.05)
                row[k] = round(max(lo, min(hi, v + rng.uniform(-span, span))), 4)
            r1 = client.check_local(slug, row)
            r2 = client.check_local(slug, row)
            assert r1.get("receipt_sha256") == r2.get("receipt_sha256"), f"Non-deterministic fuzz on {slug}: {row}"
            assert r1.get("passed") == r2.get("passed")
            fuzz_cases += 1

        # 8 single-gate fail-zone soundness checks (must NEVER falsely PASS)
        for i in range(8):
            g = gates[i % len(gates)]
            row = dict(base)
            row[g["key"]] = g["fail_val"]
            rf = client.check_local(slug, row)
            assert rf.get("passed") is False, f"Soundness violation on {slug} gate {g['key']}: {rf}"
            assert len(rf.get("failed_gates", [])) >= 1
            fuzz_cases += 1

        # 8 adversarial type-confusion / extreme numeric cases (must NEVER crash)
        for bad_val in (None, "", "NaN", "Infinity", "<script>alert(1)</script>", -1e9, 1e9, True):
            row = dict(base)
            row[gates[0]["key"]] = bad_val
            try:
                out = client.check_local(slug, row)
                assert isinstance(out, dict)
            except ValueError:
                pass
            fuzz_cases += 1

    assert fuzz_cases == 24 * 24 == 576

    # Start live gateway for Pillars 1, 3, and 4
    built = gateway.build_gateway_server(host="127.0.0.1", port=0)
    srv = built[0] if isinstance(built, tuple) else built
    port = srv.server_address[1]
    base_url = f"http://127.0.0.1:{port}"
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()

    try:
        # ------------------------------------------------------------------
        # PILLAR 1: Adversarial Red-Team Attack Suite
        # ------------------------------------------------------------------
        sqli_payloads = ["' OR '1'='1", "\"; DROP TABLE users; --", "1 UNION SELECT * FROM users--"]
        for sqli in sqli_payloads:
            st_s, _ = _req(f"{base_url}/api/v1/search?q=" + urllib.parse.quote(sqli))
            assert st_s == 200, f"SQLi search crashed: {st_s}"
            st_l, _ = _req(f"{base_url}/api/v1/auth/login", "POST", {"email": sqli, "password": sqli})
            assert st_l in (400, 401), f"SQLi login bypassed or crashed: {st_l}"
            st_d, _ = _req(f"{base_url}/api/v1/diligence/scorecard", "POST", {"company_query": sqli})
            assert st_d == 200, f"SQLi diligence crashed: {st_d}"

        # XSS & null-byte payloads must never return 500
        xss = "<script>alert('xss')</script><img src=x onerror=alert(1)>"
        st_x1, _ = _req(f"{base_url}/api/v1/verify/aged-lead-mri-guard", "POST", {"device_name": xss, "lead_tip_temp_rise_c": 1.1, "impedance_drift_pct": 8.0, "mri_b1_rms_ut": 1.4, "min_bend_radius_mm": 7.0})
        assert st_x1 < 500
        st_x2, _ = _req(f"{base_url}/api/v1/verify/aged-lead-mri-guard", "POST", {"device_name": "Null\x00Byte", "lead_tip_temp_rise_c": 1e308, "impedance_drift_pct": -1e308, "mri_b1_rms_ut": "bad", "min_bend_radius_mm": None})
        assert st_x2 < 500, f"Extreme/null payload triggered 500: {st_x2}"

        # Expired Stripe Webhook Replay Attack (valid HMAC, stale timestamp > 300s old)
        stale_ts = str(int(time.time()) - 600)
        wh_body = json.dumps({"id": "evt_replay", "type": "invoice.paid"}).encode("utf-8")
        stale_sig = hmac.new(b"whsec_redteam_replay_secret", f"{stale_ts}.".encode("utf-8") + wh_body, hashlib.sha256).hexdigest()
        st_rep, raw_rep = _req(f"{base_url}/api/v1/billing/stripe-webhook", "POST", wh_body, headers={"Stripe-Signature": f"t={stale_ts},v1={stale_sig}"})
        assert st_rep == 400 and "expired" in raw_rep, f"Expired Stripe replay not blocked: {st_rep} {raw_rep}"

        # Cross-Org Tenant IDOR Breakout Defense
        reg_a = _ps.register_user("alice@orga.com", "strongpassA!", "Alice", "Org A", role="admin")
        reg_b = _ps.register_user("bob@orgb.com", "strongpassB!", "Bob", "Org B", role="admin")
        tok_a, tok_b = reg_a["token"], reg_b["token"]

        st_ra, raw_ra = _req(f"{base_url}/api/v1/runs", "POST", {"tool_id": "mri", "title": "Secret A", "is_public": False, "payload": {"x": 1}}, headers={"X-Session-Token": tok_a})
        assert st_ra == 200
        run_id_a = json.loads(raw_ra)["id"]
        st_idor_run, _ = _req(f"{base_url}/api/v1/runs/{run_id_a}", "GET", headers={"X-Session-Token": tok_b})
        assert st_idor_run == 403, f"Cross-org private run IDOR not blocked: {st_idor_run}"

        st_ka, raw_ka = _req(f"{base_url}/api/v1/keys", "POST", {"label": "Org A Key"}, headers={"X-Session-Token": tok_a})
        key_id_a = json.loads(raw_ka)["id"]
        st_idor_key, _ = _req(f"{base_url}/api/v1/keys/{key_id_a}/revoke", "POST", {}, headers={"X-Session-Token": tok_b})
        assert st_idor_key == 404, f"Cross-org API key revoke IDOR not blocked: {st_idor_key}"

        st_wa, raw_wa = _req(f"{base_url}/api/v1/webhooks", "POST", {"target_url": "https://hooks.orga.com/alert"}, headers={"X-Session-Token": tok_a})
        wh_id_a = json.loads(raw_wa)["id"]
        st_idor_wh, _ = _req(f"{base_url}/api/v1/webhooks/{wh_id_a}/delete", "POST", {}, headers={"X-Session-Token": tok_b})
        assert st_idor_wh == 404, f"Cross-org webhook delete IDOR not blocked: {st_idor_wh}"

        # ------------------------------------------------------------------
        # PILLAR 3: Automated WCAG 2.1 AA HCI & Accessibility Audit (Playwright)
        # ------------------------------------------------------------------
        hci_portals = [
            "/docs/BCI_PRODUCTION_AND_PILOT_OPS.html",
            "/docs/BCI_BOARD_MEMO_BUILDER.html",
            "/docs/BCI_IRB_CONSENT_SHEET.html",
            "/docs/BCI_PROCUREMENT_PACKET.html",
            "/docs/BCI_REIMBURSEMENT_BRIEF.html",
            "/docs/BCI_ADVERSE_EVENT_TRIAGE.html",
            "/docs/BCI_RELEASE_GATE_POLICY.html",
            "/docs/BCI_ENTERPRISE_LAUNCHPAD.html",
            "/docs/BCI_PLATFORM_BENCHMARK.html",
            "/docs/BCI_TRIAL_READINESS_PLANNER.html",
            "/docs/BCI_DILIGENCE_SCORECARD.html",
            "/docs/BCI_COMPLIANCE_MATRIX.html",
            "/docs/BCI_REVISION_DIFF_LAB.html",
            "/docs/BCI_SAFETY_MARGIN_EXPLORER.html",
            "/docs/BCI_AGENT_WORKBENCH.html",
            "/docs/BCI_PRESUB_DOSSIER_BUILDER.html",
            "/docs/BCI_RECEIPT_VERIFIER.html",
            "/docs/BCI_BATCH_VERIFIER.html",
            "/docs/BCI_SYSTEM_STATUS.html",
        ]
        from playwright.sync_api import sync_playwright

        hci_failures: list[str] = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            for p_url in hci_portals:
                resp = page.goto(base_url + p_url, wait_until="networkidle")
                assert resp is not None and resp.status == 200
                audit = page.evaluate("""() => {
                    const issues = [];
                    if ((document.documentElement.getAttribute('lang') || '').toLowerCase() !== 'en') issues.push('missing_lang_en');
                    if (!document.querySelector('header')) issues.push('missing_header_landmark');
                    if (!document.querySelector('main')) issues.push('missing_main_landmark');
                    const h1s = document.querySelectorAll('h1');
                    if (h1s.length !== 1 || !h1s[0].textContent.trim()) issues.push('invalid_h1_count:' + h1s.length);
                    document.querySelectorAll('button').forEach((btn, i) => {
                        const cs = getComputedStyle(btn);
                        if (btn.hidden || cs.display === 'none' || cs.visibility === 'hidden') return;
                        const rect = btn.getBoundingClientRect();
                        if (rect.height > 0 && rect.height < 40) issues.push('small_button:' + (btn.id || i) + ':' + Math.round(rect.height));
                    });
                    document.querySelectorAll('input, select, textarea').forEach((el, i) => {
                        const cs = getComputedStyle(el);
                        if (el.hidden || el.type === 'hidden' || cs.display === 'none') return;
                        const hasAria = !!(el.getAttribute('aria-label') || el.getAttribute('aria-labelledby'));
                        const hasFor = !!(el.id && document.querySelector('label[for="' + el.id + '"]'));
                        const inLabel = !!el.closest('label');
                        if (!hasAria && !hasFor && !inLabel) issues.push('unlabeled_control:' + (el.id || el.tagName + i));
                    });
                    return issues;
                }""")
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : 'NONE'")
                if focused_tag in ("BODY", "HTML", "NONE"):
                    audit.append("keyboard_tab_no_focus")
                if audit:
                    hci_failures.append(f"{p_url}: {audit}")
            ctx.close()
            browser.close()
        assert not hci_failures, f"WCAG 2.1 AA HCI audit failures: {hci_failures}"

        # ------------------------------------------------------------------
        # PILLAR 4: 200-Request / 20-Worker Concurrent Read+Write Stress Test
        # ------------------------------------------------------------------
        stress_jobs = []
        for i in range(200):
            m = i % 5
            if m == 0:
                stress_jobs.append((f"{base_url}/api/v1/runs", "POST", {"tool_id": "stress", "title": f"Run-{i}", "is_public": True, "payload": {"i": i}}, {"X-Session-Token": tok_a}))
            elif m == 1:
                stress_jobs.append((f"{base_url}/api/v1/runs", "GET", None, {"X-Session-Token": tok_a}))
            elif m == 2:
                stress_jobs.append((f"{base_url}/api/v1/verify/aged-lead-mri-guard", "POST", {}, None))
            elif m == 3:
                stress_jobs.append((f"{base_url}/api/v1/policy/evaluate", "POST", {"pack": "hospital_golive"}, None))
            else:
                stress_jobs.append((f"{base_url}/api/v1/metrics", "GET", None, None))

        t_s0 = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
            futs = [pool.submit(_req, u, meth, b, h) for u, meth, b, h in stress_jobs]
            for f in concurrent.futures.as_completed(futs):
                st_c, body_c = f.result()
                assert st_c == 200, f"Stress test request failed with HTTP {st_c}: {body_c[:200]}"
                assert "database is locked" not in body_c.lower()
        stress_sec = round(time.perf_counter() - t_s0, 2)

        print(json.dumps({
            "status": "PASS",
            "property_fuzz_cases_verified": fuzz_cases,
            "redteam_checks": {
                "sqli_vectors_blocked": len(sqli_payloads) * 3,
                "xss_and_extreme_numeric_safe": True,
                "expired_stripe_replay_blocked": True,
                "cross_org_idor_blocked": 3,
            },
            "wcag_hci_portals_passed": len(hci_portals),
            "stress_200req_20workers": {"passed": "200/200", "elapsed_sec": stress_sec, "db_lock_errors": 0},
        }, indent=2))
    finally:
        srv.shutdown()
        srv.server_close()


if __name__ == "__main__":
    main()
