"""365-Day Longitudinal Patient Digital Twin & Neuroplasticity Simulator (zero dependencies).

Models chronic post-deployment BCI performance across 12 months:
  - Neuroplasticity-driven motor/speech skill acquisition (e.g., WPM / bitrate)
  - Chronic glial-encapsulation impedance drift (or optical/wearable coupling wear)
  - Daily PCCP recalibration overhead (minutes/day) and battery cycle health
"""
from __future__ import annotations

import math
from typing import Any, Dict, List


def simulate_patient_digital_twin(
    modality: str = "intracortical",
    days: int = 365,
    pccp_auto_adapt: bool = True,
) -> Dict[str, Any]:
    """Simulate a 1-year longitudinal BCI patient digital twin trajectory."""
    mod = modality.strip().lower()
    total_days = max(30, min(int(days), 730))
    is_implant = mod in ("intracortical", "ecog", "retinal", "biohybrid")

    # Monthly checkpoints
    checkpoints: List[Dict[str, Any]] = []
    step = max(30, total_days // 12)
    for day in range(0, total_days + 1, step):
        # Neuroplasticity learning curve (0 -> 1)
        plasticity = 1.0 - math.exp(-day / 75.0)
        # Chronic impedance drift (stabilizes after ~90 days foreign-body encapsulation)
        imp_drift_pct = (28.0 * (1.0 - math.exp(-day / 45.0))) if is_implant else (4.0 * math.sin(day / 60.0) + 4.0)
        # Without PCCP auto-adaptation, chronic drift degrades decoding speed heavily
        drift_penalty = 0.04 if pccp_auto_adapt else (0.35 * (imp_drift_pct / 30.0))
        base_wpm = 18.0 if mod == "intracortical" else (12.0 if mod == "ecog" else 6.0)
        peak_wpm = 78.0 if mod == "intracortical" else (48.0 if mod == "ecog" else 22.0)
        wpm = round(max(4.0, (base_wpm + (peak_wpm - base_wpm) * plasticity) * (1.0 - drift_penalty)), 1)
        recal_min = round(2.5 if pccp_auto_adapt else 24.0, 1)
        battery_health_pct = round(max(70.0, 100.0 - (day / 365.0) * 4.5), 1)
        checkpoints.append(
            {
                "day": day,
                "communication_wpm": wpm,
                "impedance_drift_pct": round(imp_drift_pct, 1),
                "daily_recalibration_min": recal_min,
                "battery_health_pct": battery_health_pct,
            }
        )

    final = checkpoints[-1]
    return {
        "modality": mod,
        "evidence_tier": "in-silico 365-day longitudinal patient digital twin (neuroplasticity + chronic drift)",
        "pccp_auto_adapt_enabled": pccp_auto_adapt,
        "days_simulated": total_days,
        "day_0_wpm": checkpoints[0]["communication_wpm"],
        "final_wpm": final["communication_wpm"],
        "final_impedance_drift_pct": final["impedance_drift_pct"],
        "daily_recalibration_min": final["daily_recalibration_min"],
        "one_year_battery_health_pct": final["battery_health_pct"],
        "checkpoints": checkpoints,
    }
