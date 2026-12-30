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
            page.wait_for_function("() => document.getElementById('outAuth').textContent.includes('Apex Neuro Ventures')", timeout=30000)
            page.fill("#inKeyLabel", "Playwright CI Key")
            page.click("#btnNewKey")
            page.wait_for_function("() => document.getElementById('outKeys').textContent.includes('nf_live_')", timeout=30000)
            page.click("#btnCsv")
            page.wait_for_function("() => document.getElementById('outUsage').textContent.includes('run_id,tool_id')", timeout=30000)
            page.click("#btnAuditCsv")
            page.wait_for_function("() => document.getElementById('outOrg').textContent.includes('apikey.create')", timeout=30000)

            # 4. ROI & Pilot Savings Calculator
            page.goto(f"{base}/docs/BCI_ROI_AND_PILOT_CALCULATOR.html", wait_until="networkidle")
            page.click('button[data-buyer="maker"]')
            assert "$100,000" in page.locator("#kpiCost").inner_text()
            page.fill("#pName", "Dr. Jordan Lee")
            page.fill("#pEmail", "jordan@metroneuro.org")
            page.fill("#pOrg", "Metro Neuro Center")
            page.click('#roiPilotForm button[type="submit"]')
            page.wait_for_function("() => document.getElementById('pMsg').textContent.includes('Pilot request saved')", timeout=30000)

            # 5. Batch CSV Verifier (5-Row Sample Batch)
            page.goto(f"{base}/docs/BCI_BATCH_VERIFIER.html", wait_until="networkidle")
            page.click("#btnSampleBatch")
            page.wait_for_function("() => document.getElementById('batchBanner').textContent.includes('Batch Complete')", timeout=30000)

            # 6. Cryptographic Receipt Verifier (Authentic -> Tamper -> 6-Seal Bundle Verify)
            page.goto(f"{base}/docs/BCI_RECEIPT_VERIFIER.html", wait_until="networkidle")
            page.click("#btnRunValid")
            page.wait_for_function("() => document.getElementById('rcptBanner').textContent.includes('AUTHENTIC RECEIPT VERIFIED')", timeout=30000)
            page.click("#btnTamper")
            page.wait_for_function("() => document.getElementById('rcptBanner').textContent.includes('CHANGE DETECTED')", timeout=30000)
            page.click("#btnVerifyBundleDemo")
            page.wait_for_function("() => document.getElementById('bndBanner').textContent.includes('6-SEAL BUNDLE VERIFIED')", timeout=25000)

            # 7. Sealed Pre-Submission Dossier Builder
            page.goto(f"{base}/docs/BCI_PRESUB_DOSSIER_BUILDER.html", wait_until="networkidle")
            page.click("#btnBuildDossier")
            page.wait_for_function("() => document.getElementById('dosBanner').textContent.includes('DOSSIER SEALED')", timeout=30000)

            # 8. AI Agent & MCP Workbench (12-Tool JSON-RPC 2.0)
            page.goto(f"{base}/docs/BCI_AGENT_WORKBENCH.html", wait_until="networkidle")
            page.click("#btnToolsList")
            page.wait_for_function("() => document.getElementById('mcpOut').textContent.includes('neuroforge_release_manifest')", timeout=30000)

            # 9. Safety-Margin & Limit-Cliff Explorer
            page.goto(f"{base}/docs/BCI_SAFETY_MARGIN_EXPLORER.html", wait_until="networkidle")
            page.click("#pMri")
            page.wait_for_function("() => document.getElementById('swBanner').textContent.includes('SWEEP COMPLETE')", timeout=30000)

            # 10. Device Revision & Regression Diff Lab
            page.goto(f"{base}/docs/BCI_REVISION_DIFF_LAB.html", wait_until="networkidle")
            page.click("#prReg")
            page.wait_for_function("() => document.getElementById('diffBanner').textContent.includes('REGRESSION')", timeout=30000)

            # 11. 6-Standard Regulatory Compliance Matrix
            page.goto(f"{base}/docs/BCI_COMPLIANCE_MATRIX.html", wait_until="networkidle")
            page.wait_for_function("() => document.getElementById('matBanner').textContent.includes('COMPLIANCE MATRIX SEALED')", timeout=20000)

            # 12. 170-Company Diligence Scorecard
            page.goto(f"{base}/docs/BCI_DILIGENCE_SCORECARD.html", wait_until="networkidle")
            page.click('button[data-co="Neuralink"]')
            page.wait_for_function("() => document.getElementById('dilBanner').textContent.includes('DILIGENCE SCORECARD SEALED')", timeout=30000)

            # 13. Multi-Site Trial & Rollout Readiness Planner
            page.goto(f"{base}/docs/BCI_TRIAL_READINESS_PLANNER.html", wait_until="networkidle")
            page.click("#pImpTrial")
            page.wait_for_function("() => document.getElementById('planBanner').textContent.includes('ROLLOUT PLAN SEALED')", timeout=30000)

            # 14. IQ/OQ/PQ Reproducibility & Latency Benchmark
            page.goto(f"{base}/docs/BCI_PLATFORM_BENCHMARK.html", wait_until="networkidle")
            page.click("#btnRunBench")
            page.wait_for_function("() => document.getElementById('bmBanner').textContent.includes('IQ/OQ/PQ QUALIFIED')", timeout=20000)

            # 15. Enterprise Launchpad
            page.goto(f"{base}/docs/BCI_ENTERPRISE_LAUNCHPAD.html", wait_until="networkidle")
            page.wait_for_function("() => document.getElementById('manBanner').textContent.includes('LIVE MANIFEST SEALED')", timeout=30000)

            # 16. Hospital & MedTech Go-Live Release Gate Policy (GO -> NO-GO Fault Simulation)
            page.goto(f"{base}/docs/BCI_RELEASE_GATE_POLICY.html", wait_until="networkidle")
            page.click("#btnEvalPolicy")
            page.wait_for_function("() => document.getElementById('polBanner').textContent.includes('RELEASE DECISION: GO')", timeout=30000)
            page.check("#chkFault")
            page.click("#btnEvalPolicy")
            page.wait_for_function("() => document.getElementById('polBanner').textContent.includes('RELEASE DECISION: NO-GO')", timeout=30000)

            # 17. Post-Market Adverse-Event & Field-Safety Triage (5-Day MDR -> Routine Monitor)
            page.goto(f"{base}/docs/BCI_ADVERSE_EVENT_TRIAGE.html", wait_until="networkidle")
            page.click("#prMriUrgent")
            page.wait_for_function("() => document.getElementById('trgBanner').textContent.includes('IMMEDIATE_5_DAY_MDR')", timeout=30000)
            page.click("#prRoutine")
            page.wait_for_function("() => document.getElementById('trgBanner').textContent.includes('INTERNAL_CAPA_MONITOR')", timeout=30000)

            # 18. Hospital CFO & Payer Coverage Brief Builder
            page.goto(f"{base}/docs/BCI_REIMBURSEMENT_BRIEF.html", wait_until="networkidle")
            page.click("#prInpatient")
            page.wait_for_function("() => document.getElementById('rbBanner').textContent.includes('VIABLE_POSITIVE_MARGIN')", timeout=30000)

            # 19. Hospital IT, HIPAA & Purchasing Vendor Packet Builder
            page.goto(f"{base}/docs/BCI_PROCUREMENT_PACKET.html", wait_until="networkidle")
            page.click("#prVpc")
            page.wait_for_function("() => document.getElementById('pktBanner').textContent.includes('PROCUREMENT PACKET SEALED')", timeout=30000)

            # 20. IRB Patient Consent & Plain-Language Safety Fact Sheet
            page.goto(f"{base}/docs/BCI_IRB_CONSENT_SHEET.html", wait_until="networkidle")
            page.click("#prIrbBrain")
            page.wait_for_function("() => document.getElementById('irbBanner').textContent.includes('IRB FACT SHEET SEALED')", timeout=30000)

            # 21. Executive Board & Investment Committee Memo Builder
            page.goto(f"{base}/docs/BCI_BOARD_MEMO_BUILDER.html", wait_until="networkidle")
            page.click("#prBoardBrain")
            page.wait_for_function("() => document.getElementById('bmemoBanner').textContent.includes('APPROVE_PILOT_AND_CONTRACTING')", timeout=20000)

            # 22. Board & Investor Export Center (Live Sealed Master Evidence Bundle)
            page.goto(f"{base}/docs/BCI_EXPORT_CENTER.html", wait_until="networkidle")
            page.click("#btnDlBundle")
            page.wait_for_function("() => document.getElementById('bundleMsg').textContent.includes('BUNDLE SEALED')", timeout=30000)

            # 23. Production Launch, Real Lab CSV Validator & 14-Day Pilot Hub
            page.goto(f"{base}/docs/BCI_PRODUCTION_AND_PILOT_OPS.html", wait_until="networkidle")
            page.wait_for_function("() => document.getElementById('prodBanner').textContent.includes('PRODUCTION INFRASTRUCTURE READY')", timeout=30000)
            page.click("#btnCleanCsv")
            page.wait_for_function("() => document.getElementById('csvBanner').textContent.includes('LAB CSV SCHEMA VALID')", timeout=30000)
            page.click("#pHosp")
            page.wait_for_function("() => document.getElementById('pilotBanner').textContent.includes('14-DAY PILOT KIT SEALED')", timeout=30000)

            assert not errs, f"Unexpected page errors during interactive click-through: {errs}"
            ctx.close()
            browser.close()

        print(json.dumps({
            "status": "PASS",
            "interactive_portals_clicked_and_verified": 23,
            "page_errors": 0,
        }, indent=2))
    finally:
        srv.shutdown()
        srv.server_close()


if __name__ == "__main__":
    main()
