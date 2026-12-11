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
                "serverInfo": {"name": "neuroforge-bci-mcp", "version": "1.0.0"},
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
        ]
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}}

    if method == "tools/call":
        name = str(params.get("name", ""))
        arguments = params.get("arguments") or {}
        try:
            out = call_mcp_tool(name, arguments)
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
