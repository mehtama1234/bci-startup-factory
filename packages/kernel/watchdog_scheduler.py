"""Continuous Compliance & Security Drift Watchdog for Startup Factory.

Runs fleet-wide compliance sweeps across all 68 startup apps by composing:
- ``cli.fleet_audit.run_fleet_audit``
- ``cli.fleet_security_scan.run_security_scan``
- ``packages.kernel.cloud_launch_readiness.run_cloud_preflight``

Persists sweep history in SQLite, appends tamper-evident SHA-256 hash-chained
records to ``AuditLedger``, detects regressions against prior baselines via
``detect_drift``, and dispatches HMAC-signed alerts via ``WebhookDispatcher``.

Zero external dependencies (Python 3 stdlib only).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .ledger import AuditLedger

FACTORY_ROOT = Path(__file__).resolve().parents[2]
AUDIT_DOMAIN = "compliance_watchdog"
DEFAULT_WATCHDOG_HMAC_SECRET = "startup-factory-watchdog-v1"
WATCHDOG_HMAC_ENV_VAR = "SF_WATCHDOG_HMAC_SECRET"

EVENT_DRIFT_DETECTED = "compliance.drift_detected"
EVENT_SWEEP_PASSED = "compliance.sweep_passed"


def _resolve_db_path(db_path: str | Path | None) -> str:
    if db_path is not None:
        raw = str(db_path).strip()
        return raw or ":memory:"
    sf_data_dir = os.environ.get("SF_DATA_DIR", "").strip()
    if sf_data_dir:
        return str(Path(sf_data_dir) / "watchdog_scheduler.sqlite")
    return ":memory:"


def _get_signing_secret(secret: Optional[str] = None) -> str:
    raw = (
        secret
        if secret is not None
        else os.environ.get(WATCHDOG_HMAC_ENV_VAR, DEFAULT_WATCHDOG_HMAC_SECRET)
    )
    cleaned = str(raw).strip()
    if not cleaned:
        raise ValueError("signing_secret must be non-empty")
    return cleaned


def _canonical_sweep_bytes(record: Dict[str, Any]) -> bytes:
    payload = {
        k: v
        for k, v in record.items()
        if k not in ("hmac_sha256", "audit_entry_hash")
    }
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")


def compute_sweep_hmac(record: Dict[str, Any], secret: Optional[str] = None) -> str:
    """Compute HMAC-SHA256 hex digest over a canonical sweep record."""
    key = _get_signing_secret(secret).encode("utf-8")
    return hmac.new(key, _canonical_sweep_bytes(record), hashlib.sha256).hexdigest()


def verify_sweep_hmac(record: Dict[str, Any], secret: Optional[str] = None) -> bool:
    """Verify ``record['hmac_sha256']`` in constant time."""
    if not isinstance(record, dict):
        return False
    claimed = record.get("hmac_sha256")
    if not isinstance(claimed, str) or len(claimed) != 64:
        return False
    try:
        expected = compute_sweep_hmac(record, secret=secret)
    except ValueError:
        return False
    return hmac.compare_digest(expected, claimed)


def detect_drift(
    previous_snapshot: dict | None,
    current_snapshot: dict,
) -> Dict[str, Any]:
    """Compare ``current_snapshot`` against ``previous_snapshot`` for regressions.

    Monitored metrics:
    - ``critical_findings_count`` (critical if it increases and > 0)
    - ``partial_count`` (critical if it increases)
    - ``cloud_preflight_passed`` (critical if it drops)
    - ``ready_count`` (warning if it drops)
    - ``avg_readiness_score`` (warning if it drops)

    Returns:
        ``{"drift_detected": bool, "severity": "none"|"warning"|"critical", "reasons": list[str]}``
    """
    if previous_snapshot is None:
        return {
            "drift_detected": False,
            "severity": "none",
            "reasons": [],
        }

    reasons: List[str] = []
    has_critical = False
    has_warning = False

    prev_crit = int(previous_snapshot.get("critical_findings_count", 0))
    curr_crit = int(current_snapshot.get("critical_findings_count", 0))
    if curr_crit > prev_crit and curr_crit > 0:
        has_critical = True
        reasons.append(
            f"critical_findings_count increased from {prev_crit} to {curr_crit}"
        )

    prev_partial = int(previous_snapshot.get("partial_count", 0))
    curr_partial = int(current_snapshot.get("partial_count", 0))
    if curr_partial > prev_partial:
        has_critical = True
        reasons.append(
            f"partial_count increased from {prev_partial} to {curr_partial}"
        )

    prev_cloud = int(previous_snapshot.get("cloud_preflight_passed", 0))
    curr_cloud = int(current_snapshot.get("cloud_preflight_passed", 0))
    if curr_cloud < prev_cloud:
        has_critical = True
        reasons.append(
            f"cloud_preflight_passed dropped from {prev_cloud} to {curr_cloud}"
        )

    prev_ready = int(previous_snapshot.get("ready_count", 0))
    curr_ready = int(current_snapshot.get("ready_count", 0))
    if curr_ready < prev_ready:
        has_warning = True
        reasons.append(
            f"ready_count dropped from {prev_ready} to {curr_ready}"
        )

    prev_score = float(previous_snapshot.get("avg_readiness_score", 0.0))
    curr_score = float(current_snapshot.get("avg_readiness_score", 0.0))
    if curr_score < prev_score - 1e-9:
        has_warning = True
        reasons.append(
            f"avg_readiness_score dropped from {prev_score:.4f} to {curr_score:.4f}"
        )

    if has_critical:
        severity = "critical"
    elif has_warning:
        severity = "warning"
    else:
        severity = "none"

    return {
        "drift_detected": bool(reasons),
        "severity": severity,
        "reasons": reasons,
    }


def _collect_live_snapshot(repo_root: Path) -> Dict[str, Any]:
    """Execute fleet audit, security scan, and cloud preflight against ``repo_root``."""
    root_str = str(FACTORY_ROOT)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)

    from cli.fleet_audit import run_fleet_audit
    from cli.fleet_security_scan import run_security_scan
    from packages.kernel.cloud_launch_readiness import run_cloud_preflight

    audit = run_fleet_audit(repo_root=repo_root)
    security = run_security_scan(repo_root=repo_root)
    cloud = run_cloud_preflight(repo_root=repo_root)

    return {
        "total_apps": int(audit["total_apps"]),
        "ready_count": int(audit["ready_count"]),
        "partial_count": int(audit["partial_count"]),
        "avg_readiness_score": float(audit["avg_readiness_score"]),
        "critical_findings_count": int(security["critical_findings_count"]),
        "security_verdict": str(security["verdict"]),
        "cloud_preflight_passed": int(cloud["passed_checks"]),
        "cloud_preflight_total": int(cloud["total_checks"]),
        "cloud_preflight_verdict": str(cloud["verdict"]),
        "audit_hmac_sha256": str(audit.get("hmac_sha256", "")),
        "security_hmac_sha256": str(security.get("hmac_sha256", "")),
        "cloud_hmac_sha256": str(cloud.get("hmac_sha256", "")),
    }


class WatchdogService:
    """SQLite-backed Continuous Compliance & Security Drift Watchdog."""

    def __init__(
        self,
        db_path: str | Path | None = None,
        repo_root: Path | None = None,
        webhook_dispatcher: Any | None = None,
        alert_tenant: str = "factory-ops",
        *,
        signing_secret: Optional[str] = None,
    ) -> None:
        resolved = _resolve_db_path(db_path)
        if resolved != ":memory:":
            Path(resolved).parent.mkdir(parents=True, exist_ok=True)
        self._db_path = resolved
        self._repo_root = (
            Path(repo_root).resolve() if repo_root is not None else FACTORY_ROOT
        )
        self._webhook_dispatcher = webhook_dispatcher
        self._alert_tenant = str(alert_tenant or "factory-ops").strip() or "factory-ops"
        self._signing_secret = _get_signing_secret(signing_secret)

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
            signing_secret=self._signing_secret,
        )
        self._init_schema()

    def __enter__(self) -> "WatchdogService":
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
            raise RuntimeError("WatchdogService is closed")
        return self._conn

    def _init_schema(self) -> None:
        with self._lock:
            conn = self._require_conn()
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS watchdog_sweeps (
                    sweep_id TEXT PRIMARY KEY,
                    ran_at TEXT NOT NULL,
                    verdict TEXT NOT NULL,
                    drift_detected INTEGER NOT NULL,
                    severity TEXT NOT NULL,
                    snapshot_json TEXT NOT NULL,
                    drift_json TEXT NOT NULL,
                    webhooks_notified INTEGER NOT NULL DEFAULT 0,
                    hmac_sha256 TEXT NOT NULL
                )
                """
            )
            conn.commit()

    @staticmethod
    def _row_to_sweep(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "sweep_id": row["sweep_id"],
            "ran_at": row["ran_at"],
            "verdict": row["verdict"],
            "drift_detected": bool(row["drift_detected"]),
            "severity": row["severity"],
            "snapshot": json.loads(row["snapshot_json"]),
            "drift": json.loads(row["drift_json"]),
            "webhooks_notified": int(row["webhooks_notified"]),
            "hmac_sha256": row["hmac_sha256"],
        }

    def _get_latest_sweep_locked(self) -> Optional[Dict[str, Any]]:
        conn = self._require_conn()
        row = conn.execute(
            "SELECT * FROM watchdog_sweeps ORDER BY rowid DESC LIMIT 1"
        ).fetchone()
        return self._row_to_sweep(row) if row is not None else None

    def run_sweep(
        self,
        *,
        snapshot_override: dict | None = None,
    ) -> Dict[str, Any]:
        """Execute a compliance sweep, detect drift, emit webhooks, and persist."""
        with self._lock:
            previous_sweep = self._get_latest_sweep_locked()
        previous_snapshot = (
            previous_sweep["snapshot"] if previous_sweep is not None else None
        )

        if snapshot_override is None:
            snapshot = _collect_live_snapshot(self._repo_root)
        else:
            if not isinstance(snapshot_override, dict):
                raise ValueError("snapshot_override must be a dict or None")
            base: Dict[str, Any] = (
                dict(previous_snapshot)
                if previous_snapshot is not None
                else {
                    "total_apps": 0,
                    "ready_count": 0,
                    "partial_count": 0,
                    "avg_readiness_score": 0.0,
                    "critical_findings_count": 0,
                    "cloud_preflight_passed": 0,
                    "cloud_preflight_total": 0,
                }
            )
            base.update(snapshot_override)
            snapshot = base

        drift = detect_drift(previous_snapshot, snapshot)

        if drift["drift_detected"]:
            verdict = "FAIL" if drift["severity"] == "critical" else "WARN"
        else:
            crit = int(snapshot.get("critical_findings_count", 0))
            partial = int(snapshot.get("partial_count", 0))
            cloud_passed = int(snapshot.get("cloud_preflight_passed", 0))
            cloud_total = int(snapshot.get("cloud_preflight_total", cloud_passed))
            verdict = (
                "PASS"
                if (crit == 0 and partial == 0 and cloud_passed >= cloud_total)
                else "FAIL"
            )

        sweep_id = f"swp_{secrets.token_hex(8)}"
        ran_at = datetime.now(timezone.utc).isoformat()

        webhooks_notified = 0
        if self._webhook_dispatcher is not None:
            event_type = (
                EVENT_DRIFT_DETECTED
                if drift["drift_detected"]
                else EVENT_SWEEP_PASSED
            )
            event_payload = {
                "sweep_id": sweep_id,
                "ran_at": ran_at,
                "verdict": verdict,
                "drift_detected": drift["drift_detected"],
                "severity": drift["severity"],
                "reasons": drift["reasons"],
                "snapshot": snapshot,
            }
            deliveries = self._webhook_dispatcher.emit_event(
                self._alert_tenant,
                event_type,
                event_payload,
            )
            webhooks_notified = len(deliveries) if deliveries else 0

        record: Dict[str, Any] = {
            "sweep_id": sweep_id,
            "ran_at": ran_at,
            "verdict": verdict,
            "drift_detected": bool(drift["drift_detected"]),
            "severity": drift["severity"],
            "snapshot": snapshot,
            "drift": drift,
            "webhooks_notified": webhooks_notified,
        }
        hmac_sig = compute_sweep_hmac(record, secret=self._signing_secret)
        record["hmac_sha256"] = hmac_sig

        snapshot_json = json.dumps(snapshot, sort_keys=True, separators=(",", ":"))
        drift_json = json.dumps(drift, sort_keys=True, separators=(",", ":"))

        with self._lock:
            conn = self._require_conn()
            conn.execute(
                """
                INSERT INTO watchdog_sweeps
                    (sweep_id, ran_at, verdict, drift_detected, severity,
                     snapshot_json, drift_json, webhooks_notified, hmac_sha256)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sweep_id,
                    ran_at,
                    verdict,
                    1 if drift["drift_detected"] else 0,
                    drift["severity"],
                    snapshot_json,
                    drift_json,
                    webhooks_notified,
                    hmac_sig,
                ),
            )
            conn.commit()

        audit_action = (
            "watchdog.drift_detected"
            if drift["drift_detected"]
            else "watchdog.sweep_passed"
        )
        entry = self.ledger.append(
            tenant_id=self._alert_tenant,
            domain=AUDIT_DOMAIN,
            actor="watchdog_scheduler",
            action=audit_action,
            resource_id=sweep_id,
            payload={
                "verdict": verdict,
                "drift_detected": drift["drift_detected"],
                "severity": drift["severity"],
                "reasons": drift["reasons"],
                "webhooks_notified": webhooks_notified,
                "hmac_sha256": hmac_sig,
            },
        )
        record["audit_entry_hash"] = entry.entry_hash
        return record

    def list_sweeps(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Return recent sweep records ordered newest-first."""
        safe_limit = max(1, int(limit))
        with self._lock:
            conn = self._require_conn()
            rows = conn.execute(
                "SELECT * FROM watchdog_sweeps ORDER BY rowid DESC LIMIT ?",
                (safe_limit,),
            ).fetchall()
        return [self._row_to_sweep(r) for r in rows]

    def get_status(self) -> Dict[str, Any]:
        """Return watchdog summary status including total sweeps, latest sweep, and audit chain validity."""
        with self._lock:
            conn = self._require_conn()
            count_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM watchdog_sweeps"
            ).fetchone()
            total_sweeps = int(count_row["cnt"]) if count_row is not None else 0
            latest_sweep = self._get_latest_sweep_locked()

        chain = self.ledger.verify_chain()
        return {
            "total_sweeps": total_sweeps,
            "latest_sweep": latest_sweep,
            "audit_chain_valid": bool(chain["valid"]),
            "audit_entries_checked": int(chain["entries_checked"]),
            "alert_tenant": self._alert_tenant,
        }
