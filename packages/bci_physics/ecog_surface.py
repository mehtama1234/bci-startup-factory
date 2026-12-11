"""Thin-Film Subdural / Micro-ECoG Surface Array Physics Gate (Precision Neuroscience archetype).

Checks polyimide film bending stiffness (conformability to cortical gyri), electrode
site impedance, and high-gamma (70-150 Hz) spatial Nyquist sampling pitch.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from typing import Dict, Any


@dataclass
class ECoGSurfaceResult:
    safe: bool
    evidence_tier: str
    film_thickness_um: float
    electrode_diameter_um: float
    site_pitch_um: float
    bending_stiffness_pa_m3: float
    estimated_impedance_kohm: float
    high_gamma_nyquist_ok: bool
    reasons: list[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def evaluate_ecog_surface_array(
    film_thickness_um: float = 12.0,
    electrode_diameter_um: float = 50.0,
    site_pitch_um: float = 400.0,
    youngs_modulus_gpa: float = 2.8,
) -> ECoGSurfaceResult:
    """Verify thin-film cortical array mechanical conformability and recording impedance."""
    if film_thickness_um <= 0 or electrode_diameter_um <= 0 or site_pitch_um <= 0:
        raise ValueError("Thin-film ECoG geometry parameters must be positive")

    # Bending stiffness per unit width D = E * h^3 / (12 * (1 - nu^2)), nu=0.34
    h_m = film_thickness_um * 1e-6
    e_pa = youngs_modulus_gpa * 1e9
    stiffness = (e_pa * (h_m ** 3)) / (12.0 * (1.0 - 0.34 ** 2))

    # Approximate 1 kHz PtIr/PEDOT thin-film site impedance inversely proportional to area
    area_um2 = math.pi * ((electrode_diameter_um / 2.0) ** 2)
    est_impedance_kohm = 45000.0 / max(area_um2, 1.0)

    # Cortical high-gamma spatial correlation length ~1-2 mm -> pitch <= 1000 um satisfies Nyquist
    nyquist_ok = site_pitch_um <= 1000.0

    reasons: list[str] = []
    if film_thickness_um > 25.0:
        reasons.append(f"Polyimide film thickness {film_thickness_um:.1f} um exceeds 25.0 um non-compressive subdural limit.")
    if est_impedance_kohm > 150.0:
        reasons.append(f"Site impedance {est_impedance_kohm:.1f} kOhm exceeds 150 kOhm micro-ECoG noise floor.")
    if not nyquist_ok:
        reasons.append(f"Electrode pitch {site_pitch_um:.0f} um too coarse for high-gamma cortical column mapping (<= 1000 um).")

    return ECoGSurfaceResult(
        safe=len(reasons) == 0,
        evidence_tier="in-silico (thin-film Kirchhoff plate conformability & impedance model)",
        film_thickness_um=round(film_thickness_um, 2),
        electrode_diameter_um=round(electrode_diameter_um, 1),
        site_pitch_um=round(site_pitch_um, 1),
        bending_stiffness_pa_m3=round(stiffness, 12),
        estimated_impedance_kohm=round(est_impedance_kohm, 2),
        high_gamma_nyquist_ok=nyquist_ok,
        reasons=reasons,
    )
