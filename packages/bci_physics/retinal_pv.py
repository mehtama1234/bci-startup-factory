"""Subretinal Photovoltaic & Sensory Prosthetic Safety Calculator (Science PRIMA archetype).

Models near-infrared (880 nm) pulsed projection onto a subretinal silicon photovoltaic
pixel array, ocular ANSI Z136.1 thermal/irradiance MPE, and charge-balanced biphasic
retinal stimulation current density.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from typing import Dict, Any


@dataclass
class RetinalPVResult:
    safe: bool
    evidence_tier: str
    nir_irradiance_mw_mm2: float
    duty_cycle_pct: float
    avg_retinal_irradiance_mw_mm2: float
    ansi_ocular_mpe_mw_mm2: float
    pixel_pitch_um: float
    photocurrent_ua: float
    charge_density_uc_cm2: float
    shannon_k: float
    reasons: list[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def evaluate_retinal_pv_implant(
    nir_irradiance_mw_mm2: float = 3.5,
    duty_cycle_pct: float = 15.0,
    pulse_width_ms: float = 4.0,
    pixel_pitch_um: float = 100.0,
    responsivity_a_w: float = 0.35,
    ansi_ocular_mpe_mw_mm2: float = 2.0,
) -> RetinalPVResult:
    """Verify ocular NIR irradiance MPE and photovoltaic retinal stimulation safety."""
    if nir_irradiance_mw_mm2 <= 0 or not (0 < duty_cycle_pct <= 100) or pixel_pitch_um <= 0:
        raise ValueError("Invalid retinal photovoltaic parameters")

    avg_irr = nir_irradiance_mw_mm2 * (duty_cycle_pct / 100.0)
    # Active photodiode area ~60% of pixel pitch^2
    pixel_area_mm2 = (pixel_pitch_um * 1e-3) ** 2
    optical_power_mw = nir_irradiance_mw_mm2 * pixel_area_mm2 * 0.60
    # Photocurrent (uA) = P(mW) * R(A/W) * 1000
    photocurrent_ua = optical_power_mw * responsivity_a_w * 1000.0

    # Active electrode disk ~20% of pixel area -> cm^2
    elec_area_cm2 = (pixel_area_mm2 * 0.20) * 1e-2
    q_uc = photocurrent_ua * (pulse_width_ms * 1000.0) * 1e-6
    d_uc_cm2 = q_uc / max(elec_area_cm2, 1e-12)
    shannon_k = math.log10(max(d_uc_cm2, 1e-12)) + math.log10(max(q_uc, 1e-12))

    reasons: list[str] = []
    if avg_irr > ansi_ocular_mpe_mw_mm2:
        reasons.append(
            f"Average retinal NIR irradiance {avg_irr:.2f} mW/mm^2 exceeds ANSI Z136.1 ocular MPE ({ansi_ocular_mpe_mw_mm2:.2f} mW/mm^2)."
        )
    if shannon_k > 1.85:
        reasons.append(f"Retinal stimulation Shannon k={shannon_k:.2f} exceeds conservative limit (1.85).")

    return RetinalPVResult(
        safe=len(reasons) == 0,
        evidence_tier="in-silico (subretinal photovoltaic NIR & ANSI ocular MPE model)",
        nir_irradiance_mw_mm2=round(nir_irradiance_mw_mm2, 3),
        duty_cycle_pct=round(duty_cycle_pct, 2),
        avg_retinal_irradiance_mw_mm2=round(avg_irr, 3),
        ansi_ocular_mpe_mw_mm2=ansi_ocular_mpe_mw_mm2,
        pixel_pitch_um=round(pixel_pitch_um, 1),
        photocurrent_ua=round(photocurrent_ua, 3),
        charge_density_uc_cm2=round(d_uc_cm2, 2),
        shannon_k=round(shannon_k, 3),
        reasons=reasons,
    )
