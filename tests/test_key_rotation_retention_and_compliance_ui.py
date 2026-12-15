"""39th Verification Suite: Zero-Downtime Key Rotation Ring, Legal-Hold Retention Archival & Signal Desk /compliance UI."""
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
from signalforge.keys import KeyRing
from signalforge.retention import get_legal_hold, run_retention_sweep


def _req(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Content-Length": str(len(body))} if body is not None else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def test_zero_downtime_key_rotation_and_revocation() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        db_path = Path(tmp) / "keys.sqlite3"
        kr = KeyRing(db_path)
        try:
            meta1 = kr.public_jwks_metadata()
            kid1_jwt = meta1["active_kids"]["jwt"]
            kid1_wh = meta1["active_kids"]["webhook"]

            # Sign with Key 1
            tok1 = kr.sign_jwt({"sub": "ciso@acme.io", "tenant_id": "org_1", "role": "admin"})
            wh_payload = b'{"event":"run.completed","run_id":"run_123"}'
            wh_sig1 = kr.sign_webhook(wh_payload)
            assert wh_sig1["kid"] == kid1_wh
            assert kr.verify_jwt(tok1)["_verified_kid"] == kid1_jwt
            assert kr.verify_webhook(wh_payload, wh_sig1["signature"]) is True

            # Zero-downtime rotation: Key 1 -> grace, Key 2 -> active
            rot_jwt = kr.rotate_key("jwt")
            rot_wh = kr.rotate_key("webhook")
            kid2_jwt = rot_jwt["new_active_kid"]
            kid2_wh = rot_wh["new_active_kid"]
            assert kid2_jwt != kid1_jwt
            assert kid1_jwt in rot_jwt["grace_kids"]

            tok2 = kr.sign_jwt({"sub": "ciso@acme.io", "tenant_id": "org_1", "role": "admin"})
            wh_sig2 = kr.sign_webhook(wh_payload)

            # Both grace Key 1 and active Key 2 verify cleanly (zero downtime!)
            assert kr.verify_jwt(tok1)["_verified_kid"] == kid1_jwt
            assert kr.verify_jwt(tok2)["_verified_kid"] == kid2_jwt
            assert kr.verify_webhook(wh_payload, wh_sig1["signature"]) is True
            assert kr.verify_webhook(wh_payload, wh_sig2["signature"]) is True

            # Instant revocation of Key 1 -> fail closed immediately while Key 2 keeps working
            kr.revoke_key(kid1_jwt)
            kr.revoke_key(kid1_wh)
            assert kr.verify_jwt(tok1) is None, "Revoked JWT key must fail closed!"
            assert kr.verify_webhook(wh_payload, wh_sig1["signature"]) is False, "Revoked webhook key must fail closed!"
            assert kr.verify_jwt(tok2)["_verified_kid"] == kid2_jwt
            assert kr.verify_webhook(wh_payload, wh_sig2["signature"]) is True

            # Public metadata must never leak raw secrets
            pub_json = json.dumps(kr.public_jwks_metadata())
            assert '"secret"' not in pub_json
        finally:
            kr.close()

        # CLI keys list + rotate check
        proc = subprocess.run(
            [sys.executable, "-m", "signalforge", "keys", "list", str(db_path)],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, proc.stderr + proc.stdout
        cli_meta = json.loads(proc.stdout)
        assert cli_meta["schema"] == "signalforge.jwks_hygiene.v1"
        assert cli_meta["revoked_count"] == 2


def test_legal_hold_and_retention_archival() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_dir = Path(tmp)
        db_path = tmp_dir / "tenant_ret.sqlite3"
        archive_dir = tmp_dir / "cold_archives"

        store = TenantStore(db_path)
        try:
            for idx in range(1, 4):
                store.record_run("org_ret", "qa@acme.io", f"check_{idx}", {"i": idx}, {"ok": True}, True)
        finally:
            store.close()

        # Enable legal hold via CLI
        proc_hold = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "retention", "hold", str(db_path),
                "--tenant", "org_ret", "--state", "enable", "--reason", "FDA Inspection Hold 2026",
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert proc_hold.returncode == 0, proc_hold.stderr + proc_hold.stdout
        assert get_legal_hold(db_path, "org_ret")["legal_hold_active"] is True

        # Fail-closed guard: retention sweep must refuse under active legal hold
        blocked = False
        try:
            run_retention_sweep(db_path, "org_ret", max_age_days=0.0, archive_dir=archive_dir)
        except PermissionError as exc:
            blocked = "tenant_under_legal_hold" in str(exc)
        assert blocked, "Retention sweep MUST fail closed while legal hold is active!"

        # Release legal hold via CLI & run retention sweep via CLI
        proc_rel = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "retention", "hold", str(db_path),
                "--tenant", "org_ret", "--state", "disable", "--reason", "Inspection closed",
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert proc_rel.returncode == 0, proc_rel.stderr + proc_rel.stdout

        proc_sw = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "retention", "sweep", str(db_path),
                "--tenant", "org_ret", "--days", "0", "--archive-dir", str(archive_dir),
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert proc_sw.returncode == 0, proc_sw.stderr + proc_sw.stdout
        sw = json.loads(proc_sw.stdout)
        assert sw["ok"] is True
        assert sw["archived_count"] == 3
        assert sw["pruned_count"] == 3
        assert len(sw["archive_sha256"]) == 64

        azip = Path(sw["archive_zip"])
        assert azip.is_file()
        with zipfile.ZipFile(azip, "r") as zf:
            names = set(zf.namelist())
            assert "archived_runs.json" in names
            assert "RETENTION_ARCHIVE_MANIFEST_SHA256.json" in names
            archived_rows = json.loads(zf.read("archived_runs.json").decode("utf-8"))
            assert len(archived_rows) == 3

        store2 = TenantStore(db_path)
        try:
            assert len(store2.list_runs("org_ret")) == 0
        finally:
            store2.close()


def test_live_compliance_console_and_jwks() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_raw = _req(port, "GET", "/compliance")
            assert st == 200
            assert b"Cryptographic Compliance" in html_raw

            st, jwks_raw = _req(port, "GET", "/.well-known/signalforge-jwks.json")
            assert st == 200
            jwks = json.loads(jwks_raw.decode("utf-8"))
            assert jwks["schema"] == "signalforge.jwks_hygiene.v1"
            assert "jwt" in jwks["active_kids"]
            assert b'"secret"' not in jwks_raw

            st, rot_raw = _req(port, "POST", "/api/compliance/rotate-key", {"purpose": "jwt"})
            assert st == 200
            rot = json.loads(rot_raw.decode("utf-8"))
            assert rot["ok"] is True
            assert rot["new_active_kid"] != jwks["active_kids"]["jwt"]

            st, ch_raw = _req(port, "POST", "/api/compliance/verify-chain", {})
            assert st == 200
            ch = json.loads(ch_raw.decode("utf-8"))
            assert ch["ok"] is True
            assert ch["all_chains_valid"] is True
            assert ch["total_entries_verified"] >= 1

            st, zip_raw = _req(port, "POST", "/api/compliance/download-pack.zip", {})
            assert st == 200
            with zipfile.ZipFile(io.BytesIO(zip_raw), "r") as zf:
                names = set(zf.namelist())
                for expected in (
                    "SOC2_CONTROL_MATRIX.md",
                    "21_CFR_PART_11_TRACEABILITY.md",
                    "DATA_RETENTION_AND_PURGE_POLICY.md",
                    "POSTGRES_RLS_SCHEMA.sql",
                    "MANIFEST_SHA256.json",
                ):
                    assert expected in names, f"Missing {expected} in compliance pack ZIP"
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_zero_downtime_key_rotation_and_revocation()
    test_legal_hold_and_retention_archival()
    test_live_compliance_console_and_jwks()
    print("[PASS] 39th Suite: Zero-Downtime Key Rotation Ring, Legal-Hold Retention Archival & Signal Desk /compliance UI verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
