"""Multi-Tenant Commercial Licensing, Metering & Design-Partner Provisioning Service.

Zero-external-dependency Python 3 stdlib module backed by SQLite (default in-memory
or ``SF_DATA_DIR/commercial_billing.sqlite``) composing ``AuditLedger`` and
``MeteringTracker`` from ``packages.kernel``.

All plan templates are explicitly marked ``illustrative_template: True`` (no settled
commercial pricing claims), and initial rehearsal tenants are explicitly tagged
``REHEARSAL_FIXTURE_NOT_QUALITY_EVIDENCE``.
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
from .metering import MeteringTracker

REHEARSAL_FIXTURE_TAG = "REHEARSAL_FIXTURE_NOT_QUALITY_EVIDENCE"

_SLUG_RE = re.compile(r"^[a-z][a-z0-9-]{1,48}$")
_EVENT_TYPE_RE = re.compile(r"^[a-z][a-z0-9_-]{1,47}$")

PLAN_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "pilot_sandbox": {
        "plan_tier": "pilot_sandbox",
        "display_name": "Pilot Sandbox",
        "included_monthly_units": 25_000,
        "illustrative_template": True,
        "settled_commercial_quote": False,
        "billing_model": "Configurable pilot metering template (illustrative only)",
        "description": (
            "Single-team design-partner evaluation sandbox with metered workbench runs, "
            "scoped application entitlements, and signed audit receipts."
        ),
    },
    "enterprise_dedicated": {
        "plan_tier": "enterprise_dedicated",
        "display_name": "Enterprise Dedicated",
        "included_monthly_units": 250_000,
        "illustrative_template": True,
        "settled_commercial_quote": False,
        "billing_model": "Configurable dedicated tenant template (illustrative only)",
        "description": (
            "Dedicated multi-application tenant isolation with high-volume usage metering, "
            "diligence archive exports, and cryptographic provenance verification."
        ),
    },
    "foundry_spinout": {
        "plan_tier": "foundry_spinout",
        "display_name": "Foundry Spinout",
        "included_monthly_units": None,
        "illustrative_template": True,
        "settled_commercial_quote": False,
        "billing_model": "Configurable spinout handoff template (illustrative only)",
        "description": (
            "Standalone spinout handoff template with full source bundle export, "
            "custom runtime deployment controls, and signed entitlement receipts."
        ),
    },
}

STANDARD_EVENT_TYPES = (
    "api_call",
    "workbench_run",
    "diligence_pack",
    "spinout_export",
)


def _resolve_db_path(db_path: str | Path | None) -> str:
    if db_path is not None:
        raw = str(db_path).strip()
        return raw or ":memory:"
    sf_data_dir = os.environ.get("SF_DATA_DIR", "").strip()
    if sf_data_dir:
        return str(Path(sf_data_dir) / "commercial_billing.sqlite")
    return ":memory:"


def _normalize_slug(slug: str, field_name: str = "slug") -> str:
    clean = str(slug or "").strip().lower()
    if not _SLUG_RE.match(clean):
        raise ValueError(
            f"Invalid {field_name} {slug!r}: must match ^[a-z][a-z0-9-]{{1,48}}$"
        )
    return clean


def _normalize_plan_tier(plan_tier: str) -> str:
    clean = str(plan_tier or "").strip().lower()
    if clean not in PLAN_TEMPLATES:
        allowed = ", ".join(sorted(PLAN_TEMPLATES))
        raise ValueError(f"Unknown plan_tier {plan_tier!r}; expected one of: {allowed}")
    return clean


def _normalize_enabled_apps(enabled_apps: List[str] | str) -> List[str]:
    if isinstance(enabled_apps, str):
        raw_items = [item.strip() for item in enabled_apps.split(",")]
    elif isinstance(enabled_apps, (list, tuple, set)):
        raw_items = [str(item or "").strip() for item in enabled_apps]
    else:
        raise ValueError("enabled_apps must be a list of app slugs")

    seen: set[str] = set()
    normalized: List[str] = []
    for item in raw_items:
        if not item:
            continue
        clean = _normalize_slug(item, field_name="app_slug")
        if clean not in seen:
            seen.add(clean)
            normalized.append(clean)
    return normalized


class CommercialBillingService:
    """SQLite-backed multi-tenant commercial licensing, metering, and receipt service."""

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
            else os.environ.get("SF_BILLING_HMAC_SECRET", "factory-commercial-billing-dev-hmac")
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
        self.ledger = AuditLedger(db_path=self._db_path, signing_secret=self._signing_secret)
        self.metering = MeteringTracker()
        self._init_schema()
        self._seed_rehearsal_fixtures_if_empty()

    def _require_conn(self) -> sqlite3.Connection:
        if self._conn is None:
            raise RuntimeError("CommercialBillingService is closed")
        return self._conn

    def _init_schema(self) -> None:
        with self._lock:
            conn = self._require_conn()
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS commercial_tenants (
                    slug TEXT PRIMARY KEY,
                    org_name TEXT NOT NULL,
                    plan_tier TEXT NOT NULL,
                    contact_email TEXT NOT NULL DEFAULT '',
                    key_fingerprint TEXT NOT NULL,
                    key_preview TEXT NOT NULL,
                    rehearsal_fixture INTEGER NOT NULL DEFAULT 0,
                    fixture_tag TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'active',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS commercial_entitlements (
                    tenant_slug TEXT NOT NULL,
                    app_slug TEXT NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    created_at REAL NOT NULL,
                    PRIMARY KEY (tenant_slug, app_slug)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS commercial_usage_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tenant_slug TEXT NOT NULL,
                    app_slug TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    units INTEGER NOT NULL,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at REAL NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_usage_tenant ON commercial_usage_events (tenant_slug, created_at DESC)"
            )
            conn.commit()

    def _seed_rehearsal_fixtures_if_empty(self) -> None:
        with self._lock:
            conn = self._require_conn()
            row = conn.execute("SELECT COUNT(*) AS cnt FROM commercial_tenants").fetchone()
            if row is not None and int(row["cnt"]) > 0:
                return

        self.provision_tenant(
            org_name="Helios BioSystems (Rehearsal Partner)",
            slug="helios-biosystems",
            plan_tier="enterprise_dedicated",
            enabled_apps=["biofold-studio", "molsynth-foundry", "cloudlab-os"],
            contact_email="platform-eval@helios-rehearsal.example",
            rehearsal_fixture=True,
        )
        self.record_usage_event(
            tenant_slug="helios-biosystems",
            app_slug="biofold-studio",
            event_type="workbench_run",
            units=42,
            metadata={"source": "rehearsal_seed", "fixture_tag": REHEARSAL_FIXTURE_TAG},
        )
        self.record_usage_event(
            tenant_slug="helios-biosystems",
            app_slug="molsynth-foundry",
            event_type="diligence_pack",
            units=6,
            metadata={"source": "rehearsal_seed", "fixture_tag": REHEARSAL_FIXTURE_TAG},
        )

        self.provision_tenant(
            org_name="Meridian Grid Labs (Rehearsal Partner)",
            slug="meridian-grid-labs",
            plan_tier="pilot_sandbox",
            enabled_apps=["trustplane-mcp", "carbon-ledger"],
            contact_email="ops-pilot@meridian-rehearsal.example",
            rehearsal_fixture=True,
        )
        self.record_usage_event(
            tenant_slug="meridian-grid-labs",
            app_slug="trustplane-mcp",
            event_type="api_call",
            units=120,
            metadata={"source": "rehearsal_seed", "fixture_tag": REHEARSAL_FIXTURE_TAG},
        )
        self.record_usage_event(
            tenant_slug="meridian-grid-labs",
            app_slug="carbon-ledger",
            event_type="workbench_run",
            units=18,
            metadata={"source": "rehearsal_seed", "fixture_tag": REHEARSAL_FIXTURE_TAG},
        )

    def _hmac_hex(self, raw_bytes: bytes) -> str:
        return hmac.new(
            self._signing_secret.encode("utf-8"),
            raw_bytes,
            hashlib.sha256,
        ).hexdigest()

    def provision_tenant(
        self,
        org_name: str,
        slug: str,
        plan_tier: str,
        enabled_apps: List[str],
        contact_email: str = "",
        *,
        rehearsal_fixture: bool = False,
    ) -> Dict[str, Any]:
        """Provision a design-partner tenant, entitlements, HMAC key fingerprint, and audit entry."""
        clean_org = str(org_name or "").strip()
        if not clean_org:
            raise ValueError("org_name must be non-empty")
        clean_slug = _normalize_slug(slug, field_name="slug")
        clean_plan = _normalize_plan_tier(plan_tier)
        clean_apps = _normalize_enabled_apps(enabled_apps)
        clean_email = str(contact_email or "").strip()
        if clean_email and "@" not in clean_email:
            raise ValueError("contact_email must be a valid email address when provided")

        raw_token = f"sf_dp_{secrets.token_hex(24)}"
        key_fingerprint = self._hmac_hex(raw_token.encode("utf-8"))
        one_time_token_preview = f"{raw_token[:12]}...{raw_token[-4:]}"
        fixture_tag = REHEARSAL_FIXTURE_TAG if rehearsal_fixture else ""
        now = round(time.time(), 6)

        with self._lock:
            conn = self._require_conn()
            existing = conn.execute(
                "SELECT slug FROM commercial_tenants WHERE slug = ?",
                (clean_slug,),
            ).fetchone()
            if existing is not None:
                raise ValueError(f"Tenant slug already exists: {clean_slug}")

            conn.execute(
                """
                INSERT INTO commercial_tenants
                    (slug, org_name, plan_tier, contact_email, key_fingerprint, key_preview,
                     rehearsal_fixture, fixture_tag, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
                """,
                (
                    clean_slug,
                    clean_org,
                    clean_plan,
                    clean_email,
                    key_fingerprint,
                    one_time_token_preview,
                    1 if rehearsal_fixture else 0,
                    fixture_tag,
                    now,
                    now,
                ),
            )
            for app_slug in clean_apps:
                conn.execute(
                    """
                    INSERT INTO commercial_entitlements (tenant_slug, app_slug, enabled, created_at)
                    VALUES (?, ?, 1, ?)
                    """,
                    (clean_slug, app_slug, now),
                )
            conn.commit()

        audit_entry = self.ledger.append(
            tenant_id=clean_slug,
            domain="commercial_billing",
            actor=clean_email or "factory-operator",
            action="tenant_provisioned",
            resource_id=clean_slug,
            payload={
                "org_name": clean_org,
                "plan_tier": clean_plan,
                "enabled_apps": clean_apps,
                "key_fingerprint": key_fingerprint,
                "rehearsal_fixture": bool(rehearsal_fixture),
                "fixture_tag": fixture_tag,
            },
        )

        return {
            "slug": clean_slug,
            "org_name": clean_org,
            "plan_tier": clean_plan,
            "plan_template": dict(PLAN_TEMPLATES[clean_plan]),
            "contact_email": clean_email,
            "enabled_apps": clean_apps,
            "key_fingerprint": key_fingerprint,
            "one_time_token_preview": one_time_token_preview,
            "key_preview": one_time_token_preview,
            "rehearsal_fixture": bool(rehearsal_fixture),
            "fixture_tag": fixture_tag,
            "status": "active",
            "metered_units": 0,
            "event_count": 0,
            "created_at": now,
            "audit_entry_hash": audit_entry.entry_hash,
        }

    def record_usage_event(
        self,
        tenant_slug: str,
        app_slug: str,
        event_type: str,
        units: int = 1,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Record a metered usage event for an existing tenant and append to the audit ledger."""
        clean_tenant = _normalize_slug(tenant_slug, field_name="tenant_slug")
        clean_app = _normalize_slug(app_slug, field_name="app_slug")
        clean_event_type = str(event_type or "").strip().lower()
        if not _EVENT_TYPE_RE.match(clean_event_type):
            raise ValueError(
                f"Invalid event_type {event_type!r}: must match ^[a-z][a-z0-9_-]{{1,47}}$"
            )
        try:
            clean_units = int(units)
        except (TypeError, ValueError) as exc:
            raise ValueError("units must be a positive integer") from exc
        if clean_units < 1:
            raise ValueError("units must be >= 1")

        meta_dict: Dict[str, Any] = dict(metadata) if isinstance(metadata, dict) else {}
        meta_json = json.dumps(meta_dict, separators=(",", ":"), sort_keys=True)
        now = round(time.time(), 6)

        with self._lock:
            conn = self._require_conn()
            tenant_row = conn.execute(
                "SELECT slug FROM commercial_tenants WHERE slug = ?",
                (clean_tenant,),
            ).fetchone()
            if tenant_row is None:
                raise ValueError(f"Unknown tenant_slug: {clean_tenant}")

            cur = conn.execute(
                """
                INSERT INTO commercial_usage_events
                    (tenant_slug, app_slug, event_type, units, metadata_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (clean_tenant, clean_app, clean_event_type, clean_units, meta_json, now),
            )
            event_id = int(cur.lastrowid)
            total_row = conn.execute(
                "SELECT COALESCE(SUM(units), 0) AS total_units FROM commercial_usage_events WHERE tenant_slug = ?",
                (clean_tenant,),
            ).fetchone()
            tenant_total_units = int(total_row["total_units"]) if total_row else clean_units
            conn.commit()

        self.metering.inc("requests_total", clean_units)
        self.metering.inc(f"event_{clean_event_type}", clean_units)

        audit_entry = self.ledger.append(
            tenant_id=clean_tenant,
            domain="commercial_billing",
            actor=f"meter:{clean_app}",
            action="usage_recorded",
            resource_id=f"{clean_tenant}:{clean_app}:{event_id}",
            payload={
                "event_id": event_id,
                "app_slug": clean_app,
                "event_type": clean_event_type,
                "units": clean_units,
                "metadata": meta_dict,
            },
        )

        return {
            "id": event_id,
            "tenant_slug": clean_tenant,
            "app_slug": clean_app,
            "event_type": clean_event_type,
            "units": clean_units,
            "metadata": meta_dict,
            "created_at": now,
            "tenant_total_units": tenant_total_units,
            "audit_entry_hash": audit_entry.entry_hash,
        }

    def get_overview(self) -> Dict[str, Any]:
        """Return fleet commercial KPIs, plan templates, tenant summaries, and recent usage events."""
        with self._lock:
            conn = self._require_conn()
            tenant_rows = conn.execute(
                "SELECT * FROM commercial_tenants ORDER BY created_at DESC, slug ASC"
            ).fetchall()
            ent_rows = conn.execute(
                "SELECT tenant_slug, app_slug FROM commercial_entitlements WHERE enabled = 1 ORDER BY app_slug ASC"
            ).fetchall()
            usage_agg_rows = conn.execute(
                """
                SELECT tenant_slug, COALESCE(SUM(units), 0) AS total_units, COUNT(*) AS event_count
                FROM commercial_usage_events
                GROUP BY tenant_slug
                """
            ).fetchall()
            recent_rows = conn.execute(
                """
                SELECT id, tenant_slug, app_slug, event_type, units, metadata_json, created_at
                FROM commercial_usage_events
                ORDER BY id DESC
                LIMIT 50
                """
            ).fetchall()

        apps_by_tenant: Dict[str, List[str]] = {}
        for row in ent_rows:
            apps_by_tenant.setdefault(str(row["tenant_slug"]), []).append(str(row["app_slug"]))

        usage_by_tenant: Dict[str, Dict[str, int]] = {}
        for row in usage_agg_rows:
            usage_by_tenant[str(row["tenant_slug"])] = {
                "metered_units": int(row["total_units"]),
                "event_count": int(row["event_count"]),
            }

        tenants: List[Dict[str, Any]] = []
        total_entitlements = 0
        total_units = 0
        for row in tenant_rows:
            t_slug = str(row["slug"])
            apps = apps_by_tenant.get(t_slug, [])
            u_info = usage_by_tenant.get(t_slug, {"metered_units": 0, "event_count": 0})
            total_entitlements += len(apps)
            total_units += u_info["metered_units"]
            tenants.append(
                {
                    "slug": t_slug,
                    "org_name": str(row["org_name"]),
                    "plan_tier": str(row["plan_tier"]),
                    "contact_email": str(row["contact_email"]),
                    "key_fingerprint": str(row["key_fingerprint"]),
                    "key_preview": str(row["key_preview"]),
                    "enabled_apps": apps,
                    "metered_units": u_info["metered_units"],
                    "event_count": u_info["event_count"],
                    "rehearsal_fixture": bool(row["rehearsal_fixture"]),
                    "fixture_tag": str(row["fixture_tag"]),
                    "status": str(row["status"]),
                    "created_at": float(row["created_at"]),
                    "updated_at": float(row["updated_at"]),
                }
            )

        recent_events: List[Dict[str, Any]] = []
        for row in recent_rows:
            recent_events.append(
                {
                    "id": int(row["id"]),
                    "tenant_slug": str(row["tenant_slug"]),
                    "app_slug": str(row["app_slug"]),
                    "event_type": str(row["event_type"]),
                    "units": int(row["units"]),
                    "metadata": json.loads(str(row["metadata_json"] or "{}")),
                    "created_at": float(row["created_at"]),
                }
            )

        chain = self.ledger.verify_chain()

        return {
            "generated_at": round(time.time(), 3),
            "kpis": {
                "total_tenants": len(tenants),
                "active_entitlements": total_entitlements,
                "total_metered_units": total_units,
                "audit_chain_valid": bool(chain.get("valid")),
                "audit_entries_checked": int(chain.get("entries_checked", 0)),
                "audit_head_hash": str(chain.get("head_hash", "")),
            },
            "disclosure": {
                "illustrative_template": True,
                "settled_commercial_quote": False,
                "rehearsal_fixture_tag": REHEARSAL_FIXTURE_TAG,
                "notice": (
                    "Plan tiers and metering templates are configurable pilot models "
                    "(not settled commercial quotes). Seeded design-partner records are "
                    "tagged REHEARSAL_FIXTURE_NOT_QUALITY_EVIDENCE."
                ),
            },
            "plan_templates": [dict(v) for v in PLAN_TEMPLATES.values()],
            "standard_event_types": list(STANDARD_EVENT_TYPES),
            "tenants": tenants,
            "recent_events": recent_events,
        }

    def export_usage_receipt(self, tenant_slug: str) -> Dict[str, Any]:
        """Return an HMAC-SHA256 signed usage and entitlement receipt for a tenant."""
        clean_tenant = _normalize_slug(tenant_slug, field_name="tenant_slug")

        with self._lock:
            conn = self._require_conn()
            t_row = conn.execute(
                "SELECT * FROM commercial_tenants WHERE slug = ?",
                (clean_tenant,),
            ).fetchone()
            if t_row is None:
                raise ValueError(f"Unknown tenant_slug: {clean_tenant}")

            ent_rows = conn.execute(
                "SELECT app_slug FROM commercial_entitlements WHERE tenant_slug = ? AND enabled = 1 ORDER BY app_slug ASC",
                (clean_tenant,),
            ).fetchall()
            event_rows = conn.execute(
                """
                SELECT id, app_slug, event_type, units, metadata_json, created_at
                FROM commercial_usage_events
                WHERE tenant_slug = ?
                ORDER BY id ASC
                """,
                (clean_tenant,),
            ).fetchall()

        enabled_apps = [str(r["app_slug"]) for r in ent_rows]
        events: List[Dict[str, Any]] = []
        by_app: Dict[str, int] = {}
        by_event_type: Dict[str, int] = {}
        total_units = 0

        for r in event_rows:
            u = int(r["units"])
            app_s = str(r["app_slug"])
            ev_t = str(r["event_type"])
            total_units += u
            by_app[app_s] = by_app.get(app_s, 0) + u
            by_event_type[ev_t] = by_event_type.get(ev_t, 0) + u
            events.append(
                {
                    "id": int(r["id"]),
                    "app_slug": app_s,
                    "event_type": ev_t,
                    "units": u,
                    "metadata": json.loads(str(r["metadata_json"] or "{}")),
                    "created_at": float(r["created_at"]),
                }
            )

        plan_tier = str(t_row["plan_tier"])
        receipt_body: Dict[str, Any] = {
            "receipt_version": "1.0",
            "exported_at": round(time.time(), 3),
            "illustrative_template": True,
            "settled_commercial_quote": False,
            "tenant": {
                "slug": clean_tenant,
                "org_name": str(t_row["org_name"]),
                "plan_tier": plan_tier,
                "contact_email": str(t_row["contact_email"]),
                "key_fingerprint": str(t_row["key_fingerprint"]),
                "key_preview": str(t_row["key_preview"]),
                "rehearsal_fixture": bool(t_row["rehearsal_fixture"]),
                "fixture_tag": str(t_row["fixture_tag"]),
                "status": str(t_row["status"]),
                "created_at": float(t_row["created_at"]),
            },
            "plan_template": dict(PLAN_TEMPLATES[plan_tier]),
            "enabled_apps": enabled_apps,
            "usage_summary": {
                "total_metered_units": total_units,
                "event_count": len(events),
                "units_by_app": by_app,
                "units_by_event_type": by_event_type,
            },
            "events": events,
            "audit_chain_verification": self.ledger.verify_chain(tenant_id=clean_tenant),
        }

        canonical = json.dumps(receipt_body, separators=(",", ":"), sort_keys=True).encode("utf-8")
        signature = self._hmac_hex(canonical)

        return {
            "receipt": receipt_body,
            "signature_algorithm": "HMAC-SHA256",
            "hmac_sha256": signature,
        }

    def verify_usage_receipt(self, signed_receipt: Dict[str, Any]) -> bool:
        """Verify an exported usage receipt's HMAC-SHA256 signature in constant time."""
        if not isinstance(signed_receipt, dict):
            return False
        receipt_body = signed_receipt.get("receipt")
        provided_sig = signed_receipt.get("hmac_sha256")
        if not isinstance(receipt_body, dict) or not isinstance(provided_sig, str) or not provided_sig:
            return False
        canonical = json.dumps(receipt_body, separators=(",", ":"), sort_keys=True).encode("utf-8")
        expected = self._hmac_hex(canonical)
        return hmac.compare_digest(expected, provided_sig)

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None
        self.ledger.close()
