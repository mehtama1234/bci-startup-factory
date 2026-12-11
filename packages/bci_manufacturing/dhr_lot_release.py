"""Cleanroom Manufacturing, Sterilization & 21 CFR 820.184 DHR Lot Release Gate for BCI Devices.

Enforces fail-closed medical-device manufacturing & sterility boundaries:
  1. Sterilization Method Compatibility (EO, VHP, GAMMA, AUTOCLAVE) — blocks
     GAMMA on active CMOS implants (gate-oxide / flash corruption) and AUTOCLAVE
     on polyimide/parylene thin-film or lithium-battery implants.
  2. ISO 11135 / ISO 11137 Sterility Assurance Level (SAL <= 1e-6).
  3. ISO 10993-7 Ethylene Oxide Residuals (EO <= 4.0 mg/device, ECH <= 9.0 mg/device).
  4. USP <85> / FDA Pyrogen Guidance Bacterial Endotoxin Limit:
       - CSF-contacting neural implants: <= 2.15 EU/device (strict neuro limit)
       - Non-CSF / blood-contacting or wearable: <= 20.0 EU/device
  5. ISO 14644-1 Cleanroom Particle Compliance (ISO Class 5 <= 3,520 / m^3 >= 0.5 um).
  6. 21 CFR 820.184 Device History Record (DHR) Lot Release Certificate.

TRUTH-IN-EVIDENCE: Deterministic in-silico QMS/DHR verification model; does NOT
replace certified cleanroom particle counters, USP <85> LAL wet-lab assays,
or ISO 13485 Quality Assurance sign-off.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

_ISO_14644_LIMITS_0_5UM: Dict[int, int] = {
    5: 3520,
    6: 35200,
    7: 352000,
    8: 3520000,
}

_CSF_MODALITIES = {"intracortical", "ecog", "biohybrid"}
_ACTIVE_CMOS_MODALITIES = {"intracortical", "ecog", "retinal", "biohybrid"}


def verify_cleanroom_dhr_release(
    device_name: str = "SpikeLink-1024",
    lot_id: str = "LOT-2026-Q4-001",
    modality: str = "intracortical",
    csf_contacting: bool | None = None,
    sterilization_method: str = "EO",
    sal_exponent: int = -6,
    eo_residual_mg_per_device: float = 0.85,
    ech_residual_mg_per_device: float = 1.40,
    endotoxin_eu_per_device: float = 0.45,
    cleanroom_iso_class: int = 5,
    particles_0_5um_per_m3: int = 1280,
    lot_units_built: int = 24,
    lot_units_passed_qc: int = 22,
    hil_bench_passed: bool = True,
) -> Dict[str, Any]:
    """Evaluate cleanroom, sterilization, CSF endotoxin, and 21 CFR 820.184 DHR lot release."""
    mod_key = modality.strip().lower()
    method = sterilization_method.strip().upper()
    is_csf = (mod_key in _CSF_MODALITIES) if csf_contacting is None else bool(csf_contacting)
    is_active_implant = mod_key in _ACTIVE_CMOS_MODALITIES

    violations: List[str] = []

    # 1. Sterilization compatibility gate
    steril_compat_ok = True
    if is_active_implant and method == "GAMMA":
        steril_compat_ok = False
        violations.append(
            "STERILIZATION_CMOS_DAMAGE: GAMMA irradiation (>15 kGy) damages unshielded active CMOS AFE and flash memory in implantable BCIs. Use EO or VHP."
        )
    if is_active_implant and method == "AUTOCLAVE":
        steril_compat_ok = False
        violations.append(
            "STERILIZATION_THERMAL_DELAMINATION: Steam AUTOCLAVE (121 C) delaminates thin-film polyimide/parylene-C arrays and degrades implant batteries. Use EO or VHP."
        )
    if method not in {"EO", "VHP", "GAMMA", "AUTOCLAVE", "NONE_NON_STERILE"}:
        steril_compat_ok = False
        violations.append(f"STERILIZATION_UNKNOWN_METHOD: Unsupported sterilization method '{method}'.")

    # 2. Sterility Assurance Level (SAL <= 10^-6 for implants)
    sal_ok = True
    if is_active_implant or is_csf:
        if sal_exponent > -6:
            sal_ok = False
            violations.append(
                f"ISO_11135_SAL_INSUFFICIENT: SAL 10^{sal_exponent} does not meet required <= 10^-6 for implantable devices."
            )

    # 3. ISO 10993-7 EO/ECH residuals (when EO is used)
    residuals_ok = True
    if method == "EO":
        if eo_residual_mg_per_device > 4.0:
            residuals_ok = False
            violations.append(
                f"ISO_10993_7_EO_RESIDUAL_EXCEEDED: {eo_residual_mg_per_device:.2f} mg/device > 4.0 mg/device permanent-implant limit."
            )
        if ech_residual_mg_per_device > 9.0:
            residuals_ok = False
            violations.append(
                f"ISO_10993_7_ECH_RESIDUAL_EXCEEDED: {ech_residual_mg_per_device:.2f} mg/device > 9.0 mg/device limit."
            )

    # 4. USP <85> / FDA Bacterial Endotoxin (LAL) gate — STRICT 2.15 EU/device for CSF-contacting!
    endotoxin_limit_eu = 2.15 if is_csf else 20.0
    endotoxin_ok = endotoxin_eu_per_device <= endotoxin_limit_eu
    if not endotoxin_ok:
        violations.append(
            f"USP_85_ENDOTOXIN_LIMIT_EXCEEDED: {endotoxin_eu_per_device:.2f} EU/device > "
            f"{endotoxin_limit_eu:.2f} EU/device ({'CSF-contacting neural implant' if is_csf else 'non-CSF device'} limit)."
        )

    # 5. ISO 14644-1 Cleanroom particle compliance
    max_particles = _ISO_14644_LIMITS_0_5UM.get(cleanroom_iso_class, 3520)
    cleanroom_ok = particles_0_5um_per_m3 <= max_particles
    if not cleanroom_ok:
        violations.append(
            f"ISO_14644_CLEANROOM_EXCURSION: {particles_0_5um_per_m3} particles/m^3 (>=0.5 um) > "
            f"ISO Class {cleanroom_iso_class} limit ({max_particles}/m^3)."
        )

    # 6. HIL Benchtop prerequisite & Lot Yield
    if not hil_bench_passed:
        violations.append("HIL_PREREQUISITE_FAILED: Cannot release 21 CFR 820.184 DHR lot when HIL benchtop gate failed.")

    yield_pct = round(100.0 * max(lot_units_passed_qc, 0) / max(lot_units_built, 1), 2)
    yield_ok = yield_pct >= 75.0
    if not yield_ok:
        violations.append(f"MANUFACTURING_LOW_LOT_YIELD: {yield_pct:.1f}% < 75.0% minimum release yield (trigger CAPA).")

    released = len(violations) == 0
    udi_di = f"(01)00890123{abs(hash(f'{device_name}:{mod_key}')) % 1000000:06d}"

    payload: Dict[str, Any] = {
        "schema": "neuroforge-dhr-lot-release.v1",
        "regulation": "21 CFR 820.184 (Device History Record) + ISO 13485",
        "device_name": device_name,
        "lot_id": lot_id,
        "udi_di": udi_di,
        "modality": mod_key,
        "csf_contacting": is_csf,
        "verdict": "RELEASED_FOR_GLP_OR_IDE" if released else "QUARANTINED_HOLD_CAPA",
        "released": released,
        "violations": violations,
        "sterilization_gate": {
            "passed": steril_compat_ok and sal_ok and residuals_ok,
            "method": method,
            "sal": f"10^{sal_exponent}",
            "eo_residual_mg_per_device": eo_residual_mg_per_device,
            "eo_limit_mg_per_device": 4.0,
            "ech_residual_mg_per_device": ech_residual_mg_per_device,
            "ech_limit_mg_per_device": 9.0,
        },
        "endotoxin_pyrogen_gate": {
            "passed": endotoxin_ok,
            "standard": "USP <85> / FDA CSF-Contacting Pyrogen Guidance",
            "csf_contacting": is_csf,
            "measured_eu_per_device": endotoxin_eu_per_device,
            "limit_eu_per_device": endotoxin_limit_eu,
        },
        "cleanroom_iso_14644_gate": {
            "passed": cleanroom_ok,
            "iso_class": cleanroom_iso_class,
            "measured_particles_0_5um_per_m3": particles_0_5um_per_m3,
            "limit_particles_0_5um_per_m3": max_particles,
        },
        "lot_yield": {
            "units_built": lot_units_built,
            "units_passed_qc": lot_units_passed_qc,
            "yield_pct": yield_pct,
            "yield_passed": yield_ok,
            "hil_bench_passed": hil_bench_passed,
        },
        "truth_in_evidence": (
            "In-silico 21 CFR 820.184 DHR and sterility/pyrogen compliance verification. "
            "Does NOT replace certified EO sterilization biological indicators, USP <85> LAL wet-lab "
            "assays, ISO 14644-1 cleanroom certification, or QA Director release signature."
        ),
    }
    payload["dhr_release_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
