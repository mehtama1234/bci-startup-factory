"""9th Master Release Certification Gate: Concurrent Load, Latency & Security Hardening for gateway.py.

Verifies:
  1. 40 concurrent multi-threaded requests across v1 verify, MCP JSON-RPC, policy, manifest, and health (40/40 HTTP 200, 0 errors).
  2. Path traversal blocked on /docs/ and /sd-kit/ (HTTP 404).
  3. SSRF webhook URLs (127.0.0.1, 169.254.169.254, 10.0.0.1) blocked (HTTP 400).
  4. Bogus X-API-Key rejected on protected org endpoints (HTTP 401).
  5. Unknown verifier slug returns HTTP 404 and malformed JSON never triggers HTTP 500.
  6. Tampered 6-seal Master Evidence Bundle flagged tampered=True via POST /api/v1/exports/verify-bundle.
"""
from __future__ import annotations

import concurrent.futures
import json
import os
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


def _raw_req(url: str, method: str = "GET", body_bytes: bytes | None = None, headers: dict[str, str] | None = None) -> tuple[int, str, float, dict[str, str]]:
    hdrs = dict(headers or {})
    if body_bytes is not None and "Content-Type" not in hdrs:
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body_bytes, headers=hdrs, method=method)
    t0 = time.perf_counter()
    try:
        with OPENER.open(req, timeout=30) as r:
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return r.status, r.read().decode("utf-8", errors="replace"), ms, {k.lower(): v for k, v in r.headers.items()}
    except urllib.error.HTTPError as e:
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return e.code, e.read().decode("utf-8", errors="replace"), ms, {k.lower(): v for k, v in e.headers.items()}


def main() -> None:
    tmp_db = Path(tempfile.mkdtemp()) / "load_sec_gate.db"
    os.environ["SENSE_SILICON_DB_PATH"] = str(tmp_db)
    from packages import bci_platform_store as _ps  # noqa: E402
    _ps.init_db()
    import gateway  # noqa: E402

    built = gateway.build_gateway_server(host="127.0.0.1", port=0)
    srv = built[0] if isinstance(built, tuple) else built
    port = srv.server_address[1]
    base = f"http://127.0.0.1:{port}"
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()

    try:
        # 1. 40 concurrent requests across 5 core commercial/MCP endpoints
        jobs = []
        for i in range(40):
            kind = i % 5
            if kind == 0:
                jobs.append((f"{base}/api/v1/health", "GET", None))
            elif kind == 1:
                jobs.append((f"{base}/api/v1/manifest", "GET", None))
            elif kind == 2:
                jobs.append((f"{base}/api/v1/verify/aged-lead-mri-guard", "POST", b"{}"))
            elif kind == 3:
                jobs.append((f"{base}/api/v1/policy/evaluate", "POST", json.dumps({"pack": "hospital_golive"}).encode("utf-8")))
            else:
                jobs.append((f"{base}/api/v1/mcp/rpc", "POST", json.dumps({"jsonrpc": "2.0", "id": i, "method": "tools/list"}).encode("utf-8")))

        latencies: list[float] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
            futs = [pool.submit(_raw_req, u, m, b) for u, m, b in jobs]
            for f in concurrent.futures.as_completed(futs):
                st, _body, ms, hdrs = f.result()
                assert st == 200, f"Concurrent request failed with HTTP {st}: {_body[:200]}"
                assert hdrs.get("x-request-id", "").startswith("req_"), f"Missing X-Request-ID header: {hdrs}"
                latencies.append(ms)

        s_lat = sorted(latencies)
        p50 = s_lat[len(s_lat) // 2]
        p95 = s_lat[min(len(s_lat) - 1, int(len(s_lat) * 0.95))]

        # 2. Path traversal defense
        for bad_path in ("/docs/../../gateway.py", "/sd-kit/../../gateway.py"):
            st, _b, _ms, _h = _raw_req(base + bad_path)
            assert st == 404, f"Expected 404 on path traversal {bad_path}, got {st}"

        # 3. Bogus X-API-Key rejected on protected org endpoint
        st_unauth, _b, _ms, _h = _raw_req(f"{base}/api/v1/keys", "GET", headers={"X-API-Key": "nf_live_bogus_invalid"})
        assert st_unauth == 401, f"Expected 401 for bogus X-API-Key, got {st_unauth}"

        # 4. SSRF webhook blocking (authenticate via demo bootstrap first)
        st_boot, raw_boot, _ms, _h = _raw_req(f"{base}/api/v1/demo/bootstrap", "POST", b"{}")
        assert st_boot == 200
        tok = json.loads(raw_boot)["token"]
        for ssrf_url in ("http://127.0.0.1:9000/hook", "http://169.254.169.254/latest/meta-data", "http://10.0.0.1/internal"):
            st_ssrf, _b, _ms, _h = _raw_req(
                f"{base}/api/v1/webhooks",
                "POST",
                json.dumps({"target_url": ssrf_url, "event_type": "verify.hold"}).encode("utf-8"),
                headers={"X-Session-Token": tok},
            )
            assert st_ssrf == 400, f"Expected 400 SSRF block for {ssrf_url}, got {st_ssrf}: {_b}"

        # 5. Unknown slug returns 404 & malformed JSON never triggers 500
        st_unk, _b, _ms, _h = _raw_req(f"{base}/api/v1/verify/nonexistent-slug", "POST", b"{}")
        assert st_unk == 404, f"Expected 404 for unknown slug, got {st_unk}"

        st_mal, _b, _ms, _h = _raw_req(f"{base}/api/v1/verify/aged-lead-mri-guard", "POST", b"{not-valid-json")
        assert st_mal < 500, f"Malformed JSON triggered server error {st_mal}: {_b}"

        # 6. Tampered Master Evidence Bundle detected live
        st_eb, raw_eb, _ms, _h = _raw_req(f"{base}/api/v1/exports/evidence-bundle.json", "POST", json.dumps({"company_query": "Neuralink"}).encode("utf-8"))
        assert st_eb == 200
        eb = json.loads(raw_eb)
        eb["manifest"]["manifest_sha256"] = "f" * 64
        st_veb, raw_veb, _ms, _h = _raw_req(f"{base}/api/v1/exports/verify-bundle", "POST", json.dumps({"bundle": eb}).encode("utf-8"))
        assert st_veb == 200
        veb = json.loads(raw_veb)
        assert veb["verified"] is False and veb["tampered"] is True and "manifest_sha256" in veb["mismatched_seals"]

        # 7. Prometheus /api/v1/metrics endpoint
        st_met, raw_met, _ms, _h = _raw_req(f"{base}/api/v1/metrics")
        assert st_met == 200 and "neuroforge_http_requests_total" in raw_met

        # 8. 21 CFR Part 11 keyed HMAC-SHA256 signing & tamper detection
        rec_payload = {"device": "AgedLead-5Yr", "verdict": "PASS"}
        st_sg, raw_sg, _ms, _h = _raw_req(f"{base}/api/v1/sign/record", "POST", json.dumps({"payload": rec_payload}).encode("utf-8"))
        assert st_sg == 200
        sig_val = json.loads(raw_sg)["signature_hmac_sha256"]
        st_vs1, raw_vs1, _ms, _h = _raw_req(f"{base}/api/v1/sign/verify", "POST", json.dumps({"payload": rec_payload, "signature_hmac_sha256": sig_val}).encode("utf-8"))
        assert st_vs1 == 200 and json.loads(raw_vs1)["verified"] is True
        st_vs2, raw_vs2, _ms, _h = _raw_req(f"{base}/api/v1/sign/verify", "POST", json.dumps({"payload": {**rec_payload, "verdict": "HOLD"}, "signature_hmac_sha256": sig_val}).encode("utf-8"))
        assert st_vs2 == 200 and json.loads(raw_vs2)["verified"] is False

        # 9. Real Stripe HMAC-SHA256 webhook signature verification
        import hashlib as _hl
        import hmac as _hm

        os.environ["STRIPE_WEBHOOK_SECRET"] = "whsec_test_enterprise_secret"
        wh_body = json.dumps({"id": "evt_1", "type": "checkout.session.completed"}).encode("utf-8")
        st_wh_bad, _b, _ms, _h = _raw_req(f"{base}/api/v1/billing/stripe-webhook", "POST", wh_body, headers={"Stripe-Signature": "t=123,v1=" + ("0" * 64)})
        assert st_wh_bad == 400, f"Expected 400 on forged Stripe webhook, got {st_wh_bad}"
        ts_now = str(int(time.time()))
        good_v1 = _hm.new(b"whsec_test_enterprise_secret", f"{ts_now}.".encode("utf-8") + wh_body, _hl.sha256).hexdigest()
        st_wh_ok, raw_wh_ok, _ms, _h = _raw_req(f"{base}/api/v1/billing/stripe-webhook", "POST", wh_body, headers={"Stripe-Signature": f"t={ts_now},v1={good_v1}"})
        assert st_wh_ok == 200 and json.loads(raw_wh_ok)["signature_verified"] is True

        # 10. Real RBAC enforcement: viewer role blocked (403) on admin API key & webhook mutations
        reg_v = _ps.register_user("viewer@hospital.org", "strongpass99", "Read Only Viewer", "Viewer Hospital", role="viewer")
        assert reg_v["ok"] is True
        v_tok = reg_v["token"]
        st_v_key, _b, _ms, _h = _raw_req(f"{base}/api/v1/keys", "POST", json.dumps({"label": "Blocked"}).encode("utf-8"), headers={"X-Session-Token": v_tok})
        assert st_v_key == 403, f"Expected 403 RBAC block for viewer creating API key, got {st_v_key}: {_b}"
        st_v_wh, _b, _ms, _h = _raw_req(f"{base}/api/v1/webhooks", "POST", json.dumps({"target_url": "https://hooks.example.org/a"}).encode("utf-8"), headers={"X-Session-Token": v_tok})
        assert st_v_wh == 403, f"Expected 403 RBAC block for viewer registering webhook, got {st_v_wh}: {_b}"

        # 11. Schema migrations + online hot SQLite backup & restore
        migs = _ps.list_schema_migrations()
        assert len(migs) >= 3, f"Expected >= 3 schema migrations, got {migs}"
        bak_file = Path(tempfile.mkdtemp()) / "hot_backup.db"
        bak_res = _ps.backup_database(str(bak_file))
        assert bak_res["ok"] is True and bak_res["integrity_check"] == "ok" and bak_res["size_bytes"] > 0
        rst_res = _ps.restore_database(str(bak_file))
        assert rst_res["ok"] is True

        print(json.dumps({
            "status": "PASS",
            "concurrent_requests_passed": f"{len(latencies)}/{len(jobs)}",
            "p50_ms": p50,
            "p95_ms": p95,
            "security_checks": {
                "x_request_id_present": True,
                "prometheus_metrics_200": True,
                "hmac_21cfr11_signing_verified": True,
                "stripe_hmac_webhook_verified": True,
                "rbac_viewer_403_enforced": True,
                "sqlite_hot_backup_and_migrations": len(migs),
                "path_traversal_blocked": True,
                "ssrf_webhooks_blocked": 3,
                "bogus_api_key_401": True,
                "unknown_slug_404": True,
                "malformed_json_safe": True,
                "tampered_bundle_detected": True,
            },
        }, indent=2))
    finally:
        srv.shutdown()
        srv.server_close()


if __name__ == "__main__":
    main()
