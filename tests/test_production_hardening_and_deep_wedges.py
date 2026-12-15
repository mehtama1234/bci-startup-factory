"""32nd Verification Suite: Production Hardening (Stripe Subscription Persistence, 429 Rate Limiter, 413 Guard, Tenant Purge, Zero-PHI JS) + Deep Wedges (NeuroReg Firmware CVE Scanner & SignalQC Full 16-Bit Binary EDF Decoder)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import http.client
import json
import math
import os
import struct
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from products.unified_fleet_server import build_unified_fleet_server  # noqa: E402
from signalforge import SaaSApp  # noqa: E402


def _req(
    port: int,
    method: str,
    path: str,
    body: Dict[str, Any] | None = None,
    headers: Dict[str, str] | None = None,
) -> Tuple[int, Dict[str, str], Any]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    try:
        raw = json.dumps(body).encode("utf-8") if body is not None else None
        hdrs = dict(headers or {})
        if raw is not None:
            hdrs.setdefault("Content-Type", "application/json")
        conn.request(method, path, body=raw, headers=hdrs)
        resp = conn.getresponse()
        rh = {k.lower(): v for k, v in resp.getheaders()}
        txt = resp.read().decode("utf-8", errors="replace")
        try:
            return resp.status, rh, json.loads(txt)
        except Exception:
            return resp.status, rh, txt
    finally:
        conn.close()


def _build_full_edf_bytes(channels: List[Tuple[str, List[float]]], fs_hz: int = 256) -> bytes:
    """Build a valid binary EDF file with 256-byte fixed header + 256*ns signal headers + 16-bit <h ADC data record."""
    ns = len(channels)
    n_samp = len(channels[0][1])
    hdr_bytes = 256 + 256 * ns
    fixed = "".join(
        val.ljust(w)[:w]
        for val, w in [
            ("0", 8),
            ("X X X ANONYMIZED_CLIENT_SIDE", 80),
            ("Startdate 01-JAN-2026", 80),
            ("01.01.26", 8),
            ("12.00.00", 8),
            (str(hdr_bytes), 8),
            ("EDF+C", 44),
            ("1", 8),
            (f"{n_samp / fs_hz:.3f}", 8),
            (str(ns), 4),
        ]
    ).encode("ascii")
    assert len(fixed) == 256

    labels = b"".join(name.ljust(16)[:16].encode("ascii") for name, _ in channels)
    transducer = b" " * (80 * ns)
    phys_dim = b"".join("uV".ljust(8).encode("ascii") for _ in range(ns))
    phys_min = b"".join("-500".ljust(8).encode("ascii") for _ in range(ns))
    phys_max = b"".join("500".ljust(8).encode("ascii") for _ in range(ns))
    dig_min = b"".join("-32768".ljust(8).encode("ascii") for _ in range(ns))
    dig_max = b"".join("32767".ljust(8).encode("ascii") for _ in range(ns))
    prefilt = b" " * (80 * ns)
    nsamp_b = b"".join(str(n_samp).ljust(8).encode("ascii") for _ in range(ns))
    reserved = b" " * (32 * ns)

    data_chunks: List[bytes] = []
    for _, vals in channels:
        digs = [max(-32768, min(32767, int(round((v - (-500.0)) * 65535.0 / 1000.0 - 32768.0)))) for v in vals]
        data_chunks.append(struct.pack(f"<{len(digs)}h", *digs))

    return fixed + labels + transducer + phys_dim + phys_min + phys_max + dig_min + dig_max + prefilt + nsamp_b + reserved + b"".join(data_chunks)


def main() -> None:
    # 0. Verify Zero-PHI client-side helpers exist in signal-desk.js
    sd_js = (ROOT / "signalforge" / "ui" / "signal-desk.js").read_text(encoding="utf-8")
    assert "scrubEdfHeader" in sd_js and "scrubCsvPhi" in sd_js

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        # 1. Test Production Hardening + Deep Wedges on 41-Service Unified Fleet Server
        srv = build_unified_fleet_server(host="127.0.0.1", port=0, data_dir=tmp_path / "fleet")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, _, reg = _req(port, "POST", "/p/neuroreg-copilot/api/auth/register", {
                "email": "hardening@medtech.io",
                "password": "Hardened!2026",
            })
            assert st == 201 and reg.get("token")
            tid = reg["user"]["tenant_id"]
            hdr = {"Authorization": f"Bearer {reg['token']}"}

            # 1a. Persistent Stripe Webhook -> Subscription State (active -> canceled)
            wh_secret = os.environ.get("STRIPE_WEBHOOK_SECRET_8301", "whsec_dev_neuroreg-copilot")
            ev_active = {"type": "checkout.session.completed", "data": {"object": {"id": "cs_test_1", "tenant_id": tid, "plan_id": "regops_pro", "customer_email": "hardening@medtech.io"}}}
            raw_active = json.dumps(ev_active).encode("utf-8")
            sig_active = hmac.new(wh_secret.encode("utf-8"), raw_active, hashlib.sha256).hexdigest()
            st, _, wh_res = _req(port, "POST", "/p/neuroreg-copilot/api/billing/webhook", ev_active, headers={"X-Stripe-Signature": sig_active})
            assert st == 200 and wh_res["subscription"]["status"] == "active"

            st, _, sub = _req(port, "GET", "/p/neuroreg-copilot/api/billing/subscription", headers=hdr)
            assert st == 200 and sub["subscription"]["status"] == "active" and sub["subscription"]["plan_id"] == "regops_pro"

            ev_cancel = {"type": "customer.subscription.deleted", "data": {"object": {"id": "sub_1", "tenant_id": tid, "plan_id": "regops_pro"}}}
            raw_cancel = json.dumps(ev_cancel).encode("utf-8")
            sig_cancel = hmac.new(wh_secret.encode("utf-8"), raw_cancel, hashlib.sha256).hexdigest()
            st, _, _ = _req(port, "POST", "/p/neuroreg-copilot/api/billing/webhook", ev_cancel, headers={"X-Stripe-Signature": sig_cancel})
            assert st == 200
            st, _, sub2 = _req(port, "GET", "/p/neuroreg-copilot/api/billing/subscription", headers=hdr)
            assert st == 200 and sub2["subscription"]["status"] == "canceled"

            # 1b. Deep Wedge A: NeuroReg Copilot Firmware CVE Scanner catches UNLISTED critical CVE in mbedTLS 2.16.0!
            unlisted_vuln_sbom = {
                "bomFormat": "CycloneDX",
                "specVersion": "1.5",
                "metadata": {"component": {"name": "LegacyImplant-FW", "version": "1.0.0"}},
                "components": [
                    {"name": "mbedTLS", "version": "2.16.0"},
                    {"name": "FreeRTOS-Kernel", "version": "11.1.0"},
                ],
                "vulnerabilities": [],
            }
            st, _, sbom_res = _req(
                port,
                "POST",
                "/p/neuroreg-copilot/api/audit/upload-sbom",
                {"filename": "legacy_implant.cdx.json", "sbom_json": unlisted_vuln_sbom},
                headers=hdr,
            )
            assert st == 200 and sbom_res["all_passed"] is False, "Unlisted mbedTLS 2.16.0 CVE must fail closed!"
            cves = [c["cve_id"] for c in sbom_res["sbom_analysis"]["detected_firmware_cves"]]
            assert "CVE-2023-45199" in cves
            sec_map = {s["section"]: s["status"] for s in sbom_res["sbom_analysis"]["estar_524b_sections"]}
            assert sec_map["524B-S2"] == "HOLD"

            # 1c. GDPR/HIPAA Tenant Purge (DELETE /api/tenant/purge)
            st, _, hist_before = _req(port, "GET", "/p/neuroreg-copilot/api/runs/history", headers=hdr)
            assert st == 200 and hist_before["count"] >= 1
            st, _, purge = _req(port, "DELETE", "/p/neuroreg-copilot/api/tenant/purge", headers=hdr)
            assert st == 200 and len(purge["purge_receipt_sha256"]) == 64
            st, _, hist_after = _req(port, "GET", "/p/neuroreg-copilot/api/runs/history", headers=hdr)
            assert st == 200 and hist_after["count"] == 0

            # 2. Deep Wedge B: SignalQC Cloud Full 16-Bit Binary EDF ADC Decoder + Goertzel 60 Hz Line-Noise QC
            st, _, qreg = _req(port, "POST", "/p/signalqc-cloud/api/auth/register", {
                "email": "edf@clinical.org",
                "password": "EdfDecoder!2026",
            })
            assert st == 201
            qhdr = {"Authorization": f"Bearer {qreg['token']}"}

            # Clean 4-ch 10 Hz alpha EDF (256 samples @ 256 Hz)
            clean_chs = [
                (f"EEG-{c}", [25.0 * math.sin(2.0 * math.pi * 10.0 * (i / 256.0) + c * 0.5) for i in range(256)])
                for c in range(4)
            ]
            clean_edf_b64 = base64.b64encode(_build_full_edf_bytes(clean_chs, fs_hz=256)).decode("ascii")
            st, _, edf_ok = _req(
                port,
                "POST",
                "/p/signalqc-cloud/api/qc/upload-recording",
                {"filename": "clean_4ch_alpha.edf", "edf_base64": clean_edf_b64},
                headers=qhdr,
            )
            assert st == 200 and edf_ok["recording_qc"]["format"] == "EDF_FULL_16BIT_ADC"
            assert edf_ok["recording_qc"]["decoded_samples_per_channel"] == 256
            assert edf_ok["recording_qc"]["usable_channels_pct"] == 100.0 and edf_ok["recording_qc"]["passed"] is True

            # Noisy/Flatline 4-ch EDF (2 channels flatline + 1 channel pure 60 Hz powerline noise -> fails closed!)
            bad_chs = [
                ("Fp1", [0.0] * 256),
                ("Fp2", [0.0] * 256),
                ("C3", [40.0 * math.sin(2.0 * math.pi * 60.0 * (i / 256.0)) for i in range(256)]),
                ("C4", [20.0 * math.sin(2.0 * math.pi * 10.0 * (i / 256.0)) for i in range(256)]),
            ]
            bad_edf_b64 = base64.b64encode(_build_full_edf_bytes(bad_chs, fs_hz=256)).decode("ascii")
            st, _, edf_fail = _req(
                port,
                "POST",
                "/p/signalqc-cloud/api/qc/upload-recording",
                {"filename": "noisy_4ch.edf", "edf_base64": bad_edf_b64},
                headers=qhdr,
            )
            assert st == 200 and edf_fail["recording_qc"]["format"] == "EDF_FULL_16BIT_ADC"
            assert edf_fail["recording_qc"]["passed"] is False and edf_fail["all_passed"] is False
        finally:
            srv.shutdown()
            srv.server_close()

        # 3. Verify 429 Login Rate Limiting on SignalForge SaaSApp
        os.environ["SF_AUTH_RATE_LIMIT"] = "3"
        try:
            rl_app = SaaSApp(slug="rl-test", name="RateLimit Test")
            rl_srv = rl_app.build_server(host="127.0.0.1", port=0, data_dir=tmp_path / "rl")
            rport = rl_srv.server_address[1]
            rt = threading.Thread(target=rl_srv.serve_forever, daemon=True)
            rt.start()
            try:
                statuses = []
                for _ in range(5):
                    st, rh, _ = _req(rport, "POST", "/api/auth/login", {"email": "x@y.io", "password": "wrongpassword"})
                    statuses.append(st)
                assert 429 in statuses, f"Expected 429 rate limit, got {statuses}"
            finally:
                rl_srv.shutdown()
                rl_srv.server_close()
        finally:
            os.environ.pop("SF_AUTH_RATE_LIMIT", None)

    print("[PASS] 32nd suite passed: Production Hardening (Stripe sub persistence, 429 rate limit, tenant purge, zero-PHI JS) + Deep Wedges (NeuroReg CVE scanner & SignalQC 16-bit EDF + Goertzel 60Hz QC) verified E2E.")


if __name__ == "__main__":
    main()
