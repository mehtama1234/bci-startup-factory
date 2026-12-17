"""51st Verification Suite: Autonomous Regulatory Sentinel, Signed Compliance Pack Registry & External Release Kit."""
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

from products.unified_fleet_server import build_unified_fleet_server
from signalforge.approvals import ApprovalGateStore
from signalforge.attestation import verify_signed_zip_bytes
from signalforge.flags import FeatureFlagStore
from signalforge.incidents import IncidentStore
from signalforge.outbox import EventOutbox
from signalforge.sentinel import run_sentinel_cycle


def _req(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Content-Length": str(len(body))} if body is not None else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def test_autonomous_sentinel_closed_loop_containment() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        data_dir = Path(tmp) / "sentinel_data"

        # 1. Clean cycle -> no containment triggered
        clean = run_sentinel_cycle(data_dir, tenant_id="org_clean")
        assert clean["ok"] is True
        assert clean["containment_triggered"] is False
        assert clean["actions_triggered_count"] == 0

        # 2. Seed an enabled canary flag, then trigger Sentinel with a CRITICAL finding!
        ff = FeatureFlagStore(data_dir / "fleet_flags.sqlite3")
        try:
            ff.set_flag("auto_deploy_v2", enabled=True, rollout_pct=100)
        finally:
            ff.close()

        alert_res = run_sentinel_cycle(
            data_dir,
            tenant_id="org_med",
            findings=[{"severity": "CRITICAL", "title": "CISA KEV CVE-2021-36476 in mbedTLS 2.16.0"}],
            affected_flag_key="auto_deploy_v2",
            webhook_url="http://127.0.0.1:9999/sentinel-hook",
        )
        assert alert_res["containment_triggered"] is True
        assert alert_res["actions_triggered_count"] == 5
        assert alert_res["actions"]["incident_opened"] is not None
        assert alert_res["actions"]["capa_created"] is not None
        assert alert_res["actions"]["kill_switch_tripped"] == "auto_deploy_v2"
        assert alert_res["actions"]["approval_requested"] is not None
        assert alert_res["actions"]["outbox_alert_enqueued"] is not None
        assert len(alert_res["sentinel_cycle_sha256"]) == 64

        # Verify all 4 downstream engines actually persisted state!
        ff2 = FeatureFlagStore(data_dir / "fleet_flags.sqlite3")
        try:
            ev = ff2.evaluate("auto_deploy_v2", "org_med")
            assert ev["active"] is False and ev["reason"] == "kill_switch_active"
        finally:
            ff2.close()

        inc = IncidentStore(data_dir / "fleet_incidents.sqlite3")
        try:
            d = inc.get_incident(alert_res["actions"]["incident_opened"])
            assert d["severity"] == "SEV-1" and len(d["capas"]) == 1
        finally:
            inc.close()

        ag = ApprovalGateStore(data_dir / "fleet_approvals.sqlite3")
        try:
            apr = ag.get_request(alert_res["actions"]["approval_requested"])
            assert apr["status"] == "pending" and apr["required_approvers"] == 2
        finally:
            ag.close()

        ob = EventOutbox(data_dir / "fleet_outbox.sqlite3")
        try:
            assert ob.metrics()["pending"] == 1
        finally:
            ob.close()


def test_signed_registry_cli_and_external_release_kit() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        out_dir = Path(tmp) / "eu_ai_act_pack"
        p_ls = subprocess.run([sys.executable, "-m", "signalforge", "registry", "list"], cwd=str(FACTORY_ROOT), capture_output=True, text=True)
        assert p_ls.returncode == 0
        cat = json.loads(p_ls.stdout)
        assert cat["packs_count"] == 5 and len(cat["catalog_sha256"]) == 64

        p_in = subprocess.run(
            [sys.executable, "-m", "signalforge", "registry", "install", "--pack-id", "eu-ai-act", "--out", str(out_dir)],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert p_in.returncode == 0
        inst = json.loads(p_in.stdout)
        assert inst["ok"] is True and (out_dir / "MANIFEST_SHA256.json").is_file()

    # Sync standalone signalforge-kit in an isolated temp dir & verify external launch release artifacts
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        kit_dir = Path(tmp) / "signalforge-kit"
        p_exp = subprocess.run(
            [sys.executable, str(FACTORY_ROOT / "scripts" / "export_signalforge_kit_repo.py"), "--out", str(kit_dir)],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert p_exp.returncode == 0, p_exp.stderr + p_exp.stdout
        for fn in ("LICENSE", "CHANGELOG.md", "LAUNCH_CHECKLIST.md", ".github/workflows/release-pypi.yml"):
            assert (kit_dir / fn).is_file(), f"Missing release artifact in signalforge-kit: {fn}"


def test_live_sentinel_and_registry_endpoints() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_s = _req(port, "GET", "/sentinel")
            assert st == 200 and b"Regulatory Sentinel" in html_s

            st, run_raw = _req(
                port,
                "POST",
                "/api/sentinel/run",
                {"tenant_id": "org_live", "affected_flag_key": "canary_x", "findings": [{"severity": "CRITICAL", "title": "KEV Hit"}]},
            )
            assert st == 200
            run_d = json.loads(run_raw.decode("utf-8"))
            assert run_d["containment_triggered"] is True and run_d["actions"]["kill_switch_tripped"] == "canary_x"

            st, html_r = _req(port, "GET", "/registry")
            assert st == 200 and b"Certified Compliance Pack Registry" in html_r

            st, pk_raw = _req(port, "GET", "/api/registry/packs")
            assert st == 200 and json.loads(pk_raw.decode("utf-8"))["packs_count"] == 5

            st, zip_raw = _req(port, "POST", "/api/registry/install.zip", {"pack_id": "hipaa-baa"})
            assert st == 200
            v = verify_signed_zip_bytes(zip_raw)
            assert v["verified"] is True and v["verdict"] == "VERIFIED"
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_autonomous_sentinel_closed_loop_containment()
    test_signed_registry_cli_and_external_release_kit()
    test_live_sentinel_and_registry_endpoints()
    print("[PASS] 51st Suite: Autonomous Sentinel, Signed Compliance Pack Registry & External Release Kit verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
