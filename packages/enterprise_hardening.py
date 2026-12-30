"""Enterprise Hardening Utilities: 21 CFR Part 11 HMAC-SHA256 Signing, Stripe Webhook Verification,
Role-Based Access Control (RBAC), Structured JSON Logging, and Prometheus Metrics.
Zero external dependencies (Python 3.12 standard library only).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import threading
import time
from typing import Any, Dict, Iterable, Optional, Tuple

_DEV_FALLBACK_KEY = "neuroforge-dev-ephemeral-signing-key-set-NEUROFORGE_SIGNING_KEY-in-prod"


def _active_signing_key(explicit_key: Optional[str] = None) -> Tuple[str, str, bool]:
    if explicit_key:
        return explicit_key, os.environ.get("NEUROFORGE_SIGNING_KEY_ID", "custom-key-v1"), True
    env_key = (os.environ.get("NEUROFORGE_SIGNING_KEY") or "").strip()
    if env_key:
        return env_key, os.environ.get("NEUROFORGE_SIGNING_KEY_ID", "prod-hmac-v1"), True
    return _DEV_FALLBACK_KEY, "dev-ephemeral-v1", False


def sign_record(payload: Dict[str, Any], explicit_key: Optional[str] = None) -> Dict[str, Any]:
    """Create a 21 CFR Part 11 keyed HMAC-SHA256 signature over a canonical JSON record."""
    if not isinstance(payload, dict) or not payload:
        raise ValueError("payload must be a non-empty JSON object")
    key, key_id, prod_configured = _active_signing_key(explicit_key)
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    sig = hmac.new(key.encode("utf-8"), canonical, hashlib.sha256).hexdigest()
    return {
        "ok": True,
        "algorithm": "HMAC-SHA256",
        "key_id": key_id,
        "production_key_configured": prod_configured,
        "signature_hmac_sha256": sig,
    }


def verify_signed_record(payload: Dict[str, Any], signature: str, explicit_key: Optional[str] = None) -> Dict[str, Any]:
    """Verify a keyed HMAC-SHA256 record signature using constant-time comparison."""
    if not isinstance(payload, dict) or not payload:
        raise ValueError("payload must be a non-empty JSON object")
    expected = (signature or "").strip().lower()
    if len(expected) != 64:
        return {"ok": True, "verified": False, "tampered": True, "reason": "invalid_signature_length"}
    computed_info = sign_record(payload, explicit_key=explicit_key)
    ok = hmac.compare_digest(computed_info["signature_hmac_sha256"], expected)
    return {
        "ok": True,
        "verified": ok,
        "tampered": not ok,
        "algorithm": "HMAC-SHA256",
        "key_id": computed_info["key_id"],
        "production_key_configured": computed_info["production_key_configured"],
    }


def verify_stripe_signature(
    raw_body: bytes,
    sig_header: str,
    webhook_secret: Optional[str] = None,
    tolerance_sec: int = 300,
) -> Tuple[bool, str]:
    """Verify a Stripe-Signature header (t=<unix>,v1=<hmac_sha256>) in constant time."""
    secret = (webhook_secret if webhook_secret is not None else (os.environ.get("STRIPE_WEBHOOK_SECRET") or "")).strip()
    if not secret:
        return False, "stripe_webhook_secret_not_configured"
    if not sig_header:
        return False, "missing_stripe_signature_header"
    parts: Dict[str, str] = {}
    for seg in sig_header.split(","):
        if "=" in seg:
            k, v = seg.split("=", 1)
            parts[k.strip()] = v.strip()
    ts_str = parts.get("t", "")
    v1_sig = parts.get("v1", "").lower()
    if not ts_str.isdigit() or len(v1_sig) != 64:
        return False, "malformed_stripe_signature_header"
    ts_int = int(ts_str)
    if abs(int(time.time()) - ts_int) > int(tolerance_sec):
        return False, "stripe_signature_timestamp_expired"
    signed_payload = f"{ts_str}.".encode("utf-8") + raw_body
    expected = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, v1_sig):
        return False, "stripe_signature_mismatch"
    return True, "verified"


def require_role(user: Optional[Dict[str, Any]], allowed_roles: Iterable[str]) -> Optional[Dict[str, Any]]:
    """Return an error dict (status 401/403) if user is missing or lacks an allowed RBAC role, else None."""
    if not user:
        return {"ok": False, "status": 401, "error": "authentication_required"}
    role = str(user.get("role", "admin")).strip().lower() or "admin"
    allowed = {r.strip().lower() for r in allowed_roles}
    if role not in allowed:
        return {
            "ok": False,
            "status": 403,
            "error": "forbidden_role",
            "required_roles": sorted(allowed),
            "current_role": role,
        }
    return None


class EnterpriseMetricsRegistry:
    """Thread-safe Prometheus text-format metrics collector for gateway observability."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._started_at = time.time()
        self._requests_total = 0
        self._status_buckets: Dict[str, int] = {"2xx": 0, "4xx": 0, "5xx": 0}
        self._route_counts: Dict[str, int] = {}

    def record(self, method: str, path: str, status_code: int) -> None:
        bucket = "2xx" if status_code < 400 else ("4xx" if status_code < 500 else "5xx")
        norm_path = path.split("?")[0]
        if norm_path.startswith("/api/v1/verify/"):
            norm_path = "/api/v1/verify/:slug"
        key = f"{method.upper()} {norm_path}"
        with self._lock:
            self._requests_total += 1
            self._status_buckets[bucket] = self._status_buckets.get(bucket, 0) + 1
            self._route_counts[key] = self._route_counts.get(key, 0) + 1

    def render_prometheus(self) -> str:
        with self._lock:
            uptime = round(time.time() - self._started_at, 2)
            lines = [
                "# HELP neuroforge_uptime_seconds Gateway process uptime in seconds.",
                "# TYPE neuroforge_uptime_seconds gauge",
                f"neuroforge_uptime_seconds {uptime}",
                "# HELP neuroforge_http_requests_total Total HTTP requests handled by NeuroForge gateway.",
                "# TYPE neuroforge_http_requests_total counter",
                f"neuroforge_http_requests_total {self._requests_total}",
                "# HELP neuroforge_http_responses_by_class Total HTTP responses grouped by status class.",
                "# TYPE neuroforge_http_responses_by_class counter",
            ]
            for cls in ("2xx", "4xx", "5xx"):
                lines.append(f'neuroforge_http_responses_by_class{{class="{cls}"}} {self._status_buckets.get(cls, 0)}')
            return "\n".join(lines) + "\n"
