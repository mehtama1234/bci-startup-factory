"""Shared Enterprise, Observability, Agent Discovery & Lean Startup Lead/Event Store.

Zero-dependency stdlib module imported by:
  - products/_shared_saas.py (all 46 software products)
  - packages/kernel/server.py (all 15 hardware studio apps)
  - gateway.py (unified fleet gateway)
"""
from __future__ import annotations

import json
import math
import os
import re
import sqlite3
import threading
import time
import uuid
from collections import deque
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional, Tuple


_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9.\-]{1,190}\.[A-Za-z]{2,24}$")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
_ALLOWED_EVENTS = frozenset(
    {
        "page_view",
        "preset_run",
        "check_run",
        "export_click",
        "pilot_submit",
        "deck_open",
        "paper_open",
        "lean_open",
        "onboarding_complete",
    }
)
_ALLOWED_ROLES = frozenset(
    {
        "clinician",
        "engineer",
        "founder",
        "investor",
        "regulator",
        "hospital_buyer",
        "researcher",
        "other",
    }
)


def _clean_text(raw: Any, field: str, max_len: int = 120, required: bool = False) -> str:
    if raw is None:
        if required:
            raise ValueError(f"missing_{field}")
        return ""
    if not isinstance(raw, str):
        raise ValueError(f"invalid_{field}")
    if _CONTROL_RE.search(raw):
        raise ValueError(f"invalid_{field}_control_chars")
    val = raw.strip()
    if required and not val:
        raise ValueError(f"missing_{field}")
    if len(val) > max_len:
        raise ValueError(f"{field}_too_long")
    return val


class SlidingWindowRateLimiter:
    """Thread-safe per-client sliding-window rate limiter (requests per 60s)."""

    def __init__(self, default_per_min: int = 600) -> None:
        self._default_per_min = max(1, int(default_per_min))
        self._lock = threading.Lock()
        self._buckets: Dict[str, Deque[float]] = {}

    def _effective_limit(self) -> int:
        raw = os.environ.get("SF_RATE_LIMIT_PER_MIN", "").strip()
        if raw:
            try:
                v = int(raw)
                if v > 0:
                    return v
            except ValueError:
                pass
        return self._default_per_min

    def check(self, client_key: str, override_limit: Optional[int] = None) -> Tuple[bool, int, int]:
        """Return (allowed, remaining, retry_after_sec)."""
        limit = override_limit if (override_limit is not None and override_limit > 0) else self._effective_limit()
        now = time.monotonic()
        cutoff = now - 60.0
        with self._lock:
            dq = self._buckets.get(client_key)
            if dq is None:
                dq = deque()
                self._buckets[client_key] = dq
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                retry_after = max(1, int(math.ceil(60.0 - (now - dq[0]))))
                return False, 0, retry_after
            dq.append(now)
            return True, max(0, limit - len(dq)), 0


class RuntimeMetrics:
    """Thread-safe request, status, and latency tracker for /metrics."""

    def __init__(self, service_name: str) -> None:
        self.service_name = service_name
        self._started_at = time.time()
        self._lock = threading.Lock()
        self._total = 0
        self._by_status: Dict[str, int] = {"2xx": 0, "3xx": 0, "4xx": 0, "5xx": 0}
        self._latencies_ms: Deque[float] = deque(maxlen=500)

    def record(self, status: int, duration_ms: float) -> None:
        bucket = f"{max(2, min(5, int(status) // 100))}xx"
        with self._lock:
            self._total += 1
            self._by_status[bucket] = self._by_status.get(bucket, 0) + 1
            if math.isfinite(duration_ms) and duration_ms >= 0:
                self._latencies_ms.append(float(duration_ms))

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            samples = sorted(self._latencies_ms)
            n = len(samples)
            p50 = samples[int(0.50 * (n - 1))] if n else 0.0
            p95 = samples[int(0.95 * (n - 1))] if n else 0.0
            return {
                "service": self.service_name,
                "uptime_seconds": round(max(0.0, time.time() - self._started_at), 2),
                "requests_total": self._total,
                "status_buckets": dict(self._by_status),
                "latency_ms": {"p50": round(p50, 2), "p95": round(p95, 2), "samples": n},
            }

    def render_prometheus(self) -> str:
        snap = self.snapshot()
        svc = re.sub(r"[^a-zA-Z0-9_\-]", "_", snap["service"])
        lines = [
            "# HELP neuroforge_requests_total Total HTTP requests handled.",
            "# TYPE neuroforge_requests_total counter",
            f'neuroforge_requests_total{{service="{svc}"}} {snap["requests_total"]}',
            "# HELP neuroforge_requests_by_class HTTP responses grouped by status class.",
            "# TYPE neuroforge_requests_by_class counter",
        ]
        for cls, cnt in snap["status_buckets"].items():
            lines.append(f'neuroforge_requests_by_class{{service="{svc}",class="{cls}"}} {cnt}')
        lines.extend(
            [
                "# HELP neuroforge_request_latency_ms Request latency summary in milliseconds.",
                "# TYPE neuroforge_request_latency_ms gauge",
                f'neuroforge_request_latency_ms{{service="{svc}",quantile="0.50"}} {snap["latency_ms"]["p50"]}',
                f'neuroforge_request_latency_ms{{service="{svc}",quantile="0.95"}} {snap["latency_ms"]["p95"]}',
                "# HELP neuroforge_uptime_seconds Process uptime in seconds.",
                "# TYPE neuroforge_uptime_seconds gauge",
                f'neuroforge_uptime_seconds{{service="{svc}"}} {snap["uptime_seconds"]}',
                "",
            ]
        )
        return "\n".join(lines)


class LeadAndEventStore:
    """Thread-safe SQLite store for Lean Startup pilot signups and privacy-safe funnel events."""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self._db_path = str(db_path)
        if self._db_path != ":memory:":
            Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False, timeout=15.0)
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA synchronous=NORMAL;")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS pilot_leads (
                lead_id TEXT PRIMARY KEY,
                startup_slug TEXT NOT NULL,
                email TEXT NOT NULL,
                name TEXT NOT NULL,
                organization TEXT NOT NULL,
                role TEXT NOT NULL,
                use_case TEXT NOT NULL,
                consent INTEGER NOT NULL,
                created_at REAL NOT NULL
            )
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS funnel_events (
                event_id TEXT PRIMARY KEY,
                startup_slug TEXT NOT NULL,
                event_type TEXT NOT NULL,
                step TEXT NOT NULL,
                created_at REAL NOT NULL
            )
            """
        )
        self._conn.commit()

    def record_lead(self, default_slug: str, body: Any) -> Dict[str, Any]:
        if not isinstance(body, dict):
            raise ValueError("invalid_json_object")
        slug = _clean_text(body.get("startup_slug") or default_slug, "startup_slug", max_len=80, required=True).lower()
        email = _clean_text(body.get("email"), "email", max_len=254, required=True).lower()
        if not _EMAIL_RE.match(email):
            raise ValueError("invalid_email")
        name = _clean_text(body.get("name", ""), "name", max_len=120, required=False) or "Pilot Contact"
        org = _clean_text(body.get("organization", ""), "organization", max_len=120, required=False)
        role = _clean_text(body.get("role", "other"), "role", max_len=40, required=False).lower() or "other"
        if role not in _ALLOWED_ROLES:
            raise ValueError("invalid_role")
        use_case = _clean_text(body.get("use_case", ""), "use_case", max_len=400, required=False)
        consent = body.get("consent", True)
        if not isinstance(consent, bool) or not consent:
            raise ValueError("consent_required")

        lead_id = f"lead_{uuid.uuid4().hex[:14]}"
        ts = round(time.time(), 3)
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO pilot_leads
                    (lead_id, startup_slug, email, name, organization, role, use_case, consent, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (lead_id, slug, email, name, org, role, use_case, 1, ts),
            )
            self._conn.commit()
        return {
            "ok": True,
            "lead_id": lead_id,
            "startup_slug": slug,
            "role": role,
            "created_at": ts,
            "status": "pilot_request_recorded",
        }

    def leads_summary(self, startup_slug: Optional[str] = None) -> Dict[str, Any]:
        """Aggregate counts only — zero PII/emails returned."""
        with self._lock:
            if startup_slug:
                cur = self._conn.execute(
                    "SELECT role, COUNT(*) FROM pilot_leads WHERE startup_slug = ? GROUP BY role",
                    (startup_slug.lower(),),
                )
            else:
                cur = self._conn.execute("SELECT role, COUNT(*) FROM pilot_leads GROUP BY role")
            by_role = {str(r): int(c) for r, c in cur.fetchall()}
        return {
            "ok": True,
            "startup_slug": startup_slug or "all",
            "total_leads": sum(by_role.values()),
            "by_role": by_role,
        }

    def record_event(self, default_slug: str, body: Any) -> Dict[str, Any]:
        if not isinstance(body, dict):
            raise ValueError("invalid_json_object")
        slug = _clean_text(body.get("startup_slug") or default_slug, "startup_slug", max_len=80, required=True).lower()
        ev_type = _clean_text(body.get("event_type"), "event_type", max_len=40, required=True).lower()
        if ev_type not in _ALLOWED_EVENTS:
            raise ValueError("invalid_event_type")
        step = _clean_text(body.get("step", ""), "step", max_len=60, required=False)
        ev_id = f"ev_{uuid.uuid4().hex[:14]}"
        ts = round(time.time(), 3)
        with self._lock:
            self._conn.execute(
                "INSERT INTO funnel_events (event_id, startup_slug, event_type, step, created_at) VALUES (?, ?, ?, ?, ?)",
                (ev_id, slug, ev_type, step, ts),
            )
            self._conn.commit()
        return {"ok": True, "event_id": ev_id, "startup_slug": slug, "event_type": ev_type, "created_at": ts}

    def events_summary(self, startup_slug: Optional[str] = None) -> Dict[str, Any]:
        with self._lock:
            if startup_slug:
                cur = self._conn.execute(
                    "SELECT event_type, COUNT(*) FROM funnel_events WHERE startup_slug = ? GROUP BY event_type",
                    (startup_slug.lower(),),
                )
            else:
                cur = self._conn.execute("SELECT event_type, COUNT(*) FROM funnel_events GROUP BY event_type")
            by_type = {str(k): int(v) for k, v in cur.fetchall()}
        return {
            "ok": True,
            "startup_slug": startup_slug or "all",
            "total_events": sum(by_type.values()),
            "by_event_type": by_type,
        }

    def close(self) -> None:
        with self._lock:
            try:
                self._conn.close()
            except Exception:
                pass


def build_agent_llms_txt(slug: str, name: str, kind: str, base_url: str = "") -> str:
    prefix = base_url.rstrip("/")
    lines = [
        f"# {name} ({slug})",
        "",
        f"> Type: {kind} service in the NeuroForge BCI Startup Factory.",
        "> Every check fails closed on non-finite, negative, boolean, or out-of-range inputs and returns a signed SHA-256 receipt.",
        "",
        "## Discovery & Machine Contracts",
        f"- OpenAPI 3.1 Spec: {prefix}/openapi.json",
        f"- Agent Card: {prefix}/.well-known/agent.json",
        f"- Runtime Metrics (Prometheus): {prefix}/metrics",
        f"- Health Check: {prefix}/api/healthz" if kind == "product" else f"- Health Check: {prefix}/health",
        "",
        "## Lean Startup Pilot & Funnel API",
        f"- Submit Pilot Request: POST {prefix}/api/leads (JSON: email, name, organization, role, use_case, consent=true)",
        f"- Aggregate Lead Counts (No PII): GET {prefix}/api/leads/summary",
        f"- Record Funnel Event: POST {prefix}/api/events (JSON: event_type, step)",
        "",
        "## Rules for Automated Agents",
        "- Always send `Content-Type: application/json` with a JSON object `{}`.",
        "- Never send `NaN`, `Infinity`, or booleans in numeric fields; the API rejects them with HTTP 400.",
        "- Respect HTTP 429 `Retry-After` headers when rate limited.",
        "",
    ]
    return "\n".join(lines)


def build_agent_card(slug: str, name: str, kind: str) -> Dict[str, Any]:
    return {
        "schema_version": "1.0",
        "id": slug,
        "name": name,
        "kind": kind,
        "capabilities": {
            "deterministic_receipts": True,
            "fail_closed_validation": True,
            "openapi_spec": "/openapi.json",
            "llms_txt": "/llms.txt",
            "metrics": "/metrics",
            "pilot_lead_capture": "/api/leads",
            "funnel_events": "/api/events",
        },
        "auth": {
            "modes": ["bearer_jwt", "x_api_key"],
            "public_endpoints": [
                "/",
                "/health",
                "/api/healthz",
                "/openapi.json",
                "/llms.txt",
                "/.well-known/agent.json",
                "/metrics",
                "/api/leads",
                "/api/leads/summary",
                "/api/events",
                "/api/events/summary",
            ],
        },
        "rate_limit": {"default_requests_per_minute": 600, "header": "Retry-After"},
    }


def load_or_synthesize_openapi(app_dir: Path, slug: str, name: str, kind: str) -> Dict[str, Any]:
    spec_path = app_dir / "openapi.json"
    if spec_path.exists() and spec_path.is_file():
        try:
            data = json.loads(spec_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "openapi" in data:
                return data
        except Exception:
            pass
    health_path = "/api/healthz" if kind == "product" else "/health"
    return {
        "openapi": "3.1.0",
        "info": {
            "title": name,
            "version": "4.0.0",
            "description": f"Fail-closed verification API for {name} ({slug}).",
        },
        "paths": {
            health_path: {"get": {"summary": "Service health check", "responses": {"200": {"description": "OK"}}}},
            "/metrics": {"get": {"summary": "Prometheus runtime metrics", "responses": {"200": {"description": "Metrics text"}}}},
            "/llms.txt": {"get": {"summary": "Agent discovery guide", "responses": {"200": {"description": "Plain text"}}}},
            "/.well-known/agent.json": {"get": {"summary": "Agent manifest", "responses": {"200": {"description": "JSON manifest"}}}},
            "/api/leads": {
                "post": {
                    "summary": "Submit a pilot or early-access request",
                    "responses": {"201": {"description": "Lead recorded"}, "400": {"description": "Validation error"}},
                }
            },
            "/api/leads/summary": {"get": {"summary": "Aggregate pilot lead counts (no PII)", "responses": {"200": {"description": "Summary"}}}},
            "/api/events": {
                "post": {
                    "summary": "Record a privacy-safe product funnel event",
                    "responses": {"201": {"description": "Event recorded"}, "400": {"description": "Validation error"}},
                }
            },
        },
    }
