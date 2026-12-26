"""End-to-end live Unified Gateway + Playwright HCI verification across all 61 startups.

Boots the real `gateway.py` server on an ephemeral localhost port and verifies:
  1. All 15 hardware `/apps/<slug>/landing` and all 46 software `/products/<slug>/landing`
     return HTTP 200 with House-Kit tokens, `data-ssot`, `#pilot-intake`, and inline `<svg>`.
  2. Homepage (`/`), `/sd-kit/house-kit/tokens.css`, and all 5 flagship 2026 hubs
     (course, keynote, executive white paper, 61 SOTA surveys, 61 Lean briefs) return HTTP 200.
  3. Playwright headless Chromium (1440px desktop + 390px mobile) verifies zero horizontal
     overflow and zero page errors across the live unified gateway.
"""
from __future__ import annotations

import json
import sys
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import gateway  # noqa: E402


def _fetch(url: str) -> tuple[int, str]:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(url, timeout=10) as resp:
        return resp.status, resp.read().decode("utf-8", errors="ignore")


def main() -> None:
    t0 = time.perf_counter()
    built = gateway.build_gateway_server(host="127.0.0.1", port=0)
    srv = built[0] if isinstance(built, tuple) else built
    port = srv.server_address[1]
    base = f"http://127.0.0.1:{port}"
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()

    try:
        hw_slugs = sorted(p.name for p in (ROOT / "apps").iterdir() if p.is_dir() and (p / "server.py").is_file())
        sw_slugs = sorted(p.name for p in (ROOT / "products").iterdir() if p.is_dir() and (p / "server.py").is_file())
        assert len(hw_slugs) == 15, f"Expected 15 hardware studios, got {len(hw_slugs)}"
        assert len(sw_slugs) >= 46, f"Expected >= 46 software products, got {len(sw_slugs)}"

        # 1. Verify all 15 hardware + 46 software landing pages live through gateway.py
        for s in hw_slugs:
            st, body = _fetch(f"{base}/apps/{s}/landing")
            assert st == 200, f"/apps/{s}/landing -> {st}"
            assert "sd-kit/house-kit/tokens.css" in body, f"Missing House-Kit CSS in /apps/{s}/landing"
            assert "data-ssot=" in body, f"Missing data-ssot in /apps/{s}/landing"
            assert "pilot-intake" in body, f"Missing pilot-intake in /apps/{s}/landing"
            assert "<svg" in body, f"Missing SVG in /apps/{s}/landing"

        for s in sw_slugs:
            st, body = _fetch(f"{base}/products/{s}/landing")
            assert st == 200, f"/products/{s}/landing -> {st}"
            assert "sd-kit/house-kit/tokens.css" in body, f"Missing House-Kit CSS in /products/{s}/landing"
            assert "data-ssot=" in body, f"Missing data-ssot in /products/{s}/landing"
            assert "pilot-intake" in body, f"Missing pilot-intake in /products/{s}/landing"
            assert "<svg" in body, f"Missing SVG in /products/{s}/landing"

        # 2. Verify homepage, House-Kit assets, and all 5 flagship 2026 directories
        flagship_paths = [
            "/",
            "/sd-kit/house-kit/tokens.css",
            "/sd-kit/house-kit/drawkit/drawkit.css",
            "/docs/course/index.html",
            "/docs/papers/state-of-bci-2026-whitepaper.html",
            "/docs/decks/state-of-bci-2026-keynote.html",
            "/docs/research/index.html",
            "/docs/lean/index.html",
            "/docs/papers/fleet-hub.html",
            "/docs/decks/fleet-hub.html",
        ]
        for p in flagship_paths:
            st, body = _fetch(f"{base}{p}")
            assert st == 200 and len(body) > 200, f"{p} failed: status={st}, len={len(body)}"

        # Verify homepage links all 5 flagship hubs
        _, home_html = _fetch(f"{base}/docs/index.html")
        for href in (
            "course/index.html",
            "papers/state-of-bci-2026-whitepaper.html",
            "decks/state-of-bci-2026-keynote.html",
            "research/index.html",
            "lean/index.html",
        ):
            assert href in home_html, f"docs/index.html missing flagship link: {href}"

        # 3. Playwright Desktop (1440px) + Mobile (390px) live checks
        from playwright.sync_api import sync_playwright

        pw_routes = [
            "/docs/index.html",
            "/apps/venolink-stent/landing",
            "/products/neurodecoder-cloud/landing",
            "/docs/lean/venolink-stent.html",
            "/docs/papers/fleet-hub.html",
        ]
        pw_checks = 0
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for vp in ({"width": 1440, "height": 900}, {"width": 390, "height": 844}):
                page = browser.new_page(viewport=vp)
                page_errors = []
                page.on("pageerror", lambda exc: page_errors.append(str(exc)))
                for route in pw_routes:
                    resp = page.goto(f"{base}{route}", wait_until="networkidle")
                    assert resp is not None and resp.status == 200, f"Playwright {route} -> {resp}"
                    overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
                    assert not overflow, f"Horizontal overflow on {route} at {vp['width']}px"
                    pw_checks += 1
                assert len(page_errors) == 0, f"Page errors at {vp['width']}px: {page_errors}"
                page.close()
            browser.close()

        print(
            json.dumps(
                {
                    "status": "PASS",
                    "hardware_landings_verified": len(hw_slugs),
                    "software_landings_verified": len(sw_slugs),
                    "flagship_routes_verified": len(flagship_paths),
                    "playwright_desktop_and_mobile_checks": pw_checks,
                    "elapsed_sec": round(time.perf_counter() - t0, 2),
                },
                indent=2,
            )
        )
    finally:
        srv.shutdown()
        srv.server_close()


if __name__ == "__main__":
    main()
