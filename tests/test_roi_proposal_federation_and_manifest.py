"""52nd Verification Suite: Enterprise ROI Proposal PDF, Zero-Trust Federation Exchange & Platform Manifest (20 Consoles)."""
from __future__ import annotations

import http.client
import json
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from products.unified_fleet_server import build_unified_fleet_server
from signalforge.federation import FederationLedger
from signalforge.roi_proposal import export_proposal_pdf, generate_enterprise_proposal


def _req(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Content-Length": str(len(body))} if body is not None else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def test_roi_proposal_and_cli() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        pdf_out = Path(tmp) / "proposal.pdf"
        p = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "proposal",
                "--org", "Meridian Surgical", "--engineers", "4", "--plan", "enterprise",
                "--frameworks", "soc2-type2,hipaa-baa,21-cfr-part-11", "--out-pdf", str(pdf_out),
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert p.returncode == 0, p.stderr + p.stdout
        prop = json.loads(p.stdout)
        assert prop["ok"] is True and len(prop["proposal_sha256"]) == 64
        assert prop["financials"]["net_year1_savings_usd"] > 0
        assert prop["financials"]["roi_multiple_x"] > 1.0
        assert pdf_out.is_file() and pdf_out.read_bytes().startswith(b"%PDF-1.4")


def test_zero_trust_federation_fail_closed_rules() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        db_path = Path(tmp) / "federation.sqlite3"
        fl = FederationLedger(db_path)
        try:
            fl.register_peer("peer_hospital", "St. Jude Network", allowed_scopes=["sbom_attestation"])
            issued = fl.issue_envelope(
                peer_id="peer_hospital",
                origin_org="NeuroForge OEM",
                scope="sbom_attestation",
                artifact_sha256="a" * 64,
                metadata={"device": "VenoLink-RC4"},
                ttl_seconds=120,
            )
            env = issued["envelope"]
            sig = issued["signature_hmac_sha256"]

            # 1. Valid verification
            v_ok = fl.verify_envelope(env, sig)
            assert v_ok["verified"] is True and v_ok["reason"] == "verified"

            # 2. Tampered artifact hash -> fail closed!
            bad_env = dict(env)
            bad_env["artifact_sha256"] = "b" * 64
            v_tamper = fl.verify_envelope(bad_env, sig)
            assert v_tamper["verified"] is False and v_tamper["reason"] == "hmac_signature_mismatch"

            # 3. Expired envelope -> fail closed!
            v_exp = fl.verify_envelope(env, sig, now_ts=time.time() + 500.0)
            assert v_exp["verified"] is False and v_exp["reason"] == "federation_envelope_expired"

            # 4. Revoked peer -> fail closed immediately!
            fl.revoke_peer("peer_hospital")
            v_rev = fl.verify_envelope(env, sig)
            assert v_rev["verified"] is False and v_rev["reason"] == "federation_peer_revoked"
        finally:
            fl.close()


def test_live_proposal_federation_and_platform_manifest() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            # Proposal UI + API + PDF
            st, html_p = _req(port, "GET", "/proposal")
            assert st == 200 and b"Enterprise ROI" in html_p
            st, pr_raw = _req(port, "POST", "/api/proposal/generate", {"org_name": "Acme Med", "engineers_saved": 2})
            assert st == 200 and json.loads(pr_raw.decode("utf-8"))["ok"] is True
            st, pdf_raw = _req(port, "POST", "/api/proposal/export.pdf", {"org_name": "Acme Med", "engineers_saved": 2})
            assert st == 200 and pdf_raw.startswith(b"%PDF-1.4")

            # Federation UI + register + issue + verify (200) + tampered verify (403)
            st, html_f = _req(port, "GET", "/federation")
            assert st == 200 and b"Zero-Trust Federation Ledger" in html_f
            st, _ = _req(port, "POST", "/api/federation/register", {"peer_id": "peer_cro", "org_name": "Global CRO", "allowed_scopes": ["compliance_receipt"]})
            assert st == 200
            st, iss_raw = _req(port, "POST", "/api/federation/issue", {"peer_id": "peer_cro", "scope": "compliance_receipt", "artifact_sha256": "f" * 64})
            assert st == 200
            iss = json.loads(iss_raw.decode("utf-8"))
            st_ok, _ = _req(port, "POST", "/api/federation/verify", {"envelope": iss["envelope"], "signature_hmac_sha256": iss["signature_hmac_sha256"]})
            assert st_ok == 200
            st_bad, _ = _req(port, "POST", "/api/federation/verify", {"envelope": iss["envelope"], "signature_hmac_sha256": "0" * 64})
            assert st_bad == 403

            # Unified Platform Discovery Manifest (20 consoles + 46 services + /mcp)
            st_m, m_raw = _req(port, "GET", "/api/platform/manifest.json")
            assert st_m == 200
            man = json.loads(m_raw.decode("utf-8"))
            assert man["ok"] is True
            assert man["total_services"] >= 46
            assert man["consoles_count"] >= 20
            assert "/federation" in man["consoles"] and "/proposal" in man["consoles"]
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_roi_proposal_and_cli()
    test_zero_trust_federation_fail_closed_rules()
    test_live_proposal_federation_and_platform_manifest()
    print("[PASS] 52nd Suite: Enterprise ROI Proposal PDF, Zero-Trust Federation Exchange & 20-Console Platform Manifest verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
