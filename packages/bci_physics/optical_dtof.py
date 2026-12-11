"""TD-fNIRS Optical Diffusion (DTOF) & Dual-Wavelength Chromophore Engine.

Zero-dependency pure-Python port of NeuroFlow Platform's `neuroflow.physics.dtof`:
semi-infinite extrapolated boundary condition (EBC) diffusion Green's function,
statistical moments (m0, m1, m2), and 690nm / 850nm HbO/HbR inversion.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from typing import Dict, Any, List

C_LIGHT_MM_NS = 299.792458 / 1.4  # Speed of light in brain tissue (n = 1.4), mm/ns

# Molar extinction coefficients (cm^-1 M^-1) for HbO and HbR at 690 nm and 850 nm
EXT_690_HBO = 276.0
EXT_690_HBR = 2051.0
EXT_850_HBO = 1058.0
EXT_850_HBR = 691.0


@dataclass
class OpticalDTOFResult:
    safe: bool
    evidence_tier: str
    rho_mm: float
    mu_a_mm_inv: float
    mu_sp_mm_inv: float
    m0_total_intensity: float
    m1_mean_tof_ns: float
    m2_variance_ns2: float
    mean_pathlength_mm: float
    delta_hbo_um: float
    delta_hbr_um: float
    tissue_oxygen_sat_pct: float
    reasons: list[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def evaluate_td_fnirs_dtof(
    rho_mm: float = 30.0,
    mu_a_mm_inv: float = 0.015,
    mu_sp_mm_inv: float = 1.0,
    delta_od_690: float = 0.04,
    delta_od_850: float = 0.06,
    laser_power_mw_cm2: float = 120.0,
) -> OpticalDTOFResult:
    """Compute semi-infinite EBC DTOF moments and 690/850nm HbO/HbR inversion."""
    if rho_mm <= 0 or mu_a_mm_inv <= 0 or mu_sp_mm_inv <= 0:
        raise ValueError("rho_mm, mu_a_mm_inv, and mu_sp_mm_inv must be positive")

    d_mm = 1.0 / (3.0 * (mu_a_mm_inv + mu_sp_mm_inv))
    z0 = 1.0 / mu_sp_mm_inv
    # Extrapolated boundary distance zb for n=1.4 (A ~= 2.95)
    zb = 2.0 * 2.95 * d_mm
    zp = z0 + 2.0 * zb

    # Sample DTOF reflectance R(t) from 0.05 ns to 4.0 ns
    dt = 0.02
    ts: List[float] = [0.05 + i * dt for i in range(200)]
    rs: List[float] = []
    for t in ts:
        ct = C_LIGHT_MM_NS * t
        denom = 4.0 * d_mm * ct
        pref = (4.0 * math.pi * d_mm * C_LIGHT_MM_NS) ** (-1.5) * (t ** (-2.5))
        exp_abs = math.exp(-mu_a_mm_inv * ct)
        term1 = z0 * math.exp(-(rho_mm ** 2 + z0 ** 2) / denom)
        term2 = zp * math.exp(-(rho_mm ** 2 + zp ** 2) / denom)
        val = max(0.0, 0.5 * pref * exp_abs * (term1 + term2))
        rs.append(val)

    m0 = sum(rs) * dt
    if m0 <= 0:
        m1 = 0.0
        m2 = 0.0
    else:
        m1 = sum(t * r for t, r in zip(ts, rs)) * dt / m0
        m2 = sum(((t - m1) ** 2) * r for t, r in zip(ts, rs)) * dt / m0

    mean_pathlength_mm = C_LIGHT_MM_NS * m1
    dpf_cm = max(mean_pathlength_mm / 10.0, 1e-3)

    # 2x2 Modified Beer-Lambert inversion for delta-HbO and delta-HbR (uM)
    det = EXT_690_HBO * EXT_850_HBR - EXT_690_HBR * EXT_850_HBO
    b1 = (delta_od_690 / dpf_cm) * 1e6
    b2 = (delta_od_850 / dpf_cm) * 1e6
    delta_hbo = (b1 * EXT_850_HBR - EXT_690_HBR * b2) / det
    delta_hbr = (EXT_690_HBO * b2 - b1 * EXT_850_HBO) / det

    # Nominal baseline 70 uM HbO / 30 uM HbR -> StO2%
    hbo_tot = max(1.0, 70.0 + delta_hbo)
    hbr_tot = max(1.0, 30.0 + delta_hbr)
    sto2 = 100.0 * hbo_tot / (hbo_tot + hbr_tot)

    reasons: list[str] = []
    # ANSI Z136.1 skin MPE for continuous 690-850nm NIR (~200-400 mW/cm^2)
    if laser_power_mw_cm2 > 200.0:
        reasons.append(f"Laser irradiance {laser_power_mw_cm2:.1f} mW/cm^2 exceeds conservative ANSI Z136.1 skin MPE (200 mW/cm^2).")
    if m1 < 0.3:
        reasons.append(f"Mean time-of-flight {m1:.2f} ns too shallow for cortical sensitivity (check optode spacing rho).")

    return OpticalDTOFResult(
        safe=len(reasons) == 0,
        evidence_tier="in-silico (NeuroFlow semi-infinite EBC DTOF Green's function)",
        rho_mm=round(rho_mm, 2),
        mu_a_mm_inv=round(mu_a_mm_inv, 4),
        mu_sp_mm_inv=round(mu_sp_mm_inv, 3),
        m0_total_intensity=round(m0, 6),
        m1_mean_tof_ns=round(m1, 3),
        m2_variance_ns2=round(m2, 4),
        mean_pathlength_mm=round(mean_pathlength_mm, 2),
        delta_hbo_um=round(delta_hbo, 3),
        delta_hbr_um=round(delta_hbr, 3),
        tissue_oxygen_sat_pct=round(sto2, 2),
        reasons=reasons,
    )
