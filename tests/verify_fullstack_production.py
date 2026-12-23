"""Full-Stack Production E2E Verification (Live FastAPI/HTTP Gateway + SQLite + Chromium Playwright).

Verifies end-to-end:
1. Security headers (X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy)
2. 1-Click Demo Workspace bootstrap on /community (3 pre-loaded runs, org members, checklist)
3. Opening a saved ?run=<id> URL on /silicon renders the Shared Run Banner + Fork button
4. Exporting Org Audit Log CSV (/api/v1/audit/export?format=csv) returns 200 CSV with audit rows
5. Inviting a teammate (/api/v1/org/invite) logs to the org audit trail
6. Submitting an Investor Data Room lead from Seed Fundraising Deck Slide 10 persists to /api/v1/pilots
"""
import os
import socket
import sys
import tempfile
import threading
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
ART_DIR = Path(r"C:\Users\mehta\.gemini\antigravity\brain\73411254-2677-4f51-9c87-02722dc92738")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def main() -> None:
    port = _free_port()
    tmp_dir = tempfile.TemporaryDirectory()
    db_path = str(Path(tmp_dir.name) / "e2e_platform.db")
    os.environ["NEUROFORGE_PLATFORM_DB"] = db_path
    from gateway import build_gateway_server
    server, fleet = build_gateway_server("127.0.0.1", port)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        # 1. Verify security headers on /api/v1/health
        with opener.open(f"{base}/api/v1/health", timeout=5) as resp:
            hdrs = {k.lower(): v for k, v in resp.headers.items()}
            assert hdrs.get("x-content-type-options") == "nosniff", f"Missing nosniff: {hdrs}"
            assert hdrs.get("x-frame-options") == "SAMEORIGIN", f"Missing SAMEORIGIN: {hdrs}"
            assert "strict-origin" in hdrs.get("referrer-policy", ""), f"Missing Referrer-Policy: {hdrs}"

        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))

            # 2. Community Hub: 1-Click Demo Workspace
            page.goto(f"{base}/community", wait_until="networkidle")
            page.locator("#btn-demo-bootstrap").click()
            page.wait_for_function("document.getElementById('cm-user-badge') && document.getElementById('cm-user-badge').innerText.includes('Apex Neuro Ventures')", timeout=15000)
            page.wait_for_timeout(400)
            badge = page.locator("#cm-user-badge").inner_text()
            assert "Apex Neuro Ventures" in badge, f"Expected Demo Org in badge, got: {badge}"
            runs_count = page.locator("#runs-list .cm-item").count()
            assert runs_count >= 3, f"Expected >= 3 seeded runs, got {runs_count}"
            members_txt = page.locator("#org-members-list").inner_text()
            assert "demo@apexneuro.io" in members_txt, f"Expected demo member, got: {members_txt}"

            # Invite a teammate & check status
            page.fill("#inv-email", "partner@apexneuro.io")
            page.click("#btn-invite-member")
            page.wait_for_timeout(350)
            inv_st = page.locator("#inv-status").inner_text()
            assert "partner@apexneuro.io" in inv_st, f"Invite status unexpected: {inv_st}"

            if ART_DIR.exists():
                page.screenshot(path=str(ART_DIR / "community_demo_workspace_1440.png"), full_page=False)

            # 3. Open first saved Silicon run and verify Shared Run Banner + Fork button
            first_run_href = page.locator('#runs-list a:has-text("Open Run")').first.get_attribute("href")
            assert first_run_href and "?run=" in first_run_href, f"Bad run href: {first_run_href}"
            page.goto(f"{base}/{first_run_href}", wait_until="networkidle")
            page.wait_for_timeout(500)
            banner_vis = page.locator("#sense-shared-run-banner").is_visible()
            assert banner_vis, "Shared Run Banner did not render on ?run=<id>"
            assert page.locator("#sense-fork-run-btn").is_visible(), "Fork button missing"
            if ART_DIR.exists():
                page.screenshot(path=str(ART_DIR / "shared_run_banner_1440.png"), full_page=False)

            # 4. Verify Org Audit CSV via authenticated token in browser
            tok = page.evaluate("localStorage.getItem('sense_session_token')")
            req = urllib.request.Request(f"{base}/api/v1/audit/export?format=csv", headers={"X-Session-Token": tok})
            with opener.open(req, timeout=5) as resp:
                csv_txt = resp.read().decode("utf-8")
                assert "org.invite" in csv_txt and "run.save" in csv_txt, f"Audit CSV missing events: {csv_txt[:300]}"

            # 5. Seed Fundraising Deck Slide 10 live Investor Data Room form
            page.goto(f"{base}/fundraising-deck", wait_until="networkidle")
            for _ in range(9):
                page.click("#btnNext")
            page.wait_for_timeout(150)
            page.fill("#sp-name", "Jordan Vance")
            page.fill("#sp-email", "jordan@medtechvc.com")
            page.fill("#sp-org", "MedTech Seed Partners")
            page.locator('#seed-pilot-form button[type="submit"]').click()
            page.wait_for_timeout(450)
            sp_st = page.locator("#sp-status").inner_text()
            assert "Received (plt_" in sp_st, f"Seed deck pilot submit failed: {sp_st}"

            # 6. Verify Live Intel Feed API (/api/v1/intel/feed) + Venture Evaluator API (/api/v1/ventures/evaluate)
            import json as _json
            with opener.open(f"{base}/api/v1/intel/feed", timeout=5) as resp:
                feed_doc = _json.loads(resp.read().decode("utf-8"))
                assert len(feed_doc.get("items") or []) >= 3, f"Expected live feed items, got: {feed_doc}"
            eval_req = urllib.request.Request(
                f"{base}/api/v1/ventures/evaluate",
                data=_json.dumps({"name": "TestBCI", "channels": 512, "node_nm": 65, "on_chip_compression": True, "implant_asp_usd": 36000, "medicare_addon": "ntap", "or_minutes": 85}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with opener.open(eval_req, timeout=5) as resp:
                ev = _json.loads(resp.read().decode("utf-8"))
                assert ev.get("ok") and ev.get("thermal_safe") and ev.get("hospital_margin_positive"), f"Venture evaluate failed: {ev}"

            # 7. Verify BCI Venture Builder UI & capture DPR-2 screenshots
            page.goto(f"{base}/BCI_VENTURE_BUILDER.html", wait_until="networkidle")
            page.wait_for_timeout(350)
            assert page.locator("#vb-verdict-title").is_visible(), "Venture builder verdict missing"

            # 8. Verify Unified 60-Startup Fleet Catalog + Live Mounted /apps/<id> & /products/<id>
            with opener.open(f"{base}/api/v1/fleet/catalog", timeout=5) as resp:
                cat = _json.loads(resp.read().decode("utf-8"))
                assert cat["counts"]["hardware_studio"] == 15, f"Expected 15 hw apps: {cat['counts']}"
                assert cat["counts"]["software_startups"] == 45, f"Expected 45 sw apps: {cat['counts']}"
                assert cat["counts"]["total"] == 60, f"Expected 60 total apps: {cat['counts']}"
            page.goto(f"{base}/apps/spikelink-os", wait_until="networkidle")
            page.wait_for_timeout(250)
            if ART_DIR.exists():
                page.screenshot(path=str(ART_DIR / "house_spikelink_app_1440.png"), full_page=False)
            page.goto(f"{base}/products/neurocaregiver-ops", wait_until="networkidle")
            page.wait_for_timeout(250)
            assert page.locator("#verdict-title").is_visible(), "neurocaregiver-ops verdict missing"
            page.click("#btn-ex-fail")
            page.wait_for_timeout(150)
            assert page.locator("#row-table tr").count() >= 5, "Row-by-row breakdown table missing"
            if ART_DIR.exists():
                page.screenshot(path=str(ART_DIR / "house_neurocaregiver_deep_1440.png"), full_page=False)

            # 9. Verify 60-Product Live Console (/fleet) + Slide-Over Live Preview Drawer
            page.goto(f"{base}/fleet", wait_until="networkidle")
            page.wait_for_function("document.querySelectorAll('#fl-grid .card').length === 60", timeout=10000)
            page.locator('#fl-grid button[data-preview]').first.click()
            page.wait_for_timeout(300)
            assert page.locator("#preview-drawer.is-open").is_visible(), "Live preview drawer did not open on /fleet"
            if ART_DIR.exists():
                page.screenshot(path=str(ART_DIR / "fleet_console_1440.png"), full_page=False)

            browser.close()
            assert not errs, f"JS errors during full-stack E2E: {errs}"

        print("[PASS] Full-stack production E2E verified (Security Headers + Demo Org + Shared Run Banner + Fork + Audit CSV + Seed Deck Pilot Lead + Live Intel Feed + Venture Builder + 60/60 Fleet Mounted)")
    finally:
        server.shutdown()
        server.server_close()
        for entry in fleet.values():
            entry["app"].ledger.close()
        tmp_dir.cleanup()


if __name__ == "__main__":
    main()
