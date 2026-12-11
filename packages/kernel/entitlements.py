"""SQLite-backed Tenant Entitlements & Stripe Webhook Handler with PG17 RLS DDL.

Zero-external-dependency Python 3 stdlib module persisting tenant plans
(``pilot``, ``growth``, ``enterprise``), monthly event quotas, active status,
and Stripe customer/subscription identifiers.
"""

from __future__ import annotations

import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Mapping, Optional

from .billing import PLANS

PLAN_QUOTAS: dict[str, Optional[int]] = {
    plan_id: info["included_actions"] for plan_id, info in PLANS.items()
}

PG17_ENTITLEMENTS_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS tenant_entitlements (
    tenant_id TEXT PRIMARY KEY,
    plan TEXT NOT NULL DEFAULT 'pilot',
    monthly_event_quota BIGINT,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    stripe_customer_id TEXT,
    stripe_subscription_id TEXT,
    last_event_id TEXT,
    created_at DOUBLE PRECISION NOT NULL,
    updated_at DOUBLE PRECISION NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_tenant_entitlements_customer
    ON tenant_entitlements (stripe_customer_id);

CREATE INDEX IF NOT EXISTS idx_tenant_entitlements_subscription
    ON tenant_entitlements (stripe_subscription_id);

ALTER TABLE tenant_entitlements ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenant_entitlements FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_entitlements_isolation ON tenant_entitlements;
CREATE POLICY tenant_entitlements_isolation ON tenant_entitlements
    USING (tenant_id = current_setting('app.tenant_id', true))
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true));
""".strip()

_ACTIVE_SUBSCRIPTION_STATUSES: frozenset[str] = frozenset({"active", "trialing"})


def _normalize_plan(plan: str) -> str:
    clean = str(plan or "").strip().lower()
    if clean not in PLAN_QUOTAS:
        raise ValueError(f"Unknown plan {plan!r}; expected one of {sorted(PLAN_QUOTAS)}")
    return clean


class EntitlementStore:
    """Thread-safe SQLite store for tenant plan entitlements and Stripe webhook upgrades."""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        resolved = str(db_path or ":memory:").strip() or ":memory:"
        if resolved != ":memory:":
            Path(resolved).parent.mkdir(parents=True, exist_ok=True)
        self._db_path = resolved
        self._lock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = sqlite3.connect(
            resolved,
            check_same_thread=False,
            timeout=10.0,
            isolation_level=None,
        )
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _require_conn(self) -> sqlite3.Connection:
        if self._conn is None:
            raise RuntimeError("EntitlementStore is closed")
        return self._conn

    def _init_schema(self) -> None:
        with self._lock:
            conn = self._require_conn()
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tenant_entitlements (
                    tenant_id TEXT PRIMARY KEY,
                    plan TEXT NOT NULL,
                    monthly_event_quota INTEGER,
                    active INTEGER NOT NULL DEFAULT 1,
                    stripe_customer_id TEXT,
                    stripe_subscription_id TEXT,
                    last_event_id TEXT,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_ent_customer ON tenant_entitlements (stripe_customer_id)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_ent_sub ON tenant_entitlements (stripe_subscription_id)"
            )

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        quota = int(row["monthly_event_quota"]) if row["monthly_event_quota"] is not None else None
        return {
            "tenant_id": str(row["tenant_id"]),
            "plan": str(row["plan"]),
            "monthly_event_quota": quota,
            "unlimited": quota is None,
            "active": bool(row["active"]),
            "stripe_customer_id": row["stripe_customer_id"],
            "stripe_subscription_id": row["stripe_subscription_id"],
            "last_event_id": row["last_event_id"],
            "created_at": float(row["created_at"]),
            "updated_at": float(row["updated_at"]),
        }

    def set_entitlement(
        self,
        tenant_id: str,
        plan: str = "pilot",
        *,
        active: bool = True,
        stripe_customer_id: Optional[str] = None,
        stripe_subscription_id: Optional[str] = None,
        last_event_id: Optional[str] = None,
    ) -> dict[str, Any]:
        """Create or update a tenant's plan, monthly quota, and Stripe references."""
        clean_tenant = str(tenant_id or "").strip()
        if not clean_tenant:
            raise ValueError("tenant_id must be non-empty")
        clean_plan = _normalize_plan(plan)
        quota = PLAN_QUOTAS[clean_plan]
        now = round(time.time(), 6)

        with self._lock:
            conn = self._require_conn()
            conn.execute("BEGIN IMMEDIATE")
            try:
                conn.execute(
                    """
                    INSERT INTO tenant_entitlements
                        (tenant_id, plan, monthly_event_quota, active,
                         stripe_customer_id, stripe_subscription_id, last_event_id,
                         created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(tenant_id) DO UPDATE SET
                        plan = excluded.plan,
                        monthly_event_quota = excluded.monthly_event_quota,
                        active = excluded.active,
                        stripe_customer_id = COALESCE(excluded.stripe_customer_id, tenant_entitlements.stripe_customer_id),
                        stripe_subscription_id = COALESCE(excluded.stripe_subscription_id, tenant_entitlements.stripe_subscription_id),
                        last_event_id = COALESCE(excluded.last_event_id, tenant_entitlements.last_event_id),
                        updated_at = excluded.updated_at
                    """,
                    (
                        clean_tenant,
                        clean_plan,
                        quota,
                        1 if active else 0,
                        stripe_customer_id,
                        stripe_subscription_id,
                        last_event_id,
                        now,
                        now,
                    ),
                )
                row = conn.execute(
                    "SELECT * FROM tenant_entitlements WHERE tenant_id = ?",
                    (clean_tenant,),
                ).fetchone()
                conn.execute("COMMIT")
            except Exception:
                conn.execute("ROLLBACK")
                raise

        assert row is not None
        return self._row_to_dict(row)

    provision_tenant = set_entitlement

    def get_entitlement(self, tenant_id: str) -> Optional[dict[str, Any]]:
        clean_tenant = str(tenant_id or "").strip()
        if not clean_tenant:
            return None
        with self._lock:
            conn = self._require_conn()
            row = conn.execute(
                "SELECT * FROM tenant_entitlements WHERE tenant_id = ?",
                (clean_tenant,),
            ).fetchone()
        return self._row_to_dict(row) if row is not None else None

    def list_entitlements(self) -> list[dict[str, Any]]:
        with self._lock:
            conn = self._require_conn()
            rows = conn.execute(
                "SELECT * FROM tenant_entitlements ORDER BY updated_at DESC, tenant_id ASC"
            ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def _extract_plan_from_subscription(
        self,
        data_obj: Mapping[str, Any],
        fallback_plan: str = "pilot",
    ) -> str:
        meta = data_obj.get("metadata") or {}
        if isinstance(meta, Mapping):
            for key in ("plan_id", "plan"):
                if meta.get(key):
                    return _normalize_plan(str(meta[key]))

        items = data_obj.get("items") or {}
        if isinstance(items, Mapping):
            data_list = items.get("data") or []
            if isinstance(data_list, list) and data_list:
                first = data_list[0] or {}
                if isinstance(first, Mapping):
                    price = first.get("price") or {}
                    plan_obj = first.get("plan") or {}
                    for cand in (
                        price.get("lookup_key") if isinstance(price, Mapping) else None,
                        (price.get("metadata") or {}).get("plan_id")
                        if isinstance(price, Mapping) and isinstance(price.get("metadata"), Mapping)
                        else None,
                        plan_obj.get("id") if isinstance(plan_obj, Mapping) else None,
                        plan_obj.get("nickname") if isinstance(plan_obj, Mapping) else None,
                    ):
                        if cand and str(cand).strip().lower() in PLAN_QUOTAS:
                            return str(cand).strip().lower()

        return _normalize_plan(fallback_plan)

    def apply_stripe_webhook(self, event: Mapping[str, Any]) -> dict[str, Any]:
        """Atomically apply ``checkout.session.completed`` or ``customer.subscription.updated``."""
        event_type = str(event.get("type") or "").strip()
        event_id = str(event.get("id") or "").strip() or None
        data_section = event.get("data") or {}
        data_obj = data_section.get("object") if isinstance(data_section, Mapping) else {}
        if not isinstance(data_obj, Mapping):
            raise ValueError("Stripe webhook event.data.object must be a mapping")

        if event_type not in {"checkout.session.completed", "customer.subscription.updated"}:
            return {
                "applied": False,
                "event_type": event_type,
                "reason": "unhandled_event_type",
            }

        meta = data_obj.get("metadata") or {}
        meta_map = meta if isinstance(meta, Mapping) else {}

        if event_type == "checkout.session.completed":
            tenant_id = str(
                data_obj.get("client_reference_id") or meta_map.get("tenant_id") or ""
            ).strip()
            if not tenant_id:
                raise ValueError("checkout.session.completed missing tenant_id / client_reference_id")
            plan = _normalize_plan(str(meta_map.get("plan_id") or meta_map.get("plan") or "growth"))
            customer_id = str(data_obj.get("customer") or "").strip() or None
            subscription_id = str(data_obj.get("subscription") or "").strip() or None
            payment_status = str(data_obj.get("payment_status") or "paid").strip().lower()
            active = payment_status != "unpaid"
            ent = self.set_entitlement(
                tenant_id,
                plan,
                active=active,
                stripe_customer_id=customer_id,
                stripe_subscription_id=subscription_id,
                last_event_id=event_id,
            )
            return {
                "applied": True,
                "event_type": event_type,
                "entitlement": ent,
            }

        # customer.subscription.updated
        subscription_id = str(data_obj.get("id") or "").strip() or None
        customer_id = str(data_obj.get("customer") or "").strip() or None
        tenant_id = str(meta_map.get("tenant_id") or "").strip()

        with self._lock:
            conn = self._require_conn()
            conn.execute("BEGIN IMMEDIATE")
            try:
                existing_row = None
                if tenant_id:
                    existing_row = conn.execute(
                        "SELECT * FROM tenant_entitlements WHERE tenant_id = ?",
                        (tenant_id,),
                    ).fetchone()
                if existing_row is None and subscription_id:
                    existing_row = conn.execute(
                        "SELECT * FROM tenant_entitlements WHERE stripe_subscription_id = ?",
                        (subscription_id,),
                    ).fetchone()
                if existing_row is None and customer_id:
                    existing_row = conn.execute(
                        "SELECT * FROM tenant_entitlements WHERE stripe_customer_id = ?",
                        (customer_id,),
                    ).fetchone()

                resolved_tenant = tenant_id or (str(existing_row["tenant_id"]) if existing_row else "")
                if not resolved_tenant:
                    conn.execute("ROLLBACK")
                    raise ValueError(
                        "customer.subscription.updated could not resolve tenant_id from metadata, "
                        "subscription_id, or customer_id"
                    )

                fallback_plan = str(existing_row["plan"]) if existing_row else "pilot"
                plan = self._extract_plan_from_subscription(data_obj, fallback_plan=fallback_plan)
                quota = PLAN_QUOTAS[plan]
                status_val = str(data_obj.get("status") or "active").strip().lower()
                active = status_val in _ACTIVE_SUBSCRIPTION_STATUSES
                now = round(time.time(), 6)

                conn.execute(
                    """
                    INSERT INTO tenant_entitlements
                        (tenant_id, plan, monthly_event_quota, active,
                         stripe_customer_id, stripe_subscription_id, last_event_id,
                         created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(tenant_id) DO UPDATE SET
                        plan = excluded.plan,
                        monthly_event_quota = excluded.monthly_event_quota,
                        active = excluded.active,
                        stripe_customer_id = COALESCE(excluded.stripe_customer_id, tenant_entitlements.stripe_customer_id),
                        stripe_subscription_id = COALESCE(excluded.stripe_subscription_id, tenant_entitlements.stripe_subscription_id),
                        last_event_id = COALESCE(excluded.last_event_id, tenant_entitlements.last_event_id),
                        updated_at = excluded.updated_at
                    """,
                    (
                        resolved_tenant,
                        plan,
                        quota,
                        1 if active else 0,
                        customer_id,
                        subscription_id,
                        event_id,
                        now,
                        now,
                    ),
                )
                row = conn.execute(
                    "SELECT * FROM tenant_entitlements WHERE tenant_id = ?",
                    (resolved_tenant,),
                ).fetchone()
                conn.execute("COMMIT")
            except Exception:
                try:
                    conn.execute("ROLLBACK")
                except sqlite3.Error:
                    pass
                raise

        assert row is not None
        return {
            "applied": True,
            "event_type": event_type,
            "entitlement": self._row_to_dict(row),
        }

    def check_quota(self, tenant_id: str, used_events: int) -> dict[str, Any]:
        """Evaluate whether a tenant is active and within its monthly event quota."""
        clean_tenant = str(tenant_id or "").strip()
        if not clean_tenant:
            raise ValueError("tenant_id must be non-empty")
        used = max(0, int(used_events))

        ent = self.get_entitlement(clean_tenant)
        if ent is None:
            return {
                "tenant_id": clean_tenant,
                "found": False,
                "active": False,
                "plan": None,
                "monthly_event_quota": 0,
                "used_events": used,
                "remaining_events": 0,
                "overage_events": used,
                "unlimited": False,
                "allowed": False,
                "reason": "entitlement_not_found",
            }

        quota = ent["monthly_event_quota"]
        active = bool(ent["active"])
        if not active:
            remaining = max(0, quota - used) if quota is not None else None
            overage = max(0, used - quota) if quota is not None else 0
            return {
                "tenant_id": clean_tenant,
                "found": True,
                "active": False,
                "plan": ent["plan"],
                "monthly_event_quota": quota,
                "used_events": used,
                "remaining_events": remaining,
                "overage_events": overage,
                "unlimited": quota is None,
                "allowed": False,
                "reason": "subscription_inactive",
            }

        if quota is None:
            return {
                "tenant_id": clean_tenant,
                "found": True,
                "active": True,
                "plan": ent["plan"],
                "monthly_event_quota": None,
                "used_events": used,
                "remaining_events": None,
                "overage_events": 0,
                "unlimited": True,
                "allowed": True,
                "reason": "within_quota",
            }

        remaining = max(0, quota - used)
        overage = max(0, used - quota)
        within = used <= quota
        return {
            "tenant_id": clean_tenant,
            "found": True,
            "active": True,
            "plan": ent["plan"],
            "monthly_event_quota": quota,
            "used_events": used,
            "remaining_events": remaining,
            "overage_events": overage,
            "unlimited": False,
            "allowed": within,
            "reason": "within_quota" if within else "quota_exceeded",
        }

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                try:
                    self._conn.close()
                finally:
                    self._conn = None


__all__ = [
    "EntitlementStore",
    "PG17_ENTITLEMENTS_SCHEMA_SQL",
    "PLAN_QUOTAS",
]
