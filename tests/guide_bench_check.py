"""Guide workbench check (a script, not pytest): the factory console and every startup workbench are served by the gateway,
carry one <h1> and no names, and every panel's backend route answers 2xx JSON.

    python3 tests/guide_bench_check.py
"""
from __future__ import annotations

import http.client
import json
import os
import re
import sys
import tempfile
import threading
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

# Company, peer and site names seen in backend answers; neural model ids and sibling platforms come from the repo.
COMPANY = {"Neuralink", "Synchron", "Blackrock", "Paradromics", "Precision Neuroscience", "BrainGate", "BrainGate2",
           "Mass General", "Brigham", "Kernel", "Onward", "BrainMind", "Stanford", "Medtronic"}


def _deny() -> set[str]:
    from packages.bci_decoders import NFM_CATALOG
    from guide.site import PLATFORMS

    return set(NFM_CATALOG) | PLATFORMS | COMPANY


def _hits(text: str, deny: set[str]) -> list[str]:
    return [w for w in deny if re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w])", text)]


def _get(obj, path):
    cur = obj
    for p in str(path).split("."):
        if cur is None:
            return None
        if p == "#":
            return len(cur) if isinstance(cur, (list, dict)) else None
        cur = cur[int(p)] if isinstance(cur, list) and p.isdigit() and int(p) < len(cur) else (
            cur.get(p) if isinstance(cur, dict) else None)
    return cur


def run_tests() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["SF_DATA_DIR"] = tmp
        os.environ["SF_LAUNCH_APPS_DIR"] = str(Path(tmp) / "launched_apps")
        from gateway import build_gateway_server
        from guide import bench_console, bench_startup, site

        server, _fleet = build_gateway_server("127.0.0.1", 0)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()

        def req(method: str, path: str, body: dict | None = None) -> tuple[int, bytes, str]:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=180)
            try:
                data = json.dumps(body).encode("utf-8") if body is not None else None
                conn.request(method, path, body=data, headers={"Content-Type": "application/json"} if data else {})
                r = conn.getresponse()
                return r.status, r.read(), r.getheader("Content-Type", "")
            finally:
                conn.close()

        deny = _deny()
        checked = 0
        try:
            factory, startups = site.load()
            assert startups, "no startups loaded"
            pages = ["/guide/bench/console.html"] + [f"/guide/bench/startups/{s['slug']}.html" for s in startups]
            for path in pages:
                st, body, ct = req("GET", path)
                html = body.decode("utf-8")
                assert st == 200 and ct.startswith("text/html"), (path, st, ct)
                assert len(re.findall(r"<h1[\s>]", html)) == 1, (path, "exactly one <h1>")
                assert not _hits(html, deny), (path, _hits(html, deny))
                assert "<img" not in html and "gradient" not in html, path
            st, _b, _ct = req("GET", "/guide/bench/startups/__none__.html")
            assert st == 404, st

            def answer(p: dict, sample: dict | None = None) -> dict:
                st, b, ct = req(p.get("method", "GET"), p["src"], {} if p.get("method") == "POST" else None)
                assert 200 <= st < 300 and "json" in ct, (p["src"], st, ct)
                j = json.loads(b)
                shown = [_get(j, f[1]) for f in p.get("show", [])]
                t = p.get("table")
                if t:
                    for row in (_get(j, t["path"]) or [])[: t.get("max", 50)]:
                        shown += [_get(row, c[1]) for c in t["cols"]]
                bad = _hits(json.dumps(shown), deny)
                assert not bad, (p["src"], "names in shown fields", bad)
                return j

            # Console panels: every one answers 2xx JSON with no names in the rows it shows.
            modalities = sorted({s["group"] for s in startups})
            for p, _hide in bench_console._panels(modalities):
                if p["id"] in ("advisor", "pipeline"):
                    p = {**p}
                    st, b, ct = req("POST", p["src"], {"goal_description": "Restore speech after a stroke"})
                    assert 200 <= st < 300 and "json" in ct, (p["src"], st)
                    j = json.loads(b)
                    shown = [_get(j, f[1]) for f in p["show"]]
                    if p.get("table"):
                        shown += [_get(r, c[1]) for r in _get(j, p["table"]["path"]) or [] for c in p["table"]["cols"]]
                    assert not _hits(json.dumps(shown), deny), (p["src"], _hits(json.dumps(shown), deny))
                else:
                    answer(p)
                checked += 1

            # Every startup: every panel src and its prefill answer 2xx JSON; downloads answer 2xx.
            for s in startups:
                slug = s["slug"]
                for _step, p, _hide in bench_startup._panels(slug, s["group"]):
                    answer(p)
                    if p.get("prefill"):
                        st, b, _ct = req("GET", p["prefill"]["src"])
                        meta = json.loads(b)
                        for name, path in p["prefill"]["fields"].items():
                            assert _get(meta, path) is not None, (slug, name)
                    checked += 1
                for path in (f"/{slug}/api/dataroom.zip", f"/{slug}/api/regulatory/receipt.zip", f"/{slug}/dossier"):
                    st, _b, _ct = req("GET", path)
                    assert st == 200, (path, st)
            # Nothing the pages call wrote outside the temp data folder.
            assert not (Path(tmp) / "launched_apps").exists(), "a page action launched a startup"
        finally:
            server.shutdown()
            server.server_close()
            for e in _fleet.values():
                e["app"].ledger.close()
        print(f"guide bench check: {len(pages)} pages, {checked} panels answered, all passed")


if __name__ == "__main__":
    run_tests()
