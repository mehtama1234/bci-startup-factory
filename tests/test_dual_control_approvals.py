"""45th Verification Suite: Four-Eyes Dual-Control Approval Gates, Non-Self-Approval Guard, Certificates & /approvals UI."""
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


def _req(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Content-Length": str(len(body))} if body is not None else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def test_four_eyes_rules_and_cli() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_dir = Path(tmp)
        db_path = tmp_dir / "approvals.sqlite3"
        pdf_out = tmp_dir / "cert.pdf"

        ag = ApprovalGateStore(db_path)
        try:
            req = ag.request_approval(
                tenant_id="org_med",
                action_type="release_legal_hold",
                target_resource="org_med_ledger",
                requester="ops@med.org",
                required_approvers=2,
                rationale="Audit closed cleanly",
            )
            req_id = req["request_id"]
            assert req["status"] == "pending"

            # 1. Self-approval MUST fail closed!
            self_blocked = False
            try:
                ag.cast_vote(req_id, "ops@med.org", decision="approve")
            except PermissionError as exc:
                self_blocked = "self_approval_forbidden" in str(exc)
            assert self_blocked, "Self-approval must raise PermissionError!"

            # 2. First independent approver votes approve -> still pending (1/2)
            r1 = ag.cast_vote(req_id, "qa_dir@med.org", decision="approve", role="qa_director", comment="Verified closure memo")
            assert r1["status"] == "pending" and r1["approvals_received"] == 1

            # 3. Duplicate vote by same approver MUST fail!
            dup_blocked = False
            try:
                ag.cast_vote(req_id, "qa_dir@med.org", decision="approve")
            except ValueError as exc:
                dup_blocked = "duplicate_approver_vote" in str(exc)
            assert dup_blocked, "Duplicate vote must raise ValueError!"

            # 4. Second independent approver -> approved + 64-char certificate_sha256
            r2 = ag.cast_vote(req_id, "ciso@med.org", decision="approve", role="ciso", comment="Security sign-off")
            assert r2["status"] == "approved"
            assert len(r2["certificate_sha256"]) == 64

            v = ag.verify_certificate(req_id)
            assert v["certificate_valid"] is True and v["approvals_received"] == 2
        finally:
            ag.close()

        # 5. CLI verify + export-pdf
        p_vfy = subprocess.run(
            [sys.executable, "-m", "signalforge", "approvals", "verify", str(db_path), "--request-id", req_id],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert p_vfy.returncode == 0 and json.loads(p_vfy.stdout)["certificate_valid"] is True

        p_pdf = subprocess.run(
            [sys.executable, "-m", "signalforge", "approvals", "export-pdf", str(db_path), "--request-id", req_id, "--out-pdf", str(pdf_out)],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert p_pdf.returncode == 0 and pdf_out.is_file() and pdf_out.read_bytes().startswith(b"%PDF-1.4")


def test_live_approvals_console_and_403_self_approval() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_raw = _req(port, "GET", "/approvals")
            assert st == 200
            assert b"Policy-as-Code Approval Gates" in html_raw

            st, cr_raw = _req(
                port,
                "POST",
                "/api/approvals/request",
                {
                    "tenant_id": "org_pilot",
                    "action_type": "rotate_root_key",
                    "target_resource": "jwt_ring",
                    "requester": "sre@neuroforge.io",
                    "required_approvers": 2,
                },
            )
            assert st == 200
            rid = json.loads(cr_raw.decode("utf-8"))["request_id"]

            # Self-approval via HTTP must return 403!
            st_self, self_raw = _req(
                port,
                "POST",
                "/api/approvals/vote",
                {"request_id": rid, "approver": "sre@neuroforge.io", "decision": "approve"},
            )
            assert st_self == 403
            assert b"self_approval_forbidden" in self_raw

            # Two distinct approvers -> 200 approved
            st1, _ = _req(port, "POST", "/api/approvals/vote", {"request_id": rid, "approver": "qa@neuroforge.io", "decision": "approve"})
            st2, v2_raw = _req(port, "POST", "/api/approvals/vote", {"request_id": rid, "approver": "ciso@neuroforge.io", "decision": "approve"})
            assert st1 == 200 and st2 == 200
            assert json.loads(v2_raw.decode("utf-8"))["status"] == "approved"

            st_v, v_raw = _req(port, "POST", "/api/approvals/verify", {"request_id": rid})
            assert st_v == 200 and json.loads(v_raw.decode("utf-8"))["certificate_valid"] is True

            st_p, pdf_raw = _req(port, "POST", "/api/approvals/export.pdf", {"request_id": rid})
            assert st_p == 200 and pdf_raw.startswith(b"%PDF-1.4")
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_four_eyes_rules_and_cli()
    test_live_approvals_console_and_403_self_approval()
    print("[PASS] 45th Suite: Four-Eyes Dual-Control Approval Gates, Non-Self-Approval Guard & /approvals Console verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
