"""One-command Master Release Certification runner executing all 11 flagship verification & audit gates."""
from __future__ import annotations

import datetime
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

GATES = [
    ("sdk_24x2_unit", [sys.executable, "tests/test_neuroforge_sdk_unit.py"]),
    ("sdk_12_mutant_adversarial_gate", [sys.executable, "tests/test_sdk_mutation_gate.py"]),
    ("gateway_load_and_security_gate", [sys.executable, "tests/test_gateway_load_and_security_gate.py"]),
    ("redteam_property_hci_stress_gate", [sys.executable, "tests/test_redteam_property_hci_stress.py"]),
    ("commercial_api_webhooks_e2e", [sys.executable, "tests/test_goal2_and_goal3_commercial_e2e.py"]),
    ("all_85_apps_and_portals_e2e", [sys.executable, "tests/test_all_85_live_gateway_apps_e2e.py"]),
    ("portals_playwright_clickthrough", [sys.executable, "tests/test_commercial_portals_interactive_e2e.py"]),
    ("cloud_deploy_check", [sys.executable, "deploy/cloud_deploy_check.py"]),
    ("everyday_language_audit", [sys.executable, "scripts/audit_everyday_language.py"]),
    ("first_principles_md_audit", [sys.executable, "scripts/audit_markdown_first_principles.py"]),
    ("all_writeups_audit", [sys.executable, "scripts/audit_all_writeups.py"]),
]


def main() -> None:
    t0 = time.perf_counter()
    results = []
    all_ok = True
    for name, cmd in GATES:
        gt0 = time.perf_counter()
        p = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
        ok = p.returncode == 0
        if not ok:
            all_ok = False
        results.append({
            "gate": name,
            "status": "PASS" if ok else "FAIL",
            "elapsed_sec": round(time.perf_counter() - gt0, 2),
            "tail": (p.stdout or p.stderr).strip().splitlines()[-1] if (p.stdout or p.stderr).strip() else "",
        })
    seal_input = [
        {"gate": r["gate"], "status": r["status"]}
        for r in results
    ]
    cert_sha256 = hashlib.sha256(json.dumps(seal_input, sort_keys=True).encode("utf-8")).hexdigest()
    scorecard = {
        "ok": all_ok,
        "release_status": "CERTIFIED_PASS" if all_ok else "FAIL",
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "gates_passed": sum(1 for r in results if r["status"] == "PASS"),
        "gates_total": len(results),
        "total_elapsed_sec": round(time.perf_counter() - t0, 2),
        "certification_sha256": cert_sha256,
        "results": results,
    }
    cert_path = ROOT / "docs" / "atlas_data" / "release_certification_latest.json"
    cert_path.parent.mkdir(parents=True, exist_ok=True)
    cert_path.write_text(json.dumps(scorecard, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(scorecard, indent=2))
    if not all_ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
