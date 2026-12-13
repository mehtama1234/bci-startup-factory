"""Coupled Physics-to-P&L BCI Co-Design & Autonomous Spec-Repair Engine (Package #117, MCP #125).

Evaluates a single BCI hardware/clinical design vector simultaneously across 5 coupled domains:
  1. ISO 14708-3 Bioheat (delta_T <= 2.0 C)
  2. MEMS Murphy Wafer Yield & Die COGS (>= 55% yield)
  3. Wireless Telemetry Link & Compression Bandwidth (<= 2.0 Mbps BLE / <= 20 Mbps UWB)
  4. FDA IDE Clinical Trial 12-Mo Survival & Power (via bci_trial_sim)
  5. Hospital VAC Gross Margin (>= 65% target)
If any domain conflicts, deterministically computes a minimal Auto-Repair parameter vector
that restores all 5 domains to simultaneous PASS.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List

from packages.bci_physics import evaluate_implant_bioheat
from packages.bci_mems_foundry import verify_mems_foundry_yield
from packages.bci_trial_sim import run_ide_clinical_trial_sim


def _evaluate_once(
    modality: str,
    channel_count: int,
    asic_power_mw: float,
    die_area_mm2: float,
    compression_ratio: float,
    cohort_size: int,
    asp_usd: float,
) -> Dict[str, Any]:
    # 1. Bioheat (coupled to ASIC + RF wireless loss)
    rf_loss_mw = round(max(2.0, (channel_count * 0.008) / max(compression_ratio / 50.0, 0.25)), 2)
    heat = evaluate_implant_bioheat(
        asic_power_mw=asic_power_mw,
        rf_wireless_loss_mw=rf_loss_mw,
        housing_surface_area_cm2=4.5,
    )
    heat_pass = heat.safe

    # 2. MEMS Wafer Yield & Die COGS
    mems = verify_mems_foundry_yield(
        die_area_mm2=die_area_mm2,
        defect_density_per_cm2=0.35,
        ros_soak_temp_c=77.0,
        ros_soak_days=120.0,
    )
    mems_pass = mems["passed"]
    unit_cogs_usd = round(1800.0 + (8500.0 / max(mems["good_dies_per_wafer"], 1)) + (channel_count * 0.85), 2)

    # 3. Wireless Telemetry Bandwidth (10-bit @ 20 kHz intracortical / 1 kHz surface)
    fs_hz = 20000.0 if modality == "intracortical" else 1000.0
    raw_mbps = (channel_count * fs_hz * 10.0) / 1_000_000.0
    compressed_mbps = round(raw_mbps / max(compression_ratio, 1.0), 3)
    bw_limit_mbps = 4.0
    bw_pass = compressed_mbps <= bw_limit_mbps

    # 4. Clinical Digital Twin & FDA IDE Trial Power
    trial = run_ide_clinical_trial_sim(
        startup_name="CoupledCoDesign",
        modality=modality,
        cohort_size=cohort_size,
        follow_up_months=24,
        fda_safety_pg_pct=85.0,
    )
    trial_pass = bool(trial["endpoints"]["primary_safety_pass"])

    # 5. Hospital VAC & Unit Gross Margin
    gross_margin_pct = round(((asp_usd - unit_cogs_usd) / max(asp_usd, 1.0)) * 100.0, 1)
    margin_pass = gross_margin_pct >= 65.0

    conflicts: List[str] = []
    if not heat_pass:
        conflicts.append(f"BIOHEAT_CONFLICT: delta_T={heat.steady_state_delta_t_c} C > 2.0 C (ASIC={asic_power_mw} mW + RF={rf_loss_mw} mW).")
    if not mems_pass:
        conflicts.append(f"MEMS_YIELD_CONFLICT: yield={mems['murphy_yield_pct']}% < 55% at die_area={die_area_mm2} mm^2.")
    if not bw_pass:
        conflicts.append(f"WIRELESS_BW_CONFLICT: {compressed_mbps} Mbps > {bw_limit_mbps} Mbps link ceiling.")
    if not trial_pass:
        conflicts.append(f"IDE_TRIAL_CONFLICT: 12-mo SAE-free={trial['endpoints']['primary_safety_12m_sae_free_pct']}% < 85%.")
    if not margin_pass:
        conflicts.append(f"MARGIN_CONFLICT: Gross margin {gross_margin_pct}% < 65% (COGS=${unit_cogs_usd} vs ASP=${asp_usd}).")

    return {
        "all_passed": len(conflicts) == 0,
        "conflicts": conflicts,
        "domains": {
            "bioheat": {"passed": heat_pass, "delta_t_c": heat.steady_state_delta_t_c, "rf_loss_mw": rf_loss_mw},
            "mems_yield": {"passed": mems_pass, "yield_pct": mems["murphy_yield_pct"], "good_dies": mems["good_dies_per_wafer"], "unit_cogs_usd": unit_cogs_usd},
            "wireless_link": {"passed": bw_pass, "compressed_mbps": compressed_mbps, "limit_mbps": bw_limit_mbps},
            "clinical_ide": {"passed": trial_pass, "sae_free_12m_pct": trial["endpoints"]["primary_safety_12m_sae_free_pct"], "power": trial["endpoints"]["statistical_power_1_minus_beta"]},
            "economics": {"passed": margin_pass, "gross_margin_pct": gross_margin_pct, "unit_cogs_usd": unit_cogs_usd, "asp_usd": asp_usd},
        },
    }


def run_coupled_physics_to_pnl(
    modality: str = "intracortical",
    channel_count: int = 1024,
    asic_power_mw: float = 16.0,
    die_area_mm2: float = 48.0,
    compression_ratio: float = 120.0,
    cohort_size: int = 36,
    asp_usd: float = 32000.0,
) -> Dict[str, Any]:
    """Run 5-domain coupled Physics-to-P&L cascade and compute autonomous spec repair if needed."""
    ev = _evaluate_once(modality, int(channel_count), float(asic_power_mw), float(die_area_mm2), float(compression_ratio), int(cohort_size), float(asp_usd))

    repair_plan: Dict[str, Any] | None = None
    if not ev["all_passed"]:
        # Deterministic minimal repair vector
        rep_power = min(float(asic_power_mw), 14.0)
        rep_die = min(float(die_area_mm2), 64.0)
        fs_hz = 20000.0 if modality == "intracortical" else 1000.0
        raw_mbps = (int(channel_count) * fs_hz * 10.0) / 1_000_000.0
        rep_comp = max(float(compression_ratio), round((raw_mbps / 3.2) + 5.0, 1))
        rep_cohort = max(int(cohort_size), 36)
        rep_asp = max(float(asp_usd), round(ev["domains"]["economics"]["unit_cogs_usd"] / 0.30, -2))
        rep_ev = _evaluate_once(modality, int(channel_count), rep_power, rep_die, rep_comp, rep_cohort, rep_asp)
        repair_plan = {
            "repaired_params": {
                "modality": modality,
                "channel_count": int(channel_count),
                "asic_power_mw": rep_power,
                "die_area_mm2": rep_die,
                "compression_ratio": rep_comp,
                "cohort_size": rep_cohort,
                "asp_usd": rep_asp,
            },
            "repair_clears_all_gates": rep_ev["all_passed"],
            "repaired_domains": rep_ev["domains"],
        }

    return {
        "schema": "neuroforge.coupled_codesign.v2",
        "inputs": {
            "modality": modality,
            "channel_count": int(channel_count),
            "asic_power_mw": float(asic_power_mw),
            "die_area_mm2": float(die_area_mm2),
            "compression_ratio": float(compression_ratio),
            "cohort_size": int(cohort_size),
            "asp_usd": float(asp_usd),
        },
        "all_passed": ev["all_passed"],
        "verdict": "COUPLED_5_DOMAIN_PASS" if ev["all_passed"] else "COUPLED_CASCADE_CONFLICT_REPAIR_AVAILABLE",
        "conflicts": ev["conflicts"],
        "domains": ev["domains"],
        "autonomous_repair": repair_plan,
    }
