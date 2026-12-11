"""Tamper-evident SHA-256 hash-chained Audit & Provenance Ledger (ws_05 pattern)."""
from __future__ import annotations

import hashlib
import hmac
import json
import sqlite3
import threading
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional


GENESIS_HASH = "0" * 64


@dataclass
class LedgerEntry:
    seq: int
    timestamp: float
    tenant_id: str
    domain: str
    actor: str
    action: str
    resource_id: str
    payload: Dict[str, Any]
    prev_hash: str
    entry_hash: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _compute_hash(
    seq: int,
    timestamp: float,
    tenant_id: str,
    domain: str,
    actor: str,
    action: str,
    resource_id: str,
    payload_json: str,
    prev_hash: str,
) -> str:
    canonical = json.dumps(
        [seq, round(timestamp, 6), tenant_id, domain, actor, action, resource_id, payload_json, prev_hash],
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


class AuditLedger:
    """Append-only SQLite-backed SHA-256 hash-chained ledger with HMAC export signing."""

    def __init__(self, db_path: str | Path = ":memory:", signing_secret: str = "factory-dev-hmac-key"):
        self._db_path = str(db_path)
        self._secret = signing_secret.encode("utf-8")
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_ledger (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    tenant_id TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    action TEXT NOT NULL,
                    resource_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    prev_hash TEXT NOT NULL,
                    entry_hash TEXT NOT NULL
                )
                """
            )
            self._conn.commit()

    def append(
        self,
        tenant_id: str,
        domain: str,
        actor: str,
        action: str,
        resource_id: str,
        payload: Dict[str, Any],
    ) -> LedgerEntry:
        with self._lock:
            row = self._conn.execute(
                "SELECT seq, entry_hash FROM audit_ledger ORDER BY seq DESC LIMIT 1"
            ).fetchone()
            prev_hash = row["entry_hash"] if row else GENESIS_HASH
            next_seq = (row["seq"] + 1) if row else 1
            ts = round(time.time(), 6)
            payload_json = json.dumps(payload, separators=(",", ":"), sort_keys=True)
            entry_hash = _compute_hash(
                next_seq, ts, tenant_id, domain, actor, action, resource_id, payload_json, prev_hash
            )
            self._conn.execute(
                """
                INSERT INTO audit_ledger
                    (seq, timestamp, tenant_id, domain, actor, action, resource_id, payload_json, prev_hash, entry_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (next_seq, ts, tenant_id, domain, actor, action, resource_id, payload_json, prev_hash, entry_hash),
            )
            self._conn.commit()
            return LedgerEntry(
                seq=next_seq,
                timestamp=ts,
                tenant_id=tenant_id,
                domain=domain,
                actor=actor,
                action=action,
                resource_id=resource_id,
                payload=payload,
                prev_hash=prev_hash,
                entry_hash=entry_hash,
            )

    def list_entries(
        self,
        tenant_id: Optional[str] = None,
        domain: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        clauses = []
        params: List[Any] = []
        if tenant_id:
            clauses.append("tenant_id = ?")
            params.append(tenant_id)
        if domain:
            clauses.append("domain = ?")
            params.append(domain)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT * FROM audit_ledger {where} ORDER BY seq DESC LIMIT ?"
        params.append(limit)
        with self._lock:
            rows = self._conn.execute(sql, params).fetchall()
        out = []
        for r in rows:
            out.append(
                {
                    "seq": r["seq"],
                    "timestamp": r["timestamp"],
                    "tenant_id": r["tenant_id"],
                    "domain": r["domain"],
                    "actor": r["actor"],
                    "action": r["action"],
                    "resource_id": r["resource_id"],
                    "payload": json.loads(r["payload_json"]),
                    "prev_hash": r["prev_hash"],
                    "entry_hash": r["entry_hash"],
                }
            )
        return out

    def verify_chain(self, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM audit_ledger ORDER BY seq ASC").fetchall()
        expected_prev = GENESIS_HASH
        head_hash = GENESIS_HASH
        tenant_entries = 0
        tenant_head = GENESIS_HASH
        for r in rows:
            if not hmac.compare_digest(r["prev_hash"], expected_prev):
                return {
                    "valid": False,
                    "entries_checked": r["seq"],
                    "failed_seq": r["seq"],
                    "reason": "prev_hash_mismatch",
                    "head_hash": head_hash,
                }
            recomputed = _compute_hash(
                r["seq"],
                r["timestamp"],
                r["tenant_id"],
                r["domain"],
                r["actor"],
                r["action"],
                r["resource_id"],
                r["payload_json"],
                r["prev_hash"],
            )
            if not hmac.compare_digest(r["entry_hash"], recomputed):
                return {
                    "valid": False,
                    "entries_checked": r["seq"],
                    "failed_seq": r["seq"],
                    "reason": "entry_hash_mismatch",
                    "head_hash": head_hash,
                }
            expected_prev = r["entry_hash"]
            head_hash = r["entry_hash"]
            if tenant_id is not None and r["tenant_id"] == tenant_id:
                tenant_entries += 1
                tenant_head = r["entry_hash"]
        if tenant_id is not None:
            return {
                "valid": True,
                "entries_checked": tenant_entries,
                "failed_seq": None,
                "reason": None,
                "head_hash": tenant_head,
            }
        return {
            "valid": True,
            "entries_checked": len(rows),
            "failed_seq": None,
            "reason": None,
            "head_hash": head_hash,
        }

    def sign_export(self, tenant_id: Optional[str] = None, domain: Optional[str] = None) -> Dict[str, Any]:
        entries = list(reversed(self.list_entries(tenant_id=tenant_id, domain=domain, limit=10000)))
        verification = self.verify_chain(tenant_id=tenant_id)
        body = {
            "exported_at": round(time.time(), 3),
            "tenant_id": tenant_id or "all",
            "domain": domain or "all",
            "chain_verification": verification,
            "entries": entries,
        }
        canonical = json.dumps(body, separators=(",", ":"), sort_keys=True).encode("utf-8")
        sig = hmac.new(self._secret, canonical, hashlib.sha256).hexdigest()
        body["hmac_sha256"] = sig
        return body

    def close(self) -> None:
        with self._lock:
            self._conn.close()
