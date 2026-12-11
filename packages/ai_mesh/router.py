"""EWMA latency-aware multi-model router, circuit breaker, TTFT/ITL profiler, and KV/roofline estimator.

Extracted and adapted to Python 3 stdlib from:
- inferlens-bench/src/inferlens_bench/router.py
- inferlens-bench/src/inferlens_bench/profiler.py
- inferlens-bench/src/inferlens_bench/kv_model.py
"""

from __future__ import annotations

import asyncio
import enum
import json
import math
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable, Sequence
from dataclasses import asdict, dataclass, field
from typing import Any, Literal


class CircuitState(str, enum.Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class Priority(int, enum.Enum):
    HIGH = 0
    NORMAL = 1
    LOW = 2


class NoHealthyBackendError(RuntimeError):
    """Raised when all candidate backends are unavailable, rate-limited, or failed."""


class RetryableUpstreamError(RuntimeError):
    """Internal exception for retryable HTTP 408/429/5xx/timeout errors."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass
class BackendConfig:
    name: str
    base_url: str
    model: str
    api_key: str = ""
    tier: str = "balanced"  # fast | balanced | quality
    input_cost_per_1m: float = 0.20
    output_cost_per_1m: float = 0.60
    rate_limit_rps: float = 50.0
    rate_limit_burst: float = 50.0
    timeout_s: float = 30.0
    circuit_failure_threshold: int = 3
    circuit_recovery_timeout_s: float = 15.0
    circuit_half_open_max_calls: int = 1
    ewma_alpha: float = 0.30
    initial_latency_ms: float = 50.0

    @property
    def blended_cost_per_1m(self) -> float:
        """Standard 3:1 input:output blended token cost proxy."""
        return 0.75 * self.input_cost_per_1m + 0.25 * self.output_cost_per_1m


class CircuitBreaker:
    """Per-backend 3-state circuit breaker (closed -> open -> half-open -> closed)."""

    def __init__(
        self,
        failure_threshold: int = 3,
        recovery_timeout_s: float = 15.0,
        half_open_max_calls: int = 1,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.failure_threshold = max(1, failure_threshold)
        self.recovery_timeout_s = max(0.01, recovery_timeout_s)
        self.half_open_max_calls = max(1, half_open_max_calls)
        self._clock = clock
        self._state: CircuitState = CircuitState.CLOSED
        self._failure_count: int = 0
        self._opened_at: float | None = None
        self._half_open_inflight: int = 0

    @property
    def state(self) -> CircuitState:
        if (
            self._state == CircuitState.OPEN
            and self._opened_at is not None
            and (self._clock() - self._opened_at) >= self.recovery_timeout_s
        ):
            self._state = CircuitState.HALF_OPEN
            self._half_open_inflight = 0
        return self._state

    def allow_request(self) -> bool:
        st = self.state
        if st == CircuitState.CLOSED:
            return True
        if st == CircuitState.OPEN:
            return False
        if self._half_open_inflight < self.half_open_max_calls:
            self._half_open_inflight += 1
            return True
        return False

    def record_success(self) -> None:
        self._failure_count = 0
        self._opened_at = None
        self._half_open_inflight = 0
        self._state = CircuitState.CLOSED

    def record_failure(self) -> None:
        st = self.state
        if st == CircuitState.HALF_OPEN:
            self._state = CircuitState.OPEN
            self._opened_at = self._clock()
            self._half_open_inflight = 0
            return

        self._failure_count += 1
        if self._failure_count >= self.failure_threshold:
            self._state = CircuitState.OPEN
            self._opened_at = self._clock()
            self._half_open_inflight = 0

    def snapshot(self) -> dict[str, Any]:
        return {
            "state": self.state.value,
            "failure_count": self._failure_count,
            "failure_threshold": self.failure_threshold,
            "recovery_timeout_s": self.recovery_timeout_s,
        }


class TokenBucket:
    """Monotonic token-bucket rate limiter."""

    def __init__(
        self,
        rate_rps: float,
        capacity: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.rate_rps = max(0.001, rate_rps)
        self.capacity = max(1.0, capacity)
        self._clock = clock
        self._tokens = self.capacity
        self._last_refill = self._clock()

    def _refill(self) -> None:
        now = self._clock()
        elapsed = max(0.0, now - self._last_refill)
        if elapsed > 0:
            self._tokens = min(self.capacity, self._tokens + elapsed * self.rate_rps)
            self._last_refill = now

    def try_acquire(self, tokens: float = 1.0) -> bool:
        self._refill()
        if self._tokens >= tokens:
            self._tokens -= tokens
            return True
        return False

    @property
    def available_tokens(self) -> float:
        self._refill()
        return self._tokens


class PriorityAdmissionQueue:
    """Priority-ordered concurrency gate (HIGH admitted before NORMAL before LOW)."""

    def __init__(self, max_concurrent: int = 64) -> None:
        self.max_concurrent = max(1, max_concurrent)
        self._active = 0
        self._seq = 0
        self._waiters: list[tuple[int, int, asyncio.Future[None]]] = []
        self._lock = asyncio.Lock()

    async def acquire(self, priority: Priority = Priority.NORMAL) -> None:
        fut: asyncio.Future[None] | None = None
        async with self._lock:
            if self._active < self.max_concurrent:
                self._active += 1
                return
            loop = asyncio.get_running_loop()
            fut = loop.create_future()
            self._seq += 1
            self._waiters.append((int(priority), self._seq, fut))
            self._waiters.sort(key=lambda item: (item[0], item[1]))
        await fut

    async def release(self) -> None:
        async with self._lock:
            while self._waiters:
                _, _, fut = self._waiters.pop(0)
                if not fut.done():
                    fut.set_result(None)
                    return
            self._active = max(0, self._active - 1)

    @property
    def active_count(self) -> int:
        return self._active

    @property
    def queued_count(self) -> int:
        return len(self._waiters)


@dataclass
class BackendRuntime:
    config: BackendConfig
    breaker: CircuitBreaker
    limiter: TokenBucket
    ewma_latency_ms: float
    in_flight: int = 0
    total_requests: int = 0
    total_successes: int = 0
    total_failures: int = 0
    total_rate_limited: int = 0
    total_failovers_from: int = 0
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    last_error: str | None = None
    last_status_code: int | None = None
    _ewma_initialized: bool = field(default=False, repr=False)

    def observe_latency(self, latency_ms: float) -> None:
        if not self._ewma_initialized:
            self.ewma_latency_ms = latency_ms
            self._ewma_initialized = True
        else:
            alpha = self.config.ewma_alpha
            self.ewma_latency_ms = alpha * latency_ms + (1.0 - alpha) * self.ewma_latency_ms

    def score(self, cost_weight: float = 25.0, inflight_penalty: float = 0.20) -> float:
        load_factor = 1.0 + inflight_penalty * self.in_flight
        return self.ewma_latency_ms * load_factor + cost_weight * self.config.blended_cost_per_1m

    def snapshot(self) -> dict[str, Any]:
        return {
            "name": self.config.name,
            "base_url": self.config.base_url,
            "model": self.config.model,
            "tier": self.config.tier,
            "input_cost_per_1m": self.config.input_cost_per_1m,
            "output_cost_per_1m": self.config.output_cost_per_1m,
            "blended_cost_per_1m": round(self.config.blended_cost_per_1m, 4),
            "ewma_latency_ms": round(self.ewma_latency_ms, 2),
            "in_flight": self.in_flight,
            "circuit": self.breaker.snapshot(),
            "rate_limit_available": round(self.limiter.available_tokens, 2),
            "total_requests": self.total_requests,
            "total_successes": self.total_successes,
            "total_failures": self.total_failures,
            "total_rate_limited": self.total_rate_limited,
            "total_failovers_from": self.total_failovers_from,
            "last_error": self.last_error,
            "last_status_code": self.last_status_code,
        }


@dataclass(frozen=True)
class TransportResponse:
    """Minimal transport response returned by synchronous/async backend executors."""

    status_code: int
    body: dict[str, Any] = field(default_factory=dict)
    latency_ms: float | None = None


TransportFn = Callable[[BackendConfig, str, dict[str, Any], dict[str, str]], TransportResponse]


def _urllib_transport(
    cfg: BackendConfig,
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str],
) -> TransportResponse:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=cfg.timeout_s) as resp:
            raw = resp.read().decode("utf-8")
            elapsed = (time.perf_counter() - t0) * 1000.0
            return TransportResponse(
                status_code=int(resp.status),
                body=json.loads(raw) if raw else {},
                latency_ms=elapsed,
            )
    except urllib.error.HTTPError as exc:
        elapsed = (time.perf_counter() - t0) * 1000.0
        raw = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        try:
            parsed = json.loads(raw) if raw else {"error": raw}
        except json.JSONDecodeError:
            parsed = {"error": raw}
        return TransportResponse(status_code=int(exc.code), body=parsed, latency_ms=elapsed)


class MultiModelRouter:
    """EWMA latency- and cost-aware multi-model router with circuit breakers and failover."""

    RETRYABLE_STATUS_CODES: frozenset[int] = frozenset({408, 429, 500, 502, 503, 504})

    def __init__(
        self,
        backends: list[BackendConfig],
        *,
        cost_weight: float = 25.0,
        inflight_penalty: float = 0.20,
        max_concurrent: int = 64,
        clock: Callable[[], float] = time.monotonic,
        transport: TransportFn | None = None,
    ) -> None:
        if not backends:
            raise ValueError("MultiModelRouter requires at least one backend")
        self._clock = clock
        self.cost_weight = cost_weight
        self.inflight_penalty = inflight_penalty
        self.admission = PriorityAdmissionQueue(max_concurrent=max_concurrent)
        self._transport = transport or _urllib_transport
        self.backends: dict[str, BackendRuntime] = {}
        for cfg in backends:
            self.backends[cfg.name] = BackendRuntime(
                config=cfg,
                breaker=CircuitBreaker(
                    failure_threshold=cfg.circuit_failure_threshold,
                    recovery_timeout_s=cfg.circuit_recovery_timeout_s,
                    half_open_max_calls=cfg.circuit_half_open_max_calls,
                    clock=clock,
                ),
                limiter=TokenBucket(
                    rate_rps=cfg.rate_limit_rps,
                    capacity=cfg.rate_limit_burst,
                    clock=clock,
                ),
                ewma_latency_ms=cfg.initial_latency_ms,
            )
        self.total_routed_requests = 0
        self.total_failovers = 0

    def rank_candidates(
        self,
        *,
        tier: str | None = None,
        max_cost_per_1m: float | None = None,
        exclude: set[str] | None = None,
    ) -> list[BackendRuntime]:
        """Return candidate backends ordered by EWMA latency + load + cost score."""
        excluded = exclude or set()
        candidates: list[BackendRuntime] = []
        for rt in self.backends.values():
            if rt.config.name in excluded:
                continue
            if tier and rt.config.tier != tier:
                continue
            if max_cost_per_1m is not None and rt.config.blended_cost_per_1m > max_cost_per_1m:
                continue
            candidates.append(rt)

        if not candidates and tier:
            candidates = [
                rt for rt in self.backends.values() if rt.config.name not in excluded
            ]

        candidates.sort(
            key=lambda rt: rt.score(
                cost_weight=self.cost_weight,
                inflight_penalty=self.inflight_penalty,
            )
        )
        return candidates

    def _build_headers(self, cfg: BackendConfig) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if cfg.api_key:
            headers["Authorization"] = f"Bearer {cfg.api_key}"
        return headers

    def _endpoint_url(self, cfg: BackendConfig) -> str:
        base = cfg.base_url.rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        if base.endswith("/v1"):
            return f"{base}/chat/completions"
        return f"{base}/v1/chat/completions"

    def route(
        self,
        payload: dict[str, Any],
        *,
        tier: str | None = None,
        max_cost_per_1m: float | None = None,
        transport: TransportFn | None = None,
    ) -> tuple[dict[str, Any], str, float]:
        """Synchronously route a request with circuit breakers, EWMA updates, and failover."""
        active_transport = transport or self._transport
        self.total_routed_requests += 1
        tried: set[str] = set()
        errors: list[str] = []

        while True:
            candidates = self.rank_candidates(
                tier=tier, max_cost_per_1m=max_cost_per_1m, exclude=tried
            )
            if not candidates:
                raise NoHealthyBackendError(
                    f"All backends exhausted. Errors: {'; '.join(errors) or 'none eligible'}"
                )

            rt = candidates[0]
            tried.add(rt.config.name)

            if not rt.breaker.allow_request():
                errors.append(f"{rt.config.name}: circuit {rt.breaker.state.value}")
                continue

            if not rt.limiter.try_acquire(1.0):
                rt.total_rate_limited += 1
                errors.append(f"{rt.config.name}: rate limited")
                continue

            req_body = dict(payload)
            req_body.setdefault("stream", False)
            req_body.setdefault("model", rt.config.model)

            rt.total_requests += 1
            rt.in_flight += 1
            t0 = time.perf_counter()
            try:
                resp = active_transport(
                    rt.config,
                    self._endpoint_url(rt.config),
                    req_body,
                    self._build_headers(rt.config),
                )
                elapsed_ms = (
                    resp.latency_ms
                    if resp.latency_ms is not None
                    else (time.perf_counter() - t0) * 1000.0
                )
                rt.last_status_code = resp.status_code

                if resp.status_code in self.RETRYABLE_STATUS_CODES:
                    rt.total_failures += 1
                    rt.total_failovers_from += 1
                    rt.last_error = f"HTTP {resp.status_code}"
                    rt.breaker.record_failure()
                    self.total_failovers += 1
                    errors.append(f"{rt.config.name}: HTTP {resp.status_code}")
                    continue

                if resp.status_code >= 400:
                    rt.total_failures += 1
                    rt.last_error = f"HTTP {resp.status_code}"
                    raise RuntimeError(f"Non-retryable upstream HTTP {resp.status_code}")

                rt.total_successes += 1
                rt.last_error = None
                rt.observe_latency(elapsed_ms)
                rt.breaker.record_success()

                usage = resp.body.get("usage") or {}
                rt.total_prompt_tokens += int(usage.get("prompt_tokens", 0))
                rt.total_completion_tokens += int(usage.get("completion_tokens", 0))
                return resp.body, rt.config.name, elapsed_ms

            except (TimeoutError, OSError, RetryableUpstreamError) as exc:
                rt.total_failures += 1
                rt.total_failovers_from += 1
                rt.last_error = str(exc)
                rt.breaker.record_failure()
                self.total_failovers += 1
                errors.append(f"{rt.config.name}: {type(exc).__name__}")
                continue
            finally:
                rt.in_flight = max(0, rt.in_flight - 1)

    async def route_async(
        self,
        payload: dict[str, Any],
        *,
        tier: str | None = None,
        max_cost_per_1m: float | None = None,
        priority: Priority = Priority.NORMAL,
        transport: TransportFn | None = None,
    ) -> tuple[dict[str, Any], str, float]:
        """Priority-admitted async wrapper over route()."""
        await self.admission.acquire(priority)
        try:
            return await asyncio.to_thread(
                self.route,
                payload,
                tier=tier,
                max_cost_per_1m=max_cost_per_1m,
                transport=transport,
            )
        finally:
            await self.admission.release()

    def get_backends_status(self) -> list[dict[str, Any]]:
        return [rt.snapshot() for rt in self.backends.values()]

    def get_metrics_snapshot(self) -> dict[str, Any]:
        return {
            "total_routed_requests": self.total_routed_requests,
            "total_failovers": self.total_failovers,
            "admission_active": self.admission.active_count,
            "admission_queued": self.admission.queued_count,
            "backends": self.get_backends_status(),
        }


# ---------------------------------------------------------------------------
# TTFT / ITL Streaming Profiler (stdlib)
# ---------------------------------------------------------------------------


@dataclass
class RequestTrace:
    ttft_ms: float | None
    e2e_ms: float
    itl_samples_ms: list[float] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    status_code: int = 0
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None and self.status_code == 200 and self.ttft_ms is not None


@dataclass
class ConcurrencyLevelSummary:
    source: str
    endpoint: str
    model: str
    concurrency: int
    requests_total: int
    requests_ok: int
    requests_failed: int
    error_rate: float
    ttft_p50_ms: float
    ttft_p95_ms: float
    ttft_p99_ms: float
    itl_p50_ms: float
    itl_p95_ms: float
    itl_p99_ms: float
    e2e_p50_ms: float
    e2e_p95_ms: float
    throughput_tok_s: float
    cost_per_1m_tokens_usd: float
    total_prompt_tokens: int
    total_output_tokens: int
    wall_time_s: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def percentile(values: Sequence[float], pct: float) -> float:
    """Linear-interpolation percentile (pct in [0, 100])."""
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    rank = (pct / 100.0) * (len(ordered) - 1)
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return float(ordered[lo])
    weight = rank - lo
    return float(ordered[lo] * (1.0 - weight) + ordered[hi] * weight)


class LatencyProfiler:
    """Measures TTFT, ITL, E2E latency, throughput, and blended cost from token streams."""

    @staticmethod
    def trace_sse_lines(
        lines: Iterable[str | bytes],
        *,
        prompt_tokens: int = 0,
        clock: Callable[[], float] = time.perf_counter,
        status_code: int = 200,
    ) -> RequestTrace:
        """Consume an SSE line stream and measure exact TTFT and per-token ITL."""
        t_start = clock()
        ttft_ms: float | None = None
        last_tok_ts: float | None = None
        itl_samples: list[float] = []
        completion_tokens = 0
        reported_completion_tokens: int | None = None
        p_tokens = prompt_tokens

        for raw in lines:
            line = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else raw
            line = line.strip()
            if not line or not line.startswith("data:"):
                continue
            data_str = line[5:].strip()
            if data_str == "[DONE]":
                break
            try:
                event = json.loads(data_str)
            except json.JSONDecodeError:
                continue

            if isinstance(event.get("usage"), dict):
                p_tokens = int(event["usage"].get("prompt_tokens", p_tokens))
                if event["usage"].get("completion_tokens"):
                    reported_completion_tokens = int(event["usage"]["completion_tokens"])

            choices = event.get("choices") or []
            if not choices:
                continue
            delta = choices[0].get("delta") or {}
            if delta.get("content"):
                now = clock()
                if ttft_ms is None:
                    ttft_ms = (now - t_start) * 1000.0
                elif last_tok_ts is not None:
                    itl_samples.append((now - last_tok_ts) * 1000.0)
                last_tok_ts = now
                completion_tokens += 1

        if reported_completion_tokens is not None:
            completion_tokens = reported_completion_tokens

        e2e_ms = (clock() - t_start) * 1000.0
        return RequestTrace(
            ttft_ms=ttft_ms,
            e2e_ms=e2e_ms,
            itl_samples_ms=itl_samples,
            prompt_tokens=p_tokens,
            completion_tokens=completion_tokens,
            status_code=status_code,
            error=None if ttft_ms is not None else "No content tokens received in SSE stream",
        )

    @staticmethod
    def summarize_traces(
        traces: Sequence[RequestTrace],
        *,
        source: str,
        endpoint: str,
        model: str,
        concurrency: int,
        wall_time_s: float,
        input_cost_per_1m: float = 0.20,
        output_cost_per_1m: float = 0.60,
    ) -> ConcurrencyLevelSummary:
        ok_traces = [t for t in traces if t.ok]
        ttfts = [t.ttft_ms for t in ok_traces if t.ttft_ms is not None]
        itls = [sample for t in ok_traces for sample in t.itl_samples_ms]
        e2es = [t.e2e_ms for t in ok_traces]

        total_prompt = sum(t.prompt_tokens for t in ok_traces)
        total_output = sum(t.completion_tokens for t in ok_traces)
        total_tokens = total_prompt + total_output

        total_cost_usd = (
            (total_prompt / 1_000_000.0) * input_cost_per_1m
            + (total_output / 1_000_000.0) * output_cost_per_1m
        )
        blended_per_1m = (
            (total_cost_usd / total_tokens * 1_000_000.0) if total_tokens > 0 else 0.0
        )
        throughput = (total_output / wall_time_s) if wall_time_s > 0 else 0.0

        total = len(traces)
        ok_count = len(ok_traces)
        failed = total - ok_count

        return ConcurrencyLevelSummary(
            source=source,
            endpoint=endpoint,
            model=model,
            concurrency=concurrency,
            requests_total=total,
            requests_ok=ok_count,
            requests_failed=failed,
            error_rate=round(failed / total, 4) if total > 0 else 0.0,
            ttft_p50_ms=round(percentile(ttfts, 50), 2),
            ttft_p95_ms=round(percentile(ttfts, 95), 2),
            ttft_p99_ms=round(percentile(ttfts, 99), 2),
            itl_p50_ms=round(percentile(itls, 50), 2),
            itl_p95_ms=round(percentile(itls, 95), 2),
            itl_p99_ms=round(percentile(itls, 99), 2),
            e2e_p50_ms=round(percentile(e2es, 50), 2),
            e2e_p95_ms=round(percentile(e2es, 95), 2),
            throughput_tok_s=round(throughput, 2),
            cost_per_1m_tokens_usd=round(blended_per_1m, 4),
            total_prompt_tokens=total_prompt,
            total_output_tokens=total_output,
            wall_time_s=round(wall_time_s, 3),
        )


summarize_traces = LatencyProfiler.summarize_traces


# ---------------------------------------------------------------------------
# Analytical KV-Cache Planner & GPU Roofline Estimator
# ---------------------------------------------------------------------------

AttentionType = Literal["mha", "gqa", "mqa", "mla"]
DType = Literal["fp16", "bf16", "fp8", "int8", "int4"]

DTYPE_BYTES: dict[str, float] = {
    "fp16": 2.0,
    "bf16": 2.0,
    "fp8": 1.0,
    "int8": 1.0,
    "int4": 0.5,
}


@dataclass(frozen=True)
class ModelSpec:
    name: str
    params_billion: float
    num_layers: int
    num_q_heads: int
    num_kv_heads: int
    head_dim: int
    attention: AttentionType = "gqa"
    kv_lora_rank: int = 512
    qk_rope_head_dim: int = 64


@dataclass(frozen=True)
class GPUSpec:
    name: str
    vram_gb: float
    hbm_bandwidth_tb_s: float
    fp16_tflops: float
    fp8_tflops: float | None = None
    gpu_count: int = 1

    @property
    def total_vram_gb(self) -> float:
        return self.vram_gb * self.gpu_count

    @property
    def total_bandwidth_tb_s(self) -> float:
        return self.hbm_bandwidth_tb_s * self.gpu_count

    def peak_tflops(self, dtype: DType) -> float:
        if dtype in ("fp8", "int8", "int4") and self.fp8_tflops is not None:
            return self.fp8_tflops * self.gpu_count
        return self.fp16_tflops * self.gpu_count


MODEL_PRESETS: dict[str, ModelSpec] = {
    "llama-3.1-70b": ModelSpec(
        name="meta-llama/Llama-3.1-70B-Instruct",
        params_billion=70.6,
        num_layers=80,
        num_q_heads=64,
        num_kv_heads=8,
        head_dim=128,
        attention="gqa",
    ),
    "llama-3.1-8b": ModelSpec(
        name="meta-llama/Llama-3.1-8B-Instruct",
        params_billion=8.03,
        num_layers=32,
        num_q_heads=32,
        num_kv_heads=8,
        head_dim=128,
        attention="gqa",
    ),
    "qwen2.5-7b": ModelSpec(
        name="Qwen/Qwen2.5-7B-Instruct",
        params_billion=7.6,
        num_layers=28,
        num_q_heads=28,
        num_kv_heads=4,
        head_dim=128,
        attention="gqa",
    ),
    "deepseek-v2-lite": ModelSpec(
        name="deepseek-ai/DeepSeek-V2-Lite-Chat",
        params_billion=15.7,
        num_layers=27,
        num_q_heads=16,
        num_kv_heads=16,
        head_dim=128,
        attention="mla",
        kv_lora_rank=512,
        qk_rope_head_dim=64,
    ),
    "llama-3.2-3b": ModelSpec(
        name="meta-llama/Llama-3.2-3B-Instruct",
        params_billion=3.21,
        num_layers=28,
        num_q_heads=24,
        num_kv_heads=8,
        head_dim=128,
        attention="gqa",
    ),
}

GPU_PRESETS: dict[str, GPUSpec] = {
    "h100-sxm": GPUSpec(
        name="NVIDIA H100 SXM5 80GB",
        vram_gb=80.0,
        hbm_bandwidth_tb_s=3.35,
        fp16_tflops=989.0,
        fp8_tflops=1979.0,
        gpu_count=1,
    ),
    "h100-sxm-2x": GPUSpec(
        name="2x NVIDIA H100 SXM5 80GB",
        vram_gb=80.0,
        hbm_bandwidth_tb_s=3.35,
        fp16_tflops=989.0,
        fp8_tflops=1979.0,
        gpu_count=2,
    ),
    "a100-80gb": GPUSpec(
        name="NVIDIA A100 SXM4 80GB",
        vram_gb=80.0,
        hbm_bandwidth_tb_s=2.039,
        fp16_tflops=312.0,
        fp8_tflops=312.0,
        gpu_count=1,
    ),
    "l4-24gb": GPUSpec(
        name="NVIDIA L4 24GB",
        vram_gb=24.0,
        hbm_bandwidth_tb_s=0.30,
        fp16_tflops=121.0,
        fp8_tflops=242.0,
        gpu_count=1,
    ),
    "cpu-local": GPUSpec(
        name="Local Workstation CPU (DDR5)",
        vram_gb=32.0,
        hbm_bandwidth_tb_s=0.08,
        fp16_tflops=4.0,
        fp8_tflops=8.0,
        gpu_count=1,
    ),
}


@dataclass(frozen=True)
class KVPlanReport:
    model_name: str
    gpu_name: str
    attention: AttentionType
    weight_dtype: DType
    kv_dtype: DType
    seq_len: int
    batch_size: int
    paged_block_size: int
    kv_bytes_per_token: float
    logical_kv_per_seq_mb: float
    allocated_blocks_per_seq: int
    allocated_tokens_per_seq: int
    allocated_kv_per_seq_mb: float
    fragmentation_waste_mb_per_seq: float
    fragmentation_pct: float
    total_kv_batch_gb: float
    model_weights_gb: float
    activation_overhead_gb: float
    usable_vram_gb: float
    kv_budget_gb: float
    max_concurrent_seqs: int
    fits_in_vram: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class RooflineReport:
    model_name: str
    gpu_name: str
    weight_dtype: DType
    kv_dtype: DType
    prompt_tokens: int
    batch_size: int
    peak_tflops: float
    hbm_bandwidth_tb_s: float
    ridge_point_flops_per_byte: float
    prefill_arithmetic_intensity: float
    prefill_regime: Literal["compute_bound", "memory_bound"]
    decode_arithmetic_intensity: float
    decode_regime: Literal["compute_bound", "memory_bound"]
    theoretical_ttft_ms: float
    theoretical_itl_ms: float
    theoretical_decode_tok_s: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def kv_bytes_per_token(model: ModelSpec, kv_dtype: DType) -> float:
    """Return exact KV-cache bytes stored per token across all layers."""
    if kv_dtype not in DTYPE_BYTES:
        raise ValueError(f"Unsupported kv_dtype: {kv_dtype}")
    b = DTYPE_BYTES[kv_dtype]

    if model.attention == "mla":
        elements_per_layer = model.kv_lora_rank + model.qk_rope_head_dim
        return float(model.num_layers * elements_per_layer * b)

    if model.attention == "mqa":
        kv_heads = 1
    elif model.attention == "mha":
        kv_heads = model.num_q_heads
    else:
        kv_heads = model.num_kv_heads

    return float(2 * model.num_layers * kv_heads * model.head_dim * b)


def compute_kv_plan(
    model: ModelSpec,
    gpu: GPUSpec,
    *,
    seq_len: int = 4096,
    batch_size: int = 16,
    weight_dtype: DType = "fp16",
    kv_dtype: DType = "fp16",
    paged_block_size: int = 16,
    gpu_memory_utilization: float = 0.90,
    activation_overhead_gb: float = 1.5,
) -> KVPlanReport:
    """Calculate exact KV-cache footprint, PagedAttention waste, and max concurrency."""
    if seq_len <= 0:
        raise ValueError("seq_len must be > 0")
    if batch_size <= 0:
        raise ValueError("batch_size must be > 0")
    if paged_block_size <= 0:
        raise ValueError("paged_block_size must be > 0")
    if not (0.1 <= gpu_memory_utilization <= 1.0):
        raise ValueError("gpu_memory_utilization must be in [0.1, 1.0]")

    bytes_per_tok = kv_bytes_per_token(model, kv_dtype)
    logical_bytes = seq_len * bytes_per_tok

    allocated_blocks = math.ceil(seq_len / paged_block_size)
    allocated_tokens = allocated_blocks * paged_block_size
    allocated_bytes = allocated_tokens * bytes_per_tok
    waste_bytes = allocated_bytes - logical_bytes
    frag_pct = (waste_bytes / allocated_bytes * 100.0) if allocated_bytes > 0 else 0.0

    mib = 1024.0**2
    gib = 1024.0**3

    logical_mb = logical_bytes / mib
    allocated_mb = allocated_bytes / mib
    waste_mb = waste_bytes / mib
    total_kv_batch_gb = (allocated_bytes * batch_size) / gib

    weight_bytes = DTYPE_BYTES[weight_dtype]
    model_weights_gb = (model.params_billion * 1e9 * weight_bytes) / gib

    usable_vram_gb = gpu.total_vram_gb * gpu_memory_utilization
    kv_budget_gb = max(0.0, usable_vram_gb - model_weights_gb - activation_overhead_gb)

    allocated_gb_per_seq = allocated_bytes / gib
    max_concurrent = int(kv_budget_gb // allocated_gb_per_seq) if allocated_gb_per_seq > 0 else 0
    fits = total_kv_batch_gb <= kv_budget_gb and kv_budget_gb > 0

    return KVPlanReport(
        model_name=model.name,
        gpu_name=gpu.name,
        attention=model.attention,
        weight_dtype=weight_dtype,
        kv_dtype=kv_dtype,
        seq_len=seq_len,
        batch_size=batch_size,
        paged_block_size=paged_block_size,
        kv_bytes_per_token=round(bytes_per_tok, 2),
        logical_kv_per_seq_mb=round(logical_mb, 3),
        allocated_blocks_per_seq=allocated_blocks,
        allocated_tokens_per_seq=allocated_tokens,
        allocated_kv_per_seq_mb=round(allocated_mb, 3),
        fragmentation_waste_mb_per_seq=round(waste_mb, 3),
        fragmentation_pct=round(frag_pct, 3),
        total_kv_batch_gb=round(total_kv_batch_gb, 3),
        model_weights_gb=round(model_weights_gb, 3),
        activation_overhead_gb=round(activation_overhead_gb, 3),
        usable_vram_gb=round(usable_vram_gb, 3),
        kv_budget_gb=round(kv_budget_gb, 3),
        max_concurrent_seqs=max_concurrent,
        fits_in_vram=fits,
    )


def compute_roofline(
    model: ModelSpec,
    gpu: GPUSpec,
    *,
    prompt_tokens: int = 1024,
    kv_context_tokens: int | None = None,
    batch_size: int = 1,
    weight_dtype: DType = "fp16",
    kv_dtype: DType = "fp16",
) -> RooflineReport:
    """Compute hardware roofline ceilings (ridge point, TTFT floor, ITL floor)."""
    if prompt_tokens <= 0 or batch_size <= 0:
        raise ValueError("prompt_tokens and batch_size must be > 0")

    peak_tflops = gpu.peak_tflops(weight_dtype)
    bw_tb_s = gpu.total_bandwidth_tb_s
    ridge_point = peak_tflops / bw_tb_s

    params = model.params_billion * 1e9
    weight_bytes_total = params * DTYPE_BYTES[weight_dtype]
    context_len = kv_context_tokens if kv_context_tokens is not None else prompt_tokens
    kv_bytes_read = kv_bytes_per_token(model, kv_dtype) * context_len * batch_size

    prefill_flops = 2.0 * params * prompt_tokens * batch_size
    prefill_bytes = weight_bytes_total + kv_bytes_read
    prefill_ai = prefill_flops / prefill_bytes
    prefill_regime: Literal["compute_bound", "memory_bound"] = (
        "compute_bound" if prefill_ai >= ridge_point else "memory_bound"
    )
    prefill_compute_s = prefill_flops / (peak_tflops * 1e12)
    prefill_mem_s = prefill_bytes / (bw_tb_s * 1e12)
    theoretical_ttft_ms = max(prefill_compute_s, prefill_mem_s) * 1000.0

    decode_flops = 2.0 * params * batch_size
    decode_bytes = weight_bytes_total + kv_bytes_read
    decode_ai = decode_flops / decode_bytes
    decode_regime: Literal["compute_bound", "memory_bound"] = (
        "compute_bound" if decode_ai >= ridge_point else "memory_bound"
    )
    decode_compute_s = decode_flops / (peak_tflops * 1e12)
    decode_mem_s = decode_bytes / (bw_tb_s * 1e12)
    decode_step_s = max(decode_compute_s, decode_mem_s)
    theoretical_itl_ms = decode_step_s * 1000.0
    theoretical_decode_tok_s = batch_size / decode_step_s if decode_step_s > 0 else 0.0

    return RooflineReport(
        model_name=model.name,
        gpu_name=gpu.name,
        weight_dtype=weight_dtype,
        kv_dtype=kv_dtype,
        prompt_tokens=prompt_tokens,
        batch_size=batch_size,
        peak_tflops=round(peak_tflops, 2),
        hbm_bandwidth_tb_s=round(bw_tb_s, 3),
        ridge_point_flops_per_byte=round(ridge_point, 2),
        prefill_arithmetic_intensity=round(prefill_ai, 2),
        prefill_regime=prefill_regime,
        decode_arithmetic_intensity=round(decode_ai, 2),
        decode_regime=decode_regime,
        theoretical_ttft_ms=round(theoretical_ttft_ms, 3),
        theoretical_itl_ms=round(theoretical_itl_ms, 3),
        theoretical_decode_tok_s=round(theoretical_decode_tok_s, 2),
    )
