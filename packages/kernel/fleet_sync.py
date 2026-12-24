"""Zero-Touch Fleet Sync & Collision Guard for NeuroForge BCI Startup Factory.

Checks slug/port collisions across all apps/* and products/* and refreshes:
  - Per-startup README.md, openapi.json, llms.txt, Dockerfile
  - Root llms.txt, docs/.well-known/agent.json, packages/bci_mcp/catalog_61.py
  - docs/lean/*.html
  - packages/registry.json & packages/dependency_graph.json
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[2]


def check_fleet_collisions() -> Dict[str, Any]:
    slugs: Dict[str, List[str]] = {}
    ports: Dict[int, List[str]] = {}

    for kind, base in (("hardware_studio", ROOT / "apps"), ("product", ROOT / "products")):
        for d in sorted(p for p in base.iterdir() if p.is_dir() and (p / "server.py").is_file()):
            slug = d.name
            slugs.setdefault(slug, []).append(kind)
            src = (d / "server.py").read_text(encoding="utf-8", errors="ignore")
            m = re.search(r"DEFAULT_PORT\s*=\s*(\d+)|port:\s*int\s*=\s*(\d+)", src)
            if m:
                port = int(m.group(1) or m.group(2))
                ports.setdefault(port, []).append(f"{kind}:{slug}")

    dup_slugs = {k: v for k, v in slugs.items() if len(v) > 1}
    dup_ports = {str(k): v for k, v in ports.items() if len(v) > 1}
    return {
        "ok": len(dup_slugs) == 0,
        "total_startups": sum(len(v) for v in slugs.values()),
        "duplicate_slugs": dup_slugs,
        "shared_default_ports": dup_ports,
    }


def sync_fleet_indexes(*, check_only: bool = False) -> Dict[str, Any]:
    collisions = check_fleet_collisions()
    if not collisions["ok"]:
        return {"status": "FAIL", "reason": "duplicate_slugs", **collisions}
    if check_only:
        return {"status": "PASS", "mode": "check_only", **collisions}

    scripts = [
        ROOT / "scripts" / "generate_dev_agent_readiness.py",
        ROOT / "scripts" / "build_lean_and_investor_packs.py",
        ROOT / "scripts" / "build_building_blocks_registry.py",
        ROOT / "scripts" / "build_dependency_graph.py",
    ]
    ran: List[str] = []
    for sc in scripts:
        rc = subprocess.call([sys.executable, str(sc)], stdout=subprocess.DEVNULL)
        if rc != 0:
            return {"status": "FAIL", "failed_script": str(sc), "exit_code": rc}
        ran.append(sc.name)

    return {"status": "PASS", "mode": "synced", "scripts_run": ran, **collisions}
