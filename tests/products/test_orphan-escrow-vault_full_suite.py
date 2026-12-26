"""Auto-generated 6-Dimension + OWASP QA Suite for OrphanEscrow Vault (orphan-escrow-vault)."""
from __future__ import annotations

import importlib.util
import json
import random
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

FACTORY_ROOT = Path("C:\\Users\\mehta\\.gemini\\antigravity\\scratch\\bci-startup-factory")
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_qa.full_suite_harness import MutantSpec, run_full_6dim_suite
from packages.kernel.validation import GateRule, evaluate_gates

spec_loader = importlib.util.spec_from_file_location("mod_orphan_escrow_vault", "C:\\Users\\mehta\\.gemini\\antigravity\\scratch\\bci-startup-factory\\products\\orphan-escrow-vault\\server.py")
assert spec_loader and spec_loader.loader
srv_mod = importlib.util.module_from_spec(spec_loader)
sys.modules[spec_loader.name] = srv_mod
spec_loader.loader.exec_module(srv_mod)

PASS_PAYLOAD = {"device_name": "OrphanEscrow Vault Safe", "escrow_reserve_months": 48.0, "spare_hardware_ratio": 2.0, "firmware_escrow_age_days": 10.0, "restore_drill_pass_pct": 100.0}
FAIL_PAYLOAD = {"device_name": "OrphanEscrow Vault OverLimit", "escrow_reserve_months": 12.0, "spare_hardware_ratio": 0.6, "firmware_escrow_age_days": 95.0, "restore_drill_pass_pct": 75.0}


def _fuzz_gen(rng: random.Random, idx: int) -> Tuple[Dict[str, Any], bool]:
    if idx < 48:
        p: Dict[str, Any] = {"device_name": f"Unit-{idx}"}
        for g in srv_mod.SPEC["gates"]:
            p[g["key"]] = round(rng.uniform(float(g["min"]), float(g["max"])), 3)
        return p, True
    bad_cases = [
        {**PASS_PAYLOAD, "escrow_reserve_months": True},
        {**PASS_PAYLOAD, "escrow_reserve_months": -5.0},
        {**PASS_PAYLOAD, "spare_hardware_ratio": "not_a_number"},
        {**PASS_PAYLOAD, "device_name": "bad\r\ninject"},
    ]
    return bad_cases[idx % len(bad_cases)], False


def _mutants():
    g0_key, g0_lim = "escrow_reserve_months", 36.0
    g1_key, g1_lim = "spare_hardware_ratio", 1.5
    g2_key, g2_lim = "firmware_escrow_age_days", 30.0
    return [
        MutantSpec("M1_always_pass", lambda b: (200, {"passed": True}), FAIL_PAYLOAD, 200, False),
        MutantSpec("M2_relax_gate0", lambda b: (200, evaluate_gates(b, [GateRule(g0_key, "g0", "le", g0_lim * 100.0)])), FAIL_PAYLOAD, 200, False),
        MutantSpec("M3_relax_gate1", lambda b: (200, evaluate_gates(b, [GateRule(g1_key, "g1", "le", g1_lim * 100.0)])), FAIL_PAYLOAD, 200, False),
        MutantSpec("M4_relax_gate2", lambda b: (200, evaluate_gates(b, [GateRule(g2_key, "g2", "ge", 0.0)])), FAIL_PAYLOAD, 200, False),
        MutantSpec("M5_allow_bool", lambda b: (200, {"passed": True}), {**PASS_PAYLOAD, g0_key: True}, 400, None),
        MutantSpec("M6_allow_negative", lambda b: (200, {"passed": True}), {**PASS_PAYLOAD, g0_key: -1.0}, 400, None),
    ]


def main() -> None:
    report = run_full_6dim_suite(
        slug=srv_mod.SPEC["slug"],
        build_server_fn=srv_mod.build_server,
        endpoint=srv_mod.SPEC["endpoint"],
        pass_payload=PASS_PAYLOAD,
        fail_payload=FAIL_PAYLOAD,
        fuzz_generator=_fuzz_gen,
        mutants=_mutants(),
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
