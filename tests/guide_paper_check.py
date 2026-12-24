"""Guide white papers: every startup's paper is served by the gateway, well formed and free of names. Run as a script."""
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
        from guide import site

        server, _fleet = build_gateway_server("127.0.0.1", 0)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()

        def get(path: str) -> tuple[int, str]:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
            try:
                conn.request("GET", path)
                r = conn.getresponse()
                return r.status, r.read().decode("utf-8", "replace")
            finally:
                conn.close()

        deny = sorted(set(NFM_CATALOG) | site.PLATFORMS)
        try:
            _f, startups = site.load()
            assert startups, "no startups loaded"
            for s in startups:
                st, page = get(f"/guide/startups/{s['slug']}/paper.html")
                assert st == 200, (s["slug"], st)
                assert len(re.findall(r"<h1[\s>]", page)) == 1, (s["slug"], "exactly one <h1>")
                ids = set(re.findall(r'\bid="([^"]+)"', page))
                for a in re.findall(r'href="#([^"]+)"', page):
                    assert a in ids, (s["slug"], "anchor does not resolve", a)
                for sec in ("s1", "s2", "s3", "s4", "s5", "s6", "s7", "s8", "s9", "refs"):
                    assert f'href="#{sec}"' in page and f'id="{sec}"' in page, (s["slug"], sec)
                text = re.sub(r"<[^>]+>", " ", re.sub(r"<(style|script)\b.*?</\1>", " ", page, flags=re.S))
                for w in deny:
                    assert not re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w])", text), (s["slug"], "name on page", w)
                assert "Measured" not in text and "Lab test" not in text, (s["slug"], "no measured claims")
                for link in ('href="./"', 'href="deck.html"', f'href="../{s["slug"]}.html"',
                             f'href="../../bench/startups/{s["slug"]}.html"'):
                    assert link in page, (s["slug"], link)
                assert "@media print" in page, (s["slug"], "print stylesheet")
            st, _page = get("/guide/startups/no-such-startup/paper.html")
            assert st == 404, st
            print(f"guide paper check: {len(startups)} papers OK")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    run_tests()
