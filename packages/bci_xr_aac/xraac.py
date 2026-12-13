"""AR/XR Spatial-BCI Photosensitive Safety (IEEE 1789) & Medicare DMEPOS Speech Reimbursement (Package #86).

Inspired by Cognixion ONE and NextMind.
Verifies SSVEP/P300 flicker frequency & modulation depth against IEEE 1789 photosensitive
seizure prevention, AR eye-gaze + EEG multimodal fusion latency, and Medicare DMEPOS
HCPCS E2510 speech-generating device (SGD) reimbursement economics.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_xr_aac_bci_system(
    device_name: str = "SpatialVox AR-BCI",
    ssvep_flicker_hz: float = 34.0,
    flicker_modulation_pct: float = 22.0,
    gaze_eeg_fusion_latency_ms: float = 85.0,
    typing_speed_wpm: float = 24.0,
    medicare_e2510_reimbursement_usd: float = 8400.0,
    unit_cogs_usd: float = 1950.0,
) -> Dict[str, Any]:
    """Verify IEEE 1789 photosensitive safety, AR+EEG fusion latency, and HCPCS E2510 gross margin."""
    gross_margin_pct = round(((float(medicare_e2510_reimbursement_usd) - float(unit_cogs_usd)) / max(float(medicare_e2510_reimbursement_usd), 1.0)) * 100.0, 1)

    violations: List[str] = []
    # Photosensitive epilepsy peak danger band is 15-25 Hz at high modulation depth (>30%)
    if 14.0 <= float(ssvep_flicker_hz) <= 26.0 and float(flicker_modulation_pct) > 30.0:
        violations.append(f"IEEE_1789_PHOTOSENSITIVE_RISK: {ssvep_flicker_hz} Hz @ {flicker_modulation_pct}% modulation sits in 15-25 Hz seizure hazard band.")
    if float(gaze_eeg_fusion_latency_ms) > 120.0:
        violations.append(f"XR_FUSION_LATENCY_HIGH: {gaze_eeg_fusion_latency_ms} ms > 120 ms comfortable AR selection ceiling.")
    if float(typing_speed_wpm) < 12.0:
        violations.append(f"AAC_THROUGHPUT_LOW: {typing_speed_wpm} WPM < 12 WPM clinical AAC utility floor.")
    if gross_margin_pct < 60.0:
        violations.append(f"DMEPOS_MARGIN_THIN: {gross_margin_pct}% < 60% HCPCS E2510 sustainable margin.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.xr_aac_bci_system.v1",
        "device_name": device_name,
        "hcpcs_code": "E2510 (Speech-Generating Device)",
        "ssvep_flicker_hz": ssvep_flicker_hz,
        "flicker_modulation_pct": flicker_modulation_pct,
        "gaze_eeg_fusion_latency_ms": gaze_eeg_fusion_latency_ms,
        "typing_speed_wpm": typing_speed_wpm,
        "dme_gross_margin_pct": gross_margin_pct,
        "passed": passed,
        "verdict": "XR_AAC_IEEE1789_AND_DMEPOS_PASS" if passed else "XR_AAC_SAFETY_OR_MARGIN_BLOCK",
        "violations": violations,
    }
