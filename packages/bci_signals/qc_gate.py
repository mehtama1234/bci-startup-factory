"""Automated BCI Signal Quality & Hardware Integrity QC Gate."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, Any, List


@dataclass
class SignalQCResult:
    passed: bool
    modality: str
    good_channel_ratio: float
    impedance_ok: bool
    cardiac_snr_db: float
    line_noise_ratio: float
    motion_burst_pct: float
    reasons: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def evaluate_signal_qc(
    modality: str,
    total_channels: int,
    bad_channels: int,
    median_impedance_kohm: float = 35.0,
    cardiac_snr_db: float = 8.5,
    line_noise_ratio: float = 0.04,
    motion_burst_pct: float = 2.0,
) -> SignalQCResult:
    """Fail-closed hardware and physiological signal quality gate."""
    if total_channels <= 0 or bad_channels < 0 or bad_channels > total_channels:
        raise ValueError("Invalid channel counts")

    good_ratio = (total_channels - bad_channels) / total_channels
    mod = modality.strip().lower()
    reasons: List[str] = []

    if good_ratio < 0.80:
        reasons.append(f"Usable channel ratio {good_ratio:.1%} below 80% clinical minimum.")

    impedance_ok = True
    if mod in ("intracortical", "ecog", "eeg"):
        max_z = 500.0 if mod == "intracortical" else 50.0
        if median_impedance_kohm > max_z:
            impedance_ok = False
            reasons.append(f"Median impedance {median_impedance_kohm:.1f} kOhm exceeds {mod} threshold ({max_z:.0f} kOhm).")
        if line_noise_ratio > 0.15:
            reasons.append(f"50/60 Hz line-noise ratio {line_noise_ratio:.2f} exceeds 0.15 threshold.")

    if mod in ("td-fnirs", "optical", "fnirs"):
        if cardiac_snr_db < 3.0:
            reasons.append(f"Optical cardiac pulse SNR {cardiac_snr_db:.1f} dB below 3.0 dB scalp-coupling floor.")

    if motion_burst_pct > 15.0:
        reasons.append(f"Motion artifact burst {motion_burst_pct:.1f}% exceeds 15.0% epoch rejection limit.")

    return SignalQCResult(
        passed=len(reasons) == 0,
        modality=mod,
        good_channel_ratio=round(good_ratio, 4),
        impedance_ok=impedance_ok,
        cardiac_snr_db=round(cardiac_snr_db, 2),
        line_noise_ratio=round(line_noise_ratio, 4),
        motion_burst_pct=round(motion_burst_pct, 2),
        reasons=reasons,
    )
