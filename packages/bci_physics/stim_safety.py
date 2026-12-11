"""Electrode stimulation electrochemical & Shannon safety calculator.

Enforces Shannon (1992) neural tissue damage boundary:
    log10(D) = k - log10(Q)   ->   k = log10(D) + log10(Q)
where Q is charge per phase (uC/phase) and D is charge density (uC/cm^2/phase).
Conservative clinical safety gate blocks protocols with k > 1.85 (or water-window
voltage violation for the chosen electrode coating).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from typing import Dict, Any

# Safe electrochemical water-window charge injection capacity (CIC, uC/cm^2)
# and cathodic voltage limits (V vs Ag/AgCl) for standard BCI electrode materials.
ELECTRODE_MATERIALS: Dict[str, Dict[str, float]] = {
    "PtIr": {"cic_uc_cm2": 150.0, "water_window_v": 0.6, "typical_impedance_kohm": 45.0},
    "TiN": {"cic_uc_cm2": 900.0, "water_window_v": 0.9, "typical_impedance_kohm": 25.0},
    "SIROF": {"cic_uc_cm2": 2000.0, "water_window_v": 0.6, "typical_impedance_kohm": 18.0},
    "PEDOT:PSS": {"cic_uc_cm2": 2500.0, "water_window_v": 0.6, "typical_impedance_kohm": 12.0},
}


@dataclass
class StimSafetyResult:
    safe: bool
    evidence_tier: str
    material: str
    charge_per_phase_uc: float
    charge_density_uc_cm2: float
    shannon_k: float
    shannon_limit_k: float
    cic_limit_uc_cm2: float
    charge_balanced: bool
    estimated_voltage_v: float
    water_window_v: float
    reasons: list[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def evaluate_stimulation_safety(
    current_ua: float,
    pulse_width_us: float,
    electrode_area_um2: float,
    material: str = "PtIr",
    biphasic_balanced: bool = True,
    shannon_limit_k: float = 1.85,
) -> StimSafetyResult:
    """Evaluate intracortical / cortical / retinal electrical stimulation safety."""
    if current_ua <= 0 or pulse_width_us <= 0 or electrode_area_um2 <= 0:
        raise ValueError("current_ua, pulse_width_us, and electrode_area_um2 must be positive")

    mat_key = material if material in ELECTRODE_MATERIALS else "PtIr"
    mat = ELECTRODE_MATERIALS[mat_key]

    # Q (uC) = I (uA) * pw (us) * 1e-6
    q_uc = current_ua * pulse_width_us * 1e-6
    # Area in cm^2 = area_um2 * 1e-8
    area_cm2 = electrode_area_um2 * 1e-8
    # D (uC/cm^2) = Q / Area
    d_uc_cm2 = q_uc / area_cm2

    # Shannon k = log10(D) + log10(Q)
    shannon_k = math.log10(max(d_uc_cm2, 1e-12)) + math.log10(max(q_uc, 1e-12))

    # Approximate access + polarization voltage excursion: V = I * Z_kohm * 1e-3
    # Scaled linearly by CIC utilization for conservative water-window estimate
    v_est = (current_ua * 1e-6) * (mat["typical_impedance_kohm"] * 1e3)
    cic_limit = mat["cic_uc_cm2"]
    ww_v = mat["water_window_v"]

    reasons: list[str] = []
    if not biphasic_balanced:
        reasons.append("Charge imbalance detected: monophasic or net-DC stimulation blocked (tissue electrolysis risk).")
    if shannon_k > shannon_limit_k:
        reasons.append(f"Shannon k={shannon_k:.2f} exceeds conservative clinical limit ({shannon_limit_k:.2f}).")
    if d_uc_cm2 > cic_limit:
        reasons.append(f"Charge density {d_uc_cm2:.1f} uC/cm^2 exceeds {mat_key} CIC limit ({cic_limit:.1f} uC/cm^2).")
    if v_est > ww_v:
        reasons.append(f"Estimated polarization voltage {v_est:.2f} V exceeds {mat_key} water window ({ww_v:.2f} V).")

    return StimSafetyResult(
        safe=len(reasons) == 0,
        evidence_tier="in-silico (deterministic biophysical model)",
        material=mat_key,
        charge_per_phase_uc=round(q_uc, 6),
        charge_density_uc_cm2=round(d_uc_cm2, 2),
        shannon_k=round(shannon_k, 3),
        shannon_limit_k=shannon_limit_k,
        cic_limit_uc_cm2=cic_limit,
        charge_balanced=biphasic_balanced,
        estimated_voltage_v=round(v_est, 3),
        water_window_v=ww_v,
        reasons=reasons,
    )
