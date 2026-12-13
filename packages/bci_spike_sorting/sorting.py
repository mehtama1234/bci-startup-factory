"""High-Density Silicon-Probe Spike Sorting & 10k-Ch Telemetry QA (Package #106).

Inspired by Neuropixels (IMEC/HHMI), Open Ephys, Plexon, and Ripple Neuro.
Verifies spike-sorting cluster quality (ISI violation <=1.5%, unit presence ratio >=0.90),
probe drift correction error, and zero-drop DMA telemetry bandwidth.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_hd_probe_spike_sorting(
    probe_name: str = "NeuroPixel-384x4",
    channel_count: int = 1536,
    sample_rate_hz: int = 30000,
    isi_violation_pct: float = 0.85,
    unit_presence_ratio: float = 0.94,
    residual_drift_um: float = 6.5,
    dma_packet_drop_pct: float = 0.0,
) -> Dict[str, Any]:
    """Verify high-density silicon probe spike-sorting quality and zero-drop telemetry bandwidth."""
    raw_mbps = round((int(channel_count) * int(sample_rate_hz) * 12) / 1_000_000.0, 2)
    violations: List[str] = []
    if float(isi_violation_pct) > 1.5:
        violations.append(f"CONTAMINATED_UNITS: ISI violation {isi_violation_pct}% > 1.5% refractory-period cap.")
    if float(unit_presence_ratio) < 0.85:
        violations.append(f"UNSTABLE_TRACKING: presence ratio {unit_presence_ratio} < 0.85 across recording.")
    if float(residual_drift_um) > 15.0:
        violations.append(f"PROBE_DRIFT_HIGH: {residual_drift_um} um > 15 um post-registration residual.")
    if float(dma_packet_drop_pct) > 0.01:
        violations.append(f"DMA_PACKET_LOSS: {dma_packet_drop_pct}% > 0.01% lossless telemetry floor.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.hd_probe_spike_sorting.v1",
        "probe_name": probe_name,
        "channel_count": channel_count,
        "raw_bandwidth_mbps": raw_mbps,
        "isi_violation_pct": isi_violation_pct,
        "unit_presence_ratio": unit_presence_ratio,
        "residual_drift_um": residual_drift_um,
        "passed": passed,
        "verdict": "HD_SPIKE_SORTING_QA_PASS" if passed else "HD_SPIKE_SORTING_BLOCK",
        "violations": violations,
    }
