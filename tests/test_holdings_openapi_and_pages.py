"""23rd Verification Suite: OpenAPI 3.1 Spec (127+ Paths), Live /openapi.json + /docs & Static GitHub Pages Holdings Showcase."""
from __future__ import annotations

import http.client
import json
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from products.unified_fleet_server import build_unified_fleet_server  # noqa: E402


def main() -> None:
    openapi_path = ROOT / "products" / "openapi.holdings.json"
    assert openapi_path.is_file()
    spec = json.loads(openapi_path.read_text(encoding="utf-8"))
    assert spec["openapi"] == "3.1.0"
    assert "BearerAuth" in spec["components"]["securitySchemes"]
    assert len(spec["paths"]) >= 160, f"Expected >= 160 OpenAPI paths, got {len(spec['paths'])}"
    assert "/api/auth/register" in spec["paths"] and "/api/auth/login" in spec["paths"] and "/metrics" in spec["paths"]
    assert "/p/neuroreg-copilot/api/audit/export.pdf" in spec["paths"] and "/p/neuroethics-shield/api/ethics/export.zip" in spec["paths"]

    pages_path = ROOT / "site" / "holdings.html"
    assert pages_path.is_file()
    pages_txt = pages_path.read_text(encoding="utf-8")
    assert "40 Production-Ready Neurotech SaaS Startups" in pages_txt
    assert "Customer-Ready Top 10" in pages_txt
    assert "neuroboardroom-vc" in pages_txt and "neuroreg-copilot" in pages_txt
    assert "Truth-in-Evidence Charter" in pages_txt

    with tempfile.TemporaryDirectory() as tmp:
        srv = build_unified_fleet_server(host="127.0.0.1", port=0, data_dir=Path(tmp))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
            conn.request("GET", "/openapi.json")
            r1 = conn.getresponse()
            live_spec = json.loads(r1.read().decode("utf-8"))
            assert r1.status == 200 and live_spec["openapi"] == "3.1.0" and len(live_spec["paths"]) >= 127

            conn.request("GET", "/docs")
            r2 = conn.getresponse()
            docs_html = r2.read().decode("utf-8")
            assert r2.status == 200 and "OpenAPI 3.1 Explorer" in docs_html
            conn.close()
        finally:
            srv.shutdown()
            srv.server_close()

    print("[PASS] 40-Startup OpenAPI 3.1 Spec (127 paths), Live /openapi.json + /docs & Static GitHub Pages Showcase passed!")


if __name__ == "__main__":
    main()
