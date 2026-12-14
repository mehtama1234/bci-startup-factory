"""NeuroForge Holdings — Concurrent 41-Service Load & Latency Benchmarker (Zero Dependencies).

Measures concurrent throughput (req/s), p50/p95/p99 latency (ms), and error rate across
Fleet Hub + all 40 standalone SaaS startups mounted on unified_fleet_server.py.

Usage:
  python cli/bci_fleet_load_bench.py --base-url http://127.0.0.1:8380 --workers 8 --rounds 2
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import http.client
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple
from urllib.parse import urlparse

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from products.fleet_hub_catalog import FLEET_SERVICES  # noqa: E402


def _probe_one(host: str, port: int, scheme: str, path: str) -> Tuple[bool, float]:
    t0 = time.perf_counter()
    conn_cls = http.client.HTTPSConnection if scheme == "https" else http.client.HTTPConnection
    conn = conn_cls(host, port, timeout=15)
    try:
        conn.request("GET", path)
        resp = conn.getresponse()
        resp.read()
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return resp.status == 200, dt_ms
    except Exception:
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return False, dt_ms
    finally:
        conn.close()


def _percentile(sorted_vals: List[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
    return round(sorted_vals[idx], 2)


def run_fleet_load_benchmark(
    base_url: str = "http://127.0.0.1:8380",
    workers: int = 8,
    rounds: int = 2,
) -> Dict[str, Any]:
    parsed = urlparse(base_url.rstrip("/"))
    scheme = parsed.scheme or "http"
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if scheme == "https" else 80)

    paths: List[str] = []
    for _ in range(max(1, int(rounds))):
        paths.append("/healthz")
        for svc in FLEET_SERVICES:
            slug = svc["slug"]
            paths.append("/api/healthz" if slug == "fleet-hub" else f"/p/{slug}/api/healthz")

    t_start = time.perf_counter()
    latencies: List[float] = []
    ok_count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, int(workers))) as ex:
        futs = [ex.submit(_probe_one, host, port, scheme, p) for p in paths]
        for f in concurrent.futures.as_completed(futs):
            ok, ms = f.result()
            latencies.append(ms)
            if ok:
                ok_count += 1
    total_s = max(1e-4, time.perf_counter() - t_start)

    latencies.sort()
    total = len(paths)
    errors = total - ok_count
    err_pct = round((errors / max(1, total)) * 100.0, 2)
    p95 = _percentile(latencies, 95.0)
    passed = errors == 0 and p95 < 1000.0

    payload: Dict[str, Any] = {
        "schema": "neuroforge.fleet_load_benchmark.v1",
        "base_url": base_url,
        "workers": int(workers),
        "rounds": int(rounds),
        "total_requests": total,
        "succeeded": ok_count,
        "errors": errors,
        "error_rate_pct": err_pct,
        "elapsed_seconds": round(total_s, 3),
        "throughput_req_per_sec": round(total / total_s, 1),
        "latency_ms": {
            "p50": _percentile(latencies, 50.0),
            "p95": p95,
            "p99": _percentile(latencies, 99.0),
            "max": round(latencies[-1], 2) if latencies else 0.0,
        },
        "passed": passed,
        "verdict": "FLEET_LOAD_SLA_PASS" if passed else "FLEET_LOAD_SLA_BREACH",
    }
    payload["benchmark_sha256"] = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    return payload


def main() -> int:
    ap = argparse.ArgumentParser(description="NeuroForge Holdings 41-Service Concurrent Load Benchmarker")
    ap.add_argument("--base-url", default="http://127.0.0.1:8380")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--rounds", type=int, default=2)
    args = ap.parse_args()
    res = run_fleet_load_benchmark(args.base_url, args.workers, args.rounds)
    print(json.dumps(res, indent=2))
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
