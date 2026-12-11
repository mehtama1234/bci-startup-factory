"""Neural Foundation Model (NFM) Scaling Laws & Data-Efficiency Planner (zero dependencies).

Models power-law neural decoding scaling L(H) = L_inf + A * H^(-alpha) across BCI modalities,
comparing training from scratch vs. transfer fine-tuning from pre-trained NFMs (NDT3, POYO,
CBraMod, NeuroFlow-FM) on required recording hours, calibration minutes, and GPU compute cost.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List

MODALITY_SCALING_PARAMS: Dict[str, Dict[str, Any]] = {
    "intracortical": {
        "nfm_backbone": "NDT3 / POYO (2,000+ hr pretraining)",
        "metric": "Word Error Rate (%)",
        "lower_is_better": True,
        "l_inf": 2.4,
        "a_scratch": 62.0,
        "a_finetune": 14.5,
        "alpha": 0.42,
        "clinical_target": 5.0,
        "h100_hr_per_100_data_hr": 18.0,
    },
    "ecog": {
        "nfm_backbone": "CBraMod (Criss-Cross Spatial-Temporal)",
        "metric": "Word Error Rate (%)",
        "lower_is_better": True,
        "l_inf": 4.2,
        "a_scratch": 68.0,
        "a_finetune": 19.0,
        "alpha": 0.39,
        "clinical_target": 8.0,
        "h100_hr_per_100_data_hr": 12.0,
    },
    "td-fnirs": {
        "nfm_backbone": "NeuroFlow-FM v0.2 (1,955 hr MNI Corpus)",
        "metric": "Longitudinal Biomarker Error (1 - ICC)",
        "lower_is_better": True,
        "l_inf": 0.02,
        "a_scratch": 0.48,
        "a_finetune": 0.11,
        "alpha": 0.44,
        "clinical_target": 0.10,
        "h100_hr_per_100_data_hr": 8.0,
    },
    "tfus": {
        "nfm_backbone": "CBraMod + fMRI Target Engagement Encoder",
        "metric": "State Classification Error (%)",
        "lower_is_better": True,
        "l_inf": 6.5,
        "a_scratch": 52.0,
        "a_finetune": 16.0,
        "alpha": 0.37,
        "clinical_target": 12.0,
        "h100_hr_per_100_data_hr": 10.0,
    },
}


def forecast_nfm_scaling_laws(
    modality: str = "intracortical",
    available_hours: float = 100.0,
    gpu_hourly_usd: float = 3.20,
) -> Dict[str, Any]:
    """Forecast scratch vs. NFM fine-tuning scaling curves, data savings, and H100 compute cost."""
    mod = modality.strip().lower()
    p = MODALITY_SCALING_PARAMS.get(mod, MODALITY_SCALING_PARAMS["intracortical"])
    h = max(1.0, float(available_hours))

    def eval_err(hours: float, coeff: float) -> float:
        return round(p["l_inf"] + coeff * (hours ** (-p["alpha"])), 3)

    grid_hours = [10, 50, 100, 500, 2000]
    curve: List[Dict[str, Any]] = []
    for gh in grid_hours:
        curve.append(
            {
                "recording_hours": gh,
                "scratch_error": eval_err(gh, p["a_scratch"]),
                "nfm_finetune_error": eval_err(gh, p["a_finetune"]),
                "est_gpu_cost_usd": round((gh / 100.0) * p["h100_hr_per_100_data_hr"] * gpu_hourly_usd, 2),
            }
        )

    # Hours required to reach clinical target: l_inf + A * H^(-alpha) = target
    gap = max(0.01, p["clinical_target"] - p["l_inf"])
    hr_scratch = int(math.ceil((p["a_scratch"] / gap) ** (1.0 / p["alpha"])))
    hr_finetune = int(math.ceil((p["a_finetune"] / gap) ** (1.0 / p["alpha"])))
    data_reduction_x = round(hr_scratch / max(hr_finetune, 1), 1)

    return {
        "modality": mod,
        "nfm_backbone": p["nfm_backbone"],
        "evidence_tier": "in-silico power-law neural scaling forecast (calibrated to NDT3/CBraMod/NeuroFlow curves)",
        "metric": p["metric"],
        "clinical_target": p["clinical_target"],
        "at_available_hours": {
            "hours": h,
            "scratch_error": eval_err(h, p["a_scratch"]),
            "nfm_finetune_error": eval_err(h, p["a_finetune"]),
            "meets_clinical_target_with_nfm": eval_err(h, p["a_finetune"]) <= p["clinical_target"],
        },
        "hours_to_clinical_target": {
            "from_scratch_hours": hr_scratch,
            "nfm_finetune_hours": hr_finetune,
            "data_efficiency_multiplier_x": data_reduction_x,
        },
        "scaling_curve": curve,
    }
