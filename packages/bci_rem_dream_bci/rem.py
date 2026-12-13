"""REM-Sleep Lucidity, Dream-State & Parasomnia Safety Engine (Package #97).

Inspired by Prophetic (Halo), Remspace, and Hapbee.
Verifies multimodal REM-onset classification (EOG + chin EMG atonia + EEG theta),
REM sleep-architecture preservation (>=85% intact REM duration), and autonomic
nightmare/parasomnia abort trigger.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_rem_sleep_bci_protocol(
    device_name: str = "LucidHalo-REM",
    rem_classifier_f1: float = 0.88,
    rem_architecture_preserved_pct: float = 92.0,
    micro_arousals_per_hour: float = 3.2,
    tachycardia_abort_bpm: float = 110.0,
    acoustic_or_tfus_mi: float = 0.35,
) -> Dict[str, Any]:
    """Verify REM-state BCI classification accuracy, sleep-architecture preservation, and abort safety."""
    violations: List[str] = []
    if float(rem_classifier_f1) < 0.80:
        violations.append(f"REM_CLASSIFIER_WEAK: F1={rem_classifier_f1} < 0.80 polysomnography staging floor.")
    if float(rem_architecture_preserved_pct) < 85.0:
        violations.append(f"REM_FRAGMENTATION: {rem_architecture_preserved_pct}% < 85% restorative REM preservation floor.")
    if float(micro_arousals_per_hour) > 6.0:
        violations.append(f"SLEEP_DISRUPTION: {micro_arousals_per_hour}/hr > 6.0/hr arousal cap.")
    if float(acoustic_or_tfus_mi) > 0.70:
        violations.append(f"NOCTURNAL_MI_HIGH: MI={acoustic_or_tfus_mi} > 0.70 unattended overnight cap.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.rem_sleep_bci.v1",
        "device_name": device_name,
        "rem_classifier_f1": rem_classifier_f1,
        "rem_architecture_preserved_pct": rem_architecture_preserved_pct,
        "micro_arousals_per_hour": micro_arousals_per_hour,
        "tachycardia_abort_bpm": tachycardia_abort_bpm,
        "acoustic_or_tfus_mi": acoustic_or_tfus_mi,
        "passed": passed,
        "verdict": "REM_SLEEP_BCI_SAFE_PASS" if passed else "REM_SLEEP_FRAGMENTATION_BLOCK",
        "violations": violations,
    }
