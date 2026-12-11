"""Unified Enterprise Governance & Cross-Startup Approval Hub Service.

Zero-external-dependency Python 3 stdlib module backed by SQLite (default in-memory
or ``SF_DATA_DIR/governance_hub.sqlite``) composing ``AuditLedger`` from
``packages.kernel``.

Enforces strict separation of duties (``proposer != approver``) server-side,
appends every submission and decision to the SHA-256 hash-chained audit ledger,
and exports HMAC-SHA256 signed compliance attestations.

Seeded rehearsal escalations are explicitly tagged ``rehearsal_fixture: True``
and ``REHEARSAL_FIXTURE_NOT_QUALITY_EVIDENCE``.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .ledger import AuditLedger

REHEARSAL_FIXTURE_TAG = "REHEARSAL_FIXTURE_NOT_QUALITY_EVIDENCE"

VALID_SEVERITIES = ("critical", "high", "medium", "low")
VALID_DECISIONS = ("approved", "rejected")
_SLUG_RE = re.compile(r"^[a-z][a-z0-9-]{1,48}$")


def _resolve_db_path(db_path: str | Path | None) -> str:
    if db_path is not None:
        raw = str(db_path).strip()
        return raw or ":memory:"
    sf_data_dir = os.environ.get("SF_DATA_DIR", "").strip()
    if sf_data_dir:
        return str(Path(sf_data_dir) / "governance_hub.sqlite")
    return ":memory:"


def _normalize_slug(slug: str, field_name: str = "app_slug") -> str:
    clean = str(slug or "").strip().lower()
    if not _SLUG_RE.match(clean):
        raise ValueError(
            f"Invalid {field_name} {slug!r}: must match ^[a-z][a-z0-9-]{{1,48}}$"
        )
    return clean


def _normalize_severity(severity: str) -> str:
    clean = str(severity or "").strip().lower()
    if clean not in VALID_SEVERITIES:
        allowed = ", ".join(VALID_SEVERITIES)
        raise ValueError(f"Invalid severity {severity!r}; expected one of: {allowed}")
    return clean


def _normalize_decision(decision: str) -> str:
    clean = str(decision or "").strip().lower()
    if clean not in VALID_DECISIONS:
        allowed = ", ".join(VALID_DECISIONS)
        raise ValueError(f"Invalid decision {decision!r}; expected one of: {allowed}")
    return clean


class GovernanceHubService:
    """SQLite-backed cross-startup escalation, dual-control approval, and attestation service."""

    def __init__(
        self,
        db_path: str | Path | None = None,
        signing_secret: Optional[str] = None,
    ) -> None:
        resolved = _resolve_db_path(db_path)
        if resolved != ":memory:":
            Path(resolved).parent.mkdir(parents=True, exist_ok=True)
        self._db_path = resolved
        secret_val = (
            signing_secret
            if signing_secret is not None
            else os.environ.get(
                "SF_GOVERNANCE_HMAC_SECRET",
                "factory-governance-hub-dev-hmac",
            )
        )
        if not str(secret_val).strip():
            raise ValueError("signing_secret must be non-empty")
        self._signing_secret = str(secret_val)
        self._lock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = sqlite3.connect(
            self._db_path,
            check_same_thread=False,
            timeout=15.0,
        )
        self._conn.row_factory = sqlite3.Row
        self.ledger = AuditLedger(
            db_path=self._db_path,
            signing_secret=self._signing_secret,
        )
        self._init_schema()
        self._seed_rehearsal_fixtures_if_empty()

    def _require_conn(self) -> sqlite3.Connection:
        if self._conn is None:
            raise RuntimeError("GovernanceHubService is closed")
        return self._conn

    def _init_schema(self) -> None:
        with self._lock:
            conn = self._require_conn()
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS governance_escalations (
                    id TEXT PRIMARY KEY,
                    app_slug TEXT NOT NULL,
                    title TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    proposer TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    reviewer TEXT NOT NULL DEFAULT '',
                    rationale TEXT NOT NULL DEFAULT '',
                    rehearsal_fixture INTEGER NOT NULL DEFAULT 0,
                    fixture_tag TEXT NOT NULL DEFAULT '',
                    created_at REAL NOT NULL,
                    decided_at REAL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_gov_status_created "
                "ON governance_escalations (status, created_at DESC)"
            )
            conn.commit()

    def _seed_rehearsal_fixtures_if_empty(self) -> None:
        with self._lock:
            conn = self._require_conn()
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM governance_escalations"
            ).fetchone()
            if row is not None and int(row["cnt"]) > 0:
                return

        fixtures = [
            {
                "escalation_id": "esc-rehearsal-001",
                "app_slug": "battery-bms-os",
                "title": "Pack Isolation Contactor Override Gate",
                "severity": "critical",
                "proposer": "bms-safety-engineer",
                "summary": (
                    "Cell module 4B reported an insulation resistance drop below 500 ohm/V "
                    "during high-rate thermal soak. Requesting secondary review before "
                    "clearing contactor latch for controlled discharge."
                ),
            },
            {
                "escalation_id": "esc-rehearsal-002",
                "app_slug": "treasury-kyb-os",
                "title": "OFAC 50% Rule Beneficial Ownership Match Hold",
                "severity": "critical",
                "proposer": "kyb-screening-analyst",
                "summary": (
                    "Aggregated indirect equity across two intermediate holding entities "
                    "crossed the 50% Office of Foreign Assets Control (OFAC) ownership "
                    "threshold. Wire settlement paused pending independent compliance sign-off."
                ),
            },
            {
                "escalation_id": "esc-rehearsal-003",
                "app_slug": "pharma-pv-os",
                "title": "FDA MedWatch 15-Day Expedited ICSR Release",
                "severity": "high",
                "proposer": "pv-case-specialist",
                "summary": (
                    "Serious unexpected adverse event narrative and MedDRA coding assembled "
                    "for Food and Drug Administration (FDA) 15-day expedited Individual Case "
                    "Safety Report (ICSR) submission. Requires independent qualified-person review."
                ),
            },
            {
                "escalation_id": "esc-rehearsal-004",
                "app_slug": "autonomous-fleet-os",
                "title": "ODD Envelope Boundary Wet-Pavement Expansion",
                "severity": "high",
                "proposer": "fleet-autonomy-lead",
                "summary": (
                    "Proposed Operational Design Domain (ODD) boundary update raises permitted "
                    "corridor speed from 35 km/h to 45 km/h under light rain telemetry after "
                    "closed-track braking verification. Requires independent safety sign-off."
                ),
            },
        ]

        for item in fixtures:
            self.submit_escalation(
                app_slug=item["app_slug"],
                title=item["title"],
                severity=item["severity"],
                proposer=item["proposer"],
                summary=item["summary"],
                rehearsal_fixture=True,
                escalation_id=item["escalation_id"],
            )

    def _hmac_hex(self, raw_bytes: bytes) -> str:
        return hmac.new(
            self._signing_secret.encode("utf-8"),
            raw_bytes,
            hashlib.sha256,
        ).hexdigest()

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": str(row["id"]),
            "app_slug": str(row["app_slug"]),
            "title": str(row["title"]),
            "severity": str(row["severity"]),
            "proposer": str(row["proposer"]),
            "summary": str(row["summary"]),
            "status": str(row["status"]),
            "reviewer": str(row["reviewer"]),
            "rationale": str(row["rationale"]),
            "rehearsal_fixture": bool(row["rehearsal_fixture"]),
            "fixture_tag": str(row["fixture_tag"]),
            "created_at": float(row["created_at"]),
            "decided_at": float(row["decided_at"]) if row["decided_at"] is not None else None,
        }

    def submit_escalation(
        self,
        app_slug: str,
        title: str,
        severity: str,
        proposer: str,
        summary: str,
        *,
        rehearsal_fixture: bool = False,
        escalation_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create a new pending governance escalation and append an audit ledger entry."""
        clean_app = _normalize_slug(app_slug, field_name="app_slug")
        clean_title = str(title or "").strip()
        if not clean_title:
            raise ValueError("title must be non-empty")
        clean_severity = _normalize_severity(severity)
        clean_proposer = str(proposer or "").strip()
        if not clean_proposer:
            raise ValueError("proposer must be non-empty")
        clean_summary = str(summary or "").strip()
        if not clean_summary:
            raise ValueError("summary must be non-empty")

        esc_id = str(escalation_id).strip() if escalation_id else f"esc-{secrets.token_hex(6)}"
        fixture_tag = REHEARSAL_FIXTURE_TAG if rehearsal_fixture else ""
        now = round(time.time(), 6)

        with self._lock:
            conn = self._require_conn()
            conn.execute(
                """
                INSERT INTO governance_escalations
                    (id, app_slug, title, severity, proposer, summary, status,
                     reviewer, rationale, rehearsal_fixture, fixture_tag, created_at, decided_at)
                VALUES (?, ?, ?, ?, ?, ?, 'pending', '', '', ?, ?, ?, NULL)
                """,
                (
                    esc_id,
                    clean_app,
                    clean_title,
                    clean_severity,
                    clean_proposer,
                    clean_summary,
                    1 if rehearsal_fixture else 0,
                    fixture_tag,
                    now,
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM governance_escalations WHERE id = ?",
                (esc_id,),
            ).fetchone()

        audit_entry = self.ledger.append(
            tenant_id=clean_app,
            domain="governance_hub",
            actor=clean_proposer,
            action="escalation_submitted",
            resource_id=esc_id,
            payload={
                "app_slug": clean_app,
                "title": clean_title,
                "severity": clean_severity,
                "proposer": clean_proposer,
                "rehearsal_fixture": bool(rehearsal_fixture),
                "fixture_tag": fixture_tag,
            },
        )

        result = self._row_to_dict(row)
        result["audit_entry_hash"] = audit_entry.entry_hash
        return result

    def decide_escalation(
        self,
        escalation_id: str,
        decision: str,
        reviewer: str,
        rationale: str = "",
    ) -> Dict[str, Any]:
        """Approve or reject a pending escalation with strict proposer != approver enforcement."""
        clean_id = str(escalation_id or "").strip()
        if not clean_id:
            raise ValueError("escalation_id must be non-empty")
        clean_decision = _normalize_decision(decision)
        clean_reviewer = str(reviewer or "").strip()
        if not clean_reviewer:
            raise ValueError("reviewer must be non-empty")
        clean_rationale = str(rationale or "").strip()

        with self._lock:
            conn = self._require_conn()
            row = conn.execute(
                "SELECT * FROM governance_escalations WHERE id = ?",
                (clean_id,),
            ).fetchone()
            if row is None:
                raise ValueError(f"Unknown escalation_id: {clean_id}")

            item = self._row_to_dict(row)
            if item["status"] != "pending":
                raise ValueError(
                    f"Escalation {clean_id} is already decided with status {item['status']!r}"
                )

            if clean_reviewer.lower() == item["proposer"].strip().lower():
                raise PermissionError("proposer_cannot_approve_own_escalation")

            now = round(time.time(), 6)
            conn.execute(
                """
                UPDATE governance_escalations
                SET status = ?, reviewer = ?, rationale = ?, decided_at = ?
                WHERE id = ?
                """,
                (clean_decision, clean_reviewer, clean_rationale, now, clean_id),
            )
            conn.commit()
            updated_row = conn.execute(
                "SELECT * FROM governance_escalations WHERE id = ?",
                (clean_id,),
            ).fetchone()

        audit_entry = self.ledger.append(
            tenant_id=item["app_slug"],
            domain="governance_hub",
            actor=clean_reviewer,
            action=f"escalation_{clean_decision}",
            resource_id=clean_id,
            payload={
                "escalation_id": clean_id,
                "app_slug": item["app_slug"],
                "decision": clean_decision,
                "proposer": item["proposer"],
                "reviewer": clean_reviewer,
                "rationale": clean_rationale,
                "proposer_approver_distinct": True,
                "rehearsal_fixture": item["rehearsal_fixture"],
                "fixture_tag": item["fixture_tag"],
            },
        )

        result = self._row_to_dict(updated_row)
        result["audit_entry_hash"] = audit_entry.entry_hash
        return result

    def list_overview(self) -> Dict[str, Any]:
        """Return governance KPIs, full escalation list, and recent audit chain entries."""
        with self._lock:
            conn = self._require_conn()
            rows = conn.execute(
                """
                SELECT * FROM governance_escalations
                ORDER BY
                    CASE status WHEN 'pending' THEN 0 ELSE 1 END ASC,
                    CASE severity
                        WHEN 'critical' THEN 0
                        WHEN 'high' THEN 1
                        WHEN 'medium' THEN 2
                        ELSE 3
                    END ASC,
                    created_at DESC,
                    id ASC
                """
            ).fetchall()

        escalations = [self._row_to_dict(r) for r in rows]
        pending_count = sum(1 for e in escalations if e["status"] == "pending")
        approved_count = sum(1 for e in escalations if e["status"] == "approved")
        rejected_count = sum(1 for e in escalations if e["status"] == "rejected")
        critical_pending_count = sum(
            1 for e in escalations if e["status"] == "pending" and e["severity"] == "critical"
        )

        chain = self.ledger.verify_chain()
        recent_audit_entries = self.ledger.list_entries(domain="governance_hub", limit=30)

        return {
            "generated_at": round(time.time(), 3),
            "kpis": {
                "total_escalations": len(escalations),
                "pending_count": pending_count,
                "approved_count": approved_count,
                "rejected_count": rejected_count,
                "critical_pending_count": critical_pending_count,
                "proposer_approver_enforced": True,
                "audit_chain_valid": bool(chain.get("valid")),
                "audit_entries_checked": int(chain.get("entries_checked", 0)),
                "audit_head_hash": str(chain.get("head_hash", "")),
            },
            "disclosure": {
                "rehearsal_fixture_tag": REHEARSAL_FIXTURE_TAG,
                "proposer_approver_enforced": True,
                "notice": (
                    "Seeded cross-startup escalations are rehearsal fixtures "
                    "(REHEARSAL_FIXTURE_NOT_QUALITY_EVIDENCE). Dual-control separation of "
                    "duties (proposer != approver) is enforced server-side on every decision."
                ),
            },
            "escalations": escalations,
            "recent_audit_entries": recent_audit_entries,
        }

    def export_compliance_attestation(self) -> Dict[str, Any]:
        """Export an HMAC-SHA256 signed JSON attestation of fleet governance posture."""
        overview = self.list_overview()
        kpis = overview["kpis"]
        escalations = overview["escalations"]

        rehearsal_count = sum(1 for e in escalations if e["rehearsal_fixture"])
        non_rehearsal_count = len(escalations) - rehearsal_count

        decision_summary: List[Dict[str, Any]] = [
            {
                "id": e["id"],
                "app_slug": e["app_slug"],
                "title": e["title"],
                "severity": e["severity"],
                "status": e["status"],
                "proposer": e["proposer"],
                "reviewer": e["reviewer"],
                "rationale": e["rationale"],
                "proposer_approver_distinct": (
                    e["reviewer"].strip().lower() != e["proposer"].strip().lower()
                    if e["reviewer"]
                    else None
                ),
                "rehearsal_fixture": e["rehearsal_fixture"],
                "fixture_tag": e["fixture_tag"],
                "decided_at": e["decided_at"],
            }
            for e in escalations
        ]

        attestation_body: Dict[str, Any] = {
            "attestation_version": "1.0",
            "exported_at": round(time.time(), 3),
            "rehearsal_fixture_tag": REHEARSAL_FIXTURE_TAG,
            "governance_posture": {
                "proposer_approver_enforced": True,
                "total_escalations": kpis["total_escalations"],
                "pending_count": kpis["pending_count"],
                "approved_count": kpis["approved_count"],
                "rejected_count": kpis["rejected_count"],
                "critical_pending_count": kpis["critical_pending_count"],
                "rehearsal_fixture_count": rehearsal_count,
                "non_rehearsal_count": non_rehearsal_count,
            },
            "audit_chain": {
                "valid": kpis["audit_chain_valid"],
                "entries_checked": kpis["audit_entries_checked"],
                "head_hash": kpis["audit_head_hash"],
            },
            "decisions": decision_summary,
        }

        canonical = json.dumps(
            attestation_body, separators=(",", ":"), sort_keys=True
        ).encode("utf-8")
        signature = self._hmac_hex(canonical)

        return {
            "attestation": attestation_body,
            "signature_algorithm": "HMAC-SHA256",
            "hmac_sha256": signature,
        }

    def verify_compliance_attestation(self, doc: Dict[str, Any]) -> bool:
        """Verify an exported governance attestation's HMAC-SHA256 signature in constant time."""
        if not isinstance(doc, dict):
            return False
        body = doc.get("attestation")
        provided_sig = doc.get("hmac_sha256")
        if not isinstance(body, dict) or not isinstance(provided_sig, str) or not provided_sig:
            return False
        canonical = json.dumps(body, separators=(",", ":"), sort_keys=True).encode("utf-8")
        expected = self._hmac_hex(canonical)
        return hmac.compare_digest(expected, provided_sig)

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None
        self.ledger.close()
