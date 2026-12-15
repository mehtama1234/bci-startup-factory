"""44th Verification Suite: Cryptographic Incident Command, CAPA Lifecycle, PDF 1.4 Postmortem & Live /incidents Console."""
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
from signalforge.incidents import IncidentStore


def _req(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Content-Length": str(len(body))} if body is not None else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def test_incident_capa_lifecycle_and_cli() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_dir = Path(tmp)
        db_path = tmp_dir / "incidents.sqlite3"
        pdf_out = tmp_dir / "postmortem.pdf"

        # 1. Open SEV-1 incident via CLI
        p_open = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "incidents", "open", str(db_path),
                "--title", "Webhook receiver 503 burst", "--severity", "SEV-1",
                "--service", "outbox-relay", "--actor", "sre_lead@acme.io",
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert p_open.returncode == 0, p_open.stderr + p_open.stdout
        inc = json.loads(p_open.stdout)
        inc_id = inc["incident_id"]
        assert inc["severity"] == "SEV-1" and inc["status"] == "investigating"
        assert len(inc["dossier_sha256"]) == 64

        # 2. Add CAPA via CLI
        p_capa = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "incidents", "capa", str(db_path),
                "--incident-id", inc_id, "--actor", "qa_dir@acme.io",
                "--message", "Add automated DLQ threshold alert at 5 events",
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert p_capa.returncode == 0, p_capa.stderr + p_capa.stdout
        capa_id = json.loads(p_capa.stdout)["capa_id"]

        # 3. Close CAPA & Resolve Incident via CLI
        p_cc = subprocess.run(
            [sys.executable, "-m", "signalforge", "incidents", "close-capa", str(db_path), "--capa-id", capa_id],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert p_cc.returncode == 0, p_cc.stderr + p_cc.stdout
        assert json.loads(p_cc.stdout)["status"] == "verified_closed"

        p_res = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "incidents", "update", str(db_path),
                "--incident-id", inc_id, "--status", "resolved",
                "--message", "Replayed DLQ events after receiver recovery",
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert p_res.returncode == 0, p_res.stderr + p_res.stdout
        resolved = json.loads(p_res.stdout)
        assert resolved["status"] == "resolved"
        assert resolved["mttr_seconds"] is not None and resolved["mttr_seconds"] >= 0.0
        assert len(resolved["timeline"]) == 2
        assert len(resolved["capas"]) == 1 and resolved["capas"][0]["status"] == "verified_closed"

        # 4. Export signed PDF 1.4 postmortem via CLI
        p_pdf = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "incidents", "export-pdf", str(db_path),
                "--incident-id", inc_id, "--out-pdf", str(pdf_out),
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert p_pdf.returncode == 0, p_pdf.stderr + p_pdf.stdout
        assert pdf_out.is_file() and pdf_out.read_bytes().startswith(b"%PDF-1.4")


def test_live_incidents_console_and_pdf_endpoint() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_raw = _req(port, "GET", "/incidents")
            assert st == 200
            assert b"Incident Command &amp; CAPA Console" in html_raw

            st, open_raw = _req(
                port,
                "POST",
                "/api/incidents/open",
                {"title": "Kill-switch drill on canary flag", "severity": "SEV-2", "commander": "ops@neuroforge.io"},
            )
            assert st == 200
            inc = json.loads(open_raw.decode("utf-8"))
            inc_id = inc["incident_id"]

            st, capa_raw = _req(
                port,
                "POST",
                "/api/incidents/capa",
                {"incident_id": inc_id, "owner": "qa@neuroforge.io", "action_text": "Document runbook step 4"},
            )
            assert st == 200 and json.loads(capa_raw.decode("utf-8"))["ok"] is True

            st, upd_raw = _req(
                port,
                "POST",
                "/api/incidents/update",
                {"incident_id": inc_id, "status": "resolved", "message": "Drill completed cleanly"},
            )
            assert st == 200 and json.loads(upd_raw.decode("utf-8"))["status"] == "resolved"

            st, pdf_raw = _req(port, "POST", "/api/incidents/export.pdf", {"incident_id": inc_id})
            assert st == 200 and pdf_raw.startswith(b"%PDF-1.4")
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_incident_capa_lifecycle_and_cli()
    test_live_incidents_console_and_pdf_endpoint()
    print("[PASS] 44th Suite: Cryptographic Incident Command, CAPA Lifecycle, PDF 1.4 Postmortem & Live /incidents Console verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
