"""38th Verification Suite: Zero-Downtime Cryptographic Backup & DR + Fleet-Wide Unified POST /mcp."""
from __future__ import annotations

import http.client
import json
import subprocess
import sys
import tempfile
import threading
import zipfile
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from signalforge.backup import create_verified_backup, restore_verified_backup
from signalforge.core import TenantStore
from products.unified_fleet_server import build_unified_fleet_server


def _post_json(port: int, path: str, payload: dict) -> tuple[int, dict]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = json.dumps(payload).encode("utf-8")
    conn.request("POST", path, body=body, headers={"Content-Type": "application/json", "Content-Length": str(len(body))})
    resp = conn.getresponse()
    raw = resp.read().decode("utf-8")
    conn.close()
    return resp.status, json.loads(raw)


def test_backup_dr_and_tamper_fail_closed() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        db_path = tmp_dir / "prod_tenant.sqlite3"
        store = TenantStore(db_path)
        try:
            for idx in range(1, 4):
                store.record_run(
                    tenant_id="org_dr_test",
                    actor="qa_lead@neuroforge.io",
                    workflow=f"audit_step_{idx}",
                    arguments={"step": idx, "device": "VenoLink-RC4"},
                    result={"verdict": "PASS", "step": idx},
                    passed=True,
                )
            chain_before = store.verify_audit_chain("org_dr_test")
            assert chain_before["chain_valid"] is True, chain_before
            assert chain_before["entries_verified"] == 3, chain_before

            # Run hot online backup WHILE store connection is still open!
            backup_zip = tmp_dir / "backups" / "prod_snapshot.zip"
            proc_bk = subprocess.run(
                [sys.executable, "-m", "signalforge", "backup", str(db_path), "--out", str(backup_zip)],
                cwd=str(FACTORY_ROOT),
                capture_output=True,
                text=True,
            )
            assert proc_bk.returncode == 0, proc_bk.stderr + proc_bk.stdout
        finally:
            store.close()
        bk_out = json.loads(proc_bk.stdout)
        assert bk_out["ok"] is True
        assert bk_out["schema"] == "signalforge.dr_backup_manifest.v1"
        assert len(bk_out["snapshot_sha256"]) == 64
        assert backup_zip.is_file()

        # Verify manifest inside ZIP
        with zipfile.ZipFile(backup_zip, "r") as zf:
            names = set(zf.namelist())
            assert "snapshot.sqlite3" in names
            assert "BACKUP_MANIFEST_SHA256.json" in names

        # Tamper 1 byte in snapshot.sqlite3 and verify fail-closed restore rejection
        tampered_zip = tmp_dir / "backups" / "tampered_snapshot.zip"
        with zipfile.ZipFile(backup_zip, "r") as zin, zipfile.ZipFile(tampered_zip, "w", zipfile.ZIP_DEFLATED) as zout:
            manifest_bytes = zin.read("BACKUP_MANIFEST_SHA256.json")
            snap_bytes = bytearray(zin.read("snapshot.sqlite3"))
            snap_bytes[-1] ^= 0xFF
            zout.writestr("BACKUP_MANIFEST_SHA256.json", manifest_bytes)
            zout.writestr("snapshot.sqlite3", bytes(snap_bytes))

        tamper_rejected = False
        try:
            restore_verified_backup(tampered_zip, tmp_dir / "should_not_exist.sqlite3")
        except ValueError as exc:
            tamper_rejected = "backup_integrity_check_failed_sha256_mismatch" in str(exc)
        assert tamper_rejected, "Tampered backup ZIP must fail closed!"
        assert not (tmp_dir / "should_not_exist.sqlite3").exists()

        # Restore genuine backup via CLI and verify hash-chained audit ledger survived intact
        restored_db = tmp_dir / "restored" / "prod_restored.sqlite3"
        proc_rs = subprocess.run(
            [sys.executable, "-m", "signalforge", "restore", str(backup_zip), "--to", str(restored_db)],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert proc_rs.returncode == 0, proc_rs.stderr + proc_rs.stdout
        rs_out = json.loads(proc_rs.stdout)
        assert rs_out["ok"] is True
        assert rs_out["integrity_verified"] is True
        assert rs_out["snapshot_sha256"] == bk_out["snapshot_sha256"]

        restored_store = TenantStore(restored_db)
        try:
            chain_after = restored_store.verify_audit_chain("org_dr_test")
            assert chain_after["chain_valid"] is True, chain_after
            assert chain_after["entries_verified"] == 3, chain_after
            assert chain_after["head_chain_sha256"] == chain_before["head_chain_sha256"]
        finally:
            restored_store.close()


def test_fleet_wide_unified_mcp_endpoint() -> None:
    srv = build_unified_fleet_server(port=0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        # 1. MCP initialize
        st, init_res = _post_json(port, "/mcp", {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        assert st == 200
        assert init_res["result"]["serverInfo"]["name"] == "neuroforge-holdings-fleet-46"

        # 2. MCP tools/list
        st, list_res = _post_json(port, "/mcp", {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        assert st == 200
        tool_names = [tool["name"] for tool in list_res["result"]["tools"]]
        assert len(tool_names) == 6, tool_names
        for expected in (
            "holdings_list_startups",
            "holdings_status_summary",
            "holdings_run_orchestrator",
            "holdings_neuroreg_sbom_audit",
            "holdings_signalqc_eeg_audit",
            "holdings_market_radar",
        ):
            assert expected in tool_names, f"Missing MCP tool: {expected}"

        # 3. MCP tools/call -> holdings_run_orchestrator
        st, orch_res = _post_json(
            port,
            "/mcp",
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "holdings_run_orchestrator", "arguments": {"device_name": "VenoLink-MCP-RC5", "approved": True}},
            },
        )
        assert st == 200
        orch_payload = json.loads(orch_res["result"]["content"][0]["text"])
        assert orch_payload["ok"] is True
        assert orch_payload["verdict"] == "ORCHESTRATION_HITL_APPROVED"
        assert len(orch_payload["neuroreg_receipt_sha256"]) == 64

        # 4. MCP tools/call -> holdings_neuroreg_sbom_audit with vulnerable unlisted mbedTLS 2.16.0
        st, sbom_res = _post_json(
            port,
            "/mcp",
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "holdings_neuroreg_sbom_audit",
                    "arguments": {
                        "sbom_json": {
                            "bomFormat": "CycloneDX",
                            "specVersion": "1.5",
                            "components": [{"name": "mbedTLS", "version": "2.16.0"}],
                            "vulnerabilities": [],
                        }
                    },
                },
            },
        )
        assert st == 200
        sbom_payload = json.loads(sbom_res["result"]["content"][0]["text"])
        assert sbom_payload["all_passed"] is False, f"Expected fail-closed on vulnerable mbedTLS 2.16.0: {sbom_payload}"

        # 5. MCP tools/call -> holdings_market_radar
        st, radar_res = _post_json(
            port,
            "/mcp",
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "holdings_market_radar", "arguments": {}}},
        )
        assert st == 200
        radar_payload = json.loads(radar_res["result"]["content"][0]["text"])
        assert radar_payload["schema"] == "neuroforge.market_signal_radar.v1"
        assert len(radar_payload["ranked_opportunities"]) >= 5
        assert len(radar_payload["radar_sha256"]) == 64
    finally:
        srv.shutdown()
        srv.server_close()


def main() -> int:
    test_backup_dr_and_tamper_fail_closed()
    test_fleet_wide_unified_mcp_endpoint()
    print("[PASS] 38th Suite: Zero-Downtime Cryptographic Backup/DR & Fleet-Wide Unified POST /mcp verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
