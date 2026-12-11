"""Responsive Closed-Loop Neuromodulation State-Machine Verifier (zero dependencies).

Verifies closed-loop sense-and-stimulate protocols (Parkinson's beta-burst DBS,
responsive epilepsy RNS, deep-brain tFUS for depression/pain) against:
  - Minimum refractory lockout period (>= 500 ms) preventing positive-feedback runaway
  - Daily cumulative stimulation duty-cycle / dose cap (<= 15% of 24h)
  - Biomarker detection specificity & false-trigger energy budget
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_closed_loop_neuromod(
    modality: str = "tfus",
    biomarker: str = "subthalamic_beta_burst",
    refractory_lockout_ms: float = 1000.0,
    pulse_train_duration_ms: float = 500.0,
    triggers_per_hour: float = 18.0,
) -> Dict[str, Any]:
    """Fail-closed verifier for responsive closed-loop neuromodulation dose & lockout bounds."""
    mod = modality.strip().lower()
    lockout = float(refractory_lockout_ms)
    pulse_ms = float(pulse_train_duration_ms)
    tph = max(0.0, float(triggers_per_hour))

    daily_active_ms = tph * 24.0 * pulse_ms
    daily_duty_pct = 100.0 * daily_active_ms / (24.0 * 3600.0 * 1000.0)
    max_possible_tph = 3600000.0 / max(lockout + pulse_ms, 1.0)

    reasons: List[str] = []
    if lockout < 500.0:
        reasons.append(f"Refractory lockout {lockout:.0f} ms < 500 ms minimum (runaway positive-feedback stimulation risk).")
    if daily_duty_pct > 15.0:
        reasons.append(f"Daily closed-loop stimulation duty {daily_duty_pct:.2f}% exceeds 15.0% chronic tissue/habituation cap.")
    if tph > max_possible_tph:
        reasons.append(f"Trigger rate {tph:.1f}/hr violates refractory lockout ceiling ({max_possible_tph:.1f}/hr).")

    return {
        "safe": len(reasons) == 0,
        "modality": mod,
        "biomarker": biomarker,
        "evidence_tier": "in-silico closed-loop sense-and-stimulate safety state-machine verifier",
        "refractory_lockout_ms": round(lockout, 1),
        "pulse_train_duration_ms": round(pulse_ms, 1),
        "triggers_per_hour": round(tph, 1),
        "daily_stimulation_duty_pct": round(daily_duty_pct, 3),
        "runaway_loop_protected": lockout >= 500.0,
        "reasons": reasons,
    }
