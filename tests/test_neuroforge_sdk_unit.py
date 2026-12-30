"""Comprehensive unit & contract test suite for neuroforge_sdk across all 24 Wave 1-5 verifiers.

Verifies:
  1. All 24 verifiers pass on safe payloads with deterministic 64-char SHA-256 receipts.
  2. All 24 verifiers reject over-limit payloads (passed=False, non-empty failed_gates).
  3. Unknown verifier slugs raise ValueError cleanly.
  4. CLI `list`, `check`, `check --json`, and `suite --group cluster8|wave5|wave12|all` exit cleanly with 0 warnings.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from neuroforge_sdk import ALL_24_SLUGS, SAMPLE_PAYLOADS, NeuroForgeClient  # noqa: E402


def main() -> None:
    client = NeuroForgeClient()
    assert len(ALL_24_SLUGS) == 24, f"Expected 24 slugs, got {len(ALL_24_SLUGS)}"
    assert len(SAMPLE_PAYLOADS) == 24, f"Expected 24 sample payloads, got {len(SAMPLE_PAYLOADS)}"

    pass_checked = 0
    fail_checked = 0
    for slug in ALL_24_SLUGS:
        spec = json.loads((ROOT / "products" / slug / "startup.json").read_text(encoding="utf-8"))
        # 1. Passing check + deterministic receipt
        r1 = client.check_local(slug)
        r2 = client.check_local(slug)
        assert r1.get("passed") is True, f"{slug} failed on safe payload: {r1}"
        assert len(r1.get("receipt_sha256", "")) == 64
        assert r1["receipt_sha256"] == r2["receipt_sha256"], f"Non-deterministic receipt on {slug}"
        pass_checked += 1

        # 2. Failing over-limit check
        fail_payload = {"device_name": f"{spec['name']} OverLimit"}
        for g in spec["gates"]:
            fail_payload[g["key"]] = g["fail_val"]
        rf = client.check_local(slug, fail_payload)
        assert rf.get("passed") is False, f"{slug} unexpectedly passed on fail_val payload: {rf}"
        assert len(rf.get("failed_gates", [])) >= 1, f"{slug} missing failed_gates list"
        fail_checked += 1

    # 3. Unknown slug error
    try:
        client.check_local("nonexistent-device")
        raise AssertionError("Expected ValueError for unknown slug")
    except ValueError:
        pass

    # 4. CLI subprocess check (verifying zero RuntimeWarning on stderr!)
    env = __import__("os").environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    p_list = subprocess.run([sys.executable, "-m", "neuroforge_sdk.cli", "list"], capture_output=True, text=True, env=env, check=True)
    assert "RuntimeWarning" not in p_list.stderr, f"Unexpected RuntimeWarning: {p_list.stderr}"
    assert json.loads(p_list.stdout)["count"] == 24

    tmp_json = Path(tempfile.mkdtemp()) / "case.json"
    tmp_json.write_text(json.dumps(SAMPLE_PAYLOADS["aged-lead-mri-guard"]), encoding="utf-8")
    p_chk = subprocess.run([sys.executable, "-m", "neuroforge_sdk.cli", "check", "aged-lead-mri-guard", "--json", str(tmp_json)], capture_output=True, text=True, env=env, check=True)
    assert json.loads(p_chk.stdout)["passed"] is True

    for grp, expected in (("cluster8", 6), ("wave5", 6), ("wave12", 12), ("all", 24)):
        p_s = subprocess.run([sys.executable, "-m", "neuroforge_sdk.cli", "suite", "--group", grp], capture_output=True, text=True, env=env, check=True)
        out = json.loads(p_s.stdout)
        assert out["total"] == expected and out["passed"] == expected and out["all_passed"] is True

    # 5. Full 22-tool JSON-RPC 2.0 MCP contract + boundary error handling
    from neuroforge_sdk.mcp_server import handle_rpc_request  # noqa: E402

    init_r = handle_rpc_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init_r["result"]["serverInfo"]["name"] == "neuroforge-mcp"
    tools_r = handle_rpc_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tools = tools_r["result"]["tools"]
    assert len(tools) == 22, f"Expected 22 MCP tools, got {len(tools)}"

    mri_safe = SAMPLE_PAYLOADS["aged-lead-mri-guard"]
    mri_sha = client.check_local("aged-lead-mri-guard")["receipt_sha256"]
    sample_bundle = client.export_evidence_bundle_local("Neuralink", "Test Hospital")
    sample_csv = "device_name,lead_tip_temp_rise_c,impedance_drift_pct,mri_b1_rms_ut,min_bend_radius_mm\nLab-1,1.1,8.5,1.4,7.5\n"
    mcp_smoke_args = {
        "neuroforge_list_verifiers": {},
        "neuroforge_verify_device": {"product_slug": "aged-lead-mri-guard"},
        "neuroforge_verify_batch": {"product_slug": "aged-lead-mri-guard", "rows": [mri_safe]},
        "neuroforge_verify_receipt": {"product_slug": "aged-lead-mri-guard", "payload": mri_safe, "expected_sha256": mri_sha},
        "neuroforge_generate_dossier": {"group": "cluster8"},
        "neuroforge_sensitivity_sweep": {"product_slug": "aged-lead-mri-guard", "field": "lead_tip_temp_rise_c", "start": 0.5, "stop": 3.5, "steps": 5},
        "neuroforge_compare_revisions": {"product_slug": "aged-lead-mri-guard", "baseline": mri_safe, "candidate": mri_safe},
        "neuroforge_compliance_matrix": {},
        "neuroforge_company_diligence": {"company_query": "Neuralink"},
        "neuroforge_trial_readiness_plan": {"sites_count": 6, "patients_per_site": 5},
        "neuroforge_platform_benchmark": {},
        "neuroforge_release_manifest": {},
        "neuroforge_evaluate_policy": {"pack": "hospital_golive"},
        "neuroforge_triage_adverse_event": {"event_type": "mri_heating"},
        "neuroforge_reimbursement_brief": {"pathway": "inpatient_implant", "annual_cases": 20},
        "neuroforge_procurement_packet": {"hospital_name": "Test Hospital", "seats": 10},
        "neuroforge_irb_consent_sheet": {"modality": "implanted_brain"},
        "neuroforge_board_memo": {"company_query": "Neuralink"},
        "neuroforge_export_evidence_bundle": {"company_query": "Neuralink", "hospital_name": "Test Hospital"},
        "neuroforge_verify_evidence_bundle": {"bundle": sample_bundle},
        "neuroforge_validate_clinical_csv": {"product_slug": "aged-lead-mri-guard", "csv_text": sample_csv},
        "neuroforge_generate_pilot_kit": {"partner_name": "Mayo Test", "partner_type": "hospital_system"},
    }
    assert set(mcp_smoke_args.keys()) == {t["name"] for t in tools}
    for idx, (tname, targs) in enumerate(mcp_smoke_args.items(), start=10):
        resp = handle_rpc_request({"jsonrpc": "2.0", "id": idx, "method": "tools/call", "params": {"name": tname, "arguments": targs}})
        assert resp["result"]["isError"] is False, f"MCP tool {tname} returned error: {resp}"

    # Error & boundary checks
    assert "error" in handle_rpc_request({"jsonrpc": "2.0", "id": 99, "method": "unknown/method"})
    assert "error" in handle_rpc_request({"jsonrpc": "2.0", "id": 100, "method": "tools/call", "params": {"name": "no_such_tool"}})
    for bad_call in (
        lambda: client.verify_batch_local("aged-lead-mri-guard", []),
        lambda: client.verify_receipt_local("aged-lead-mri-guard", mri_safe, ""),
        lambda: client.sensitivity_sweep_local("aged-lead-mri-guard", "lead_tip_temp_rise_c", 0.5, 4.0, steps=2),
        lambda: client.trial_readiness_plan_local(sites_count=0),
        lambda: client.reimbursement_brief_local(annual_cases=0),
        lambda: client.vendor_procurement_packet_local(seats=0),
    ):
        try:
            bad_call()
            raise AssertionError("Expected ValueError on boundary input")
        except ValueError:
            pass

    bnd_out = Path(tempfile.mkdtemp()) / "master_bundle.json"
    p_bnd = subprocess.run([sys.executable, "-m", "neuroforge_sdk.cli", "bundle", "Neuralink", "--out", str(bnd_out)], capture_output=True, text=True, env=env, check=True)
    assert json.loads(p_bnd.stdout)["all_gates_passed"] is True
    assert len(json.loads(bnd_out.read_text(encoding="utf-8"))["bundle_sha256"]) == 64

    p_vbnd = subprocess.run([sys.executable, "-m", "neuroforge_sdk.cli", "verify-bundle", str(bnd_out)], capture_output=True, text=True, env=env, check=True)
    assert json.loads(p_vbnd.stdout)["verified"] is True

    tampered = json.loads(bnd_out.read_text(encoding="utf-8"))
    tampered["manifest"]["manifest_sha256"] = "0" * 64
    v_bad = client.verify_evidence_bundle_local(tampered)
    assert v_bad["verified"] is False and v_bad["tampered"] is True and "manifest_sha256" in v_bad["mismatched_seals"]

    # Dirty CSV catches invalid rows before scoring
    dirty_res = client.validate_clinical_csv_local(
        "aged-lead-mri-guard",
        "device_name,lead_tip_temp_rise_c,impedance_drift_pct,mri_b1_rms_ut,min_bend_radius_mm\nGood,1.1,8.5,1.4,7.5\nBad,,NaN,1.4,7.5\n",
    )
    assert dirty_res["schema_valid"] is False and dirty_res["valid_rows"] == 1 and dirty_res["invalid_rows"] == 1

    print(json.dumps({
        "status": "PASS",
        "verifiers_pass_checked": pass_checked,
        "verifiers_fail_checked": fail_checked,
        "mcp_tools_contract_verified": len(mcp_smoke_args),
        "boundary_error_checks_verified": 8,
        "cli_groups_verified": ["cluster8 (6)", "wave5 (6)", "wave12 (12)", "all (24)"],
        "zero_runtime_warnings": True,
    }, indent=2))


if __name__ == "__main__":
    main()
