"""21st Verification Suite: Zero-Docker Single-Process 21-Service Unified Fleet Multiplexer & K8s Manifest."""
from __future__ import annotations

import http.client
import json
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from products.fleet_hub_catalog import FLEET_SERVICES  # noqa: E402
from products.unified_fleet_server import build_unified_fleet_server  # noqa: E402


def _req(port: int, method: str, path: str, body: Dict[str, Any] | None = None, headers: Dict[str, str] | None = None) -> Tuple[int, Any]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    try:
        raw = json.dumps(body).encode("utf-8") if body is not None else None
        hdrs = dict(headers or {})
        if raw is not None:
            hdrs.setdefault("Content-Type", "application/json")
        conn.request(method, path, body=raw, headers=hdrs)
        resp = conn.getresponse()
        data = resp.read().decode("utf-8")
        try:
            return resp.status, json.loads(data)
        except Exception:
            return resp.status, data
    finally:
        conn.close()


def main() -> None:
    k8s_path = ROOT / "deploy" / "k8s" / "holdings-fleet-21.yaml"
    assert k8s_path.is_file()
    k8s_txt = k8s_path.read_text(encoding="utf-8")
    assert "runAsNonRoot: true" in k8s_txt and "runAsUser: 10001" in k8s_txt and "unified_fleet_server.py" in k8s_txt

    with tempfile.TemporaryDirectory() as tmp:
        srv = build_unified_fleet_server(host="127.0.0.1", port=0, data_dir=Path(tmp))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, hz = _req(port, "GET", "/healthz")
            assert st == 200 and hz["services"] == 25 and hz["mode"] == "unified_fleet_21"

            st, hub_html = _req(port, "GET", "/")
            assert st == 200 and "24 Standalone Production Neurotech SaaS Startups" in hub_html

            # Verify every single one of the 24 standalone startups mounted under /p/<slug>/
            startups = [s for s in FLEET_SERVICES if s["slug"] != "fleet-hub"]
            assert len(startups) == 24
            for s in startups:
                slug = s["slug"]
                st, html = _req(port, "GET", f"/p/{slug}/")
                assert st == 200 and f'fetch("/p/{slug}/api/' in html, f"Failed HTML rewrite for {slug}"
                st, phz = _req(port, "GET", f"/p/{slug}/api/healthz")
                assert st == 200 and phz["product"] == slug
                st, pr = _req(port, "GET", f"/p/{slug}/api/pricing")
                assert st == 200 and len(pr["tiers"]) == 2

            # End-to-end authenticated call through multiplexed path on NeuroDecoder Cloud
            st, tok = _req(port, "POST", "/p/neurodecoder-cloud/api/auth/token", {"tenant_id": "mux_t1", "actor": "ml@mux.io", "role": "founder"})
            assert st == 201 and tok["token"]
            st, res = _req(port, "POST", "/p/neurodecoder-cloud/api/decoder/benchmark", {"model_name": "Mux-NFM"}, {"Authorization": f"Bearer {tok['token']}"})
            assert st == 200 and res["decoder_ready"] is True and len(res["receipt_sha256"]) == 64
        finally:
            srv.shutdown()
            srv.server_close()

    print("[PASS] Zero-Docker 21-Service Unified Fleet Multiplexer (/ + all 20 /p/<slug>/ apps) & K8s Manifest passed E2E!")


if __name__ == "__main__":
    main()
