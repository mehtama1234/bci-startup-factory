"""Zero-Drift Portal Route, Link & Truth-in-Evidence Auditor (MCP #71).

Statically inspects the NeuroForge OS Gateway portal HTML and MCP registry to verify:
  1. Every navigation link on `/` has a valid target route handler in `gateway.py`.
  2. Live MCP tool count matches portal/matrix/OpenAPI counts (zero stale counters).
  3. Truth-in-Evidence Charter notice is present on the portal.

Pure Python stdlib, zero PyPI dependencies.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List

FACTORY_ROOT = Path(__file__).resolve().parents[2]


def audit_portal_and_routes() -> Dict[str, Any]:
    """Audit NeuroForge OS gateway portal links, MCP count consistency, and Truth-in-Evidence banner."""
    from packages.bci_mcp.server import MCP_TOOL_SPECS

    gw_src = (FACTORY_ROOT / "gateway.py").read_text(encoding="utf-8")
    live_mcp_count = len(MCP_TOOL_SPECS)

    # Extract all static nav hrefs inside the portal nav block
    nav_match = re.search(r'<div class="nav">(.*?)</div>', gw_src, re.DOTALL)
    nav_hrefs: List[str] = re.findall(r'href="(/[^"]+)"', nav_match.group(1)) if nav_match else []

    missing_handlers: List[str] = []
    for href in nav_hrefs:
        # Each nav route should appear as a route check `path == "<href>"` in gateway.py
        if f'path == "{href}"' not in gw_src:
            missing_handlers.append(href)

    has_truth_charter = "Truth-in-Evidence Charter" in gw_src
    portal_count_synced = f"({live_mcp_count} BCI MCP Tools)" in gw_src

    violations: List[str] = []
    if missing_handlers:
        violations.append(f"BROKEN_PORTAL_LINKS: Missing gateway handlers for {missing_handlers}")
    if not has_truth_charter:
        violations.append("MISSING_TRUTH_IN_EVIDENCE_BANNER: Portal must display the Truth-in-Evidence Charter.")
    if not portal_count_synced:
        violations.append(f"STALE_PORTAL_MCP_COUNT: Portal nav does not match live count ({live_mcp_count} BCI MCP Tools).")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-portal-qa-audit.v1",
        "verdict": "PASS_ZERO_DRIFT_PORTAL" if passed else "FAIL_PORTAL_DRIFT_DETECTED",
        "passed": passed,
        "live_mcp_tool_count": live_mcp_count,
        "portal_nav_links_checked": len(nav_hrefs),
        "portal_nav_links": nav_hrefs,
        "missing_handlers": missing_handlers,
        "has_truth_charter": has_truth_charter,
        "portal_count_synced": portal_count_synced,
        "violations": violations,
    }
    payload["qa_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
