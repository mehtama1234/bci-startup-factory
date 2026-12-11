"""On-Implant / Edge-ASIC Neural Foundation Model (NFM) Quantization & Power Compiler Gate.

Verifies whether a distilled & quantized Neural Foundation Model (NDT3, POYO, CBraMod,
LaBraM, NeuroFlow-FM) fits inside a target BCI edge silicon envelope (pure Python stdlib):
  1. Weight + KV/Activation SRAM Budget (MB) <= target_sram_mb
  2. Causal Streaming Inference Latency (ms) <= 20.0 ms real-time closed-loop limit
  3. Active Silicon Inference Power (mW) & coupled ISO 14708-3 delta_T <= 2.0 C
  4. Quantization Accuracy Drop vs. FP16 Teacher <= 3.0 percentage points

TRUTH-IN-EVIDENCE: Analytical silicon roofline & quantization budgeting model;
does NOT replace post-synthesis RTL power analysis, SPICE simulation, or taped-out silicon benchmarks.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

_TARGET_SILICON: Dict[str, Dict[str, float]] = {
    "IMPLANT_22NM_FDSOI": {"sram_mb": 4.0, "max_power_mw": 12.0, "gops_per_mw": 2.5, "thermal_c_per_mw": 0.08},
    "WEARABLE_NPU_5NM": {"sram_mb": 64.0, "max_power_mw": 450.0, "gops_per_mw": 4.0, "thermal_c_per_mw": 0.002},
    "BEDSIDE_ICU_GPU": {"sram_mb": 16000.0, "max_power_mw": 45000.0, "gops_per_mw": 1.2, "thermal_c_per_mw": 0.0},
}

_QUANT_SPECS: Dict[str, Dict[str, float]] = {
    "FP16": {"bytes_per_param": 2.0, "acc_drop_pct": 0.0, "speedup": 1.0},
    "INT8": {"bytes_per_param": 1.0, "acc_drop_pct": 0.6, "speedup": 1.85},
    "INT4": {"bytes_per_param": 0.5, "acc_drop_pct": 1.9, "speedup": 3.10},
    "INT2_TERNARY": {"bytes_per_param": 0.25, "acc_drop_pct": 4.8, "speedup": 4.50},
}


def compile_edge_nfm_budget(
    nfm_backbone: str = "NDT3",
    target_silicon: str = "IMPLANT_22NM_FDSOI",
    distilled_params_millions: float = 3.2,
    quantization: str = "INT4",
    frame_window_ms: float = 20.0,
    channel_count: int = 1024,
) -> Dict[str, Any]:
    """Verify distilled/quantized NFM fits target BCI silicon SRAM, latency, power, and accuracy bounds."""
    si_key = target_silicon.strip().upper()
    si = _TARGET_SILICON.get(si_key, _TARGET_SILICON["IMPLANT_22NM_FDSOI"])
    q_key = quantization.strip().upper()
    q = _QUANT_SPECS.get(q_key, _QUANT_SPECS["INT4"])

    violations: List[str] = []

    weight_sram_mb = round(distilled_params_millions * q["bytes_per_param"], 3)
    activation_sram_mb = round((channel_count * 128 * 2) / (1024.0 * 1024.0), 3)
    total_sram_mb = round(weight_sram_mb + activation_sram_mb, 3)

    # Analytical MACs per frame (~2 * params * 4 tokens) -> GOPS at 50 Hz (20ms frames)
    frames_per_sec = 1000.0 / max(frame_window_ms, 1.0)
    gops_per_frame = (2.0 * distilled_params_millions * 1e6 * 4.0) / 1e9
    effective_gops_per_sec = (gops_per_frame * frames_per_sec) / q["speedup"]

    inference_power_mw = round(effective_gops_per_sec / si["gops_per_mw"], 3)
    # Latency scales with compute vs. silicon peak GOPS
    peak_gops = si["max_power_mw"] * si["gops_per_mw"]
    inference_latency_ms = round(1000.0 * (gops_per_frame / q["speedup"]) / max(peak_gops, 0.01) + 1.8, 2)
    coupled_delta_t_c = round(inference_power_mw * si["thermal_c_per_mw"], 3)
    acc_drop_pct = q["acc_drop_pct"]

    sram_ok = total_sram_mb <= si["sram_mb"]
    latency_ok = inference_latency_ms <= 20.0
    power_ok = inference_power_mw <= si["max_power_mw"] and coupled_delta_t_c <= 2.0
    acc_ok = acc_drop_pct <= 3.0

    if not sram_ok:
        violations.append(f"EDGE_SRAM_OVERFLOW: {total_sram_mb:.2f} MB > {si['sram_mb']:.2f} MB on {si_key}.")
    if not latency_ok:
        violations.append(f"EDGE_LATENCY_EXCEEDED: {inference_latency_ms:.2f} ms > 20.0 ms causal streaming limit.")
    if not power_ok:
        violations.append(
            f"EDGE_POWER_OR_THERMAL_EXCEEDED: {inference_power_mw:.2f} mW (delta_T={coupled_delta_t_c:.2f} C) exceeds {si_key} limit ({si['max_power_mw']} mW / 2.0 C)."
        )
    if not acc_ok:
        violations.append(f"QUANTIZATION_ACCURACY_REGRESSION: {acc_drop_pct:.1f}% drop > 3.0% clinical retention limit.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-edge-nfm-compiler.v1",
        "nfm_backbone": nfm_backbone,
        "target_silicon": si_key,
        "quantization": q_key,
        "verdict": "PASS_SILICON_READY" if passed else "BLOCKED_SILICON_BUDGET_EXCEEDED",
        "passed": passed,
        "violations": violations,
        "memory_budget": {
            "passed": sram_ok,
            "weight_sram_mb": weight_sram_mb,
            "activation_sram_mb": activation_sram_mb,
            "total_sram_mb": total_sram_mb,
            "silicon_sram_limit_mb": si["sram_mb"],
        },
        "compute_and_power": {
            "passed": latency_ok and power_ok,
            "distilled_params_millions": distilled_params_millions,
            "inference_latency_ms": inference_latency_ms,
            "max_latency_ms": 20.0,
            "inference_power_mw": inference_power_mw,
            "max_power_mw": si["max_power_mw"],
            "coupled_delta_t_c": coupled_delta_t_c,
        },
        "accuracy_retention": {
            "passed": acc_ok,
            "quantization_drop_pct": acc_drop_pct,
            "max_allowed_drop_pct": 3.0,
        },
        "truth_in_evidence": (
            "Analytical edge-silicon roofline and quantization budget verification. "
            "Does NOT replace RTL synthesis, post-layout power sign-off, or physical chip characterization."
        ),
    }
    payload["compiler_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
