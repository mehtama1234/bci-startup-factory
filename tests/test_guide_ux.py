"""Guide UX smoke suite: the ux/ front end is served by the gateway and its simulator endpoint fails closed."""
from __future__ import annotations

import http.client
import json
import os
import sys
import tempfile
import threading
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))


def run_tests() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["SF_DATA_DIR"] = tmp
        os.environ["SF_LAUNCH_APPS_DIR"] = str(Path(tmp) / "launched_apps")
        from gateway import build_gateway_server

        server, _fleet = build_gateway_server("127.0.0.1", 0)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()

        def req(method: str, path: str, body: dict | None = None) -> tuple[int, bytes, str]:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            try:
                data = json.dumps(body).encode("utf-8") if body is not None else None
                conn.request(method, path, body=data, headers={"Content-Type": "application/json"} if data else {})
                r = conn.getresponse()
                return r.status, r.read(), r.getheader("Content-Type", "")
            finally:
                conn.close()

        try:
            # 1. Page and self-hosted fonts
            st, html, ct = req("GET", "/ux/")
            assert st == 200 and ct.startswith("text/html"), (st, ct)
            page = html.decode("utf-8")
            assert "fonts.googleapis.com" not in page, "fonts must be self-hosted"
            assert "/spikelink-os/api/physics/evaluate" in page
            for route in ("r-home", "r-gate", "r-evidence", "r-docs", "r-deck", "r-pilot", "r-test", "r-not-found"):
                assert f'id="{route}"' in page, route
            st, _b, ct = req("GET", "/ux/fonts/fraunces-latin-400-normal.woff2")
            assert st == 200 and ct == "font/woff2", (st, ct)
            # 2. No path traversal out of ux/
            st, _b, _ct = req("GET", "/ux/../gateway.py")
            assert st == 404, st
            st, _b, _ct = req("GET", "/ux/%2e%2e/gateway.py")
            assert st == 404, st
            # 3. Populated: the SpikeLink reference spec holds
            st, body, _ct = req("POST", "/spikelink-os/api/physics/evaluate", {"current_ua": 30, "pulse_width_us": 200, "electrode_area_um2": 1200, "material": "SIROF", "biphasic_balanced": True})
            res = json.loads(body)["result"]
            assert st == 200 and res["safe"] is True and res["stimulation"]["estimated_voltage_v"] == 0.54, res
            # 4. Flips: 34 uA crosses the SIROF water window
            st, body, _ct = req("POST", "/spikelink-os/api/physics/evaluate", {"current_ua": 34})
            assert st == 200 and json.loads(body)["result"]["safe"] is False
            # 5. Error state: invalid input is a readable 400, not a dropped connection
            for bad in ({"current_ua": 0}, {"current_ua": "abc"}):
                st, body, _ct = req("POST", "/spikelink-os/api/physics/evaluate", bad)
                assert st == 400 and json.loads(body)["error"] == "invalid_physics_params", (bad, st, body)
            # 6. Checks 2-4: signal QC, decoder PCCP and DHF readiness answer live, and fail closed on bad input
            for route in ("r-signal", "r-decoder", "r-dossier"):
                assert f'id="{route}"' in page, route
            st, body, _ct = req("POST", "/spikelink-os/api/signals/qc", {})
            j = json.loads(body)
            assert st == 200 and {"qc", "manifest", "latency"} <= set(j), j
            st, body, _ct = req("POST", "/spikelink-os/api/decoders/pccp", {})
            assert st == 200 and "verdict" in json.loads(body)
            st, body, _ct = req("GET", "/spikelink-os/api/regulatory/dhf")
            assert st == 200 and "standards_breakdown" in json.loads(body)
            st, body, _ct = req("POST", "/spikelink-os/api/signals/qc", {"bad_channels": "x"})
            assert st == 400 and json.loads(body)["error"] == "invalid_signal_params", (st, body)
            st, body, _ct = req("POST", "/spikelink-os/api/decoders/pccp", {"drift_zscore": "x"})
            assert st == 400 and json.loads(body)["error"] == "invalid_pccp_params", (st, body)
            from packages.bci_decoders import NFM_CATALOG

            # 7. Startup sheets: one page per startup in visions/ with an app folder, linked from the index
            visions = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((FACTORY_ROOT / "visions").glob("*.json"))]
            slugs = [v["slug"] for v in visions if (FACTORY_ROOT / "apps" / v["slug"] / "server.py").is_file()]
            st, _b, _ct = req("GET", "/guide")
            assert st == 301, st
            st, body, ct = req("GET", "/guide/")
            index = body.decode("utf-8")
            assert st == 200 and ct.startswith("text/html") and index.count("<h1") == 1, (st, ct)
            st, body, _ct = req("GET", "/guide/api/startups.json")
            assert st == 200 and sorted(x["slug"] for x in json.loads(body)["startups"]) == sorted(slugs)
            for slug in slugs:
                assert f'href="startups/{slug}.html"' in index, slug
                st, body, _ct = req("GET", f"/guide/startups/{slug}.html")
                sheet = body.decode("utf-8")
                assert st == 200 and f"/{slug}/api/regulatory/dhf" in sheet, slug
                for word in (*NFM_CATALOG, "NeuroFlow", "SDL-OS", "fonts.googleapis.com"):
                    assert word not in sheet, (slug, word)
            st, body, _ct = req("GET", "/guide/evidence.html")
            assert st == 200 and "gateway.py:" in body.decode("utf-8")
            for bad in ("/guide/startups/nope.html", "/guide/assets/../../gateway.py", "/guide/assets/%2e%2e/site.py"):
                st, _b, _ct = req("GET", bad)
                assert st == 404, (bad, st)
            st, _b, ct = req("GET", "/guide/assets/fonts/fraunces-latin-400-normal.woff2")
            assert st == 200 and ct == "font/woff2", (st, ct)
            print("[PASS] Guide UX smoke suite")
        finally:
            server.shutdown()
            server.server_close()

    # the page generators' own checks: workbenches, landing pages, slides, white papers and the hero picker
    import importlib.util
    for name in ("guide_bench_check", "guide_landing_check", "guide_deck_check", "guide_paper_check", "guide_hero_check"):
        spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(f"{name}.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.run_tests()


if __name__ == "__main__":
    run_tests()
