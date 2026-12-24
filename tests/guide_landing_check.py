"""Guide landing pages: every startup's /guide/startups/<slug>/ page is served, links its paper and deck, and names no one."""
from __future__ import annotations

import http.client
import os
import re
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
        from packages.bci_decoders import NFM_CATALOG
        from guide import landing, site

        server, _fleet = build_gateway_server("127.0.0.1", 0)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()

        def get(path: str) -> tuple[int, str]:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
            try:
                conn.request("GET", path)
                r = conn.getresponse()
                return r.status, r.read().decode("utf-8", "replace")
            finally:
                conn.close()

        try:
            f, startups = site.load()
            assert startups, "no startups loaded"
            deny = set(site.PLATFORMS) | set(NFM_CATALOG)
            for s in startups:
                for path in (f"/guide/startups/{s['slug']}/", f"/guide/startups/{s['slug']}/index.html"):
                    st, page = get(path)
                    assert st == 200, (path, st)
                    assert page.count("<h1") == 1, (path, "one h1")
                    assert 'href="deck.html"' in page and 'href="paper.html"' in page, path
                    assert "Read the white paper" in page and "See the slides" in page, path
                    text = re.sub(r"<[^>]+>", " ", page)
                    for w in deny:
                        assert not re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w])", text), (path, w)
                    assert "Bench test" in page and "Not run" in page, path
            assert landing.render(f"startups/{startups[0]['slug']}/deck.html", f, startups) is None
            assert landing.render(f"startups/{startups[0]['slug']}/paper.html", f, startups) is None
            assert landing.render("startups/no-such-startup/", f, startups) is None
            st, _page = get("/guide/startups/no-such-startup/")
            assert st == 404, st
        finally:
            server.shutdown()
            server.server_close()
    print(f"guide landing check: {len(startups)} landing pages OK")


if __name__ == "__main__":
    run_tests()
