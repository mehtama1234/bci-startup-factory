"""40th Verification Suite: Transactional Event Outbox & DLQ Replay Engine + Public Cryptographic Trust Center (/trust)."""
from __future__ import annotations

import http.client
import json
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict, List

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from products.unified_fleet_server import build_unified_fleet_server
from signalforge.keys import KeyRing
from signalforge.outbox import EventOutbox


def _get(port: int, path: str) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    conn.request("GET", path)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def test_outbox_idempotency_backoff_dlq_and_signed_replay() -> None:
    received: List[Dict[str, Any]] = []
    receiver_state = {"fail_mode": True}

    class _WebhookReceiver(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            clen = int(self.headers.get("Content-Length", "0") or "0")
            body = self.rfile.read(clen)
            if receiver_state["fail_mode"]:
                self.send_response(503)
                self.end_headers()
                self.wfile.write(b"downstream_erp_unavailable")
                return
            received.append(
                {
                    "body": body,
                    "event_id": self.headers.get("X-SignalForge-Event-Id", ""),
                    "idempotency_key": self.headers.get("X-SignalForge-Idempotency-Key", ""),
                    "signature": self.headers.get("X-SignalForge-Signature", ""),
                }
            )
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"ok":true}')

        def log_message(self, format: str, *args: Any) -> None:
            return

    rx_srv = HTTPServer(("127.0.0.1", 0), _WebhookReceiver)
    rx_port = rx_srv.server_address[1]
    rx_thread = threading.Thread(target=rx_srv.serve_forever, daemon=True)
    rx_thread.start()

    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            db_path = Path(tmp) / "outbox.sqlite3"
            kr = KeyRing(db_path)
            ob = EventOutbox(db_path)
            try:
                # 1. Idempotent enqueue (same key -> deduplicated)
                target_url = f"http://127.0.0.1:{rx_port}/hook"
                e1 = ob.enqueue("org_ob", "run.completed", target_url, {"run_id": "run_40", "verdict": "PASS"}, idempotency_key="idem_40", max_attempts=2)
                e1_dup = ob.enqueue("org_ob", "run.completed", target_url, {"run_id": "run_40", "verdict": "PASS"}, idempotency_key="idem_40", max_attempts=2)
                assert e1["deduplicated"] is False
                assert e1_dup["deduplicated"] is True
                assert e1_dup["event_id"] == e1["event_id"]

                # 2. Attempt 1 during 503 outage -> retrying with exponential backoff
                now = time.time()
                b1 = ob.process_batch(keyring=kr, now_ts=now + 1.0, base_backoff_sec=2.0)
                assert b1["retried"] == 1 and b1["dead_lettered"] == 0

                # 3. Attempt 2 after backoff window during continued 503 -> dead_letter (DLQ)
                b2 = ob.process_batch(keyring=kr, now_ts=now + 10.0, base_backoff_sec=2.0)
                assert b2["dead_lettered"] == 1
                m_dlq = ob.metrics()
                assert m_dlq["dead_letter"] == 1 and m_dlq["delivered"] == 0

                # 4. Downstream receiver recovers; operator replays DLQ event via CLI!
                receiver_state["fail_mode"] = False
            finally:
                ob.close()
                kr.close()

            proc_rp = subprocess.run(
                [sys.executable, "-m", "signalforge", "outbox", "replay", str(db_path), "--event-id", e1["event_id"]],
                cwd=str(FACTORY_ROOT),
                capture_output=True,
                text=True,
            )
            assert proc_rp.returncode == 0, proc_rp.stderr + proc_rp.stdout
            assert json.loads(proc_rp.stdout)["status"] == "pending"

            proc_pr = subprocess.run(
                [sys.executable, "-m", "signalforge", "outbox", "process", str(db_path)],
                cwd=str(FACTORY_ROOT),
                capture_output=True,
                text=True,
            )
            assert proc_pr.returncode == 0, proc_pr.stderr + proc_pr.stdout
            pr_out = json.loads(proc_pr.stdout)
            assert pr_out["delivered"] == 1

            # 5. Verify receiver got the payload AND KeyRing HMAC-SHA256 signature verifies!
            assert len(received) == 1
            kr2 = KeyRing(db_path)
            try:
                assert kr2.verify_webhook(received[0]["body"], received[0]["signature"]) is True
                assert received[0]["idempotency_key"] == "idem_40"
            finally:
                kr2.close()
    finally:
        rx_srv.shutdown()
        rx_srv.server_close()


def test_public_trust_center_and_signed_report() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_raw = _get(port, "/trust")
            assert st == 200
            assert b"Public Cryptographic Trust Center" in html_raw

            st, rep_raw = _get(port, "/api/trust/report.json")
            assert st == 200
            assert b'"secret"' not in rep_raw
            rep = json.loads(rep_raw.decode("utf-8"))
            assert rep["ok"] is True
            assert rep["schema"] == "signalforge.trust_attestation.v1"
            assert rep["fleet"]["total_services"] >= 46
            assert rep["hash_chain"]["chain_valid"] is True
            assert rep["outbox"]["schema"] == "signalforge.outbox_metrics.v1"
            assert len(rep["attestation_sha256"]) == 64
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_outbox_idempotency_backoff_dlq_and_signed_replay()
    test_public_trust_center_and_signed_report()
    print("[PASS] 40th Suite: Transactional Event Outbox/DLQ Replay & Public Cryptographic Trust Center (/trust) verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
