"""Run all NeuroForge OS BCI Startup Factory verification suites."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parent


def main() -> int:
    suites = [
        FACTORY_ROOT / "tests" / "test_bci_factory_bench.py",
        FACTORY_ROOT / "tests" / "test_prod_scale_and_security.py",
        FACTORY_ROOT / "tests" / "test_standalone_products.py",
        FACTORY_ROOT / "tests" / "test_fleet_ops_and_nginx.py",
        FACTORY_ROOT / "tests" / "test_unified_fleet_multiplexer.py",
        FACTORY_ROOT / "tests" / "test_ci_and_cloud_deploy.py",
        FACTORY_ROOT / "tests" / "test_holdings_openapi_and_pages.py",
        FACTORY_ROOT / "tests" / "test_holdings_sdk_and_postman.py",
        FACTORY_ROOT / "tests" / "test_js_sdk_and_load_bench.py",
        FACTORY_ROOT / "tests" / "test_observability_and_release_cert.py",
        FACTORY_ROOT / "tests" / "test_flagship_customer_workflows.py",
        FACTORY_ROOT / "tests" / "test_enterprise_apikeys_history_webhooks.py",
        FACTORY_ROOT / "tests" / "test_signalforge_kit_e2e.py",
        FACTORY_ROOT / "tests" / "test_signalforge_studio_mcp_adapters.py",
        FACTORY_ROOT / "tests" / "test_platform_venture_factory_e2e.py",
        FACTORY_ROOT / "tests" / "test_production_hardening_and_deep_wedges.py",
        FACTORY_ROOT / "tests" / "test_webhooks_email_reset_and_46_fleet.py",
        FACTORY_ROOT / "tests" / "test_long_term_pillars_e2e.py",
        FACTORY_ROOT / "tests" / "test_orchestrator_ui_postgres_and_compliance_pack.py",
        FACTORY_ROOT / "tests" / "test_org_rbac_invites_entitlements_and_orch_pdf.py",
        FACTORY_ROOT / "tests" / "test_hashchain_sso_and_status_page.py",
        FACTORY_ROOT / "tests" / "test_backup_dr_and_fleet_mcp.py",
        FACTORY_ROOT / "tests" / "test_key_rotation_retention_and_compliance_ui.py",
        FACTORY_ROOT / "tests" / "test_outbox_dlq_and_trust_center.py",
        FACTORY_ROOT / "tests" / "test_billing_ledger_and_invoicing.py",
        FACTORY_ROOT / "tests" / "test_enterprise_onboarding_orchestrator.py",
        FACTORY_ROOT / "tests" / "test_feature_flags_and_kill_switch.py",
        FACTORY_ROOT / "tests" / "test_incidents_capa_and_postmortem.py",
        FACTORY_ROOT / "tests" / "test_dual_control_approvals.py",
        FACTORY_ROOT / "tests" / "test_control_plane_and_doctor.py",
        FACTORY_ROOT / "tests" / "test_agent_governance_gateway.py",
        FACTORY_ROOT / "tests" / "test_data_residency_sovereignty.py",
        FACTORY_ROOT / "tests" / "test_three_track_visionary_release.py",
        FACTORY_ROOT / "tests" / "test_universal_attestation_verifier.py",
        FACTORY_ROOT / "tests" / "test_sentinel_registry_and_release_kit.py",
        FACTORY_ROOT / "tests" / "test_roi_proposal_federation_and_manifest.py",
        FACTORY_ROOT / "tests" / "test_end_to_end_sandbox_scenario.py",
        FACTORY_ROOT / "tests" / "test_policy_as_code_engine.py",
        FACTORY_ROOT / "tests" / "test_tprm_subprocessor_registry.py",
        FACTORY_ROOT / "tests" / "test_rfp_security_questionnaire.py",
        FACTORY_ROOT / "tests" / "test_guide_signal_desk_editorial_ux.py",
        FACTORY_ROOT / "tests" / "test_guide_ux.py",
    ]
    apps_dir = FACTORY_ROOT / "apps"
    for app_dir in sorted(apps_dir.iterdir(), key=lambda p: p.name):
        tfile = app_dir / "test_app.py"
        if app_dir.is_dir() and tfile.is_file():
            suites.append(tfile)

    # SKIP_SUITES (comma-separated paths, e.g. "tests/test_long_term_pillars_e2e.py") lets the
    # Pages deploy skip a named suite. It is unset in CI, so every suite still runs there.
    skip = {s.strip() for s in os.environ.get("SKIP_SUITES", "").split(",") if s.strip()}
    skipped = [s for s in suites if str(s.relative_to(FACTORY_ROOT)) in skip]
    suites = [s for s in suites if s not in skipped]
    for s in skipped:
        print(f"[SKIP] {s.relative_to(FACTORY_ROOT)} (named in SKIP_SUITES)")

    failed = []
    for suite in suites:
        print(f"==> Running {suite.relative_to(FACTORY_ROOT)} ...")
        proc = subprocess.run([sys.executable, str(suite)], cwd=str(FACTORY_ROOT))
        if proc.returncode != 0:
            failed.append(str(suite.relative_to(FACTORY_ROOT)))

    print("-" * 60)
    if failed:
        print(f"[FAIL] {len(failed)} suite(s) failed: {', '.join(failed)}")
        return 1
    print(f"[PASS] All {len(suites)} NeuroForge OS BCI Factory suites passed!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
