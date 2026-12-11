"""PostgreSQL 17 NOBYPASSRLS multi-tenant stores with seamless SQLite fallback."""
from __future__ import annotations

import hashlib
import hmac
import importlib
import json
import os
import threading
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

from .hitl import HitlItem
from .ledger import AuditLedger, GENESIS_HASH, LedgerEntry, _compute_hash
from .shadow import ShadowComparison


def _load_pg_driver() -> Tuple[Optional[str], Optional[Any]]:
    """Return ('psycopg', mod) or ('psycopg2', mod) if installed, else (None, None)."""
    for name in ("psycopg", "psycopg2"):
        try:
            mod = importlib.import_module(name)
            return name, mod
        except ImportError:
            continue
    return None, None


def _normalize_payload_json(raw_payload: Any) -> Tuple[Dict[str, Any], str]:
    if raw_payload is None:
        return {}, "{}"
    if isinstance(raw_payload, (dict, list)):
        canonical = json.dumps(raw_payload, separators=(",", ":"), sort_keys=True)
        return dict(raw_payload) if isinstance(raw_payload, dict) else {"value": raw_payload}, canonical
    if isinstance(raw_payload, (bytes, bytearray)):
        raw_payload = raw_payload.decode("utf-8")
    if isinstance(raw_payload, str):
        parsed = json.loads(raw_payload)
        canonical = json.dumps(parsed, separators=(",", ":"), sort_keys=True)
        return parsed, canonical
    raise ValueError(f"Unsupported payload_json type: {type(raw_payload).__name__}")


def _coerce_epoch_timestamp(
    epoch_val: Any,
    iso_val: Any = None,
    fallback: Optional[float] = None,
) -> float:
    for candidate in (epoch_val, iso_val):
        if candidate is None or candidate == "":
            continue
        if isinstance(candidate, (int, float)) and not isinstance(candidate, bool):
            return float(candidate)
        if isinstance(candidate, str):
            raw = candidate.strip()
            if not raw:
                continue
            try:
                return float(raw)
            except ValueError:
                pass
            try:
                iso_norm = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
                dt = datetime.fromisoformat(iso_norm)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return round(dt.timestamp(), 6)
            except ValueError:
                continue
    return float(fallback) if fallback is not None else round(time.time(), 6)


class _PgBaseStore:
    """Shared connection management and transaction-local PostgreSQL RLS binding."""

    def __init__(
        self,
        database_url: str,
        *,
        default_tenant_id: Optional[str] = None,
        conn_factory: Optional[Callable[[str], Any]] = None,
    ) -> None:
        if not database_url or not str(database_url).strip():
            raise ValueError("database_url must be non-empty")
        self._database_url = str(database_url).strip()
        self._default_tenant_id = default_tenant_id.strip() if default_tenant_id else None
        self._lock = threading.Lock()
        self._conn_factory = conn_factory

        if conn_factory is not None:
            self._driver_name = "custom"
            self._driver = None
        else:
            driver_name, driver = _load_pg_driver()
            if driver is None or driver_name is None:
                raise RuntimeError(
                    "PostgreSQL driver not installed: install 'psycopg' or 'psycopg2' "
                    "to use Postgres stores"
                )
            self._driver_name = driver_name
            self._driver = driver

        self._conn: Any = None

    @staticmethod
    def rls_set_local_sql(tenant_id: str) -> Tuple[str, Tuple[str]]:
        """Return the transaction-local PostgreSQL RLS SET LOCAL statement and params."""
        cleaned = (tenant_id or "").strip()
        if not cleaned:
            raise ValueError("tenant_id must be non-empty for PostgreSQL RLS session binding")
        return ("SET LOCAL app.tenant_id = %s", (cleaned,))

    @staticmethod
    def rls_session_statements(
        tenant_id: str,
        actor_role: str = "reviewer",
    ) -> List[Tuple[str, Tuple[str]]]:
        """Return all transaction-local SET LOCAL RLS statements for a session."""
        cleaned_tenant = (tenant_id or "").strip()
        if not cleaned_tenant:
            raise ValueError("tenant_id must be non-empty for PostgreSQL RLS session binding")
        cleaned_role = (actor_role or "reviewer").strip().lower() or "reviewer"
        return [
            ("SET LOCAL app.tenant_id = %s", (cleaned_tenant,)),
            ("SET LOCAL app.actor_role = %s", (cleaned_role,)),
        ]

    def _get_conn(self) -> Any:
        if self._conn is None or getattr(self._conn, "closed", False):
            if self._conn_factory is not None:
                self._conn = self._conn_factory(self._database_url)
            else:
                self._conn = self._driver.connect(self._database_url)
                if hasattr(self._conn, "autocommit"):
                    self._conn.autocommit = False
        return self._conn

    def _apply_rls_local(self, cur: Any, tenant_id: str) -> None:
        sql_str, params = self.rls_set_local_sql(tenant_id)
        if self._driver_name == "psycopg":
            pg_sql = importlib.import_module("psycopg.sql")
            stmt = pg_sql.SQL("SET LOCAL app.tenant_id = {}").format(pg_sql.Literal(params[0]))
            cur.execute(stmt)
        else:
            cur.execute(sql_str, params)

    @contextmanager
    def _tenant_tx(self, tenant_id: str) -> Iterator[Any]:
        with self._lock:
            conn = self._get_conn()
            cur = conn.cursor()
            try:
                self._apply_rls_local(cur, tenant_id)
                yield cur
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                cur.close()

    def _resolve_tenant(self, tenant_id: Optional[str]) -> str:
        resolved = (tenant_id or self._default_tenant_id or "").strip()
        if not resolved:
            raise ValueError("tenant_id is required for RLS-scoped PostgreSQL operation")
        return resolved

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                try:
                    self._conn.close()
                finally:
                    self._conn = None


class PostgresAuditStore(_PgBaseStore):
    """PostgreSQL 17 RLS-enforced (NOBYPASSRLS) AuditLedger implementation.

    Matches ``AuditLedger``'s public interface (``append``, ``list_entries``,
    ``verify_chain``, ``sign_export``, ``close``) and binds ``SET LOCAL app.tenant_id``
    inside every transaction against ``deploy/init-rls.sql``.
    """

    def __init__(
        self,
        database_url: str,
        signing_secret: str = "factory-dev-hmac-key",
        *,
        default_tenant_id: Optional[str] = None,
        conn_factory: Optional[Callable[[str], Any]] = None,
    ) -> None:
        super().__init__(
            database_url,
            default_tenant_id=default_tenant_id,
            conn_factory=conn_factory,
        )
        self._secret = signing_secret.encode("utf-8")

    def append(
        self,
        tenant_id: str,
        domain: str,
        actor: str,
        action: str,
        resource_id: str,
        payload: Dict[str, Any],
    ) -> LedgerEntry:
        resolved_tenant = self._resolve_tenant(tenant_id)
        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (resolved_tenant,))
            cur.execute(
                "SELECT seq, entry_hash FROM audit_ledger ORDER BY seq DESC LIMIT 1"
            )
            row = cur.fetchone()
            prev_hash = str(row[1]).strip() if row else GENESIS_HASH

            cur.execute("SELECT nextval('audit_ledger_seq_seq')")
            seq_row = cur.fetchone()
            next_seq = int(seq_row[0]) if seq_row else ((int(row[0]) + 1) if row else 1)

            ts = round(time.time(), 6)
            payload_json = json.dumps(payload, separators=(",", ":"), sort_keys=True)
            entry_hash = _compute_hash(
                next_seq,
                ts,
                resolved_tenant,
                domain,
                actor,
                action,
                resource_id,
                payload_json,
                prev_hash,
            )
            cur.execute(
                """
                INSERT INTO audit_ledger
                    (seq, timestamp, tenant_id, domain, actor, action, resource_id, payload_json, prev_hash, entry_hash)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s)
                """,
                (
                    next_seq,
                    ts,
                    resolved_tenant,
                    domain,
                    actor,
                    action,
                    resource_id,
                    payload_json,
                    prev_hash,
                    entry_hash,
                ),
            )
            return LedgerEntry(
                seq=next_seq,
                timestamp=ts,
                tenant_id=resolved_tenant,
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
        resolved_tenant = self._resolve_tenant(tenant_id)
        clauses = ["tenant_id = %s"]
        params: List[Any] = [resolved_tenant]
        if domain:
            clauses.append("domain = %s")
            params.append(domain)
        where = f"WHERE {' AND '.join(clauses)}"
        sql = (
            "SELECT seq, timestamp, tenant_id, domain, actor, action, resource_id, "
            f"payload_json, prev_hash, entry_hash FROM audit_ledger {where} "
            "ORDER BY seq DESC LIMIT %s"
        )
        params.append(limit)

        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(sql, tuple(params))
            rows = cur.fetchall()

        out: List[Dict[str, Any]] = []
        for r in rows:
            payload_dict, _ = _normalize_payload_json(r[7])
            out.append(
                {
                    "seq": int(r[0]),
                    "timestamp": float(r[1]),
                    "tenant_id": str(r[2]),
                    "domain": str(r[3]),
                    "actor": str(r[4]),
                    "action": str(r[5]),
                    "resource_id": str(r[6]),
                    "payload": payload_dict,
                    "prev_hash": str(r[8]).strip(),
                    "entry_hash": str(r[9]).strip(),
                }
            )
        return out

    def verify_chain(self, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        resolved_tenant = self._resolve_tenant(tenant_id)
        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(
                "SELECT seq, timestamp, tenant_id, domain, actor, action, resource_id, "
                "payload_json, prev_hash, entry_hash FROM audit_ledger ORDER BY seq ASC"
            )
            rows = cur.fetchall()

        expected_prev = GENESIS_HASH
        head_hash = GENESIS_HASH
        for r in rows:
            seq = int(r[0])
            ts = float(r[1])
            row_tenant = str(r[2])
            domain = str(r[3])
            actor = str(r[4])
            action = str(r[5])
            resource_id = str(r[6])
            _, payload_json = _normalize_payload_json(r[7])
            prev_hash = str(r[8]).strip()
            entry_hash = str(r[9]).strip()

            if not hmac.compare_digest(prev_hash, expected_prev):
                return {
                    "valid": False,
                    "entries_checked": seq,
                    "failed_seq": seq,
                    "reason": "prev_hash_mismatch",
                    "head_hash": head_hash,
                }
            recomputed = _compute_hash(
                seq,
                ts,
                row_tenant,
                domain,
                actor,
                action,
                resource_id,
                payload_json,
                prev_hash,
            )
            if not hmac.compare_digest(entry_hash, recomputed):
                return {
                    "valid": False,
                    "entries_checked": seq,
                    "failed_seq": seq,
                    "reason": "entry_hash_mismatch",
                    "head_hash": head_hash,
                }
            expected_prev = entry_hash
            head_hash = entry_hash

        return {
            "valid": True,
            "entries_checked": len(rows),
            "failed_seq": None,
            "reason": None,
            "head_hash": head_hash,
        }

    def sign_export(
        self,
        tenant_id: Optional[str] = None,
        domain: Optional[str] = None,
    ) -> Dict[str, Any]:
        resolved_tenant = self._resolve_tenant(tenant_id)
        entries = list(reversed(self.list_entries(tenant_id=resolved_tenant, domain=domain, limit=10000)))
        verification = self.verify_chain(tenant_id=resolved_tenant)
        body: Dict[str, Any] = {
            "exported_at": round(time.time(), 3),
            "tenant_id": resolved_tenant,
            "domain": domain or "all",
            "chain_verification": verification,
            "entries": entries,
        }
        canonical = json.dumps(body, separators=(",", ":"), sort_keys=True).encode("utf-8")
        sig = hmac.new(self._secret, canonical, hashlib.sha256).hexdigest()
        body["hmac_sha256"] = sig
        return body


class PostgresHitlStore(_PgBaseStore):
    """PostgreSQL 17 RLS-enforced Human-in-the-Loop queue backed by `hitl_queue`."""

    @staticmethod
    def _row_to_item(row: Tuple[Any, ...]) -> HitlItem:
        payload_dict, _ = _normalize_payload_json(row[10])
        return HitlItem(
            item_id=str(row[0]),
            tenant_id=str(row[1]),
            domain=str(row[2]),
            title=str(row[3]),
            summary=str(row[4]),
            severity=str(row[5]),
            confidence=float(row[6]),
            status=str(row[7]),
            created_at=float(row[8]),
            sla_seconds=int(row[9]),
            payload=payload_dict,
            decided_by=str(row[11]) if row[11] is not None else None,
            decided_at=float(row[12]) if row[12] is not None else None,
            decision_note=str(row[13]) if row[13] is not None else None,
        )

    def enqueue(
        self,
        tenant_id: str,
        domain: str,
        title: str,
        summary: str,
        severity: str = "medium",
        confidence: float = 0.75,
        sla_seconds: int = 300,
        payload: Optional[Dict[str, Any]] = None,
        item_id: Optional[str] = None,
        initial_status: str = "pending",
    ) -> HitlItem:
        resolved_tenant = self._resolve_tenant(tenant_id)
        iid = item_id or f"hitl-{uuid.uuid4().hex[:8]}"
        created_at = round(time.time(), 3)
        conf = round(float(confidence), 4)
        sla = int(sla_seconds)
        payload_dict = dict(payload or {})
        payload_json = json.dumps(payload_dict, separators=(",", ":"), sort_keys=True)

        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(
                """
                INSERT INTO hitl_queue
                    (item_id, tenant_id, domain, title, summary, severity, confidence, status, created_at, sla_seconds, payload_json)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
                """,
                (
                    iid,
                    resolved_tenant,
                    domain,
                    title,
                    summary,
                    severity,
                    conf,
                    initial_status,
                    created_at,
                    sla,
                    payload_json,
                ),
            )
        return HitlItem(
            item_id=iid,
            tenant_id=resolved_tenant,
            domain=domain,
            title=title,
            summary=summary,
            severity=severity,
            confidence=conf,
            status=initial_status,
            created_at=created_at,
            sla_seconds=sla,
            payload=payload_dict,
        )

    def decide(
        self,
        item_id: str,
        new_status: str,
        actor: str,
        note: str = "",
        *,
        tenant_id: Optional[str] = None,
    ) -> Optional[HitlItem]:
        resolved_tenant = self._resolve_tenant(tenant_id)
        decided_at = round(time.time(), 3)
        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(
                """
                UPDATE hitl_queue
                SET status = %s, decided_by = %s, decided_at = %s, decision_note = %s
                WHERE item_id = %s AND tenant_id = %s
                """,
                (new_status, actor, decided_at, note, item_id, resolved_tenant),
            )
            cur.execute(
                """
                SELECT item_id, tenant_id, domain, title, summary, severity, confidence,
                       status, created_at, sla_seconds, payload_json, decided_by, decided_at, decision_note
                FROM hitl_queue
                WHERE item_id = %s AND tenant_id = %s
                """,
                (item_id, resolved_tenant),
            )
            row = cur.fetchone()
        return self._row_to_item(row) if row else None

    def get(self, item_id: str, *, tenant_id: Optional[str] = None) -> Optional[HitlItem]:
        resolved_tenant = self._resolve_tenant(tenant_id)
        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(
                """
                SELECT item_id, tenant_id, domain, title, summary, severity, confidence,
                       status, created_at, sla_seconds, payload_json, decided_by, decided_at, decision_note
                FROM hitl_queue
                WHERE item_id = %s AND tenant_id = %s
                """,
                (item_id, resolved_tenant),
            )
            row = cur.fetchone()
        return self._row_to_item(row) if row else None

    def list_items(
        self,
        tenant_id: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        resolved_tenant = self._resolve_tenant(tenant_id)
        clauses = ["tenant_id = %s"]
        params: List[Any] = [resolved_tenant]
        if status:
            clauses.append("status = %s")
            params.append(status)
        where = f"WHERE {' AND '.join(clauses)}"
        sql = (
            "SELECT item_id, tenant_id, domain, title, summary, severity, confidence, "
            f"status, created_at, sla_seconds, payload_json, decided_by, decided_at, decision_note "
            f"FROM hitl_queue {where} ORDER BY created_at DESC"
        )
        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(sql, tuple(params))
            rows = cur.fetchall()
        return [self._row_to_item(r).to_dict() for r in rows]


class PostgresShadowStore(_PgBaseStore):
    """PostgreSQL 17 RLS-enforced shadow-vs-live diff store backed by `shadow_diffs`."""

    def record(
        self,
        case_id: str,
        live_decision: str,
        shadow_decision: str,
        live_confidence: float,
        shadow_confidence: float,
        live_latency_ms: float,
        shadow_latency_ms: float,
        safety_regression: bool = False,
        *,
        tenant_id: Optional[str] = None,
        domain: str = "kernel",
    ) -> ShadowComparison:
        resolved_tenant = self._resolve_tenant(tenant_id)
        comp = ShadowComparison(
            case_id=case_id,
            live_decision=live_decision,
            shadow_decision=shadow_decision,
            live_confidence=round(float(live_confidence), 4),
            shadow_confidence=round(float(shadow_confidence), 4),
            live_latency_ms=round(float(live_latency_ms), 2),
            shadow_latency_ms=round(float(shadow_latency_ms), 2),
            diverged=(live_decision != shadow_decision),
            safety_regression=bool(safety_regression),
        )
        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(
                """
                INSERT INTO shadow_diffs
                    (tenant_id, domain, case_id, live_decision, shadow_decision,
                     live_confidence, shadow_confidence, live_latency_ms, shadow_latency_ms,
                     diverged, safety_regression)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    resolved_tenant,
                    domain,
                    comp.case_id,
                    comp.live_decision,
                    comp.shadow_decision,
                    comp.live_confidence,
                    comp.shadow_confidence,
                    comp.live_latency_ms,
                    comp.shadow_latency_ms,
                    comp.diverged,
                    comp.safety_regression,
                ),
            )
        return comp

    def summary(
        self,
        *,
        tenant_id: Optional[str] = None,
        domain: Optional[str] = None,
    ) -> Dict[str, Any]:
        resolved_tenant = self._resolve_tenant(tenant_id)
        clauses = ["tenant_id = %s"]
        params: List[Any] = [resolved_tenant]
        if domain:
            clauses.append("domain = %s")
            params.append(domain)
        where = f"WHERE {' AND '.join(clauses)}"
        sql = (
            "SELECT case_id, live_decision, shadow_decision, live_confidence, shadow_confidence, "
            f"live_latency_ms, shadow_latency_ms, diverged, safety_regression FROM shadow_diffs {where} "
            "ORDER BY diff_id ASC"
        )
        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(sql, tuple(params))
            rows = cur.fetchall()

        records = [
            ShadowComparison(
                case_id=str(r[0]),
                live_decision=str(r[1]),
                shadow_decision=str(r[2]),
                live_confidence=float(r[3]),
                shadow_confidence=float(r[4]),
                live_latency_ms=float(r[5]),
                shadow_latency_ms=float(r[6]),
                diverged=bool(r[7]),
                safety_regression=bool(r[8]),
            )
            for r in rows
        ]
        total = len(records)
        if total == 0:
            return {
                "total": 0,
                "agreement_rate": 1.0,
                "divergence_count": 0,
                "safety_regressions": 0,
                "promote_ready": True,
                "records": [],
            }
        divergences = sum(1 for r in records if r.diverged)
        regressions = sum(1 for r in records if r.safety_regression)
        agreement = round((total - divergences) / total, 4)
        return {
            "total": total,
            "agreement_rate": agreement,
            "divergence_count": divergences,
            "safety_regressions": regressions,
            "promote_ready": regressions == 0 and agreement >= 0.85,
            "records": [r.to_dict() for r in records[-25:]],
        }


class PostgresMeteringStore(_PgBaseStore):
    """PostgreSQL 17 RLS-enforced metering store backed by `metering_events`."""

    def __init__(
        self,
        database_url: str,
        unit_cost_usd: float = 0.004,
        *,
        default_tenant_id: Optional[str] = None,
        conn_factory: Optional[Callable[[str], Any]] = None,
    ) -> None:
        super().__init__(
            database_url,
            default_tenant_id=default_tenant_id,
            conn_factory=conn_factory,
        )
        self._unit_cost_usd = float(unit_cost_usd)

    def inc(
        self,
        key: str,
        amount: int = 1,
        *,
        tenant_id: Optional[str] = None,
        domain: str = "kernel",
    ) -> None:
        resolved_tenant = self._resolve_tenant(tenant_id)
        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(
                """
                INSERT INTO metering_events (tenant_id, domain, metric_key, delta, latency_ms, unit_cost_usd)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (resolved_tenant, domain, str(key), int(amount), None, self._unit_cost_usd),
            )

    def observe_latency(
        self,
        ms: float,
        *,
        tenant_id: Optional[str] = None,
        domain: str = "kernel",
    ) -> None:
        resolved_tenant = self._resolve_tenant(tenant_id)
        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(
                """
                INSERT INTO metering_events (tenant_id, domain, metric_key, delta, latency_ms, unit_cost_usd)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (resolved_tenant, domain, "__latency_ms__", 0, float(ms), self._unit_cost_usd),
            )

    def snapshot(
        self,
        *,
        tenant_id: Optional[str] = None,
        domain: Optional[str] = None,
    ) -> Dict[str, Any]:
        resolved_tenant = self._resolve_tenant(tenant_id)
        clauses = ["tenant_id = %s"]
        params: List[Any] = [resolved_tenant]
        if domain:
            clauses.append("domain = %s")
            params.append(domain)
        where = f"WHERE {' AND '.join(clauses)}"
        sql = f"SELECT metric_key, delta, latency_ms FROM metering_events {where} ORDER BY event_id ASC"

        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(sql, tuple(params))
            rows = cur.fetchall()

        counters: Dict[str, int] = {
            "requests_total": 0,
            "automated_decisions": 0,
            "escalations_total": 0,
            "halts_total": 0,
        }
        lats: List[float] = []
        for metric_key, delta, latency_ms in rows:
            k = str(metric_key)
            if k != "__latency_ms__":
                counters[k] = counters.get(k, 0) + int(delta or 0)
            if latency_ms is not None:
                lats.append(float(latency_ms))
        lats = sorted(lats[-500:])
        p50 = round(lats[len(lats) // 2], 2) if lats else 0.0
        p95 = round(lats[int(len(lats) * 0.95)], 2) if lats else 0.0
        reqs = counters.get("requests_total", 0)
        return {
            "counters": counters,
            "latency_p50_ms": p50,
            "latency_p95_ms": p95,
            "unit_cost_usd": self._unit_cost_usd,
            "estimated_total_cost_usd": round(reqs * self._unit_cost_usd, 4),
        }


class PostgresPaperIntakeStore(_PgBaseStore):
    """PostgreSQL 17 RLS-enforced store for `paper_intake_runs`."""

    def upsert_run(self, run_record: Dict[str, Any]) -> Dict[str, Any]:
        intake_id = str(run_record["intake_id"]).strip()
        resolved_tenant = self._resolve_tenant(run_record.get("tenant_id"))
        status = str(run_record.get("status") or "EXTRACTED_AND_MAPPED")
        slug = str(run_record["slug"]) if run_record.get("slug") else None
        port = int(run_record["port"]) if run_record.get("port") is not None else None
        now = round(time.time(), 6)
        created_at = _coerce_epoch_timestamp(
            run_record.get("created_at"),
            run_record.get("created_at_utc"),
            now,
        )
        updated_at = _coerce_epoch_timestamp(
            run_record.get("updated_at"),
            run_record.get("updated_at_utc"),
            now,
        )
        payload_json = json.dumps(run_record, separators=(",", ":"), sort_keys=True)

        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(
                """
                INSERT INTO paper_intake_runs
                    (intake_id, tenant_id, status, slug, port, payload_json, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s, %s)
                ON CONFLICT (intake_id) DO UPDATE SET
                    status = EXCLUDED.status,
                    slug = EXCLUDED.slug,
                    port = EXCLUDED.port,
                    payload_json = EXCLUDED.payload_json,
                    updated_at = EXCLUDED.updated_at
                """,
                (
                    intake_id,
                    resolved_tenant,
                    status,
                    slug,
                    port,
                    payload_json,
                    created_at,
                    updated_at,
                ),
            )
        return dict(run_record)

    save_run = upsert_run

    def get_run(
        self,
        intake_id: str,
        tenant_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        resolved_tenant = self._resolve_tenant(tenant_id)
        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(
                """
                SELECT payload_json
                FROM paper_intake_runs
                WHERE intake_id = %s AND tenant_id = %s
                """,
                (intake_id, resolved_tenant),
            )
            row = cur.fetchone()
        if not row:
            return None
        payload_dict, _ = _normalize_payload_json(row[0])
        return payload_dict

    def list_runs(
        self,
        tenant_id: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        resolved_tenant = self._resolve_tenant(tenant_id)
        capped = max(1, min(200, int(limit)))
        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(
                """
                SELECT payload_json
                FROM paper_intake_runs
                WHERE tenant_id = %s
                ORDER BY updated_at DESC
                LIMIT %s
                """,
                (resolved_tenant, capped),
            )
            rows = cur.fetchall()
        return [_normalize_payload_json(r[0])[0] for r in rows]


class PostgresJobStore(_PgBaseStore):
    """PostgreSQL 17 RLS-enforced store for `async_jobs`."""

    @staticmethod
    def _row_to_job(row: Tuple[Any, ...]) -> Dict[str, Any]:
        payload_dict, _ = _normalize_payload_json(row[6])
        result_val: Any = None
        if row[7] is not None:
            result_val, _ = _normalize_payload_json(row[7])
        return {
            "job_id": str(row[0]),
            "tenant_id": str(row[1]),
            "domain": str(row[2]),
            "job_type": str(row[3]),
            "status": str(row[4]),
            "idempotency_key": str(row[5]) if row[5] is not None else None,
            "payload": payload_dict,
            "result": result_val,
            "error": str(row[8]) if row[8] is not None else None,
            "created_at": float(row[9]),
            "updated_at": float(row[10]),
        }

    def save_job(self, job: Dict[str, Any]) -> Dict[str, Any]:
        resolved_tenant = self._resolve_tenant(job.get("tenant_id"))
        job_id = str(job["job_id"]).strip()
        domain = str(job.get("domain") or "science")
        job_type = str(job.get("job_type") or "science_task")
        status = str(job.get("status") or "queued")
        idem = str(job["idempotency_key"]) if job.get("idempotency_key") else None
        payload_json = json.dumps(job.get("payload") or {}, separators=(",", ":"), sort_keys=True)
        result_obj = job.get("result")
        result_json = (
            json.dumps(
                result_obj if isinstance(result_obj, (dict, list)) else {"value": result_obj},
                separators=(",", ":"),
                sort_keys=True,
            )
            if result_obj is not None
            else None
        )
        error_text = str(job["error"]) if job.get("error") is not None else None
        now = round(time.time(), 6)
        created_at = float(job.get("created_at") or now)
        updated_at = float(job.get("updated_at") or now)

        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(
                """
                INSERT INTO async_jobs
                    (job_id, tenant_id, domain, job_type, status, idempotency_key,
                     payload_json, result_json, error_text, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s, %s, %s)
                ON CONFLICT (job_id) DO UPDATE SET
                    status = EXCLUDED.status,
                    result_json = EXCLUDED.result_json,
                    error_text = EXCLUDED.error_text,
                    updated_at = EXCLUDED.updated_at
                """,
                (
                    job_id,
                    resolved_tenant,
                    domain,
                    job_type,
                    status,
                    idem,
                    payload_json,
                    result_json,
                    error_text,
                    created_at,
                    updated_at,
                ),
            )
        return dict(job)

    def get_job(self, job_id: str, tenant_id: str) -> Optional[Dict[str, Any]]:
        resolved_tenant = self._resolve_tenant(tenant_id)
        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(
                """
                SELECT job_id, tenant_id, domain, job_type, status, idempotency_key,
                       payload_json, result_json, error_text, created_at, updated_at
                FROM async_jobs
                WHERE job_id = %s AND tenant_id = %s
                """,
                (job_id, resolved_tenant),
            )
            row = cur.fetchone()
        return self._row_to_job(row) if row else None

    def find_by_idempotency_key(
        self,
        tenant_id: str,
        job_type: str,
        idempotency_key: str,
    ) -> Optional[Dict[str, Any]]:
        resolved_tenant = self._resolve_tenant(tenant_id)
        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(
                """
                SELECT job_id, tenant_id, domain, job_type, status, idempotency_key,
                       payload_json, result_json, error_text, created_at, updated_at
                FROM async_jobs
                WHERE tenant_id = %s AND job_type = %s AND idempotency_key = %s
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (resolved_tenant, job_type, idempotency_key),
            )
            row = cur.fetchone()
        return self._row_to_job(row) if row else None

    def list_jobs(self, tenant_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        resolved_tenant = self._resolve_tenant(tenant_id)
        capped = max(1, min(200, int(limit)))
        with self._tenant_tx(resolved_tenant) as cur:
            cur.execute(
                """
                SELECT job_id, tenant_id, domain, job_type, status, idempotency_key,
                       payload_json, result_json, error_text, created_at, updated_at
                FROM async_jobs
                WHERE tenant_id = %s
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (resolved_tenant, capped),
            )
            rows = cur.fetchall()
        return [self._row_to_job(r) for r in rows]


def create_audit_ledger(
    db_path: Optional[str | Path] = None,
    database_url: Optional[str] = None,
    *,
    signing_secret: str = "factory-dev-hmac-key",
    default_tenant_id: Optional[str] = None,
) -> AuditLedger | PostgresAuditStore:
    """Return PostgresAuditStore if DATABASE_URL and psycopg/psycopg2 are available, else AuditLedger."""
    resolved_url = (
        database_url if database_url is not None else os.environ.get("DATABASE_URL", "")
    ).strip()
    driver_name, _ = _load_pg_driver()
    if resolved_url and driver_name is not None:
        return PostgresAuditStore(
            resolved_url,
            signing_secret=signing_secret,
            default_tenant_id=default_tenant_id,
        )
    return AuditLedger(db_path=db_path or ":memory:", signing_secret=signing_secret)


def create_paper_intake_store(
    database_url: Optional[str] = None,
    *,
    default_tenant_id: Optional[str] = None,
) -> Optional[PostgresPaperIntakeStore]:
    """Return PostgresPaperIntakeStore when DATABASE_URL and a PG driver are available, else None."""
    resolved_url = (
        database_url if database_url is not None else os.environ.get("DATABASE_URL", "")
    ).strip()
    driver_name, _ = _load_pg_driver()
    if resolved_url and driver_name is not None:
        return PostgresPaperIntakeStore(resolved_url, default_tenant_id=default_tenant_id)
    return None


def create_job_store(
    database_url: Optional[str] = None,
    *,
    default_tenant_id: Optional[str] = None,
) -> Optional[PostgresJobStore]:
    """Return PostgresJobStore when DATABASE_URL and a PG driver are available, else None."""
    resolved_url = (
        database_url if database_url is not None else os.environ.get("DATABASE_URL", "")
    ).strip()
    driver_name, _ = _load_pg_driver()
    if resolved_url and driver_name is not None:
        return PostgresJobStore(resolved_url, default_tenant_id=default_tenant_id)
    return None


def get_persistence_status(database_url: Optional[str] = None) -> Dict[str, Any]:
    """Report active database persistence mode with honest fallback disclosure."""
    resolved_url = (
        database_url if database_url is not None else os.environ.get("DATABASE_URL", "")
    ).strip()
    driver_name, _ = _load_pg_driver()
    if resolved_url and driver_name is not None:
        return {
            "mode": "postgres_rls",
            "driver": driver_name,
            "rls_enforced": True,
            "pgbouncer_pool_mode": "transaction",
            "database_configured": True,
            "disclosure": (
                f"PostgreSQL RLS persistence active via {driver_name} "
                "with transaction-local SET LOCAL app.tenant_id."
            ),
        }
    if resolved_url and driver_name is None:
        disclosure = (
            "DATABASE_URL is set, but neither psycopg nor psycopg2 is installed; "
            "falling back to local SQLite persistence."
        )
    else:
        disclosure = "DATABASE_URL unset; running in local SQLite persistence fallback mode."
    return {
        "mode": "sqlite_fallback",
        "driver": "sqlite3",
        "rls_enforced": False,
        "pgbouncer_pool_mode": "transaction",
        "database_configured": bool(resolved_url),
        "disclosure": disclosure,
    }
