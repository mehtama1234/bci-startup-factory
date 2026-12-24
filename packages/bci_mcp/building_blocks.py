"""Agent-Ready Building-Block Search & Discovery Helper (backed by packages/registry.json)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

REGISTRY_PATH = Path(__file__).resolve().parents[1] / "registry.json"


def load_building_blocks_registry() -> Dict[str, Any]:
    return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))


def list_building_blocks(query: str = "", limit: int = 25) -> List[Dict[str, Any]]:
    """Search reusable platform packages and functions by keyword."""
    reg = load_building_blocks_registry()
    q = query.strip().lower()
    hits: List[Dict[str, Any]] = []
    for pkg in reg.get("packages", []):
        if not q or q in pkg["package"].lower() or q in pkg["summary"].lower() or any(
            q in f["name"].lower() or q in f["summary"].lower() for f in pkg.get("functions", [])
        ):
            hits.append(pkg)
            if len(hits) >= limit:
                break
    return hits
