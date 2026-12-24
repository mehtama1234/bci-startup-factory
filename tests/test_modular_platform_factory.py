"""End-to-End Proof Test for the Modular Startup Factory Platform Building Blocks.

Verifies:
  1. Shared fail-closed validation & GateRule engine (packages/kernel/validation.py)
  2. Indexed building-block registry & MCP search (packages/registry.json + building_blocks.py)
  3. CLI `blocks` search command
  4. CLI `new-startup --verify` generating a brand-new startup into a temp folder and
     passing its auto-generated 6-dimension + OWASP + Playwright E2E suite (exit code 0)
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from packages.bci_mcp.building_blocks import list_building_blocks, load_building_blocks_registry
from packages.kernel.validation import (
    GateRule,
    ValidationError,
    enforce_json_object,
    evaluate_gates,
    parse_clean_text,
    parse_finite_float,
    parse_strict_bool,
    parse_strict_int,
    sanitize_export_slug,
)


def test_validation_block() -> int:
    checks = 0
    assert parse_finite_float({"x": 1.5}, "x", min_val=0.0, max_val=10.0) == 1.5
    assert parse_strict_int({"n": 5}, "n", min_val=1, max_val=10) == 5
    assert parse_strict_bool({"ok": True}, "ok") is True
    assert parse_clean_text({"s": "  Unit-1  "}, "s") == "Unit-1"
    assert sanitize_export_slug("Bad\r\nName/../../x") == "bad_name_x"
    checks += 5

    # Reject bools, NaN, Inf, negatives, control chars, non-dict JSON
    for bad_fn in [
        lambda: parse_finite_float({"x": True}, "x"),
        lambda: parse_finite_float({"x": float("nan")}, "x"),
        lambda: parse_finite_float({"x": float("inf")}, "x"),
        lambda: parse_finite_float({"x": -1.0}, "x", min_val=0.0),
        lambda: parse_strict_int({"n": False}, "n"),
        lambda: parse_strict_int({"n": 2.5}, "n"),
        lambda: parse_clean_text({"s": "a\nb"}, "s"),
        lambda: enforce_json_object(b"[]"),
        lambda: enforce_json_object(b'{"a": NaN}'),
    ]:
        raised = False
        try:
            bad_fn()
        except ValidationError:
            raised = True
        assert raised, "Expected ValidationError"
        checks += 1

    rules = [GateRule("t", "Temp", "le", 2.0, "C"), GateRule("r", "Retention", "ge", 85.0, "%")]
    assert evaluate_gates({"t": 1.5, "r": 90.0}, rules)["passed"] is True
    assert evaluate_gates({"t": 2.5, "r": 90.0}, rules)["passed"] is False
    assert evaluate_gates({"t": float("nan"), "r": 90.0}, rules)["passed"] is False
    checks += 3
    return checks


def test_registry_and_cli_blocks() -> int:
    reg = load_building_blocks_registry()
    assert reg["package_count"] >= 100 and reg["total_indexed_functions"] >= 200
    hits = list_building_blocks("physics", limit=10)
    assert len(hits) >= 1

    out = subprocess.check_output(
        [sys.executable, str(ROOT / "cli" / "bci_factory.py"), "blocks", "--search", "validation", "--limit", "5"],
        text=True,
    )
    data = json.loads(out)
    assert data["count"] >= 1
    return 3


def test_new_startup_end_to_end_with_6dim_qa() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="nf_new_startup_e2e_"))
    try:
        out_dir = tmp / "demo-modular-probe"
        test_file = tmp / "test_demo-modular-probe_full_suite.py"
        rc = subprocess.call(
            [
                sys.executable,
                str(ROOT / "cli" / "bci_factory.py"),
                "new-startup",
                "--slug",
                "demo-modular-probe",
                "--name",
                "Demo Modular Probe",
                "--problem",
                "Checks probe heat, signal delay, and 12-month retention before lab sign-off.",
                "--out-dir",
                str(out_dir),
                "--test-file",
                str(test_file),
                "--verify",
            ]
        )
        assert rc == 0, f"Generated startup 6-dim QA suite failed with exit code {rc}"
        for f in ("startup.json", "server.py", "index.html", "openapi.json", "llms.txt", "README.md", "Dockerfile"):
            assert (out_dir / f).is_file(), f"Missing generated file: {f}"
        assert test_file.is_file()
        return 8
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> None:
    c1 = test_validation_block()
    c2 = test_registry_and_cli_blocks()
    c3 = test_new_startup_end_to_end_with_6dim_qa()
    print(
        json.dumps(
            {
                "status": "PASS",
                "validation_block_checks": c1,
                "registry_and_cli_checks": c2,
                "new_startup_e2e_6dim_checks": c3,
                "total_checks": c1 + c2 + c3,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
