"""Human-in-the-Loop (HITL) Escalation & Approval Queue (ws_04 pattern)."""
from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional


@dataclass
class HitlItem:
    item_id: str
    tenant_id: str
    domain: str
    title: str
    summary: str
    severity: str  # low | medium | high | critical
    confidence: float
    status: str  # pending | approved | rejected | overridden | halted
    created_at: float
    sla_seconds: int
    payload: Dict[str, Any]
    decided_by: Optional[str] = None
    decided_at: Optional[float] = None
    decision_note: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        elapsed = max(0.0, time.time() - self.created_at)
        d["sla_remaining_s"] = max(0, int(self.sla_seconds - elapsed))
        d["sla_breached"] = self.status == "pending" and elapsed > self.sla_seconds
        return d


class HitlQueue:
    """Thread-safe bounded-autonomy escalation queue with SLA tracking."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._items: Dict[str, HitlItem] = {}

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
        iid = item_id or f"hitl-{uuid.uuid4().hex[:8]}"
        item = HitlItem(
            item_id=iid,
            tenant_id=tenant_id,
            domain=domain,
            title=title,
            summary=summary,
            severity=severity,
            confidence=round(float(confidence), 4),
            status=initial_status,
            created_at=round(time.time(), 3),
            sla_seconds=int(sla_seconds),
            payload=dict(payload or {}),
        )
        with self._lock:
            self._items[iid] = item
        return item

    def decide(
        self,
        item_id: str,
        new_status: str,
        actor: str,
        note: str = "",
    ) -> Optional[HitlItem]:
        with self._lock:
            item = self._items.get(item_id)
            if not item:
                return None
            item.status = new_status
            item.decided_by = actor
            item.decided_at = round(time.time(), 3)
            item.decision_note = note
            return item

    def get(self, item_id: str) -> Optional[HitlItem]:
        with self._lock:
            return self._items.get(item_id)

    def list_items(
        self,
        tenant_id: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        with self._lock:
            items = list(self._items.values())
        out = []
        for it in sorted(items, key=lambda x: x.created_at, reverse=True):
            if tenant_id and it.tenant_id != tenant_id:
                continue
            if status and it.status != status:
                continue
            out.append(it.to_dict())
        return out
