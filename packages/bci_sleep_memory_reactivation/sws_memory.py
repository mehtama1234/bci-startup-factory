"""Closed-Loop Slow-Wave Sleep (SWS) Memory Reactivation & Circadian Safety Auditor (Package #167, MCP #177).

Audits closed-loop SWS up-state phase-locked neuromodulation for memory consolidation / MCI:
  - Up-state phase-locking accuracy >= 80.0% (within +-30 deg of 0.5-1.5 Hz peak)
  - Sleep spindle power enhancement >= 12.0% with micro-arousals <= 3.0 / hr
  - REM sleep architecture preservation >= 92.0% of baseline
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_sws_memory_bci(
    system_name: str = "MemWave-SWS-PhaseLock",
    upstate_phase_lock_pct: float = 86.5,
    spindle_power_gain_pct: float = 18.0,
    micro_arousals_per_hr: float = 1.4,
    rem_preservation_pct: float = 96.0,
) -> Dict[str, Any]:
    """Verify closed-loop SWS up-state phase-locking, spindle enhancement, and sleep architecture safety."""
    violations: List[str] = []
    if upstate_phase_lock_pct < 80.0:
        violations.append(
            f"PHASE_LOCK_LOW: SWS up-state phase-lock accuracy ({upstate_phase_lock_pct:.1f}%) < 80.0% target."
        )
    if spindle_power_gain_pct < 12.0:
        violations.append(
            f"SPINDLE_GAIN_LOW: Sleep spindle power boost ({spindle_power_gain_pct:.1f}%) < 12.0% efficacy floor."
        )
    if micro_arousals_per_hr > 3.0:
        violations.append(
            f"SLEEP_FRAGMENTATION: Induced micro-arousals ({micro_arousals_per_hr:.1f}/hr) > 3.0/hr safety cap."
        )
    if rem_preservation_pct < 92.0:
        violations.append(
            f"REM_SUPPRESSION_RISK: REM architecture preservation ({rem_preservation_pct:.1f}%) < 92.0% baseline."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.sws_memory_bci.v1",
        "system_name": system_name,
        "passed": passed,
        "verdict": "SWS_MEMORY_BCI_PASS" if passed else "SLEEP_NEUROMOD_HOLD",
        "sleep_metrics": {
            "upstate_phase_lock_pct": round(upstate_phase_lock_pct, 2),
            "spindle_power_gain_pct": round(spindle_power_gain_pct, 2),
            "micro_arousals_per_hr": round(micro_arousals_per_hr, 2),
            "rem_preservation_pct": round(rem_preservation_pct, 2),
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico closed-loop SWS phase-locking and sleep-architecture verification; "
            "requires polysomnography (PSG) clinical trials and regulatory review."
        ),
    }
    payload["sws_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
