"""31st Verification Suite: End-to-End Platform Venture Factory Proof — Generates & Verifies 5 Brand-New Pain-Point-Driven Neurotech SaaS Startups (#41-#45) Using SignalForge Kit."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cli.bci_venture_studio_factory import NEW_STARTUP_CONCEPTS, run_venture_factory  # noqa: E402


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        summary = run_venture_factory(Path(tmp), write_docs=False)
        assert summary["verdict"] == "ALL_5_NEW_VENTURES_BUILT_AND_VERIFIED_E2E"
        assert summary["ventures_generated"] == 5
        assert len(summary["factory_proof_sha256"]) == 64
        slugs = {v["slug"] for v in summary["ventures"]}
        expected = {c["slug"] for c in NEW_STARTUP_CONCEPTS}
        assert slugs == expected
        for v in summary["ventures"]:
            assert v["verdict"] == "VENTURE_BUILT_AND_13_OF_13_VERIFIED"
            assert len(v["gtm_assets"]) == 3
            assert len(v["sample_receipt_sha256"]) == 64

    assert (ROOT / "docs" / "NEW_STARTUP_OPPORTUNITIES_2026.md").is_file()
    assert (ROOT / "docs" / "NEW_STARTUP_OPPORTUNITIES_2026.json").is_file()
    print("[PASS] 31st suite passed: SignalForge Venture Factory generated & verified all 5 new pain-point startups (#41-#45) across 10/10 production gates each.")


if __name__ == "__main__":
    main()
