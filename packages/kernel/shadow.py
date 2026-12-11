"""Shadow-vs-Live Verification Diff & Canary Evaluator (ws_06 pattern)."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, List


@dataclass
class ShadowComparison:
    case_id: str
    live_decision: str
    shadow_decision: str
    live_confidence: float
    shadow_confidence: float
    live_latency_ms: float
    shadow_latency_ms: float
    diverged: bool
    safety_regression: bool

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ShadowDiffEngine:
    """Tracks shadow-mode vs live-mode decisions before promoting model/policy changes."""

    def __init__(self) -> None:
        self._records: List[ShadowComparison] = []

    def record(
        self,
        case_id: str,
        live_decision: str,
        shadow_decision: str,
        live_confidence: float,
        shadow_confidence: float,
        live_latency_ms: float,
        shadow_latency_ms: float,
        safety_regression: bool = False,
    ) -> ShadowComparison:
        comp = ShadowComparison(
            case_id=case_id,
            live_decision=live_decision,
            shadow_decision=shadow_decision,
            live_confidence=round(live_confidence, 4),
            shadow_confidence=round(shadow_confidence, 4),
            live_latency_ms=round(live_latency_ms, 2),
            shadow_latency_ms=round(shadow_latency_ms, 2),
            diverged=(live_decision != shadow_decision),
            safety_regression=bool(safety_regression),
        )
        self._records.append(comp)
        return comp

    def summary(self) -> Dict[str, Any]:
        total = len(self._records)
        if total == 0:
            return {
                "total": 0,
                "agreement_rate": 1.0,
                "divergence_count": 0,
                "safety_regressions": 0,
                "promote_ready": True,
                "records": [],
            }
        divergences = sum(1 for r in self._records if r.diverged)
        regressions = sum(1 for r in self._records if r.safety_regression)
        agreement = round((total - divergences) / total, 4)
        return {
            "total": total,
            "agreement_rate": agreement,
            "divergence_count": divergences,
            "safety_regressions": regressions,
            "promote_ready": regressions == 0 and agreement >= 0.85,
            "records": [r.to_dict() for r in self._records[-25:]],
        }
