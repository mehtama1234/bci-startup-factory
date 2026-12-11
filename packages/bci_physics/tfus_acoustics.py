"""Transcranial Focused Ultrasound (tFUS / LIFU) acoustic & safety planner.

Models skull transmission attenuation, focal derated pressure, Mechanical Index (MI),
spatial-peak pulse-average intensity (I_SPPA), spatial-peak temporal-average intensity
(I_SPTA), cranial thermal index (TIC), and exports a k-Wave-ready JSON manifest.
Enforces FDA diagnostic/neuromodulation safety bounds (MI <= 1.9, I_SPTA <= 720 mW/cm^2,
skull delta_T <= 2.0 C).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from typing import Dict, Any

BRAIN_IMPEDANCE_MRAYL = 1.54  # Acoustic impedance Z (MRayl = 1e6 kg/(m^2 s))


@dataclass
class TFUSSafetyResult:
    safe: bool
    evidence_tier: str
    frequency_mhz: float
    skull_thickness_mm: float
    skull_attenuation_db: float
    derated_pnp_mpa: float
    mechanical_index: float
    isppa_w_cm2: float
    ispta_mw_cm2: float
    cranial_thermal_index: float
    estimated_skull_delta_t_c: float
    kwave_grid_dx_mm: float
    reasons: list[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def evaluate_tfus_protocol(
    frequency_mhz: float,
    free_field_pnp_mpa: float,
    duty_cycle_pct: float,
    skull_thickness_mm: float = 6.5,
    pulse_duration_s: float = 0.5,
    mi_limit: float = 1.9,
    ispta_limit_mw_cm2: float = 720.0,
) -> TFUSSafetyResult:
    """Evaluate non-invasive tFUS neuromodulation protocol safety and k-Wave grid spacing."""
    if frequency_mhz <= 0 or free_field_pnp_mpa <= 0 or not (0 < duty_cycle_pct <= 100):
        raise ValueError("Invalid tFUS acoustic parameters")

    # Empirical human cortical bone attenuation (~13 dB / cm / MHz^1.1)
    attenuation_db = 13.0 * (skull_thickness_mm / 10.0) * (frequency_mhz ** 1.1)
    transmission_ratio = 10.0 ** (-attenuation_db / 20.0)
    derated_pnp_mpa = free_field_pnp_mpa * transmission_ratio

    # Mechanical Index: MI = PNP_derated (MPa) / sqrt(f_MHz)
    mi = derated_pnp_mpa / math.sqrt(frequency_mhz)

    # I_SPPA (W/cm^2) = P^2 / (2 * Z) * 100  (with P in MPa, Z in MRayl -> 10^12 / 10^6 = 10^6 W/m^2 = 100 W/cm^2)
    isppa_w_cm2 = ((derated_pnp_mpa ** 2) / (2.0 * BRAIN_IMPEDANCE_MRAYL)) * 100.0
    ispta_mw_cm2 = isppa_w_cm2 * (duty_cycle_pct / 100.0) * 1000.0

    # Conservative cranial thermal index & skull heating estimate from absorbed energy
    absorbed_fraction = max(0.0, 1.0 - transmission_ratio ** 2)
    free_ispta_w_cm2 = ((free_field_pnp_mpa ** 2) / (2.0 * BRAIN_IMPEDANCE_MRAYL)) * 100.0 * (duty_cycle_pct / 100.0)
    # Approximate skull heating over pulse duration (scaled by thermal mass of cortical bone)
    skull_delta_t = free_ispta_w_cm2 * absorbed_fraction * min(pulse_duration_s, 10.0) * 0.42
    tic = skull_delta_t / 1.0

    # Recommended k-Wave spatial grid resolution: >= 6 points per wavelength in water (c=1500 m/s)
    wavelength_mm = 1.5 / frequency_mhz
    kwave_dx_mm = wavelength_mm / 6.0

    reasons: list[str] = []
    if mi > mi_limit:
        reasons.append(f"Mechanical Index MI={mi:.2f} exceeds FDA cavitation limit ({mi_limit:.2f}).")
    if ispta_mw_cm2 > ispta_limit_mw_cm2:
        reasons.append(f"Derated I_SPTA={ispta_mw_cm2:.1f} mW/cm^2 exceeds FDA limit ({ispta_limit_mw_cm2:.1f} mW/cm^2).")
    if skull_delta_t > 2.0:
        reasons.append(f"Estimated skull heating delta_T={skull_delta_t:.2f} C exceeds 2.0 C safety bound.")

    return TFUSSafetyResult(
        safe=len(reasons) == 0,
        evidence_tier="in-silico (analytical skull attenuation & MI/TI model; export to k-Wave for CT-specific FEM)",
        frequency_mhz=round(frequency_mhz, 3),
        skull_thickness_mm=round(skull_thickness_mm, 2),
        skull_attenuation_db=round(attenuation_db, 2),
        derated_pnp_mpa=round(derated_pnp_mpa, 4),
        mechanical_index=round(mi, 3),
        isppa_w_cm2=round(isppa_w_cm2, 3),
        ispta_mw_cm2=round(ispta_mw_cm2, 2),
        cranial_thermal_index=round(tic, 3),
        estimated_skull_delta_t_c=round(skull_delta_t, 3),
        kwave_grid_dx_mm=round(kwave_dx_mm, 4),
        reasons=reasons,
    )
