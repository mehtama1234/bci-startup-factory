"""Pennes Bioheat thermal safety calculator for implanted BCI ASICs & RF links.

Enforces ISO 14708-3 active implantable neurostimulator outer-surface thermal
rise limit: delta_T <= 2.0 C above 37.0 C core brain temperature.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from typing import Dict, Any

# Standard cortical gray-matter Pennes bioheat constants
K_TISSUE_W_M_K = 0.51         # Thermal conductivity of brain tissue (W / m / K)
RHO_BLOOD_KG_M3 = 1050.0      # Blood density (kg / m^3)
C_BLOOD_J_KG_K = 3617.0       # Specific heat of blood (J / kg / K)
W_PERFUSION_S = 0.0085        # Cortical blood perfusion rate (1/s)


@dataclass
class BioheatResult:
    safe: bool
    evidence_tier: str
    total_power_mw: float
    surface_area_cm2: float
    power_flux_mw_cm2: float
    steady_state_delta_t_c: float
    peak_tissue_temp_c: float
    iso_14708_3_limit_c: float
    thermal_margin_c: float
    reasons: list[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def evaluate_implant_bioheat(
    asic_power_mw: float,
    rf_wireless_loss_mw: float,
    housing_surface_area_cm2: float,
    max_delta_t_c: float = 2.0,
    ambient_brain_temp_c: float = 37.0,
) -> BioheatResult:
    """Estimate steady-state cortical temperature rise using Pennes spherical Green's solution."""
    if asic_power_mw < 0 or rf_wireless_loss_mw < 0 or housing_surface_area_cm2 <= 0:
        raise ValueError("Powers must be non-negative and housing_surface_area_cm2 must be positive")

    total_power_mw = asic_power_mw + rf_wireless_loss_mw
    total_power_w = total_power_mw * 1e-3
    area_m2 = housing_surface_area_cm2 * 1e-4

    # Equivalent spherical radius r0 from housing surface area A = 4 * pi * r0^2
    r0 = math.sqrt(area_m2 / (4.0 * math.pi))
    # Characteristic Pennes perfusion decay constant beta = sqrt(rho_b * c_b * w_b / k)
    beta = math.sqrt((RHO_BLOOD_KG_M3 * C_BLOOD_J_KG_K * W_PERFUSION_S) / K_TISSUE_W_M_K)

    # Steady-state spherical Pennes surface temperature rise:
    # delta_T(r0) = P / (4 * pi * k * r0 * (1 + beta * r0))
    delta_t = total_power_w / (4.0 * math.pi * K_TISSUE_W_M_K * r0 * (1.0 + beta * r0))
    peak_temp = ambient_brain_temp_c + delta_t
    flux_mw_cm2 = total_power_mw / housing_surface_area_cm2
    margin = max_delta_t_c - delta_t

    reasons: list[str] = []
    if delta_t > max_delta_t_c:
        reasons.append(
            f"Steady-state cortical heating delta_T={delta_t:.2f} C exceeds ISO 14708-3 limit ({max_delta_t_c:.1f} C)."
        )
    if flux_mw_cm2 > 40.0:
        reasons.append(
            f"Surface heat flux {flux_mw_cm2:.1f} mW/cm^2 exceeds conservative chronic implant guideline (40.0 mW/cm^2)."
        )

    return BioheatResult(
        safe=len(reasons) == 0,
        evidence_tier="in-silico (Pennes bioheat analytical model)",
        total_power_mw=round(total_power_mw, 2),
        surface_area_cm2=round(housing_surface_area_cm2, 3),
        power_flux_mw_cm2=round(flux_mw_cm2, 2),
        steady_state_delta_t_c=round(delta_t, 3),
        peak_tissue_temp_c=round(peak_temp, 3),
        iso_14708_3_limit_c=max_delta_t_c,
        thermal_margin_c=round(margin, 3),
        reasons=reasons,
    )
