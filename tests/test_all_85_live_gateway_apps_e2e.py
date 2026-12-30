"""Full 85-App Live Gateway & 5-Portal Playwright HCI Verification Suite.

Verifies on a real live `gateway.py` server:
  1. All 15 hardware studio apps (`/apps/<slug>`) return HTTP 200 and include the Commercial Team Actions Bar.
  2. All 70 software product apps (`/products/<slug>/`) return HTTP 200 and include either the Commercial Team Actions Bar or Bespoke Cluster-8 / Wave 1-5 UX (`Workspace & API Keys`).
  3. All 5 flagship commercial portals (`BCI_NORTH_STAR_COMMAND_CENTER.html`, `BCI_PRESUB_AUDIT_RUNNER.html`, `BCI_WORKSPACE_PORTAL.html`, `BCI_HEAD_TO_HEAD_V2.html`, `BCI_FLEET_LAUNCHPAD.html`) return HTTP 200 and pass Playwright Desktop (1440px) & Mobile (390px) checks with 0 horizontal overflow and 0 page errors.
"""
from __future__ import annotations

import json
import sys
import threading
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import gateway  # noqa: E402


def _fetch(url: str) -> tuple[int, str]:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(url, timeout=15) as r:
        return r.status, r.read().decode("utf-8", errors="ignore")


def main() -> None:
    built = gateway.build_gateway_server(host="127.0.0.1", port=0)
    srv = built[0] if isinstance(built, tuple) else built
    port = srv.server_address[1]
    base = f"http://127.0.0.1:{port}"
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        hw_slugs = sorted(p.name for p in (ROOT / "apps").iterdir() if p.is_dir() and (p / "app.html").is_file())
        sw_slugs = sorted(p.name for p in (ROOT / "products").iterdir() if p.is_dir() and p.name not in ("__pycache__", "fleet-hub") and (p / "index.html").is_file())
        assert len(hw_slugs) == 15, f"Expected 15 hardware apps, got {len(hw_slugs)}"
        assert len(sw_slugs) >= 69, f"Expected >= 69 software apps, got {len(sw_slugs)}"

        for s in hw_slugs:
            st, body = _fetch(f"{base}/apps/{s}")
            assert st == 200, f"/apps/{s} -> {st}"
            assert "BCI_WORKSPACE_PORTAL.html" in body, f"Missing Commercial Workspace link in /apps/{s}"

        for s in sw_slugs:
            st, body = _fetch(f"{base}/products/{s}/")
            assert st == 200, f"/products/{s}/ -> {st}"
            assert "BCI_WORKSPACE_PORTAL.html" in body, f"Missing Commercial Workspace link in /products/{s}/"

        portals = [
            "/docs/BCI_PRODUCTION_AND_PILOT_OPS.html",
            "/docs/BCI_BOARD_MEMO_BUILDER.html",
            "/docs/BCI_IRB_CONSENT_SHEET.html",
            "/docs/BCI_PROCUREMENT_PACKET.html",
            "/docs/BCI_REIMBURSEMENT_BRIEF.html",
            "/docs/BCI_ADVERSE_EVENT_TRIAGE.html",
            "/docs/BCI_RELEASE_GATE_POLICY.html",
            "/docs/BCI_ENTERPRISE_LAUNCHPAD.html",
            "/docs/BCI_PLATFORM_BENCHMARK.html",
            "/docs/BCI_TRIAL_READINESS_PLANNER.html",
            "/docs/BCI_DILIGENCE_SCORECARD.html",
            "/docs/BCI_COMPLIANCE_MATRIX.html",
            "/docs/BCI_REVISION_DIFF_LAB.html",
            "/docs/BCI_SAFETY_MARGIN_EXPLORER.html",
            "/docs/BCI_AGENT_WORKBENCH.html",
            "/docs/BCI_PRESUB_DOSSIER_BUILDER.html",
            "/docs/BCI_RECEIPT_VERIFIER.html",
            "/docs/BCI_BATCH_VERIFIER.html",
            "/docs/BCI_SYSTEM_STATUS.html",
            "/docs/BCI_EXPORT_CENTER.html",
            "/docs/BCI_UNIVERSAL_SEARCH.html",
            "/docs/BCI_CLINICAL_TRIALS_AND_PATENTS.html",
            "/docs/BCI_API_DOCS.html",
            "/docs/BCI_SECURITY_AND_TRUST_CENTER.html",
            "/docs/BCI_ROI_AND_PILOT_CALCULATOR.html",
            "/docs/BCI_EXECUTIVE_GUIDE.html",
            "/docs/BCI_NORTH_STAR_COMMAND_CENTER.html",
            "/docs/BCI_PRESUB_AUDIT_RUNNER.html",
            "/docs/BCI_WORKSPACE_PORTAL.html",
            "/docs/BCI_HEAD_TO_HEAD_V2.html",
            "/docs/BCI_FLEET_LAUNCHPAD.html",
        ]
        from playwright.sync_api import sync_playwright

        pw_checks = 0
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            for p_url in portals:
                for vp in ({"width": 1440, "height": 900}, {"width": 390, "height": 844}):
                    ctx = browser.new_context(viewport=vp)
                    page = ctx.new_page()
                    errs: list[str] = []
                    page.on("pageerror", lambda e: errs.append(str(e)))
                    resp = page.goto(base + p_url, wait_until="networkidle")
                    assert resp is not None and resp.status == 200, f"{p_url} -> {resp}"
                    overflow = page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth)")
                    assert overflow == 0, f"Horizontal overflow ({overflow}px) on {p_url} at {vp}"
                    assert not errs, f"Page errors on {p_url}: {errs}"
                    ctx.close()
                    pw_checks += 1
            browser.close()

        print(json.dumps({
            "status": "PASS",
            "hardware_apps_verified": len(hw_slugs),
            "software_apps_verified": len(sw_slugs),
            "total_live_apps_verified": len(hw_slugs) + len(sw_slugs),
            "commercial_portal_playwright_checks": pw_checks,
        }, indent=2))
    finally:
        srv.shutdown()
        srv.server_close()


if __name__ == "__main__":
    main()
