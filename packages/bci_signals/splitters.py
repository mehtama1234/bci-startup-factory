"""Zero-Leakage Subject-Disjoint & Cross-Day Session Splitters + Latency Profiler."""
from __future__ import annotations

from typing import Dict, Any, List, Set


def audit_split_leakage(
    train_records: List[Dict[str, Any]],
    test_records: List[Dict[str, Any]],
    mode: str = "subject_disjoint",
) -> Dict[str, Any]:
    """Verify strict anti-leakage across subjects, sessions, or chronological timestamps."""
    train_subjects: Set[str] = {str(r["subject_id"]) for r in train_records}
    test_subjects: Set[str] = {str(r["subject_id"]) for r in test_records}
    subject_overlap = sorted(train_subjects & test_subjects)

    train_sessions: Set[str] = {f"{r['subject_id']}::{r.get('session_id', '')}" for r in train_records}
    test_sessions: Set[str] = {f"{r['subject_id']}::{r.get('session_id', '')}" for r in test_records}
    session_overlap = sorted(train_sessions & test_sessions)

    violations: List[str] = []
    if mode == "subject_disjoint" and subject_overlap:
        violations.append(f"Subject leakage detected across train/test: {subject_overlap}")
    if mode in ("subject_disjoint", "session_disjoint") and session_overlap:
        violations.append(f"Session leakage detected across train/test: {session_overlap}")
    if mode == "chronological":
        max_train_ts = max((float(r.get("timestamp", 0.0)) for r in train_records), default=0.0)
        min_test_ts = min((float(r.get("timestamp", 0.0)) for r in test_records), default=0.0)
        if train_records and test_records and min_test_ts <= max_train_ts:
            violations.append(f"Chronological leakage: min test timestamp ({min_test_ts}) <= max train timestamp ({max_train_ts}).")

    return {
        "leakage_free": len(violations) == 0,
        "mode": mode,
        "train_count": len(train_records),
        "test_count": len(test_records),
        "subject_overlap": subject_overlap,
        "session_overlap": session_overlap,
        "violations": violations,
    }


def profile_edge_latency(samples_ms: List[float], budget_p95_ms: float = 20.0) -> Dict[str, Any]:
    """Compute p50/p95/p99 real-time BCI inference latency against clinical budget."""
    if not samples_ms:
        raise ValueError("samples_ms must be non-empty")
    ordered = sorted(float(x) for x in samples_ms)
    n = len(ordered)

    def pct(p: float) -> float:
        idx = min(n - 1, max(0, int(round(p * (n - 1)))))
        return round(ordered[idx], 2)

    p50 = pct(0.50)
    p95 = pct(0.95)
    p99 = pct(0.99)
    return {
        "within_budget": p95 <= budget_p95_ms,
        "budget_p95_ms": budget_p95_ms,
        "p50_ms": p50,
        "p95_ms": p95,
        "p99_ms": p99,
        "samples": n,
    }
