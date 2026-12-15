"""46th Verification Suite: Unified Enterprise Control Plane Readiness Evaluator, `signalforge doctor` CLI & /control-plane UI."""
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
from signalforge.control_plane import evaluate_control_plane_readiness
from signalforge.incidents import IncidentStore


def _req(port: int, method: str, path: str) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    conn.request(method, path)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def test_doctor_healthy_vs_degraded_and_cli() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_dir = Path(tmp)
        data_dir = tmp_dir / "data"
        pdf_out = tmp_dir / "readiness.pdf"

        # 1. Healthy baseline via CLI `signalforge doctor` -> 100/100 Grade A+ + PDF 1.4
        proc = subprocess.run(
            [sys.executable, "-m", "signalforge", "doctor", str(data_dir), "--min-score", "95", "--out-pdf", str(pdf_out)],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, proc.stderr + proc.stdout
        rep = json.loads(proc.stdout)
        assert rep["readiness_score_100"] == 100
        assert rep["grade"] == "A+"
        assert rep["pillars_passed"] == 8 and rep["pillars_total"] == 8
        assert len(rep["readiness_sha256"]) == 64
        assert pdf_out.is_file() and pdf_out.read_bytes().startswith(b"%PDF-1.4")

        # 2. Inject open SEV-1 incident -> score MUST drop deterministically & flag Incident pillar FAIL!
        inc = IncidentStore(data_dir / "fleet_incidents.sqlite3")
        try:
            inc.open_incident("Production database latency spike", severity="SEV-1", commander="sre@acme.io")
        finally:
            inc.close()

        degraded = evaluate_control_plane_readiness(data_dir)
        assert degraded["readiness_score_100"] == 85
        assert degraded["pillars_passed"] == 7
        inc_check = [c for c in degraded["checks"] if "Incident Command" in c["pillar"]][0]
        assert inc_check["status"] == "FAIL" and inc_check["points"] == 0


def test_live_control_plane_console_and_pdf() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_raw = _req(port, "GET", "/control-plane")
            assert st == 200
            assert b"Executive Readiness &amp; Governance Mission Control" in html_raw

            st, json_raw = _req(port, "GET", "/api/control-plane/readiness.json")
            assert st == 200
            rep = json.loads(json_raw.decode("utf-8"))
            assert rep["ok"] is True
            assert rep["readiness_score_100"] == 100
            assert rep["grade"] == "A+"

            st, pdf_raw = _req(port, "POST", "/api/control-plane/readiness.pdf")
            assert st == 200
            assert pdf_raw.startswith(b"%PDF-1.4")
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_doctor_healthy_vs_degraded_and_cli()
    test_live_control_plane_console_and_pdf()
    print("[PASS] 46th Suite: Unified Enterprise Control Plane Readiness, `signalforge doctor` CLI & /control-plane UI verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
