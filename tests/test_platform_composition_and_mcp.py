"""End-to-End Test Suite for Platform Block Composition, Live MCP Factory Tools, Impact Graph & Fleet Sync."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from packages.kernel.block_composer import compose_and_run_blocks


def _find_physics_bioheat_block() -> tuple[str, str]:
    reg = json.loads((ROOT / "packages" / "registry.json").read_text(encoding="utf-8"))
    for pkg in reg["packages"]:
        for fn in pkg["functions"]:
            if fn["name"] == "evaluate_implant_bioheat":
                return fn["module"], fn["name"]
    raise AssertionError("evaluate_implant_bioheat not found in packages/registry.json")


def test_block_composer() -> int:
    mod_name, fn_name = _find_physics_bioheat_block()
    # 1. Passing composition
    st, res = compose_and_run_blocks(
        "test-bioheat",
        [{"module": mod_name, "function": fn_name, "args": {"asic_power_mw": 15.0, "rf_wireless_loss_mw": 5.0, "housing_surface_area_cm2": 5.0}}],
    )
    assert st == 200 and res["ok"] is True and res["passed"] is True and len(res["receipt_sha256"]) == 64

    # 2. Failing/HOLD composition (excessive heat)
    st, res = compose_and_run_blocks(
        "test-bioheat",
        [{"module": mod_name, "function": fn_name, "args": {"asic_power_mw": 500.0, "rf_wireless_loss_mw": 200.0, "housing_surface_area_cm2": 1.0}}],
    )
    assert st == 200 and res["passed"] is False and res["verdict"] == "HOLD" and len(res["failed_blocks"]) == 1

    # 3. Fail-closed on NaN and disallowed/unregistered modules
    st, _ = compose_and_run_blocks("test-bioheat", [{"module": mod_name, "function": fn_name, "args": {"asic_power_mw": float("nan")}}])
    assert st == 400
    st, _ = compose_and_run_blocks("evil", [{"module": "os", "function": "system", "args": {}}])
    assert st == 400
    st, _ = compose_and_run_blocks("evil", [{"module": "packages.nonexistent", "function": "hack", "args": {}}])
    assert st == 400
    return 5


def test_live_mcp_stdio_roundtrip() -> int:
    mod_name, fn_name = _find_physics_bioheat_block()
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "factory_list_building_blocks", "arguments": {"query": "physics", "limit": 5}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "factory_list_all_startups", "arguments": {}}},
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "factory_compose_and_run_blocks",
                "arguments": {
                    "slug": "mcp-composed-probe",
                    "blocks": [{"module": mod_name, "function": fn_name, "args": {"asic_power_mw": 15.0, "rf_wireless_loss_mw": 5.0, "housing_surface_area_cm2": 5.0}}],
                },
            },
        },
    ]
    stdin_payload = "\n".join(json.dumps(r) for r in requests) + "\n"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "cli" / "bci_mcp_stdio.py")],
        input=stdin_payload,
        text=True,
        capture_output=True,
        timeout=30,
        check=True,
    )
    lines = [json.loads(ln) for ln in proc.stdout.strip().splitlines() if ln.strip()]
    assert len(lines) == 5, f"Expected 5 JSON-RPC replies, got {len(lines)}"
    tool_names = {t["name"] for t in lines[1]["result"]["tools"]}
    for required in ("factory_list_building_blocks", "factory_list_all_startups", "factory_compose_and_run_blocks", "factory_scaffold_startup"):
        assert required in tool_names, f"Missing MCP factory tool: {required}"

    blocks_out = json.loads(lines[2]["result"]["content"][0]["text"])
    assert blocks_out["ok"] is True and blocks_out["count"] >= 1

    startups_out = json.loads(lines[3]["result"]["content"][0]["text"])
    assert startups_out["ok"] is True and startups_out["count"] == 61

    comp_out = json.loads(lines[4]["result"]["content"][0]["text"])
    assert comp_out["ok"] is True and comp_out["passed"] is True and len(comp_out["receipt_sha256"]) == 64
    return 6


def test_impact_graph_sync_and_adoption() -> int:
    out_hw = json.loads(
        subprocess.check_output(
            [sys.executable, str(ROOT / "cli" / "bci_factory.py"), "impacted", "--changed", "packages/kernel/server.py"],
            text=True,
        )
    )
    assert out_hw["impacted_count"] == 15

    out_sw = json.loads(
        subprocess.check_output(
            [sys.executable, str(ROOT / "cli" / "bci_factory.py"), "impacted", "--changed", "products/_shared_saas.py"],
            text=True,
        )
    )
    assert out_sw["impacted_count"] == 46

    sync_out = json.loads(
        subprocess.check_output(
            [sys.executable, str(ROOT / "cli" / "bci_factory.py"), "sync-fleet", "--check-only"],
            text=True,
        )
    )
    assert sync_out["status"] == "PASS" and sync_out["total_startups"] == 61 and len(sync_out["duplicate_slugs"]) == 0

    adopt_out = json.loads(
        subprocess.check_output([sys.executable, str(ROOT / "scripts" / "check_shared_block_adoption.py")], text=True)
    )
    assert adopt_out["status"] == "PASS" and adopt_out["total_startups"] == 61
    for k in ("readme", "openapi", "llms", "dockerfile", "lean_brief", "qa_6dim_suite"):
        assert adopt_out["coverage"][k] == "61/61", f"Incomplete {k}: {adopt_out['coverage'][k]}"
    return 4


def main() -> None:
    c1 = test_block_composer()
    c2 = test_live_mcp_stdio_roundtrip()
    c3 = test_impact_graph_sync_and_adoption()
    print(
        json.dumps(
            {
                "status": "PASS",
                "block_composer_checks": c1,
                "live_mcp_stdio_checks": c2,
                "impact_sync_adoption_checks": c3,
                "total_checks": c1 + c2 + c3,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
