"""Guide slide decks: every startup's deck is served by the gateway, has one <h1>, its slides, and no names."""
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

MIN_SLIDES = 10
# Reference-data and partner names the shared packages carry; none may reach a deck.
EXTRA_DENY = ("BrainGate", "DANDI", "PRIMA", "Kernel Flow", "OpenNeuro", "Claude", "GPT", "Gemini", "Llama")


def run_tests() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["SF_DATA_DIR"] = tmp
        os.environ["SF_LAUNCH_APPS_DIR"] = str(Path(tmp) / "launched_apps")
        from gateway import build_gateway_server
        from packages.bci_decoders import NFM_CATALOG
        from guide import site

        _f, startups = site.load()
        assert startups, "no startups loaded"
        deny = sorted(set(NFM_CATALOG) | site.PLATFORMS | set(EXTRA_DENY))
        server, _fleet = build_gateway_server("127.0.0.1", 0)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()

        def get(path: str) -> tuple[int, str, str]:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
            try:
                conn.request("GET", path)
                r = conn.getresponse()
                return r.status, r.read().decode("utf-8"), r.getheader("Content-Type", "")
            finally:
                conn.close()

        try:
            counts = set()
            for s in startups:
                slug = s["slug"]
                st, page, ct = get(f"/guide/startups/{slug}/deck.html")
                assert st == 200 and ct.startswith("text/html"), (slug, st, ct)
                assert len(re.findall(r"<h1[\s>]", page)) == 1, (slug, "one <h1>")
                n = len(re.findall(r'<section class="slide[ "]', page))
                assert n >= MIN_SLIDES, (slug, n)
                assert f"SLIDE {n:02d} / {n:02d}" in page, (slug, "slide plates")
                counts.add(n)
                text = re.sub(r"<[^>]+>", " ", page)
                for w in deny:
                    assert not re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w])", text), (slug, w)
                assert "Lab test: Not run" in page, slug
                assert "guide-deck.js" in page and "guide-deck.css" in page, slug
                for bad in ("<img", "linear-gradient", "radial-gradient"):
                    assert bad not in page, (slug, bad)
            assert len(counts) == 1, f"decks differ in slide count: {counts}"
            for asset in ("guide-deck.js", "guide-deck.css"):
                st, _b, _ct = get(f"/guide/assets/{asset}")
                assert st == 200, (asset, st)
            st, _b, _ct = get("/guide/startups/no-such-startup/deck.html")
            assert st == 404, st
        finally:
            server.shutdown()
            server.server_close()
    print(f"guide deck check: {len(startups)} decks, {counts.pop()} slides each - OK")


if __name__ == "__main__":
    run_tests()
