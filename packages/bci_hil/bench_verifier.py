"""Hardware-in-the-Loop (HIL) Benchtop Verification Engine for BCI Implants & Wearables.

Evaluates four mandatory pre-GLP / pre-IDE benchtop verification gates using
closed-form physics and IEC/ISO safety limits (pure Python stdlib, zero PyPI deps):
  1. Electrochemical Impedance Spectroscopy (EIS) Randles sweep (1 Hz - 100 kHz)
  2. Accelerated Reactive Aging / Soak Test (Arrhenius Q10=2.0 -> 5-yr survival)
     + MIL-STD-883 Method 1014 Hermetic Seal Helium Fine-Leak Rate
  3. ISO/TS 10974 MRI Conditional Safety (RF tip heating <= 2.0 C, ASTM F2052 force ratio <= 1.0)
  4. IEC 60601-1 Type CF Applied Part Patient Leakage Current (<= 10 uA normal condition)

TRUTH-IN-EVIDENCE: This module provides deterministic in-silico engineering
verification and benchtop pass/fail gating; it does NOT replace physical
potentiostat measurements, certified ISO 17025 lab testing, or FDA IDE clearance.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Dict, List

_EIS_FREQS_HZ = [1.0, 10.0, 100.0, 1000.0, 10000.0, 100000.0]

# Modality-specific 1 kHz impedance pass bands (kOhm) and hermeticity requirements
_MODALITY_BENCH_SPECS: Dict[str, Dict[str, Any]] = {
    "intracortical": {
        "z_1khz_min_kohm": 10.0,
        "z_1khz_max_kohm": 1500.0,
        "implantable": True,
        "min_5yr_survival_pct": 90.0,
        "max_he_leak_atm_cc_s": 5.0e-8,
    },
    "ecog": {
        "z_1khz_min_kohm": 2.0,
        "z_1khz_max_kohm": 500.0,
        "implantable": True,
        "min_5yr_survival_pct": 92.0,
        "max_he_leak_atm_cc_s": 5.0e-8,
    },
    "retinal": {
        "z_1khz_min_kohm": 5.0,
        "z_1khz_max_kohm": 1000.0,
        "implantable": True,
        "min_5yr_survival_pct": 90.0,
        "max_he_leak_atm_cc_s": 5.0e-8,
    },
    "biohybrid": {
        "z_1khz_min_kohm": 5.0,
        "z_1khz_max_kohm": 1200.0,
        "implantable": True,
        "min_5yr_survival_pct": 85.0,
        "max_he_leak_atm_cc_s": 1.0e-7,
    },
    "tfus": {
        "z_1khz_min_kohm": 0.02,
        "z_1khz_max_kohm": 5.0,
        "implantable": False,
        "min_5yr_survival_pct": 95.0,
        "max_he_leak_atm_cc_s": 1.0e-5,
    },
    "td-fnirs": {
        "z_1khz_min_kohm": 0.02,
        "z_1khz_max_kohm": 5.0,
        "implantable": False,
        "min_5yr_survival_pct": 95.0,
        "max_he_leak_atm_cc_s": 1.0e-5,
    },
}


def _randles_impedance(freq_hz: float, rs_kohm: float, rct_kohm: float, cdl_nf: float) -> Dict[str, float]:
    """Compute complex Randles circuit impedance Z(w) = Rs + Rct / (1 + j*w*Rct*Cdl)."""
    omega = 2.0 * math.pi * max(freq_hz, 1e-6)
    rs_ohm = rs_kohm * 1000.0
    rct_ohm = rct_kohm * 1000.0
    cdl_f = max(cdl_nf, 1e-6) * 1e-9
    tau = omega * rct_ohm * cdl_f
    denom = 1.0 + tau * tau
    z_real_ohm = rs_ohm + (rct_ohm / denom)
    z_imag_ohm = -(rct_ohm * tau / denom)
    z_mag_kohm = math.hypot(z_real_ohm, z_imag_ohm) / 1000.0
    phase_deg = math.degrees(math.atan2(z_imag_ohm, z_real_ohm))
    return {
        "freq_hz": freq_hz,
        "z_mag_kohm": round(z_mag_kohm, 3),
        "z_real_kohm": round(z_real_ohm / 1000.0, 3),
        "z_imag_kohm": round(z_imag_ohm / 1000.0, 3),
        "phase_deg": round(phase_deg, 2),
    }


def run_hil_bench_verification(
    modality: str = "intracortical",
    channel_count: int = 1024,
    rs_kohm: float = 12.0,
    rct_kohm: float = 420.0,
    cdl_nf: float = 1.2,
    soak_temp_c: float = 60.0,
    soak_days: float = 371.0,
    daily_failure_rate_at_37c: float = 0.00004,
    helium_leak_rate_atm_cc_s: float = 1.2e-8,
    mri_field_tesla: float = 3.0,
    mri_rf_tip_delta_t_c: float = 1.35,
    mri_force_ratio_fm_fg: float = 0.18,
    patient_leakage_current_ua: float = 4.2,
) -> Dict[str, Any]:
    """Run fail-closed HIL benchtop verification across EIS, Arrhenius aging, MRI, and IEC 60601-1 CF."""
    mod_key = modality.strip().lower()
    spec = _MODALITY_BENCH_SPECS.get(mod_key, _MODALITY_BENCH_SPECS["intracortical"])

    violations: List[str] = []

    # 1. EIS Randles Sweep (1 Hz - 100 kHz)
    eis_sweep = [_randles_impedance(f, rs_kohm, rct_kohm, cdl_nf) for f in _EIS_FREQS_HZ]
    point_1khz = next(p for p in eis_sweep if p["freq_hz"] == 1000.0)
    z_1khz = point_1khz["z_mag_kohm"]
    eis_pass = spec["z_1khz_min_kohm"] <= z_1khz <= spec["z_1khz_max_kohm"]
    if z_1khz < spec["z_1khz_min_kohm"]:
        violations.append(
            f"EIS_SHORT_CIRCUIT: |Z(1kHz)|={z_1khz:.2f} kOhm < min {spec['z_1khz_min_kohm']} kOhm (insulation breach or shorted trace)."
        )
    elif z_1khz > spec["z_1khz_max_kohm"]:
        violations.append(
            f"EIS_OPEN_DELAMINATION: |Z(1kHz)|={z_1khz:.2f} kOhm > max {spec['z_1khz_max_kohm']} kOhm (electrode delamination or broken bond)."
        )

    # 2. Accelerated Reactive Aging (Arrhenius Q10 = 2.0) + Hermeticity
    q10 = 2.0
    accel_factor = q10 ** ((soak_temp_c - 37.0) / 10.0)
    simulated_vivo_days = soak_days * accel_factor
    simulated_vivo_years = simulated_vivo_days / 365.25
    # Exponential survival curve S(t) = exp(-lambda * t)
    survival_curve = []
    for yr in (0.5, 1.0, 2.0, 3.0, 5.0):
        surv_pct = 100.0 * math.exp(-max(daily_failure_rate_at_37c, 0.0) * (yr * 365.25))
        survival_curve.append({"year": yr, "projected_active_channels_pct": round(surv_pct, 2)})
    survival_5yr_pct = survival_curve[-1]["projected_active_channels_pct"]
    aging_pass = (simulated_vivo_years >= 5.0) and (survival_5yr_pct >= spec["min_5yr_survival_pct"])
    if simulated_vivo_years < 5.0:
        violations.append(
            f"ARRHEINUS_INSUFFICIENT_EQUIV_LIFE: {simulated_vivo_years:.2f} equiv years < 5.0 yr minimum bench soak."
        )
    if survival_5yr_pct < spec["min_5yr_survival_pct"]:
        violations.append(
            f"ARRHEINUS_LOW_5YR_SURVIVAL: {survival_5yr_pct:.2f}% active channels < {spec['min_5yr_survival_pct']}% threshold."
        )

    hermetic_pass = helium_leak_rate_atm_cc_s <= spec["max_he_leak_atm_cc_s"]
    if not hermetic_pass:
        violations.append(
            f"MIL_STD_883_HERMETIC_LEAK: {helium_leak_rate_atm_cc_s:.2e} atm*cc/s > limit {spec['max_he_leak_atm_cc_s']:.2e} atm*cc/s."
        )

    # 3. ISO/TS 10974 MRI Conditional Safety
    mri_heating_pass = mri_rf_tip_delta_t_c <= 2.0
    mri_force_pass = mri_force_ratio_fm_fg <= 1.0
    if not mri_heating_pass:
        violations.append(
            f"ISO_TS_10974_MRI_RF_HEATING: delta_T={mri_rf_tip_delta_t_c:.2f} C > 2.0 C limit at {mri_field_tesla:.1f}T."
        )
    if not mri_force_pass:
        violations.append(
            f"ASTM_F2052_MRI_TORQUE_FORCE: Fm/Fg={mri_force_ratio_fm_fg:.2f} > 1.0 limit at {mri_field_tesla:.1f}T."
        )

    # 4. IEC 60601-1 Type CF Applied Part Leakage Current (<= 10.0 uA)
    cf_leakage_pass = patient_leakage_current_ua <= 10.0
    if not cf_leakage_pass:
        violations.append(
            f"IEC_60601_1_CF_LEAKAGE: {patient_leakage_current_ua:.2f} uA > 10.0 uA Type CF applied-part limit."
        )

    passed = len(violations) == 0
    core_payload = {
        "schema": "neuroforge-hil-bench.v1",
        "modality": mod_key,
        "channel_count": channel_count,
        "verdict": "PASS_HIL_BENCH" if passed else "BLOCKED_HIL_FAILURE",
        "passed": passed,
        "violations": violations,
        "eis_gate": {
            "passed": eis_pass,
            "z_1khz_kohm": z_1khz,
            "phase_1khz_deg": point_1khz["phase_deg"],
            "pass_band_kohm": [spec["z_1khz_min_kohm"], spec["z_1khz_max_kohm"]],
            "sweep": eis_sweep,
        },
        "accelerated_aging_gate": {
            "passed": aging_pass and hermetic_pass,
            "soak_temp_c": soak_temp_c,
            "soak_days": soak_days,
            "arrhenius_q10": q10,
            "acceleration_factor": round(accel_factor, 2),
            "simulated_vivo_years": round(simulated_vivo_years, 2),
            "projected_5yr_channel_survival_pct": survival_5yr_pct,
            "min_required_5yr_survival_pct": spec["min_5yr_survival_pct"],
            "survival_curve": survival_curve,
            "helium_leak_rate_atm_cc_s": helium_leak_rate_atm_cc_s,
            "helium_leak_limit_atm_cc_s": spec["max_he_leak_atm_cc_s"],
            "hermetic_passed": hermetic_pass,
        },
        "mri_iso_ts_10974_gate": {
            "passed": mri_heating_pass and mri_force_pass,
            "field_strength_tesla": mri_field_tesla,
            "rf_tip_delta_t_c": mri_rf_tip_delta_t_c,
            "rf_tip_limit_c": 2.0,
            "force_ratio_fm_fg": mri_force_ratio_fm_fg,
            "force_ratio_limit": 1.0,
            "mri_conditional_label": (
                f"MR Conditional ({mri_field_tesla:.1f}T)" if (mri_heating_pass and mri_force_pass) else "MR UNSAFE — BLOCKED"
            ),
        },
        "iec_60601_cf_gate": {
            "passed": cf_leakage_pass,
            "patient_leakage_current_ua": patient_leakage_current_ua,
            "type_cf_limit_ua": 10.0,
        },
        "truth_in_evidence": (
            "In-silico Hardware-in-the-Loop (HIL) engineering verification using closed-form "
            "Randles EIS, Arrhenius Q10=2.0 aging, ISO/TS 10974 MRI limits, and IEC 60601-1 Type CF bounds. "
            "Does NOT substitute for physical potentiostat/soak/MRI chamber testing in an ISO 17025 lab."
        ),
    }
    digest = hashlib.sha256(json.dumps(core_payload, sort_keys=True).encode("utf-8")).hexdigest()
    core_payload["verification_sha256"] = digest
    return core_payload
