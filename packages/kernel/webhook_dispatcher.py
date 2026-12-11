"""Production-grade Outbound Webhook & Event Delivery Engine.

Zero-external-dependency Python 3 stdlib module backed by SQLite (default in-memory
or ``SF_DATA_DIR/webhook_dispatcher.sqlite``) composing ``AuditLedger`` from
``packages.kernel``.

Provides:
- SSRF-hardened webhook URL validation (blocks private, link-local, metadata,
  unspecified, and non-HTTP(S) schemes; optional ``allow_loopback`` for local tests)
- HMAC-SHA256 payload signing and constant-time verification
- Encrypted-at-rest endpoint signing secrets in SQLite
- Reliable HTTP POST delivery with retry backoff and Dead-Letter Queue (DLQ)
- DLQ inspection and one-shot replay
- Tamper-evident SHA-256 hash-chained audit logging via ``AuditLedger``
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .ledger import AuditLedger

AUDIT_DOMAIN = "webhook_dispatcher"
VALID_DELIVERY_STATUSES = ("delivered", "dlq", "pending")
_TENANT_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
_HOSTNAME_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
_BLOCKED_HOSTNAMES = frozenset(
    {
        "metadata",
        "metadata.google.internal",
        "metadata.goog",
        "instance-data",
        "instance-data.ec2.internal",
    }
)
_CGNAT_NETWORK = ipaddress.ip_network("100.64.0.0/10")


def _resolve_db_path(db_path: str | Path | None) -> str:
    if db_path is not None:
        raw = str(db_path).strip()
        return raw or ":memory:"
    sf_data_dir = os.environ.get("SF_DATA_DIR", "").strip()
    if sf_data_dir:
        return str(Path(sf_data_dir) / "webhook_dispatcher.sqlite")
    return ":memory:"


def _normalize_tenant_slug(tenant_slug: str) -> str:
    clean = str(tenant_slug or "").strip().lower()
    if not _TENANT_SLUG_RE.match(clean):
        raise ValueError(
            f"Invalid tenant_slug {tenant_slug!r}: must match ^[a-z0-9][a-z0-9._-]{{0,63}}$"
        )
    return clean


def _parse_ip_address(host: str) -> Optional[ipaddress.IPv4Address | ipaddress.IPv6Address]:
    """Parse an IPv4/IPv6 literal, rejecting numeric/hex obfuscated IPv4 forms too."""
    try:
        ip = ipaddress.ip_address(host)
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
            return ip.ipv4_mapped
        return ip
    except ValueError:
        pass

    # Detect integer / hex / octal obfuscated IPv4 literals (e.g. 2130706433, 0x7f000001)
    if re.fullmatch(r"(?:0x[0-9a-f]+|0[0-7]+|[0-9]+)", host):
        try:
            num = int(host, 0)
            if 0 <= num <= 0xFFFFFFFF:
                return ipaddress.IPv4Address(num)
        except ValueError:
            pass
    return None


def validate_webhook_url(url: str, *, allow_loopback: bool = False) -> str:
    """Validate an outbound webhook URL against SSRF and scheme abuse.

    Rules:
    - Allows ``https://`` URLs to public hosts.
    - Rejects non-HTTP(S) schemes (``file://``, ``ftp://``, ``javascript:``, etc.).
    - Rejects cloud metadata, link-local, private, CGNAT, unspecified, multicast,
      and reserved IP ranges (``169.254.169.254``, ``10.0.0.0/8``, ``172.16.0.0/12``,
      ``192.168.0.0/16``, ``0.0.0.0``, ``fc00::/7``, ``fe80::/10``, etc.).
    - Rejects loopback (``127.0.0.0/8``, ``::1``, ``localhost``) unless
      ``allow_loopback=True`` (which also permits ``http://`` strictly for loopback).
    """
    if not isinstance(url, str) or not url.strip():
        raise ValueError("Webhook URL must be a non-empty string")

    cleaned = url.strip()
    if any(ch.isspace() or ord(ch) < 32 for ch in cleaned):
        raise ValueError("Webhook URL contains illegal whitespace or control characters")

    parsed = urllib.parse.urlparse(cleaned)
    scheme = (parsed.scheme or "").lower()
    if scheme not in ("https", "http"):
        raise ValueError(
            f"Unsupported webhook URL scheme {scheme!r}; only 'https' is permitted"
        )

    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Webhook URL must not contain embedded credentials")

    hostname = (parsed.hostname or "").strip().lower().rstrip(".")
    if not hostname:
        raise ValueError("Webhook URL must include a valid hostname")

    # Validate explicit port if present
    try:
        _ = parsed.port
    except ValueError as exc:
        raise ValueError(f"Invalid port in webhook URL: {exc}") from exc

    if hostname in _BLOCKED_HOSTNAMES or hostname.endswith((".internal", ".local")):
        raise ValueError(f"Blocked internal/metadata webhook hostname: {hostname!r}")

    is_localhost = hostname == "localhost" or hostname.endswith(".localhost")
    ip = _parse_ip_address(hostname)

    if is_localhost or (ip is not None and ip.is_loopback):
        if not allow_loopback:
            raise ValueError(
                f"Loopback webhook target {hostname!r} is blocked (allow_loopback=False)"
            )
        return cleaned

    # Non-loopback targets MUST use https://
    if scheme != "https":
        raise ValueError(
            f"Insecure scheme 'http' is not allowed for non-loopback host {hostname!r}; use 'https'"
        )

    if ip is not None:
        if (
            ip.is_private
            or ip.is_link_local
            or ip.is_unspecified
            or ip.is_multicast
            or ip.is_reserved
            or (isinstance(ip, ipaddress.IPv4Address) and ip in _CGNAT_NETWORK)
        ):
            raise ValueError(
                f"Blocked private, link-local, or reserved IP webhook target: {ip}"
            )
        return cleaned

    # Validate domain hostname labels
    labels = hostname.split(".")
    if len(labels) < 2 or any(not _HOSTNAME_LABEL_RE.match(lbl) for lbl in labels):
        raise ValueError(f"Invalid webhook hostname: {hostname!r}")

    return cleaned


def sign_webhook_payload(raw_body: bytes, secret: str) -> str:
    """Compute HMAC-SHA256 webhook signature header formatted as ``sha256=<hex>``."""
    if not isinstance(raw_body, (bytes, bytearray)):
        raise TypeError("raw_body must be bytes")
    if not isinstance(secret, str) or not secret:
        raise ValueError("secret must be a non-empty string")
    digest = hmac.new(secret.encode("utf-8"), bytes(raw_body), hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def verify_webhook_signature(raw_body: bytes, signature_header: str, secret: str) -> bool:
    """Verify a ``sha256=<hex>`` webhook signature in constant time."""
    if not isinstance(raw_body, (bytes, bytearray)):
        return False
    if not isinstance(signature_header, str) or not signature_header.strip():
        return False
    if not isinstance(secret, str) or not secret:
        return False
    candidate = signature_header.strip()
    if not candidate.startswith("sha256="):
        return False
    expected = sign_webhook_payload(bytes(raw_body), secret)
    return hmac.compare_digest(candidate, expected)


def _hash_secret(secret: str) -> str:
    return "sha256:" + hashlib.sha256(secret.encode("utf-8")).hexdigest()


def _keystream(master_key: bytes, nonce: bytes, length: int) -> bytes:
    """Derive a deterministic keystream using HMAC-SHA256 in counter mode."""
    out = bytearray()
    counter = 0
    while len(out) < length:
        block = hmac.new(
            master_key,
            nonce + counter.to_bytes(4, "big"),
            hashlib.sha256,
        ).digest()
        out.extend(block)
        counter += 1
    return bytes(out[:length])


def _encrypt_secret(secret: str, master_key: bytes) -> str:
    """Encrypt a webhook signing secret using HMAC-SHA256 CTR + Encrypt-then-MAC."""
    plaintext = secret.encode("utf-8")
    nonce = secrets.token_bytes(16)
    stream = _keystream(master_key, nonce, len(plaintext))
    ciphertext = bytes(a ^ b for a, b in zip(plaintext, stream))
    tag = hmac.new(master_key, b"whsec-v1:" + nonce + ciphertext, hashlib.sha256).digest()
    blob = nonce + tag + ciphertext
    return "v1:" + base64.urlsafe_b64encode(blob).decode("ascii")


def _decrypt_secret(token: str, master_key: bytes) -> str:
    """Decrypt and authenticate an encrypted webhook signing secret."""
    if not token.startswith("v1:"):
        raise ValueError("Unsupported encrypted secret format")
    blob = base64.urlsafe_b64decode(token[3:].encode("ascii"))
    if len(blob) < 48:
        raise ValueError("Corrupted encrypted secret payload")
    nonce = blob[:16]
    tag = blob[16:48]
    ciphertext = blob[48:]
    expected_tag = hmac.new(
        master_key, b"whsec-v1:" + nonce + ciphertext, hashlib.sha256
    ).digest()
    if not hmac.compare_digest(tag, expected_tag):
        raise ValueError("Encrypted secret authentication failed")
    stream = _keystream(master_key, nonce, len(ciphertext))
    plaintext = bytes(a ^ b for a, b in zip(ciphertext, stream))
    return plaintext.decode("utf-8")


class _SSRFValidatingRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Re-validates any HTTP redirect target against SSRF rules before following."""

    def __init__(self, *, allow_loopback: bool) -> None:
        super().__init__()
        self._allow_loopback = allow_loopback

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_webhook_url(newurl, allow_loopback=self._allow_loopback)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class WebhookDispatcher:
    """SQLite-backed Outbound Webhook & Event Delivery Engine with DLQ & AuditLedger."""

    def __init__(
        self,
        db_path: str | Path | None = None,
        *,
        allow_loopback: bool = False,
        master_key: Optional[str] = None,
    ) -> None:
        resolved = _resolve_db_path(db_path)
        if resolved != ":memory:":
            Path(resolved).parent.mkdir(parents=True, exist_ok=True)
        self._db_path = resolved
        self._allow_loopback = bool(allow_loopback)

        key_val = (
            master_key
            if master_key is not None
            else os.environ.get(
                "SF_WEBHOOK_MASTER_KEY",
                "factory-webhook-dispatcher-dev-key",
            )
        )
        if not str(key_val).strip():
            raise ValueError("master_key must be non-empty")
        self._master_key_str = str(key_val)
        self._master_key = hashlib.sha256(self._master_key_str.encode("utf-8")).digest()

        self._lock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = sqlite3.connect(
            self._db_path,
            check_same_thread=False,
            timeout=15.0,
        )
        self._conn.row_factory = sqlite3.Row
        if self._db_path != ":memory:":
            self._conn.execute("PRAGMA journal_mode=WAL")
        self.ledger = AuditLedger(
            db_path=self._db_path,
            signing_secret=self._master_key_str,
        )
        self._init_schema()

    def __enter__(self) -> "WebhookDispatcher":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None
            self.ledger.close()

    def _require_conn(self) -> sqlite3.Connection:
        if self._conn is None:
            raise RuntimeError("WebhookDispatcher is closed")
        return self._conn

    def _init_schema(self) -> None:
        with self._lock:
            conn = self._require_conn()
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS webhook_endpoints (
                    id TEXT PRIMARY KEY,
                    tenant_slug TEXT NOT NULL,
                    url TEXT NOT NULL,
                    events_json TEXT NOT NULL,
                    secret_hash TEXT NOT NULL,
                    secret_encrypted TEXT NOT NULL,
                    active INTEGER NOT NULL DEFAULT 1,
                    created_at REAL NOT NULL,
                    deactivated_at REAL
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_webhook_endpoints_tenant_active
                ON webhook_endpoints (tenant_slug, active)
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS webhook_deliveries (
                    delivery_id TEXT PRIMARY KEY,
                    endpoint_id TEXT NOT NULL,
                    tenant_slug TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    signature TEXT NOT NULL,
                    status TEXT NOT NULL,
                    http_status INTEGER,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    last_error TEXT,
                    created_at REAL NOT NULL,
                    delivered_at REAL
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_webhook_deliveries_tenant_status
                ON webhook_deliveries (tenant_slug, status)
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_webhook_deliveries_endpoint
                ON webhook_deliveries (endpoint_id)
                """
            )
            conn.commit()

    @staticmethod
    def _row_to_endpoint(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "tenant_slug": row["tenant_slug"],
            "url": row["url"],
            "events": json.loads(row["events_json"]),
            "secret_hash": row["secret_hash"],
            "active": bool(row["active"]),
            "created_at": row["created_at"],
            "deactivated_at": row["deactivated_at"],
        }

    @staticmethod
    def _row_to_delivery(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "delivery_id": row["delivery_id"],
            "endpoint_id": row["endpoint_id"],
            "tenant_slug": row["tenant_slug"],
            "event_type": row["event_type"],
            "payload": json.loads(row["payload_json"]),
            "payload_json": row["payload_json"],
            "signature": row["signature"],
            "status": row["status"],
            "http_status": row["http_status"],
            "attempts": row["attempts"],
            "last_error": row["last_error"],
            "created_at": row["created_at"],
            "delivered_at": row["delivered_at"],
        }

    def register_endpoint(
        self,
        tenant_slug: str,
        url: str,
        events: List[str],
        secret: Optional[str] = None,
    ) -> Dict[str, Any]:
        clean_tenant = _normalize_tenant_slug(tenant_slug)
        validated_url = validate_webhook_url(url, allow_loopback=self._allow_loopback)

        if not isinstance(events, list) or not events:
            raise ValueError("events must be a non-empty list of event type strings")
        normalized_events: List[str] = []
        seen = set()
        for ev in events:
            clean_ev = str(ev or "").strip()
            if not clean_ev:
                raise ValueError("Event names must be non-empty strings")
            if clean_ev not in seen:
                seen.add(clean_ev)
                normalized_events.append(clean_ev)

        if secret is None:
            signing_secret = f"whsec_{secrets.token_hex(24)}"
        else:
            if not isinstance(secret, str) or not secret.strip():
                raise ValueError("secret must be a non-empty string when provided")
            signing_secret = secret

        endpoint_id = f"wh_ep_{secrets.token_hex(8)}"
        secret_hash = _hash_secret(signing_secret)
        secret_encrypted = _encrypt_secret(signing_secret, self._master_key)
        events_json = json.dumps(normalized_events, separators=(",", ":"))
        now = round(time.time(), 6)

        with self._lock:
            conn = self._require_conn()
            conn.execute(
                """
                INSERT INTO webhook_endpoints
                    (id, tenant_slug, url, events_json, secret_hash, secret_encrypted, active, created_at, deactivated_at)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?, NULL)
                """,
                (
                    endpoint_id,
                    clean_tenant,
                    validated_url,
                    events_json,
                    secret_hash,
                    secret_encrypted,
                    now,
                ),
            )
            conn.commit()

        entry = self.ledger.append(
            tenant_id=clean_tenant,
            domain=AUDIT_DOMAIN,
            actor="webhook_dispatcher",
            action="webhook.endpoint.registered",
            resource_id=endpoint_id,
            payload={
                "url": validated_url,
                "events": normalized_events,
                "secret_hash": secret_hash,
            },
        )

        return {
            "id": endpoint_id,
            "tenant_slug": clean_tenant,
            "url": validated_url,
            "events": normalized_events,
            "secret": signing_secret,
            "secret_hash": secret_hash,
            "active": True,
            "created_at": now,
            "deactivated_at": None,
            "audit_entry_hash": entry.entry_hash,
        }

    def list_endpoints(self, tenant_slug: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            conn = self._require_conn()
            if tenant_slug is not None:
                clean_tenant = _normalize_tenant_slug(tenant_slug)
                rows = conn.execute(
                    "SELECT * FROM webhook_endpoints WHERE tenant_slug = ? ORDER BY created_at ASC",
                    (clean_tenant,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM webhook_endpoints ORDER BY created_at ASC"
                ).fetchall()
        return [self._row_to_endpoint(r) for r in rows]

    def deactivate_endpoint(self, endpoint_id: str) -> Dict[str, Any]:
        with self._lock:
            conn = self._require_conn()
            row = conn.execute(
                "SELECT * FROM webhook_endpoints WHERE id = ?",
                (endpoint_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f"Webhook endpoint not found: {endpoint_id}")
            now = round(time.time(), 6)
            conn.execute(
                "UPDATE webhook_endpoints SET active = 0, deactivated_at = ? WHERE id = ?",
                (now, endpoint_id),
            )
            conn.commit()
            updated = conn.execute(
                "SELECT * FROM webhook_endpoints WHERE id = ?",
                (endpoint_id,),
            ).fetchone()

        entry = self.ledger.append(
            tenant_id=updated["tenant_slug"],
            domain=AUDIT_DOMAIN,
            actor="webhook_dispatcher",
            action="webhook.endpoint.deactivated",
            resource_id=endpoint_id,
            payload={"url": updated["url"], "deactivated_at": now},
        )
        out = self._row_to_endpoint(updated)
        out["audit_entry_hash"] = entry.entry_hash
        return out

    def _post_once(
        self,
        url: str,
        raw_body: bytes,
        event_type: str,
        delivery_id: str,
        signature: str,
        timeout_sec: float,
    ) -> Tuple[Optional[int], Optional[str]]:
        """Send a single HTTP POST attempt. Returns (http_status, error_message)."""
        validate_webhook_url(url, allow_loopback=self._allow_loopback)
        headers = {
            "Content-Type": "application/json",
            "X-SF-Event-Type": event_type,
            "X-SF-Delivery-Id": delivery_id,
            "X-SF-Timestamp": str(int(time.time())),
            "X-SF-Signature-256": signature,
            "User-Agent": "StartupFactory-WebhookDispatcher/1.0",
        }
        req = urllib.request.Request(url, data=raw_body, headers=headers, method="POST")
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            _SSRFValidatingRedirectHandler(allow_loopback=self._allow_loopback),
        )
        try:
            with opener.open(req, timeout=timeout_sec) as resp:
                status = getattr(resp, "status", None) or resp.getcode()
                resp.read(1024)
                if 200 <= int(status) < 300:
                    return int(status), None
                return int(status), f"Unexpected HTTP status {status}"
        except urllib.error.HTTPError as exc:
            try:
                exc.read(512)
            except Exception:
                pass
            return int(exc.code), f"HTTP {exc.code}: {exc.reason}"
        except urllib.error.URLError as exc:
            return None, f"URLError: {exc.reason}"
        except (TimeoutError, OSError) as exc:
            return None, f"{type(exc).__name__}: {exc}"

    def emit_event(
        self,
        tenant_slug: str,
        event_type: str,
        payload: Dict[str, Any],
        *,
        max_retries: int = 2,
        timeout_sec: float = 3.0,
    ) -> List[Dict[str, Any]]:
        clean_tenant = _normalize_tenant_slug(tenant_slug)
        clean_event = str(event_type or "").strip()
        if not clean_event:
            raise ValueError("event_type must be a non-empty string")
        if not isinstance(payload, dict):
            raise ValueError("payload must be a dict")
        if max_retries < 0:
            raise ValueError("max_retries must be >= 0")

        with self._lock:
            conn = self._require_conn()
            rows = conn.execute(
                "SELECT * FROM webhook_endpoints WHERE tenant_slug = ? AND active = 1 ORDER BY created_at ASC",
                (clean_tenant,),
            ).fetchall()

        matching = []
        for row in rows:
            ev_list = json.loads(row["events_json"])
            if clean_event in ev_list or "*" in ev_list:
                matching.append(row)

        if not matching:
            return []

        payload_json = json.dumps(payload, separators=(",", ":"), sort_keys=True)
        raw_body = payload_json.encode("utf-8")
        results: List[Dict[str, Any]] = []

        for ep in matching:
            endpoint_id = ep["id"]
            url = ep["url"]
            secret = _decrypt_secret(ep["secret_encrypted"], self._master_key)
            signature = sign_webhook_payload(raw_body, secret)
            delivery_id = f"wh_del_{secrets.token_hex(10)}"
            created_at = round(time.time(), 6)

            with self._lock:
                conn = self._require_conn()
                conn.execute(
                    """
                    INSERT INTO webhook_deliveries
                        (delivery_id, endpoint_id, tenant_slug, event_type, payload_json,
                         signature, status, http_status, attempts, last_error, created_at, delivered_at)
                    VALUES (?, ?, ?, ?, ?, ?, 'pending', NULL, 0, NULL, ?, NULL)
                    """,
                    (
                        delivery_id,
                        endpoint_id,
                        clean_tenant,
                        clean_event,
                        payload_json,
                        signature,
                        created_at,
                    ),
                )
                conn.commit()

            attempts = 0
            http_status: Optional[int] = None
            last_error: Optional[str] = None
            delivered = False
            max_attempts = 1 + max_retries

            for attempt_idx in range(max_attempts):
                attempts += 1
                http_status, last_error = self._post_once(
                    url=url,
                    raw_body=raw_body,
                    event_type=clean_event,
                    delivery_id=delivery_id,
                    signature=signature,
                    timeout_sec=timeout_sec,
                )
                if last_error is None and http_status is not None and 200 <= http_status < 300:
                    delivered = True
                    break

                # Retry on network error (http_status is None), 5xx, or 429
                retryable = http_status is None or http_status >= 500 or http_status == 429
                if not retryable or attempt_idx >= max_attempts - 1:
                    break
                time.sleep(min(0.02 * (2 ** attempt_idx), 0.25))

            final_status = "delivered" if delivered else "dlq"
            delivered_at = round(time.time(), 6) if delivered else None

            with self._lock:
                conn = self._require_conn()
                conn.execute(
                    """
                    UPDATE webhook_deliveries
                    SET status = ?, http_status = ?, attempts = ?, last_error = ?, delivered_at = ?
                    WHERE delivery_id = ?
                    """,
                    (
                        final_status,
                        http_status,
                        attempts,
                        last_error,
                        delivered_at,
                        delivery_id,
                    ),
                )
                conn.commit()
                updated = conn.execute(
                    "SELECT * FROM webhook_deliveries WHERE delivery_id = ?",
                    (delivery_id,),
                ).fetchone()

            audit_action = (
                "webhook.delivery.succeeded" if delivered else "webhook.delivery.dlq"
            )
            entry = self.ledger.append(
                tenant_id=clean_tenant,
                domain=AUDIT_DOMAIN,
                actor="webhook_dispatcher",
                action=audit_action,
                resource_id=delivery_id,
                payload={
                    "endpoint_id": endpoint_id,
                    "event_type": clean_event,
                    "status": final_status,
                    "http_status": http_status,
                    "attempts": attempts,
                    "last_error": last_error,
                },
            )
            rec = self._row_to_delivery(updated)
            rec["audit_entry_hash"] = entry.entry_hash
            results.append(rec)

        return results

    def list_dlq(self, tenant_slug: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            conn = self._require_conn()
            if tenant_slug is not None:
                clean_tenant = _normalize_tenant_slug(tenant_slug)
                rows = conn.execute(
                    """
                    SELECT * FROM webhook_deliveries
                    WHERE status = 'dlq' AND tenant_slug = ?
                    ORDER BY created_at ASC
                    """,
                    (clean_tenant,),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT * FROM webhook_deliveries
                    WHERE status = 'dlq'
                    ORDER BY created_at ASC
                    """
                ).fetchall()
        return [self._row_to_delivery(r) for r in rows]

    def replay_dlq(self, delivery_id: str, *, timeout_sec: float = 3.0) -> Dict[str, Any]:
        with self._lock:
            conn = self._require_conn()
            delivery = conn.execute(
                "SELECT * FROM webhook_deliveries WHERE delivery_id = ?",
                (delivery_id,),
            ).fetchone()
            if delivery is None:
                raise KeyError(f"Delivery not found: {delivery_id}")
            if delivery["status"] != "dlq":
                raise ValueError(
                    f"Delivery {delivery_id} is not in DLQ (status={delivery['status']!r})"
                )
            endpoint = conn.execute(
                "SELECT * FROM webhook_endpoints WHERE id = ?",
                (delivery["endpoint_id"],),
            ).fetchone()
            if endpoint is None:
                raise KeyError(f"Endpoint not found for delivery {delivery_id}")

        raw_body = delivery["payload_json"].encode("utf-8")
        secret = _decrypt_secret(endpoint["secret_encrypted"], self._master_key)
        signature = sign_webhook_payload(raw_body, secret)

        http_status, last_error = self._post_once(
            url=endpoint["url"],
            raw_body=raw_body,
            event_type=delivery["event_type"],
            delivery_id=delivery_id,
            signature=signature,
            timeout_sec=timeout_sec,
        )
        succeeded = last_error is None and http_status is not None and 200 <= http_status < 300
        new_status = "delivered" if succeeded else "dlq"
        delivered_at = round(time.time(), 6) if succeeded else None
        new_attempts = int(delivery["attempts"]) + 1

        with self._lock:
            conn = self._require_conn()
            conn.execute(
                """
                UPDATE webhook_deliveries
                SET status = ?, http_status = ?, attempts = ?, last_error = ?,
                    signature = ?, delivered_at = ?
                WHERE delivery_id = ?
                """,
                (
                    new_status,
                    http_status,
                    new_attempts,
                    last_error,
                    signature,
                    delivered_at,
                    delivery_id,
                ),
            )
            conn.commit()
            updated = conn.execute(
                "SELECT * FROM webhook_deliveries WHERE delivery_id = ?",
                (delivery_id,),
            ).fetchone()

        entry = self.ledger.append(
            tenant_id=updated["tenant_slug"],
            domain=AUDIT_DOMAIN,
            actor="webhook_dispatcher",
            action="webhook.dlq.replayed" if succeeded else "webhook.dlq.replay_failed",
            resource_id=delivery_id,
            payload={
                "endpoint_id": updated["endpoint_id"],
                "event_type": updated["event_type"],
                "status": new_status,
                "http_status": http_status,
                "attempts": new_attempts,
                "last_error": last_error,
            },
        )
        out = self._row_to_delivery(updated)
        out["audit_entry_hash"] = entry.entry_hash
        return out

    def get_metrics(self) -> Dict[str, Any]:
        with self._lock:
            conn = self._require_conn()
            ep_row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_endpoints,
                    SUM(CASE WHEN active = 1 THEN 1 ELSE 0 END) AS active_endpoints,
                    SUM(CASE WHEN active = 0 THEN 1 ELSE 0 END) AS inactive_endpoints
                FROM webhook_endpoints
                """
            ).fetchone()
            del_row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_deliveries,
                    SUM(CASE WHEN status = 'delivered' THEN 1 ELSE 0 END) AS delivered_count,
                    SUM(CASE WHEN status = 'dlq' THEN 1 ELSE 0 END) AS dlq_count,
                    SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) AS pending_count
                FROM webhook_deliveries
                """
            ).fetchone()

        chain = self.ledger.verify_chain()
        return {
            "total_endpoints": int(ep_row["total_endpoints"] or 0),
            "active_endpoints": int(ep_row["active_endpoints"] or 0),
            "inactive_endpoints": int(ep_row["inactive_endpoints"] or 0),
            "total_deliveries": int(del_row["total_deliveries"] or 0),
            "delivered_count": int(del_row["delivered_count"] or 0),
            "dlq_count": int(del_row["dlq_count"] or 0),
            "pending_count": int(del_row["pending_count"] or 0),
            "audit_chain_valid": bool(chain["valid"]),
            "audit_entries_checked": int(chain["entries_checked"]),
            "audit_head_hash": chain["head_hash"],
        }


__all__ = [
    "AUDIT_DOMAIN",
    "VALID_DELIVERY_STATUSES",
    "WebhookDispatcher",
    "sign_webhook_payload",
    "validate_webhook_url",
    "verify_webhook_signature",
]
