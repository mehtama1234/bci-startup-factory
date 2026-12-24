"""Production Security Headers, Request-ID Correlation & Structured JSON Logging Middleware."""
from __future__ import annotations

import json
import time
import uuid
from typing import Dict


def make_request_id(existing: str = "") -> str:
    clean = existing.strip()
    return clean if clean else f"req_{uuid.uuid4().hex[:16]}"


def build_security_headers(request_id: str, cors_origin: str = "*") -> Dict[str, str]:
    return {
        "X-Request-Id": request_id,
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "SAMEORIGIN",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        "Strict-Transport-Security": "max-age=63072000; includeSubDomains; preload",
        "Content-Security-Policy": "default-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; img-src 'self' data: blob:; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'self';",
        "Access-Control-Allow-Origin": cors_origin,
        "Access-Control-Allow-Headers": "Content-Type, Authorization, X-API-Key, X-Request-Id",
        "Access-Control-Allow-Methods": "GET, POST, DELETE, OPTIONS",
    }


def format_structured_log(
    request_id: str,
    method: str,
    path: str,
    status: int,
    duration_ms: float,
    tenant_id: str = "anonymous",
) -> str:
    return json.dumps(
        {
            "ts": round(time.time(), 3),
            "level": "INFO" if status < 400 else "WARN",
            "service": "neuroforge-os-v4",
            "request_id": request_id,
            "tenant_id": tenant_id,
            "method": method,
            "path": path,
            "status": status,
            "duration_ms": round(duration_ms, 2),
        },
        separators=(",", ":"),
    )
