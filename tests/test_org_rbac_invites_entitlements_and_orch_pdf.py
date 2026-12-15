"""36th Verification Suite: Multi-User Org Invites, Strict RBAC (403), Plan-Tier Quota Gating (402 -> Stripe Upgrade Unlock) & Master HITL Orchestrator PDF 1.4 / SHA-256 ZIP Exports."""
from __future__ import annotations

import hashlib
import hmac
import http.client
import io
import json
import sys
import tempfile
import threading
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from products.unified_fleet_server import build_unified_fleet_server  # noqa: E402
from signalforge import SaaSApp, SignalForgeClient  # noqa: E402


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        # 1. Test Multi-User Org Invites, Strict RBAC (403) & Plan-Tier Quota Gating (402 -> Stripe Unlock)
        app = SaaSApp(slug="rbac-quota-test", name="RBAC Quota SaaS")
        srv = app.build_server(host="127.0.0.1", port=0, data_dir=tmp_path / "rbac")
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            # Register Founder on FREE tier (max_api_keys = 1)
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
            conn.request("POST", "/api/auth/register", body=json.dumps({"email": "ceo@org.io", "password": "Founder!2026", "role": "founder", "tier": "free"}).encode("utf-8"), headers={"Content-Type": "application/json"})
            r_reg = conn.getresponse()
            reg = json.loads(r_reg.read().decode("utf-8"))
            assert r_reg.status == 201
            tid = reg["user"]["tenant_id"]
            founder_tok = reg["token"]

            founder = SignalForgeClient(f"http://127.0.0.1:{port}")
            founder._token = founder_tok

            # 1a. Invite a viewer into the same org
            inv = founder.call("POST", "/api/org/invites", {"email": "auditor@org.io", "role": "viewer"})
            inv_tok = inv["invite"]["invite_token"]
            assert inv_tok.startswith("inv_")

            acc = founder._request("POST", "/api/org/invites/accept", {"invite_token": inv_tok, "password": "Auditor!2026"}, auth=False)
            assert acc["ok"] is True and acc["user"]["tenant_id"] == tid and acc["user"]["role"] == "viewer"

            members = founder.call("GET", "/api/org/members")
            assert len(members["members"]) == 2

            # 1b. Viewer can read run history (200), but gets 403 on admin routes!
            viewer = SignalForgeClient(f"http://127.0.0.1:{port}")
            viewer._token = acc["token"]
            assert viewer.run_history()["ok"] is True

            for method, path, body in [
                ("POST", "/api/keys", {"label": "Illegal"}),
                ("POST", "/api/org/invites", {"email": "x@org.io", "role": "viewer"}),
                ("DELETE", "/api/tenant/purge", None),
            ]:
                blocked_403 = False
                try:
                    viewer.call(method, path, body)
                except RuntimeError as exc:
                    blocked_403 = "HTTP 403" in str(exc)
                assert blocked_403, f"Viewer must get 403 on {method} {path}"

            # 1c. Free tier quota: 1st API key succeeds (201), 2nd API key fails 402 Payment Required!
            k1 = founder.create_api_key("Key-1")
            assert k1["ok"] is True
            hit_402 = False
            try:
                founder.create_api_key("Key-2-Blocked")
            except RuntimeError as exc:
                hit_402 = "HTTP 402" in str(exc)
            assert hit_402, "2nd API key on free tier must return 402 Payment Required!"

            # 1d. Stripe webhook upgrades org to PRO -> 2nd API key now succeeds!
            wh_sec = "whsec_rbac-quota-test_dev"
            ev = {"type": "checkout.session.completed", "data": {"object": {"id": "cs_pro", "tenant_id": tid, "plan_id": "rbac-quota-test_pro", "customer_email": "ceo@org.io"}}}
            raw_ev = json.dumps(ev).encode("utf-8")
            sig = hmac.new(wh_sec.encode("utf-8"), raw_ev, hashlib.sha256).hexdigest()
            conn.request("POST", "/api/billing/webhook", body=raw_ev, headers={"Content-Type": "application/json", "X-Stripe-Signature": sig})
            r_wh = conn.getresponse()
            r_wh.read()
            assert r_wh.status == 200

            ent = founder.call("GET", "/api/org/entitlements")
            assert ent["entitlements"]["tier"] == "pro" and ent["entitlements"]["limits"]["max_api_keys"] == 10
            k2 = founder.create_api_key("Key-2-Unlocked")
            assert k2["ok"] is True
            conn.close()
        finally:
            srv.shutdown()
            srv.server_close()

        # 2. Test Master HITL Orchestrator PDF 1.4 & SHA-256 ZIP Exports on Unified Fleet Server
        fsrv = build_unified_fleet_server(host="127.0.0.1", port=0, data_dir=tmp_path / "fleet")
        fport = fsrv.server_address[1]
        threading.Thread(target=fsrv.serve_forever, daemon=True).start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", fport, timeout=15)
            payload = json.dumps({"device_name": "VenoLink-RC5", "reviewer_email": "vp_qa@medtech.io", "approved": True}).encode("utf-8")
            conn.request("POST", "/api/orchestrator/export.pdf", body=payload, headers={"Content-Type": "application/json"})
            r_pdf = conn.getresponse()
            pdf_raw = r_pdf.read()
            assert r_pdf.status == 200 and "application/pdf" in (r_pdf.getheader("Content-Type") or "")
            assert pdf_raw.startswith(b"%PDF-1.4") and pdf_raw.endswith(b"%%EOF\n")

            conn.request("POST", "/api/orchestrator/export.zip", body=payload, headers={"Content-Type": "application/json"})
            r_zip = conn.getresponse()
            zip_raw = r_zip.read()
            assert r_zip.status == 200 and "application/zip" in (r_zip.getheader("Content-Type") or "")
            zf = zipfile.ZipFile(io.BytesIO(zip_raw))
            manifest = json.loads(zf.read("MANIFEST_SHA256.json").decode("utf-8"))
            for fn in ("report.pdf", "audit_result.json", "EXECUTIVE_SUMMARY.md"):
                assert manifest["files_sha256"][fn] == hashlib.sha256(zf.read(fn)).hexdigest()
            conn.close()
        finally:
            fsrv.shutdown()
            fsrv.server_close()

    print("[PASS] 36th suite passed: Multi-user org invites, strict RBAC (403), plan quota gating (402 -> Stripe Pro unlock) & Master HITL PDF 1.4 / ZIP exports verified E2E.")


if __name__ == "__main__":
    main()
