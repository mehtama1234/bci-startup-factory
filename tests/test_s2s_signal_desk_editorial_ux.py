"""57th Verification Suite: Sense-to-Silicon × Signal Desk Editorial UX Guards (Zero Green, Plain-Words Toggle, SVG Cutaway, Print & /experience)."""
from __future__ import annotations

import http.client
import re
import sys
import tempfile
import threading
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from products.unified_fleet_server import build_unified_fleet_server
from signalforge.gtm import build_gtm_bundle

FORBIDDEN_GREEN_RE = re.compile(r"(?:#(?:00ff00|008000|16a34a|22c55e|10b981|15803d|4ade80|2e7d32|166534)\b)", re.IGNORECASE)


def _get(port: int, path: str) -> tuple[int, str]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    conn.request("GET", path)
    resp = conn.getresponse()
    raw = resp.read().decode("utf-8")
    conn.close()
    return resp.status, raw


def test_signal_desk_css_and_gtm_editorial_laws() -> None:
    css = (FACTORY_ROOT / "signalforge" / "ui" / "signal-desk.css").read_text(encoding="utf-8")
    assert not FORBIDDEN_GREEN_RE.search(css), "Forbidden green color detected in signal-desk.css!"
    for token in ("#f4ede1", "#fbf8f2", "#9b4019", "#3a2e26", '[data-theme="dark"]', "@media print", "--sf-hit: 44px", ".sf-state-waiting", ".sf-state-conflict", ".sf-stamp"):
        assert token in css, f"Missing S2S editorial token in signal-desk.css: {token}"

    bundle = build_gtm_bundle(
        slug="veritas-check",
        name="Veritas Check",
        template="compliance",
        pain_point="Manual compliance spreadsheets break during external audits.",
        buyer="Quality & Security Leaders",
        pass_floor_pct=90.0,
    )
    landing = bundle["landing.html"]
    deck = bundle["deck.html"]
    wp = bundle["whitepaper.html"]

    for name, html_src in (("landing", landing), ("deck", deck), ("whitepaper", wp)):
        assert not FORBIDDEN_GREEN_RE.search(html_src), f"Forbidden green color in {name}!"
        assert "data-sf-toggle-jargon" in html_src, f"Missing Plain-words toggle in {name}!"
        assert "data-sf-toggle-theme" in html_src, f"Missing Warm dark toggle in {name}!"
        assert "sf-appbar" in html_src, f"Missing single-line espresso appbar in {name}!"

    # Architectural SVG cutaway + Test a Failure + Honest Multi-SME boundary
    assert "PLATE I" in landing and "<svg" in landing
    assert "Test a Failure" in landing and "sf-state-waiting" in landing
    assert "What this page does not show" in landing

    # Archival Technical Whitepaper
    assert "PLATE I" in wp and "PLATE II" in wp and "PLATE III" in wp
    assert "Who Owns Which Check" in wp
    assert "What this paper does not prove" in wp

    # 12-Slide Editorial Deck with embedded S2S visual plates
    assert deck.count('class="sf-card sf-slide"') == 12
    assert "SLIDE 1 SCHEMATIC" in deck and "SLIDE 2 CHART" in deck and "SLIDE 7 PROOF" in deck

    # Per-startup bespoke domain schematics & distinct native product workbenches!
    from signalforge.gtm import build_workbench_html

    for slug, tpl, marker, wb_marker in (
        ("robosafe-gate", "robotics", "Robot Cell Force", "tqSlider"),
        ("finaudit-desk", "finance", "Double-Entry Tie-Out", "toggleFinGap"),
        ("iot-telemetry-qc", "iot", "Live Edge Sensor Fleet", "quarantineNode"),
        ("medreg-check", "medical", "Bench Test Waveform", "toggleMedFail"),
        ("biotrial-vault", "compliance", "Trial Site Privacy Scrub", "scrubPhi"),
    ):
        b = build_gtm_bundle(slug, slug.title(), tpl, "Manual errors.", "Teams", 95.0, 999, 2999, "Humans sign.")
        assert marker in b["landing.html"], f"Missing bespoke visual '{marker}' for {slug}"
        wb = build_workbench_html(slug, slug.title(), tpl)
        assert wb_marker in wb, f"Missing bespoke product UX '{wb_marker}' in workbench for {slug}"
        assert not FORBIDDEN_GREEN_RE.search(wb), f"Forbidden green color in {slug} workbench!"


def test_live_experience_route_and_assets() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_ex = _get(port, "/experience")
            assert st == 200
            assert not FORBIDDEN_GREEN_RE.search(html_ex)
            assert "data-sf-toggle-jargon" in html_ex
            assert "sf-stamp" in html_ex
            assert "Test a Failure" in html_ex
            assert "PLATE I" in html_ex

            st_c, css_raw = _get(port, "/ui/signal-desk.css")
            st_j, js_raw = _get(port, "/ui/signal-desk.js")
            assert st_c == 200 and ".sf-appbar" in css_raw
            assert st_j == 200 and "initEditorialChrome" in js_raw
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_signal_desk_css_and_gtm_editorial_laws()
    test_live_experience_route_and_assets()
    print("[PASS] 57th Suite: Sense-to-Silicon x Signal Desk Editorial UX Guards (Landing, Whitepaper, 12-Slide Deck & /experience) verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
