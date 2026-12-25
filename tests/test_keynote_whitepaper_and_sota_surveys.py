"""Playwright E2E, Visual Asset, Plain-Language & Offline-Pack Verification for:
  - Flagship 12-Slide Conference Keynote Deck (docs/decks/state-of-bci-2026-keynote.html)
  - Companion Executive White Paper (docs/papers/state-of-bci-2026-whitepaper.html)
  - All 61 Per-Startup SOTA Research & Patent Surveys (docs/research/*.html)
  - Offline Conference Pack (exports/neuroforge_conference_pack_2026.zip)
"""
from __future__ import annotations

import functools
import http.server
import json
import re
import socketserver
import threading
import zipfile
from pathlib import Path
from typing import Dict, List

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
ZIP_PATH = ROOT / "exports" / "neuroforge_conference_pack_2026.zip"

BANNED = [
    r"\bgame[- ]changer\b",
    r"\brevolutionary\b",
    r"\bdisruptive\b",
    r"\bparadigm shift\b",
    r"\bthink of it like\b",
    r"\bjust like a\b",
    r"\bin plain english\b",
    r"\bzero background\b",
]


def _check_plain_language(path: Path) -> None:
    low = path.read_text(encoding="utf-8", errors="ignore").lower()
    for pat in BANNED:
        assert not re.search(pat, low), f"{path.name} matched banned phrase {pat}"


def main() -> None:
    # 1. Verify all 61 SOTA & Patent Survey pages + Keynote + White Paper exist and pass plain-language scan
    surveys = sorted(p for p in (DOCS / "research").glob("*.html") if p.name != "index.html")
    assert len(surveys) == 61, f"Expected 61 SOTA surveys, found {len(surveys)}"
    for f in surveys:
        _check_plain_language(f)
    keynote = DOCS / "decks" / "state-of-bci-2026-keynote.html"
    wp = DOCS / "papers" / "state-of-bci-2026-whitepaper.html"
    assert keynote.is_file() and wp.is_file()
    _check_plain_language(keynote)
    _check_plain_language(wp)

    # 2. Verify Offline Conference Pack zip integrity
    assert ZIP_PATH.is_file() and ZIP_PATH.stat().st_size > 100_000
    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        names = set(zf.namelist())
        for req in (
            "decks/state-of-bci-2026-keynote.html",
            "papers/state-of-bci-2026-whitepaper.html",
            "sd-kit/house-kit/deck.js",
            "sd-kit/house-kit/deck.css",
            "sd-kit/illustrations/keynote_01_modalities_cutaway.jpg",
            "sd-kit/illustrations/keynote_02_whitespace_ecosystem.jpg",
            "sd-kit/illustrations/keynote_03_modular_platform.jpg",
            "README_OFFLINE.txt",
        ):
            assert req in names, f"Missing {req} in offline conference zip"

    # 3. Serve docs/ over local HTTP and verify Keynote, White Paper & Sample SOTA Survey in Playwright (Desktop + Mobile)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DOCS))
    class _QuietHTTP(http.server.ThreadingHTTPServer):
        daemon_threads = True
    srv = _QuietHTTP(("127.0.0.1", 0), handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}"

    results: Dict[str, object] = {}
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            for label, vp in (("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})):
                ctx = browser.new_context(viewport=vp)
                page = ctx.new_page()
                cerr: List[str] = []
                perr: List[str] = []
                page.on("console", lambda m: cerr.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: perr.append(str(e)))

                # Keynote Deck
                page.goto(f"{base}/decks/state-of-bci-2026-keynote.html", wait_until="networkidle")
                page.keyboard.press("p")
                page.wait_for_selector(".hk-presenter.open", timeout=5000)
                k_metrics = page.evaluate(
                    """() => {
                        const slides = document.querySelectorAll('.hk-slide').length;
                        const imgs = Array.from(document.querySelectorAll('img'));
                        const brokenImgs = imgs.filter(i => !i.complete || i.naturalWidth === 0).length;
                        const svgs = Array.from(document.querySelectorAll('svg'));
                        const badSvgs = svgs.filter(s => s.getAttribute('aria-hidden') !== 'true' && !s.getAttribute('aria-label')).length;
                        const overflow = Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth);
                        const notes = (document.getElementById('hkPresNotes') || {}).textContent || '';
                        return { slides, imgs: imgs.length, brokenImgs, svgs: svgs.length, badSvgs, overflow, hasNotes: notes.length > 20 };
                    }"""
                )
                assert k_metrics["slides"] == 12, f"Expected 12 slides: {k_metrics}"
                assert k_metrics["imgs"] == 3 and k_metrics["brokenImgs"] == 0, f"Broken keynote images: {k_metrics}"
                assert k_metrics["badSvgs"] == 0 and k_metrics["overflow"] == 0 and k_metrics["hasNotes"], f"Keynote HCI fail: {k_metrics}"

                # Executive White Paper
                page.goto(f"{base}/papers/state-of-bci-2026-whitepaper.html", wait_until="networkidle")
                w_metrics = page.evaluate(
                    """() => {
                        const imgs = Array.from(document.querySelectorAll('img'));
                        const brokenImgs = imgs.filter(i => !i.complete || i.naturalWidth === 0).length;
                        const overflow = Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth);
                        return { imgs: imgs.length, brokenImgs, overflow };
                    }"""
                )
                assert w_metrics["imgs"] == 3 and w_metrics["brokenImgs"] == 0 and w_metrics["overflow"] == 0, f"Whitepaper fail: {w_metrics}"

                # Sample SOTA & Patent Survey (software product)
                page.goto(f"{base}/research/neurodecoder-cloud.html", wait_until="networkidle")
                s_overflow = page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth)")
                assert s_overflow == 0, f"Survey mobile/desktop overflow: {s_overflow}"

                assert len(cerr) == 0 and len(perr) == 0, f"[{label}] errors: console={cerr} page={perr}"
                results[label] = {"keynote": k_metrics, "whitepaper": w_metrics, "survey_overflow": s_overflow, "console_errors": 0, "page_errors": 0}
                ctx.close()
            browser.close()
    finally:
        srv.shutdown()
        srv.server_close()

    print(json.dumps({"status": "PASS", "sota_surveys_verified": 61, "offline_zip_kb": round(ZIP_PATH.stat().st_size / 1024, 1), "playwright": results}, indent=2))


if __name__ == "__main__":
    main()
