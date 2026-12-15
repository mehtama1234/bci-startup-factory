"""50th Verification Suite: Universal Cryptographic Artifact Verifier (Backup, Retention, Welcome Kit) & Live /attestation UI."""
from __future__ import annotations

import base64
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
from signalforge.attestation import verify_signed_zip, verify_signed_zip_bytes
from signalforge.backup import create_verified_backup
from signalforge.core import TenantStore
from signalforge.onboarding import provision_enterprise_tenant
from signalforge.retention import run_retention_sweep


def _req(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Content-Length": str(len(body))} if body is not None else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def _tamper_zip_entry(zip_bytes: bytes, target_entry: str) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for name in zin.namelist():
            data = bytearray(zin.read(name))
            if name == target_entry and data:
                data[-1] ^= 0xFF
            zout.writestr(name, bytes(data))
    return out.getvalue()


def test_universal_verifier_across_all_archive_types_and_cli() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_dir = Path(tmp)
        db_path = tmp_dir / "prod.sqlite3"

        # 1. Create Welcome Kit ZIP (MANIFEST_SHA256.json)
        wk_zip = tmp_dir / "welcome.zip"
        onb = provision_enterprise_tenant(db_path, "Veritas Bio", "ciso@veritasbio.org", plan_id="enterprise", out_zip=wk_zip)
        v_wk = verify_signed_zip(wk_zip)
        assert v_wk["verified"] is True and v_wk["verdict"] == "VERIFIED" and v_wk["files_checked"] >= 5

        # Tamper 1 byte in ONBOARDING_SUMMARY.json -> fail closed!
        t_wk = verify_signed_zip_bytes(_tamper_zip_entry(wk_zip.read_bytes(), "ONBOARDING_SUMMARY.json"))
        assert t_wk["verified"] is False and t_wk["verdict"] == "TAMPER_DETECTED"

        # 2. Create Hot WAL Backup ZIP (BACKUP_MANIFEST_SHA256.json)
        bk_zip = tmp_dir / "backup.zip"
        create_verified_backup(db_path, bk_zip)
        v_bk = verify_signed_zip(bk_zip)
        assert v_bk["verified"] is True and v_bk["verdict"] == "VERIFIED"

        t_bk = verify_signed_zip_bytes(_tamper_zip_entry(bk_zip.read_bytes(), "snapshot.sqlite3"))
        assert t_bk["verified"] is False and t_bk["verdict"] == "TAMPER_DETECTED"

        # 3. Create Retention Cold Archive ZIP (RETENTION_ARCHIVE_MANIFEST_SHA256.json)
        ret = run_retention_sweep(db_path, onb["tenant_id"], max_age_days=0.0, archive_dir=tmp_dir / "archives")
        ret_zip = Path(ret["archive_zip"])
        v_ret = verify_signed_zip(ret_zip)
        assert v_ret["verified"] is True and v_ret["verdict"] == "VERIFIED"

        t_ret = verify_signed_zip_bytes(_tamper_zip_entry(ret_zip.read_bytes(), "archived_runs.json"))
        assert t_ret["verified"] is False and t_ret["verdict"] == "TAMPER_DETECTED"

        # 4. CLI `signalforge attest verify-zip` (exit 0 on genuine, exit 1 on tampered)
        p_ok = subprocess.run([sys.executable, "-m", "signalforge", "attest", "verify-zip", str(wk_zip)], cwd=str(FACTORY_ROOT), capture_output=True, text=True)
        assert p_ok.returncode == 0 and json.loads(p_ok.stdout)["verdict"] == "VERIFIED"

        tampered_path = tmp_dir / "tampered.zip"
        tampered_path.write_bytes(_tamper_zip_entry(bk_zip.read_bytes(), "snapshot.sqlite3"))
        p_bad = subprocess.run([sys.executable, "-m", "signalforge", "attest", "verify-zip", str(tampered_path)], cwd=str(FACTORY_ROOT), capture_output=True, text=True)
        assert p_bad.returncode == 1 and json.loads(p_bad.stdout)["verdict"] == "TAMPER_DETECTED"

        # 5. CLI `signalforge attest snapshot`
        p_snap = subprocess.run([sys.executable, "-m", "signalforge", "attest", "snapshot", str(tmp_dir / "snap_data")], cwd=str(FACTORY_ROOT), capture_output=True, text=True)
        assert p_snap.returncode == 0
        snap = json.loads(p_snap.stdout)
        assert snap["grade"] == "A+" and len(snap["master_attestation_sha256"]) == 64


def test_live_attestation_console_and_api() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_dir = Path(tmp)
        srv = build_unified_fleet_server(port=0, data_dir=tmp_dir / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_raw = _req(port, "GET", "/attestation")
            assert st == 200 and b"Universal Dossier &amp; Backup Attestation Verifier" in html_raw

            st, m_raw = _req(port, "GET", "/api/attestation/master.json")
            assert st == 200
            m = json.loads(m_raw.decode("utf-8"))
            assert m["ok"] is True and len(m["master_attestation_sha256"]) == 64

            # Generate genuine welcome kit ZIP & verify via HTTP 200
            wk_zip = tmp_dir / "live_wk.zip"
            provision_enterprise_tenant(tmp_dir / "live_onb.sqlite3", "Live Org", "ciso@live.org", out_zip=wk_zip)
            genuine_b64 = base64.b64encode(wk_zip.read_bytes()).decode("ascii")
            st_ok, ok_raw = _req(port, "POST", "/api/attestation/verify-zip", {"zip_base64": genuine_b64})
            assert st_ok == 200 and json.loads(ok_raw.decode("utf-8"))["verdict"] == "VERIFIED"

            # Tamper 1 byte & verify HTTP 422 TAMPER_DETECTED!
            bad_b64 = base64.b64encode(_tamper_zip_entry(wk_zip.read_bytes(), "ONBOARDING_SUMMARY.json")).decode("ascii")
            st_bad, bad_raw = _req(port, "POST", "/api/attestation/verify-zip", {"zip_base64": bad_b64})
            assert st_bad == 422 and json.loads(bad_raw.decode("utf-8"))["verdict"] == "TAMPER_DETECTED"
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_universal_verifier_across_all_archive_types_and_cli()
    test_live_attestation_console_and_api()
    print("[PASS] 50th Suite: Universal Cryptographic Artifact Verifier (Welcome Kit, Backup, Retention) & /attestation UI verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
