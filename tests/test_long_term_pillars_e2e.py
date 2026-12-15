"""34th Verification Suite: Long-Term Pillars 1, 2 & 3 — Plug-and-Play Domain Packs, Multi-App MCP Orchestrator with HITL Sign-Off, Market-Signal Radar & Go-Live Launch Manifest."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cli.bci_market_signal_radar import run_market_signal_radar  # noqa: E402
from scripts.build_release_distributions import build_go_live_manifest  # noqa: E402
from signalforge import MultiAppMCPOrchestrator, SaaSApp, SignalForgeClient, install_domain_pack, list_domain_packs  # noqa: E402


def main() -> None:
    # 1. Pillar 1: Domain Pack Registry + CLI `signalforge pack list`
    packs = list_domain_packs()
    assert len(packs) == 4
    p_cli = subprocess.run([sys.executable, "-m", "signalforge", "pack", "list"], cwd=str(ROOT), capture_output=True, text=True, check=True)
    assert len(json.loads(p_cli.stdout)["packs"]) == 4

    # Snap 2 Domain Packs onto 2 separate SaaSApps and orchestrate them over live POST /mcp + HITL sign-off!
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        app_reg = SaaSApp(slug="reg-node", name="Reg Node")
        install_domain_pack(app_reg, "medtech-fda-524b")

        app_qc = SaaSApp(slug="qc-node", name="QC Node")
        install_domain_pack(app_qc, "clinical-edf-qc")

        srv1 = app_reg.build_server(host="127.0.0.1", port=0, data_dir=tmp_path / "r1")
        srv2 = app_qc.build_server(host="127.0.0.1", port=0, data_dir=tmp_path / "r2")
        p1, p2 = srv1.server_address[1], srv2.server_address[1]
        threading.Thread(target=srv1.serve_forever, daemon=True).start()
        threading.Thread(target=srv2.serve_forever, daemon=True).start()
        try:
            c1 = SignalForgeClient(f"http://127.0.0.1:{p1}")
            c1.register("qa@orch.io", "OrchPass!2026")
            k1 = c1.create_api_key("Orch-1")
            c1.use_api_key(k1["key"]["api_key"])

            c2 = SignalForgeClient(f"http://127.0.0.1:{p2}")
            c2.register("qa@orch.io", "OrchPass!2026")
            k2 = c2.create_api_key("Orch-2")
            c2.use_api_key(k2["key"]["api_key"])

            orch = MultiAppMCPOrchestrator("Pre-IDE Dual-App Release Gate")
            s1 = orch.run_mcp_step("FDA 524B Cyber Gate", c1, "reg_node_api_packs_fda_524b_check", {"critical_unpatched_cves": 0, "sbom_component_count": 14})
            s2 = orch.run_mcp_step("Clinical EDF Signal QC", c2, "qc_node_api_packs_clinical_qc_check", {"usable_channels_pct": 97.5, "max_impedance_kohm": 38.0})
            assert s1["passed"] is True and len(s1["receipt_sha256"]) == 64
            assert s2["passed"] is True and len(s2["receipt_sha256"]) == 64

            approved_bundle = orch.finalize_with_hitl_signoff(reviewer_email="vp_qa@medtech.io", reviewer_role="qa_director", approved=True)
            assert approved_bundle["verdict"] == "ORCHESTRATION_HITL_APPROVED"
            assert approved_bundle["steps_count"] == 2 and len(approved_bundle["master_orchestration_sha256"]) == 64

            # Verify HITL rejection forces HOLD even when all automated steps passed!
            hold_bundle = orch.finalize_with_hitl_signoff(reviewer_email="vp_qa@medtech.io", approved=False, rationale="Holding for clinical sign-off.")
            assert hold_bundle["verdict"] == "ORCHESTRATION_HOLD"
        finally:
            srv1.shutdown(); srv1.server_close()
            srv2.shutdown(); srv2.server_close()

    # 2. Pillar 3: Market-Signal Radar (CT.gov / openFDA rubric)
    radar = run_market_signal_radar(live=False, write_docs=True)
    assert radar["categories_scored"] == 5 and len(radar["radar_sha256"]) == 64
    assert (ROOT / "docs" / "MARKET_SIGNAL_RADAR_2026.md").is_file()

    # 3. Pillar 2: Go-Live Launch Manifest (Cloud + Standalone OSS signalforge-kit)
    manifest = build_go_live_manifest(write_doc=True)
    assert manifest["passed"] is True and manifest["verdict"] == "GO_LIVE_CLOUD_AND_OSS_READY"
    assert len(manifest["manifest_sha256"]) == 64

    print("[PASS] 34th suite passed: Domain Packs, Multi-App MCP Orchestrator + HITL Sign-Off, Market-Signal Radar & Go-Live Launch Manifest verified E2E.")


if __name__ == "__main__":
    main()
