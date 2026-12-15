"""28th Verification Suite: B2B Enterprise SaaS — Scoped SHA-256 API Keys (X-API-Key & Bearer), Revocation, Tenant-Isolated Audit History, 21 CFR Part 11 Receipt Integrity Verification, and HMAC-SHA256 Signed Webhooks."""
from __future__ import annotations

import hashlib
import hmac
import http.client
import json
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from products.unified_fleet_server import build_unified_fleet_server  # noqa: E402
from sdk.neuroforge_holdings_sdk import NeuroForgeHoldingsClient  # noqa: E402


def _req(
    port: int,
    method: str,
    path: str,
    body: Dict[str, Any] | None = None,
    headers: Dict[str, str] | None = None,
) -> Tuple[int, Any]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    try:
        raw = json.dumps(body).encode("utf-8") if body is not None else None
        hdrs = dict(headers or {})
        if raw is not None:
            hdrs.setdefault("Content-Type", "application/json")
        conn.request(method, path, body=raw, headers=hdrs)
        resp = conn.getresponse()
        text = resp.read().decode("utf-8")
        try:
            return resp.status, json.loads(text)
        except Exception:
            return resp.status, text
    finally:
        conn.close()


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        srv = build_unified_fleet_server(host="127.0.0.1", port=0, data_dir=Path(tmp))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            # 1. Tenant A registers and mints a scoped SHA-256 API key
            st, reg_a = _req(port, "POST", "/p/neuroreg-copilot/api/auth/register", {
                "email": "ci@tenant-a.io",
                "password": "Enterprise!2026",
            })
            assert st == 201 and reg_a.get("token")
            jwt_a = {"Authorization": f"Bearer {reg_a['token']}"}

            st, key_res = _req(port, "POST", "/p/neuroreg-copilot/api/keys", {"label": "GitHub Actions CI"}, headers=jwt_a)
            assert st == 201 and key_res["key"]["api_key"].startswith("nf_live_")
            raw_key = key_res["key"]["api_key"]
            key_id = key_res["key"]["key_id"]

            # List keys must NOT expose plaintext api_key or key_hash
            st, listed = _req(port, "GET", "/p/neuroreg-copilot/api/keys", headers=jwt_a)
            assert st == 200 and len(listed["keys"]) == 1
            assert "api_key" not in listed["keys"][0] and "key_hash" not in listed["keys"][0]

            # 2. Authenticate directly via X-API-Key header AND run an engine audit
            st, run_res = _req(
                port,
                "POST",
                "/p/neuroreg-copilot/api/audit/bundle",
                {"device_name": "CI-Pipeline-Implant"},
                headers={"X-API-Key": raw_key},
            )
            assert st == 200 and run_res["all_passed"] is True and len(run_res["receipt_sha256"]) == 64

            # 3. Tenant-isolated Audit History & 21 CFR Part 11 SHA-256 Receipt Verification
            st, hist = _req(port, "GET", "/p/neuroreg-copilot/api/runs/history", headers={"X-API-Key": raw_key})
            assert st == 200 and hist["count"] == 1
            run_id = hist["runs"][0]["run_id"]

            st, vfy = _req(port, "GET", f"/p/neuroreg-copilot/api/runs/{run_id}/verify", headers={"X-API-Key": raw_key})
            assert st == 200 and vfy["integrity_valid"] is True
            assert vfy["stored_sha256"] == vfy["recomputed_sha256"] == run_res["receipt_sha256"]

            # Tenant B must NOT see Tenant A's runs or verify Tenant A's run_id
            st, reg_b = _req(port, "POST", "/p/neuroreg-copilot/api/auth/register", {
                "email": "other@tenant-b.io",
                "password": "OtherTenant!2026",
            })
            assert st == 201
            jwt_b = {"Authorization": f"Bearer {reg_b['token']}"}
            st, hist_b = _req(port, "GET", "/p/neuroreg-copilot/api/runs/history", headers=jwt_b)
            assert st == 200 and hist_b["count"] == 0
            st, vfy_b = _req(port, "GET", f"/p/neuroreg-copilot/api/runs/{run_id}/verify", headers=jwt_b)
            assert st == 404, f"Cross-tenant run verify must return 404, got {st}"

            # 4. Outbound Tenant Webhooks + HMAC-SHA256 Signature Verification
            st, wh = _req(
                port,
                "POST",
                "/p/neuroreg-copilot/api/webhooks",
                {"url": "https://hooks.tenant-a.io/neuroforge", "events": ["run.completed"]},
                headers=jwt_a,
            )
            assert st == 201 and wh["webhook"]["signing_secret"].startswith("whsec_")
            wid = wh["webhook"]["webhook_id"]
            wsec = wh["webhook"]["signing_secret"]

            st, test_ev = _req(
                port,
                "POST",
                "/p/neuroreg-copilot/api/webhooks/test",
                {"webhook_id": wid, "event_type": "run.completed"},
                headers=jwt_a,
            )
            assert st == 200 and test_ev["signature_header"].startswith("sha256=")
            canonical = json.dumps(test_ev["payload"], sort_keys=True).encode("utf-8")
            expected_sig = "sha256=" + hmac.new(wsec.encode("utf-8"), canonical, hashlib.sha256).hexdigest()
            assert hmac.compare_digest(test_ev["signature_header"], expected_sig)

            # 5. Revoke API Key -> immediately returns 401
            st, rev = _req(port, "DELETE", f"/p/neuroreg-copilot/api/keys/{key_id}", headers=jwt_a)
            assert st == 200 and rev["revoked"] is True

            st, blocked = _req(port, "GET", "/p/neuroreg-copilot/api/runs/history", headers={"X-API-Key": raw_key})
            assert st == 401, f"Revoked API key must return 401, got {st}: {blocked}"

            # 6. Verify Python SDK enterprise methods end-to-end
            client = NeuroForgeHoldingsClient(f"http://127.0.0.1:{port}")
            client.register("signalqc-cloud", "sdk_ent@lab.io", "LabEnterprise!2026")
            k = client.create_api_key("signalqc-cloud", label="Lab Pipeline")
            client.use_api_key("signalqc-cloud", k["key"]["api_key"])
            client.call_startup("signalqc-cloud", "/api/qc/analyze", {"dataset_name": "SDK-Key-EEG"})
            h = client.run_history("signalqc-cloud")
            assert h["count"] >= 1
            vr = client.verify_run("signalqc-cloud", h["runs"][0]["run_id"])
            assert vr["integrity_valid"] is True

            print("[PASS] 28th suite passed: SHA-256 API keys (X-API-Key + revocation), tenant-isolated run history, 21 CFR Part 11 receipt verify & HMAC-SHA256 webhooks verified.")
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    main()
