"""Unit-Economics & Operational SLO Metering Tracker (ws_08 pattern)."""
from __future__ import annotations

import threading
from typing import Any, Dict


class MeteringTracker:
    """Tracks per-tenant operational counters, latency, and unit-cost envelopes."""

    def __init__(self, unit_cost_usd: float = 0.004) -> None:
        self._lock = threading.Lock()
        self._unit_cost_usd = float(unit_cost_usd)
        self._counters: Dict[str, int] = {
            "requests_total": 0,
            "automated_decisions": 0,
            "escalations_total": 0,
            "halts_total": 0,
        }
        self._latencies_ms: list[float] = []

    def inc(self, key: str, amount: int = 1) -> None:
        with self._lock:
            self._counters[key] = self._counters.get(key, 0) + amount

    def observe_latency(self, ms: float) -> None:
        with self._lock:
            self._latencies_ms.append(float(ms))
            if len(self._latencies_ms) > 500:
                self._latencies_ms = self._latencies_ms[-500:]

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            c = dict(self._counters)
            lats = sorted(self._latencies_ms)
        p50 = round(lats[len(lats) // 2], 2) if lats else 0.0
        p95 = round(lats[int(len(lats) * 0.95)], 2) if lats else 0.0
        reqs = c.get("requests_total", 0)
        return {
            "counters": c,
            "latency_p50_ms": p50,
            "latency_p95_ms": p95,
            "unit_cost_usd": self._unit_cost_usd,
            "estimated_total_cost_usd": round(reqs * self._unit_cost_usd, 4),
        }
