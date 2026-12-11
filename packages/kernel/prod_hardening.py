"""Enterprise production runtime hardening primitives (Python 3 stdlib only).

Provides:
- ``SECURITY_HEADERS`` applied to all gateway HTTP responses
- ``validate_production_secrets`` fail-closed secret enforcement in production
- ``TokenBucketRateLimiter`` thread-safe per-IP token bucket rate limiter
- ``GatewayMetricsCollector`` thread-safe Prometheus text exposition collector
"""
from __future__ import annotations

import os
import threading
import time
from typing import Any, Dict, List, Mapping, Optional, Tuple

SECURITY_HEADERS: Dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "SAMEORIGIN",
    "Referrer-Policy": "no-referrer",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
}

_REQUIRED_PRODUCTION_SECRETS: Tuple[str, ...] = (
    "JWT_SECRET",
    "STRIPE_WEBHOOK_SECRET",
    "SF_LEDGER_SECRET",
)

_FORBIDDEN_DEV_DEFAULTS: Tuple[str, ...] = (
    "factory-dev",
    "whsec_factory_dev",
    "changeme",
    "secret-key",
)

_MIN_SECRET_LENGTH = 24


def validate_production_secrets(env: Optional[Mapping[str, str]] = None) -> Dict[str, Any]:
    """Validate critical runtime secrets when running in production mode.

    Checks ``SF_ENV`` or ``ENV``. When set to ``"production"`` or ``"prod"``
    (case-insensitive), enforces that ``JWT_SECRET``, ``STRIPE_WEBHOOK_SECRET``,
    and ``SF_LEDGER_SECRET`` are present, at least 24 characters long, and do
    not contain known development default substrings. Raises ``RuntimeError``
    listing every violation if any check fails.
    """
    source: Mapping[str, str] = os.environ if env is None else env
    mode = str(source.get("SF_ENV") or source.get("ENV") or "").strip().lower()
    if mode not in ("production", "prod"):
        return {"mode": "development", "enforced": False, "ok": True}

    violations: List[str] = []
    for key in _REQUIRED_PRODUCTION_SECRETS:
        raw_val = source.get(key)
        effective_key = key
        if key == "SF_LEDGER_SECRET" and (raw_val is None or not str(raw_val).strip()):
            alias_val = source.get("SF_LEDGER_HMAC_SECRET")
            if alias_val is not None and str(alias_val).strip():
                raw_val = alias_val
                effective_key = "SF_LEDGER_HMAC_SECRET"
        if raw_val is None or not str(raw_val).strip():
            violations.append(f"{key}: missing or empty")
            continue
        val = str(raw_val)
        if len(val) < _MIN_SECRET_LENGTH:
            violations.append(f"{effective_key}: length {len(val)} < {_MIN_SECRET_LENGTH}")
        low = val.lower()
        matched_defaults = [d for d in _FORBIDDEN_DEV_DEFAULTS if d in low]
        if matched_defaults:
            violations.append(
                f"{effective_key}: contains forbidden dev default ({', '.join(matched_defaults)})"
            )

    if violations:
        raise RuntimeError(
            "Production secret validation failed: " + "; ".join(violations)
        )

    return {
        "mode": "production",
        "enforced": True,
        "ok": True,
        "validated": list(_REQUIRED_PRODUCTION_SECRETS),
    }


class TokenBucketRateLimiter:
    """Thread-safe per-key (client IP) token bucket rate limiter."""

    def __init__(self, capacity: int = 300, refill_per_sec: float = 50.0) -> None:
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        if refill_per_sec <= 0:
            raise ValueError("refill_per_sec must be > 0")
        self.capacity = int(capacity)
        self.refill_per_sec = float(refill_per_sec)
        self._lock = threading.Lock()
        self._buckets: Dict[str, Tuple[float, float]] = {}

    def allow(self, client_ip: str) -> Tuple[bool, float]:
        """Consume 1 token for ``client_ip`` if available.

        Returns ``(allowed, retry_after_sec)``. When ``allowed`` is ``False``,
        ``retry_after_sec`` indicates how long until 1 full token is refilled.
        """
        key = str(client_ip or "unknown")
        now = time.monotonic()
        with self._lock:
            tokens, last_ts = self._buckets.get(key, (float(self.capacity), now))
            elapsed = max(0.0, now - last_ts)
            tokens = min(float(self.capacity), tokens + elapsed * self.refill_per_sec)
            if tokens >= 1.0:
                tokens -= 1.0
                self._buckets[key] = (tokens, now)
                return True, 0.0
            self._buckets[key] = (tokens, now)
            retry_after = (1.0 - tokens) / self.refill_per_sec
            return False, max(0.001, retry_after)


def _escape_prom_label(value: str) -> str:
    return (
        str(value)
        .replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
    )


class GatewayMetricsCollector:
    """Thread-safe Prometheus text exposition metrics collector for the gateway."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._requests: Dict[Tuple[str, str, int], int] = {}
        self._total_requests = 0
        self._total_duration_ms = 0.0
        self._rate_limited_total = 0

    def record(
        self,
        method: str,
        route_group: str,
        status_code: int,
        duration_ms: float,
    ) -> None:
        """Record a completed gateway HTTP request."""
        key = (str(method).upper(), str(route_group), int(status_code))
        dur = max(0.0, float(duration_ms))
        with self._lock:
            self._requests[key] = self._requests.get(key, 0) + 1
            self._total_requests += 1
            self._total_duration_ms += dur

    def record_rate_limited(self) -> None:
        """Increment the rate-limited request counter."""
        with self._lock:
            self._rate_limited_total += 1

    def render_prometheus(self, apps_total: int, booted_count: int) -> str:
        """Render current gateway metrics in Prometheus text exposition format (0.0.4)."""
        with self._lock:
            req_items = sorted(self._requests.items())
            total_requests = self._total_requests
            total_duration_ms = self._total_duration_ms
            rate_limited_total = self._rate_limited_total

        avg_duration_ms = (
            total_duration_ms / total_requests if total_requests > 0 else 0.0
        )

        lines: List[str] = [
            "# HELP sf_gateway_requests_total Total HTTP requests processed by the gateway.",
            "# TYPE sf_gateway_requests_total counter",
        ]
        if req_items:
            for (method, route_group, status_code), count in req_items:
                lines.append(
                    f'sf_gateway_requests_total{{method="{_escape_prom_label(method)}",'
                    f'route_group="{_escape_prom_label(route_group)}",'
                    f'status="{status_code}"}} {count}'
                )
        else:
            lines.append(
                'sf_gateway_requests_total{method="GET",route_group="metrics",status="200"} 0'
            )

        lines.extend(
            [
                "# HELP sf_gateway_apps_total Total number of registered startup backends.",
                "# TYPE sf_gateway_apps_total gauge",
                f"sf_gateway_apps_total {int(apps_total)}",
                "# HELP sf_gateway_apps_booted Number of lazily booted startup backends currently running.",
                "# TYPE sf_gateway_apps_booted gauge",
                f"sf_gateway_apps_booted {int(booted_count)}",
                "# HELP sf_gateway_request_duration_ms_avg Mean HTTP request duration in milliseconds.",
                "# TYPE sf_gateway_request_duration_ms_avg gauge",
                f"sf_gateway_request_duration_ms_avg {avg_duration_ms:.4f}",
                "# HELP sf_gateway_rate_limited_total Total HTTP requests rejected with 429 due to rate limiting.",
                "# TYPE sf_gateway_rate_limited_total counter",
                f"sf_gateway_rate_limited_total {rate_limited_total}",
            ]
        )
        return "\n".join(lines) + "\n"
