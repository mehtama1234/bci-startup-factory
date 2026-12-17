"""Regression tests for Gate 2 live HTTP failures:

1. Standalone apps/*/server.py raw_route HTTP dispatch (GET /dossier,
   GET /api/regulatory/receipt.zip, GET /api/dataroom.zip) must return 200,
   not 500 unexpected keyword argument 'raw_body'.
2. Unified fleet /v/<slug>/ pages (e.g. /v/neurocaregiver-ops/) must not
   trigger 404 API calls on initial load.
"""
from __future__ import annotations

import http.client
import importlib.util
import os
import re
import sys
import tempfile
import threading
import unittest
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestGate2StandaloneHttpAndFleetRegressions(unittest.TestCase):
    def test_spikelink_standalone_http_raw_routes_return_200(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            old_data_dir = os.environ.get("SF_DATA_DIR")
            os.environ["SF_DATA_DIR"] = tmp
            try:
                mod = _load_module("spike_reg_srv", FACTORY_ROOT / "apps" / "spikelink-os" / "server.py")
                app = mod.build_app()
                srv = app.build_http_server("127.0.0.1", 0)
                port = srv.server_address[1]
                thr = threading.Thread(target=srv.serve_forever, daemon=True)
                thr.start()
                try:
                    for route, marker in [
                        ("/dossier", b"Printable Signed BCI Dossier"),
                        ("/api/regulatory/receipt.zip", b"PK"),
                        ("/api/dataroom.zip", b"PK"),
                    ]:
                        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
                        conn.request("GET", route)
                        resp = conn.getresponse()
                        body = resp.read()
                        conn.close()
                        self.assertEqual(
                            resp.status,
                            200,
                            f"Standalone GET {route} returned {resp.status}: {body[:300]!r}",
                        )
                        self.assertIn(marker, body)
                finally:
                    srv.shutdown()
                    srv.server_close()
                    app.ledger.close()
            finally:
                if old_data_dir is None:
                    os.environ.pop("SF_DATA_DIR", None)
                else:
                    os.environ["SF_DATA_DIR"] = old_data_dir

    def test_unified_fleet_generated_venture_init_api_routes_not_404(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fleet_mod = _load_module("fleet_reg_srv", FACTORY_ROOT / "products" / "unified_fleet_server.py")
            srv = fleet_mod.build_unified_fleet_server("127.0.0.1", 0, data_dir=Path(tmp))
            port = srv.server_address[1]
            thr = threading.Thread(target=srv.serve_forever, daemon=True)
            thr.start()
            try:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
                conn.request("GET", "/v/neurocaregiver-ops/")
                resp = conn.getresponse()
                html = resp.read().decode("utf-8", errors="replace")
                conn.close()
                self.assertEqual(resp.status, 200)

                # Any apiFetch path invoked in init() on page load must resolve without 404
                tok = ""
                if '"/api/auth/token"' in html:
                    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
                    conn.request(
                        "POST",
                        "/api/auth/token",
                        body='{"tenant_id":"neurocaregiver-ops_demo","actor":"dev@neurocaregiver-ops.io","role":"founder"}',
                        headers={"Content-Type": "application/json"},
                    )
                    tresp = conn.getresponse()
                    tbody = tresp.read()
                    conn.close()
                    import json
                    tok = json.loads(tbody.decode("utf-8")).get("token", "")

                for api_path in re.findall(r'SignalDesk\.apiFetch\("([^"]+)"', html):
                    if api_path == "/api/audit/upload":
                        hdrs = {"Content-Type": "application/json"}
                        if tok:
                            hdrs["Authorization"] = f"Bearer {tok}"
                        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
                        conn.request(
                            "POST",
                            api_path,
                            body='{"csv_text":"id,status\\nR1,pass"}',
                            headers=hdrs,
                        )
                        aresp = conn.getresponse()
                        abody = aresp.read()
                        conn.close()
                        self.assertNotEqual(
                            aresp.status,
                            404,
                            f"/v/neurocaregiver-ops/ calls {api_path} on load which returned 404: {abody[:200]!r}",
                        )
            finally:
                srv.shutdown()
                srv.server_close()


if __name__ == "__main__":
    unittest.main()
