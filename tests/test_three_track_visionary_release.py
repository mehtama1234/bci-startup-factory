"""49th Verification Suite: 3-Track Visionary Release (5-Vertical signalforge-kit + CISA KEV/Cloud Deploy + Governed POST /mcp)."""
from __future__ import annotations

import http.client
import json
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_live_cve_feed import fetch_cisa_kev_catalog, scan_sbom_against_kev
from products.unified_fleet_server import build_unified_fleet_server


def _post_json(port: int, path: str, payload: dict) -> tuple[int, dict]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = json.dumps(payload).encode("utf-8")
    conn.request("POST", path, body=body, headers={"Content-Type": "application/json", "Content-Length": str(len(body))})
    resp = conn.getresponse()
    raw = resp.read().decode("utf-8")
    conn.close()
    return resp.status, json.loads(raw)


def test_track1_signalforge_kit_5_verticals_and_docs() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        kit_dir = Path(tmp) / "signalforge-kit"
        proc = subprocess.run(
            [sys.executable, str(FACTORY_ROOT / "scripts" / "export_signalforge_kit_repo.py"), "--out", str(kit_dir)],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, proc.stderr + proc.stdout
        out = json.loads(proc.stdout)
        assert out["ok"] is True
        assert Path(out["target_dir"]).resolve() == kit_dir.resolve()
        assert len(out["starters"]) == 5
        for slug in ("finaudit-desk", "medreg-check", "iot-telemetry-qc", "biotrial-vault", "robosafe-gate"):
            assert (kit_dir / "examples" / slug / "app.py").is_file()
        assert (kit_dir / "docs" / "index.html").is_file()
        assert (kit_dir / "pyproject.toml").is_file()
        assert (kit_dir / ".github" / "workflows" / "ci.yml").is_file()


def test_track2_cisa_kev_feed_and_cloud_deploy_bundle() -> None:
    cat = fetch_cisa_kev_catalog(live=False)
    assert cat["ok"] is True and len(cat["feed_sha256"]) == 64
    assert cat["embedded_rules_count"] >= 6

    bad_scan = scan_sbom_against_kev([{"name": "mbedTLS", "version": "2.16.0"}, {"name": "FreeRTOS", "version": "10.2.0"}])
    assert bad_scan["passed"] is False
    assert len(bad_scan["cisa_kev_hits"]) == 2
    assert bad_scan["cisa_kev_hits"][0]["cve_id"] == "CVE-2021-36476"

    clean_scan = scan_sbom_against_kev([{"name": "mbedTLS", "version": "3.6.1"}, {"name": "FreeRTOS", "version": "11.1.0"}])
    assert clean_scan["passed"] is True and len(clean_scan["cisa_kev_hits"]) == 0

    deploy_dir = FACTORY_ROOT / "deploy" / "cloud-flagships"
    for fn in ("Dockerfile.flagships", "render.yaml", "fly.toml", "README.md"):
        assert (deploy_dir / fn).is_file(), f"Missing cloud deploy artifact: {fn}"


def test_track3_verifiable_governed_mcp_runtime() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            # 1. Configure Agent Policy & EU Residency Policy
            _post_json(
                port,
                "/api/agent-guard/policy",
                {"agent_id": "eu_reg_bot", "tenant_id": "org_eu_med", "allowed_tools": ["holdings_neuroreg_sbom_audit", "holdings_status_summary"], "max_cost_cents_per_window": 100},
            )
            _post_json(
                port,
                "/api/residency/assign",
                {"tenant_id": "org_eu_med", "primary_region": "eu-central-1", "framework": "GDPR_EU_MDR", "cross_border_export_allowed": False},
            )

            # 2. Disallowed tool via POST /mcp -> JSON-RPC -32003 fail closed!
            _, err_pol = _post_json(
                port,
                "/mcp",
                {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"agent_id": "eu_reg_bot", "name": "holdings_market_radar", "arguments": {}}},
            )
            assert err_pol["error"]["code"] == -32003

            # 3. Cross-border residency violation via POST /mcp -> JSON-RPC -32004 fail closed!
            _, err_res = _post_json(
                port,
                "/mcp",
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "agent_id": "eu_reg_bot",
                        "tenant_id": "org_eu_med",
                        "target_region": "us-east-1",
                        "name": "holdings_status_summary",
                        "arguments": {},
                    },
                },
            )
            assert err_res["error"]["code"] == -32004

            # 4. Require four-eyes approval without approval_request_id -> JSON-RPC -32005 fail closed!
            _, err_apr = _post_json(
                port,
                "/mcp",
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "agent_id": "eu_reg_bot",
                        "tenant_id": "org_eu_med",
                        "target_region": "eu-central-1",
                        "require_approval": True,
                        "name": "holdings_neuroreg_sbom_audit",
                        "arguments": {},
                    },
                },
            )
            assert err_apr["error"]["code"] == -32005

            # 5. Obtain 2-of-2 four-eyes approval & execute governed SBOM audit with PII scrubbing + CISA KEV scan!
            _, cr = _post_json(
                port,
                "/api/approvals/request",
                {"tenant_id": "org_eu_med", "action_type": "mcp_sbom_audit", "target_resource": "rc4", "requester": "eu_reg_bot", "required_approvers": 2},
            )
            apr_id = cr["request_id"]
            _post_json(port, "/api/approvals/vote", {"request_id": apr_id, "approver": "qa@eu.med", "decision": "approve"})
            _post_json(port, "/api/approvals/vote", {"request_id": apr_id, "approver": "ciso@eu.med", "decision": "approve"})

            _, ok_mcp = _post_json(
                port,
                "/mcp",
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "agent_id": "eu_reg_bot",
                        "tenant_id": "org_eu_med",
                        "target_region": "eu-central-1",
                        "require_approval": True,
                        "approval_request_id": apr_id,
                        "name": "holdings_neuroreg_sbom_audit",
                        "arguments": {
                            "patient_name": "Max Mustermann",
                            "sbom_json": {"bomFormat": "CycloneDX", "specVersion": "1.5", "components": [{"name": "mbedTLS", "version": "2.16.0"}], "vulnerabilities": []},
                        },
                    },
                },
            )
            payload = json.loads(ok_mcp["result"]["content"][0]["text"])
            assert payload["cisa_kev_scan"]["passed"] is False
            assert payload["_governance"]["residency_verified"] is True
            assert payload["_governance"]["approval_verified"] is True
            assert payload["_governance"]["pii_redactions"] >= 1
            assert len(payload["_governance"]["invocation_sha256"]) == 64
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_track1_signalforge_kit_5_verticals_and_docs()
    test_track2_cisa_kev_feed_and_cloud_deploy_bundle()
    test_track3_verifiable_governed_mcp_runtime()
    print("[PASS] 49th Suite: All 3 Visionary Tracks (5-Vertical Kit + CISA KEV/Cloud Deploy + Governed POST /mcp) verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
