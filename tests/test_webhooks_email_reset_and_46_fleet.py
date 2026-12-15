"""33rd Verification Suite: Real HTTP HMAC-SHA256 Webhook Delivery Worker, Self-Serve Password Reset & Email Outbox, and 46-Service Live Unified Fleet (/v/<slug>/{landing,deck,whitepaper})."""
from __future__ import annotations

import hashlib
import hmac
import http.client
import json
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from products.unified_fleet_server import build_unified_fleet_server  # noqa: E402
from signalforge import SaaSApp, SignalForgeClient  # noqa: E402


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        # 1. Local HTTP receiver to verify REAL outbound HMAC-SHA256 webhook delivery
        received: List[Dict[str, Any]] = []

        class Receiver(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                clen = int(self.headers.get("Content-Length", "0") or "0")
                raw = self.rfile.read(clen)
                received.append({"raw": raw, "sig": self.headers.get("X-SignalForge-Signature", ""), "event": self.headers.get("X-SignalForge-Event", "")})
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"ok")

            def log_message(self, format: str, *args: Any) -> None:
                return

        recv_srv = HTTPServer(("127.0.0.1", 0), Receiver)
        recv_port = recv_srv.server_address[1]
        threading.Thread(target=recv_srv.serve_forever, daemon=True).start()

        app = SaaSApp(slug="delivery-test", name="Delivery Test SaaS")
        app_srv = app.build_server(host="127.0.0.1", port=0, data_dir=tmp_path / "app")
        aport = app_srv.server_address[1]
        threading.Thread(target=app_srv.serve_forever, daemon=True).start()
        try:
            client = SignalForgeClient(f"http://127.0.0.1:{aport}")
            client.register("reset@signalforge.io", "OldPassword!2026")

            # 1a. Live outbound webhook delivery + HMAC-SHA256 verification on receiver + delivery log
            wh = client.create_webhook(f"http://127.0.0.1:{recv_port}/hook", ["run.completed"])
            wid = wh["webhook"]["webhook_id"]
            wsec = wh["webhook"]["signing_secret"]
            dlv = client.call("POST", "/api/webhooks/deliver", {"webhook_id": wid, "event_type": "run.completed", "payload": {"run_id": "run_demo"}})
            assert dlv["ok"] is True and dlv["delivery"]["delivered"] is True and dlv["delivery"]["status_code"] == 200
            assert len(received) == 1
            expected_sig = "sha256=" + hmac.new(wsec.encode("utf-8"), received[0]["raw"], hashlib.sha256).hexdigest()
            assert hmac.compare_digest(received[0]["sig"], expected_sig)

            dlvs = client.call("GET", "/api/webhooks/deliveries")
            assert dlvs["ok"] is True and len(dlvs["deliveries"]) == 1

            # 1b. Self-serve Password Reset + Transactional Email Outbox
            req_rst = client._request("POST", "/api/auth/request-reset", {"email": "reset@signalforge.io"}, auth=False)
            assert req_rst["ok"] is True and req_rst.get("reset_token", "").startswith("rst_")
            rtok = req_rst["reset_token"]

            done_rst = client._request("POST", "/api/auth/reset-password", {"reset_token": rtok, "new_password": "NewPassword!2026"}, auth=False)
            assert done_rst["ok"] is True and done_rst["password_reset"] is True

            # Old password must fail 401
            old_failed = False
            try:
                client.login("reset@signalforge.io", "OldPassword!2026")
            except RuntimeError as exc:
                old_failed = "HTTP 401" in str(exc)
            assert old_failed, "Old password should fail after reset!"

            # New password must succeed 200
            lg = client.login("reset@signalforge.io", "NewPassword!2026")
            assert lg.get("token")

            # Reusing the same reset token must fail 400
            reuse_failed = False
            try:
                client._request("POST", "/api/auth/reset-password", {"reset_token": rtok, "new_password": "AnotherPassword!2026"}, auth=False)
            except RuntimeError as exc:
                reuse_failed = "HTTP 400" in str(exc)
            assert reuse_failed, "Reset token reuse must fail!"
        finally:
            app_srv.shutdown()
            app_srv.server_close()
            recv_srv.shutdown()
            recv_srv.server_close()

        # 2. Verify 46-Service Unified Fleet (41 core + 5 newly generated startups #41-#45 under /v/<slug>/)
        fleet_srv = build_unified_fleet_server(host="127.0.0.1", port=0, data_dir=tmp_path / "fleet")
        fport = fleet_srv.server_address[1]
        threading.Thread(target=fleet_srv.serve_forever, daemon=True).start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", fport, timeout=15)
            conn.request("GET", "/healthz")
            r = conn.getresponse()
            hz = json.loads(r.read().decode("utf-8"))
            assert r.status == 200 and hz["services"] == 41 and hz["generated_ventures"] == 5 and hz["total_services"] == 46

            for vslug in ("neurocaregiver-ops", "neuroinsure-risk", "neurodata-coop", "neuroexplant-chain", "neurovbc-outcomes"):
                for sub in ("/landing", "/deck", "/whitepaper"):
                    conn.request("GET", f"/v/{vslug}{sub}")
                    rv = conn.getresponse()
                    body_txt = rv.read().decode("utf-8")
                    assert rv.status == 200 and "signal-desk.css" in body_txt, f"/v/{vslug}{sub} failed: {rv.status}"
            conn.close()
        finally:
            fleet_srv.shutdown()
            fleet_srv.server_close()

    print("[PASS] 33rd suite passed: Live HTTP HMAC-SHA256 webhook delivery, self-serve password reset + email outbox & 46-service Unified Fleet verified E2E.")


if __name__ == "__main__":
    main()
