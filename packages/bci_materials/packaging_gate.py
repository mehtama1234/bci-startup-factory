"""Biocompatible Implant Packaging, Electrode Coating CIC & Bending Stiffness Gate.

Evaluates mechanical, electrochemical, and biocompatibility boundaries for neural
implants (pure Python stdlib, zero PyPI deps):
  1. Cytotoxicity / ISO 10993-5 & 10993-18 Material Screening:
     - Blocks toxic/unencapsulated materials (bare copper, leaded solder, unsealed silver).
  2. Electrode Coating Reversible Charge Injection Capacity (CIC, mC/cm^2):
     - Pt/PtIr (0.15), TiN (0.87), PEDOT:PSS (2.30), SIROF (3.00).
     - Fails closed if requested stimulation charge density exceeds reversible CIC.
  3. Thin-Film / Shank Bending Stiffness (D ~ E * t^3 / 12):
     - Evaluates substrate modulus (Silicon 160 GPa vs. Polyimide 2.5 GPa vs. Parylene-C 2.8 GPa
       vs. Elastomer 0.01 GPa) and thickness to flag chronic micromotion glial-scarring risk.
  4. Hermetic Moisture Permeation (WVTR) for 5-year in-vivo encapsulation integrity.

TRUTH-IN-EVIDENCE: Analytical materials engineering & ISO 10993 screening gate;
does NOT replace physical ISO 10993-5/10/11/18 certified lab extractables/leachables testing.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

_COATING_CIC_MC_CM2: Dict[str, float] = {
    "PT_IR": 0.15,
    "TIN": 0.87,
    "PEDOT_PSS": 2.30,
    "SIROF": 3.00,
    "GRAPHENE_POROUS": 1.80,
}

_SUBSTRATE_MODULUS_GPA: Dict[str, float] = {
    "SILICON": 160.0,
    "POLYIMIDE": 2.5,
    "PARYLENE_C": 2.8,
    "LCP": 9.5,
    "SILICONE_ELASTOMER": 0.005,
}

_ALLOWED_CANISTERS = {"TI_6AL_4V_ELI", "ALUMINA_CERAMIC", "SAPPHIRE", "LCP_HERMETIC", "PARYLENE_C_ENCAPSULATED"}
_BANNED_TOXIC_MATERIALS = {"BARE_COPPER", "LEADED_SOLDER", "UNSEALED_SILVER", "NICKEL_UNCOATED"}


def verify_implant_materials(
    device_name: str = "SpikeLink-1024",
    canister_material: str = "TI_6AL_4V_ELI",
    substrate_material: str = "POLYIMIDE",
    substrate_thickness_um: float = 8.0,
    electrode_coating: str = "SIROF",
    required_charge_density_mc_cm2: float = 0.85,
    wvtr_g_m2_day: float = 1.0e-5,
) -> Dict[str, Any]:
    """Verify implant materials against cytotoxicity, CIC electrolysis, bending stiffness, and WVTR limits."""
    can = canister_material.strip().upper()
    sub = substrate_material.strip().upper()
    coat = electrode_coating.strip().upper()
    violations: List[str] = []

    # 1. Cytotoxicity / ISO 10993-5 material screen
    biocompat_ok = (can in _ALLOWED_CANISTERS) and (can not in _BANNED_TOXIC_MATERIALS)
    if can in _BANNED_TOXIC_MATERIALS:
        violations.append(
            f"ISO_10993_5_CYTOTOXIC_MATERIAL: '{can}' is prohibited in tissue-contacting neural implants."
        )
    elif can not in _ALLOWED_CANISTERS:
        violations.append(
            f"ISO_10993_UNQUALIFIED_CANISTER: '{can}' is not in the qualified hermetic implant materials list."
        )

    # 2. Electrode coating reversible CIC check
    cic_limit = _COATING_CIC_MC_CM2.get(coat, 0.15)
    cic_ok = required_charge_density_mc_cm2 <= cic_limit
    if not cic_ok:
        violations.append(
            f"ELECTRODE_CIC_EXCEEDED: Required {required_charge_density_mc_cm2:.2f} mC/cm^2 > {coat} reversible CIC {cic_limit:.2f} mC/cm^2 (risk of water electrolysis & dissolution)."
        )

    # 3. Bending stiffness per unit width D = E * t^3 / (12 * (1 - nu^2)), in N*m
    e_pa = _SUBSTRATE_MODULUS_GPA.get(sub, 2.5) * 1e9
    t_m = max(substrate_thickness_um, 0.5) * 1e-6
    nu = 0.34
    bending_stiffness_n_m = (e_pa * (t_m ** 3)) / (12.0 * (1.0 - nu * nu))
    # Flexible chronic neural interfaces target D <= 1.0e-6 N*m to minimize micromotion glial scarring
    stiffness_ok = bending_stiffness_n_m <= 1.0e-6
    if not stiffness_ok:
        violations.append(
            f"CHRONIC_MICROMOTION_STIFFNESS_HIGH: D={bending_stiffness_n_m:.2e} N*m > 1.00e-6 N*m ({sub} at {substrate_thickness_um} um risks chronic glial encapsulation)."
        )

    # 4. Hermetic moisture permeation rate (WVTR <= 1e-4 g/m^2/day for 5-year electronics)
    wvtr_ok = wvtr_g_m2_day <= 1.0e-4
    if not wvtr_ok:
        violations.append(
            f"HERMETIC_WVTR_TOO_HIGH: {wvtr_g_m2_day:.2e} g/m^2/day > 1.00e-4 g/m^2/day 5-year moisture barrier limit."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-implant-materials.v1",
        "standards": ["ISO 10993-5 (Cytotoxicity)", "ISO 10993-18 (Chemical Characterization)", "ASTM F136 (Ti-6Al-4V ELI)"],
        "device_name": device_name,
        "verdict": "PASS_MATERIALS_QUALIFIED" if passed else "BLOCKED_MATERIALS_FAILURE",
        "passed": passed,
        "violations": violations,
        "biocompatibility_gate": {"passed": biocompat_ok, "canister_material": can},
        "electrochemistry_cic_gate": {
            "passed": cic_ok,
            "electrode_coating": coat,
            "required_charge_density_mc_cm2": required_charge_density_mc_cm2,
            "reversible_cic_limit_mc_cm2": cic_limit,
            "cic_headroom_pct": round(100.0 * (cic_limit - required_charge_density_mc_cm2) / max(cic_limit, 1e-6), 1),
        },
        "mechanics_stiffness_gate": {
            "passed": stiffness_ok,
            "substrate_material": sub,
            "modulus_gpa": _SUBSTRATE_MODULUS_GPA.get(sub, 2.5),
            "thickness_um": substrate_thickness_um,
            "bending_stiffness_n_m": float(f"{bending_stiffness_n_m:.3e}"),
            "max_flexible_stiffness_n_m": 1.0e-6,
        },
        "hermetic_barrier_gate": {
            "passed": wvtr_ok,
            "wvtr_g_m2_day": wvtr_g_m2_day,
            "max_wvtr_g_m2_day": 1.0e-4,
        },
        "truth_in_evidence": (
            "In-silico materials mechanics, reversible CIC, and ISO 10993 qualification screening. "
            "Does NOT replace physical ISO 10993 extractables/leachables, cyclic voltammetry, or WVTR chamber testing."
        ),
    }
    payload["materials_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
