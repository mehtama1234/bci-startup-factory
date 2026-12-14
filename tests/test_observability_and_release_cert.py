"""26th Verification Suite: Prometheus /metrics Observability & Master V4 Release Certificate."""
from __future__ import annotations

import hashlib
import http.client
import json
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cli.bci_release_certifier import certify_master_release  # noqa: E402
from products.unified_fleet_server import build_unified_fleet_server  # noqa: E402


def main() -> None:
    # 1. Verify live Master Release Certifier + committed SHA-256 certificate
    cert = certify_master_release()
    assert cert["passed"] is True, f"Release cert failed: {cert['failed_pillars']}"
    assert cert["verdict"] == "NEUROFORGE_HOLDINGS_V4_RELEASE_CERTIFIED"

    cert_path = ROOT / "docs" / "RELEASE_CERTIFICATE_V4.json"
    assert cert_path.is_file()
    saved = json.loads(cert_path.read_text(encoding="utf-8"))
    rec_sha = saved.pop("release_certificate_sha256", "")
    comp_sha = hashlib.sha256(json.dumps(saved, sort_keys=True).encode("utf-8")).hexdigest()
    assert rec_sha == comp_sha and saved["verdict"] == "NEUROFORGE_HOLDINGS_V4_RELEASE_CERTIFIED"

    # 2. Verify live Prometheus /metrics endpoint on unified_fleet_server.py
    with tempfile.TemporaryDirectory() as tmp:
        srv = build_unified_fleet_server(host="127.0.0.1", port=0, data_dir=Path(tmp))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
            conn.request("GET", "/healthz")
            conn.getresponse().read()
            conn.request("GET", "/p/neuroreg-copilot/api/healthz")
            conn.getresponse().read()

            conn.request("GET", "/metrics")
            resp = conn.getresponse()
            body = resp.read().decode("utf-8")
            conn.close()

            assert resp.status == 200
            assert "neuroforge_mounted_services 41" in body
            assert "neuroforge_http_requests_total 2" in body
            assert 'neuroforge_product_requests_total{slug="neuroreg-copilot"} 1' in body
        finally:
            srv.shutdown()
            srv.server_close()

    print("[PASS] Prometheus /metrics Observability & Master V4 Release Certificate (7/7 pillars) passed!")


if __name__ == "__main__":
    main()
