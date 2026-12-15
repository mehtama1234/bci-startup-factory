"""42nd Verification Suite: 1-Command Atomic Enterprise Tenant Onboarding, Welcome Kit ZIP & Live /onboard Wizard."""
from __future__ import annotations

import http.client
import io
import json
import subprocess
import sys
import tempfile
import threading
import zipfile
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from products.unified_fleet_server import build_unified_fleet_server
from signalforge.core import TenantStore
from signalforge.outbox import EventOutbox
from signalforge.retention import get_legal_hold


def _req(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Content-Length": str(len(body))} if body is not None else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def test_cli_atomic_enterprise_onboarding() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_dir = Path(tmp)
        db_path = tmp_dir / "enterprise.sqlite3"
        welcome_zip = tmp_dir / "welcome_kit.zip"

        proc = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "onboard", str(db_path),
                "--org", "Meridian Clinical Partners",
                "--email", "ciso@meridianclinical.org",
                "--plan", "enterprise",
                "--webhook-url", "http://127.0.0.1:9999/hooks",
                "--legal-hold",
                "--out-zip", str(welcome_zip),
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, proc.stderr + proc.stdout
        res = json.loads(proc.stdout)
        assert res["ok"] is True
        assert res["schema"] == "signalforge.enterprise_onboarding.v1"
        assert res["tenant_id"].startswith("org_meridian_clinical_partners_")
        assert res["plan_id"] == "enterprise"
        assert res["audit_chain_valid"] is True
        assert len(res["onboarding_receipt_sha256"]) == 64

        # Verify persisted user auth, scoped X-API-Key, legal hold, and outbox event
        store = TenantStore(db_path)
        try:
            auth_user = store.authenticate_user("ciso@meridianclinical.org", res["temporary_password"])
            assert auth_user is not None and auth_user["tenant_id"] == res["tenant_id"]
            key_claims = store.verify_api_key(res["api_key"])
            assert key_claims is not None and key_claims["tenant_id"] == res["tenant_id"]
            ch = store.verify_audit_chain(res["tenant_id"])
            assert ch["chain_valid"] is True and ch["entries_verified"] == 1
        finally:
            store.close()

        assert get_legal_hold(db_path, res["tenant_id"])["legal_hold_active"] is True

        ob = EventOutbox(db_path)
        try:
            assert ob.metrics()["pending"] == 1
        finally:
            ob.close()

        # Verify Welcome Kit ZIP (must not leak raw api_key or temporary_password!)
        assert welcome_zip.is_file()
        with zipfile.ZipFile(welcome_zip, "r") as zf:
            names = set(zf.namelist())
            for expected in (
                "ONBOARDING_SUMMARY.json",
                "QUICKSTART_CURL_AND_SDK.md",
                "SOC2_CONTROL_MATRIX.md",
                "21_CFR_PART_11_TRACEABILITY.md",
                "POSTGRES_RLS_SCHEMA.sql",
                "MANIFEST_SHA256.json",
            ):
                assert expected in names, f"Missing {expected} in welcome kit ZIP"
            summary_raw = zf.read("ONBOARDING_SUMMARY.json").decode("utf-8")
            assert res["temporary_password"] not in summary_raw
            assert res["api_key"] not in summary_raw


def test_live_onboard_wizard_and_bundle_endpoint() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_raw = _req(port, "GET", "/onboard")
            assert st == 200
            assert b"1-Click Enterprise Tenant Onboarding" in html_raw

            st, prov_raw = _req(
                port,
                "POST",
                "/api/onboard/provision",
                {
                    "org_name": "Helios Surgical Systems",
                    "admin_email": "vp_qa@heliossurgical.io",
                    "plan_id": "pro",
                    "enable_legal_hold": True,
                },
            )
            assert st == 200
            prov = json.loads(prov_raw.decode("utf-8"))
            assert prov["ok"] is True
            assert prov["audit_chain_valid"] is True

            st, zip_raw = _req(
                port,
                "POST",
                "/api/onboard/bundle.zip",
                {
                    "org_name": "Apex Medical Group",
                    "admin_email": "sec@apexmed.org",
                    "plan_id": "enterprise",
                },
            )
            assert st == 200
            with zipfile.ZipFile(io.BytesIO(zip_raw), "r") as zf:
                assert "ONBOARDING_SUMMARY.json" in zf.namelist()
                assert "MANIFEST_SHA256.json" in zf.namelist()
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_cli_atomic_enterprise_onboarding()
    test_live_onboard_wizard_and_bundle_endpoint()
    print("[PASS] 42nd Suite: 1-Command Atomic Enterprise Tenant Onboarding, Welcome Kit ZIP & Live /onboard Wizard verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
