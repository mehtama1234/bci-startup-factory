"""Head-to-Head 8-Startup BCI Venture Arena Leaderboard (MCP #76).

Ranks all 8 NeuroForge OS reference BCI startups head-to-head across 6 normalized
engineering, regulatory, hospital-adoption, and strategic-exit dimensions
(pure Python stdlib, zero PyPI deps), identifying overall and category champions.

TRUTH-IN-EVIDENCE: Illustrative in-silico portfolio ranking across reference
archetypes; not investment advice or clinical superiority claims.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

_ARENA_PROFILES: List[Dict[str, Any]] = [
    {"slug": "spikelink-os", "name": "SpikeLink OS", "modality": "intracortical", "safety": 92, "efficacy_itr": 98, "speed_to_rev": 62, "vac_roi": 88, "reg_cyber": 94, "exit_ceiling": 96},
    {"slug": "cortexfilm-studio", "name": "CortexFilm Studio", "modality": "ecog", "safety": 95, "efficacy_itr": 89, "speed_to_rev": 76, "vac_roi": 91, "reg_cyber": 93, "exit_ceiling": 88},
    {"slug": "sonofocus-os", "name": "SonoFocus OS", "modality": "tfus", "safety": 96, "efficacy_itr": 82, "speed_to_rev": 86, "vac_roi": 89, "reg_cyber": 92, "exit_ceiling": 84},
    {"slug": "optineuro-icu", "name": "OptiNeuro ICU", "modality": "td-fnirs", "safety": 99, "efficacy_itr": 79, "speed_to_rev": 93, "vac_roi": 94, "reg_cyber": 95, "exit_ceiling": 78},
    {"slug": "retinapulse-clinical", "name": "RetinaPulse Clinical", "modality": "retinal", "safety": 93, "efficacy_itr": 86, "speed_to_rev": 71, "vac_roi": 87, "reg_cyber": 92, "exit_ceiling": 89},
    {"slug": "biomerge-lab", "name": "BioMerge Lab", "modality": "biohybrid", "safety": 88, "efficacy_itr": 95, "speed_to_rev": 52, "vac_roi": 80, "reg_cyber": 90, "exit_ceiling": 99},
    {"slug": "neuroasic-forge", "name": "NeuroASIC Forge", "modality": "cmos-afe", "safety": 97, "efficacy_itr": 85, "speed_to_rev": 91, "vac_roi": 86, "reg_cyber": 94, "exit_ceiling": 76},
    {"slug": "ide-pilot-qms", "name": "IDE-Pilot QMS", "modality": "qms-saas", "safety": 100, "efficacy_itr": 80, "speed_to_rev": 98, "vac_roi": 92, "reg_cyber": 99, "exit_ceiling": 72},
]


def run_startup_arena_leaderboard(focus_weight: str = "balanced") -> Dict[str, Any]:
    """Compute weighted composite leaderboard across all 8 reference BCI startups."""
    mode = focus_weight.strip().lower()
    if mode == "fast_cashflow":
        w = {"safety": 0.15, "efficacy_itr": 0.10, "speed_to_rev": 0.35, "vac_roi": 0.20, "reg_cyber": 0.15, "exit_ceiling": 0.05}
    elif mode == "moonshot_ceiling":
        w = {"safety": 0.15, "efficacy_itr": 0.30, "speed_to_rev": 0.05, "vac_roi": 0.10, "reg_cyber": 0.10, "exit_ceiling": 0.30}
    else:
        mode = "balanced"
        w = {"safety": 0.20, "efficacy_itr": 0.20, "speed_to_rev": 0.15, "vac_roi": 0.15, "reg_cyber": 0.15, "exit_ceiling": 0.15}

    scored = []
    for p in _ARENA_PROFILES:
        comp = round(sum(p[k] * wt for k, wt in w.items()), 2)
        scored.append({**p, "composite_score": comp})
    scored.sort(key=lambda x: x["composite_score"], reverse=True)
    for idx, row in enumerate(scored, start=1):
        row["rank"] = idx

    payload: Dict[str, Any] = {
        "schema": "neuroforge-startup-arena.v1",
        "focus_weight": mode,
        "startups_ranked": len(scored),
        "overall_champion": scored[0]["name"],
        "category_champions": {
            "highest_efficacy_itr": max(scored, key=lambda x: x["efficacy_itr"])["name"],
            "fastest_time_to_revenue": max(scored, key=lambda x: x["speed_to_rev"])["name"],
            "highest_moonshot_exit": max(scored, key=lambda x: x["exit_ceiling"])["name"],
            "highest_hospital_vac_roi": max(scored, key=lambda x: x["vac_roi"])["name"],
        },
        "leaderboard": scored,
        "truth_in_evidence": (
            "In-silico composite portfolio ranking across NeuroForge OS reference BCI archetypes. "
            "Illustrative decision-support model — not investment advice or clinical superiority proof."
        ),
    }
    payload["arena_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
