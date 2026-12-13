"""Closed-Loop Real-Time BCI Cursor Kinematics & Fitts's Law Simulator (Package #120, MCP #128).

Simulates a closed-loop neural velocity decoder acquiring 2D targets under configurable
neural SNR (dB), cross-day electrode drift, edge inference latency (ms), and PCCP
abstention gating. Outputs Fitts's Law throughput (bps), acquisition accuracy, mean
time-to-target, and a sample 2D cursor trajectory for visualization.
Zero third-party dependencies.
"""
from __future__ import annotations

import math
import random
from typing import Any, Dict, List


def run_closed_loop_cursor_sim(
    neural_snr_db: float = 14.5,
    cross_day_drift_pct: float = 12.0,
    edge_latency_ms: float = 28.0,
    pccp_abstention_enabled: bool = True,
    target_trials: int = 24,
    seed: int = 2026,
) -> Dict[str, Any]:
    """Run a closed-loop 2D BCI cursor Fitts's Law benchmark simulation."""
    rng = random.Random(int(seed))
    n = max(8, min(100, int(target_trials)))
    dt_s = 0.05  # 20 Hz control loop
    target_radius = 0.14
    index_of_difficulty = math.log2((1.0 + target_radius) / target_radius)  # ~3.02 bits

    # Effective velocity noise driven by SNR, drift, and latency
    noise_sigma = max(0.03, (22.0 - float(neural_snr_db)) * 0.018 + (float(cross_day_drift_pct) * 0.004) + (float(edge_latency_ms) * 0.0012))
    drift_bias_x = (float(cross_day_drift_pct) / 100.0) * (0.18 if pccp_abstention_enabled else 0.45)

    hits = 0
    abstentions = 0
    acquire_times_s: List[float] = []
    sample_trajectory: List[List[float]] = []

    for t_idx in range(n):
        angle = (2.0 * math.pi * t_idx) / n
        tx, ty = math.cos(angle) * 0.85, math.sin(angle) * 0.85
        cx, cy = 0.0, 0.0
        traj: List[List[float]] = [[0.0, 0.0]]
        acquired = False

        if pccp_abstention_enabled and (float(neural_snr_db) < 6.0 or float(cross_day_drift_pct) > 45.0):
            abstentions += 1
            continue

        for step in range(1, 61):  # max 3.0 s per trial
            dx, dy = tx - cx, ty - cy
            dist = math.hypot(dx, dy)
            if dist <= target_radius:
                hits += 1
                acquire_times_s.append(step * dt_s)
                acquired = True
                break
            vx = (dx / max(dist, 1e-6)) * 1.15 + drift_bias_x + rng.gauss(0.0, noise_sigma)
            vy = (dy / max(dist, 1e-6)) * 1.15 + rng.gauss(0.0, noise_sigma)
            cx += vx * dt_s
            cy += vy * dt_s
            if t_idx == 0:
                traj.append([round(cx, 3), round(cy, 3)])
        if t_idx == 0:
            sample_trajectory = traj

    success_pct = round((hits / n) * 100.0, 1)
    mean_time_s = round(sum(acquire_times_s) / len(acquire_times_s), 3) if acquire_times_s else 3.0
    fitts_bps = round((index_of_difficulty / max(mean_time_s, 0.1)) * (hits / n), 2)
    passed = success_pct >= 80.0 and fitts_bps >= 1.8 and float(edge_latency_ms) <= 60.0

    return {
        "schema": "neuroforge.closed_loop_cursor_sim.v2",
        "inputs": {
            "neural_snr_db": float(neural_snr_db),
            "cross_day_drift_pct": float(cross_day_drift_pct),
            "edge_latency_ms": float(edge_latency_ms),
            "pccp_abstention_enabled": pccp_abstention_enabled,
            "target_trials": n,
        },
        "metrics": {
            "fitts_throughput_bps": fitts_bps,
            "target_acquisition_pct": success_pct,
            "mean_acquire_time_ms": round(mean_time_s * 1000.0, 1),
            "safe_abstentions": abstentions,
            "index_of_difficulty_bits": round(index_of_difficulty, 2),
        },
        "sample_trajectory_xy": sample_trajectory[:40],
        "passed": passed,
        "verdict": "CLOSED_LOOP_DECODER_FLUENT_PASS" if passed else "CLOSED_LOOP_DECODER_DEGRADED_BLOCK",
    }
