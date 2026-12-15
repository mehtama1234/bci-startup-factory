"""37th Verification Suite: Cryptographic Hash-Chained Audit Ledger (Tamper/Deletion Detection), Enterprise SSO/OIDC Exchange & Live System Status Page (/status)."""
from __future__ import annotations

import http.client
import json
import sqlite3
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from products.unified_fleet_server import build_unified_fleet_server  # noqa: E402
from signalforge import SaaSApp, SignalForgeClient, install_domain_pack, issue_sso_assertion  # noqa: E402


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        # 1. Test Enterprise SSO/OIDC Exchange + Hash-Chained Audit Ledger (including Insider Deletion Detection!)
        app = SaaSApp(slug="sso-chain-test", name="SSO Chain SaaS")
        install_domain_pack(app, "medtech-fda-524b")
        db_dir = tmp_path / "sso_db"
        srv = app.build_server(host="127.0.0.1", port=0, data_dir=db_dir)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            client = SignalForgeClient(f"http://127.0.0.1:{port}")

            # 1a. Forged SSO assertion must fail 401
            bad_sso = False
            try:
                client._request("POST", "/api/auth/sso/exchange", {"assertion": "fake.token.sig"}, auth=False)
            except RuntimeError as exc:
                bad_sso = "HTTP 401" in str(exc)
            assert bad_sso, "Forged SSO assertion must return 401!"

            # 1b. Valid Okta/IdP signed assertion JIT-provisions enterprise user
            assertion = issue_sso_assertion("dr.smith@mgh.harvard.edu", idp_issuer="https://mgh.okta.com", role="clinician")
            ex = client._request("POST", "/api/auth/sso/exchange", {"assertion": assertion}, auth=False)
            assert ex["ok"] is True and ex["sso_issuer"] == "https://mgh.okta.com"
            assert ex["user"]["tenant_id"] == "sso_mgh_harvard_edu" and ex["user"]["tier"] == "enterprise"
            client._token = ex["token"]

            # 1c. Record 3 sequential runs -> verify hash chain is intact
            run_ids = []
            for i in range(3):
                r = client.call("POST", "/api/packs/fda-524b/check", {"critical_unpatched_cves": 0, "sbom_component_count": 10 + i})
                assert r["passed"] is True
                run_ids.append(r["run_id"])

            v_ok = client.call("GET", "/api/runs/verify-chain")
            assert v_ok["chain_valid"] is True and v_ok["entries_verified"] == 3 and len(v_ok["head_chain_sha256"]) == 64

            # 1d. Simulate insider attack deleting middle row (#2) directly in SQLite -> hash chain MUST detect break!
            conn_db = sqlite3.connect(str(db_dir / "sso-chain-test.sqlite3"))
            conn_db.execute("DELETE FROM sf_runs WHERE run_id = ?", (run_ids[1],))
            conn_db.commit()
            conn_db.close()

            v_bad = client.call("GET", "/api/runs/verify-chain")
            assert v_bad["chain_valid"] is False and v_bad["broken_at_run_id"] == run_ids[2], f"Hash chain failed to catch deletion: {v_bad}"
        finally:
            srv.shutdown()
            srv.server_close()

        # 2. Test Live Signal Desk System Status & SLA Telemetry (/status + /api/status/summary)
        fsrv = build_unified_fleet_server(host="127.0.0.1", port=0, data_dir=tmp_path / "fleet")
        fport = fsrv.server_address[1]
        threading.Thread(target=fsrv.serve_forever, daemon=True).start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", fport, timeout=15)
            conn.request("GET", "/status")
            r1 = conn.getresponse()
            html = r1.read().decode("utf-8")
            assert r1.status == 200 and "All 46 Platform Services Operational" in html

            conn.request("GET", "/api/status/summary")
            r2 = conn.getresponse()
            summary = json.loads(r2.read().decode("utf-8"))
            assert r2.status == 200 and summary["status"] == "operational" and summary["total_services"] == 46
            assert len(summary["subsystems"]) == 7
            conn.close()
        finally:
            fsrv.shutdown()
            fsrv.server_close()

    print("[PASS] 37th suite passed: Cryptographic hash-chained audit ledger (insider deletion detection), Enterprise SSO/OIDC JIT exchange & Live Status page (/status) verified E2E.")


if __name__ == "__main__":
    main()
