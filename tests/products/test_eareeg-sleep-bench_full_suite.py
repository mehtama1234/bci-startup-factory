"""Auto-generated 6-Dimension + OWASP QA Suite for EarEEG Sleep Bench (eareeg-sleep-bench)."""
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

spec_loader = importlib.util.spec_from_file_location("mod_eareeg_sleep_bench", "C:\\Users\\mehta\\.gemini\\antigravity\\scratch\\bci-startup-factory\\products\\eareeg-sleep-bench\\server.py")
assert spec_loader and spec_loader.loader
srv_mod = importlib.util.module_from_spec(spec_loader)
sys.modules[spec_loader.name] = srv_mod
spec_loader.loader.exec_module(srv_mod)

PASS_PAYLOAD = {"device_name": "EarEEG Sleep Bench Safe", "contact_impedance_kohm": 22.0, "jaw_artifact_rejection_pct": 95.5, "phase_lock_error_deg": 11.0, "earbud_temp_rise_c": 0.7}
FAIL_PAYLOAD = {"device_name": "EarEEG Sleep Bench OverLimit", "contact_impedance_kohm": 95.0, "jaw_artifact_rejection_pct": 72.0, "phase_lock_error_deg": 48.0, "earbud_temp_rise_c": 2.6}


def _fuzz_gen(rng: random.Random, idx: int) -> Tuple[Dict[str, Any], bool]:
    if idx < 48:
        p: Dict[str, Any] = {"device_name": f"Unit-{idx}"}
        for g in srv_mod.SPEC["gates"]:
            p[g["key"]] = round(rng.uniform(float(g["min"]), float(g["max"])), 3)
        return p, True
    bad_cases = [
        {**PASS_PAYLOAD, "contact_impedance_kohm": True},
        {**PASS_PAYLOAD, "contact_impedance_kohm": -5.0},
        {**PASS_PAYLOAD, "jaw_artifact_rejection_pct": "not_a_number"},
        {**PASS_PAYLOAD, "device_name": "bad\r\ninject"},
    ]
    return bad_cases[idx % len(bad_cases)], False


def _mutants():
    g0_key, g0_lim = "contact_impedance_kohm", 50.0
    g1_key, g1_lim = "jaw_artifact_rejection_pct", 90.0
    g2_key, g2_lim = "phase_lock_error_deg", 25.0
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
