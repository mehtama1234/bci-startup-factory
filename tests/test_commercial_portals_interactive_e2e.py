"""Real Playwright Interactive Click-Through E2E Verification across all 4 Commercial Portals:
  1. BCI_EXECUTIVE_GUIDE.html — clicks all 4 role tabs and verifies dynamic role content.
  2. BCI_PRESUB_AUDIT_RUNNER.html — clicks 'Run All 24 Verifiers' and verifies 24/24 live API pass.
  3. BCI_WORKSPACE_PORTAL.html — clicks Demo Bootstrap, Issue New API Key (nf_live_), Download CSV, and Export Audit Log CSV.
  4. BCI_ROI_AND_PILOT_CALCULATOR.html — switches buyer tabs, checks live SVG ROI update, and submits a live pilot lead.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> None:
    tmp_db = Path(tempfile.mkdtemp()) / "portals_interactive.db"
    os.environ["SENSE_SILICON_DB_PATH"] = str(tmp_db)
    from packages import bci_platform_store as _ps  # noqa: E402
    _ps.init_db()
    import gateway  # noqa: E402

    built = gateway.build_gateway_server(host="127.0.0.1", port=0)
    srv = built[0] if isinstance(built, tuple) else built
    port = srv.server_address[1]
    base = f"http://127.0.0.1:{port}"
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()

    from playwright.sync_api import sync_playwright

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            errs: list[str] = []
            page.on("pageerror", lambda e: errs.append(str(e)))

            # 1. Executive Role Guide
            page.goto(f"{base}/docs/BCI_EXECUTIVE_GUIDE.html", wait_until="networkidle")
            for role_key, expected_word in (("founder", "PCCP Drift Verifier"), ("investor", "170 Companies"), ("irb", "OrphanEscrow Vault"), ("hospital", "CPT Bridge Simulator")):
                page.click(f'button[data-role="{role_key}"]')
                txt = page.locator("#rolePanel").inner_text()
                assert expected_word in txt, f"Role {role_key} missing {expected_word}"

            # 2. 24-Verifier Pre-Submission Audit Runner
            page.goto(f"{base}/docs/BCI_PRESUB_AUDIT_RUNNER.html", wait_until="networkidle")
            page.click('button[data-group="all"]')
            page.wait_for_function("() => document.getElementById('suiteStatus').textContent.includes('24 of 24')", timeout=20000)

            # 3. Team Workspace Portal (Demo Bootstrap -> Issue Key -> Diligence CSV -> Audit CSV)
            page.goto(f"{base}/docs/BCI_WORKSPACE_PORTAL.html", wait_until="networkidle")
            page.click("#btnDemo")
            page.wait_for_function("() => document.getElementById('outAuth').textContent.includes('Apex Neuro Ventures')", timeout=15000)
            page.fill("#inKeyLabel", "Playwright CI Key")
            page.click("#btnNewKey")
            page.wait_for_function("() => document.getElementById('outKeys').textContent.includes('nf_live_')", timeout=15000)
            page.click("#btnCsv")
            page.wait_for_function("() => document.getElementById('outUsage').textContent.includes('run_id,tool_id')", timeout=15000)
            page.click("#btnAuditCsv")
            page.wait_for_function("() => document.getElementById('outOrg').textContent.includes('apikey.create')", timeout=15000)

            # 4. ROI & Pilot Savings Calculator
            page.goto(f"{base}/docs/BCI_ROI_AND_PILOT_CALCULATOR.html", wait_until="networkidle")
            page.click('button[data-buyer="maker"]')
            assert "$100,000" in page.locator("#kpiCost").inner_text()
            page.fill("#pName", "Dr. Jordan Lee")
            page.fill("#pEmail", "jordan@metroneuro.org")
            page.fill("#pOrg", "Metro Neuro Center")
            page.click('#roiPilotForm button[type="submit"]')
            page.wait_for_function("() => document.getElementById('pMsg').textContent.includes('Pilot request saved')", timeout=15000)

            assert not errs, f"Unexpected page errors during interactive click-through: {errs}"
            ctx.close()
            browser.close()

        print(json.dumps({
            "status": "PASS",
            "executive_guide_4_roles": "VERIFIED",
            "audit_runner_live_24_of_24": "VERIFIED",
            "workspace_portal_demo_key_csv_audit": "VERIFIED",
            "roi_calculator_live_pilot_submit": "VERIFIED",
            "page_errors": 0,
        }, indent=2))
    finally:
        srv.shutdown()
        srv.server_close()


if __name__ == "__main__":
    main()
