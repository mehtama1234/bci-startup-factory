"""48th Verification Suite: Fail-Closed Multi-Region Data Sovereignty Router, PDF 1.4 Certificates & Live /residency UI."""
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
from signalforge.residency import DataResidencyRouter


def _req(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Content-Length": str(len(body))} if body is not None else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def test_residency_sovereignty_fail_closed_and_cli() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_dir = Path(tmp)
        db_path = tmp_dir / "residency.sqlite3"
        pdf_out = tmp_dir / "eu_cert.pdf"

        # 1. Pin EU tenant via CLI
        p_asg = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "residency", "assign", str(db_path),
                "--tenant", "org_berlin_clinic", "--region", "eu-central-1", "--framework", "GDPR_EU_MDR",
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert p_asg.returncode == 0, p_asg.stderr + p_asg.stdout
        asg = json.loads(p_asg.stdout)
        assert asg["primary_region"] == "eu-central-1" and len(asg["policy_sha256"]) == 64

        dr = DataResidencyRouter(db_path)
        try:
            # 2. In-region write allowed
            w_ok = dr.validate_operation("org_berlin_clinic", "eu-central-1", operation="write")
            assert w_ok["allowed"] is True

            # 3. Cross-region write MUST fail closed!
            w_blk = dr.validate_operation("org_berlin_clinic", "us-east-1", operation="write")
            assert w_blk["allowed"] is False
            assert w_blk["deny_reason"] == "residency_violation_unauthorized_region"

            # 4. Cross-border export MUST fail closed when prohibited!
            x_blk = dr.validate_operation("org_berlin_clinic", "us-east-1", operation="export")
            assert x_blk["allowed"] is False
            assert x_blk["deny_reason"] == "cross_border_export_prohibited"

            # 5. Unpinned tenant fails closed!
            u_blk = dr.validate_operation("org_unknown", "eu-central-1", operation="write")
            assert u_blk["allowed"] is False
            assert u_blk["deny_reason"] == "tenant_residency_policy_missing"

            summ = dr.summary()
            assert summ["allowed_checks"] == 1 and summ["blocked_violations"] == 3
        finally:
            dr.close()

        # 6. CLI export-pdf check
        p_pdf = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "residency", "export-pdf", str(db_path),
                "--tenant", "org_berlin_clinic", "--out-pdf", str(pdf_out),
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert p_pdf.returncode == 0 and pdf_out.is_file() and pdf_out.read_bytes().startswith(b"%PDF-1.4")


def test_live_residency_console_and_403_enforcement() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_raw = _req(port, "GET", "/residency")
            assert st == 200
            assert b"Multi-Region Residency &amp; Cross-Border Router" in html_raw

            st, a_raw = _req(
                port,
                "POST",
                "/api/residency/assign",
                {"tenant_id": "org_eu_1", "primary_region": "eu-central-1", "framework": "GDPR_EU_MDR", "cross_border_export_allowed": False},
            )
            assert st == 200 and json.loads(a_raw.decode("utf-8"))["ok"] is True

            # In-region write -> 200
            st_ok, _ = _req(port, "POST", "/api/residency/validate", {"tenant_id": "org_eu_1", "target_region": "eu-central-1", "operation": "write"})
            assert st_ok == 200

            # Cross-border export -> 403 fail closed!
            st_blk, blk_raw = _req(port, "POST", "/api/residency/validate", {"tenant_id": "org_eu_1", "target_region": "us-east-1", "operation": "export"})
            assert st_blk == 403 and json.loads(blk_raw.decode("utf-8"))["deny_reason"] == "cross_border_export_prohibited"

            # Signed PDF 1.4 Residency Certificate
            st_pdf, pdf_raw = _req(port, "POST", "/api/residency/certificate.pdf", {"tenant_id": "org_eu_1"})
            assert st_pdf == 200 and pdf_raw.startswith(b"%PDF-1.4")
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_residency_sovereignty_fail_closed_and_cli()
    test_live_residency_console_and_403_enforcement()
    print("[PASS] 48th Suite: Fail-Closed Multi-Region Data Sovereignty Router, PDF 1.4 Certificates & /residency UI verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
