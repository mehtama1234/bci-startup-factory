"""53rd Verification Suite: 1-Command 7-Stage Ephemeral Enterprise Sandbox Proof CLI & Live /sandbox UI."""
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


def _req(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Content-Length": str(len(body))} if body is not None else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def test_cli_7_stage_sandbox_proof() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "signalforge", "sandbox", "run", "--org", "Aurora MedTech EU", "--region", "eu-central-1"],
        cwd=str(FACTORY_ROOT),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    res = json.loads(proc.stdout)
    assert res["ok"] is True
    assert res["verdict"] == "ALL_7_STAGES_VERIFIED"
    assert res["stages_passed"] == 7 and res["stages_total"] == 7
    assert len(res["scenario_sha256"]) == 64


def test_live_sandbox_ui_and_api() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_raw = _req(port, "GET", "/sandbox")
            assert st == 200 and b"1-Click 7-Stage Enterprise Scenario Runner" in html_raw

            st, run_raw = _req(port, "POST", "/api/sandbox/run-scenario", {"org_name": "Helios Clinical", "region": "us-east-1"})
            assert st == 200
            d = json.loads(run_raw.decode("utf-8"))
            assert d["ok"] is True and d["stages_passed"] == 7 and len(d["scenario_sha256"]) == 64
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_cli_7_stage_sandbox_proof()
    test_live_sandbox_ui_and_api()
    print("[PASS] 53rd Suite: 1-Command 7-Stage Ephemeral Enterprise Sandbox Proof CLI & Live /sandbox UI verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
