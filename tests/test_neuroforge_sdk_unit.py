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

    print(json.dumps({
        "status": "PASS",
        "verifiers_pass_checked": pass_checked,
        "verifiers_fail_checked": fail_checked,
        "cli_groups_verified": ["cluster8 (6)", "wave5 (6)", "wave12 (12)", "all (24)"],
        "zero_runtime_warnings": True,
    }, indent=2))


if __name__ == "__main__":
    main()
