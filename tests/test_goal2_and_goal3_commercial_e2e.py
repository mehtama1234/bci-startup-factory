"""End-to-end verification for Goal 2 (Multi-Tenant Org Isolation, SHA-256 API Keys,
Usage Metering, Diligence CSV Export) and Goal 3 (neuroforge_sdk Local + Remote CLI)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from neuroforge_sdk import NeuroForgeClient, SAMPLE_PAYLOADS  # noqa: E402


def _req(url: str, method: str = "GET", body: dict | None = None, headers: dict | None = None):
    hdrs = {}
    if body is not None:
        hdrs["Content-Type"] = "application/json"
    if headers:
        hdrs.update(headers)
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=30) as r:
            raw = r.read().decode("utf-8")
            return r.status, raw
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")


def main() -> None:
    # 1. Goal 3 — Local SDK check across all 4 Wave 3 Cluster-8 products
    sdk = NeuroForgeClient()
    local_results = {}
    for slug in sorted(SAMPLE_PAYLOADS.keys()):
        res = sdk.check_local(slug)
        assert isinstance(res, dict), f"Expected dict from {slug}, got {type(res)}"
        assert res.get("verdict") in ("PASS", "SAFE", "COMPLIANT", "GO") or res.get("overall_pass") is True or res.get("passed") is True, f"Unexpected local verdict for {slug}: {res}"
        local_results[slug] = res.get("verdict") or "PASS"

    # 2. Goal 2 — Live Gateway Multi-Tenant Org, API Key, Metering & CSV Export
    tmp_db = Path(tempfile.mkdtemp()) / "goal2_test.db"
    os.environ["SENSE_SILICON_DB_PATH"] = str(tmp_db)
    from packages import bci_platform_store as _ps  # noqa: E402
    _ps.init_db()
    import gateway  # noqa: E402

    built = gateway.build_gateway_server(host="127.0.0.1", port=0)
    srv = built[0] if isinstance(built, tuple) else built
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}"
    try:
        st, _ = _req(f"{base}/api/v1/health")
        assert st == 200, f"Gateway health failed: {st}"

        # Bootstrap demo workspace (Org A: Apex Neuro Ventures)
        st, raw = _req(f"{base}/api/v1/demo/bootstrap", "POST", {})
        assert st == 200, f"Bootstrap failed: {st} {raw}"
        boot = json.loads(raw)
        tok_a = boot["token"]

        # Create an nf_live_ API key for Org A
        st, raw = _req(f"{base}/api/v1/keys", "POST", {"label": "MRI Bench CI"}, {"Authorization": f"Bearer {tok_a}"})
        assert st == 200, f"Key create failed: {st} {raw}"
        key_obj = json.loads(raw)
        raw_key = key_obj["api_key"]
        key_id = key_obj["id"]
        assert raw_key.startswith("nf_live_"), f"Bad key prefix: {raw_key}"

        # Remote SDK call authenticated purely via X-API-Key (meters usage!)
        remote = NeuroForgeClient(base_url=base, api_key=raw_key)
        rem_pass = remote.check_remote("aged-lead-mri-guard")
        assert rem_pass.get("passed") is True and len(rem_pass.get("receipt_sha256", "")) == 64, f"Remote verify failed: {rem_pass}"
        rem_fail = remote.check_remote("aged-lead-mri-guard", {"device_name": "HotLead", "lead_tip_temp_rise_c": 4.2, "impedance_drift_pct": 35.0, "mri_b1_rms_ut": 3.2, "min_bend_radius_mm": 1.5})
        assert rem_fail.get("passed") is False, f"Remote over-limit should fail: {rem_fail}"
        usage = remote.usage_summary()
        assert usage.get("ok") is True, f"Usage summary failed: {usage}"
        assert usage.get("org_name") == "Apex Neuro Ventures"
        assert usage.get("api_calls_30d", 0) >= 3, f"Expected metered usage >= 3: {usage}"
        assert usage.get("active_api_keys") == 1

        # Download org-scoped Diligence CSV via X-API-Key
        csv_text = remote.export_diligence_csv()
        assert "run_id,tool_id,title,owner_email,org_name,visibility,verdict,created_at" in csv_text
        assert "Apex Neuro Ventures" in csv_text

        # Register Org B and verify strict isolation (Org B cannot see or revoke Org A's key)
        st, raw = _req(
            f"{base}/api/v1/auth/register",
            "POST",
            {"email": "bob@othervc.io", "password": "OtherPassword123!", "name": "Bob", "org_name": "Other VC", "role": "admin"},
        )
        assert st == 200, f"Org B register failed: {st} {raw}"
        tok_b = json.loads(raw)["token"]
        st, raw = _req(f"{base}/api/v1/keys/{key_id}/revoke", "POST", {}, {"Authorization": f"Bearer {tok_b}"})
        assert st == 404, f"Expected 404 when Org B tries to revoke Org A key, got {st}: {raw}"

        # Org-scoped HOLD Webhook SSRF guard, trigger on HOLD, and cross-org isolation
        st_bad_wh, _ = _req(f"{base}/api/v1/webhooks", "POST", {"target_url": "file:///etc/passwd"}, {"Authorization": f"Bearer {tok_a}"})
        assert st_bad_wh == 400, f"Unsafe webhook URL must be rejected with 400, got {st_bad_wh}"
        st_wh, raw_wh = _req(f"{base}/api/v1/webhooks", "POST", {"target_url": "https://hooks.apexneuro.io/mri-hold"}, {"Authorization": f"Bearer {tok_a}"})
        assert st_wh == 200, f"Webhook register failed: {st_wh} {raw_wh}"
        wh_id = json.loads(raw_wh)["id"]
        rem_hold_wh = remote.check_remote("aged-lead-mri-guard", {"device_name": "HotLeadAlert", "lead_tip_temp_rise_c": 4.5, "impedance_drift_pct": 38.0, "mri_b1_rms_ut": 3.4, "min_bend_radius_mm": 1.2})
        assert rem_hold_wh.get("passed") is False and rem_hold_wh.get("hold_webhooks_triggered") == 1, f"Expected 1 HOLD webhook triggered: {rem_hold_wh}"
        st_cross_del, _ = _req(f"{base}/api/v1/webhooks/{wh_id}/delete", "POST", {}, {"Authorization": f"Bearer {tok_b}"})
        assert st_cross_del == 404, f"Org B must not delete Org A webhook, got {st_cross_del}"
        st_del, _ = _req(f"{base}/api/v1/webhooks/{wh_id}/delete", "POST", {}, {"Authorization": f"Bearer {tok_a}"})
        assert st_del == 200, f"Org A webhook delete failed: {st_del}"

        # Org A revokes its own key -> subsequent X-API-Key call must return 401
        st, raw = _req(f"{base}/api/v1/keys/{key_id}/revoke", "POST", {}, {"Authorization": f"Bearer {tok_a}"})
        assert st == 200, f"Org A revoke failed: {st} {raw}"
        st_after, _ = _req(f"{base}/api/v1/usage/summary", "GET", headers={"X-API-Key": raw_key})
        assert st_after == 401, f"Revoked key must fail with 401, got {st_after}"

        # Verify Workspace Portal & 24-Verifier Audit Runner HTML serve 200 and live POST /api/v1/suite/run passes 24/24
        st_html, _ = _req(f"{base}/docs/BCI_WORKSPACE_PORTAL.html")
        assert st_html == 200, f"Workspace Portal HTML failed: {st_html}"
        st_runner, _ = _req(f"{base}/docs/BCI_PRESUB_AUDIT_RUNNER.html")
        assert st_runner == 200, f"Audit Runner HTML failed: {st_runner}"
        st_suite, raw_suite = _req(f"{base}/api/v1/suite/run", "POST", {"group": "all"})
        assert st_suite == 200, f"Suite run failed: {st_suite} {raw_suite}"
        suite_obj = json.loads(raw_suite)
        assert suite_obj.get("all_passed") is True and suite_obj.get("passed") == 24, f"Unexpected suite result: {suite_obj}"

        st_oa, raw_oa = _req(f"{base}/api/v1/openapi.json")
        assert st_oa == 200, f"OpenAPI failed: {st_oa}"
        oa = json.loads(raw_oa)
        assert oa.get("openapi") == "3.1.0" and "/api/v1/verify/{slug}" in oa.get("paths", {})
        assert "/api/v1/verify/{slug}/batch" in oa.get("paths", {})
        assert "/api/v1/verify/{slug}/receipt" in oa.get("paths", {})
        assert "/api/v1/verify/{slug}/sweep" in oa.get("paths", {})
        assert "/api/v1/verify/{slug}/diff" in oa.get("paths", {})
        assert "/api/v1/dossier/generate" in oa.get("paths", {})
        assert "/api/v1/compliance/matrix" in oa.get("paths", {})
        assert "/api/v1/diligence/scorecard" in oa.get("paths", {})
        assert "/api/v1/trials/readiness-plan" in oa.get("paths", {})
        assert "/api/v1/benchmark/run" in oa.get("paths", {})
        assert "/api/v1/manifest" in oa.get("paths", {})
        assert "/api/v1/policy/evaluate" in oa.get("paths", {})
        assert "/api/v1/safety/triage" in oa.get("paths", {})
        assert "/api/v1/reimbursement/brief" in oa.get("paths", {})
        assert "/api/v1/procurement/packet" in oa.get("paths", {})
        assert "/api/v1/irb/consent-sheet" in oa.get("paths", {})
        assert "/api/v1/board/memo" in oa.get("paths", {})
        assert "/api/v1/exports/evidence-bundle.json" in oa.get("paths", {})
        assert "/api/v1/exports/verify-bundle" in oa.get("paths", {})
        assert "/api/v1/production/readiness" in oa.get("paths", {})
        assert "/api/v1/data/validate-csv" in oa.get("paths", {})
        assert "/api/v1/pilot/kit" in oa.get("paths", {})
        assert "/api/v1/mcp/rpc" in oa.get("paths", {})

        st_ac, raw_ac = _req(f"{base}/api/v1/agent-card.json")
        assert st_ac == 200, f"Agent Card failed: {st_ac}"
        ac = json.loads(raw_ac)
        assert ac.get("verifier_count") == 24 and ac.get("total_companies_compared") == 170
        assert "verify_batch" in ac.get("endpoints", {}) and "verify_receipt" in ac.get("endpoints", {}) and "verify_sweep" in ac.get("endpoints", {}) and "verify_diff" in ac.get("endpoints", {})
        assert "generate_dossier" in ac.get("endpoints", {}) and "compliance_matrix" in ac.get("endpoints", {}) and "company_diligence" in ac.get("endpoints", {}) and "trial_readiness_plan" in ac.get("endpoints", {}) and "platform_benchmark" in ac.get("endpoints", {}) and "release_manifest" in ac.get("endpoints", {}) and "evaluate_policy" in ac.get("endpoints", {}) and "triage_adverse_event" in ac.get("endpoints", {}) and "reimbursement_brief" in ac.get("endpoints", {}) and "procurement_packet" in ac.get("endpoints", {}) and "irb_consent_sheet" in ac.get("endpoints", {}) and "board_memo" in ac.get("endpoints", {}) and "evidence_bundle" in ac.get("endpoints", {}) and "verify_evidence_bundle" in ac.get("endpoints", {}) and "mcp_jsonrpc" in ac.get("endpoints", {})

        st_srch, raw_srch = _req(f"{base}/api/v1/search?q=MRI")
        assert st_srch == 200, f"Search API failed: {st_srch}"
        srch = json.loads(raw_srch)
        assert srch.get("ok") is True and srch.get("count", 0) >= 3, f"Unexpected search results: {srch}"

        st_cat, raw_cat = _req(f"{base}/api/v1/catalog/summary")
        assert st_cat == 200, f"Catalog summary failed: {st_cat}"
        cat = json.loads(raw_cat)
        assert cat.get("sdk_verifiers") == 24 and cat.get("flagship_commercial_portals") == 31

        st_batch, raw_batch = _req(
            f"{base}/api/v1/verify/aged-lead-mri-guard/batch",
            "POST",
            {"rows": [
                {"device_name": "B1-Safe", "lead_tip_temp_rise_c": 1.1, "impedance_drift_pct": 8.0, "mri_b1_rms_ut": 1.4, "min_bend_radius_mm": 7.0},
                {"device_name": "B2-Hot", "lead_tip_temp_rise_c": 4.0, "impedance_drift_pct": 35.0, "mri_b1_rms_ut": 3.0, "min_bend_radius_mm": 1.5},
                {"device_name": "B3-Safe", "lead_tip_temp_rise_c": 1.5, "impedance_drift_pct": 12.0, "mri_b1_rms_ut": 1.6, "min_bend_radius_mm": 5.5},
            ]},
        )
        assert st_batch == 200, f"Batch verify failed: {st_batch} {raw_batch}"
        b_obj = json.loads(raw_batch)
        assert b_obj.get("passed") == 2 and b_obj.get("held") == 1 and len(b_obj.get("batch_sha256", "")) == 64

        # Live cryptographic receipt verification (authentic + 1-digit tamper detection)
        valid_payload = {"device_name": "B1-Safe", "lead_tip_temp_rise_c": 1.1, "impedance_drift_pct": 8.0, "mri_b1_rms_ut": 1.4, "min_bend_radius_mm": 7.0}
        valid_sha = b_obj["rows"][0]["receipt_sha256"]
        st_rcpt_ok, raw_rcpt_ok = _req(
            f"{base}/api/v1/verify/aged-lead-mri-guard/receipt",
            "POST",
            {"payload": valid_payload, "expected_sha256": valid_sha},
        )
        assert st_rcpt_ok == 200, f"Receipt verify ok failed: {st_rcpt_ok} {raw_rcpt_ok}"
        rcpt_ok = json.loads(raw_rcpt_ok)
        assert rcpt_ok.get("verified") is True and rcpt_ok.get("tampered") is False

        tampered_payload = {**valid_payload, "lead_tip_temp_rise_c": 1.2}
        st_rcpt_bad, raw_rcpt_bad = _req(
            f"{base}/api/v1/verify/aged-lead-mri-guard/receipt",
            "POST",
            {"payload": tampered_payload, "expected_sha256": valid_sha},
        )
        assert st_rcpt_bad == 200, f"Receipt verify tamper failed: {st_rcpt_bad} {raw_rcpt_bad}"
        rcpt_bad = json.loads(raw_rcpt_bad)
        assert rcpt_bad.get("verified") is False and rcpt_bad.get("tampered") is True

        # CLI batch + verify-receipt subprocess verification
        import subprocess

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            csv_in = td_path / "leads.csv"
            csv_out = td_path / "leads_signed.csv"
            json_in = td_path / "lead1.json"
            csv_in.write_text(
                "device_name,lead_tip_temp_rise_c,impedance_drift_pct,mri_b1_rms_ut,min_bend_radius_mm\n"
                "B1-Safe,1.1,8.0,1.4,7.0\n"
                "B2-Hot,4.0,35.0,3.0,1.5\n",
                encoding="utf-8",
            )
            json_in.write_text(json.dumps(valid_payload), encoding="utf-8")
            p_batch = subprocess.run(
                [sys.executable, "-m", "neuroforge_sdk.cli", "batch", "aged-lead-mri-guard", str(csv_in), "--out", str(csv_out), "--fail-on-hold"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
            )
            assert p_batch.returncode == 1, f"Expected exit code 1 with --fail-on-hold, got {p_batch.returncode}: {p_batch.stderr}"
            assert csv_out.is_file() and "batch_sha256" in csv_out.read_text(encoding="utf-8")

            p_rcpt = subprocess.run(
                [sys.executable, "-m", "neuroforge_sdk.cli", "verify-receipt", "aged-lead-mri-guard", "--json", str(json_in), "--sha256", valid_sha],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
            )
            assert p_rcpt.returncode == 0, f"CLI verify-receipt failed: {p_rcpt.stdout} {p_rcpt.stderr}"

            dos_out = td_path / "signed_dossier.json"
            p_dos = subprocess.run(
                [sys.executable, "-m", "neuroforge_sdk.cli", "dossier", "--group", "cluster8", "--org", "Mayo Test", "--out", str(dos_out)],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
            )
            assert p_dos.returncode == 0, f"CLI dossier failed: {p_dos.stdout} {p_dos.stderr}"
            dos_disk = json.loads(dos_out.read_text(encoding="utf-8"))
            assert dos_disk.get("all_passed") is True and len(dos_disk.get("dossier_sha256", "")) == 64

        # Live gateway sealed dossier endpoint
        st_dos, raw_dos = _req(
            f"{base}/api/v1/dossier/generate",
            "POST",
            {"group": "cluster8", "org_name": "Mayo Live Test", "program_name": "2026 Q-Sub"},
        )
        assert st_dos == 200, f"Dossier endpoint failed: {st_dos} {raw_dos}"
        dos_live = json.loads(raw_dos)
        assert dos_live.get("all_passed") is True and dos_live.get("total") == 6 and len(dos_live.get("dossier_sha256", "")) == 64

        # Live HTTP JSON-RPC 2.0 MCP endpoint (tools/list + tools/call)
        st_mcp1, raw_mcp1 = _req(f"{base}/api/v1/mcp/rpc", "POST", {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert st_mcp1 == 200, f"MCP tools/list failed: {st_mcp1} {raw_mcp1}"
        mcp_tools = json.loads(raw_mcp1)["result"]["tools"]
        assert len(mcp_tools) == 22

        st_mcp2, raw_mcp2 = _req(
            f"{base}/api/v1/mcp/rpc",
            "POST",
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "neuroforge_verify_device", "arguments": {"product_slug": "aged-lead-mri-guard"}}},
        )
        assert st_mcp2 == 200, f"MCP tools/call failed: {st_mcp2} {raw_mcp2}"
        mcp_res = json.loads(raw_mcp2)["result"]
        assert mcp_res.get("isError") is False and mcp_res["structuredContent"].get("passed") is True

        # Live Safety-Margin Sweep endpoint + CLI sweep
        st_swp, raw_swp = _req(
            f"{base}/api/v1/verify/aged-lead-mri-guard/sweep",
            "POST",
            {"field": "lead_tip_temp_rise_c", "start": 0.5, "stop": 4.0, "steps": 8},
        )
        assert st_swp == 200, f"Sweep endpoint failed: {st_swp} {raw_swp}"
        swp_obj = json.loads(raw_swp)
        assert swp_obj.get("pass_count", 0) >= 1 and swp_obj.get("hold_count", 0) >= 1
        assert swp_obj.get("last_pass_value") is not None and swp_obj.get("first_hold_value") is not None

        p_swp = subprocess.run(
            [sys.executable, "-m", "neuroforge_sdk.cli", "sweep", "aged-lead-mri-guard", "lead_tip_temp_rise_c", "--start", "0.5", "--stop", "4.0", "--steps", "8"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        assert p_swp.returncode == 0, f"CLI sweep failed: {p_swp.stderr}"
        assert json.loads(p_swp.stdout).get("first_hold_value") is not None

        # Live Revision Diff endpoint + CLI diff (--fail-on-regression)
        bad_payload = {"device_name": "B2-Hot", "lead_tip_temp_rise_c": 4.0, "impedance_drift_pct": 35.0, "mri_b1_rms_ut": 3.0, "min_bend_radius_mm": 1.5}
        st_dif1, raw_dif1 = _req(
            f"{base}/api/v1/verify/aged-lead-mri-guard/diff",
            "POST",
            {"baseline": valid_payload, "candidate": bad_payload},
        )
        assert st_dif1 == 200, f"Diff endpoint failed: {st_dif1} {raw_dif1}"
        dif_obj = json.loads(raw_dif1)
        assert dif_obj.get("change_status") == "REGRESSION" and len(dif_obj.get("diff_sha256", "")) == 64

        with tempfile.TemporaryDirectory() as td2:
            f_a = Path(td2) / "rev_a.json"
            f_b = Path(td2) / "rev_b.json"
            f_a.write_text(json.dumps(valid_payload), encoding="utf-8")
            f_b.write_text(json.dumps(bad_payload), encoding="utf-8")
            p_dif = subprocess.run(
                [sys.executable, "-m", "neuroforge_sdk.cli", "diff", "aged-lead-mri-guard", "--baseline", str(f_a), "--candidate", str(f_b), "--fail-on-regression"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
            )
            assert p_dif.returncode == 1, f"Expected exit code 1 on regression, got {p_dif.returncode}"

        # Live stdio JSON-RPC 2.0 MCP server subprocess test
        stdio_in = (
            json.dumps({"jsonrpc": "2.0", "id": 10, "method": "initialize"}) + "\n"
            + json.dumps({"jsonrpc": "2.0", "id": 11, "method": "tools/list"}) + "\n"
            + json.dumps({"jsonrpc": "2.0", "id": 12, "method": "tools/call", "params": {"name": "neuroforge_generate_dossier", "arguments": {"group": "cluster8"}}}) + "\n"
        )
        p_mcp = subprocess.run(
            [sys.executable, "-m", "neuroforge_sdk.mcp_server"],
            input=stdio_in,
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        assert p_mcp.returncode == 0, f"Stdio MCP server failed: {p_mcp.stderr}"
        stdio_lines = [json.loads(ln) for ln in p_mcp.stdout.strip().splitlines() if ln.strip()]
        assert len(stdio_lines) == 3
        assert stdio_lines[0]["result"]["serverInfo"]["name"] == "neuroforge-mcp"
        assert len(stdio_lines[1]["result"]["tools"]) == 22
        assert stdio_lines[2]["result"]["structuredContent"]["all_passed"] is True

        # Live Regulatory Compliance Matrix endpoint + CLI matrix
        st_mat, raw_mat = _req(f"{base}/api/v1/compliance/matrix")
        assert st_mat == 200, f"Compliance matrix failed: {st_mat} {raw_mat}"
        mat_obj = json.loads(raw_mat)
        assert mat_obj.get("standards_count") == 6 and mat_obj.get("verifiers_total") == 24 and mat_obj.get("all_passed") is True and len(mat_obj.get("matrix_sha256", "")) == 64

        p_mat = subprocess.run(
            [sys.executable, "-m", "neuroforge_sdk.cli", "matrix"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        assert p_mat.returncode == 0, f"CLI matrix failed: {p_mat.stderr}"
        assert json.loads(p_mat.stdout).get("standards_count") == 6

        # Live 170-Company Diligence Scorecard endpoint + CLI diligence
        st_dil, raw_dil = _req(f"{base}/api/v1/diligence/scorecard", "POST", {"company_query": "Neuralink"})
        assert st_dil == 200, f"Diligence scorecard failed: {st_dil} {raw_dil}"
        dil_obj = json.loads(raw_dil)
        assert dil_obj.get("verifiers_run", 0) >= 4 and dil_obj.get("all_passed") is True and len(dil_obj.get("scorecard_sha256", "")) == 64

        p_dil = subprocess.run(
            [sys.executable, "-m", "neuroforge_sdk.cli", "diligence", "Inspire"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        assert p_dil.returncode == 0, f"CLI diligence failed: {p_dil.stderr}"
        assert json.loads(p_dil.stdout).get("verifiers_run", 0) >= 4

        # Live Multi-Site Trial Readiness Planner endpoint + CLI trial-plan
        st_tr, raw_tr = _req(
            f"{base}/api/v1/trials/readiness-plan",
            "POST",
            {"sites_count": 12, "patients_per_site": 10, "modality": "implanted_brain", "program_name": "Pivotal Speech"},
        )
        assert st_tr == 200, f"Trial readiness plan failed: {st_tr} {raw_tr}"
        tr_obj = json.loads(raw_tr)
        assert tr_obj.get("total_patients") == 120 and tr_obj.get("all_passed") is True and len(tr_obj.get("plan_sha256", "")) == 64

        p_tr = subprocess.run(
            [sys.executable, "-m", "neuroforge_sdk.cli", "trial-plan", "--sites", "15", "--patients-per-site", "8", "--modality", "peripheral_nerve"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        assert p_tr.returncode == 0, f"CLI trial-plan failed: {p_tr.stderr}"
        assert json.loads(p_tr.stdout).get("total_patients") == 120

        # Live IQ/OQ/PQ Reproducibility Benchmark endpoint + CLI benchmark
        st_bm, raw_bm = _req(f"{base}/api/v1/benchmark/run")
        assert st_bm == 200, f"Benchmark failed: {st_bm} {raw_bm}"
        bm_obj = json.loads(raw_bm)
        assert bm_obj.get("all_reproducible") is True and bm_obj.get("verifiers_total") == 24 and len(bm_obj.get("iq_oq_sha256", "")) == 64

        p_bm = subprocess.run(
            [sys.executable, "-m", "neuroforge_sdk.cli", "benchmark"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        assert p_bm.returncode == 0, f"CLI benchmark failed: {p_bm.stderr}"
        assert json.loads(p_bm.stdout).get("all_reproducible") is True

        # Live Release Manifest endpoint + CLI manifest
        st_man, raw_man = _req(f"{base}/api/v1/manifest")
        assert st_man == 200, f"Manifest failed: {st_man} {raw_man}"
        man_obj = json.loads(raw_man)
        assert man_obj.get("flagship_portals") == 31 and man_obj.get("mcp_tools") == 22 and len(man_obj.get("manifest_sha256", "")) == 64

        p_man = subprocess.run(
            [sys.executable, "-m", "neuroforge_sdk.cli", "manifest"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        assert p_man.returncode == 0, f"CLI manifest failed: {p_man.stderr}"
        assert json.loads(p_man.stdout).get("flagship_portals") == 31

        # Live Go-Live Policy Gate endpoint (GO + NO-GO override) + CLI policy
        st_pol_go, raw_pol_go = _req(f"{base}/api/v1/policy/evaluate", "POST", {"pack": "hospital_golive"})
        assert st_pol_go == 200, f"Policy GO failed: {st_pol_go} {raw_pol_go}"
        pol_go = json.loads(raw_pol_go)
        assert pol_go.get("decision") == "GO" and pol_go.get("approved") is True and len(pol_go.get("policy_decision_sha256", "")) == 64

        st_pol_no, raw_pol_no = _req(
            f"{base}/api/v1/policy/evaluate",
            "POST",
            {"pack": "hospital_golive", "overrides": {"aged-lead-mri-guard": bad_payload}},
        )
        assert st_pol_no == 200, f"Policy NO-GO failed: {st_pol_no} {raw_pol_no}"
        pol_no = json.loads(raw_pol_no)
        assert pol_no.get("decision") == "NO-GO" and pol_no.get("approved") is False and pol_no.get("held") == 1

        p_pol = subprocess.run(
            [sys.executable, "-m", "neuroforge_sdk.cli", "policy", "--pack", "hospital_golive"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        assert p_pol.returncode == 0, f"CLI policy failed: {p_pol.stderr}"
        assert json.loads(p_pol.stdout).get("decision") == "GO"

        # Live Post-Market Adverse-Event Triage endpoint (5-Day MDR + Internal CAPA) + CLI triage
        st_trg1, raw_trg1 = _req(
            f"{base}/api/v1/safety/triage",
            "POST",
            {"event_type": "mri_heating", "payload": bad_payload, "site_name": "Hopkins Test"},
        )
        assert st_trg1 == 200, f"Triage urgent failed: {st_trg1} {raw_trg1}"
        trg1 = json.loads(raw_trg1)
        assert trg1.get("reporting_tier") == "IMMEDIATE_5_DAY_MDR" and len(trg1.get("triage_sha256", "")) == 64

        st_trg2, raw_trg2 = _req(f"{base}/api/v1/safety/triage", "POST", {"event_type": "mri_heating"})
        assert st_trg2 == 200, f"Triage routine failed: {st_trg2} {raw_trg2}"
        assert json.loads(raw_trg2).get("reporting_tier") == "INTERNAL_CAPA_MONITOR"

        p_trg = subprocess.run(
            [sys.executable, "-m", "neuroforge_sdk.cli", "triage", "mri_heating", "--patient-harm"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        assert p_trg.returncode == 1, f"Expected exit code 1 on patient-harm MDR, got {p_trg.returncode}"
        assert json.loads(p_trg.stdout).get("reporting_tier") == "IMMEDIATE_5_DAY_MDR"

        # Live Hospital CFO Reimbursement Brief endpoint + CLI reimburse
        st_rb, raw_rb = _req(
            f"{base}/api/v1/reimbursement/brief",
            "POST",
            {"pathway": "inpatient_implant", "annual_cases": 30, "device_cost_usd": 32000, "hospital_payment_usd": 48500},
        )
        assert st_rb == 200, f"Reimbursement brief failed: {st_rb} {raw_rb}"
        rb_obj = json.loads(raw_rb)
        assert rb_obj.get("financial_viability") == "VIABLE_POSITIVE_MARGIN" and rb_obj.get("all_verifiers_passed") is True and len(rb_obj.get("brief_sha256", "")) == 64

        p_rb = subprocess.run(
            [sys.executable, "-m", "neuroforge_sdk.cli", "reimburse", "--pathway", "outpatient_peripheral", "--cases", "80", "--device-cost", "18500", "--payment", "27400"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        assert p_rb.returncode == 0, f"CLI reimburse failed: {p_rb.stderr}"
        assert json.loads(p_rb.stdout).get("financial_viability") == "VIABLE_POSITIVE_MARGIN"

        # Live Hospital IT & Purchasing Vendor Packet endpoint + CLI procure
        st_pr, raw_pr = _req(
            f"{base}/api/v1/procurement/packet",
            "POST",
            {"hospital_name": "Mass General Brigham", "deployment_mode": "hospital_vpc_docker", "seats": 25},
        )
        assert st_pr == 200, f"Procurement packet failed: {st_pr} {raw_pr}"
        pr_obj = json.loads(raw_pr)
        assert pr_obj.get("questionnaire_passed") == 8 and pr_obj.get("all_passed") is True and len(pr_obj.get("packet_sha256", "")) == 64

        p_pr = subprocess.run(
            [sys.executable, "-m", "neuroforge_sdk.cli", "procure", "--hospital", "Mayo Clinic", "--mode", "local_airgapped", "--seats", "10"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        assert p_pr.returncode == 0, f"CLI procure failed: {p_pr.stderr}"
        assert json.loads(p_pr.stdout).get("questionnaire_passed") == 8

        # Live IRB Patient Consent Fact Sheet endpoint + CLI irb-sheet
        st_irb, raw_irb = _req(
            f"{base}/api/v1/irb/consent-sheet",
            "POST",
            {"modality": "implanted_brain", "study_title": "Home Speech Study", "institution_name": "Stanford IRB"},
        )
        assert st_irb == 200, f"IRB consent sheet failed: {st_irb} {raw_irb}"
        irb_obj = json.loads(raw_irb)
        assert len(irb_obj.get("qa_sections", [])) == 6 and irb_obj.get("all_passed") is True and len(irb_obj.get("consent_sheet_sha256", "")) == 64

        p_irb = subprocess.run(
            [sys.executable, "-m", "neuroforge_sdk.cli", "irb-sheet", "--modality", "non_invasive", "--study", "Ear-EEG Sleep"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        assert p_irb.returncode == 0, f"CLI irb-sheet failed: {p_irb.stderr}"
        assert len(json.loads(p_irb.stdout).get("qa_sections", [])) == 6

        # Live Executive Board Memo endpoint + CLI board-memo
        st_bmemo, raw_bmemo = _req(
            f"{base}/api/v1/board/memo",
            "POST",
            {"company_query": "Neuralink", "pathway": "inpatient_implant", "annual_cases": 30, "policy_pack": "hospital_golive"},
        )
        assert st_bmemo == 200, f"Board memo failed: {st_bmemo} {raw_bmemo}"
        bmemo_obj = json.loads(raw_bmemo)
        assert bmemo_obj.get("recommended_action") == "APPROVE_PILOT_AND_CONTRACTING" and len(bmemo_obj.get("board_memo_sha256", "")) == 64

        p_bmemo = subprocess.run(
            [sys.executable, "-m", "neuroforge_sdk.cli", "board-memo", "Inspire", "--pathway", "outpatient_peripheral", "--cases", "80", "--pack", "peripheral_launch"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        assert p_bmemo.returncode == 0, f"CLI board-memo failed: {p_bmemo.stderr}"
        assert json.loads(p_bmemo.stdout).get("recommended_action") == "APPROVE_PILOT_AND_CONTRACTING"

        # Live Master Evidence Bundle export + live verify-bundle endpoint
        st_eb, raw_eb = _req(
            f"{base}/api/v1/exports/evidence-bundle.json",
            "POST",
            {"company_query": "Neuralink", "hospital_name": "Mass General Brigham"},
        )
        assert st_eb == 200, f"Evidence bundle failed: {st_eb} {raw_eb}"
        eb_obj = json.loads(raw_eb)
        assert eb_obj.get("all_gates_passed") is True and len(eb_obj.get("bundle_sha256", "")) == 64 and len(eb_obj.get("seals", {})) == 6

        st_veb, raw_veb = _req(f"{base}/api/v1/exports/verify-bundle", "POST", {"bundle": eb_obj})
        assert st_veb == 200, f"Verify bundle failed: {st_veb} {raw_veb}"
        assert json.loads(raw_veb).get("verified") is True

        st_cert, raw_cert = _req(f"{base}/api/v1/certification/latest")
        assert st_cert == 200, f"Certification latest failed: {st_cert} {raw_cert}"
        assert "release_status" in json.loads(raw_cert)

        # Live Production Readiness, Clinical CSV Validator & 14-Day Pilot Kit endpoints
        st_pr, raw_pr2 = _req(f"{base}/api/v1/production/readiness")
        assert st_pr == 200 and json.loads(raw_pr2).get("infrastructure_files_ready") is True

        st_vcsv, raw_vcsv = _req(
            f"{base}/api/v1/data/validate-csv",
            "POST",
            {"product_slug": "aged-lead-mri-guard", "csv_text": "device_name,lead_tip_temp_rise_c,impedance_drift_pct,mri_b1_rms_ut,min_bend_radius_mm\nLab-1,1.1,8.5,1.4,7.5\n"},
        )
        assert st_vcsv == 200 and json.loads(raw_vcsv).get("schema_valid") is True

        st_pk, raw_pk = _req(f"{base}/api/v1/pilot/kit", "POST", {"partner_name": "Mayo Test", "partner_type": "hospital_system"})
        assert st_pk == 200 and len(json.loads(raw_pk).get("pilot_kit_sha256", "")) == 64

        print(json.dumps({
            "status": "PASS",
            "goal3_sdk_local_verifiers": local_results,
            "goal2_org_isolation": "VERIFIED",
            "goal2_api_key_lifecycle": "CREATED -> METERED -> REVOKED -> 401",
            "goal2_diligence_csv_rows": len(csv_text.strip().splitlines()) - 1,
            "workspace_portal_http": st_html,
            "audit_runner_http": st_runner,
            "live_suite_24_of_24": f"{suite_obj['passed']}/{suite_obj['total']}",
            "receipt_authenticity_and_tamper_detection": "VERIFIED",
            "cli_batch_and_verify_receipt": "VERIFIED",
        }, indent=2))
    finally:
        srv.shutdown()
        srv.server_close()


if __name__ == "__main__":
    main()
