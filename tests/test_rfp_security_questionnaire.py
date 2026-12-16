"""56th Verification Suite: Enterprise Security Questionnaire (SIG/CAIQ) Auto-Responder, Signed Binder ZIP & Live /rfp UI."""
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
from signalforge.attestation import verify_signed_zip, verify_signed_zip_bytes


def _req(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Content-Length": str(len(body))} if body is not None else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def test_rfp_truth_in_evidence_and_cli_binder() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        zip_out = Path(tmp) / "rfp_binder.zip"
        questions = [
            "How do you handle SSO authentication and RBAC?",
            "Can you enforce EU GDPR data residency?",
            "Do you provide 24/7 underwater submarine escort?",
        ]
        p = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "rfp", "answer",
                "--org", "Mayo Security Review",
                "--questions-json", json.dumps(questions),
                "--out-zip", str(zip_out),
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert p.returncode == 0, p.stderr + p.stdout
        res = json.loads(p.stdout)
        assert res["ok"] is True
        assert res["questions_total"] == 3
        assert res["auto_answered_verified"] == 2
        assert res["manual_review_required"] == 1
        assert res["answers"][2]["status"] == "MANUAL_REVIEW_REQUIRED"
        assert len(res["response_sha256"]) == 64

        # Universal attestation verifier MUST verify the generated binder ZIP!
        v = verify_signed_zip(zip_out)
        assert v["verified"] is True and v["verdict"] == "VERIFIED" and v["files_checked"] == 3


def test_live_rfp_console_and_binder_endpoint() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_raw = _req(port, "GET", "/rfp")
            assert st == 200 and b"Enterprise RFP Auto-Responder" in html_raw

            st, bk_raw = _req(port, "GET", "/api/rfp/bank")
            assert st == 200 and len(json.loads(bk_raw.decode("utf-8"))["questions"]) == 8

            st, ans_raw = _req(
                port,
                "POST",
                "/api/rfp/answer",
                {"prospect_org": "Cleveland Clinic", "questions": ["Do you support 21 CFR Part 11 audit trail?", "Unmapped custom legal clause?"]},
            )
            assert st == 200
            ans = json.loads(ans_raw.decode("utf-8"))
            assert ans["auto_answered_verified"] == 1 and ans["manual_review_required"] == 1

            st, zip_raw = _req(port, "POST", "/api/rfp/binder.zip", {"prospect_org": "Cleveland Clinic"})
            assert st == 200
            v = verify_signed_zip_bytes(zip_raw)
            assert v["verified"] is True and v["verdict"] == "VERIFIED"
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_rfp_truth_in_evidence_and_cli_binder()
    test_live_rfp_console_and_binder_endpoint()
    print("[PASS] 56th Suite: Enterprise Security RFP Auto-Responder, Signed Evidence Binder & Live /rfp UI verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
