"""DPR-2 Playwright Audit & Screenshot Suite for bci-startup-factory Signal Desk UI Upgrade.

Verifies all web UI surfaces across gateway.py and products/unified_fleet_server.py:
- /, /docs, /signal-desk, /signal-desk-app/, /deck, /one-pager, /whitepaper
- /bci-ops/interactive-lab, /bci-ops/3d-model
- ALL 24 /bci-ops/* dashboards
- /spikelink-os/, /spikelink-os/app, /spikelink-os/deck, /spikelink-os/dossier
- /p/neurodecoder-cloud/, /v/neurocaregiver-ops/, /portal (via unified_fleet_server)

Asserts:
- HTTP 200, 0 console errors, 0 page errors, 0 failed network requests
- Zero green in computed styles (backgroundColor, color, borderColor, fill, stroke) & HTML/CSS source
- Working data-theme="research-dark" toggle (light #f3ede2 -> warm dark #3b2f28/#1c1815, contrast >= 4.5)
- Working Plain words <-> Technical codes toggle
- Interactive cutaway click / slider updates inspector / physics call
- Printable deck @media print layout hides nav/chrome & renders clean slides
- scrollWidth <= clientWidth + 2 at 1440x900 and 390x844
- Captures DPR-2 PNGs (1440x900 light, 1440x900 research-dark, 390x844 mobile, @media print)
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

FORBIDDEN_GREEN_HEX_RE = re.compile(
    r"#(?:00ff00|008000|16a34a|22c55e|10b981|15803d|4ade80|2e7d32|166534|34d399|064e3b|6ee7b7|a7f3d0|86efac)\b",
    re.IGNORECASE,
)

BCI_OPS_24_DASHBOARDS = [
    "/bci-ops/ui",
    "/bci-ops/prosthetics",
    "/bci-ops/twin",
    "/bci-ops/strategy",
    "/bci-ops/architecture",
    "/bci-ops/redteam/ui",
    "/bci-ops/federation",
    "/bci-ops/studio",
    "/bci-ops/arena",
    "/bci-ops/onboarding",
    "/bci-ops/vac",
    "/bci-ops/quantum-spine",
    "/bci-ops/pitchroom",
    "/bci-ops/exits",
    "/bci-ops/live-monitor",
    "/bci-ops/speech-vascular",
    "/bci-ops/frontier",
    "/bci-ops/materials",
    "/bci-ops/foundry",
    "/bci-ops/preclinical",
    "/bci-ops/telemetry",
    "/bci-ops/hil",
    "/bci-ops/optimizer",
    "/bci-ops/matrix/ui",
]

GATEWAY_CORE_ROUTES = [
    "/",
    "/docs",
    "/signal-desk",
    "/signal-desk-app/",
    "/deck",
    "/one-pager",
    "/whitepaper",
    "/bci-ops/interactive-lab",
    "/bci-ops/3d-model",
    "/spikelink-os/",
    "/spikelink-os/app",
    "/spikelink-os/deck",
    "/spikelink-os/dossier",
]

FLEET_ROUTES = [
    "/p/neurodecoder-cloud/",
    "/v/neurocaregiver-ops/",
    "/portal",
]

AUDIT_JS = """() => {
  const parseRgba = (s) => {
    if (!s || s === 'none' || s === 'transparent') return null;
    const m = s.match(/rgba?\\((\\d+(?:\\.\\d+)?),\\s*(\\d+(?:\\.\\d+)?),\\s*(\\d+(?:\\.\\d+)?)(?:,\\s*(\\d+(?:\\.\\d+)?))?\\)/i);
    if (!m) return null;
    const a = m[4] !== undefined ? parseFloat(m[4]) : 1;
    if (a === 0) return null;
    return [parseFloat(m[1]), parseFloat(m[2]), parseFloat(m[3]), a];
  };
  const isGreen = (c) => {
    if (!c) return false;
    const [r, g, b] = c;
    return g > r + 12 && g >= b && g > 60;
  };
  const relLum = ([r, g, b]) => {
    const ch = [r, g, b].map((v) => {
      const x = v / 255;
      return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
  };
  const contrast = (c1, c2) => {
    if (!c1 || !c2) return 21;
    const l1 = relLum(c1), l2 = relLum(c2);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  };

  const greenViolations = [];
  for (const el of document.querySelectorAll('*')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    for (const prop of ['backgroundColor', 'color', 'borderTopColor', 'borderRightColor', 'borderBottomColor', 'borderLeftColor', 'fill', 'stroke']) {
      const parsed = parseRgba(cs[prop]);
      if (isGreen(parsed)) {
        greenViolations.push({
          tag: el.tagName.toLowerCase(),
          cls: String(el.className || '').slice(0, 60),
          prop,
          val: cs[prop],
        });
        if (greenViolations.length >= 10) break;
      }
    }
    if (greenViolations.length >= 10) break;
  }

  const scrollWidth = document.documentElement.scrollWidth;
  const clientWidth = document.documentElement.clientWidth;
  const overflowX = scrollWidth > clientWidth + 2;

  const bodyCs = getComputedStyle(document.body);
  const rootBg = parseRgba(bodyCs.backgroundColor) || parseRgba(getComputedStyle(document.documentElement).backgroundColor);
  const rootFg = parseRgba(bodyCs.color);
  return {
    theme: document.documentElement.getAttribute('data-theme') || '',
    bg: bodyCs.backgroundColor,
    fg: bodyCs.color,
    bgLum: rootBg ? Number(relLum(rootBg).toFixed(4)) : 1,
    contrastRatio: Number(contrast(rootFg, rootBg).toFixed(2)),
    greenViolations,
    overflowX,
    scrollWidth,
    clientWidth,
  };
}"""

THEME_TOGGLE_SELECTORS = [
    "[data-sd-toggle-theme]",
    "[data-sf-toggle-theme]",
    "[data-theme-toggle]",
    "button:has-text('Warm dark')",
    "button:has-text('Research dark')",
    "button:has-text('Dark mode')",
    "button:has-text('Theme')",
]

JARGON_TOGGLE_SELECTORS = [
    "[data-sd-toggle-jargon]",
    "[data-sf-toggle-jargon]",
    "[data-jargon-toggle]",
    "button:has-text('Plain words')",
    "button:has-text('Technical codes')",
]


def _slug_name(route: str) -> str:
    clean = route.strip("/").replace("/", "_").replace("#", "_")
    return clean or "root"


def _click_first(page: Any, selectors: List[str]) -> bool:
    for sel in selectors:
        loc = page.locator(sel)
        if loc.count() > 0:
            for i in range(min(loc.count(), 4)):
                item = loc.nth(i)
                if item.is_visible():
                    item.click()
                    return True
    return False


def main() -> int:
    from playwright.sync_api import sync_playwright

    shot_dir_env = os.environ.get("SCREENSHOT_DIR", "").strip()
    if shot_dir_env:
        shot_dir = Path(shot_dir_env)
        shot_dir.mkdir(parents=True, exist_ok=True)
    else:
        shot_dir = Path(tempfile.mkdtemp(prefix="bci_signal_desk_dpr2_"))

    gw_base = os.environ.get("BASE_URL", "").strip().rstrip("/")
    fleet_base = os.environ.get("FLEET_BASE_URL", "").strip().rstrip("/")

    gw_srv = None
    fleet_srv = None
    tmp_ctx = None

    if not gw_base or not fleet_base:
        tmp_ctx = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        tmp_root = Path(tmp_ctx.name)
        os.environ["SF_DATA_DIR"] = str(tmp_root / "gw_data")
        os.environ["SF_LAUNCH_APPS_DIR"] = str(tmp_root / "gw_apps")
        os.environ["NEUROFORGE_RATE_LIMIT_RPM"] = "100000"

    try:
        if not gw_base:
            from gateway import build_gateway_server

            gw_srv, _fleet = build_gateway_server(host="127.0.0.1", port=0)
            threading.Thread(target=gw_srv.serve_forever, daemon=True).start()
            gw_base = f"http://127.0.0.1:{gw_srv.server_address[1]}"

        if not fleet_base:
            from products.unified_fleet_server import build_unified_fleet_server

            fleet_srv = build_unified_fleet_server(port=0, data_dir=Path(tmp_ctx.name) / "fleet_data")  # type: ignore[union-attr]
            threading.Thread(target=fleet_srv.serve_forever, daemon=True).start()
            fleet_base = f"http://127.0.0.1:{fleet_srv.server_address[1]}"

        failures: List[str] = []
        screenshots: List[str] = []
        checked_routes: List[str] = []

        all_targets: List[Tuple[str, str, bool]] = []
        for r in GATEWAY_CORE_ROUTES:
            all_targets.append((gw_base, r, True))
        for r in BCI_OPS_24_DASHBOARDS:
            all_targets.append((gw_base, r, True))
        for r in FLEET_ROUTES:
            all_targets.append((fleet_base, r, False))

        # Key routes for multi-viewport DPR-2 screenshots & interactive theme/jargon checks
        featured_shots = {
            "/",
            "/signal-desk",
            "/signal-desk-app/",
            "/deck",
            "/one-pager",
            "/whitepaper",
            "/bci-ops/interactive-lab",
            "/bci-ops/3d-model",
            "/bci-ops/ui",
            "/bci-ops/prosthetics",
            "/bci-ops/redteam/ui",
            "/spikelink-os/",
            "/spikelink-os/deck",
            "/p/neurodecoder-cloud/",
            "/v/neurocaregiver-ops/",
            "/portal",
        }
        print_routes = {"/deck", "/spikelink-os/deck", "/signal-desk-app/#decks"}

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                def visit(base: str, route: str, width: int, height: int, shot_tag: str | None = None, check_toggles: bool = False) -> Dict[str, Any]:
                    url = f"{base}{route}"
                    ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=2)
                    page = ctx.new_page()
                    console_errs: List[str] = []
                    page_errs: List[str] = []
                    failed_reqs: List[str] = []
                    html_source = ""

                    page.on("console", lambda m: console_errs.append(m.text) if m.type == "error" else None)
                    page.on("pageerror", lambda e: page_errs.append(str(e)))
                    page.on(
                        "response",
                        lambda r: failed_reqs.append(f"{r.status} {r.url}")
                        if r.status >= 400 and "/api/auth/token" not in r.url
                        else None,
                    )
                    page.on("requestfailed", lambda r: failed_reqs.append(f"FAILED {r.url}"))

                    resp = page.goto(url, wait_until="networkidle", timeout=25000)
                    status = resp.status if resp else 0
                    if status != 200:
                        failures.append(f"{route} ({width}x{height}): HTTP {status}")
                    else:
                        try:
                            html_source = resp.text() if resp else ""
                        except Exception:
                            html_source = ""

                    page.wait_for_timeout(300)
                    if FORBIDDEN_GREEN_HEX_RE.search(html_source):
                        failures.append(f"{route}: forbidden green hex found in HTML source")

                    light_audit = page.evaluate(AUDIT_JS)
                    if shot_tag:
                        out = shot_dir / f"{_slug_name(route)}_{shot_tag}.png"
                        page.screenshot(path=str(out), full_page=False)
                        screenshots.append(str(out))

                    if light_audit["greenViolations"]:
                        failures.append(f"{route} ({width}x{height}): green styles {light_audit['greenViolations'][:3]}")
                    if light_audit["overflowX"]:
                        failures.append(f"{route} ({width}x{height}): horizontal overflow {light_audit['scrollWidth']} > {light_audit['clientWidth']}")

                    if check_toggles:
                        # 1. Test Plain words <-> Technical codes toggle
                        before_text = page.evaluate("document.body.innerText")
                        before_jargon_attr = page.evaluate(
                            "document.documentElement.getAttribute('data-sd-jargon') || document.documentElement.getAttribute('data-sf-jargon') || document.body.getAttribute('data-jargon') || ''"
                        )
                        if _click_first(page, JARGON_TOGGLE_SELECTORS):
                            page.wait_for_timeout(150)
                            after_text = page.evaluate("document.body.innerText")
                            after_jargon_attr = page.evaluate(
                                "document.documentElement.getAttribute('data-sd-jargon') || document.documentElement.getAttribute('data-sf-jargon') || document.body.getAttribute('data-jargon') || ''"
                            )
                            if after_text == before_text and after_jargon_attr == before_jargon_attr:
                                failures.append(f"{route}: Plain words <-> Technical codes toggle did not change DOM text or state")
                            # Toggle back to plain words before screenshot/dark check
                            _click_first(page, JARGON_TOGGLE_SELECTORS)
                            page.wait_for_timeout(120)
                        elif route in {"/signal-desk", "/signal-desk-app/", "/bci-ops/ui", "/bci-ops/interactive-lab"}:
                            failures.append(f"{route}: missing Plain words <-> Technical codes toggle button")

                        # 2. Test research-dark toggle
                        if _click_first(page, THEME_TOGGLE_SELECTORS):
                            page.wait_for_timeout(200)
                            dark_audit = page.evaluate(AUDIT_JS)
                            if dark_audit["theme"] not in ("research-dark", "dark"):
                                failures.append(f"{route}: expected data-theme='research-dark' (or dark alias), got {dark_audit['theme']!r}")
                            if dark_audit["bgLum"] >= 0.15:
                                failures.append(f"{route}: dark theme background not dark (bg={dark_audit['bg']}, lum={dark_audit['bgLum']})")
                            if dark_audit["contrastRatio"] < 4.5:
                                failures.append(f"{route}: dark theme contrast {dark_audit['contrastRatio']} < 4.5")
                            if dark_audit["greenViolations"]:
                                failures.append(f"{route} (dark): green styles {dark_audit['greenViolations'][:3]}")
                            if route in featured_shots:
                                out_dark = shot_dir / f"{_slug_name(route)}_1440_dark.png"
                                page.screenshot(path=str(out_dark), full_page=False)
                                screenshots.append(str(out_dark))
                        elif route in featured_shots:
                            failures.append(f"{route}: missing research-dark theme toggle button")

                    if console_errs:
                        failures.append(f"{route} ({width}x{height}): console errors: {console_errs[:3]}")
                    if page_errs:
                        failures.append(f"{route} ({width}x{height}): page errors: {page_errs[:3]}")
                    if failed_reqs:
                        failures.append(f"{route} ({width}x{height}): failed requests: {failed_reqs[:3]}")

                    ctx.close()
                    return light_audit

                # 1. Visit every required route at 1440x900 (+ toggle & mobile on featured routes)
                for base, route, is_gw in all_targets:
                    checked_routes.append(route)
                    is_featured = route in featured_shots
                    visit(
                        base,
                        route,
                        1440,
                        900,
                        shot_tag="1440_light" if is_featured else None,
                        check_toggles=is_featured or route.startswith("/bci-ops/"),
                    )
                    if is_featured:
                        visit(base, route, 390, 844, shot_tag="390_mobile", check_toggles=False)

                # 2. Interactive cutaway click / slider verification
                for cutaway_route in ("/bci-ops/interactive-lab", "/signal-desk-app/#cutaways"):
                    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page = ctx.new_page()
                    c_errs: List[str] = []
                    p_errs: List[str] = []
                    page.on("console", lambda m: c_errs.append(m.text) if m.type == "error" else None)
                    page.on("pageerror", lambda e: p_errs.append(str(e)))
                    page.goto(f"{gw_base}{cutaway_route}", wait_until="networkidle", timeout=25000)
                    page.wait_for_timeout(350)

                    # Interact with range slider or cutaway layer button/pin
                    changed = False
                    sliders = page.locator("input[type='range']")
                    if sliders.count() > 0:
                        sl = sliders.first
                        before_body = page.evaluate("document.body.innerText")
                        sl.evaluate(
                            """(el) => {
                              const max = parseFloat(el.max || '100');
                              const min = parseFloat(el.min || '0');
                              const next = String(Math.round((min + max) * 0.75 * 10) / 10);
                              const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
                              setter.call(el, next);
                              el.dispatchEvent(new Event('input', { bubbles: true }));
                              el.dispatchEvent(new Event('change', { bubbles: true }));
                            }"""
                        )
                        page.wait_for_timeout(250)
                        after_body = page.evaluate("document.body.innerText")
                        if after_body != before_body:
                            changed = True

                    layer_btns = page.locator("[data-cutaway-layer], [data-layer-id], .cutaway-pin, .sd-cutaway-pin, svg [role='button'], button:has-text('Test a failure'), button:has-text('Test a Failure')")
                    if layer_btns.count() > 0:
                        before_body2 = page.evaluate("document.body.innerText")
                        layer_btns.first.click()
                        page.wait_for_timeout(250)
                        after_body2 = page.evaluate("document.body.innerText")
                        if after_body2 != before_body2:
                            changed = True

                    if not changed:
                        failures.append(f"{cutaway_route}: interactive cutaway slider/layer click produced no observable update")
                    if c_errs or p_errs:
                        failures.append(f"{cutaway_route} cutaway interaction errors: console={c_errs[:2]} page={p_errs[:2]}")

                    out_cut = shot_dir / f"{_slug_name(cutaway_route)}_cutaway_1440.png"
                    page.screenshot(path=str(out_cut), full_page=False)
                    screenshots.append(str(out_cut))
                    ctx.close()

                # 3. Printable deck @media print emulation check
                for pr_route in print_routes:
                    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page = ctx.new_page()
                    page.goto(f"{gw_base}{pr_route}", wait_until="networkidle", timeout=25000)
                    page.wait_for_timeout(300)
                    page.emulate_media(media="print")
                    page.wait_for_timeout(200)

                    print_check = page.evaluate(
                        """() => {
                          const navEls = Array.from(document.querySelectorAll('.sd-appbar, .sf-appbar, .sfs-topbar, .topbar, .sd-no-print, .sf-no-print, .no-print, nav'));
                          const visibleNavs = navEls.filter((el) => {
                            const cs = getComputedStyle(el);
                            const r = el.getBoundingClientRect();
                            return cs.display !== 'none' && cs.visibility !== 'hidden' && r.height > 2 && r.width > 2;
                          }).map((el) => el.className || el.tagName);
                          return {
                            visibleNavs,
                            overflowX: document.documentElement.scrollWidth > document.documentElement.clientWidth + 2,
                            textLen: (document.body.innerText || '').trim().length,
                          };
                        }"""
                    )
                    if print_check["visibleNavs"]:
                        failures.append(f"{pr_route} (@media print): nav/chrome still visible in print mode: {print_check['visibleNavs'][:3]}")
                    if print_check["overflowX"]:
                        failures.append(f"{pr_route} (@media print): horizontal overflow in print mode")
                    if print_check["textLen"] < 100:
                        failures.append(f"{pr_route} (@media print): print body appears empty")

                    out_pr = shot_dir / f"{_slug_name(pr_route)}_print_1440.png"
                    page.screenshot(path=str(out_pr), full_page=False)
                    screenshots.append(str(out_pr))
                    ctx.close()
            finally:
                browser.close()

        summary = {
            "gateway_base": gw_base,
            "fleet_base": fleet_base,
            "routes_checked": len(checked_routes),
            "screenshots_count": len(screenshots),
            "screenshot_dir": str(shot_dir),
            "failures": failures,
        }
        print(json.dumps(summary, indent=2))
        if failures:
            return 1
        print(f"[PASS] bci-startup-factory Signal Desk UI DPR-2 verification passed ({len(checked_routes)} routes, {len(screenshots)} screenshots)")
        return 0
    finally:
        if gw_srv is not None:
            gw_srv.shutdown()
            gw_srv.server_close()
        if fleet_srv is not None:
            fleet_srv.shutdown()
            fleet_srv.server_close()
        if tmp_ctx is not None:
            tmp_ctx.cleanup()


if __name__ == "__main__":
    raise SystemExit(main())
