"""55th Verification Suite: Third-Party Risk Management (TPRM) Subprocessor Registry, BAA/DPA Audit, PDF 1.4 & /tprm UI."""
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
from signalforge.tprm import SubprocessorRegistry


def _req(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Content-Length": str(len(body))} if body is not None else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def test_tprm_registry_fail_closed_audit_and_cli() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_dir = Path(tmp)
        db_path = tmp_dir / "tprm.sqlite3"
        pdf_out = tmp_dir / "schedule.pdf"

        reg = SubprocessorRegistry(db_path)
        try:
            reg.register_vendor("aws_eu", "AWS Frankfurt", category="cloud_infra", region="eu-central-1", dpa_signed=True, baa_signed=True, soc2_status="certified", risk_tier="LOW")
            reg.register_vendor("shadow_ai", "Unvetted AI Vendor", category="ai_inference", region="us-east-1", dpa_signed=False, baa_signed=False, soc2_status="pending", risk_tier="HIGH")

            # Fail-closed audit catches missing DPA, missing BAA, high-risk missing SOC2, and EU region mismatch!
            aud_fail = reg.audit_compliance(required_region="eu-central-1", require_baa=True, require_dpa=True)
            assert aud_fail["passed"] is False and aud_fail["verdict"] == "NON_COMPLIANT"
            assert aud_fail["violations_count"] == 4

            # Suspend non-compliant vendor -> audit passes cleanly!
            reg.suspend_vendor("shadow_ai", reason="Failed EU GDPR & HIPAA BAA review")
            aud_ok = reg.audit_compliance(required_region="eu-central-1", require_baa=True, require_dpa=True)
            assert aud_ok["passed"] is True and aud_ok["verdict"] == "COMPLIANT"
            assert len(aud_ok["audit_sha256"]) == 64
        finally:
            reg.close()

        # CLI audit (exit 0) + export-pdf check
        p_aud = subprocess.run(
            [sys.executable, "-m", "signalforge", "tprm", "audit", str(db_path), "--region", "eu-central-1", "--require-baa"],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert p_aud.returncode == 0 and json.loads(p_aud.stdout)["verdict"] == "COMPLIANT"

        p_pdf = subprocess.run(
            [sys.executable, "-m", "signalforge", "tprm", "export-pdf", str(db_path), "--out-pdf", str(pdf_out)],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert p_pdf.returncode == 0 and pdf_out.is_file() and pdf_out.read_bytes().startswith(b"%PDF-1.4")


def test_live_tprm_console_and_403_audit() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_raw = _req(port, "GET", "/tprm")
            assert st == 200 and b"Subprocessor &amp; TPRM Risk Register" in html_raw

            # Register vendor without BAA -> audit with require_baa=True returns 403!
            _req(port, "POST", "/api/tprm/register", {"vendor_id": "mail_relay", "name": "Mail Relay", "region": "us-east-1", "dpa_signed": True, "baa_signed": False})
            st_fail, fail_raw = _req(port, "POST", "/api/tprm/audit", {"require_baa": True, "require_dpa": True})
            assert st_fail == 403 and json.loads(fail_raw.decode("utf-8"))["verdict"] == "NON_COMPLIANT"

            # Suspend vendor -> audit returns 200 COMPLIANT!
            _req(port, "POST", "/api/tprm/suspend", {"vendor_id": "mail_relay", "reason": "No BAA"})
            st_ok, ok_raw = _req(port, "POST", "/api/tprm/audit", {"require_baa": True, "require_dpa": True})
            assert st_ok == 200 and json.loads(ok_raw.decode("utf-8"))["verdict"] == "COMPLIANT"

            st_pdf, pdf_raw = _req(port, "POST", "/api/tprm/schedule.pdf", {})
            assert st_pdf == 200 and pdf_raw.startswith(b"%PDF-1.4")
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_tprm_registry_fail_closed_audit_and_cli()
    test_live_tprm_console_and_403_audit()
    print("[PASS] 55th Suite: TPRM Subprocessor Registry, BAA/DPA Audit, PDF 1.4 & Live /tprm Console verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
