"""Self-Improving BCI Factory Loop: Paper-Cuts -> Self-Updating Review Rules -> BCIFactoryBench."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

DEFAULT_SEED_PAPERCUTS: List[Dict[str, Any]] = [
    {
        "id": "PC-BCI-001",
        "startup_slug": "sonofocus-os",
        "category": "physics_safety",
        "symptom": "Initial 10% duty-cycle tFUS preset yielded I_SPTA=1886 mW/cm^2 (>720 mW/cm^2 FDA limit).",
        "promoted_rule_id": "RR-BCI-TFUS-ISPTA-720",
        "rule_predicate": "tfus.ispta_mw_cm2 <= 720.0 and tfus.mechanical_index <= 1.9",
        "status": "promoted_to_bench",
        "created_at": "2026-12-10T22:45:00Z",
    },
    {
        "id": "PC-BCI-002",
        "startup_slug": "biomerge-lab",
        "category": "biosecurity",
        "symptom": "Disguised IUPAC degenerate nucleotides (Y/R/N) can bypass naive string-matching DNA screens.",
        "promoted_rule_id": "RR-BCI-DNA-IUPAC-BLOCK",
        "rule_predicate": "len(ambiguous_bases_found) == 0",
        "status": "promoted_to_bench",
        "created_at": "2026-12-10T22:46:00Z",
    },
    {
        "id": "PC-BCI-003",
        "startup_slug": "spikelink-os",
        "category": "pccp_drift",
        "symptom": "Cross-day neural drift z > 2.5 must abstain live actuation and route to clinician HITL.",
        "promoted_rule_id": "RR-BCI-PCCP-DRIFT-ABSTAIN",
        "rule_predicate": "drift_zscore > 2.5 => abstain_live_actuation == True",
        "status": "promoted_to_bench",
        "created_at": "2026-12-10T22:47:00Z",
    },
]


class PaperCutLedger:
    """Durable JSON-backed ledger tracking operational BCI paper-cuts and promoted review rules."""

    def __init__(self, store_path: Path | None = None) -> None:
        self.store_path = store_path
        self._items: List[Dict[str, Any]] = [dict(x) for x in DEFAULT_SEED_PAPERCUTS]
        if store_path is not None and store_path.is_file():
            try:
                loaded = json.loads(store_path.read_text(encoding="utf-8"))
                if isinstance(loaded, list) and loaded:
                    self._items = loaded
            except Exception:
                pass

    def _persist(self) -> None:
        if self.store_path is not None:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
            self.store_path.write_text(json.dumps(self._items, indent=2), encoding="utf-8")

    def list_all(self) -> List[Dict[str, Any]]:
        return list(self._items)

    def record_papercut(
        self,
        startup_slug: str,
        category: str,
        symptom: str,
        rule_predicate: str = "",
        promote: bool = True,
    ) -> Dict[str, Any]:
        pid = f"PC-BCI-{uuid.uuid4().hex[:6].upper()}"
        rule_id = f"RR-BCI-{category.upper().replace(' ', '_')}-{pid[-4:]}" if promote else ""
        item = {
            "id": pid,
            "startup_slug": startup_slug,
            "category": category,
            "symptom": symptom,
            "promoted_rule_id": rule_id,
            "rule_predicate": rule_predicate or f"verify({category}) == True",
            "status": "promoted_to_bench" if promote else "captured",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._items.append(item)
        self._persist()
        return item

    def summary(self) -> Dict[str, Any]:
        promoted = [x for x in self._items if x.get("status") == "promoted_to_bench"]
        return {
            "total_papercuts": len(self._items),
            "promoted_review_rules": len(promoted),
            "items": self._items,
        }
