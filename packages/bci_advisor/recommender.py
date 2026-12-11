"""BCI Modality Advisor & Ready-to-Launch Vision Spec Generator (zero dependencies).

Given a plain-English clinical or commercial BCI goal, deterministically recommends the
optimal hardware modality, Neural Foundation Model, FDA regulatory pathway, estimated
FIH runway, and a ready-to-launch JSON vision spec compatible with POST /bci-ops/launch.
"""
from __future__ import annotations

import re
from typing import Any, Dict

from packages.bci_economics import model_bci_unit_economics
from packages.bci_supply_chain import plan_bci_supply_chain

_RULES = [
    (
        ("ultrasound", "tfus", "lifu", "depression", "pain", "tremor", "addiction", "deep brain", "deep-brain"),
        "tfus",
        "CBraMod",
        "Class II/III (NSR/SR IDE -> De Novo)",
        "Non-invasive focused ultrasound targets deep-brain circuits (mm-scale) without craniotomy.",
        {"frequency_mhz": 0.5, "free_field_pnp_mpa": 0.85, "duty_cycle_pct": 5.0},
    ),
    (
        ("genetic", "sonogenetic", "molecule", "molecular", "gas vesicle", "biohybrid", "cell", "aav", "protein"),
        "biohybrid",
        "POYO",
        "Combination Product (CDRH + CBER / IND + IDE)",
        "Sonogenetic / biohybrid interfaces unlock cell-type-specific bidirectional read/write without metal electrodes.",
        {"dna_sequence": "ATGGCTAGCAAAGGTGAAGAACTGTTCACC", "mutation_ddg_kcal_mol": -0.6},
    ),
    (
        ("vision", "blind", "retina", "retinal", "amd", "stargardt", "sight", "eye", "phosphene"),
        "retinal",
        "POYO",
        "Class III (CE Mark / FDA HDE -> PMA)",
        "Subretinal photovoltaic microchips restore central form vision with wireless NIR projection glasses.",
        {"nir_irradiance_mw_mm2": 3.5, "duty_cycle_pct": 15.0},
    ),
    (
        ("icu", "bedside", "oxygen", "blood flow", "icp", "optical", "fnirs", "monitoring", "biomarker"),
        "td-fnirs",
        "NeuroFlow-FM",
        "Class II (FDA 510(k) / De Novo Neuromonitoring)",
        "Time-domain fNIRS delivers continuous non-invasive cerebral hemodynamics & longitudinal biomarkers.",
        {"rho_mm": 30.0, "laser_power_mw_cm2": 120.0},
    ),
    (
        ("ecog", "subdural", "surface", "thin-film", "thin film", "intraoperative", "mapping", "epilepsy"),
        "ecog",
        "CBraMod",
        "Class II/III (510(k) Intraop -> IDE Chronic)",
        "Thin-film subdural arrays capture high-gamma cortical dynamics without penetrating brain parenchyma.",
        {"film_thickness_um": 12.0, "site_pitch_um": 400.0},
    ),
    (
        ("asic", "silicon", "chip", "afe", "adc", "amplifier", "power", "cmos"),
        "cmos_afe",
        "NDT3",
        "Implantable Active Silicon Subsystem (ISO 14708-3)",
        "Custom low-noise, bioheat-bounded mixed-signal ASICs unlock 1,024+ channel wireless implants.",
        {"channels": 1024, "bias_current_ua": 1.8},
    ),
]


def recommend_bci_modality_and_vision(goal_description: str, proposed_name: str = "") -> Dict[str, Any]:
    """Recommend optimal BCI modality, economics, critical path, and launch-ready vision JSON."""
    text = goal_description.strip().lower()
    if not text:
        raise ValueError("goal_description must be non-empty")

    chosen_mod = "intracortical"
    chosen_nfm = "NDT3"
    chosen_class = "Class III (21 CFR 812 IDE / PMA)"
    rationale = "High-channel intracortical arrays provide the highest single-neuron bandwidth for speech & motor restoration."
    default_params: Dict[str, Any] = {"current_ua": 30.0, "pulse_width_us": 200.0, "material": "SIROF"}

    for keywords, mod, nfm, dev_class, why, params in _RULES:
        if any(k in text for k in keywords):
            chosen_mod, chosen_nfm, chosen_class, rationale, default_params = mod, nfm, dev_class, why, params
            break

    display_name = proposed_name.strip() or f"Neuro{chosen_mod.replace('-', '').title()} BCI"
    slug = re.sub(r"[^a-z0-9]+", "-", display_name.lower()).strip("-")[:40] or "custom-bci"

    econ = model_bci_unit_economics(chosen_mod)
    supply = plan_bci_supply_chain(display_name, chosen_mod)

    vision_spec = {
        "slug": slug,
        "name": display_name,
        "modality": chosen_mod,
        "device_class": chosen_class,
        "nfm_id": chosen_nfm,
        "indication": goal_description.strip(),
        "tagline": f"{display_name}: {rationale}",
        "moat": f"Custom {chosen_mod} modality moat powered by {chosen_nfm} + NeuroForge OS safety & PCCP governance.",
        "default_physics_params": default_params,
    }

    return {
        "goal_description": goal_description.strip(),
        "recommended_modality": chosen_mod,
        "recommended_nfm": chosen_nfm,
        "regulatory_pathway": chosen_class,
        "rationale": rationale,
        "estimated_fih_cost_m": econ["neuroforge_acceleration"]["neuroforge_cost_to_fih_m"],
        "estimated_fih_months": econ["neuroforge_acceleration"]["neuroforge_months_to_fih"],
        "pre_fih_critical_path_weeks": supply["estimated_pre_fih_critical_path_weeks"],
        "longest_pole_bottleneck": supply["longest_pole_bottleneck"],
        "ready_to_launch_vision": vision_spec,
    }
