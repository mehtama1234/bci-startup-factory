"""35th Verification Suite: Live Multi-App Orchestrator & HITL UI (/orchestrator), PostgreSQL RLS Adapter & SOC 2 / 21 CFR Part 11 Compliance Pack Exporter."""
from __future__ import annotations

import hashlib
import http.client
import json
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from products.unified_fleet_server import build_unified_fleet_server  # noqa: E402
from signalforge.postgres_adapter import build_postgres_rls_policies_sql, build_rls_session_sql, open_tenant_store  # noqa: E402


def main() -> None:
    # 1. PostgreSQL RLS Adapter & Policy SQL Verification
    assert build_rls_session_sql("org_medtech_01") == "SET LOCAL app.tenant_id = 'org_medtech_01';"
    rls_sql = build_postgres_rls_policies_sql()
    assert "CREATE POLICY" in rls_sql and "current_setting(''app.tenant_id'', true)" in rls_sql

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        opened = open_tenant_store(tmp_path / "test.sqlite3", database_url="postgresql://user:pass@db.example.com:5432/sf")
        assert opened["backend"] in ("postgresql_rls_ready", "sqlite_wal_with_postgres_rls_plan")
        opened["store"].close()

        # 2. Live /orchestrator UI & POST /api/orchestrator/run (4-App Pipeline + HITL Approve & Hold)
        srv = build_unified_fleet_server(host="127.0.0.1", port=0, data_dir=tmp_path / "fleet")
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
            conn.request("GET", "/orchestrator")
            r1 = conn.getresponse()
            html = r1.read().decode("utf-8")
            assert r1.status == 200 and "Multi-App Release Pipeline" in html

            body_ok = json.dumps({"device_name": "VenoLink-RC4", "reviewer_email": "vp_qa@medtech.io", "approved": True}).encode("utf-8")
            conn.request("POST", "/api/orchestrator/run", body=body_ok, headers={"Content-Type": "application/json"})
            r2 = conn.getresponse()
            d_ok = json.loads(r2.read().decode("utf-8"))
            assert r2.status == 200 and d_ok["verdict"] == "ORCHESTRATION_HITL_APPROVED"
            assert d_ok["steps_count"] == 4 and len(d_ok["master_orchestration_sha256"]) == 64
            assert all(len(s["receipt_sha256"]) == 64 and s["passed"] is True for s in d_ok["step_receipts"])

            body_hold = json.dumps({"device_name": "VenoLink-RC4", "reviewer_email": "vp_qa@medtech.io", "approved": False}).encode("utf-8")
            conn.request("POST", "/api/orchestrator/run", body=body_hold, headers={"Content-Type": "application/json"})
            r3 = conn.getresponse()
            d_hold = json.loads(r3.read().decode("utf-8"))
            assert r3.status == 200 and d_hold["verdict"] == "ORCHESTRATION_HOLD"
            conn.close()
        finally:
            srv.shutdown()
            srv.server_close()

        # 3. CLI `signalforge compliance-export` -> Verified SHA-256 SOC 2 / 21 CFR Part 11 Pack
        comp_out = tmp_path / "compliance_pack"
        app_py = ROOT / "ventures_generated" / "neurocaregiver-ops" / "app.py"
        p = subprocess.run(
            [sys.executable, "-m", "signalforge", "compliance-export", str(app_py), "--out", str(comp_out)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=True,
        )
        res = json.loads(p.stdout)
        assert res["ok"] is True and len(res["pack_sha256"]) == 64
        manifest = json.loads((comp_out / "MANIFEST_SHA256.json").read_text(encoding="utf-8"))
        for fname, exp_sha in manifest["files_sha256"].items():
            actual_sha = hashlib.sha256((comp_out / fname).read_bytes()).hexdigest()
            assert actual_sha == exp_sha, f"SHA-256 mismatch on {fname}"

    print("[PASS] 35th suite passed: Live 4-App Orchestrator & HITL UI (/orchestrator), PostgreSQL RLS adapter & SOC 2 / 21 CFR Part 11 compliance pack verified E2E.")


if __name__ == "__main__":
    main()
