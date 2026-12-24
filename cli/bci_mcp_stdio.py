"""NeuroForge OS — JSON-RPC 2.0 Stdio MCP Server (zero external dependencies).

Supports standard Model Context Protocol methods over line-delimited JSON-RPC 2.0:
  - initialize
  - tools/list
  - tools/call

Run `--print-config` to output a ready-to-paste MCP client configuration snippet.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_mcp import call_mcp_tool, list_mcp_tools
from packages.bci_mcp.building_blocks import list_building_blocks
from packages.bci_mcp.catalog_61 import list_all_61_mcp_tools
from packages.kernel.block_composer import compose_and_run_blocks
from packages.kernel.startup_scaffolder import default_startup_spec, scaffold_startup


_FACTORY_MCP_TOOLS = [
    {
        "name": "factory_list_building_blocks",
        "description": "Search reusable NeuroForge domain packages and functions in packages/registry.json.",
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string"}, "limit": {"type": "integer"}},
            "additionalProperties": False,
        },
    },
    {
        "name": "factory_list_all_startups",
        "description": "List all 61+ verified NeuroForge startups with gateway URLs and primary endpoints.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "factory_compose_and_run_blocks",
        "description": "Compose and run verified domain building blocks fail-closed and return a signed SHA-256 receipt.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string"},
                "blocks": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["slug", "blocks"],
            "additionalProperties": False,
        },
    },
    {
        "name": "factory_scaffold_startup",
        "description": "Scaffold a complete hardened startup (server.py, index.html, OpenAPI, llms.txt, Dockerfile, 6-dim QA suite).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string"},
                "name": {"type": "string"},
                "problem": {"type": "string"},
                "out_dir": {"type": "string"},
                "test_file": {"type": "string"},
            },
            "required": ["slug", "name", "out_dir", "test_file"],
            "additionalProperties": False,
        },
    },
]


def _call_factory_mcp_tool(name: str, arguments: Dict[str, Any]) -> Any:
    if name == "factory_list_building_blocks":
        hits = list_building_blocks(query=str(arguments.get("query", "")), limit=int(arguments.get("limit", 25)))
        return {"ok": True, "count": len(hits), "blocks": hits}
    if name == "factory_list_all_startups":
        tools = list_all_61_mcp_tools()
        return {"ok": True, "count": len(tools), "startups": tools}
    if name == "factory_compose_and_run_blocks":
        st, data = compose_and_run_blocks(str(arguments.get("slug", "composed")), arguments.get("blocks") or [])
        return {"status": st, **data}
    if name == "factory_scaffold_startup":
        spec = default_startup_spec(
            str(arguments.get("slug", "")),
            str(arguments.get("name", "")),
            str(arguments.get("problem", "")),
        )
        created = scaffold_startup(spec, Path(str(arguments["out_dir"])), Path(str(arguments["test_file"])))
        return {"ok": True, "slug": spec["slug"], "files": created}
    return None


def handle_jsonrpc_message(msg: Dict[str, Any]) -> Dict[str, Any]:
    req_id = msg.get("id")
    method = msg.get("method", "")
    params = msg.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "neuroforge-bci-mcp", "version": "2.0.0"},
                "capabilities": {"tools": {}},
            },
        }

    if method == "tools/list":
        catalog = list_mcp_tools()
        tools = [
            {
                "name": t["name"],
                "description": t["description"],
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": True},
            }
            for t in catalog["tools"]
        ] + _FACTORY_MCP_TOOLS
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}}

    if method == "tools/call":
        name = str(params.get("name", ""))
        arguments = params.get("arguments") or {}
        try:
            factory_out = _call_factory_mcp_tool(name, arguments)
            out = factory_out if factory_out is not None else call_mcp_tool(name, arguments)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(out, indent=2)}], "isError": False},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps({"ok": False, "error": str(exc)})}], "isError": True},
            }

    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> int:
    parser = argparse.ArgumentParser(prog="bci_mcp_stdio")
    parser.add_argument("--print-config", action="store_true", help="Print MCP client config JSON")
    args = parser.parse_args()

    if args.print_config:
        cfg = {
            "mcpServers": {
                "neuroforge-bci": {
                    "command": sys.executable,
                    "args": [str(Path(__file__).resolve())],
                }
            }
        }
        print(json.dumps(cfg, indent=2))
        return 0

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            continue
        if "id" not in msg:
            continue  # JSON-RPC notification; no reply required
        resp = handle_jsonrpc_message(msg)
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
