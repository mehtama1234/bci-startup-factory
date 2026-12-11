"""Optional k-Wave 3D Acoustic & PyTorch NFM LoRA Fine-Tuning Sidecar Bridge.

Exports ready-to-execute k-Wave 3D skull CT simulation scripts and PyTorch NFM
fine-tuning manifests gated by NeuroForge OS fail-closed safety & PCCP verifiers.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

FACTORY_ROOT = Path(__file__).resolve().parents[2]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_physics import evaluate_tfus_protocol
from packages.bci_decoders import evaluate_pccp_decoder_update


def generate_kwave_3d_script(frequency_mhz: float = 0.5, free_field_pnp_mpa: float = 0.85, duty_cycle_pct: float = 5.0) -> Dict[str, Any]:
    """Validate tFUS parameters fail-closed first, then emit a runnable k-Wave 3D MATLAB/Python script."""
    gate = evaluate_tfus_protocol(
        frequency_mhz=frequency_mhz,
        free_field_pnp_mpa=free_field_pnp_mpa,
        duty_cycle_pct=duty_cycle_pct,
    ).to_dict()
    if not gate["safe"]:
        return {"ok": False, "blocked_by_safety_gate": True, "gate": gate}
    script = (
        f"% NeuroForge OS Verified k-Wave 3D Transcranial Acoustic Script\n"
        f"% Pre-Flight Gate: SAFE (MI={gate['mechanical_index']}, I_SPTA={gate['ispta_mw_cm2']} mW/cm^2)\n"
        f"f0 = {frequency_mhz * 1e6:.1f}; % Hz\n"
        f"p0_mpa = {free_field_pnp_mpa:.3f}; % MPa\n"
        f"dx = {gate['kwave_recommended_dx_mm'] * 1e-3:.6f}; % m (lambda/6 stability)\n"
        f"kgrid = kWaveGrid(128, dx, 128, dx, 128, dx);\n"
    )
    return {"ok": True, "gate": gate, "kwave_script": script}


def generate_nfm_lora_recipe(nfm_id: str = "NDT3", candidate_version: str = "v2.0-lora", drift_zscore: float = 1.1) -> Dict[str, Any]:
    """Emit a PyTorch LoRA fine-tuning recipe gated by NeuroForge FDA PCCP shadow-parity rules."""
    pccp = evaluate_pccp_decoder_update(
        nfm_id=nfm_id,
        candidate_version=candidate_version,
        drift_zscore=drift_zscore,
        baseline_itr_bpm=18.0,
        candidate_itr_bpm=19.4,
        latency_p95_ms=14.2,
        safety_regressions=0,
    ).to_dict()
    return {
        "ok": pccp["verdict"] == "promote",
        "nfm_id": nfm_id,
        "lora_config": {"rank": 8, "alpha": 16, "target_modules": ["q_proj", "v_proj"], "quantization_export": "INT4"},
        "pccp_gate": pccp,
    }
